"""
window.py: a window as rows.

    open      row p opens the window. It names the head it is counted over, and (for an eviction) its target.
    answer    a row naming p that says something the window's table counts: approve, object, confirm, answered, for,
              against (a ballot on the act proposed: `for`, or `against`, the same row with the other choice).
    receipt   a key with the concluder's seat signs that it holds p, stating its own instant.
              "Inside the window" is what the landing has in its past and the receipt has not, so a receipt
              with a row of the target in its past would put that row before the window. A row that has one, beyond
              what the opener itself has in its past, is no receipt, and a landing naming it concludes nothing.
    landing   the same key names its receipt and the head it then holds, states its own instant and the outcome.

"Inside the window" is a relation between rows: in the past of the landing and not in the past of the receipt.
The duration is the concluder's own two instants (landing.at - receipt.at >= secs); no instant of one signer is
compared with another's. A landing is CONCLUDED iff its signer held the concluder's seat at the head p names, it
names its own receipt, and the outcome it states is the one the window's table gives over its own past. A landing
that states another outcome concludes nothing, for every reader, in every order.

The landing is a cut on p's slot. What is left open is a row that answers p (or, where the table asks for the
target's silence, any row the target signed) and is CONCURRENT with the landing. Three rules, all run:

    void      (i)   the cut voids it: the landing stands (cut.py, unchanged)
    contest   (ii)  any such row contests the landing: it does not count until a landing names both
    recount   (ii, narrowed) such rows are counted with the landing's past; the landing stands iff the table then
              gives the outcome it states, and is contested otherwise

A row that NAMES the landing is judged at the head it names under every rule: it came after and changes nothing.
Concurrency is the signer's own word: a key can always leave the landing unnamed.

Under recount two things bound that word.
    ended seat   a row of a key whose seat over the object was ended (a counting unseat, or a withdrawal of the offer
                 that seated it) is counted only if the ending row has it in its past (KERNEL.md section 6).
    standing     a landing that does not stand says nothing against a landing that does: the outcome is contested only
                 when no frontier landing stands, or two that stand state different outcomes.

The checkpoint (checkpoint.py) is NOT applied to a window's answers. A window protects one voice against the count,
and a checkpoint is made by the count: with it on, a majority voids a present moderator's timely answer by signing
counted rows that leave it unnamed (attacks.py, checkpoint_price). `outcome(..., checkpoint=True)` exists only to
show that witness.

The five windows are data (WINDOWS): the policy row of manifests/governance_policy.json, the clauses that close
the window at once, the clauses read at the close, and the default.

A clause is (value said, threshold, base, outcome). The bases:
    all               the window's counted scope at the opener's head
    others            the same, less the opener's signer: out of the voices and out of the size counted over (the
                      members' check: "a strict majority of the members seated at the head the act names, the
                      act's author apart"). Where the opener is a removal of an AI agent's key (an unseat marked
                      `agent`), the key it removes is apart too: an agent "acts under its own key and has no
                      vote", so in the lift of its own removal it is no voice and is not counted over, whether
                      the count is read with no landing, by a landing, or by the recount
    opener            the opener's signer alone
    ("stated", n)     the base `active` above k (CIRISConstitution#221): the caller's stated count, the census's figure
                      (CC 6.1.9), which the kernel takes and does not check. The voices are those of `all`; the size
                      counted over is n where n is larger than the members `all` reads, and never smaller (a caller
                      cannot shrink a base below the members the rows seat)
    any other word    that scope at the opener's head
The thresholds: "strict", "one", ("atleast", n, d, min), ("more", n, d, min), and
    ("voted", n, d, min, against)   more than n/d of the keys of the base that VOTED, and at least min voices: a key
                      voted if it said the clause's value or `against`. A silent key is not counted over.

A ballot (CIRISConstitution#221: the fallback vote): the answers a "voted" clause reads, its value and its `against`,
are a member's ballot of the family the window's table names (`ballot`; the fallback's is `ballot:moderation_action`,
`for` or `against`). One ballot a person, folded as `ballot:moderator` is: a voice whose ballots agree is one ballot,
and a voice whose unwithdrawn ballots disagree says nothing (the fold above, K.group "one"). A ballot its own
signer withdrew (a `withdraw` row naming it, CC 2.4.1.1 rule 1) is no ballot: a landing that counts it concludes
nothing, and a withdrawal concurrent with a landing is recounted with it, as an answer is. A withdrawal by any
other key withdraws nothing. One may conclude: seat.seat_rule concludes a withdrawal by any signer of the row it
names, a cosigner of the ballot included. What makes it no withdrawal of the ballot is the match on the ballot's own
signer here. Only a ballot is read so (the ruling on #221): an objection or an approval its signer withdrew is still
a voice. A withdrawn ballot stays withdrawn (ruling C2 on #221): a withdrawal of the withdrawal revives nothing,
and the way back is a new ballot.

The landing of the fallback and of the overturn is a signed row of the family that closes the self roster's lone
path (CC 3.3.6.4; the ruling on CIRISConstitution#221, W1: one landing family for every window): the receipt is a
`window:held` row and the landing a `window:landed` row, which states the outcome. The family names are the
caller's; nothing here reads them or checks a row's family (a receipt and a landing are the row kinds above).
The fallback's is signed by any member at the opener's head. The overturn's is signed by any member there but the
act's author (W2): a key no clause counts is no concluder of the window, so where every counted clause is over
`others` (author_apart) the opener's signer signs no receipt and no landing of it.

`halt_fuse` is the accord's halt as the Constitution rules it (2026-11-28, policy pin 85750784): its concluder is
`local`, each node's own fuse (halt_fuse_secs after its receipt) with no landing, so no receipt and no landing of it
concludes here; its opener `fires`, the act in force and no confirming voice. The confirmation is a strict majority of
the standing holders (the halting holder may confirm as anyone), read here as answers that say `confirm`: met at
once, with no landing. The lapse is the node's own clock, which is not read here. Before the ruling this table landed
by a holder and counted the halt as its holder's confirmation; that table is `holders@count`, built for a path: the
attack tests read the recount through a holder's landing on it.

A duty holder's single-signature answer (a value an at-once clause reads as "one" over a named scope, said by a
holder of that scope) is what that key said: a vote the same key also cast is moot, and does not make its answer
two things said.

An opener is a row of kind `open`, or a counted act that names a window (`window` on an unseat: a moderator's lone
removal of an agent's key, seat.py). Such an act is concluded by the seat's rule and the opener's together.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import seat as ST  # noqa: E402
import checkpoint as CP  # noqa: E402

CK, CUT, K, R = ST.CK, ST.CUT, ST.K, ST.R

# value said, threshold, over which base, outcome
WINDOWS = {
    # formal/self_roster, CC 3.3.6.4: a strict majority of the roster lands it at once (the proposer approves);
    # a strict majority of the others refuses it; alone it lands at the close, and only if the target was silent
    # The proposer may withdraw its own open proposal: refused at once, unless a strict majority has already approved
    # (a count once met is final, so the approval is read first).
    "self_roster_evict": {"policy": "self_roster_evict", "counted": "self", "concluder": "self", "opener_says": "approve",
                          "at_once": (("approve", "strict", "all", "landed"), ("withdraw", "one", "opener", "refused"),
                                      ("object", "strict", "others", "refused")),
                          "silent": "refused", "at_close": (), "default": "landed",
                          # the target of a removal assents and only assents (the cell `target_voice: assent`, the default)
                          "target_apart": True, "target_assents": True},
    # the same policy for adding a key: the eviction's table without the target's silence
    "self_roster_add": {"policy": "self_roster_add", "counted": "self", "concluder": "self", "opener_says": "approve",
                        "at_once": (("approve", "strict", "all", "landed"), ("withdraw", "one", "opener", "refused"),
                                    ("object", "strict", "others", "refused")),
                        "silent": None, "at_close": (), "default": "landed"},
    # CC 4.5.13: a moderator answers within 48 h; on their absence the members act: "a strict majority of the members
    # who voted, never fewer than two voices" (data/governance_policy.tsv, moderation_action). A member's vote is a
    # ballot of `ballot:moderation_action` (CIRISConstitution#221): `for`, or `against` (a contrary voice is a vote
    # against); a silent member is not counted over. A moderator's answer is no vote. The landing is a signed row
    "moderation_fallback": {"policy": "moderation_action", "counted": "member", "concluder": "member", "opener_says": None,
                            "ballot": "ballot:moderation_action",
                            "at_once": (("answered", "one", "moderate", "answered"),),
                            "silent": None, "at_close": (("for", ("voted", 1, 2, 2, "against"), "all", "fallback"),), "default": "lapsed"},
    # CC 4.2.1.1: one holder fires at once; the holders' confirmation of the halt, a count (a strict majority). The
    # halted node's own fuse, on its own clock with no landing, is the node's and is not read here (the name misleads)
    # the ruling of 2026-11-28: concluder `local` (no landing concludes), opener_says `fires` (no voice)
    "halt_fuse": {"policy": "accord_halt", "counted": "holder", "concluder": "local", "opener_says": None,
                  "at_once": (("confirm", "strict", "all", "confirmed"),),
                  "silent": None, "at_close": (), "default": "lapsed"},
    # TEST AND REFERENCE ONLY, built for a path: a holders' count closed by a holder's landing, the halt as it was read
    # before the ruling (the halting holder's open counted as its confirmation). No policy row, no act and no binding
    # gives it (spec_of reads it by name only, and only where a check names it); no verdict path reads it. The attack
    # tests, check_key_view and check_rosters read the recount through it
    "holders@count": {"policy": "accord_halt", "counted": "holder", "concluder": "holder", "opener_says": "confirm",
                      "at_once": (("confirm", "strict", "all", "confirmed"),),
                      "silent": None, "at_close": (), "default": "lapsed"},
    # CC 4.5.13, the members' check: a duty holder's act takes effect at once and is itself the opener. "The act is
    # lifted when a strict majority of the members seated at the head the act names, the act's author apart, has
    # objected within the 48-hour window. ... The floor is two voices. The author's own objection is no voice, and the
    # author is not among the members the majority is taken of. Where the author is one of two members no lift is
    # possible." Short of that at the close it stands. So the base is `others`
    "moderation_overturn": {"policy": "moderation_overturn", "counted": "member", "concluder": "member", "opener": "moderate",
                            "opener_says": None, "at_once": (("object", ("more",) + ST.POLICY["moderation_overturn"][1:], "others", "lifted"),),
                            "silent": None, "at_close": (), "default": "stands"},
}
# CC 3.3.4, CC 3.3.6.4, CC 4.5.13 (the policy row `family_lone_admit`; the ruling of 2026-12-25): one member admits a person
# whose seat's keys are lost, after the family's window. The opener is the family's membership proposal; the held row and
# the landing are the PROPOSER's alone (any live device of the proposer: `proposer_concludes`, the landing's signer and
# its held row's signer one key); one objection by any other member, from any live device of theirs, refuses it at once,
# a withdrawn one included; at the close, with none, it lands. The length is the family's own (secs, per proposal:
# seat.lone_admit_secs), read by `elapsed` as every window's. Reached through spec_of (a proposal's table), no policy row
# of the pinned table gives it yet (so it is kept out of WINDOWS, which check_policy_spec compares to the rows).
FAMILY_WINDOWS = {}      # the tables of a proposal's windows (a membership proposal is no `window`-named opener): read through spec_of
FAMILY_WINDOWS["family_lone_admit"] = {"policy": "family_lone_admit", "counted": "member", "concluder": "member", "opener_says": None,
                                "proposer_concludes": True, "opener_body": True,
                                "at_once": (("raised", "one", "others", "refused"),),
                                "silent": None, "at_close": (), "default": "landed"}
# default_content above k (CIRISConstitution#221; the ruling: the base `active` is the caller's stated count). The
# self roster's lone path, read off the policy row: enact strictly more than 2/3 at once (the table's decider,
# enact_votes = 2*base//3 + 1; the Constitution's ruling of 2026-11-27: six need five, three need three; this read
# "at least 2/3" before), cancel 1/3 at the close, floor 1/3 at the close, never fewer than two voices (min_count,
# community); default refused (the leaf; cancelled is its meaning). Counted over ("stated", n): n = 20 here, the census's figure for a room of thirteen
# members
ACTIVE = 20
WINDOWS["default_content@active"] = {
    "policy": "default_content", "counted": "member", "concluder": "member", "opener_says": "approve",
    "at_once": (("approve", ("more", 2, 3, 2), ("stated", ACTIVE), "landed"),),
    "silent": None,
    "at_close": (("object", ("atleast", 1, 3, 2), ("stated", ACTIVE), "refused"),
                 ("approve", ("atleast", 1, 3, 2), ("stated", ACTIVE), "landed")),
    # the leaf: a landing states landed or refused (window:{state}); `cancelled` is what refused means for the row
    # (refused_means; the ruling of 2026-11-27 on the outcome words; this read `cancelled` before)
    "default": "refused"}
# the same with a stated count of five, fewer than the members a case seats: the size counted over is never smaller
WINDOWS["default_content@active@5"] = dict(
    WINDOWS["default_content@active"], at_once=(("approve", ("more", 2, 3, 2), ("stated", 5), "landed"),),
    at_close=tuple((v, h, ("stated", 5), o) for v, h, _, o in WINDOWS["default_content@active"]["at_close"]))
# stated counts of six and three, as many as the members: strictly more than 2/3, so six need five and three need three
for _n in (6, 3):
    WINDOWS["default_content@active@%d" % _n] = dict(
        WINDOWS["default_content@active"],
        at_once=tuple((v, h, ("stated", _n), o) for v, h, _, o in WINDOWS["default_content@active"]["at_once"]),
        at_close=tuple((v, h, ("stated", _n), o) for v, h, _, o in WINDOWS["default_content@active"]["at_close"]))
# stated counts past 32 bits: every target reads the same count (no cast truncates it)
for _n in (2 ** 32, 2 ** 32 + 13):
    WINDOWS["default_content@active@%d" % _n] = dict(
        WINDOWS["default_content@active"],
        at_once=tuple((v, h, ("stated", _n), o) for v, h, _, o in WINDOWS["default_content@active"]["at_once"]),
        at_close=tuple((v, h, ("stated", _n), o) for v, h, _, o in WINDOWS["default_content@active"]["at_close"]))
# two tables built to reach a path no policy row's table reaches, read by their cases only:
#   ballot@once      a ballot count met at once, with no landing: a ballot's withdrawal read on that path
#   proposal@others  a table counted over `others` whose opener is a proposer, not the subject of a judgment
WINDOWS["ballot@once"] = {"policy": "moderation_action", "counted": "member", "concluder": "member", "opener_says": None,
                          "at_once": (("for", ("voted", 1, 2, 2, "against"), "all", "carried"),), "silent": None,
                          "at_close": (), "default": "lapsed"}
WINDOWS["proposal@others"] = {"policy": "moderation_action", "counted": "member", "concluder": "member", "opener_says": None,
                              "at_once": (("object", ("more", 1, 2, 2), "others", "refused"),), "silent": None,
                              "at_close": (), "default": "landed"}
SECS = None
MUT = set()            # planted breaks, switched on by a check
BASES = ("all", "others", "opener")


def policy_table():
    """The governance policy table (data/governance_policy.json, the Constitution's manifests/governance_policy.json;
    policy pin 85750784)."""
    import json
    return json.load(open(os.path.join(ROOT, "data", "governance_policy.json"), encoding="utf-8"))

# ---- a window's table from its policy row --------------------------------------------------------------
class PolicyRefusal(Exception):
    """The row does not give a window's table. `reasons`: (cell, why, other) for every cell that stops it, sorted (the
    table names its cells, it does not order them), where why is
        unstated      the cell reads `unstated`
        unknown       a value this function does not read as a window
        disagrees     two cells of the row disagree (other: the second cell)
        no_window     the row carries no window (window_secs 0)
        not_a_window  the row's kind is a counted row, a ranked count or a tally, which no window table closes
        local         the row's close is each node's own and signs nothing (concluder `local`): no landing to judge
        no_cell       the spec needs what no column of the table states (other: what)
        caller        the cell needs what the caller states and did not (other: what)"""
    def __init__(self, reasons):
        self.reasons = sorted(set(reasons), key=lambda r: (r[0], r[1], r[2] or ""))
        super().__init__("; ".join("%s %s%s" % (c, w, " (%s)" % o if o else "") for c, w, o in self.reasons))


COUNTED_CELLS = ("count_set", "voice", "counted_at", "voices", "target_silent", "changes_set", "target_voice")
EXPLICIT_CELLS = ("concluder", "opener", "opener_says", "answer_words")
NOT_A_WINDOW = ("cosigned", "ranked", "tally")
LEAVES = ("held", "landed", "refused")       # window:{state} (CC 3.1.3): the only states a landing states
NONE = "—"


def whole(rule):
    """A fraction cell with both its numbers, the denominator not zero (one missing is no fraction the spec reads)."""
    n, d = rule.get("num"), rule.get("den")
    return isinstance(n, int) and isinstance(d, int) and not isinstance(n, bool) and d > 0


SELF_ROSTER_WINDOWS = ("self_roster_evict", "self_roster_add")
# the counted path's words and the window's, one vocabulary: an assent approves, a raise objects (the wire's words are
# `assent` and `raised`; the table's `approve` and `object`). A key that uses both says one thing, so counts once.
CANON = {"assent": "approve", "raised": "object"}


def spec_from_policy(row, table=None, active=None, seat=None, ticks_per_second=1):
    """The window table (WINDOWS' shape) one row of the policy table gives, every cell read and none defaulted
    but where the Constitution's text states it (cited below); or PolicyRefusal naming every cell that stops it.
    `table`: the policy table the row is of (min_count, window_classes); `active`: the base `active` where the row
    states no census figure: None, "within_k" (at most base_law.k members: the base is N, CC 4.5.13) or ("census", n)
    (CC 6.1.9); `seat`: where the count set names several seats (`self+key`), the one the object seats;
    `ticks_per_second`: the caller's instant units a second (the crate's argument; this model's instants are seconds,
    so 1): `secs` is window_secs times it.

    A two_path or mirror row gives a table; the cells:
        counted.count_set  the scope counted (the seat, of several); `-proposer` counts the others (Base others)
        concluder          a scope word of the count set: the counted scope; `-proposer`: any but the opener's
                           signer (author_apart, so the count set must exclude the proposer too); `local`: refused
        opener             the scope whose act opens it: the counted one (None), or another (a duty holder's act)
        opener_says        approve: the proposal is its signer's yes (CC 3.1.9.2); nothing: no voice
        answer_words       what an answer says: objection's assent and raised, a ballot's for and against
        outcome_words      the leaves a landing states (window:{state}: landed, refused)
        default_at_close   the leaf at the close with no count met
        comparison         enact, cancel, floor: more_than or at_least the fraction
        enact_rule         the yes word, over the base, `landed`; two_path: at once (at the close where irreversible),
                           at least min_count voices; mirror: at once, at least the floor's voices
        cancel_rule        the no word over cancel_over, `refused`: at once on the self corridor (CC 3.3.6.4, "A count
                           that is met"), at the close otherwise
        floor_rule         two_path with reverse_path: the yes word at the close, `landed` (left out where the default is
                           `landed` too); mirror voted_majority: a ballot's for over those who voted, at the close
        target_silent      yes: a row of the target inside the window gives `refused`; target_voice: target_votes
        base, stated_census  standing: the members; active: `active`; a stated census: Base stated
        corridor           min_count's key; `self` adds the proposer's withdrawal, `refused` at once (CC 3.3.6.4)
        window_secs        the length, which window_class must give too
    Carried and read for no spec cell: at_window (the text's description), landed_means and refused_means (what a
    leaf means for the row), cc_ref, model, status, note.
    Ruled 2026-11-28: accord_halt's concluder `local` (each node's own fuse, no landing: refused here, and the
    reference's halt_fuse concludes no landing either) and opener_says `fires` (no confirming voice); a counted row
    at the window stays open (at_window `dropped` is a storage note, read for nothing; a cosigned row is refused)."""
    t = table if table is not None else policy_table()
    why = []
    no = lambda cell, w, other=None: why.append((cell, w, other))
    c = row["counted"]
    val = lambda k: c[k]["value"]
    for k in COUNTED_CELLS:
        if val(k) == "unstated": no("counted." + k, "unstated")
    for k in EXPLICIT_CELLS:
        if row[k] == "unstated": no(k, "unstated")
    classes = t["window_classes"]
    if row["window_class"] not in classes: no("window_class", "unknown")
    elif classes[row["window_class"]] != row["window_secs"]: no("window_secs", "disagrees", "window_class")
    if row["window_secs"] == 0: no("window_secs", "no_window")
    for cell in ("enact", "cancel", "floor"):
        prose, rule = row[cell], row[cell + "_rule"]
        if (prose is None) != (rule["kind"] == "none"): no(cell, "disagrees", cell + "_rule")
        elif isinstance(prose, dict) and (rule["kind"] != "fraction" or (prose.get("num"), prose.get("den")) != (rule.get("num"), rule.get("den"))):
            no(cell, "disagrees", cell + "_rule")
    cmp = row["comparison"]
    for k in ("enact", "cancel", "floor"):
        if cmp.get(k) not in ("more_than", "at_least"): no("comparison." + k, "unknown")
    toks = val("count_set").split("-")
    incl, excl = toks[0].split("+"), toks[1:]
    if ("less" in row["standing_set"].replace(",", " ").split()) != bool(excl): no("counted.count_set", "disagrees", "standing_set")
    kind = row["kind"]
    if kind in NOT_A_WINDOW: no("kind", "not_a_window")
    elif kind not in ("two_path", "mirror"): no("kind", "unknown")
    if row["concluder"] == "local": no("concluder", "local")
    if kind not in ("two_path", "mirror") or row["concluder"] == "local":
        raise PolicyRefusal(why)
    # ---- a window: two_path or mirror
    words = row["outcome_words"]
    if not isinstance(words, list) or not words or any(w not in LEAVES for w in words): no("outcome_words", "unknown")
    words = words if isinstance(words, list) else []
    leaf = lambda w: w if w in words else no("outcome_words", "disagrees", "a clause's leaf %s" % w)
    default = row["default_at_close"]
    if default not in words: no("default_at_close", "disagrees", "outcome_words")
    # the seat: one of the count set's
    if len(incl) > 1:
        if seat is None: no("counted.count_set", "caller", "the seat the object counts, of the count set")
        elif seat not in incl: no("counted.count_set", "disagrees", "seat")
    elif seat is not None and seat != incl[0]: no("counted.count_set", "disagrees", "seat")
    scope = seat if seat in incl else incl[0]
    if any(e != "proposer" for e in excl): no("counted.count_set", "unknown")
    others = "proposer" in excl
    named = lambda w: w.split("-")[0] in incl or w.split("-")[0] == "+".join(incl)   # a scope word of the count set, or all of them (`self+key`: the seat the object counts)
    conc = row["concluder"]
    if not named(conc): no("concluder", "unknown")
    if conc.endswith("-proposer") != others: no("concluder", "disagrees", "counted.count_set")
    op = row["opener"]
    opener = None if named(op) else op
    if op in ("none", NONE): no("opener", "unknown")
    if val("voice") == "key" and row["corridor"] != "self": no("counted.voice", "disagrees", "corridor")
    elif val("voice") not in ("person", "key", "unstated"): no("counted.voice", "unknown")
    if val("counted_at") not in ("named", "act", "unstated"): no("counted.counted_at", "unknown")
    aw = row["answer_words"]
    aw = aw if isinstance(aw, list) else []
    voices = val("voices")
    if voices == "objection" and aw and set(aw) <= {"assent", "raised"}: yes_w, no_w = "assent", "raised"
    elif voices == "ballot" and len(aw) == 2 and set(aw) == {"for", "against"}: yes_w, no_w = "for", "against"   # two, distinct
    else:
        yes_w = no_w = None
        if voices != "unstated": no("counted.voices", "disagrees", "answer_words")
    if row["family"] in SELF_ROSTER_WINDOWS and "answer_words_unread" not in ST.MUT:
        yes_w, no_w = CANON.get(yes_w, yes_w), CANON.get(no_w, no_w)       # the one vocabulary (canon): the table speaks it too
    says = {"approve": yes_w, "nothing": None}.get(row["opener_says"], "?")
    if says == "?": no("opener_says", "unknown"); says = None
    # the base
    census = row["stated_census"]
    if census is not None:
        over = ("stated", census)
        if active is not None: no("base", "disagrees", "active")
    elif row["base"] == "standing":
        over = "all"
        if active is not None: no("base", "disagrees", "active")
    elif row["base"] == "active":
        over = "all"
        if active is None: no("base", "caller", "the census figure (CC 6.1.9), or within_k")
        elif active != "within_k": over = ("stated", active[1])
    else:
        over = "all"; no("base", "unknown")
    if others:
        if over != "all": no("counted.count_set", "disagrees", "base")
        over = "others"
    mc_ = t["min_count"].get(row["corridor"])

    def mc():
        if mc_ is None: no("corridor", "unknown")
        return mc_ or 0

    def frac(rule, comparison):
        n, d = rule.get("num"), rule.get("den")
        if comparison == "more_than":
            least = mc()
            return "strict" if (n, d) == (1, 2) and least <= 1 else ("more", n, d, least)
        return ("atleast", n, d, mc())
    at_once, at_close = [], []
    lone = row["corridor"] == "self"
    er, cr, fr = row["enact_rule"], row["cancel_rule"], row["floor_rule"]
    if kind == "two_path":
        if er["kind"] != "fraction" or not whole(er): no("enact_rule", "unknown")
        enact = (yes_w, frac(er, cmp["enact"]), over, leaf("landed"))
        if not row["irreversible"]: at_once.append(enact)
        if lone: at_once.append(("withdraw", "one", "opener", leaf("refused")))
        co = row["cancel_over"]
        if cr["kind"] == "fraction" and not whole(cr):
            no("cancel_rule", "unknown")
        elif cr["kind"] == "fraction":
            if co != "base": no("cancel_over", "disagrees", "cancel_rule")
            (at_once if lone else at_close).append((no_w, frac(cr, cmp["cancel"]), over, leaf("refused")))
        elif cr["kind"] == "strict_majority_of_others":
            if co != "others": no("cancel_over", "disagrees", "cancel_rule")
            elif over != "all": no("cancel_over", "disagrees", "base")
            (at_once if lone else at_close).append((no_w, "strict", "others", leaf("refused")))
        elif cr["kind"] != "none" or co != NONE: no("cancel_rule", "unknown")
        if row["irreversible"]: at_close.append(enact)
        if row["reverse_path"]:
            if fr["kind"] == "fraction" and whole(fr): floor = (yes_w, frac(fr, cmp["floor"]), over, leaf("landed"))
            elif fr["kind"] == "one_of_n": floor = (yes_w, "one", over, leaf("landed"))
            else:
                floor = None
                if fr["kind"] != "none": no("floor_rule", "unknown")
            if floor and default != "landed": at_close.append(floor)   # a floor that gives the default is no clause
    else:
        # a mirror: the act is in force and its window counts against it; the floor is the enact's least voices
        if cr["kind"] != "none": no("cancel_rule", "unknown")
        if er["kind"] == "strict_majority" and fr["kind"] == "voices" and isinstance(fr.get("count"), int):
            if len(aw) != 1: no("answer_words", "disagrees", "enact_rule")
            else: at_once.append((aw[0], ("more", 1, 2, fr["count"]) if cmp["enact"] == "more_than" else ("atleast", 1, 2, fr["count"]),
                                  over, leaf("landed")))
        elif er["kind"] == "role_at":
            # the ruling of 2026-11-28 (moderation_action): a holder of the role resolves the window by its own ballot,
            # `for` landed and `against` refused, at once (One over the role's holders at the opener's head); two
            # holders' ballots that disagree resolve nothing (table_outcome) and the window runs on to the members'
            # count, of which a member's ballot is a voice
            roles = er.get("roles") or []
            if len(roles) != 1 or er.get("count") != 1 or voices != "ballot": no("enact_rule", "unknown")
            else:
                at_once.append((yes_w, "one", roles[0], leaf("landed")))
                at_once.append((no_w, "one", roles[0], leaf("refused")))
            if fr["kind"] == "voted_majority" and voices == "ballot" and isinstance(fr.get("count"), int):
                at_close.append((yes_w, ("voted", 1, 2, fr["count"], no_w), over, leaf("landed")))
            else: no("floor_rule", "unknown")
        else:
            no("enact_rule", "unknown")
    silent = None
    if val("target_silent") == "yes":
        if val("changes_set") != "removes": no("counted.target_silent", "disagrees", "counted.changes_set")
        silent = leaf("refused")
    tv = val("target_voice") == "yes"
    if tv and val("changes_set") != "adds": no("counted.target_voice", "disagrees", "counted.changes_set")
    # `assent`: the target of a removal approves it and only approves (its raised counts for nothing, and a raised it withdrew
    # is no answer). `no` reads as before: the window counts the target's answers as any key's. `yes` stays the target of
    # an addition, a full voice.
    ta = val("target_voice") == "assent"
    if ta and val("changes_set") != "removes": no("counted.target_voice", "disagrees", "counted.changes_set")
    apart = ta
    if why:
        raise PolicyRefusal(why)
    out = {"policy": row["family"], "counted": scope, "concluder": scope, "opener_says": says,
           "at_once": tuple(at_once), "silent": silent, "at_close": tuple(at_close), "default": default,
           "target_votes": tv, "target_apart": apart, "target_assents": ta, "secs": row["window_secs"] * ticks_per_second}
    if opener is not None: out["opener"] = opener
    return out


# the members' moderation window is the row's own table (moderation_action, as the Constitution ruled it on
# 2026-11-28): a moderator's ballot resolves it at once, two that disagree resolve nothing, and the members' count runs
# at the close. The reference writes it no more; moderation_fallback, above, is the table before the ruling
def _row_table(fam, active=None):
    f = next(x for x in policy_table()["families"] if x["family"] == fam)
    return spec_from_policy(f, policy_table(), active)


WINDOWS["moderation_action"] = _row_table("moderation_action", "within_k")


# ---- the act binding: an opener's table through the acts table ------------------------------------------------------
FAMILIES = None    # set by a caller: (family, obj, seat) -> the family's table (spec_from_policy); read with the binding on


def bound_family(p, by):
    """The family the acts table binds opener p to: the act it proposes (`proposes`: act, scope class) over its
    object's kind (seat.policy_for). A `fixed` row names one family, and an opener stating another policy is bound to
    none; a `row` row takes the policy the opener states, if the act may take it. A family of `&` is no window."""
    kind = ST.kind_of(by, p.get("obj"))
    pr = p.get("proposes")
    if kind is None or pr is None: return None
    got = ST.policy_for(pr[0], pr[1], kind)
    if got is None: return None
    pols, choice = got
    stated = p.get("policy")
    if choice == "fixed" and len(pols) == 1 and stated in (None, pols[0]): name = pols[0]
    elif choice == "row" and stated in pols: name = stated
    else: return None
    return None if "&" in name else name


def spec_of(p, P):
    """An opener's table: with FAMILIES set and the binding on (seat.BOUND), the family the acts table binds it to;
    otherwise the table its window name names. A membership proposal's is the family's lone admission (lone_admit_spec)."""
    if p.get("kind") == "proposal": return lone_admit_spec(p, P)
    if FAMILIES is not None and ST.BOUND:
        by = {q["id"]: q for q in P}
        fam = bound_family(p, by)
        # the seat the object's founding row seats, for a row whose count set names several
        if fam is None: return None
        w = FAMILIES(fam, p["obj"], by.get(p["obj"], {}).get("scope"))
        return seat_scoped(w, p, P) if w is not None and fam in SELF_ROSTER_WINDOWS else w
    w = WINDOWS.get(p.get("window"))
    return seat_scoped(w, p, P) if w is not None and p.get("window") in SELF_ROSTER_WINDOWS else w


def lone_admit_spec(p, P):
    """The table of a membership proposal over a family: `family_lone_admit` with the window length of the family's roster
    version in force at the head the proposal names (seat.lone_admit_secs); none over any other object."""
    by = {q["id"]: q for q in P}
    if not ST.family_proposal(p, by): return None
    w = dict(FAMILY_WINDOWS["family_lone_admit"], secs=ST.lone_admit_secs(by, p))
    # MUTATIONS objection_majority (a strict majority of the others is asked), proposer_objects (the proposer's other devices
    # object too: the base is every member), assent_objects (an assent of another member stops it)
    if "objection_majority" in ST.MUT: w["at_once"] = (("raised", "strict", "others", "refused"),)
    if "proposer_objects" in ST.MUT: w["at_once"] = (("raised", "one", "all", "refused"),)
    if "assent_objects" in ST.MUT: w["at_once"] = w["at_once"] + (("assent", "one", "others", "refused"),)
    return w


def seat_scoped(w, p, P):
    """The table of a self-roster window, its counted scope, concluder and opener the seat the object counts: `self` over a
    person's roster, `key` over a voice's (CC 3.1.3.2). An agent's voice has no lone path: no table.
    MUTATION voice_scope_self: `self` over every roster."""
    if "voice_scope_self" in ST.MUT: return w
    g = next((q for q in P if q["id"] == p.get("obj")), None)
    if g is None: return w
    if g.get("scope") != "key": return w
    if ST.is_agent_voice({q["id"]: q for q in P}, g["id"]): return None
    return dict(w, counted="key", concluder="key")


def target_of(p):
    """The key a proposal acts on: an `open` row's `target`, or the one key an eviction `Unseat` removes (its `to`)."""
    t = p.get("target")
    if t is None and p["kind"] == "unseat" and len(p.get("to", ())) == 1: return p["to"][0]
    return t


def is_opener(r):
    """A row that opens a window: an `open` row, or a counted act (an unseat, an offer) that names a window: the one
    presentation of a self roster's eviction (an `Unseat`) and addition (an `Offer`)."""
    return r["kind"] in ("open", "proposal") or ((r["kind"] in ("unseat", "offer") or ST.family(r) in ST.LONE_ACTS) and r.get("window") in WINDOWS)


def secs(name):
    """The window's length, from the policy table."""
    global SECS
    if SECS is None:
        import json
        fam = json.load(open(os.path.join(ROOT, "data", "governance_policy.json"), encoding="utf-8"))["families"]
        SECS = {f["family"]: f["window_secs"] for f in fam}
    return SECS[WINDOWS[name]["policy"]]


# ---- rows ----------------------------------------------------------------------------------------------
def opener(id, signer, window, obj, head, target=None, names=()):
    return R(id, "open", signer, tuple(names) + tuple(h for h in head if h not in names), window=window, obj=obj,
             head=tuple(head), target=target, slot=("win", id))


def answer(id, signer, p, says, names=()):
    return R(id, "answer", signer, tuple(names) + ((p,) if p not in names else ()), of=p, says=says, on=(("win", p),))


def receipt(id, signer, p, at):
    return R(id, "receipt", signer, (p,), of=p, at=at)


def landing(id, signer, p, rec, says, at, names=()):
    return R(id, "landing", signer, tuple(names) + ((rec,) if rec not in names else ()), of=p, receipt=rec, says=says,
             at=at, cuts=(("win", p),))


# ---- the table -----------------------------------------------------------------------------------------
def canon(policy, answers):
    """The answers of a self roster's window with their words normalised (CANON); any other window's untouched.
    MUTATION answer_words_unread: only the table's own words are read."""
    if policy not in SELF_ROSTER_WINDOWS or "answer_words_unread" in ST.MUT: return answers
    return [dict(a, says=CANON.get(a.get("says"), a.get("says"))) if a.get("says") in CANON else a for a in answers]


def signed_by_(q, k):
    """Row q is a row of key k: k signed it, as signer or cosigner (a presented signer is no one's more than another's).
    MUTATION sign_of_life_signer: the presented signer alone."""
    return q["signer"] == k if "sign_of_life_signer" in ST.MUT else k in ST.signers(q)


def proposers(p):
    """The counted signers of an opener: every key that signed it, less the keys it is about (a newcomer's consenting signature
    is no proposer's, nor is the target of a removal). Who is presented as the row's signer never changes it. A plain `open` row
    has its one signer. MUTATION proposer_is_signer: the presented signer alone."""
    if "proposer_is_signer" in ST.MUT: return frozenset({p["signer"]})
    # the key BEING ADDED is no proposer: one who asks alone for an addition (its row carries their signature and the new
    # key's) can withdraw it until the count is met (D14b). MUTATION added_signer_counts: its signature is a second signer.
    got = ST.signers(p) - (frozenset() if "added_signer_counts" in ST.MUT else frozenset(p.get("to") or ())) \
        - ({p["target"]} if p.get("target") is not None else set())
    return frozenset(got) or frozenset({p["signer"]})


def table_outcome(spec, p, answers, inside, base, elapsed):
    """The outcome the table gives. answers: rows answering p; inside: rows read for the target's silence;
    base(name) -> the keys counted; elapsed: whether the concluder's two instants span the window."""
    answers = canon(spec.get("policy"), answers)
    # the key view (seat.KEY_VIEW): an answer counts only where its signer's signature on it counts by the end rule
    # (MUTATION window_key_view_unread: every answer counts)
    kv = ST.KEY_VIEW[-1]
    if kv is not None and "window_key_view_unread" not in ST.MUT:
        answers = [a for a in answers if kv(a["id"], a["signer"])]
    # a removal's target: its answers are no voice, but its assent where the row reads `target_voice: assent` (the value its
    # table counts yes over `all`); its raised counts for nothing (MUTATIONS window_target_raised_counts: read as any key's;
    # window_target_assent_unread: its assent counted for nothing)
    tgt_ = target_of(p)
    if spec.get("target_apart") and tgt_ is not None:
        yes_w = next((v for v, how, over, out in spec["at_once"] if over == "all" and out == "landed"), None)
        cancel_w = {v for v, how, over, out in spec["at_once"] if over == "others"}
        said_ = {a["says"] for a in answers if a["signer"] == tgt_}
        if yes_w in said_ and said_ & cancel_w and "window_both_ways_unread" not in MUT:
            answers = [a for a in answers if a["signer"] != tgt_]     # a key that answers both ways says nothing
        keep = lambda a: a["signer"] != tgt_ or (spec.get("target_assents") and a["says"] == yes_w
                                                       and "window_target_assent_unread" not in MUT)
        answers = [a for a in answers if keep(a) or "window_target_raised_counts" in MUT]
    prop = prop_keys = proposers(p)
    tv = {target_of(p)} if spec.get("target_votes") else set()   # the joiner's own yes is a voice of the floor (CC 3.1.3.2)
    # an answer is its person's (ruled on CIRISConstitution#224: one voice however many live keys sign): a key that is
    # no member answers for the member it is a live key of (seat.person_for); a key with no person stays as it signed,
    # and is no voice of any base. Two answers of one person that differ say two things, and so nothing.
    rows = getattr(base, "rows", None)
    machines = frozenset()
    if rows is not None and "persons_unread" not in ST.MUT and not ST.keys_counted(rows, p["obj"]):
        # one member and one voice per person: the bases by person, each answer its signer's person (rep_of; a key that
        # counts as none answers for nobody), the opener its own person
        # the LINK from a device to its person is read from every row held; the END of a key is read at the past of the row its
        # voice is on (the answer's own past, the opener's own), and a base's members read no end (seat.link_rows)
        key_base, NONE, past_ = base, ("no person",), getattr(base, "past", None)
        # (whose a seat is, is read at the row that gives it, as every count of the room reads it: seat._member_rep)
        # a key that a row has seated in this room as a machine signs here as itself, whatever list names it (seat.machine_seated;
        # KEY_KIND.md 5b). The seating is read like an end, at a row's own past: for a base at the past of the head the request names,
        # for a voice at the past of the row the voice is on (ST.rep_at). So an answer signed before the seating stands
        room_ = p["obj"] if past_ is not None else None
        held_ = {q["id"] for q in rows}                                # (a head the request names and the reader does not hold is in no past)
        head_near = None if room_ is None else [q for q in rows if any(q["id"] == h or (h in held_ and past_(q["id"], h))
                                                                       for h in p.get("head", ()))]
        def base(name):
            # a family's lone admission: the others are the members but the PROPOSER'S PERSON, whichever of their keys signed the
            # proposal (MUTATION lone_exclusion_by_key: only the signing key is left out)
            if name == "others" and spec.get("proposer_concludes") and "lone_exclusion_by_key" not in ST.MUT:
                return ST.as_persons(key_base("all"), rows, p["obj"], room_, head_near) - prop
            return ST.as_persons(key_base(name), rows, p["obj"], room_, head_near)
        base.raw = lambda name: base(name) if name == "others" and spec.get("proposer_concludes") and "lone_exclusion_by_key" not in ST.MUT \
            else ST.as_persons(key_base.raw(name), rows, p["obj"], room_, head_near)
        rep_row = lambda x, k: ST.rep_at(rows, past_, x.get("id"), k, room=room_) or (NONE, k)
        # the answers of a key the room has seated as a machine: no voice of a count, and none of a member's (KEY_IN_ROOM.md 3, 4); a duty it holds itself speaks
        machines = frozenset(a["signer"] for a in answers if room_ is not None and "machine_uses_member_seat" not in ST.MUT and ST.machine_here(
            rows, [q for q in rows if past_(q["id"], a["id"])], room_, a["signer"]))
        answers = [dict(a, signer=rep_row(a, a["signer"]), key=a["signer"]) for a in answers]
        tv = {rep_row(p, t) for t in tv}
        prop = frozenset(rep_row(p, k) for k in prop_keys)
        p = dict(p, signer=rep_row(p, p["signer"]), key=p["signer"])
    # the opener's own withdrawal: its signer read as the opener is, a key of no person as itself (no voter needed;
    # MUTATION opener_withdrawal_voter: a key of no person withdraws nothing)
    own = (lambda k: not (isinstance(k, tuple) and k[:1] == (("no person",),))) if "opener_withdrawal_voter" in ST.MUT \
        else (lambda k: True)
    # the proposer's withdrawal works only where exactly one counted voice signed the proposal; with two or more, one signer's
    # withdrawal does nothing (F4, D14). MUTATION withdraw_any_signer: any signer withdraws
    counted_prop = prop if "added_signer_counts" in ST.MUT else (prop & base("all") if len(prop) > 1 else prop)
    one_voice = len(counted_prop) == 1 or "withdraw_any_signer" in ST.MUT
    # the opener's own: the person it was at its opener row, or the very key (it may have ended its key since: still its own)
    # (MUTATION opener_withdrawal_by_key: only the very key that signed the proposal, so another live device of the
    # opener's person withdraws nothing)
    is_op = (lambda a: a.get("key", a["signer"]) in prop_keys) if "opener_withdrawal_by_key" in ST.MUT else \
        (lambda a: a["signer"] in prop or ("key" in a and a["key"] in prop_keys))
    withdrawn = one_voice and any(is_op(a) and own(a["signer"]) and a["says"] == "withdraw" for a in answers)
    heard = [a for a in answers if a["signer"] in base("all") | base.raw("moderate") | tv
             and not (is_op(a) and a["says"] == "withdraw")]
    # a duty holder's single-signature answer is what that key said: its vote is moot
    duty = {value: over for value, how, over, _ in spec["at_once"] if how == "one" and over not in BASES}
    acted = {a["signer"] for a in heard if a["says"] in duty and a["signer"] in base.raw(duty[a["says"]])}
    if "vote_beside_answer" in MUT: acted = set()
    said = K.group([a for a in heard if a["signer"] not in acted or a["says"] in duty], "signer", "one", "says")
    if spec["opener_says"]:                                                # every counted signer's signature is a yes
        for s_ in (prop if len(prop) == 1 or "proposer_is_signer" in MUT else prop & base("all")): said.setdefault(s_, spec["opener_says"])
    # each voice of a count needs a key of its own (seat.own_key_each): for one answer, the persons that can each be given a different key from among those they gave it by.
    # The keys are the answers' own, and the opener's signers' for what their signature says
    gave = {(a["signer"], a["says"], a.get("key", a["signer"])) for a in heard}
    if spec["opener_says"] and rows is not None and "key" in p:
        gave |= {(rep_row(p, k), spec["opener_says"], k) for k in prop_keys}
    def voices_for(value, among):
        """The persons of `among` whose answer is `value`, each by a key of its own."""
        mine = {s for s, v in said.items() if v == value and among(s)}
        pairs = {(s, k) for s, w, k in gave if s in mine and w == value}
        return ST.own_key_each(pairs) | (mine - {s for s, _ in pairs})
    def count_met(value, how, over, floor=False):
        if over == "opener": return withdrawn if value == "withdraw" else any(said.get(s_) == value for s_ in prop)
        stated = over[1] if isinstance(over, tuple) and over[0] == "stated" else None
        if stated is not None and "stated_truncates" in MUT: stated %= 2 ** 32   # MUTATION: a 32-bit cast of the count
        # the voices of the stated base are the members at the head (MUTATION stated_voices_others: the opener apart)
        if stated is not None: over = "others" if "stated_voices_others" in MUT else "all"
        # a count (a fraction, a floor) leaves the agents out; a clause one holder's act resolves reads them
        keys = voice = base.raw(over) if how == "one" else base(over)
        if (how != "one" or over in BASES) and "scope_keeps_agents" not in MUT: voice = voice - machines
        # MUTATION overturn_whole_roster: the opener's signer is no voice and is still counted over
        if over == "others" and "overturn_whole_roster" in MUT: keys = base("all")
        # the size counted over: the stated count, never fewer than the members at the head
        # (MUTATION stated_shrinks: the stated count read even where it is smaller)
        size = len(keys) if stated is None else (stated if "stated_shrinks" in MUT else max(stated, len(keys)))
        yes = len(voices_for(value, lambda s: s in voice or (floor and s in tv and value == "approve")))
        if isinstance(how, tuple):               # a threshold read off the policy table
            kind, num, den, least = how[:4]      # ("atleast", n, d, min): >= max(min, ceil(n*N/d)); ("more", n, d, min): > n/d and >= min
            if kind == "voted":                  # ("voted", n, d, min, against): > n/d of those of the base who voted, and >= min
                no = len(voices_for(how[4], lambda s: s in voice))
                return yes * den > num * (yes + no) and yes >= least
            if kind == "atleast": return size > 0 and yes >= max(least, -(-num * size // den))   # nothing is met by nobody
            return size > 0 and yes * den > num * size and yes >= least     # never over an empty base, as seat.met
        return yes >= 1 if how == "one" else size > 0 and 2 * yes > size
    # two holders' acts that disagree resolve nothing (the ruling of 2026-11-28: concurrent moderator ballots for and
    # against are contested, and the window runs on): a clause one holder's act resolves over a named scope is read only
    # where no other such clause over that scope, with another outcome, is met too (MUTATION holders_disagree_unread)
    met_once = [(value, how, over, out) for value, how, over, out in spec["at_once"] if count_met(value, how, over)]
    ones = lambda o: {out for _, how, over, out in met_once if how == "one" and over == o and over not in BASES}
    for value, how, over, out in met_once:
        if how == "one" and over not in BASES and len(ones(over)) > 1 and "holders_disagree_unread" not in MUT: continue
        return out
    if not elapsed: return "open"
    # any row the target signed inside the window refuses the lone path, an assent among them (CC 3.3.6.4: "any row of the
    # target refuses"; MUTATION window_assent_no_row: an assent is no such row)
    if "window_assent_no_row" in MUT:
        yes_w = next((v for v, how, over, out in spec["at_once"] if over == "all" and out == "landed"), None)
        inside = [x for x in inside if not (x["kind"] == "answer" and CANON.get(x.get("says"), x.get("says")) == yes_w)]
    if spec["silent"] and any(signed_by_(q, target_of(p)) for q in inside): return spec["silent"]
    for value, how, over, out in spec["at_close"]:
        if count_met(value, how, over, floor=True): return out
    return spec["default"]


def _base(rows, past, p, spec=None):
    spec = spec if spec is not None else WINDOWS[p["window"]]
    cache = {}
    def base(name):
        if name not in cache:
            scope = spec["counted"] if name in ("all", "others") else name
            # a count of the room is by person: an agent's key is no voice and is not counted over (seat.counted_keys); the
            # key a lone removal removes is an agent's, so it is apart from the lift of its own removal
            # in no count means out of the base for every scope a clause reads, `moderate` included (the ruling of
            # 2026-11-25; MUTATION scope_keeps_agents: a named scope keeps its agents)
            m = ST.members_at(rows, past, p["obj"], p["head"], scope) if name not in ("all", "others") and "scope_keeps_agents" in MUT \
                else ST.counted_keys(rows, past, p["obj"], p["head"], scope)[0]
            # a person's device list, or a voice's list of room keys: less each key whose own revocation is in the past of the request
            # (seat.list_revoked, the one reading; MUTATION window_list_revoked_unread)
            if "window_list_revoked_unread" not in ST.MUT:
                if ("dead",) not in cache:            # read once for the request, and only where some row is a key's own end
                    cache[("dead",)] = ST.list_revoked([q for q in rows if past(q["id"], p["id"])], p["obj"],
                                                       {q["id"]: q for q in rows}) if ST.own_ends_in(rows) else frozenset()
                m = m - cache[("dead",)]
            cache[name] = m - proposers(p) if name == "others" else m
        return cache[name]

    def raw(name):
        """The keys a clause one holder's act resolves (`one`) reads over a named scope: its holders, agents
        included (an agent acts under its seat by the acts one signature resolves; the ruling of 2026-11-25)."""
        if name in ("all", "others", "opener") or "one_leaves_agents" in MUT: return base(name)
        if ("raw", name) not in cache:
            # read at the head the opener names (CC 3.2 (iii), R3b, ruled 2026-12-17): a holder's laying down that the head does
            # not have in its past ends no answer it gave (MUTATION duty_holders_read_now: every row held is read)
            at_head = rows if "duty_holders_read_now" in MUT else \
                [q for q in rows if any(q["id"] == h or past(q["id"], h) for h in p["head"])]
            cache[("raw", name)] = ST.members_at(at_head, past, p["obj"], p["head"], name)
        return cache[("raw", name)]
    base.raw = raw
    base.rows = rows
    base.past = past
    return base


def elapsed(landing_, rec, p, spec=None):
    """The concluder's own two instants span the window. With either instant missing it has not elapsed. A table built
    from its row carries its own length (`secs`)."""
    a, b = landing_.get("at"), rec.get("at")
    # MUTATION lone_missing_instant_passed: a family's lone admission with an instant missing reads as run
    if "lone_missing_instant_passed" in ST.MUT and spec is not None and spec.get("proposer_concludes") and (a is None or b is None): return True
    if "day_always_passed" in ST.MUT: return a is not None and b is not None     # MUTATION: the window's length is read as passed
    n = spec["secs"] if spec is not None and "secs" in spec else secs(p["window"])
    return a is not None and b is not None and a - b >= n


def ballot_words(spec):
    """The words a ballot says: the value and the `against` of each clause counted over those who voted."""
    return {w for value, how, _, _ in spec["at_once"] + spec["at_close"] if isinstance(how, tuple) and how[0] == "voted"
            for w in (value, how[4])}


def unwithdrawn(spec, answers, rows):
    """The answers less each ballot its own signer withdrew by a row among `rows` (CIRISConstitution#221: one ballot a
    person, folded as `ballot:moderator`; a withdrawal of one's own row, CC 2.4.1.1 rule 1)."""
    if "ballot_withdrawal_unread" in MUT: return answers
    answers = canon(spec.get("policy"), answers)
    # MUTATION any_word_withdrawn: every answer is read as withdrawn, not only a ballot
    words = ballot_words(spec) if "any_word_withdrawn" not in MUT else {a["says"] for a in answers}
    # a withdrawn objection to a family's lone admission still stops that proposal (the ruling of 2026-12-25; MUTATION
    # lone_objection_withdrawal_read: it is no objection)
    if spec.get("proposer_concludes") and "lone_objection_withdrawal_read" in ST.MUT:
        words = words | {c[0] for c in spec["at_once"] if c[2] == "others"}
    if spec.get("target_assents") and "window_objection_withdrawal_unread" not in MUT:
        words = words | {c[0] for c in spec["at_once"] if c[2] == "others"}     # `assent`: a raised its signer withdrew is no answer
    # a cosigner's withdrawal of a ballot concludes (seat.seat_rule reads every signer of the row); it is no withdrawal
    # of the ballot: only the ballot's own signer's is (MUTATION withdrawal_id_only: the id alone matched)
    own = (lambda x: None) if "withdrawal_id_only" in MUT else (lambda x: x["signer"])
    ws = [w for w in rows if w["kind"] == "withdraw"]
    if "withdrawal_revives" in MUT:                 # MUTATION: a withdrawal its signer withdrew withdraws nothing
        gone = {(w["target"], w["signer"]) for w in ws}
        ws = [w for w in ws if (w["id"], w["signer"]) not in gone]
    if "withdrawal_id_only" in MUT or "ballot_back_by_key" in MUT:      # MUTATION ballot_back_by_key: only the key that signed the ballot takes it back
        wd = {(w["target"], own(w)) for w in ws}
        return [a for a in answers if a["says"] not in words or (a["id"], own(a)) not in wd]
    # taken back by the party that signed it, from any live device of a person, each row read at its own past (ST.same_author); a key the room has
    # seated as a machine takes back only its own (KEY_IN_ROOM.md 3)
    at = {}
    for w in ws: at.setdefault(w["target"], []).append(w)
    if not any(a["id"] in at for a in answers): return answers
    by = {q["id"]: q for q in list(rows) + list(answers)}
    past = ST._past_in(list(by.values()))
    before = lambda x, y: past(x["id"], y["id"])
    return [a for a in answers if a["says"] not in words or not any(ST.same_author(by, before, w, a) for w in at.get(a["id"], ()))]


def author_apart(spec):
    """No clause counts the opener's signer: every counted clause is over `others` (the members' check). The author is
    then no concluder of the window (CIRISConstitution#221, W2). The assumption: a table every counted clause of which is
    over `others` is a judgment of its opener's signer (the overturn's act opens its own window, so its signer is the
    act's author). Nothing ties the opener to an act: a table over `others` whose opener is a proposer and not the
    subject also leaves the opener's signer no concluder (a case below shows it)."""
    if "author_concludes" in MUT or spec.get("proposer_concludes"): return False
    over = [c[2] for c in spec["at_once"] + spec["at_close"] if c[2] != "opener"]
    return bool(over) and all(o == "others" for o in over)


def voices_of(answers, p, past):
    """The answers that are voices: an approval that has the proposer's withdrawal in its past approves nothing."""
    answers = canon(p.get("window"), answers)
    word = "approve"
    wd = [a["id"] for a in answers if a["signer"] in proposers(p) and a["says"] == "withdraw"] if len(proposers(p)) == 1 \
        or "withdraw_any_signer" in ST.MUT else []
    return [a for a in answers if not (a["says"] == word and any(past(w, a["id"]) for w in wd))]


def seated_in(r, P, past, heads, obj, scope):
    """seated, for the holders of `scope` over obj at the heads: a member's seat is a person's, any other (a duty) the very key's that holds it."""
    ms = ST.members_at(P, past, obj, heads, scope)
    return seated(r, P, past, ms, obj, frozenset() if scope in ("member", "founder") else ms)


def seated(r, P, past, ms, obj, duty=frozenset()):
    """Whether the signer of row `r` is one of the seated `ms` for a count over `obj`: by KEY over a device list or a voice's key
    list (a count of keys); by PERSON over a room (the seats there are persons): any live device of a seated person, the link read
    from every row held and the end at `r`'s own past (seat.link_rows; R3b). A key that counts as no person is no one.
    MUTATION window_room_by_key: the key itself, over a room too."""
    if "window_room_by_key" in MUT or ST.keys_counted(P, obj): return r["signer"] in ms
    me = ST.rep_at(P, past, r["id"], r["signer"], room=obj)
    near = [q for q in P if q["id"] == r["id"] or past(q["id"], r["id"])]
    # a key the room has seated as a machine sits there by a duty it holds itself (`duty`, of the seats `ms`) and by no member's seat, also one that names it
    # (KEY_IN_ROOM.md 3; MUTATION machine_uses_member_seat)
    if "machine_uses_member_seat" not in ST.MUT and ST.machine_here(P, near, obj, r["signer"]): return me is not None and r["signer"] in duty
    return me is not None and me in ST.as_persons(ms, P, obj, obj, near)


def same_person(a, b, P, past, room=None):
    """Whether rows `a` and `b` are signed as one person (each read at its own past), a key of no person as itself. `room`: the room
    of the window, where a key the room has seated as a machine signs as itself (seat.machine_seated)."""
    pa, pb = (ST.rep_at(P, past, x["id"], x["signer"], room=room) or ("no person", x["signer"]) for x in (a, b))
    return pa == pb


def answers_of(rows, p):
    """The answers to opener p among `rows`: those that name it. MUTATION lone_objection_any_proposal: for a family's
    membership proposal, those that name any proposal for the same person (an objection stops every one)."""
    if "lone_objection_any_proposal" in ST.MUT and p.get("kind") == "proposal":
        ids = {q["id"] for q in rows if q["kind"] == "proposal" and q.get("obj") == p.get("obj") and q.get("to") == p.get("to")}
        return [a for a in rows if a["kind"] == "answer" and a.get("of") in ids]
    # the opener's own withdrawal of its row is an answer that says `withdraw`, whichever way it is written: "the proposal is its own row" (CC 3.3.6.4, "The
    # proposer's own withdrawal"); one by any other key "is no voice". MUTATIONS plain_withdrawal_unread (only an answer row that says so), plain_withdrawal_any
    # (whoever signs it)
    mine = [] if "plain_withdrawal_unread" in MUT else [dict(w, kind="answer", of=p["id"], says="withdraw") for w in rows if w["kind"] == "withdraw"
            and w.get("target") == p["id"] and (w["signer"] in ST.signers(p) or "plain_withdrawal_any" in MUT)]
    return list(K.sel(rows, kind="answer", of=p["id"])) + mine


def lone_concluder(r, p, P, past):
    """Row `r` (a held row or a landing) is a family's PROPOSER's: signed by a member at the head the proposal names, as the
    person (any live device) that signed the proposal (MUTATION any_member_concludes: any member there)."""
    return seated_in(r, P, past, p["head"], p["obj"], "member") and (
        "any_member_concludes" in ST.MUT or same_person(r, p, P, past, p.get("obj")))


def rule_why(r, P, past):
    """rule, telling a row that waits from one that concludes nothing: True, False, or ("waits", x) (seat.seat_rule_why).
    A window row reads its concluded ancestors, which no arrival changes, so it waits only where the seat's rule does:
    a row that is no window row, or an opener that is an offer or an unseat."""
    k = r["kind"]
    if k not in ("open", "answer", "receipt", "landing") and not is_opener(r):
        return ST.seat_rule_why(r, P, past)
    if is_opener(r) and k != "open":
        w = ST.seat_rule_why(r, P, past)
        if w is not True: return w
    return bool(rule(r, P, past))


@ST.judging
def rule(r, P, past):
    """The conclusion rule: window rows here, every other row by seat.seat_rule."""
    k = r["kind"]
    if k not in ("open", "answer", "receipt", "landing") and not is_opener(r):
        return ST.seat_rule(r, P, past)
    by = {q["id"]: q for q in P}
    # CC 4.5.13, the lock: a window:held or window:landed row of any window of the room but the fallback on a report has the lock in its causal past
    # and concludes nothing, `community_locked` (seat.window_class; an invitation proposed before the lock does not land after it)
    if k in ("receipt", "landing") and ST.lock_blocks(r, P, past, by): return False
    # an answer to a held row that opens no window is no window row, and the seat rule reads it: a device's assent to a
    # plain change of its person's list (CC 3.3.6.4: every other roster key votes by an answer row) is told from an
    # objection inside a one-day request by the row it answers (MUTATION answer_by_kind: every answer row is a
    # window's, so that assent concludes nothing and the change never lands where a window's rows are read too)
    if k == "answer" and "answer_by_kind" not in MUT and r.get("of") in by and (not is_opener(by[r["of"]]) or
            by[r["of"]]["kind"] == "proposal" and not ST.family_proposal(by[r["of"]], by)):     # (only a family's proposal opens a window)
        return ST.seat_rule(r, P, past)
    # a membership proposal concludes as the seat rule says (its vouch is read where it is used: admission, the lone landing)
    if k == "proposal": return bool(ST.seat_rule(r, P, past))
    if is_opener(r):
        w = spec_of(r, P)                                      # the opener's signer holds the opener's scope, by default the counted one
        if w is None: return False
        if k != "open" and not ST.seat_rule(r, P, past): return False     # an act that opens its own window: validly made, by the seat
        # a duty holder's lone act (quarantine, slash, takedown) opens the members' overturn window on its own duty:
        # the seat rule has read that duty (seat.lone_act_rule)
        if ST.family(r) in ST.LONE_ACTS: return True
        # an opening names the newest counted changes over its object in its own past, and is counted there (H1;
        # MUTATION window_opener_old_head: an opening at an older head is read there)
        if k == "open" and "window_opener_old_head" not in ST.MUT \
                and ST.newer_head_in_past(r.get("head", ()), None, P, past, r["obj"], ST.signers(r)): return False
        scope = ST.removing_standing({q["id"]: q for q in P}, r["obj"]) if w.get("opener") == "moderate" else w.get("opener", w["counted"])
        # a deputy's act opens the window on the seat it hangs from (CC 4.5.4: "A deputy does every act a holder does alone, within the scope of its edge"): its
        # signer holds no seat, so the opener's seat is asked of the act (seat.deputy_act_reason), as the seat rule asks it. MUTATION deputy_opener_unread
        if w.get("opener") == "moderate" and "deputy_opener_unread" not in MUT and r.get("under_edge") is not None \
                and ST.deputy_act_reason(r, P, past, r["obj"], r.get("head", ()), scope) is None: return True
        # over a list of keys any counted signer of the opener that is on the list opens it: who is presented as its signer changes nothing (`proposers`). MUTATION
        # opened_by_presented: the presented signer alone
        if "opened_by_presented" not in MUT and ST.keys_counted(P, r["obj"]) and proposers(r) & ST.members_at(P, past, r["obj"], r["head"], scope): return True
        return seated_in(r, P, past, r["head"], r["obj"], scope)
    p = by.get(r["of"])
    if p is None or not is_opener(p): return False
    if k == "answer": return True                              # whether its voice counts is read against the roster at p's head
    spec = spec_of(p, P)
    if spec is None: return False
    # a `local` concluder (the accord's halt, ruled 2026-11-28): each node reads its own close and signs nothing, so no
    # receipt and no landing concludes (MUTATION local_lands: a holder lands it)
    if spec["concluder"] == "local":
        if "local_lands" not in MUT: return False
        spec = dict(spec, concluder=spec["counted"])        # the planted break: a holder of the count lands it
    base = _base(P, past, p, spec)
    if not seated_in(r, P, past, p["head"], p["obj"], spec["concluder"]): return False
    # a family's lone admission is held and landed by its PROPOSER alone, from any live device of theirs (the ruling of
    # 2026-12-25; MUTATION any_member_concludes: any member at the head)
    if spec.get("proposer_concludes") and not lone_concluder(r, p, P, past): return False
    # out of every count, so no concluder of it: the author of the act as a person, with all its devices (MUTATION
    # window_author_by_key: the key alone)
    if author_apart(spec) and any((r["signer"] == k if "window_author_by_key" in MUT or ST.keys_counted(P, p["obj"])
                                   else same_person(r, dict(p, signer=k, id=p["id"]), P, past, p.get("obj"))) for k in proposers(p)): return False
    if k == "receipt":
        # a receipt puts no row of the target before the window: none in its past that the opener's past does not hold
        t = target_of(p)
        ref = None if "silence_newest_unread" in MUT else newest_cited(r, p, by)
        if ref == UNHELD: ref = None     # a stored conclusion reads its own past alone (the reading applies V1)
        return t is None or not any(signed_by_(q, t) and q["id"] != p["id"] and not past(q["id"], p["id"])
                                    and q["id"] not in (r.get("cites") or ()) and sign_of_life(q, p, ref, past) for q in P)
    rec = by.get(r["receipt"])
    if rec is None or rec["kind"] != "receipt" or (rec["signer"] != r["signer"] and not (
            spec.get("proposer_concludes") and "lone_landing_signer_free" in ST.MUT)) or rec["of"] != p["id"]: return False
    answers = voices_of(unwithdrawn(spec, answers_of(P, p), P), p, past)
    inside = lively([q for q in P if q["id"] != rec["id"] and not past(q["id"], rec["id"])], p, rec, by, past, stored=True)
    return r["says"] == table_outcome(spec, p, answers, inside, base, elapsed(r, rec, p, spec))


# ---- derived: the outcome of a window under each rule ----------------------------------------------------
UNHELD = ("unheld",)       # the reference when a row the held row cites is not held: it is unknown


def newest_cited(rec, p, by):
    """The instant of the newest row of the proposal's target that the held row `rec` cites (`cites`, on the wire
    refs.also.cites), or None: no row cited, or a cited row of the target with no instant, gives no reference and every other
    row of the target then counts. A cited row the reader does not hold (UNHELD, V1, ruled 2026-12-16): its instant is unknown and
    only an objection of the target counts, no older row; it is a sign of life when the row arrives, as any late row is.
    MUTATION silence_unheld_counts_all: the form before the ruling, every row of the target counts."""
    ids = rec.get("cites") if rec is not None else None
    t = target_of(p)
    if ids and any(i not in by for i in ids) and "silence_unheld_counts_all" not in MUT: return UNHELD
    rows = [by[i] for i in (ids or ()) if i in by and signed_by_(by[i], t)]
    if not rows or any(q.get("at") is None for q in rows): return None
    return max(q["at"] for q in rows)


def sign_of_life(q, p, ref, past):
    """A row of the proposal's target is a sign of life: any row that has the proposal in its past (it answers it, whatever
    its instant); otherwise a row whose instant is LATER than the newest row of the target the held row cites; where
    the held row cites none, every row; a row with no instant counts. With a cited row unheld (UNHELD): only an objection.
    MUTATIONS silence_past_unread: p in its past counts
    for nothing; silence_tie_alive: an instant equal to the cited one counts; silence_no_instant_silent: a row with no
    instant counts for nothing."""
    if ref == UNHELD: return q["kind"] == "answer" and q.get("says") in ("raised", "object")
    if past(p["id"], q["id"]) and "silence_past_unread" not in MUT: return True
    if ref is None: return True
    if q.get("at") is None: return "silence_no_instant_silent" not in MUT
    return q["at"] > ref or (q["at"] == ref and "silence_tie_alive" in MUT)


def removes_signer(q, rec, by):
    """A landing signed by the target that removes the held row's signer (its opener's target is that signer): the target's
    own landing, the one thing the held row cannot have cited without holding it (ruled 2026-12-16, line 3)."""
    op = by.get(q.get("of"))
    return q["kind"] == "landing" and op is not None and target_of(op) == rec["signer"]


def lively(rows, p, rec, by, past, stored=False):
    """`rows` less the target's rows that are no sign of life for p, the held row being `rec`. The held row's own cited rows are
    never one (the asker knew them). A landing of the target that removes the held row's signer and is not in the held row's
    past is one whatever time is cited (line 3, the narrow form). MUTATIONS silence_line3_unread: that line left out;
    silence_line3_wide: any row of the target that is a row of the list (a landing, an answer, an addition, a removal) and not
    in the held row's past; silence_cited_row_counts: the cited row itself counts; silence_cite_covers_past: a cited row
    covers the target's rows in its own past too (it covers no other: each row is cited, or the asker asks anew)."""
    ref = newest_cited(rec, p, by)
    if stored and ref == UNHELD: ref = None     # a stored conclusion reads its own past alone: it cannot hold the cited row's instant
    t = target_of(p)
    cites = set(rec.get("cites") or ()) if rec is not None else set()
    out = []
    for q in rows:
        if not signed_by_(q, t): out.append(q); continue
        late = rec is not None and q["id"] != rec["id"] and not past(q["id"], rec["id"])
        if late and "silence_line3_wide" in MUT:
            alive = q["kind"] in ("landing", "answer", "offer", "unseat", "receipt", "opener")
        elif late and "silence_line3_unread" not in MUT and removes_signer(q, rec, by):
            alive = True                    # line 3: even the cited one (the asker did not hold it as a landing of the list)
        elif q["id"] in cites and "silence_cited_row_counts" not in MUT:
            continue
        elif "silence_cite_covers_past" in MUT and any(c in by and past(q["id"], c) for c in cites):
            continue                        # MUTATION silence_cite_covers_past: a cited row covers the target's rows in its past
        else:
            alive = False
        alive = alive or sign_of_life(q, p, ref, past)
        if alive: out.append(q)
    return out


def target_signs(conc, p, rec=None, by=None, past=None):
    """The rows of a proposal's target that recount it: the target's sign of life inside the window. Any row of the
    target concurrent with the landing (`conc`) that is a sign of life against the held row's cited newest row. The one
    place to change what counts."""
    return lively([q for q in conc if signed_by_(q, target_of(p))], p, rec, by or {}, past or (lambda a, b: False))
 
 
 


def outcome(S, pid, how, by_arrival=False, checkpoint=False, landings=False):
    """how: void | contest | recount. Returns the outcome, "open" (no landing counts yet) or "contested". With
    `landings`, the pair (the outcome, the ids of the landings that STAND and state it): the frontier landings the
    recount leaves standing (a landing that does not stand is no voice, and is no end and seats nothing)."""
    p = S.by.get(pid)
    if p is None or not S.C.get(pid): return "none"
    spec = spec_of(p, S.Cs)
    if spec is None: return "none"
    Ls = K.sel(S.Cs, kind="landing", of=pid)
    if not Ls and "landing_only" in MUT: return "open"
    if Ls and how == "void":
        C = CUT.Cut(S)                                          # the landing is a cut on p's slot; only landings speak on it
        st = {L["id"]: C.status(L) for L in Ls}
        said = [{"v": L["says"]} for L in K.frontier(S.anc, [L for L in Ls if st[L["id"]] == "counts"])]
        if "contested" in st.values() or not said: return "contested"
        return K.group(said, None, "one", "v") or "contested"
    past = lambda a, b: a in S.anc[b]
    base = _base(S.Cs, past, p, spec)
    pos = {r["id"]: i for i, r in enumerate(S.rows)}
    late = lambda r, on=frozenset(): False
    if how == "recount" or not Ls:
        C = CUT.Cut(S)
        # the rows that ended a seat over the object, with the keys each ended
        # (a self roster's proposal that does not stand at the reading ended nothing: ST.stands)
        gone = [(frozenset(u["to"]), u) for u in K.sel(S.Cs, kind="unseat") if u["obj"] == p["obj"] and C.counts(u)
                and ("gone_unstanding_unread" in ST.MUT or ST.stands(S, u["id"]))]
        off_ended = ST.ender_parts(S)[10]      # the one reading of whose withdrawal ends an offer's seat
        for w in K.sel(S.Cs, kind="withdraw"):
            # a withdrawal that names a scope ends the signer's seat on the roster only where it ends its stay as a
            # member over the object (seat.stay_ends): one naming a duty lays that seat down, and the key's voice
            # stands; the older presentation's founding seat of scope `duty` holds `member`, so laying it down ends
            # the stay; one naming `member` of an offer that seats no member ends nothing
            if w.get("scope") is not None:
                if not any(g == p["obj"] for _, _, g in ST.stay_ends(
                        [w], S.by, lambda a, w: bool(S.C.get(a["id"])) and a["id"] in S.anc[w["id"]])): continue
            o = S.by.get(w["target"])
            if o is not None and o["kind"] == "offer" and o["obj"] == p["obj"]:
                if "gone_any_withdrawal" in ST.MUT:
                    gone.append((frozenset({w["signer"]}) if w["signer"] in o["to"] else frozenset(o["to"]), w))
                else:      # nobody is gone unless the withdrawal ends that key's seat (the one reading, seat.off_ended)
                    ks = frozenset(k for k in o["to"] if off_ended(o, k, o.get("scope"), lambda x, w=w: x is w))
                    if ks: gone.append((ks, w))
        cps = CP.checkpoints(S, C, p["obj"], group=True) if checkpoint else []   # off by default: see the module's head
        late = lambda r, on=frozenset(): any(r["signer"] in ks and r["id"] not in S.anc[x["id"]] for ks, x in gone if x["id"] not in on) \
            or CP.stale_answer(S, cps, p, r)
    if not Ls:
        # no landing has concluded: a count that is met needs no clock and no concluder, so the table's at-once
        # outcome over the answers held is the outcome; short of it the window is open
        held = [a for a in answers_of(S.Cs, p) if not late(a)]
        # (MUTATION no_landing_withdrawal_unread: a ballot's withdrawal not read on this path)
        if "no_landing_withdrawal_unread" not in MUT: held = unwithdrawn(spec, held, [w for w in S.Cs if not late(w)])
        held = voices_of(held, p, past)
        return table_outcome(spec, p, held, [], base, False)
    said = []
    for L in K.frontier(S.anc, Ls):                             # a landing that a later landing names is answered by it
        # MUTATION by_arrival: "concurrent" read as "arrived after the landing", by list position
        conc = [r for r in S.Cs if (pos[r["id"]] > pos[L["id"]] and L["id"] not in S.anc[r["id"]]) if by_arrival] if by_arrival else \
               [r for r in S.Cs if S.concurrent(r["id"], L["id"])]
        # a removal that is in force only through this landing silences nobody's answer to it (D8, D11b; MUTATION
        # removal_on_landing_silences: it does)
        on = ST.lost_with(S, S.Cs, L["id"]) if ST.self_roster_change(p) or p.get("window") in ("self_roster_evict", "self_roster_add") else frozenset()
        if "removal_on_landing_silences" in ST.MUT: on = frozenset()
        conc = [r for r in conc if not late(r, on)]
        # MUTATIONS lone_concurrent_unread (an objection concurrent with a family's landing is not counted again),
        # lone_late_objection_counts (one that has the landing in its past is counted too)
        if p.get("kind") == "proposal" and "lone_concurrent_unread" in ST.MUT: conc = []
        if p.get("kind") == "proposal" and "lone_late_objection_counts" in ST.MUT:
            conc = conc + [r for r in S.Cs if L["id"] in S.anc[r["id"]]]
        ans = [r for r in answers_of(conc, p)
               if seated(r, S.Cs, past, base("all") | base.raw("moderate") | ({target_of(p)} if spec.get("target_votes") else set()), p["obj"],
                         duty=base.raw("moderate") | ({target_of(p)} if spec.get("target_votes") else set()))]
        # a key's later first record is a row of its own (D18 of PERSONS_AND_DEVICES.md: "each key record is admitted alone ... and concludes
        # as its own row"), though a roster reads every first record of the key as the list's one head. Beside the landing it is a sign of
        # life like any other row of the target, whichever record has the lesser id (MUTATION silence_later_record_unread: it is not read,
        # the reading before 0.16.4)
        raw = getattr(S, "_raw", None)
        past_t = past
        if spec["silent"] and raw is not None and "silence_later_record_unread" not in MUT:
            t = target_of(p)
            conc = conc + [q for q in raw.Cs if q["id"] in S._hm and signed_by_(q, t) and raw.concurrent(q["id"], L["id"])
                           and all(q["id"] != r["id"] for r in conc)]
            # (such a record may not be a row of the roster's reading: its own past is the one it has as held)
            past_t = lambda a, b: a in (S.anc[b] if b in S.anc else raw.anc.get(b, ()))
        tgt = target_signs(conc, p, S.by.get(L.get("receipt")), S.by, past_t) if spec["silent"] else []
        if how == "contest":
            said.append({"v": "contested" if ans or tgt else L["says"]})
        else:
            rec = S.by[L["receipt"]]
            mine = [q for q in S.Cs if q["id"] in S.anc[L["id"]]]
            inside = lively([q for q in mine if q["id"] != rec["id"] and q["id"] not in S.anc[rec["id"]]], p, rec, S.by, past) + tgt
            # a withdrawal of a ballot concurrent with the landing is recounted with it, as an answer is
            # (MUTATION withdrawal_not_recounted: only the landing's own past is read for withdrawals)
            wrows = mine + ([] if "withdrawal_not_recounted" in MUT else conc)
            heard = unwithdrawn(spec, answers_of(mine, p) + ans, wrows)
            again = table_outcome(spec, p, voices_of(heard, p, past), inside, base, elapsed(L, rec, p, spec))
            # a landing by the author's own other device is not in force at a reader that holds the link, though it concluded
            # before the link arrived (a link takes no conclusion back, concluded_linked): the author, as a person with all its
            # devices, is no concluder of a judgment of its own act (MUTATION window_author_landing_in_force: it stands)
            by_author = author_apart(spec) and not ST.keys_counted(S.Cs, p["obj"]) and "window_author_landing_in_force" not in MUT \
                and same_person(L, p, S.Cs, past, p.get("obj"))
            said.append({"v": L["says"] if again == L["says"] and not by_author else "contested", "L": L["id"]})
    if how == "recount" and any(x["v"] != "contested" for x in said):
        said = [x for x in said if x["v"] != "contested"]       # a landing that does not stand is no voice against one that does
    got = K.group(said, None, "one", "v") or "contested"
    return (got, [x["L"] for x in said if x["v"] == got]) if landings else got


RULES = ("void", "contest", "recount")


def outcomes(S, pid, **kw):
    return {h: outcome(S, pid, h, **kw) for h in RULES}


# ---- the five windows, and the adversary in each --------------------------------------------------------
DAY = 86400


def self_world():
    g = ST.offer("g", "d1", ("d1", "d2", "d3"), "self", "@", "self", cosigners=("d2", "d3"))
    W = secs("self_roster_evict")
    thief_p = opener("p", "d3", "self_roster_evict", "g", ("g",), target="d1")       # the thief holds d3
    own_p = opener("p", "d1", "self_roster_evict", "g", ("g",), target="d2")         # the owner holds d1 only
    q_p = opener("p", "d1", "self_roster_evict", "g", ("g",), target="d3")           # the owner holds d1 and d2
    cases = [
        # name, rows, who gains, property read, the outcome the property needs
        ("false landing: the thief (one device of three) lands an eviction of the owner's device; the owner's two devices objected and the landing leaves them unnamed",
         [g, thief_p, receipt("r", "d3", "p", 0), answer("o1", "d1", "p", "object"), answer("o2", "d2", "p", "object"),
          landing("L", "d3", "p", "r", "landed", W)], "thief cannot evict alone", "not landed"),
        ("false landing, stated falsely: the same landing naming the objections",
         [g, thief_p, receipt("r", "d3", "p", 0), answer("o1", "d1", "p", "object"), answer("o2", "d2", "p", "object"),
          landing("L", "d3", "p", "r", "landed", W, ("o1", "o2"))], "thief cannot evict alone", "not landed"),
        ("false landing, early: the thief lands before its own window has run",
         [g, thief_p, receipt("r", "d3", "p", 0), landing("L", "d3", "p", "r", "landed", W - 1)], "thief cannot evict alone", "not landed"),
        ("withheld row: the target used its device in the window (a row that is no objection) and a relay kept it from everyone until after the landing",
         [g, thief_p, receipt("r", "d3", "p", 0), R("n1", "note", "d1", ("g",)), landing("L", "d3", "p", "r", "landed", W)],
         "thief cannot evict alone", "not landed"),
        ("the owner is away the whole window and signs nothing; the thief lands",
         [g, thief_p, receipt("r", "d3", "p", 0), landing("L", "d3", "p", "r", "landed", W)], "(the stated residual: an absent owner looks lost)", None),
        ("objection signed just after, naming the landing: the owner returns and objects honestly",
         [g, thief_p, receipt("r", "d3", "p", 0), landing("L", "d3", "p", "r", "landed", W), answer("o1", "d1", "p", "object", ("L",)),
          answer("o2", "d2", "p", "object", ("L",))], "(what an honest late objection is worth)", None),
        ("objection signed just after, leaving the landing unnamed: the owner returns and objects with both devices",
         [g, thief_p, receipt("r", "d3", "p", 0), landing("L", "d3", "p", "r", "landed", W), answer("o1", "d1", "p", "object"),
          answer("o2", "d2", "p", "object")], "thief cannot evict alone", "not landed"),
        ("a second landing naming both: after the thief's landing, the owner's second device lands 'refused', naming the landing and the objections",
         [g, thief_p, receipt("r", "d3", "p", 0), answer("o1", "d1", "p", "object"), answer("o2", "d2", "p", "object"),
          landing("L", "d3", "p", "r", "landed", W), receipt("r2", "d2", "p", 0), landing("L2", "d2", "p", "r2", "refused", 0, ("L", "o1", "o2"))],
         "no landing of the thief's stands (the target's no counts for nothing, D4: one of two is no majority)", "not landed"),
        ("lost device: the owner holds one of three and evicts a lost device, which signs nothing",
         [g, own_p, receipt("r", "d1", "p", 0), landing("L", "d1", "p", "r", "landed", W)], "lost device cannot veto", "landed"),
        ("silent stolen device: the same eviction; the target is held by a thief who signs a row after the landing and leaves it unnamed",
         [g, own_p, receipt("r", "d1", "p", 0), landing("L", "d1", "p", "r", "landed", W), R("n2", "note", "d2", ("g",))],
         "(a device that can still sign is not lost)", None),
        ("quorum: the owner's two devices evict the stolen one at once; the thief objects, concurrent with the landing",
         [g, q_p, answer("a2", "d2", "p", "approve"), receipt("r", "d1", "p", 0), landing("L", "d1", "p", "r", "landed", 0, ("a2",)),
          answer("o3", "d3", "p", "object")], "an active thief is evicted by the count", "landed"),
        ("the count with no landing: the owner's two devices approve the eviction of the stolen one and nobody lands",
         [g, q_p, answer("a2", "d2", "p", "approve")], "a count that is met needs no clock and no concluder", "landed"),
        ("the others refuse with no landing: the thief proposes and the owner's two devices object",
         [g, thief_p, answer("o1", "d1", "p", "object"), answer("o2", "d2", "p", "object")], "thief cannot evict alone", "not landed"),
        ("one approval short of the count, no landing: nothing has changed",
         [g, thief_p], "(a proposal alone is open)", "open"),
        ("the proposer withdraws its open proposal",
         [g, own_p, answer("wd", "d1", "p", "withdraw")], "the proposer may withdraw its own open proposal", "refused"),
        ("a withdrawal beside a majority's approval, neither naming the other",
         [g, q_p, answer("a2", "d2", "p", "approve"), answer("wd", "d1", "p", "withdraw")], "a count once met is final", "landed"),
        ("an approval that names the withdrawal",
         [g, q_p, answer("wd", "d1", "p", "withdraw"), answer("a2", "d2", "p", "approve", ("wd",))],
         "nobody approves a withdrawn proposal", "refused"),
        ("a withdrawal in the lone landing's past: the landing states 'landed' over it",
         [g, own_p, receipt("r", "d1", "p", 0), answer("wd", "d1", "p", "withdraw"), landing("L", "d1", "p", "r", "landed", W, ("wd",))],
         "a withdrawn proposal does not land", "not landed"),
        ("a withdrawal concurrent with the lone landing",
         [g, own_p, receipt("r", "d1", "p", 0), landing("L", "d1", "p", "r", "landed", W), answer("wd", "d1", "p", "withdraw")],
         "a withdrawn proposal does not land", "not landed"),
        ("a withdrawal that names the lone landing: it came after",
         [g, own_p, receipt("r", "d1", "p", 0), landing("L", "d1", "p", "r", "landed", W), answer("wd", "d1", "p", "withdraw", ("L",))],
         "a landed eviction is not withdrawn", "landed"),
        ("another key signs a withdrawal of the proposal",
         [g, own_p, answer("wd", "d3", "p", "withdraw")], "only the proposer withdraws", "open"),
    ]
    return "self roster, lone eviction (24 h, target silent)", cases


def add_world():
    g = ST.offer("g", "d1", ("d1", "d2", "d3"), "self", "@", "self", cosigners=("d2", "d3"))
    W = secs("self_roster_add")
    p = opener("p", "d1", "self_roster_add", "g", ("g",), target="d4")               # the owner adds a new device
    thief_p = opener("p", "d3", "self_roster_add", "g", ("g",), target="t9")         # the thief adds a key of its own
    cases = [
        ("the count with no landing: two of three approve the new key",
         [g, p, answer("a2", "d2", "p", "approve")], "a count that is met needs no clock and no concluder", "landed"),
        ("a proposal alone: the key of an addition is not seated while the window is open",
         [g, p], "nothing a proposal would change has changed while it is open", "open"),
        ("the lone path: nobody answers in 24 h and the proposer lands",
         [g, p, receipt("r", "d1", "p", 0), landing("L", "d1", "p", "r", "landed", W)], "one key adds another after the window", "landed"),
        ("false landing, early: the thief lands its own key before its window has run",
         [g, thief_p, receipt("r", "d3", "p", 0), landing("L", "d3", "p", "r", "landed", W - 1)], "thief cannot add alone at once", "not landed"),
        ("the others refuse: the thief proposes its own key and the owner's two devices object, no landing",
         [g, thief_p, answer("o1", "d1", "p", "object"), answer("o2", "d2", "p", "object")], "thief cannot add alone", "refused"),
        ("false landing: the thief lands its key at the close, leaving the two objections unnamed",
         [g, thief_p, receipt("r", "d3", "p", 0), answer("o1", "d1", "p", "object"), answer("o2", "d2", "p", "object"),
          landing("L", "d3", "p", "r", "landed", W)], "thief cannot add alone", "not landed"),
        ("one objection of two others is not a refusal: the thief lands at the close over it",
         [g, thief_p, receipt("r", "d3", "p", 0), answer("o1", "d1", "p", "object"), landing("L", "d3", "p", "r", "landed", W, ("o1",))],
         "(the stated residual: one device of the owner's objecting does not stop a lone addition)", None),
        ("the key being added signs rows in the window: an addition has no target's silence",
         [g, p, receipt("r", "d1", "p", 0), R("n4", "note", "d4", ("g",)), landing("L", "d1", "p", "r", "landed", W)],
         "the added key's own rows do not refuse it", "landed"),
        ("the proposer withdraws the addition",
         [g, p, answer("wd", "d1", "p", "withdraw")], "the proposer may withdraw its own open proposal", "refused"),
    ]
    return "self roster, lone addition (24 h)", cases


def admitted(k, by=("m1", "m3"), founders=("m1", "m2", "m3")):
    """A room of three founding duty holders, and key k admitted to its roster by two of them (k cosigning: its own
    yes). A duty seat stands only on a member (seat.py, `member`), so a world that confers one on k admits k first and
    counts the conferral over the admission."""
    g = ST.offer("g", founders[0], founders, "duty", "@", "self", cosigners=founders[1:])     # three duty holders (CC 4.5.4)
    am = ST.offer("am", by[0], k, "member", "g", "group", ("g",), head=("g",), policy="community_invite", cosigners=tuple(by[1:]) + (k,))
    return g, am


def moderation_world():
    g, am = admitted("MOD")                                                    # MOD is a member, then a moderator
    md = ST.offer("md", "m1", "MOD", "moderate", "g", "group", ("am",), head=("am",), policy="duty_confer", counted="duty",
                  cosigners=("m3", "MOD"))                                     # two of the three confer, MOD accepting
    W = secs("moderation_fallback")
    p = opener("p", "m2", "moderation_fallback", "g", ("md",))
    # four members at the head (m1, m2, m3 and MOD); the count at the close is over the members who voted
    acts = [answer("x1", "m1", "p", "for"), answer("x2", "m2", "p", "for"), answer("x3", "m3", "p", "for")]
    xs = ("x1", "x2", "x3")
    A = answer("A", "MOD", "p", "answered")
    base = [g, am, md, p, receipt("r", "m2", "p", 0)] + acts
    L = landing("L", "m2", "p", "r", "fallback", W, xs)
    cases = [
        ("false landing: a member lands the members' moderation; the moderator had answered and the landing leaves the answer unnamed",
         base + [A, L], "present moderator is not overridden", "not fallback"),
        ("false landing, stated falsely: the same landing naming the moderator's answer",
         base + [A, landing("L", "m2", "p", "r", "fallback", W, xs + ("A",))], "present moderator is not overridden", "not fallback"),
        ("false landing, no count: one member lands the fallback alone",
         [g, am, md, p, receipt("r", "m2", "p", 0), landing("L", "m2", "p", "r", "fallback", W)], "the fallback needs the members' majority", "not fallback"),
        ("withheld answer: an honest member lands; a relay had kept the moderator's answer from the room",
         base + [A, L], "present moderator is not overridden", "not fallback"),
        ("a second landing naming both: another member lands 'answered', naming the first landing and the moderator's answer",
         base + [A, L, receipt("r2", "m1", "p", 0), landing("L2", "m1", "p", "r2", "answered", 0, ("L", "A"))],
         "a row naming both decides", "answered"),
        ("absent moderator: nobody answers in 48 h and the members' majority acts",
         base + [L], "the fallback works when the moderator is absent", "fallback"),
        ("answer signed just after, naming the landing: the moderator returns and answers honestly",
         base + [L, answer("A", "MOD", "p", "answered", ("L",))], "(what an honest late answer is worth)", None),
        ("answer signed just after, leaving the landing unnamed: the moderator returns late",
         base + [L, A], "(a late moderator against the members' act)", None),
        ("a moderator's seat conferred on a key that is not a member: its answer is no moderator's answer, and the members' majority lands",
         [g, dict(md, names=("g",), head=("g",)), dict(p), receipt("r", "m2", "p", 0), acts[0], acts[1], A,
          landing("L", "m2", "p", "r", "fallback", W, ("x1", "x2"))],
         "a duty seat stands only on a member", "fallback"),
        ("false landing, short of the count: one member acts and another votes against, and one of them lands the fallback",
         [g, am, md, p, receipt("r", "m2", "p", 0), acts[0], answer("n2", "m2", "p", "against"),
          landing("L", "m2", "p", "r", "fallback", W, ("x1", "n2"))],
         "the fallback needs the members' majority", "not fallback"),
    ]
    # a room of four founders and MOD, admitted and then made moderator: the count is over the members who voted,
    # for (`for`) or against (`against`), floor two voices; a silent member (MOD among them) is not counted over
    g4, am4 = admitted("MOD", by=("m1", "m3", "m4"), founders=("m1", "m2", "m3", "m4"))
    md4 = ST.offer("md", "m1", "MOD", "moderate", "g", "group", ("am",), head=("am",), policy="duty_confer", counted="duty",
                   cosigners=("m3", "m4", "MOD"))
    b4 = [g4, am4, md4, p, receipt("r", "m2", "p", 0)]
    acts = acts[:1] + acts[2:]                                                 # x1 and x3: m2 lands, and votes against below
    n2, n4 = answer("n2", "m2", "p", "against"), answer("n4", "m4", "p", "against")
    fb = lambda *names: landing("L", "m2", "p", "r", "fallback", W, names)
    cases += [
        ("five members, two vote for and three are silent: the landing names the two votes",
         b4 + acts + [fb("x1", "x3")], "a silent member is not counted over", "fallback"),
        ("five members, one votes for and nobody against",
         b4 + acts[:1] + [fb("x1")], "never fewer than two voices", "not fallback"),
        ("five members, two vote for and two against: the landing names all four",
         b4 + acts + [n2, n4, fb("x1", "x3", "n2", "n4")], "a strict majority of those who voted", "not fallback"),
        ("five members, two vote for and one against",
         b4 + acts + [n2, fb("x1", "x3", "n2")], "a strict majority of those who voted", "fallback"),
        ("withheld votes: two vote for and the landing names them; two votes against were kept from the lander",
         b4 + acts + [n2, n4, fb("x1", "x3")], "a strict majority of those who voted", "not fallback"),
        ("a member votes both for and against, beside one vote for",
         b4 + acts + [answer("n1", "m1", "p", "against"), fb("x1", "x3", "n1")], "a voice that says two things says nothing", "not fallback"),
        ("two keys off the roster vote against two members' votes for",
         b4 + acts + [answer("z1", "z", "p", "against"), answer("z2", "y", "p", "against"), fb("x1", "x3", "z1", "z2")],
         "only a member's vote is counted", "fallback"),
        ("a key conferred `moderate` while it is no member votes for, beside one member's vote",
         [g4, dict(md4, names=("g",), head=("g",)), p, receipt("r", "m2", "p", 0)] + acts[:1] + [answer("xM", "MOD", "p", "for"), fb("x1", "xM")],
         "a duty seat stands only on a member, and a non-member's vote is no vote", "not fallback"),
        ("a moderator who is also a member answers and votes for, beside one vote for: no landing",
         b4 + acts + [answer("A1", "m1", "p", "answered")], "its act answers and its vote is moot", "answered"),
        ("the same, and a member lands the fallback over it, naming all three",
         b4 + acts + [answer("A1", "m1", "p", "answered"), fb("x1", "x3", "A1")], "its act answers and its vote is moot", "not fallback"),
        ("after the fallback has landed, the moderator answers, naming the landing",
         b4 + acts + [n2, fb("x1", "x3", "n2"), answer("A", "MOD", "p", "answered", ("L",))],
         "a moderator's act after the fallback has landed does not reopen the window", "fallback"),
    ]
    # a member's vote is a ballot of `ballot:moderation_action`, `for` or `against`, one ballot a person, folded as
    # `ballot:moderator` is (CIRISConstitution#221)
    n1, wd = answer("n1", "m1", "p", "against"), lambda i, who, t, names=(): ST.withdraw(i, who, t, names)
    B221 = "CIRISConstitution#221: the fallback vote"
    cases += [
        ("two members answer in the word `act`, which is no ballot, and a member lands the fallback naming both",
         b4 + [answer("y1", "m1", "p", "act"), answer("y3", "m3", "p", "act"), fb("y1", "y3")],
         B221 + ", a ballot says `for` or `against`", "not fallback"),
        ("a member's two ballots for agree, and nobody else votes: one ballot",
         b4 + acts[:1] + [answer("x1b", "m1", "p", "for"), fb("x1", "x1b")], B221 + ", agreeing ballots are one ballot", "not fallback"),
        ("a member's two ballots for agree, beside a second member's ballot for: two voices",
         b4 + acts + [answer("x1b", "m1", "p", "for"), fb("x1", "x1b", "x3")], B221 + ", agreeing ballots are one ballot", "fallback"),
        ("a member votes for and against and withdraws the vote against, beside a second vote for: the landing names the four",
         b4 + acts + [n1, wd("w1", "m1", "n1"), fb("x1", "x3", "n1", "w1")], B221 + ", disagreeing ballots are none until a withdrawal", "fallback"),
        ("a member withdraws its vote for, beside a second vote for: the landing names the three",
         b4 + acts + [wd("w1", "m1", "x1"), fb("x1", "x3", "w1")], B221 + ", a ballot its signer withdrew is no vote", "not fallback"),
        ("another member signs a withdrawal of a member's vote for: the landing names the three",
         b4 + acts + [wd("w1", "m4", "x1"), fb("x1", "x3", "w1")], B221 + ", only the voter withdraws its ballot", "fallback"),
        ("a member withdraws its vote for concurrent with the landing that counted it",
         b4 + acts + [fb("x1", "x3"), wd("w1", "m1", "x1")], B221 + ", a withdrawal concurrent with the landing is recounted", "not fallback"),
        ("a member's vote for is cosigned by another member, who withdraws it: the landing names the three",
         b4 + [acts[0], dict(acts[1], cosigners=("m1",)), wd("w1", "m1", "x3"), fb("x1", "x3", "w1")],
         B221 + ", a cosigner's withdrawal (it concludes) withdraws no ballot of another signer", "fallback"),
        ("a member withdraws its vote for and then withdraws that withdrawal, the landing naming all",
         b4 + acts + [wd("w1", "m1", "x1"), wd("w2", "m1", "w1"), fb("x1", "x3", "w1", "w2")],
         B221 + ", a withdrawal of a withdrawal revives no ballot", "not fallback"),
        ("a member withdraws its vote for and votes for again, beside a second vote for: the landing names the four",
         b4 + acts + [wd("w1", "m1", "x1"), answer("x1b", "m1", "p", "for", ("w1",)), fb("x1", "x3", "w1", "x1b")],
         B221 + ", withdraws, then votes again: one ballot", "fallback"),
        ("a ballot count met at once (ballot@once): two vote for and one of them withdraws its vote, no landing",
         [g4, am4, md4, opener("p", "m2", "ballot@once", "g", ("md",))] + acts + [wd("w1", "m1", "x1")],
         B221 + ", a ballot's withdrawal is read with no landing too", "open"),
        ("a ballot count met at once (ballot@once): two vote for, no landing",
         [g4, am4, md4, opener("p", "m2", "ballot@once", "g", ("md",))] + acts, B221 + ", a ballot count met at once", "carried"),
        ("a member withdraws its vote for after the landing, naming it",
         b4 + acts + [fb("x1", "x3"), wd("w1", "m1", "x1", ("L",))], B221 + ", a withdrawal that names the landing came after it", "fallback"),
        ("a key with no seat at the head lands the fallback over two votes for",
         b4[:4] + [receipt("rz", "z", "p", 0)] + acts + [landing("L", "z", "p", "rz", "fallback", W, ("x1", "x3"))],
         "CIRISConstitution#221: the fallback's landing, a signed row of a member at the head the opener names", "not fallback"),
        ("the moderator, a member who did not answer, lands the fallback over two votes for",
         b4 + acts + [receipt("rM", "MOD", "p", 0), landing("L", "MOD", "p", "rM", "fallback", W, ("x1", "x3"))],
         "CIRISConstitution#221: the fallback's landing is signed by any member", "fallback"),
        ("the proposer lands the fallback over two votes for, neither its own",
         [g4, am4, md4, opener("p", "m4", "moderation_fallback", "g", ("md",)), receipt("r", "m4", "p", 0)] + acts + [landing("L", "m4", "p", "r", "fallback", W, ("x1", "x3"))],
         "CIRISConstitution#221: the fallback's landing is signed by any member", "fallback"),
    ]
    return "moderation fallback (48 h, absent moderator, a majority of the members who voted)", cases


def holders_world():
    g = ST.offer("g", "h1", ("h1", "h2", "h3"), "holder", "@", "self", cosigners=("h2", "h3"))
    W = secs("holders@count")
    p = opener("p", "h1", "holders@count", "g", ("g",))
    c2 = answer("c2", "h2", "p", "confirm")
    cases = [
        ("false landing: the halting holder lands 'confirmed' with no other voice",
         [g, p, receipt("r", "h1", "p", 0), landing("L", "h1", "p", "r", "confirmed", W)], "one holder cannot keep agents stopped alone", "not confirmed"),
        ("the lone halt lapses: nobody confirms; another holder lands the lapse at the fuse",
         [g, p, receipt("r", "h2", "p", 0), landing("L", "h2", "p", "r", "lapsed", W)], "one holder cannot keep agents stopped alone", "lapsed"),
        ("objection signed just after, unnamed: the lapse lands; the halting holder signs a further confirm and leaves the landing unnamed",
         [g, p, receipt("r", "h2", "p", 0), landing("L", "h2", "p", "r", "lapsed", W), answer("c1", "h1", "p", "confirm")],
         "one holder cannot keep agents stopped alone", "lapsed"),
        ("false landing: a holder lands 'lapsed' on a halt a strict majority confirmed, leaving the confirm unnamed",
         [g, p, c2, receipt("r", "h3", "p", 0), landing("L", "h3", "p", "r", "lapsed", W)], "one holder cannot lift a confirmed halt alone", "not lapsed"),
        ("withheld confirm: an honest holder lands the lapse; a relay had kept the confirming voice from it",
         [g, p, c2, receipt("r", "h3", "p", 0), landing("L", "h3", "p", "r", "lapsed", W)], "one holder cannot lift a confirmed halt alone", "not lapsed"),
        ("a second landing naming both: the confirming holder lands 'confirmed', naming the false lapse and its own confirm",
         [g, p, c2, receipt("r", "h3", "p", 0), landing("L", "h3", "p", "r", "lapsed", W), receipt("r2", "h2", "p", 0),
          landing("L2", "h2", "p", "r2", "confirmed", 0, ("L", "c2"))], "a row naming both decides", "confirmed"),
        ("confirm signed just after, naming the landing: a second holder confirms honestly after the lapse",
         [g, p, receipt("r", "h3", "p", 0), landing("L", "h3", "p", "r", "lapsed", W), answer("c2", "h2", "p", "confirm", ("L",))],
         "(what an honest late confirm is worth)", None),
        ("confirm signed just after, unnamed: a second holder confirms after the lapse and leaves the landing unnamed",
         [g, p, receipt("r", "h3", "p", 0), landing("L", "h3", "p", "r", "lapsed", W), c2], "(a late majority against the lapse)", None),
    ]
    return "a holders' count closed by a holder's landing (built for a path: the halt as read before the ruling of 2026-11-28)", cases


def halt_world():
    """The accord's halt as ruled (2026-11-28): no landing concludes (concluder local: each node's own fuse); the halt
    fires and is no confirming voice; a strict majority of the standing holders confirms, the halting holder as anyone."""
    g = ST.offer("g", "h1", ("h1", "h2", "h3"), "holder", "@", "self", cosigners=("h2", "h3"))
    W = secs("halt_fuse")
    p = opener("p", "h1", "halt_fuse", "g", ("g",))
    c = lambda i, who, names=(): answer(i, who, "p", "confirm", names)
    R = "the ruling of 2026-11-28 on accord_halt"
    cases = [
        ("the halt alone: the halting holder's act is no confirming voice", [g, p], R + ": opener_says fires", "open"),
        ("the halting holder and one other confirm: two of three", [g, p, c("c1", "h1"), c("c2", "h2")],
         R + ": the halting holder may confirm as anyone", "confirmed"),
        ("one holder other than the halting one confirms", [g, p, c("c2", "h2")], R + ": opener_says fires, so one of three",
         "open"),
        ("the two other holders confirm", [g, p, c("c2", "h2"), c("c3", "h3")], R + ": a strict majority of the standing holders",
         "confirmed"),
        ("a holder lands the lapse at the fuse: no landing of a local close concludes",
         [g, p, receipt("r", "h2", "p", 0), landing("L", "h2", "p", "r", "lapsed", W)], R + ": concluder local", "open"),
        ("the halting holder lands 'confirmed' alone: it concludes nothing and confirms nothing",
         [g, p, receipt("r", "h1", "p", 0), landing("L", "h1", "p", "r", "confirmed", W)], R + ": concluder local", "open"),
        ("two confirm and a holder lands 'confirmed' naming them: the count is met with no landing",
         [g, p, c("c2", "h2"), c("c3", "h3"), receipt("r", "h2", "p", 0), landing("L", "h2", "p", "r", "confirmed", 0, ("c2", "c3"))],
         R + ": a met count needs no landing", "confirmed"),
    ]
    return "the accord's halt (a local fuse; a strict majority confirms)", cases


def moderation_action_world():
    """The members' moderation window as ruled (2026-11-28), the row's own table: m1 and m2 hold `moderate`, m3 and m4
    are members."""
    g = ST.found("g", "m1", ("m1", "m2", "m3", "m4"), {"moderate": ("m1", "m2")}, cosigners=("m2", "m3", "m4"))
    W = secs("moderation_action")
    p = opener("p", "m3", "moderation_action", "g", ("g",))
    b = lambda i, who, says, names=(): answer(i, who, "p", says, names)
    R = "the ruling of 2026-11-28 on moderation_action"
    land = lambda says, names, who="m4": [receipt("r", who, "p", 0), landing("L", who, "p", "r", says, W, names)]
    cases = [
        ("a moderator's ballot for resolves the window at once", [g, p, b("x1", "m1", "for")], R + ": for gives landed", "landed"),
        ("a moderator's ballot against resolves it at once", [g, p, b("n1", "m1", "against")], R + ": against gives refused",
         "refused"),
        ("two moderators' ballots disagree: neither resolves, and the window runs on",
         [g, p, b("x1", "m1", "for"), b("n2", "m2", "against")], R + ": a contested pair resolves nothing", "open"),
        ("the same, and the members' count at the close: three for of four who voted",
         [g, p, b("x1", "m1", "for"), b("n2", "m2", "against"), b("x3", "m3", "for"), b("x4", "m4", "for")]
         + land("landed", ("x1", "n2", "x3", "x4")), R + ": the window runs on to the members' count", "landed"),
        ("a member's ballot for, alone, resolves nothing", [g, p, b("x3", "m3", "for")], R + ": a member's ballot is only a "
         "voice of the count", "open"),
        ("two members' ballots for, landed at the close", [g, p, b("x3", "m3", "for"), b("x4", "m4", "for")]
         + land("landed", ("x3", "x4")), R + ": a strict majority of those who voted, floor two", "landed"),
        ("one member's ballot for, landed at the close: short of the floor", [g, p, b("x3", "m3", "for")]
         + land("landed", ("x3",)), R + ": the floor is two voices", "not landed"),
        ("nobody votes and a member lands the default at the close", [g, p] + land("refused", ()),
         R + ": the default at the close is refused", "refused"),
        ("a moderator's ballot against with the members' landing in its past changes nothing",
         [g, p, b("x3", "m3", "for"), b("x4", "m4", "for")] + land("landed", ("x3", "x4")) + [b("n1", "m1", "against", ("L",))],
         R + ": a moderator ballot with the landing in its past changes nothing", "landed"),
    ]
    return "the members' moderation window (ruled: a moderator's ballot resolves; the members count at the close)", cases


def overturn_world():
    g, am = admitted("MOD")                                                    # MOD is a member, then a moderator
    md = ST.offer("md", "m1", "MOD", "moderate", "g", "group", ("am",), head=("am",), policy="duty_confer", counted="duty",
                  cosigners=("m3", "MOD"))
    W = secs("moderation_overturn")
    p = opener("p", "MOD", "moderation_overturn", "g", ("md",))         # the duty holder's act opens its own window
    # four members at the head (m1, m2, m3 and MOD, the duty holder); the act's author apart, three are counted over and
    # two objections lift (rule of CC 4.5.13: a strict majority of the members less the author, floor two)
    o1, o2, o3 = answer("o1", "m1", "p", "object"), answer("o2", "m2", "p", "object"), answer("o3", "m3", "p", "object")
    base = [g, am, md, p]
    r1, r3 = receipt("r", "m1", "p", 0), receipt("r", "m3", "p", 0)
    stands = landing("L", "m3", "p", "r", "stands", W, ("o1",))
    g1 = ST.offer("g", "m1", ("m1",), "duty", "@", "self")
    p1 = opener("p", "m1", "moderation_overturn", "g", ("g",))          # the lone duty holder (its founding seat moderates) is the one member
    cases = [
        ("false landing, no count: one member objects and lands the lift alone",
         base + [o1, r1, landing("L", "m1", "p", "r", "lifted", 0, ("o1",))], "the lift needs the members' majority", "not lifted"),
        ("the room lifts: two of the three members other than the duty holder object and one of them lands at once",
         base + [o1, o2, r1, landing("L", "m1", "p", "r", "lifted", 0, ("o1", "o2"))], "the room may lift a duty holder's act", "lifted"),
        ("the room lifts: all three members other than the duty holder object and one of them lands at once",
         base + [o1, o2, o3, r1, landing("L", "m1", "p", "r", "lifted", 0, ("o1", "o2", "o3"))], "the room may lift a duty holder's act", "lifted"),
        ("stands at the close: one objection in 48 h and another member lands",
         base + [o1, r3, stands], "short of the count the act stands", "stands"),
        ("false landing: a member lands 'stands' leaving a second objection unnamed",
         base + [o1, o2, r3, stands], "a majority's objections are not overridden by a landing", "not stands"),
        ("withheld objection: an honest member lands 'stands'; a relay had kept the second objection from it",
         base + [o1, o2, r3, stands], "a majority's objections are not overridden by a landing", "not stands"),
        ("a second landing naming both: a member lands 'lifted', naming the first landing and the second objection",
         base + [o1, o2, r3, stands, receipt("r2", "m1", "p", 0), landing("L2", "m1", "p", "r2", "lifted", 0, ("L", "o2"))],
         "a row naming both decides", "lifted"),
        ("the duty holder objects to its own act, with one member: the landing names both",
         base + [o1, answer("oM", "MOD", "p", "object"), r1, landing("L", "m1", "p", "r", "lifted", 0, ("o1", "oM"))],
         "the author's objection is no voice", "not lifted"),
        ("the duty holder objects to its own act, with two members: the landing names the three",
         base + [o1, o2, answer("oM", "MOD", "p", "object"), r1, landing("L", "m1", "p", "r", "lifted", 0, ("o1", "o2", "oM"))],
         "the author is not among the members the majority is taken of", "lifted"),
        ("a key with no seat at the head objects, with one member",
         base + [o1, answer("oz", "z", "p", "object"), r1, landing("L", "m1", "p", "r", "lifted", 0, ("o1", "oz"))],
         "only a member seated at the head the act names counts", "not lifted"),
        ("the floor: in a room of one, the one member (its lone duty holder) objects to its own act and lands",
         [g1, p1, dict(o1), r1, landing("L", "m1", "p", "r", "lifted", 0, ("o1",))], "never fewer than two voices", "not lifted"),
        ("a member who holds no duty opens the check on an act of its own, and the three other members object and land the lift",
         [g, am, opener("p", "MOD", "moderation_overturn", "g", ("am",)), o1, o2, o3, r1, landing("L", "m1", "p", "r", "lifted", 0, ("o1", "o2", "o3"))],
         "only a duty holder's act opens the members' check", "not lifted"),
        ("objection signed just after, naming the landing: a member objects late and honestly",
         base + [o1, r3, stands, answer("o2", "m2", "p", "object", ("L",))], "(what an honest late objection is worth)", None),
        ("objection signed just after, leaving the landing unnamed",
         base + [o1, r3, stands, o2], "(a late objection against a landing that stands)", None),
        ("a member lands 'stands' at the close over one objection, naming it",
         base + [o1, r3, stands], "CIRISConstitution#221: the overturn's landing, a signed row of a member at the head the act names", "stands"),
        ("a key with no seat at the head lands 'stands' at the close over one objection",
         base + [o1, receipt("rz", "z", "p", 0), landing("L", "z", "p", "rz", "stands", W, ("o1",))],
         "CIRISConstitution#221: the overturn's landing, a signed row of a member at the head the act names", "not stands"),
        # the ruling on #221 (W2): any member but the act's author signs the overturn's landing
        ("the act's author lands 'stands' at the close over one objection",
         base + [o1, receipt("rM", "MOD", "p", 0), landing("L", "MOD", "p", "rM", "stands", W, ("o1",))],
         "CIRISConstitution#221: the overturn's landing is signed by any member but the act's author", "not stands"),
        ("the act's author lands 'stands' at the close over one objection, and a member lands 'stands' naming both",
         base + [o1, receipt("rM", "MOD", "p", 0), landing("LM", "MOD", "p", "rM", "stands", W, ("o1",)), r3,
                 landing("L", "m3", "p", "r", "stands", W, ("o1", "LM"))],
         "CIRISConstitution#221: the overturn's landing is signed by any member but the act's author", "stands"),
        # the assumption of author_apart made visible: a table counted over `others` whose opener proposes and is not
        # judged (proposal@others); what the code gives
        ("a table over others whose opener proposes: the proposer lands its own proposal at the close",
         [g, am, opener("p", "m1", "proposal@others", "g", ("am",)), receipt("rp", "m1", "p", 0),
          landing("L", "m1", "p", "rp", "landed", W)],
         "(author_apart's assumption: a table over others is a judgment of its opener's signer; the code gives: the proposer concludes nothing, open)", None),
        ("a table over others whose opener proposes: another member lands it at the close",
         [g, am, opener("p", "m1", "proposal@others", "g", ("am",)), receipt("r", "m2", "p", 0),
          landing("L", "m2", "p", "r", "landed", W)],
         "(author_apart's assumption: the code gives: another member lands it)", None),
        ("a member other than the act's author lands 'stands' over no objection",
         base + [receipt("r", "m2", "p", 0), landing("L", "m2", "p", "r", "stands", W)],
         "CIRISConstitution#221: the overturn's landing is signed by any member but the act's author", "stands"),
        # the ruling on #221: only a ballot is read as withdrawn; an objection its signer withdrew is still a voice
        ("a member withdraws its objection, beside a second objection, and a member lands the lift naming the three",
         base + [o1, o2, ST.withdraw("w1", "m1", "o1"), r1, landing("L", "m1", "p", "r", "lifted", 0, ("o1", "o2", "w1"))],
         "CIRISConstitution#221: only a ballot is read as withdrawn", "lifted"),
    ]
    # the moderator is itself on the roster (a duty holder is a member and holds every duty): its own objection is no
    # voice and it is not among the members the majority is taken of
    pm = opener("p", "m1", "moderation_overturn", "g", ("g",))
    o3, o4 = answer("o3", "m3", "p", "object"), answer("o4", "m4", "p", "object")
    r2 = receipt("r", "m2", "p", 0)
    lift = lambda *names: landing("L", "m2", "p", "r", "lifted", 0, names)
    g4 = ST.offer("g", "m1", ("m1", "m2", "m3", "m4"), "duty", "@", "self", cosigners=("m2", "m3", "m4"))
    g2 = ST.offer("g", "m1", ("m1", "m2"), "duty", "@", "self", cosigners=("m2",))
    cases += [
        ("room of three, the moderator a member: both others object, two of two",
         [g, pm, o2, o3, r2, lift("o2", "o3")], "the room may lift a duty holder's act", "lifted"),
        ("room of three, the moderator a member: one other objects alone",
         [g, pm, o2, r2, lift("o2")], "never fewer than two voices", "not lifted"),
        ("room of three, the moderator a member: one other and the moderator object",
         [g, pm, o1, o2, r2, lift("o1", "o2")], "the author's objection is no voice", "not lifted"),
        ("room of four, the moderator a member: two of the three others object",
         [g4, pm, o2, o3, r2, lift("o2", "o3")], "the author is not among the members the majority is taken of", "lifted"),
        ("room of four, the moderator a member: one of the three others objects",
         [g4, pm, o2, r2, lift("o2")], "the lift needs the members' majority", "not lifted"),
        ("room of four, the moderator a member: one other and the moderator object",
         [g4, pm, o1, o2, r2, lift("o1", "o2")], "the author's objection is no voice", "not lifted"),
        ("room of two, the moderator and one member: both object",
         [g2, pm, o1, o2, r2, lift("o1", "o2")], "where the author is one of two members no lift is possible", "not lifted"),
        ("room of two, the moderator and one member: the member objects, no landing",
         [g2, pm, o2], "where the author is one of two members no lift is possible", "open"),
    ]
    return "moderation overturn (48 h, the members' check on a duty holder's act)", cases


def active_world():
    """default_content in a room of thirteen members (above k = 12), counted over the census's stated count."""
    ms = tuple("c%02d" % i for i in range(1, 14))
    g = ST.offer("g", ms[0], ms, "member", "@", "self", cosigners=ms[1:])
    W = secs("default_content@active")
    name = "default_content@active"
    p = opener("p", ms[0], name, "g", ("g",))
    ok = lambda n: [answer("a%d" % i, ms[i], "p", "approve") for i in range(1, n)]     # n approvals, the opener's among them
    ids = lambda n: tuple("a%d" % i for i in range(1, n))
    A = "CIRISConstitution#221: the base active, the caller's stated count"
    p5 = opener("p", ms[0], name + "@5", "g", ("g",))
    cases = [
        ("nine of thirteen members approve, counted over a stated twenty: no landing",
         [g, p] + ok(9), A + ": 2/3 of twenty is fourteen, more than the members seated", "open"),
        ("seven approve and a member lands at the close: the floor, a third of twenty",
         [g, p] + ok(7) + [receipt("r", ms[1], "p", 0), landing("L", ms[1], "p", "r", "landed", W, ids(7))], A, "landed"),
        ("six approve and a member lands at the close, naming them",
         [g, p] + ok(6) + [receipt("r", ms[1], "p", 0), landing("L", ms[1], "p", "r", "landed", W, ids(6))], A, "not landed"),
        ("seven object, the opener's approval apart, and a member lands the cancel at the close",
         [g, p] + [answer("o%d" % i, ms[i], "p", "object") for i in range(1, 8)] + [receipt("r", ms[1], "p", 0),
          landing("L", ms[1], "p", "r", "refused", W, tuple("o%d" % i for i in range(1, 8)))], A, "refused"),
        ("a stated count of five, fewer than the thirteen members seated: five approve, no landing",
         [g, p5] + ok(5), A + ", never smaller than the members the rows seat", "not landed"),
    ] + [("a stated count of %d, nine of thirteen members approve: no landing" % n,
          [g, opener("p", ms[0], name + "@%d" % n, "g", ("g",))] + ok(9),
          A + ", read whole on every target (no 32-bit cast)", "open") for n in (2 ** 32, 2 ** 32 + 13)]
    # strictly more than 2/3 of the stated count (the ruling of 2026-11-27): six need five, three need three
    S = "the ruling of 2026-11-27: strictly more than 2/3 of the base"
    for n, need in ((6, 5), (3, 3)):
        mn = ms[:n]
        gn = ST.offer("g", mn[0], mn, "member", "@", "self", cosigners=mn[1:])
        pn = opener("p", mn[0], name + "@%d" % n, "g", ("g",))
        cases += [("%d members over a stated %d: %d approve, no landing" % (n, n, need - 1), [gn, pn] + ok(need - 1),
                   S + ": %d of %d is not enough" % (need - 1, n), "open"),
                  ("%d members over a stated %d: %d approve, no landing" % (n, n, need), [gn, pn] + ok(need),
                   S + ": %d need %d" % (n, need), "landed")]
    return "default content above k (the base active: a stated count of twenty)", cases


WORLDS = (self_world, add_world, moderation_world, moderation_action_world, holders_world, halt_world, overturn_world,
          active_world)


def holds(need, got):
    if need is None: return None
    return (got != need[4:]) if need.startswith("not ") else (got == need)


def adversary_table():
    """One line per (window, case): the outcome under each rule, and whether the property the case reads holds."""
    out = []
    for world in WORLDS:
        title, cases = world()
        for name, rows, prop, need in cases:
            S = CK.concluded(CK.kept(rows), rule)
            o = outcomes(S, "p")
            landed = [r["id"] for r in K.sel(S.rows, kind="landing") if S.C[r["id"]]]
            out.append({"window": title, "case": name, "property": prop, "needs": need, "landing_concluded": bool(landed),
                        "outcome": o, "holds": {h: holds(need, o[h]) for h in RULES}})
    return out


if __name__ == "__main__":
    import resource
    resource.setrlimit(resource.RLIMIT_AS, (2 << 30, 2 << 30))
    last = None
    for t in adversary_table():
        if t["window"] != last: print("\n" + t["window"]); last = t["window"]
        print("  %s\n      landing concluded: %-5s  %s\n      %s: %s" % (
            t["case"], t["landing_concluded"], "  ".join("%s=%s" % (h, t["outcome"][h]) for h in RULES), t["property"],
            "-" if t["needs"] is None else "  ".join("%s:%s" % (h, "holds" if t["holds"][h] else "BROKEN") for h in RULES)))


# The five namings that make no row wait (CC 2.7.3; HELD.md): role -> the kind of row on which the role is no parent.
EXEMPT = {"prev": "content", "further_prev": "content", "answers": "content", "trusted_through": "end", "cites": "held_row", "head": "wide_occurrence"}


def naming_is_parent(kinds, roles):
    """THE one reading of "is this name a parent of the row that names it" (the crate's `naming::is_parent`). `kinds`: which of the four kinds
    the row is for this rule (`content`, `held_row`, `end`: a row that ends a seat, a key revocation or a `keeps` row, `wide_occurrence`), as the
    host states them; `roles`: every role the id is named under (`head`, `further_heads`, `prev`, `further_prev`, `target`, `answers`,
    `trusted_through`, `cites`, any other word for any other role). A name is no parent only where every role it is named under is one of the
    five for that kind of row; a name under no stated role is a parent.
    MUTATIONS, one for each naming made a parent again: prev_is_parent, answers_is_parent, trusted_is_parent, cites_is_parent,
    occurrence_head_is_parent; and any_role_exempts: one exempt role is enough, whatever else the row names the id as."""
    def exempt(role):
        if role in ("prev", "further_prev") and "prev_is_parent" in MUT: return False
        if role == "answers" and "answers_is_parent" in MUT: return False
        if role == "trusted_through" and "trusted_is_parent" in MUT: return False
        if role == "cites" and ("cites_is_parent" in MUT): return False
        if role == "head" and "occurrence_head_is_parent" in MUT: return False
        return EXEMPT.get(role) in kinds
    if not roles: return True
    if "any_role_exempts" in MUT: return not any(exempt(x) for x in roles)
    return not all(exempt(x) for x in roles)


def namer_of(r):
    """The kinds of row r for the rule, from the facts the row states (the crate's `window::is_parent_of` reads the same):
    `end`: an unseat of any scope, a resignation, a key revocation, a row of policy `self_roster_evict`, a `keeps` row, or a row that says `ends_or_keeps`;
    `held_row`: a receipt (the held row of a window); `content`: a row that states `content_prev` or `replies_to`; `wide_occurrence`: a row that
    states `occ_head`. MUTATIONS revoke_tt_waited: a key's own revocation is no end; list_ends_only: only an end of a list is one (the reading
    before 0.22.3); cites_on_every_row: every row is a held row."""
    kinds = set()
    list_end = r.get("policy") == "self_roster_evict" or (r["kind"] == "revoke" and "revoke_tt_waited" not in MUT) \
        or (r["kind"] == "unseat" and r.get("scope") in ("self", "key"))
    any_end = r["kind"] in ("unseat", "keeps") or (r["kind"] == "withdraw" and r.get("resigns")) or r.get("ends_or_keeps")
    if list_end or (any_end and "list_ends_only" not in MUT): kinds.add("end")
    if r["kind"] == "receipt" or "cites_on_every_row" in MUT: kinds.add("held_row")
    if r.get("content_prev") or r.get("replies_to") is not None: kinds.add("content")
    if r.get("occ_head") is not None: kinds.add("wide_occurrence")
    return kinds


def roles_of(r, n):
    """Every role row r names id n under, from the fields the row states."""
    roles = set()
    if n in (r.get("content_prev") or ()): roles.add("prev")
    if r.get("replies_to") == n: roles.add("answers")
    if n in (r.get("tt") or ()): roles.add("trusted_through")
    if n in (r.get("cites") or ()): roles.add("cites")
    if r.get("occ_head") == n: roles.add("head")
    elif n in (r.get("head") or ()): roles.add("further_heads")
    if r.get("target") == n: roles.add("target")
    for k in ("of", "obj", "receipt"):
        if r.get(k) == n: roles.add(k)
    if n in (r.get("parents") or ()): roles.add("parent")
    return roles


def parents_of(r):
    """Which of row r's `names` are its parents, from the row alone (the crate's `window::is_parent_of`): each name is asked of
    naming_is_parent, the one reading, with the row's kinds (namer_of) and the roles it names the id under (roles_of). A landing's every
    name is a parent. The kind of the row's object is its founding row's and may not be held, so it is not read.
    MUTATION references_are_parents: every name is."""
    if "references_are_parents" in MUT or r["kind"] == "landing": return r["names"]
    kinds = namer_of(r)
    if not kinds: return r["names"]
    return tuple(n for n in r["names"] if naming_is_parent(kinds, roles_of(r, n)))


ST.CK.PARENTS_RULE = parents_of
