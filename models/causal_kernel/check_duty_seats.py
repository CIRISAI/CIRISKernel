#!/usr/bin/env python3
"""
check_duty_seats.py: a duty seat stands only on a member (CC 4.5.4, "a non-member holds no duty"), as seat.py reads it.

The rule, in two halves (seat.py, `member`):

    stands on a member   a duty seat stands only where its holder holds the roster's seat over the same community at
                         the same reading. A conferral on a key that is not a member seats nobody and is no voice in
                         a duty count; when the key's widening lands, the seat stands with no further row.
    ends with the stay   an end of the holder's stay as a member ends the duty seats whose offers are in that end's
                         past: a counted removal from the roster, or the holder's own withdrawal of a seat that holds
                         `member` (its member seat, or the founding row). Nothing revives: a later admission does not
                         seat an offer so ended. A conferral that is not in the end's past (made after it, or beside
                         it) waits for the next admission like any conferral on a non-member.

At tips the duty seat follows the folded roster (seat.Seats.tips_fold): out where the fold holds its holder out of
`member`.

The founding record (CC 4.5.4: "A founding record seats the duty holders it names, each by their own signature on
it. ... The record names them in `duty_holders`, a map from a duty to the set of members who hold it, each a listed
member who signed the record."). The row (seat.found): `to` the listed members, scope `member`, and a `duty_holders`
map. It seats each listed member who signed it in `member`, and each holder an entry names in that duty, when the
holder is a listed member who signed. No count is taken at founding, so no floor is asked and no key is a voice of
anything: one, two or twelve founders run alike. The seats end separately:
    a duty laid down   the founder's withdrawal of the founding row naming that duty (`scope`) ends that duty seat
                       only; its member seat and its other duties stand
    the stay ended     its withdrawal of the founding row naming no seat ends every seat the row gives it, and by the
                       rule above every duty seat conferred on it in that withdrawal's past
    no entry           a founder no entry names is a member and no duty holder
    no signature       a listed member who did not sign the row is seated in nothing, and a later acceptance does not
                       seat it (the record seats by the signature on it, with or without a map; CC 3.1.3.2 names it
                       `membership_founding_member_unsigned`): it joins by an ordinary admission. An entry naming a
                       key that did not sign REFUSES the record whole (`founding_duty_holder_not_signer`, CC 4.5.4):
                       it seats nobody (seat.founding_refusal, below).
The duty rules engage over a founding record whose map names a holder, as over a founding row of scope `duty`.
A founding row of scope `duty` with no map is read as before: every key it seats is a duty holder, and that seat
holds `member`, so its withdrawal of the founding row ends both. Persist's table gives that seat `member` and no
named duty (HOLDS.duty = ("member",)); the cases run that table too.

The rule reaches every community, whatever its founding row seats (CC 4.5.4: "a non-member holds no duty"): a room
founded with members only, whose members' count confers a duty, is held to it too; who may confer a duty is as
before (the duty holders' count or the lone holder where the founding row seats duty holders, the room's count
otherwise). What the rule does not reach, a case below: a seat the duty holders place that makes its holder no duty
holder (a node's detector seat). A deputy's edge is no seat
(conferral_end.py), and its case there answers as it did.

Every case is a hand-written answer, read in every arrival order of its rows (a fixed sample of 300 where there are
more than six rows above the founding one).

A founding record refused whole (CC 4.5.4 "What the five lines give"; seat.founding_refusal names the reason): an entry
naming a key that did not sign (`founding_duty_holder_not_signer`); several listed persons signing and naming none
(`founding_duty_holders_unnamed`); a declared duty (`moderate` always, the record's `duties`) held by nobody
(`founding_duty_unheld`); a later version carrying `duty_holders` (`duty_holders_after_founding`). A record one person
signs may name none. An entry naming a node's key or an agent's key whose owner did not sign concludes nothing for
that entry only (`founding_duty_holder_node`, `founding_duty_holder_agent_owner_unsigned`), and the duties are asked
again. A record with no `duty_holders` field at all is the older presentation and stands as it did; so does a founding
row of scope `duty` (every key it names is a duty holder): the text's refusals read the map the record carries.
FOUNDING_CASES and VERSION_CASES read the reason and the seats; FOUNDING_PLANTS are the breaks of that rule:
    founding_refusals_unread, not_signer_unread, unnamed_unread, unheld_unread, later_version_unread, entry_node_unread,
    entry_agent_owner_unread, field_absent_refused (a record with no field read as a map naming none)

Planted breaks, each of which must change a case's answer:
    duty_no_member      the membership condition is off: a conferral seats a key that is not a member
    duty_revives        an end of the stay ends nothing by its past: the next admission seats the old offer
    resign_keeps_duty   a holder's own end of its stay does not end its duty seats
    member_cut_only     a counted removal cuts the member seat only (seat.py's own mutation): the old offer revives
    duty_fold_unread    at tips the duty seat does not follow the folded roster
    holders_unread      a founding record's `duty_holders` map is not read: it seats members only
    unsigned_seated     a listed member who did not sign the founding record is seated
    scope_unread        a withdrawal's `scope` is not read: laying down one duty ends the founder's stay
    member_rule_duty_rooms_only  the membership rule reaches only rooms whose founding row seats duty holders
    unsigned_no_map     a founding row with no map seats a listed key that did not sign and accepts later
    duty_gate_off       a members' admission count confers a duty (CIRISConstitution#241)
    duty_gate_wrong_row the gate reads `counted` off the room's founding row, not the offer
    lone_founder_unread a record one person signs with no map seats that person in no duty
    lone_regrowth_unread a lone holder's conferral concurrent with the grown body's counted act is not re-counted (r81 B2)
    counted_recount_unread a counted conferral from an old past is not re-counted against the held growth of its body
    growth_any_body      a counted conferral is re-counted against any growth, not only its deciding body's
    behind_grows         a row from behind the act (an old-head batch after a later row) is growth against it
    ahead_changes_only   only the signers' later counted changes, not any row they signed, put their old-head row behind
    seating_withdrawal_not_ahead  a withdrawal of a seating in a self roster, which ends no seat, is no later row of its signer
    own_duty_ungated    a single key's own offer of a duty concludes outside a duty room though it is no lone holder
    gate_counted_any_duty  a count over one duty's holders passes the gate as the duty holders' count
    head_any_row        a head of another object's line counts (H1: a head is a counted change of the row's own object)
    declared_roster_kept  a record's declared duty naming a roster scope (`member`, `agent`) is read as a duty
    deputy_edge_seats   a duty-scoped offer that states `under` seats as it did (CC 4.5.5: a deputy's edge seats nobody)
    declared_infra_kept an `infra:*` name in the record's `duties` declares a duty (CC 4.5.13 Roles)
    declared_last_version the newest version that states a `duties` list is read, not the first (CC 4.5.13 Roles)

Not here: the count that confers or withdraws a duty seat (check_rosters.py, the duty instance); a count over a scope
that is no duty; the term of a seat; an act done under a duty seat after it ends (conferral_end.py).

    python3 -I check_duty_seats.py      exit 1 on any difference
"""
import contextlib
import itertools
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as ST  # noqa: E402
ST.LAW_LOCK[0] = "not_read"      # law.lock: these worlds test who confers a duty and how a count reads the roster; the lock has its own checks (check_election.py)
ST.LAW_ADULT[0] = "not_read"      # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import election_worlds as EW  # noqa: E402
import conferral_end as CE  # noqa: E402

CK = ST.CK
T, F = True, False
OBJ = "g"
RULE = lambda r, P, past: ST.seat_rule(r, P, past)
PERSIST_HOLDS = ("member",)                   # persist's table: the duty seat holds `member`, each named duty is its own row

G = ST.offer("g", "A", ("A", "B", "C"), "duty", "@", "self", cosigners=("B", "C"))      # three founding duty holders
G2 = ST.offer("g", "A", ("A", "B"), "duty", "@", "self", cosigners=("B",))              # two
GM = ST.offer("g", "A", ("A", "B", "C"), "member", "@", "self", cosigners=("B", "C"))   # a room whose founding row is not of scope duty


def admit(i, k, signers, heads, cites=()):
    """The widening: a counted row of the roster's own seat, the joiner cosigning (its own yes)."""
    ks = (k,) if isinstance(k, str) else tuple(k)
    return ST.offer(i, signers[0], k, "member", OBJ, "group", tuple(heads) + tuple(cites), head=tuple(heads),
                    policy="community_invite", cosigners=tuple(signers[1:]) + tuple(x for x in ks if x not in signers))


def LOCKREAD(row):
    """A row of a world that reads the lock (`law.lock` "text"); the other worlds of this file state it not read once, at the top."""
    return dict(row, lockread=True)


def confer(i, k, scope, signers, heads, cites=(), accepted=True):
    """A duty seat conferred by the duty holders' count (CC 4.5.4 (iv))."""
    return ST.offer(i, signers[0], k, scope, OBJ, "group", tuple(heads) + tuple(cites), head=tuple(heads),
                    policy="duty_confer", counted="duty", cosigners=tuple(signers[1:]) + ((k,) if accepted and k not in signers else ()))


def remove(i, k, signers, heads, cites=()):
    """A counted removal from the roster."""
    return ST.unseat(i, signers[0], k, "member", OBJ, "group", tuple(heads) + tuple(cites), head=tuple(heads),
                     policy="community_remove", cosigners=tuple(signers[1:]))


# the rows the cases share. D is admitted over the founding row, then seated to moderate over its admission.
MD = admit("md", "D", ("A", "B"), ("g",))
CD = confer("cd", "D", "moderate", ("A", "B"), ("md",))
CR = confer("cr", "D", "review", ("A", "B"), ("cd",))
WD = ST.withdraw("wd", "D", "md", ("cd",))                              # D resigns: its withdrawal of its member seat
XD = remove("xd", "D", ("A", "B", "C"), ("cd",))                             # the room removes D
MD2 = admit("md2", "D", ("A", "B"), ("cd",), ("wd",))                    # D admitted again after resigning
MD2X = admit("md2", "D", ("A", "B"), ("xd",))                            # D admitted again after its removal
CD2 = confer("cd2", "D", "moderate", ("A", "B"), ("md2",))               # a fresh conferral over the re-admission
CM = confer("cm", "A", "moderate", ("B", "C"), ("g",))                   # persist's table: a named duty is a counted row
# a member-only room's members' count confers `moderate` (counted over `member`)
MCD = lambda i, k, heads: ST.offer(i, "A", k, "moderate", OBJ, "group", tuple(heads), head=tuple(heads), policy="community_invite",
                                   counted="member", cosigners=("B", "C", k))   # A, B and C: D is no voice of its own seat
DG = "CIRISConstitution#241: a duty is conferred by its holders, the founding record or an election: "
# a room whose founding record names A its one moderator, and A has laid the duty down: no duty holder is left
GV = [ST.found("g", "A", ("A", "B", "C"), {"moderate": ("A",)}, cosigners=("B", "C")),
      ST.withdraw("la", "A", "g", ("g",), scope="moderate")]


LF = ST.found("g", "A", ("A",), {})                                       # a record one person signs, no map
LFR = dict(LF, duties=("review",))                                         # and declaring review


RV54 = "CIRISConstitution#241, review of #54: "
GA = ST.found("g", "A", ("A", "B", "C"), {"moderate": ("A",), "review": ("B", "C")}, cosigners=("B", "C"))
MDA = admit("md", "D", ("A", "B", "C"), ("g",))
HD = ST.found("h", "D", ("D",), {})                                        # a room D founds alone
HD2 = ST.found("h", "D", ("D",), {}, names=("md",))                         # the same, after D's admission to g


def gate_offer(signer, cosigners, names=("md",), head=("md",), **kw):
    """A counted offer of moderate over g to D, by default the duty holders' count over g at md."""
    kw = dict(dict(policy="duty_confer", counted="duty"), **kw)
    return ST.offer("c1", signer, "D", "moderate", OBJ, "group", names, head=head, cosigners=tuple(cosigners), **kw)


def ELECT(i, k, heads, voters=("B", "C"), ranking=None):
    """An election (rule 2, check_election.py): ballots of `voters` ranking k first, naming the founding row as their
    election, and k's own seating over them (the winner's acceptance; it names no head)."""
    bs = [ST.R("b" + v + i, "ballot", v, tuple(heads), ranking=ranking or (k, "C"), of="g") for v in voters]
    # the seating names its set and, beside it, the rows at `heads` (the end of the seat it reads the electorate at, F2)
    return bs + [ST.offer(i, k, k, "moderate", OBJ, "group", tuple(b["id"] for b in bs) + tuple(heads),
                          policy="moderator_election", of="g")]


G1 = ST.offer("g", "A", ("A",), "duty", "@", "self")                     # a lone founder (scope duty, no map)
MS1 = ST.offer("ms", "A", "A", "member", OBJ, "self", ("g",))            # and its own offer of `member` to itself
# founding records: listed members A, B, C (where present), duty_holders {moderate: [A, B], review: [A]}
DH = {"moderate": ("A", "B"), "review": ("A",)}
F3 = ST.found("g", "A", ("A", "B", "C"), DH, cosigners=("B", "C"))
F2 = ST.found("g", "A", ("A", "B"), DH, cosigners=("B",))
F1 = ST.found("g", "A", ("A",), {"moderate": ("A",), "review": ("A",)})
FM = ST.found("g", "A", ("A", "B", "C"), {"moderate": ("A", "B", "C"), "review": ("A",)}, cosigners=("B", "C"))
LAY = lambda i, k, duty, names=("g",): ST.withdraw(i, k, "g", names, scope=duty)     # a founder lays down one duty
LEAVE = lambda i, k, names=("g",): ST.withdraw(i, k, "g", names)                    # a founder ends its stay
ALL = lambda k, m, mod, rev: [(k, "member", m), (k, "moderate", mod), (k, "review", rev), (k, "duty", mod or rev)]

# (name, rows, [(key, scope, stands)], table): table "persist" reads the rows under HOLDS.duty = ("member",)
CASES = [
    # ---- a conferral on a non-member -----------------------------------------------------------------------------
    ("a conferral on a key that is not a member seats nobody", [G, confer("cd", "D", "moderate", ("A", "B"), ("g",))],
     [("D", "moderate", F), ("D", "duty", F), ("D", "member", F), ("A", "duty", T)], None),
    ("a key conferred on while no member is no voice in a later duty count: E's seat, signed by A and D of the two holders A and B, is not conferred",
     [G2, admit("me", "E", ("A", "B"), ("g",)), confer("cd", "D", "moderate", ("A", "B"), ("me",)), confer("ce", "E", "review", ("A", "D"), ("cd",))],
     [("D", "moderate", F), ("E", "review", F), ("E", "member", T)], None),
    ("the same rows with D admitted first: D is a duty holder, its voice counts, and E is seated",
     [G2, admit("me", "E", ("A", "B"), ("g",)), admit("md", "D", ("A", "B"), ("me",)), confer("cd", "D", "moderate", ("A", "B"), ("md",)),
      confer("ce", "E", "review", ("A", "D"), ("cd",))],
     [("D", "moderate", T), ("E", "review", T)], None),
    ("the widening lands after the conferral and its acceptance: the seat stands with no further row",
     [G, confer("cd", "D", "moderate", ("A", "B"), ("g",), accepted=False), ST.accept("ad", "D", "cd"), admit("md", "D", ("A", "B"), ("cd",), ("ad",))],
     [("D", "moderate", T), ("D", "duty", T), ("D", "member", T)], None),
    ("the conferral and the widening as two tips of the founding row: the key is a member and its duty seat waits, as tips do",
     [G, confer("cd", "D", "moderate", ("A", "B"), ("g",)), admit("md", "D", ("A", "B"), ("g",))],
     [("D", "member", T), ("D", "moderate", F)], None),
    ("a version naming both tips, signed by A, B and D (the fold of the tips seats D: two of four is short; the ruling of "
     "2026-11-27): the duty seat stands",
     [G, confer("cd", "D", "moderate", ("A", "B"), ("g",)), admit("md", "D", ("A", "B"), ("g",)), admit("me", "E", ("A", "B", "D"), ("cd", "md"))],
     [("D", "member", T), ("D", "moderate", T), ("E", "member", T)], None),
    # ---- an end of the stay ---------------------------------------------------------------------------------------
    ("a member holding two duty seats", [G, MD, CD, CR], [("D", "moderate", T), ("D", "review", T), ("D", "duty", T)], None),
    ("a member's resignation ends its duty seats, with no withdrawal of each offer",
     [G, MD, CD, CR, ST.withdraw("wd", "D", "md", ("cr",))],
     [("D", "moderate", F), ("D", "review", F), ("D", "duty", F), ("D", "member", F), ("A", "duty", T)], None),
    ("a founding holder's resignation (its withdrawal of the founding row, which is its member seat) ends a duty seat conferred on it",
     [G, confer("ca", "A", "moderate:spam", ("B", "C"), ("g",)), ST.withdraw("wa", "A", "g", ("ca",))],
     [("A", "moderate:spam", F), ("A", "duty", F), ("A", "member", F), ("B", "duty", T)], None),
    ("a counted removal from the roster ends them", [G, MD, CD, XD], [("D", "moderate", F), ("D", "duty", F), ("D", "member", F)], None),
    ("a duty count with a holder's resignation in its past is not counted over that holder: E's seat, signed by A and the resigned D, is not conferred",
     [G2, admit("me", "E", ("A", "B"), ("g",)), admit("md", "D", ("A", "B"), ("me",)), CD, WD, confer("ce", "E", "review", ("A", "D"), ("cd",), ("wd",))],
     [("E", "review", F), ("D", "moderate", F)], None),
    ("the same count without the resignation in its past is counted over D, as a count is over any member whose leaving it does not cite",
     [G2, admit("me", "E", ("A", "B"), ("g",)), admit("md", "D", ("A", "B"), ("me",)), CD, WD, confer("ce", "E", "review", ("A", "D"), ("cd",))],
     [("E", "review", T), ("D", "moderate", F)], None),
    # ---- nothing revives ------------------------------------------------------------------------------------------
    ("no revival: admitted again after its resignation, the key is a member and the old conferral does not seat it",
     [G, MD, CD, WD, MD2], [("D", "member", T), ("D", "moderate", F), ("D", "duty", F)], None),
    ("a fresh conferral after that re-admission seats it", [G, MD, CD, WD, MD2, CD2], [("D", "member", T), ("D", "moderate", T)], None),
    ("no revival: admitted again after its removal, the key is a member and the old conferral does not seat it",
     [G, MD, CD, XD, MD2X], [("D", "member", T), ("D", "moderate", F), ("D", "duty", F)], None),
    ("a fresh conferral after that re-admission seats it (removal)", [G, MD, CD, XD, MD2X, CD2], [("D", "member", T), ("D", "moderate", T)], None),
    ("a holder admitted again and conferred on afresh is counted in a duty count that has its old resignation in its past: E's seat, signed by A and D of the three holders, is conferred",
     [G2, admit("me", "E", ("A", "B"), ("g",)), admit("md", "D", ("A", "B"), ("me",)), CD, WD, MD2, CD2, confer("ce", "E", "review", ("A", "D"), ("cd2",))],
     [("E", "review", T), ("D", "moderate", T)], None),
    # ---- a conferral between the end and the re-admission -----------------------------------------------------------
    ("a conferral made after the resignation and before a re-admission waits",
     [G, MD, ST.withdraw("wd", "D", "md", ("md",)), confer("cd", "D", "moderate", ("A", "B"), ("md",), ("wd",))],
     [("D", "moderate", F), ("D", "member", F)], None),
    ("and stands when the re-admission lands",
     [G, MD, ST.withdraw("wd", "D", "md", ("md",)), confer("cd", "D", "moderate", ("A", "B"), ("md",), ("wd",)), admit("md2", "D", ("A", "B"), ("cd",))],
     [("D", "moderate", T), ("D", "member", T)], None),
    ("a conferral made after the removal and before a re-admission waits",
     [G, MD, remove("xd", "D", ("A", "B", "C"), ("md",)), confer("cd", "D", "moderate", ("A", "B"), ("xd",))],
     [("D", "moderate", F), ("D", "member", F)], None),
    ("and stands when the re-admission lands (removal)",
     [G, MD, remove("xd", "D", ("A", "B", "C"), ("md",)), confer("cd", "D", "moderate", ("A", "B"), ("xd",)), admit("md2", "D", ("A", "B"), ("cd",))],
     [("D", "moderate", T), ("D", "member", T)], None),
    ("a conferral beside the resignation (neither row names the other) is not in the end's past: it waits",
     [G, MD, CD, ST.withdraw("wd", "D", "md", ("md",))], [("D", "moderate", F), ("D", "member", F)], None),
    ("and stands when the re-admission lands (beside)",
     [G, MD, CD, ST.withdraw("wd", "D", "md", ("md",)), MD2], [("D", "moderate", T), ("D", "member", T)], None),
    # ---- the founding record: listed members and named duty holders ------------------------------------------------
    ("three founders: each listed signer a member; A holds moderate and review, B moderate, C no duty",
     [F3], ALL("A", T, T, T) + ALL("B", T, T, F) + ALL("C", T, F, F), None),
    ("two founders: the same, with no count taken", [F2], ALL("A", T, T, T) + ALL("B", T, T, F), None),
    ("one founder", [F1], ALL("A", T, T, T), None),
    ("three founders: A lays down moderate and stays a member, keeping review",
     [F3, LAY("wm", "A", "moderate")], ALL("A", T, F, T) + ALL("B", T, T, F), None),
    ("two founders: A lays down moderate and stays a member, keeping review",
     [F2, LAY("wm", "A", "moderate")], ALL("A", T, F, T) + ALL("B", T, T, F), None),
    ("one founder: it lays down moderate and stays a member, keeping review",
     [F1, LAY("wm", "A", "moderate")], ALL("A", T, F, T), None),
    ("two founders: A lays down both duties and is a member holding no duty",
     [F2, LAY("wm", "A", "moderate"), LAY("wr", "A", "review")], ALL("A", T, F, F) + ALL("B", T, T, F), None),
    ("three founders: A withdraws the founding row naming no seat: out of everything",
     [F3, LEAVE("wa", "A")], ALL("A", F, F, F) + ALL("B", T, T, F) + ALL("C", T, F, F), None),
    ("two founders: A withdraws the founding row naming no seat: out of everything",
     [F2, LEAVE("wa", "A")], ALL("A", F, F, F) + ALL("B", T, T, F), None),
    ("one founder: it withdraws the founding row: out of everything", [F1, LEAVE("wa", "A")], ALL("A", F, F, F), None),
    ("a founder lays down a duty it does not hold: nothing ends", [F3, LAY("wr", "B", "review")], ALL("B", T, T, F), None),
    ("a duty conferred on a founder after the founding: laying down moderate keeps it",
     [F3, confer("ct", "A", "takedown", ("A", "B"), ("g",)), LAY("wm", "A", "moderate", ("ct",))],
     ALL("A", T, F, T) + [("A", "takedown", T)], None),
    ("and the founder's end of its stay ends it, with no withdrawal of that offer",
     [F3, confer("ct", "A", "takedown", ("A", "B"), ("g",)), LEAVE("wa", "A", ("ct",))],
     ALL("A", F, F, F) + [("A", "takedown", F)], None),
    ("a counted removal from the roster ends a founder's member seat and the duty seats the record gave it",
     [F3, remove("xa", "A", ("B", "C"), ("g",))], ALL("A", F, F, F) + ALL("B", T, T, F), None),
    ("the other holders withdraw a founder's founding moderate seat by their count: it keeps review and its member seat",
     [FM, ST.unseat("xm", "B", "A", "moderate", OBJ, "group", ("g",), head=("g",), policy="duty_withdraw", counted="duty", cosigners=("C",))],
     ALL("A", T, F, T) + ALL("C", T, T, F), None),
    ("the duty rules engage: the two founding holders confer moderate on an admitted key",
     [F3, MD, confer("cd", "D", "moderate", ("A", "B"), ("md",))], [("D", "moderate", T), ("D", "duty", T)], None),
    ("a founder no entry names is no duty holder and no voice in a duty count: A and C of the holders A and B confer nothing",
     [F3, MD, confer("cd", "D", "moderate", ("A", "C"), ("md",))], [("D", "moderate", F), ("D", "member", T)], None),
    ("a founder that laid down its last duty is no voice in a duty count: A (no duty) and B of the holders B and C confer nothing",
     [FM, admit("md", "D", ("A", "B"), ("g",)), LAY("wm", "A", "moderate", ("md",)), LAY("wr", "A", "review", ("md",)),
      admit("me", "E", ("A", "B", "C"), ("md",), ("wm", "wr")), confer("cd", "D", "moderate", ("A", "B"), ("me",))],
     [("D", "moderate", F), ("A", "member", T), ("A", "duty", F), ("E", "member", T)], None),
    ("a listed member who did not sign the record is seated in nothing, even with a later acceptance of it",
     [ST.found("g", "A", ("A", "B", "C"), {"moderate": ("A", "C")}, cosigners=("B",)), ST.accept("ac", "C", "g")],
     # CC 4.5.4: "A record that names a holder who did not sign it is refused, `founding_duty_holder_not_signer`": it seats nobody
     [("C", "member", F), ("C", "moderate", F), ("A", "moderate", F), ("B", "member", F), ("A", "member", F)], None),
    ("a founding row with no map seats by the signatures on it too: a listed key that did not sign, and accepts later, is not seated",
     [ST.offer("g", "A", ("A", "B", "C"), "member", "@", "self", cosigners=("B",)), ST.accept("ac", "C", "g")],
     [("C", "member", F), ("A", "member", T), ("B", "member", T)], None),
    ("and an ordinary admission seats it",
     [ST.offer("g", "A", ("A", "B", "C"), "member", "@", "self", cosigners=("B",)), ST.accept("ac", "C", "g"),
      admit("mc", "C", ("A", "B"), ("g",), ("ac",))], [("C", "member", T)], None),
    ("an entry naming a key that is not a listed member and did not sign: the record is refused whole (CC 4.5.4, "
     "`founding_duty_holder_not_signer`)",
     [ST.found("g", "A", ("A", "B"), {"moderate": ("A", "Z")}, cosigners=("B",))],
     [("Z", "moderate", F), ("Z", "member", F), ("A", "moderate", F), ("A", "member", F), ("B", "member", F)], None),
    # ---- a founding row of scope duty, as before ---------------------------------------------------------------------
    ("a lone founder of scope duty and its own offer of `member` to itself: that offer concludes nothing (a roster seat over "
     "a community is placed by a counted row, the founding record or the key's own end; derived from CC 3.1.3.2 on "
     "CIRISConstitution#224, RK2), so its withdrawal of the founding row ends its stay",
     [G1, MS1, ST.withdraw("wa", "A", "g", ("ms",))], [("A", "member", F), ("A", "duty", F)], None),
    ("two founders of scope duty: an own offer of `member` stands only on its signer's founding seat, so it does not outlive that seat",
     [G2, ST.offer("ms", "A", "A", "member", OBJ, "self", ("g",)), ST.withdraw("wa", "A", "g", ("ms",))],
     [("A", "member", F), ("A", "duty", F), ("B", "member", T)], None),
    ("with the founding row of scope duty alone, the withdrawal ends its membership too",
     [G, ST.withdraw("wa", "A", "g", ("g",))], [("A", "member", F), ("A", "duty", F), ("B", "member", T)], None),
    ("persist's table: the founding holders are duty holders and members, and hold no named duty until a counted row confers one",
     [G, CM], [("A", "duty", T), ("A", "member", T), ("A", "moderate", T), ("B", "duty", T), ("B", "moderate", F)], "persist"),
    ("persist's table: a founding holder lays down a named duty (it withdraws that offer) and stays a member and a founding duty holder",
     [G, CM, ST.withdraw("wm", "A", "cm", ("cm",))], [("A", "moderate", F), ("A", "duty", T), ("A", "member", T)], "persist"),
    # ---- two tips -----------------------------------------------------------------------------------------------
    ("two tips: the holder is removed on one and another member is admitted on the other; the duty seat is out under the fold",
     [G, MD, CD, XD, admit("me", "E", ("A", "B", "C"), ("cd",))], [("D", "moderate", F), ("D", "member", F), ("E", "member", T), ("A", "moderate", T)], None),
    ("two tips: A and B remove C at the founding head and, on the other tip, confer moderate on D over C's admission of "
     "D: the removal is self-forked (A and B signed the conferral it is behind; S'', the ruling of 2026-11-27), void in "
     "the roster, and cuts nothing: C stays, D and its duty seat stand",
     [G, remove("xc", "C", ("A", "B"), ("g",)), admit("md", "D", ("B", "C"), ("g",)), confer("cd", "D", "moderate", ("A", "B"), ("md",))],
     [("D", "member", T), ("D", "moderate", T), ("D", "duty", T), ("A", "moderate", T), ("C", "member", T)], None),
    ("two tips, the removers on one only: in a room under quorum:2/4, A and E remove C at the founding head; C and B "
     "admit D there, and B, the lone moderator, confers moderate on D over that admission: C's removal is no "
     "self-fork (A and E signed nothing else), so the fold takes C out, D's admission meets no count on the voices the "
     "fold seats (B alone), and D's duty seat falls with its member seat",
     [ST.found("g", "A", ("A", "B", "C", "E"), {"moderate": ("B",)}, cosigners=("B", "C", "E"), consensus_protocol="quorum:2/4"),
      ST.unseat("xc", "A", "C", "member", OBJ, "group", ("g",), head=("g",), policy="community_remove", cosigners=("E",)),
      ST.offer("md", "C", "D", "member", OBJ, "group", ("g",), head=("g",), policy="cosigned_act", cosigners=("B", "D")),
      confer("cd", "D", "moderate", ("B",), ("md",))],
     [("D", "member", F), ("D", "moderate", F), ("C", "member", F)], None),
    ("the same with C's removal at a newer head (A, E and F admitted at the founding head, C removed there): rule 5 "
     "does not reach D's admission (C stood at its head), but the fold of the two tips still takes C out, D's "
     "admission meets no count on the voices it seats, and D's duty seat falls with its member seat (since rule 5 "
     "reads every counted act, the case above falls by rule 5 as well, and this one is the fold's)",
     [ST.found("g", "A", ("A", "B", "C", "E"), {"moderate": ("B",)}, cosigners=("B", "C", "E"), consensus_protocol="quorum:2/4"),
      ST.offer("af", "A", "F", "member", OBJ, "group", ("g",), head=("g",), policy="cosigned_act", cosigners=("E", "F")),
      ST.unseat("xc", "A", "C", "member", OBJ, "group", ("af",), head=("af",), policy="community_remove", cosigners=("E",)),
      ST.offer("md", "C", "D", "member", OBJ, "group", ("g",), head=("g",), policy="cosigned_act", cosigners=("B", "D")),
      confer("cd", "D", "moderate", ("B",), ("md",))],
     [("D", "member", F), ("D", "moderate", F), ("C", "member", F), ("F", "member", T)], None),
    # ---- what the rule does not reach -----------------------------------------------------------------------------
    # ---- CIRISConstitution#241: a duty is conferred by its holders, the founding record or an election -------------------
    (DG + "a member-only founding, handed one (the text refuses it at the door: founding_duty_holders_unnamed): the "
     "kernel seats the members and no duty, and a later members' count confers none",
     [GM, admit("md", "D", ("A", "B", "C"), ("g",)), MCD("cd", "D", ("md",))], [("D", "moderate", F), ("D", "member", T), ("A", "duty", F)], None),
    (DG + "a room whose holders have all left: the members' admission count confers nothing",
     GV + [admit("md", "D", ("A", "B", "C"), ("la",)), MCD("cd", "D", ("md",))], [("D", "moderate", F), ("D", "member", T)], None),
    (DG + "the same room: an election's seating seats a member of its electorate (B, a member when A laid the duty down)",
     GV + ELECT("cd", "B", ("la",)), [("B", "moderate", T), ("B", "duty", T)], None),
    (DG + "an election of a key that is no member seats nobody (C1: D, admitted after the vacancy, does not stand; a "
     "duty seat stands only on a member)",
     # THE LOCK IS READ here (one world, not the file): CC 4.5.13, "One that changes who is seated, the record or a duty, and has the
     # lock in its causal past concludes nothing": D's admission, written after the last holder's lay-down, concludes nothing
     # (`community_locked`), so D is no member (the ask that turned: it was yes) and no moderator (as before). Approved 2026-12-25.
     GV + [LOCKREAD(admit("md", "D", ("A", "B", "C"), ("la",)))] + ELECT("cd", "D", ("md",)), [("D", "moderate", F), ("D", "member", F)], None),
    (DG + "the elected member resigns: its duty seat ends",
     GV + ELECT("cd", "B", ("la",)) + [ST.withdraw("wd", "B", "g", ("cd",))], [("B", "moderate", F), ("B", "member", F)], None),
    (DG + "re-admitted after that, nothing revives",
     GV + ELECT("cd", "B", ("la",)) + [ST.withdraw("wd", "B", "g", ("cd",)), admit("mb2", "B", ("A", "C"), ("wd",))],
     [("B", "moderate", F), ("B", "member", T)], None),
    (DG + "a counted removal from the roster ends the elected member's duty seat",
     GV + ELECT("cd", "B", ("la",)) + [remove("xb", "B", ("A", "C"), ("cd",))], [("B", "moderate", F), ("B", "member", F)], None),
    (DG + "a member-only founding, handed one: a founder's own offer of moderate seats nobody (a single key's own offer "
     "of a duty concludes only from the lone person duty holder, and there is none)",
     [GM, admit("md", "D", ("A", "B", "C"), ("g",)), ST.offer("cs", "A", "D", "moderate", OBJ, "self", ("md",), cosigners=("D",))],
     [("D", "moderate", F), ("D", "member", T)], None),
    (DG + "a member-only founding, handed one: an election seats a member, the one way a duty is placed there (its "
     "vacancy is the founding row itself: it gives no duty seat)",
     [GM] + ELECT("cd", "B", ("g",)), [("B", "moderate", T)], None),
    (DG + "and that member's resignation ends it: a duty seat stands only on a member, in every room",
     [GM] + ELECT("cd", "B", ("g",)) + [ST.withdraw("wd", "B", "g", ("cd",))], [("B", "moderate", F), ("B", "member", F)], None),
    (DG + "a lone holder's own offer of a duty concludes, with the new holder's acceptance",
     [G1, admit("md", "D", ("A",), ("g",)), ST.offer("cs", "A", "D", "moderate", OBJ, "self", ("md",), cosigners=("D",))],
     [("D", "moderate", T)], None),
    (DG + "a holder's own offer of a duty where it is not the lone holder concludes nothing",
     [G, MD, ST.offer("cs", "A", "D", "moderate", OBJ, "self", ("md",), cosigners=("D",))], [("D", "moderate", F)], None),
    # ---- a record one person signs, with no map (CIRISConstitution#241) ---------------------------------------------
    (DG + "a lone founder, no list: a member, and the holder of moderate", [LF],
     [("A", "member", T), ("A", "moderate", T), ("A", "duty", T), ("A", "review", F)], None),
    (DG + "a lone founder whose record declares review: moderate and review, not slash", [LFR],
     [("A", "moderate", T), ("A", "review", T), ("A", "slash", F)], None),
    (DG + "the lone founder lays moderate down; B and C, admitted after, neither vote nor stand (C1): B's election "
     "seats nobody",
     # THE LOCK IS READ here: B's and C's admissions have the lay-down in their past and conclude nothing, so B and C are no members
     # either (asks added; the other three stand). Approved 2026-12-25.
     [LF, ST.withdraw("la", "A", "g", ("g",), scope="moderate"), LOCKREAD(admit("mb", "B", ("A",), ("la",))),
      admit("mc", "C", ("A", "B"), ("mb",))] + ELECT("ce", "B", ("mc",)),
     [("A", "moderate", F), ("A", "member", T), ("B", "moderate", F), ("B", "member", F), ("C", "member", F)], None),
    (DG + "A alone is that election's electorate, and its own ballot seats it again",
     [LF, ST.withdraw("la", "A", "g", ("g",), scope="moderate"), admit("mb", "B", ("A",), ("la",))]
     + ELECT("ca", "A", ("la",), voters=("A",), ranking=("A",)), [("A", "moderate", T), ("B", "moderate", F)], None),
    # CC 4.5.4: "Every duty the record declares has a holder there" and `moderate` is declared by every record: a map that
    # leaves it unheld is refused whole (`founding_duty_unheld`), a lone founder's too; "MAY name none" is the whole of its exemption
    (DG + "a lone founder's record naming a map that leaves moderate unheld is refused (founding_duty_unheld)",
     [ST.found("g", "A", ("A",), {"review": ("A",)})], [("A", "review", F), ("A", "moderate", F), ("A", "member", F)], None),
    (DG + "a lone founder's record naming a map: the map decides", [ST.found("g", "A", ("A",), {"moderate": ("A",), "review": ("A",)})],
     [("A", "review", T), ("A", "moderate", T)], None),
    (DG + "several signers and no map: members, no duty", [GM], [("A", "moderate", F), ("A", "member", T), ("A", "duty", F)], None),
    # ---- the review of #54: the gate's room, count and policy; a record's declared duties ------------------------
] + [(RV54 + n, rows, asks, None) for n, rows, asks in (
    ("a count over another room confers no duty: D, admitted to g, founds h alone and confers moderate over g on "
     "itself counted over h's duty holders", [GA, MDA, HD, gate_offer("D", ("D",), over="h", head=("h",), names=("md", "h"))],
     [("D", "moderate", F), ("D", "member", T)]),
    ("the same with h founded in the older presentation (scope duty)",
     [GA, MDA, ST.offer("h", "D", ("D",), "duty", "@", "self"), gate_offer("D", ("D",), over="h", head=("h",), names=("md", "h"))],
     [("D", "moderate", F)]),
    ("the same count over h at a head of g's own line with h in its past (E's admission, citing h): still no duty "
     "(the count is over the room it confers in)",
     [GA, MDA, HD, admit("me", "E", ("A", "B", "C"), ("md",), ("h",)),
      gate_offer("D", ("D",), over="h", head=("me",), names=("me",))], [("D", "moderate", F)]),
    ("a count naming another room's founding row as its head confers no duty, whatever it is counted over: a count "
     "names its own room's heads (h, founded by D after its admission, has g's rows in its past)",
     [GA, MDA, HD2, gate_offer("A", ("B", "D"), head=("h",), names=("h",))], [("D", "moderate", F)]),
    ("the same count at a head of g's line (D's admission): D holds moderate", [GA, MDA, HD2, gate_offer("A", ("B", "D"))],
     [("D", "moderate", T)]),
    # H8 (the heads ruling of 2026-11-26): no caller-synthesised heads. A row of no object, or a cosignature whose `of`
    # is itself, is no head of a count, and a count naming one concludes nothing (before: read by the rows it names)
    ("a version of g's roster as the head (a row of no object naming g's rows, as persist presented a ballot's head): "
     "no head of a count (H8), and D holds nothing",
     [GA, MDA, ST.R("v", "note", "A", ("md",)), gate_offer("A", ("B", "D"), head=("v",), names=("v",))], [("D", "moderate", F)]),
    ("a merge head presented as a cosignature whose `of` is itself, naming g's rows: no head of a count (H8), and D "
     "holds nothing", [GA, MDA, ST.R("v", "cosign", "A", ("md",), of="v"),
                       gate_offer("A", ("B", "D"), head=("v",), names=("v",))], [("D", "moderate", F)]),
    ("a version naming only h's founding row is no head of g: no duty",
     [GA, MDA, HD2, ST.R("v", "note", "D", ("h",)), gate_offer("A", ("B", "D"), head=("v",), names=("v",))],
     [("D", "moderate", F)]),
    ("the duty holders' count over the room itself, two of the three: D holds moderate",
     [GA, MDA, gate_offer("A", ("B", "D"))], [("D", "moderate", T)]),
    ("a withdrawal of a duty counted over another room ends nothing: D's count over h of A's moderate over g",
     [GA, MDA, HD, ST.unseat("u", "D", "A", "moderate", OBJ, "group", ("md", "h"), head=("h",), policy="duty_withdraw",
                              counted="duty", over="h")], [("A", "moderate", T)]),
    ("the same withdrawal at a head of g's own line with h in its past: it ends nothing still",
     [GA, MDA, HD, admit("me", "E", ("A", "B", "C"), ("md",), ("h",)),
      ST.unseat("u", "D", "A", "moderate", OBJ, "group", ("me",), head=("me",), policy="duty_withdraw",
                counted="duty", over="h")], [("A", "moderate", T)]),
    ("one duty's holders are not all of them: A, the only holder of moderate of three duty holders, confers alone "
     "counted over `moderate`", [GA, MDA, gate_offer("A", ("D",), counted="moderate")], [("D", "moderate", F)]),
    ("a policy that is not the duty count confers nothing: B alone, counted over the duty holders, under one_voice "
     "(a stand-in of one voice)", [GA, MDA, gate_offer("B", ("D",), policy="one_voice")], [("D", "moderate", F)]),
    ("a record's declared duties are never a roster scope: several signers declaring `member` a duty have no duty "
     "holders, and the members' count confers no moderate",
     [dict(GM, duties=("member",)), admit("md", "D", ("A", "B", "C"), ("g",)), MCD("mc", "D", ("md",))],
     [("D", "moderate", F), ("A", "duty", F), ("D", "member", T)]),
    ("a lone founder declaring `agent` holds no agent seat; its admission of B stands",
     [dict(LF, duties=("agent",)), admit("mb", "B", ("A",), ("g",))], [("A", "agent", F), ("A", "moderate", T), ("B", "member", T)]),
    ("a lone founder declaring `member` a duty: the room's admission is an admission still",
     [dict(LF, duties=("member",)), admit("mb", "B", ("A",), ("g",))], [("B", "member", T), ("B", "duty", F)]),
    ("the one-founder room reads a seat its holders place as a map-founded room does: the founder's own offer of "
     "`author` to B, then its withdrawal of that offer, leaves B its seat (a seat the duty holders place ends by its "
     "holder or a count; `author` is no duty, so B is no duty holder)",
     [LF, admit("mb", "B", ("A",), ("g",)), ST.offer("au", "A", "B", "author", OBJ, "self", ("mb",), cosigners=("B",)),
      ST.withdraw("wa", "A", "au", ("au",))], [("B", "author", T), ("B", "duty", F)]),
    ("the same in a room whose record names A its one moderator", [ST.found("g", "A", ("A",), {"moderate": ("A",)}),
      admit("mb", "B", ("A",), ("g",)), ST.offer("au", "A", "B", "author", OBJ, "self", ("mb",), cosigners=("B",)),
      ST.withdraw("wa", "A", "au", ("au",))], [("B", "author", T), ("B", "duty", F)]),
    ("the founder of a one-founder room holds moderate, so it removes an agent's key alone (changed from 0.4.0, where "
     "it held no duty and the removal took the room's count)",
     [LF, admit("mb", "B", ("A",), ("g",)), admit("mc", "C", ("A", "B"), ("mb",)),
      ST.offer("ag", "A", "AG", "agent", OBJ, "group", ("mc",), head=("mc",), policy="community_invite", cosigners=("B", "C", "AG")),
      ST.unseat("x", "A", "AG", "agent", OBJ, "group", ("ag",), head=("ag",), policy="community_remove")],
     [("AG", "agent", F), ("A", "moderate", T)]),
)] + [
    ("not reached: a seat the duty holders place that is no duty (a node's detector seat) stands on a key that is no member, and makes it no duty holder",
     [G, confer("cn", "N", "detect:list1", ("A", "B"), ("g",))], [("N", "detect:list1", T), ("N", "member", F), ("N", "duty", F)], None),
]
# ---- CC 4.5.4 "What the five lines give": a founding record refused whole ---------------------------------------------------
NS, UN, UH, DA = ("founding_duty_holder_not_signer", "founding_duty_holders_unnamed", "founding_duty_unheld",
                  "duty_holders_after_founding")
RN = ST.offer("rn", "N", "N", "registered", "N", "self", identity=("node",))                 # N is a node's key
RAG = ST.offer("rag", "AG", "AG", "registered", "AG", "self", identity=("agent",))           # AG is an agent's key
OB = ST.offer("ob", "AG", "O", "owner", "AG", "self", (), cosigners=("O",))                  # O owns AG
FN = lambda to, dh, co, **kw: ST.found("g", "A", to, dh, cosigners=co, **kw)
ASK_NONE = [("A", "member", F), ("A", "moderate", F), ("B", "member", F)]
# (name, rows, the reason founding_refusal gives (None: the record stands), [(key, scope, stands)])
FOUNDING_CASES = [
    ("a listed member named a holder and it did not sign: refused whole, nobody seated",
     [FN(("A", "B", "C"), {"moderate": ("A", "C")}, ("B",))], NS, ASK_NONE + [("C", "member", F), ("C", "moderate", F)]),
    ("a key that is neither listed nor a signer named: refused whole", [FN(("A", "B"), {"moderate": ("A", "Z")}, ("B",))], NS, ASK_NONE),
    ("a duty named by an unsigned holder in a second entry: refused whole",
     [FN(("A", "B", "C"), {"moderate": ("A",), "review": ("C",)}, ("B",))], NS, ASK_NONE),
    ("a signer the record does not list is named beside a listed one: the entry seats it nothing, the record stands",
     [FN(("A", "B"), {"moderate": ("A", "Z")}, ("B", "Z"))], None,
     [("A", "moderate", T), ("Z", "moderate", F), ("Z", "member", F), ("B", "member", T)]),
    ("a signer the record does not list is its only holder: nobody holds moderate, refused (founding_duty_unheld)",
     [FN(("A", "B"), {"moderate": ("Z",)}, ("B", "Z"))], UH, ASK_NONE),
    ("several listed persons sign and it names none: refused whole", [FN(("A", "B"), {}, ("B",))], UN, ASK_NONE),
    ("three sign and it names none: refused whole", [FN(("A", "B", "C"), {}, ("B", "C"))], UN, ASK_NONE),
    ("an entry that names nobody is naming none", [FN(("A", "B"), {"moderate": ()}, ("B",))], UN, ASK_NONE),
    ("one person signs and names none: it holds every declared duty, the record stands",
     [FN(("A",), {}, ())], None, [("A", "member", T), ("A", "moderate", T)]),
    # (that the one signer then holds every duty, where the record lists another key too, is the text's and not asked here:
    # lone_founding reads a record that lists one key; see the report)
    ("one person signs, another is listed and signs nothing, and it names none: the record is not refused",
     [FN(("A", "B"), {}, ())], None, [("A", "member", T), ("B", "member", F)]),
    ("a declared duty held by nobody: refused whole (founding_duty_unheld)",
     [FN(("A", "B"), {"moderate": ("A",)}, ("B",), duties=("review",))], UH, ASK_NONE),
    ("the same record with the declared duty held: it stands",
     [FN(("A", "B"), {"moderate": ("A",), "review": ("B",)}, ("B",), duties=("review",))], None,
     [("A", "moderate", T), ("B", "review", T), ("B", "moderate", F), ("A", "review", F)]),
    ("moderate, which every record declares, held by nobody: refused (founding_duty_unheld)",
     [FN(("A", "B"), {"review": ("A",)}, ("B",))], UH, ASK_NONE),
    ("one person signs, declares a duty and names the other duty only: refused (the exemption is for naming none)",
     [FN(("A",), {"moderate": ("A",)}, (), duties=("review",))], UH, ASK_NONE),
    ("one person signs and declares a duty, naming none: it holds every declared duty",
     [FN(("A",), {}, (), duties=("review",))], None, [("A", "moderate", T), ("A", "review", T)]),
    ("a node's key named: the entry concludes nothing, the other holder seats",
     [RN, FN(("A", "B"), {"moderate": ("A", "N")}, ("B",), names=("rn",))], None,
     [("A", "moderate", T), ("N", "moderate", F), ("N", "member", F), ("B", "member", T)]),
    ("a node's key is moderate's only holder: the entry concludes nothing and moderate is unheld, refused",
     [RN, FN(("A", "B"), {"moderate": ("N",)}, ("B",), names=("rn",))], UH, ASK_NONE),
    ("a node's key named and signing: still no holder (it concludes nothing for that entry)",
     [RN, FN(("A", "B", "N"), {"moderate": ("A", "N")}, ("B", "N"), names=("rn",))], None,
     [("A", "moderate", T), ("N", "moderate", F)]),
    ("an agent's key whose owner signed: its entry is read, the record stands",
     [RAG, OB, FN(("A", "O", "AG"), {"moderate": ("A", "AG")}, ("O", "AG"), names=("rag", "ob"))], None,
     [("A", "moderate", T), ("O", "member", T), ("A", "member", T)]),
    ("an agent's key whose owner did not sign: the entry concludes nothing, the other holder seats",
     [RAG, OB, FN(("A", "B", "AG"), {"moderate": ("A", "AG")}, ("B", "AG"), names=("rag", "ob"))], None,
     [("A", "moderate", T), ("AG", "moderate", F)]),
    ("an agent's key with no owner held and the owner unseen: the entry concludes nothing",
     [RAG, FN(("A", "B", "AG"), {"moderate": ("A", "AG")}, ("B", "AG"), names=("rag",))], None,
     [("A", "moderate", T), ("AG", "moderate", F)]),
    ("an agent's key whose owner did not sign is moderate's only holder: refused (founding_duty_unheld)",
     [RAG, OB, FN(("A", "B", "AG"), {"moderate": ("AG",)}, ("B", "AG"), names=("rag", "ob"))], UH, ASK_NONE),
    ("an agent's key whose owner signed but it did not: refused (founding_duty_holder_not_signer)",
     [RAG, OB, FN(("A", "O", "AG"), {"moderate": ("A", "AG")}, ("O",), names=("rag", "ob"))], NS, ASK_NONE),
    ("CC 4.5.13 Roles: an `infra:*` name in `duties` declares no duty, so nobody need hold it: the record stands",
     [FN(("A", "B"), {"moderate": ("A",)}, ("B",), duties=("infra:serve",))], None, [("A", "moderate", T), ("B", "member", T)]),
    ("CC 4.5.13 Roles: one person signs and its list carries an `infra:*` name: it holds moderate and no seat of that name",
     [FN(("A",), {}, (), duties=("infra:detect",))], None, [("A", "moderate", T), ("A", "infra:detect", F)]),
    ("CC 4.5.13 Roles: a list with an `infra:*` name and a real duty: only the duty is declared, and it must be held",
     [FN(("A", "B"), {"moderate": ("A",)}, ("B",), duties=("infra:serve", "review"))], UH, ASK_NONE),
    ("a record with no duty_holders field at all (the older presentation): it stands as before, members and no duty",
     [ST.found("g", "A", ("A", "B", "C"), None, cosigners=("B", "C"))], None,
     [("A", "member", T), ("B", "member", T), ("C", "member", T), ("A", "moderate", F)]),
    ("a founding row of scope duty with no map: every key it names is a duty holder, as before",
     [ST.found("g", "A", ("A", "B"), None, cosigners=("B",), scope="duty")], None,
     [("A", "duty", T), ("B", "duty", T)]),
]
# a later version of a community record that carries `duty_holders`: (name, rows, the version's id, concludes)
_V = lambda **kw: ST.offer("v2", "A", (), "record", OBJ, "group", ("g",), head=("g",), policy=None,
                           cosigners=("B",), counted="member", **kw)
_F2 = ST.found("g", "A", ("A", "B"), {"moderate": ("A",)}, cosigners=("B",))
VERSION_CASES = [
    ("a later version that carries duty_holders is refused (duty_holders_after_founding)",
     [_F2, _V(duty_holders=(("moderate", ("A",)),))], "v2", F),
    ("a later version that carries the field empty is refused too (it carries it)", [_F2, _V(duty_holders=())], "v2", F),
    ("the same version carrying no such field concludes", [_F2, _V()], "v2", T),
]


# CC 4.5.13 Roles: the duties a record declares are "read from the record's first version alone. A later version that states
# another list adds no duty and drops none." (name, rows, the duties declared over g): the founding row's list and `moderate`
_DV = lambda i, **kw: ST.offer(i, "A", (), "record", OBJ, "group", ("g",), head=("g",), policy=None, cosigners=("B",), counted="member", **kw)
_DF = ST.found("g", "A", ("A", "B"), {"moderate": ("A",), "review": ("B",)}, cosigners=("B",), duties=("review",))
DECLARED_CASES = [
    ("a later version states another list: it adds none", [_DF, _DV("v2", duties=("review", "audit"))], ("moderate", "review")),
    ("a later version states a list without the first's duty: it drops none", [_DF, _DV("v2", duties=())], ("moderate", "review")),
    ("two later versions: the first version's list still stands", [_DF, _DV("v2", duties=("audit",)), _DV("v3", duties=("slash",))],
     ("moderate", "review")),
    ("an `infra:*` name and a roster word in the first list declare nothing",
     [ST.found("g", "A", ("A", "B"), {"moderate": ("A",)}, cosigners=("B",), duties=("infra:serve", "member", "agent", "audit"))],
     ("moderate", "audit")),
]


def declared_read(rows, plant=None):
    with planted(plant):
        return tuple(ST.declared({r["id"]: r for r in rows}, OBJ))


def founding_reason(rows):
    g = next(r for r in rows if r["id"] == "g")
    P = [q for q in rows if q["id"] in g["names"]]
    return ST.founding_refusal(g, P)


# a key's kind is asked of the row that places it (KEY_KIND.md 5f): a founding record reads the keys of its entries by their own words in the
# record's own past. (name, the rows of that past, the record, the reason). A record of a key that is held and that the founding record does
# not have in its past changes nothing there
HELD_CASES = [
    ("a node's record in the founding record's past: its entry concludes nothing, the other holder seats", [RN],
     FN(("A", "B"), {"moderate": ("A", "N")}, ("B",)), None),
    ("the same founding record without the node's record in its past, whatever is held: N is a key like another, and it did not sign", [],
     FN(("A", "B"), {"moderate": ("A", "N")}, ("B",)), NS),
    ("a node's record in the past, N the only moderate holder: unheld", [RN], FN(("A", "B"), {"moderate": ("N",)}, ("B",)), UH),
    ("the same without the record in the past: an entry that did not sign", [], FN(("A", "B"), {"moderate": ("N",)}, ("B",)), NS),
    ("an agent's record and its owner's binding in the past, the owner signing: the entry stands", [RAG, OB],
     FN(("A", "O", "AG"), {"moderate": ("A", "AG")}, ("O", "AG")), None),
    ("the same, the owner not signing: the entry concludes nothing, A holds moderate", [RAG, OB],
     FN(("A", "B", "AG"), {"moderate": ("A", "AG")}, ("B", "AG")), None),
    ("an agent's record in the past, the agent the only moderate holder and its owner not signing: unheld", [RAG, OB],
     FN(("A", "B", "AG"), {"moderate": ("AG",)}, ("B", "AG")), UH),
    ("the same without the agent's record in the past: the key signed, and holds the duty as a person's", [],
     FN(("A", "B", "AG"), {"moderate": ("AG",)}, ("B", "AG")), None),
]


# the public reading of a founding record: (name, rows of the record and what it names, the reading)
READING_CASES = [
    ("several persons sign and the record carries no duty_holders member: it stands, no moderator named",
     [ST.found("g", "A", ("A", "B", "C"), None, cosigners=("B", "C"))], (ST.STANDS_NO_MODERATOR, None)),
    ("one person signs, no member: plain stands (it holds every duty)", [ST.found("g", "A", ("A",), None)], (ST.STANDS, None)),
    ("one person signs and lists another who does not: plain stands", [ST.found("g", "A", ("A", "B"), None)], (ST.STANDS, None)),
    ("several sign and the member names a moderator: stands", [ST.found("g", "A", ("A", "B"), {"moderate": ("A",)}, cosigners=("B",))], (ST.STANDS, None)),
    ("several sign and the member is present and names none: refused", [FN(("A", "B"), {}, ("B",))], (ST.REFUSED_FOUNDING, UN)),
    ("an unsigned holder: refused", [FN(("A", "B", "C"), {"moderate": ("A", "C")}, ("B",))], (ST.REFUSED_FOUNDING, NS)),
    ("a founding row of scope duty, no member: stands (the older presentation)", [ST.found("g", "A", ("A", "B"), None, cosigners=("B",), scope="duty")], (ST.STANDS, None)),
]


def held_reason(past, g):
    return ST.founding_refusal(g, list(past))


def version_concludes(rows, vid, plant=None):
    with table(None), planted(plant):
        S = CK.concluded(CK.kept(list(EW.opened(rows))), RULE)
        return bool(S.C[vid])


CASES += [(n, rows, asks, None) for n, rows, _, asks in FOUNDING_CASES]
FOUNDING_PLANTS = ("founding_reading_unread", "founding_refusals_unread", "not_signer_unread", "unnamed_unread", "unheld_unread", "later_version_unread",
                   "entry_node_unread", "entry_agent_owner_unread", "field_absent_refused", "declared_infra_kept", "declared_last_version")


def founding_hits(plant):
    """The founding cases a plant changes (the reason, the seats, or a later version's conclusion)."""
    hit = []
    with planted(plant):
        hit += [n for n, rows, want, asks in FOUNDING_CASES if founding_reason(rows) != want]
    hit += [n for n, rows, want, asks in FOUNDING_CASES if answers(rows, asks, None, plant) != [w for _, _, w in asks]]
    hit += [n for n, rows, vid, want in VERSION_CASES if version_concludes(rows, vid, plant) != want]
    hit += [n for n, rows, want in DECLARED_CASES if declared_read(rows, plant) != want]
    with planted(plant):
        hit += [n for n, rows, want in READING_CASES if ST.founding_reading(rows[0], []) != want]
        hit += [n for n, held, g, want in HELD_CASES if held_reason(held, g) != want]
    return hit


PLANTS = ("seat_recount_unread", "plain_fold", "duty_no_member", "duty_revives", "resign_keeps_duty", "member_cut_only", "duty_fold_unread", "holders_unread",
          "unsigned_seated", "scope_unread", "member_rule_duty_rooms_only",
          "unsigned_no_map", "duty_gate_off", "duty_gate_wrong_row", "own_duty_ungated", "lone_founder_unread",
          "gate_counted_any_duty", "declared_roster_kept",
          "head_any_row",         # (the heads ruling: `over` refused for every count, H2; a head is a counted change, H1)
          "left_offer_stands")
# the lone holder confers again on a key that accepted and then left (attacks.py's Hotel California): the first offer
# was consumed by the acceptance, so it is no standing offer, and the conferrer need not (and, under rule (2), an end
# of an ended seat being no end, cannot) withdraw it first (MUTATION left_offer_stands)
_HG = ST.offer("g", "A", "A", "duty", "@", "self")
_HK = ST.offer("mk", "A", "K", "member", OBJ, "group", ("g",), head=("g",), policy="community_invite", cosigners=("K",))
_HO = [ST.offer("o1", "A", "K", "moderate", OBJ, "self", ("mk",)), ST.accept("a1", "K", "o1"),
       ST.withdraw("wd1", "K", "a1"), ST.offer("o2", "A", "K", "moderate", OBJ, "self", ("wd1",)),
       ST.accept("a2", "K", "o2")]
CASES += [("the lone holder confers again on a key that accepted and left: the first offer was consumed, no standing "
           "offer blocks the second, and K holds moderate again", [_HG, _HK] + _HO, [("K", "moderate", T), ("K", "member", T)],
           None)]

# CC 4.5.5: "A deputy's edge names the edge it hangs from, its delegator's seat edge, in `refs.also.under`. A conferral of a seat
# names no row there, so a duty-scoped `delegates_to` that names one seats nobody." An offer over a community whose scope is a duty
# there and that states `under` concludes nothing, whoever signs it, accepted or not, the lone holder included. The ordinary
# conferral (no `under`) of the same scope, and a counted conferral, are as they were (MUTATION deputy_edge_seats)
_DG = ST.offer("g", "A", "A", "duty", "@", "self")
_DK = ST.offer("mk", "A", "K", "member", OBJ, "group", ("g",), head=("g",), policy="community_invite", cosigners=("K",))
_DL = ST.offer("ml", "A", "L", "member", OBJ, "group", ("mk",), head=("mk",), policy="community_invite", cosigners=("K", "L"))
_DASK = [("K", "moderate", F), ("K", "member", T)]
CASES += [
    ("CC 4.5.5: the lone holder's edge to a member, `under` its founding seat, seats nobody: the edge is no conferral of a seat",
     [_DG, _DK, ST.offer("e1", "A", "K", "moderate", OBJ, "seat", ("mk",), under="g"), ST.accept("ae", "K", "e1")], _DASK, None),
    ("CC 4.5.5: the same edge signed as the holder's own offer (`Conf::Own`) that states `under`: seats nobody",
     [_DG, _DK, ST.offer("e1", "A", "K", "moderate", OBJ, "self", ("mk",), under="g"), ST.accept("ae", "K", "e1")], _DASK, None),
    ("CC 4.5.5: the edge is read the same unaccepted, and a conferral of `duty` itself is no exception",
     [_DG, _DK, ST.offer("e1", "A", "K", "duty", OBJ, "seat", ("mk",), under="g")], [("K", "duty", F), ("K", "member", T)], None),
    ("CC 4.5.5 control: the lone holder's ordinary conferral, naming no `under`, seats the member",
     [_DG, _DK, ST.offer("e1", "A", "K", "moderate", OBJ, "self", ("mk",)), ST.accept("ae", "K", "e1")],
     [("K", "moderate", T), ("K", "member", T)], None),
    ("CC 4.5.5: a holder seated by an ordinary conferral cannot confer by an edge under it either: the second seat is nobody's",
     [_DG, _DK, _DL, ST.offer("e1", "A", "K", "moderate", OBJ, "self", ("ml",)), ST.accept("ae", "K", "e1"),
      ST.offer("e2", "K", "L", "moderate", OBJ, "seat", ("ae",), under="e1"), ST.accept("af", "L", "e2")],
     [("K", "moderate", T), ("L", "moderate", F), ("L", "member", T)], None),
    ("CC 4.5.5 control: a counted conferral that carries an `under` field it is not read by seats as it did",
     [_DG, _DK, ST.offer("e1", "A", "K", "moderate", OBJ, "group", ("mk",), head=("mk",), policy="duty_confer", counted="duty",
                         cosigners=("K",), under="g")], [("K", "moderate", T), ("K", "member", T)], None),
]
PLANTS += ("deputy_edge_seats",)
# What the kernel does where the one duty holder, elected or founding, confers a further duty (`takedown`) on itself and on
# another member by its own signature (its ordinary conferral, as the lone holder: CC 4.5.4 (iv)); stated, no rule changed: both
# seats stand, the holder's own and the member's, and the holder stays the lone `moderate` holder, so the next such conferral
# is the lone holder's too. The elected holder and the founding holder alike
_TK = lambda who, to, names: [ST.offer("t1", who, who, "takedown", OBJ, "self", (names,)), ST.accept("at1", who, "t1"),
                              ST.offer("t2", who, to, "takedown", OBJ, "self", ("at1",)), ST.accept("at2", to, "t2")]
CASES += [
    ("the elected moderator, the one holder, confers takedown on itself and on another member by its own signature: both seats stand",
     GV + ELECT("cd", "B", ("la",)) + _TK("B", "C", "cd"),
     [("B", "moderate", T), ("B", "takedown", T), ("C", "takedown", T), ("C", "member", T), ("A", "takedown", F)], None),
    ("the founding moderator, the one holder, does the same: both seats stand",
     [ST.found("g", "A", ("A", "B", "C"), {"moderate": ("A",)}, cosigners=("B", "C"))] + _TK("A", "C", "g"),
     [("A", "moderate", T), ("A", "takedown", T), ("C", "takedown", T), ("C", "member", T), ("B", "takedown", F)], None),
]

# r81 B2 (the r87 attack at the roster): A, the lone moderate holder, confers moderate on C (dc1), and A and C, the
# grown body, confer a license on Y at dc1 (gy); A alone, from the old past, confers moderate on B (dc2), concurrent
# with gy. Re-counted against gy, dc2 is no lone holder's act (the body is {A, C} there), so B holds nothing, and A
# and B's withdrawal of C's duty resting on dc2 decides nothing (MUTATION lone_regrowth_unread)
# (five members: a withdrawal counted `duty` is read by the members' recall too, CC 4.5.13, and A and B, two of the
# four members besides C, are not that count; with three members they would be, and C would end by it)
_BG = ST.found("g", "A", ("A", "B", "C", "D", "E"), {"moderate": ("A",)}, cosigners=("B", "C", "D", "E"))
_BDC1, _BDA1 = ST.offer("dc1", "A", "C", "moderate", OBJ, "self", ("g",)), ST.accept("da1", "C", "dc1")
_BGY = ST.offer("gy", "A", ("Y",), "license", OBJ, "group", ("da1",), head=("dc1",), cosigners=("C",), counted="duty")
_BDC2, _BDA2 = ST.offer("dc2", "A", "B", "moderate", OBJ, "self", ("g",)), ST.accept("da2", "B", "dc2")
_BWCU = ST.unseat("wcu", "A", "C", "moderate", OBJ, "group", ("da1", "da2", "gy"), head=("gy", "dc2"), cosigners=("B",),
                  counted="duty", policy="duty_withdraw")
CASES += [
    ("r81 B2: A's later lone conferral dc2, concurrent with the grown body's counted act gy, is re-counted against it "
     "and fails: B holds no moderate, and A and B's withdrawal of C's resting on it removes nobody",
     [_BG, _BDC1, _BDA1, _BGY, _BDC2, _BDA2, _BWCU], [("A", "moderate", T), ("C", "moderate", T), ("B", "moderate", F)],
     None),
    ("r81 B2c with no gy: A's two lone conferrals are one batch, and A and B's withdrawal of C's duty stands",
     [_BG, _BDC1, _BDA1, _BDC2, _BDA2, dict(_BWCU, names=("da1", "da2"), head=("dc1", "dc2"))],
     [("A", "moderate", T), ("C", "moderate", F), ("B", "moderate", T)], None),
]
# the re-count on growth's counted arm (attack-r r95 f5 Q8, at the roster): A, B and C hold moderate; A, B and C seat D
# and E concurrently (dde, counted, at g); A and B confer moderate on F from g (2 of 3, but 2 of 5 over the grown
# body): re-counted at the newest changes it fails, and F holds nothing (MUTATION counted_recount_unread)
_G3 = ST.found("g", "A", ("A", "B", "C", "D", "E", "F"), {"moderate": ("A", "B", "C")}, cosigners=("B", "C", "D", "E", "F"))
_DDE = ST.offer("dde", "A", ("D", "E"), "moderate", OBJ, "group", ("g",), head=("g",), cosigners=("B", "C", "D", "E"),
                counted="duty", policy="duty_confer")
_DF = ST.offer("df", "A", "F", "moderate", OBJ, "group", ("g",), head=("g",), cosigners=("B", "F"), counted="duty",
               policy="duty_confer")
CASES += [
    ("the re-count on growth, counted: A and B confer moderate on F from g, concurrent with the held counted seating of D "
     "and E; over the grown body A and B are 2 of 5, so F holds nothing", [_G3, _DDE, _DF],
     [("D", "moderate", T), ("E", "moderate", T), ("F", "moderate", F)], None),
    ("and with dde in df's past (df names it), df is counted at the grown body as made: 2 of 5 refuses it at once",
     [_G3, _DDE, dict(_DF, names=("dde",), head=("dde",))], [("F", "moderate", F)], None),
    ("control: with no concurrent growth A and B (2 of 3) seat F", [_G3, _DF], [("F", "moderate", T)], None),
]
# the deciding body's growth only (the narrowing, check_acts and check_count_heads): A, the lone holder, confers
# moderate on B and on C by two concurrent counted rows at g: the same deciding voice's conferrals of a duty are one
# batch, no growth against each other, and both seat (MUTATION growth_any_body: re-counted against each other, both fail)
_LG = ST.found("g", "A", ("A", "B", "C"), {"moderate": ("A",)}, cosigners=("B", "C"))
_CB = ST.offer("cb", "A", "B", "moderate", OBJ, "group", ("g",), head=("g",), cosigners=("B",), counted="duty",
               policy="duty_confer")
_CC = ST.offer("cc", "A", "C", "moderate", OBJ, "group", ("g",), head=("g",), cosigners=("C",), counted="duty",
               policy="duty_confer")
CASES += [
    ("the lone holder's two concurrent counted conferrals of moderate (B, C) are one batch: both seat",
     [_LG, _CB, _CC], [("B", "moderate", T), ("C", "moderate", T)], None),
]
PLANTS += ("lone_regrowth_unread", "counted_recount_unread", "growth_any_body")
# the ruling of 2026-12-01 (CC 2.7.7, 2.7.8): one body's concurrent COUNTED changes by the same deciding voices at the
# same head are one batch, each read at the head it names (re-counted against each other,
# n even none stand, n odd all stand). A's self roster, founded by A alone, with n adds each signed by A and cosigned by
# the device it adds.
_SG = ST.offer("g", "A", ("A",), "self", "@", "self")
def _sadd(i, k, head=("g",), co=()):
    return ST.offer(i, "A", k, "self", OBJ, "group", tuple(head), head=tuple(head), policy="self_roster_add",
                    counted="self", cosigners=tuple(co) + (k,))
for _n in (1, 2, 3, 4):
    CASES += [
        ("A's %d concurrent adds of the same device D to its self roster are one batch: D stands" % _n,
         [_SG] + [_sadd("o%d" % i, "D") for i in range(_n)], [("A", "self", T), ("D", "self", T)], None),
        ("A's %d concurrent adds of distinct devices to its self roster are one batch: all stand" % _n,
         [_SG] + [_sadd("o%d" % i, "D%d" % i) for i in range(_n)],
         [("A", "self", T)] + [("D%d" % i, "self", T) for i in range(_n)], None),
    ]
# the same voices at a DIFFERENT head: not a batch (an add at A's later head is the change; the row from behind is
# re-counted against it, r97 B6); the answers are the ones read before the ruling, whichever reading is in force
_SD1 = _sadd("o1", "D1")
_SD2 = _sadd("o2", "D2", head=("o1",), co=("D1",))     # at A's later head, with D1 (now seated) signing
CASES += [
    ("a row at a later head is no batch with one at g: D1 at g, D2 at o1 (a later head of A's, D1 signing): each read at "
     "its own head, all stand (as before the ruling)",
     [_SG, _SD1, _SD2], [("A", "self", T), ("D1", "self", T), ("D2", "self", T)], None),
]
# different voice sets at one head (the r95 shape): re-counted against each other, unchanged by the ruling. A, B and C
# hold moderate; {A,B} seat D and {B,C} seat E, both from g: neither stands (the answer for two siblings; three siblings
# by pairs all stand, four none: the alternation the ruling leaves for different voice sets, reported to the CC)
_G6 = ST.found("g", "A", ("A", "B", "C", "D", "E"), {"moderate": ("A", "B", "C")}, cosigners=("B", "C", "D", "E"))
def _vc(i, k, voices):
    return ST.offer(i, voices[0], k, "moderate", OBJ, "group", ("g",), head=("g",), cosigners=tuple(voices[1:]) + (k,),
                    counted="duty", policy="duty_confer")
CASES += [
    ("different voice sets at one head are not a batch: {A,B} seating D and {B,C} seating E are re-counted (unchanged)",
     [_G6, _vc("x1", "D", "AB"), _vc("x2", "E", "BC")], [("D", "moderate", F), ("E", "moderate", F)], None),
]
# (no planted fault for the batch of counted changes of a list: a list's change is judged at its own past, D11, so the batch
# no longer decides one; the cases above stay)


@contextlib.contextmanager
def table(name):
    """Read under persist's table (HOLDS.duty = ("member",)); the default table otherwise."""
    saved = ST.HOLDS["duty"]
    if name == "persist":
        ST.HOLDS["duty"] = PERSIST_HOLDS
    try:
        yield
    finally:
        ST.HOLDS["duty"] = saved


@contextlib.contextmanager
def planted(plant):
    saved = set(ST.MUT)
    if plant:
        ST.MUT.add(plant)
    try:
        yield
    finally:
        ST.MUT.clear(); ST.MUT |= saved


def _law(rows):
    return "text" if any(r.get("lockread") for r in rows) else ST.LAW_LOCK[-1]


def answers(rows, asks, tab=None, plant=None, arrive=False):
    ST.LAW_LOCK.append(_law(rows))
    try: return _answers(rows, asks, tab, plant, arrive)
    finally: ST.LAW_LOCK.pop()


def _answers(rows, asks, tab=None, plant=None, arrive=False):
    with table(tab), planted(plant):
        S = CK.arrive(EW.opened(list(rows)), RULE) if arrive else CK.concluded(CK.kept(list(EW.opened(rows))), RULE)
        Q = ST.Seats(S)
        return [Q.stands(k, s, OBJ) for k, s, _ in asks]


def orders(rows):
    """Every order of the rows above the founding one; a fixed sample of 300 where there are more than six."""
    tail = rows[1:]
    if len(tail) <= 6:
        return itertools.permutations(tail)
    rnd = random.Random(len(tail))
    out = [tail, tail[::-1]]
    for _ in range(298):
        p = list(tail); rnd.shuffle(p); out.append(p)
    return out


def deputy():
    """A deputy's edge is no seat: conferral_end.py's own case answers as it is written there."""
    c = next(c for c in CE.CASES if c[0] == "deputy")
    got = CE.answers(c[2], **dict(c[3]))
    return [] if all(got.get(x) == {"counted": cnt, "in_force": frc, "rule": rule} for x, (cnt, frc, rule) in c[4].items()) \
        else ["conferral_end deputy: %s" % got]


# every counted row and every seat's end of these cases names the newest counted changes over the room in its own
# past (H1, H4, the heads ruling of 2026-11-26): what a signer that holds its own past writes
# (the review of #54's cases name a wrong head on purpose: only their seats' ends are rewritten)
CASES = [(c[0], ST.honest(c[1], None if "review of #54" not in c[0] else {r["id"] for r in c[1] if r["kind"] == "withdraw"}))
         + tuple(c[2:]) for c in CASES]


# the Constitution's ruling on the batch (r98): A and B (2 of the 3 moderators) seat D and E at g (dde); A, B and C
# then confer slash on A at dde (c2, a counted change after g, 3 of 5); later A and B seat F, G, H and I at g again
# (syb, naming only g). (name, rows, reader, asks): a reader is read through its line (seat.reader_state)
_R10 = ST.found("g", "A", tuple("ABCDEFGHIR"), {"moderate": ("A", "B", "C")}, cosigners=tuple("BCDEFGHIR"))
_RDDE = ST.offer("dde", "A", ("D", "E"), "moderate", OBJ, "group", ("g",), head=("g",), cosigners=("B", "D", "E"),
                 counted="duty", policy="duty_confer")
_RC2 = ST.offer("c2", "A", "A", "slash", OBJ, "group", ("dde",), head=("dde",), cosigners=("B", "C"), counted="duty",
                policy="duty_confer")
_RSYB = ST.offer("syb", "A", ("F", "G", "H", "I"), "moderate", OBJ, "group", ("g",), head=("g",),
                 cosigners=("B", "F", "G", "H", "I"), counted="duty", policy="duty_confer")
READER_CASES = [
    ("the batch, a reader past g: R took up c2 (its line has passed g), so syb at g is behind its line and void for it; "
     "the grown body stands", [_R10, _RDDE, _RC2, CK.row("ak", "ack", "R", ("c2",), room=OBJ, head=("c2",)), _RSYB],
     "R", [("D", "moderate", T), ("F", "moderate", F), ("I", "moderate", F)]),
    ("the batch, a fresh reader holding c2 (A and B's own later row): syb at g lacks it and is re-counted from behind c2, "
     "void; the grown body stands", [_R10, _RDDE, _RC2, _RSYB], None,
     [("D", "moderate", T), ("A", "slash", T), ("F", "moderate", F), ("I", "moderate", F)]),
    ("the batch, the residual: a fresh reader holding nothing later by A or B reads dde and syb at g as one batch "
     "(the stated head-rule cost)", [_R10, _RDDE, _RSYB], None,
     [("D", "moderate", T), ("F", "moderate", T), ("I", "moderate", T)]),
]
# attack-r's M3: A and B seat D and E at g (dde); A, B and D seat F at g (dff). D's conferral fails its re-count
# against F's growth (2 of 4), so D holds nothing, and F's seat is read over that result: its re-count with D's seat
# void reads A and B, 2 of the 3 at g, and F holds (the re-counts read to a fixed point agree: no seat on a voice the
# reading does not seat)
_M3G = ST.found("g", "A", tuple("ABCDEF"), {"moderate": ("A", "B", "C")}, cosigners=tuple("BCDEF"))
_M3DDE = ST.offer("dde", "A", ("D", "E"), "moderate", OBJ, "group", ("g",), head=("g",), cosigners=("B", "D", "E"),
                  counted="duty", policy="duty_confer")
_M3DFF = ST.offer("dff", "A", "F", "moderate", OBJ, "group", ("g",), head=("g",), cosigners=("B", "D", "F"),
                  counted="duty", policy="duty_confer")
READER_CASES += [
    ("M3: the re-counts agree: D's seat fails against F's growth, and F's is read over that result and holds on A and B",
     [_M3G, _M3DDE, _M3DFF], None, [("D", "moderate", F), ("E", "moderate", F), ("F", "moderate", T)]),
]
# M3b (searched: random worlds of three and four conferrals at g, 200 drawn, 3 differed): each of D, E and F is seated at g
# by a counted conferral (d by B, e by C, f by A), and each re-count against the growth of the others reads a different
# body. One pass (each read over the rows as concluded) leaves F seated; read to a fixed point the later pass voids what
# the first one let stand, and F holds nothing (MUTATION recount_one_pass). The answers agree in every order of arrival.
_M3BD = ST.offer("d3", "B", "D", "moderate", OBJ, "group", ("g",), head=("g",), cosigners=("C", "D", "F"),
                 counted="duty", policy="duty_confer")
_M3BE = ST.offer("e3", "C", "E", "moderate", OBJ, "group", ("g",), head=("g",), cosigners=("A", "E", "F"),
                 counted="duty", policy="duty_confer")
_M3BF = ST.offer("f3", "A", "F", "moderate", OBJ, "group", ("g",), head=("g",), cosigners=("B", "D", "F"),
                 counted="duty", policy="duty_confer")
CASES += [
    ("M3b: the re-counts read to a fixed point: a second pass voids F's seat, which the first left",
     [_M3G, _M3BD, _M3BE, _M3BF], [("D", "moderate", F), ("E", "moderate", T), ("F", "moderate", F)], None),
]
READER_CASES += [
    ("B10 (the Constitution's rule 2): A's later acknowledgement of dde, a row it signed naming a head newer than g, "
     "makes A and B's late row at g their self-fork: F to I are not seated",
     [_R10, _RDDE, CK.row("ka", "ack", "A", ("dde",), room=OBJ, head=("dde",)), _RSYB], None,
     [("D", "moderate", T), ("F", "moderate", F), ("I", "moderate", F)]),
    ("B11: and B's later post naming dde, the same", [_R10, _RDDE, CK.row("pb", "post", "B", ("dde",), room=OBJ), _RSYB],
     None, [("D", "moderate", T), ("F", "moderate", F), ("I", "moderate", F)]),
    ("B13 (ruled 2026-12-18): and A's withdrawal of a device's seating on its own list, a row that ends no seat "
     "(CC 3.3.6.4) and names dde, the same: it is still a row A signed naming a head newer than g",
     [_R10, _RDDE, ST.found("la", "A", ("A",), scope="self"), ST.offer("oa2", "A", ("A2",), "self", "la", "self", ("la",)),
      ST.withdraw("wa", "A", "oa2", names=("dde",)), _RSYB], None,
     [("D", "moderate", T), ("F", "moderate", F), ("I", "moderate", F)]),
    ("B13 control: the same withdrawal naming nothing of the room is no row on it: the batch is one (the residual)",
     [_R10, _RDDE, ST.found("la", "A", ("A",), scope="self"), ST.offer("oa2", "A", ("A2",), "self", "la", "self", ("la",)),
      ST.withdraw("wa", "A", "oa2"), _RSYB], None,
     [("D", "moderate", T), ("F", "moderate", T), ("I", "moderate", T)]),
    ("B9 (the residual, as ruled): a reader that acknowledged only dde, a change AT g, reads syb at g as its sibling and "
     "the batch as one, until it acknowledges anything newer than g",
     [_R10, _RDDE, CK.row("ak", "ack", "R", ("dde",), room=OBJ, head=("dde",)), _RSYB], "R",
     [("D", "moderate", T), ("F", "moderate", T), ("I", "moderate", T)]),
]
PLANTS += ("behind_grows", "ahead_changes_only", "seating_withdrawal_not_ahead", "recount_one_pass")


def reader_answers(rows, own, asks, plant=None, arrive=True):
    with planted(plant):
        S = CK.arrive(list(rows), RULE) if arrive else CK.concluded(CK.kept(list(rows)), RULE)
        Q = ST.Seats(ST.reader_state(S, own) if own else S, own=own)
        return [Q.stands(k, sc, OBJ) for k, sc, _ in asks]


def main():
    problems, n_orders = [], 0
    for name, rows, own, asks in READER_CASES:
        want = [w for _, _, w in asks]
        got = reader_answers(rows, own, asks, arrive=False)
        if got != want:
            problems.append("%s: got %s, expected %s" % (name, got, want))
        for p in orders(rows):
            n_orders += 1
            if reader_answers([rows[0]] + list(p), own, asks) != got:
                problems.append("%s: order %s differs" % (name, [r["id"] for r in p]))
                break
    for name, rows, asks, tab in CASES:
        want = [w for _, _, w in asks]
        got = answers(rows, asks, tab)
        if got != want:
            problems.append("%s: got %s, expected %s" % (name, got, want))
        for p in orders(rows):
            n_orders += 1
            if answers([rows[0]] + list(p), asks, tab, arrive=True) != got:
                problems.append("%s: order %s differs" % (name, [r["id"] for r in p]))
                break
    problems += deputy()
    for name, rows, want, asks in FOUNDING_CASES:
        got = founding_reason(rows)
        if got != want: problems.append("%s: reason %s, expected %s" % (name, got, want))
    for name, rows, want in READING_CASES:
        if ST.founding_reading(rows[0], []) != want: problems.append("%s: reading %s, expected %s" % (name, ST.founding_reading(rows[0], []), want))
    for name, rows, want in DECLARED_CASES:
        if declared_read(rows) != want: problems.append("%s: declared %s, expected %s" % (name, declared_read(rows), want))
    for name, held, g, want in HELD_CASES:
        if held_reason(held, g) != want: problems.append("%s: reason %s, expected %s" % (name, held_reason(held, g), want))
    for name, rows, vid, want in VERSION_CASES:
        if version_concludes(rows, vid) != want: problems.append("%s: concludes %s, expected %s" % (name, not want, want))
        for p in orders(rows):
            n_orders += 1
            if version_concludes([rows[0]] + list(p), vid) != want: problems.append("%s: order differs" % name); break
    caught = 0
    for plant in PLANTS:
        hit = [name for name, rows, asks, tab in CASES if answers(rows, asks, tab, plant) != [w for _, _, w in asks]]
        hit += [name for name, rows, own, asks in READER_CASES
                if reader_answers(rows, own, asks, plant, arrive=False) != [w for _, _, w in asks]]
        caught += bool(hit)
        print("  plant %-18s %s" % (plant, "caught by %d cases, first: %s" % (len(hit), hit[0]) if hit else "NOT CAUGHT"))
        if not hit:
            problems.append("plant %s not caught" % plant)
    for plant in FOUNDING_PLANTS:
        hit = founding_hits(plant)
        caught += bool(hit)
        print("  plant %-18s %s" % (plant, "caught by %d cases, first: %s" % (len(hit), hit[0]) if hit else "NOT CAUGHT"))
        if not hit:
            problems.append("plant %s not caught" % plant)
    for p in problems:
        print(p)
    print("RESULT: %s: %d cases, %d answers, %d orders, %d of %d planted breaks caught"
          % ("ok" if not problems else "%d problems" % len(problems), len(CASES), sum(len(a) for _, _, a, _ in CASES), n_orders, caught, len(PLANTS) + len(FOUNDING_PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
