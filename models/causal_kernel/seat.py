"""
seat.py: STANDING AS ONE SHAPE, over the causal kernel (kept, concluded, the cut) and kernel_lib.

A seat of key k in scope s over object o is live iff
    a kept, concluded OFFER by a conferrer names (k, s, o),
    a kept, concluded ACCEPTANCE by k is paired with that offer,
    neither is withdrawn by its own signer,
    and no counting cut removes it.

The conferrer is one parameter with three values (`conf` on the offer):
    self    the offer is signed by the object's own key: the object itself when it is a key, the signers or
            the named subjects of the row when it is a row (a group is the row that founded it)
    seat    the offer is signed by a key holding a live seat that may confer this one, and names that seat
            (`under`). Bounded depth. What a seat may confer is table data (CONFERS) or the `sub` mark.
    group   the offer counts when a tally of the live seats (`counted`, over `over`) at the head it names is
            met. The threshold is a row of manifests/governance_policy.json; a ranked row is the ranked tally.

Pairing. The acceptance names the offer (`of`), or the offer names the acceptance: the text has both orders
(a widening names the joiner's acceptance; a trust acceptance names the root's charter). A key that signed the
offer itself, as signer or as one of `cosigners` (several signatures on one row), has accepted by that.
A node's seat (scope `node`) over an infrastructure community, placed by the founders' count, needs no acceptance (a
node has no agency): by its scope and the object's kind alone. Every other seat needs the seated key's own consent; no
flag on a row waives it.

A cosignature is a voice for an offer or an unseat only when it names every head that row is counted over. A
voice given once is not a voice for a later row of the same content at another head.

What ends a seat.
    withdraw   a row naming the offer or the acceptance, signed by the signer of what it names, or by the
               holder against the offer that seats it. Read at the concluded layer: no standing is needed.
               A holder's withdrawal ends its own seat only; the conferrer's ends the offer for all it seats.
               The conferrer of a counted offer (conf=group) is the count, not the key that signed the row: that
               key's lone withdrawal ends nothing. A counted seat ends by its holder's withdrawal or a counted unseat.
    unseat     a CUT on the slot ("seat", k, s, o), by the object's own key (self) or by a count (group). Every
               offer on the slot in its past is ended, every offer and acceptance on the slot concurrent with
               it is void (cut.py), and an offer that names it is a new seat.
               Over a founding row that seats several keys no one of them is "the object's own key" against the
               others: a `self` unseat there concludes nothing, and ending such a seat takes the count.
    upstream   a seat conferred under another falls with it (the walk is run again on every read). A `self` offer
               over a founding row that seats several keys, signed by one of them, is live only while that
               signer's own founding seat is: it falls with it like any seat conferred under it.
    founding   a founding record (CC 4.5.4; `found`) lists its members in `to` and names its duty holders in
               `duty_holders`, a map from a duty to the members who hold it. It seats each listed member who signed
               it in `member`, and each holder an entry names, when a listed signer, in that duty: one row, no
               count, however many found it. A listed member who did not sign any founding row, with a map or without, is seated in nothing (a later
               acceptance does not seat it), and an entry naming a key that is no listed signer seats nothing. The
               seats end separately: a withdrawal of the founding row that names a duty (`scope`) ends that seat
               only; one that names no seat ends every seat the row gives its signer (an end of its stay).
               A founding row of scope `duty` with no map seats every key it names as a duty holder (HOLDS gives
               that seat `member`), as before.
    refused    a community's founding record is REFUSED WHOLE, seating nobody, where it carries a `duty_holders` map and
               names a holder who did not sign it (`founding_duty_holder_not_signer`), where several listed persons sign it
               and it names none (`founding_duty_holders_unnamed`), or where a declared duty (`moderate` always, the
               record's `duties`) is held by nobody (`founding_duty_unheld`); a later version carrying `duty_holders` is
               refused (`duty_holders_after_founding`). An entry naming a node's key, or an agent's key whose owner did not
               sign, concludes nothing for that entry only (`founding_duty_holder_node`,
               `founding_duty_holder_agent_owner_unsigned`), and the duties are asked again. A record one person signs may
               name none. founding_refusal gives the reason. A record with no `duty_holders` field at all, and a founding
               row of scope `duty`, are the older presentation and stand as they did (CC 4.5.4).
    person     a founding stands only where at least one signer is a PERSON, in any room kind (CC 3.1.3.2 "A node gives no
               acceptance" and "A node at founding"; CC 3.2 "Infrastructure does not vote"; CC 3.2 "Who owns a key": "A device
               cannot accept anything for itself"). A key is no person where ANY key record of it the reader holds has an
               identity type that includes `node` or `agent`. That is a fact of the key, read from every held record
               whatever order the rows came in, never from the founding's own past; a key with no such record held is a
               person. A founding no person signs is admitted, concludes nothing and seats nobody; its one reason is
               `no_person_founder` (it replaces `agents_only_founding`). Over a room that is not `infrastructure` a node's
               key is never seated, as founder or as member (CC 3.2 Trust + serve: a node serves "without being a member of
               any room"): the founding rule, every listed member signed, counts only the persons it lists, and a later
               admission of a node's key seats nothing. Over an `infrastructure` community the founding seats its listed
               nodes in scope `node` by the persons' signatures, a node never signs it, and it stands only where every
               PERSON it lists signed it; a node's standing is serve, store and replicate, never a vote. An owner binding
               is unchanged: the node's statement on it is proof of possession and the key's own signature, not an
               acceptance (CC 3.2). Ruled divergence, not changed here: admitting a node to an `infrastructure` community
               asks for the node's cosignature, where CC 3.1.3.2 says it "is seated by the founders' quorum on the widening
               alone"; the kernel admits less than the text and opens nothing.
    duty       over a community the founding record seats duty holders (a `duty_holders` map, or scope `duty`),
               who are equals (CC 4.5.4).
               A duty seat is conferred by a strict majority of the holders or by the lone holder, withdrawn by a
               strict majority of the others, never on fewer than two voices where there are two holders, and
               ended by a removal from the roster. A seat so conferred is rooted in the group: its conferrer's
               withdrawal or departure does not end it.
    member     a duty seat stands only where its holder holds the roster's seat over the same community at the
               same reading (a member seat, or the founding seat, which holds `member`). A conferral on a key that
               is not a member seats nobody, is no voice in a duty count, and stands with no further row once the
               key's widening lands. An end of the holder's stay ends the duty seats whose offers are in that
               end's past: a counted removal from the roster, or the holder's own withdrawal of a seat that holds
               `member` over the community. Nothing revives: a later admission does not seat an offer so ended. A
               conferral that is not in the end's past (made after it, or beside it) waits for the next admission
               like any conferral on a non-member. At tips the duty seat follows the folded roster.
               Over every community, whatever its founding row seats, and only a seat that makes its holder a duty
               holder (`duty`, a named duty, a duty the record declares): another seat, a node's detector seat for
               one, is not asked for membership. Who may place a duty (CC 4.5.4): the founding record, the duty
               holders' count (or the lone holder, duty_seat), or the members' election (the ranked tally); a
               members' admission count places none (duty_gate, CIRISConstitution#241).

An AI agent's key (CC 4.5.13). An agent "acts under its own key and has no vote"; "a recall and an election count
its persons alone". "No single key removes a member alone, and no duty holder removes another from the roster
alone. ... An AI agent's key is the exception. A moderator of the room MAY remove it alone and at once, and the
members may lift that act as they may any act of a moderator."
    the seat      an agent's key is seated over the room in scope `agent` (AGENT), a roster seat (ROSTER_SEATS) the
                  room's persons admit by their count. `Seats.roster(o)` is the whole roster, members and agents,
                  which content, wraps and audience read; `holders("member", o)` holds no agent. Every count of the
                  room is taken of persons (counted_keys): an agent's key is no voice and is not counted over,
                  whatever other seat it holds. An agent may hold a duty by its own duty seat, which stands on its
                  `agent` seat as a person's stands on its member seat, and acts alone within it.
    the removal   a counted unseat of one key's `agent` seat concludes on its signer's one voice where that signer
                  holds `moderate` over the object at the head the row names, whatever the room's protocol and
                  however many holders. The seat's scope says the key is an agent's. An unseat of a person's seat
                  so signed is counted as any removal is.
    the lift      the removal opens a `moderation_overturn` window (window.py: `window` on the row). The lift's
                  effect is a row: a counted offer of policy `moderation_overturn` that seats the key again, cites
                  the removal (`content`), names the newest counted changes in its own past (H4, no exemption), and
                  names objections (answers `object` to the removal). Its voices are the signers of those objections
                  and no other key; the removal's author is no voice, and the key it seats is an agent's, so it is
                  in no count. It concludes when those voices are a strict majority of the persons seated at BOTH
                  the removal's head and the lift's own heads (lift_base), the removal's author apart, never fewer
                  than two: the overturn's count. It restores and does not admit: the key it seats held its `agent`
                  seat at the removal's head.
                  No reading of the roster reads a window: until that row is written the key is out.
    in force      the removal is an act under the remover's `moderate` standing, and the seat walk counts it as a
                  live unseat only where the end rule (conferral_end.py, E2 to E8) gives it in force over the rows
                  held (removal_in_force, re-expressed over seat rows): an end of that standing, its own laying
                  down, a counted removal of it, or the other holders' counted withdrawal of its duty, takes it out
                  of force from the end's head on unless another duty holder's receipt of it (an `ack` naming it)
                  is held; a removal naming a head later than the end's, or having the end in its past, does not
                  count. Out of force, it ends nothing and the agent's key is seated again for that reader. Only another
                  standing live at the removal's head keeps it; nothing revives it (a moderator seated again signs
                  the removal again).

An invitation's end (CC 3.1.3.2 "Decline, withdrawal, expiry"): `expires_at` is REQUIRED on a proposal, after its
`asserted_at` and at most 30 days (PROPOSAL_MAX_SECONDS) later. A proposal with none, with no `asserted_at`, with an end not
after it or more than 30 days later is not valid (proposal_expiry_reason): no acceptance of it admits, no widening seats by it,
whatever else its rows say; proposal_state reads it `invalid`, a terminal answer of its own.

What the members' lift does not reach (CC 4.5.13): a takedown on an immediate-removal basis (liftable_basis); and the
moderator whose act was lifted takes no second bite (second_bite): no second act of the same kind on the same item, by the
same person, with a concluded lift in its past; an act its author withdrew was not lifted.

Tips wait (KERNEL.md section 7). When several counted acts on one object are concurrent, the holders of a scope
over it are the keys common to the tips, until a counted act names them all.

Built on, and the reader's line (checkpoint.py). A counted act counts only if every counted act among the heads it
names counts. With `own`, the counted acts that reader has acknowledged are its line: a counted act concurrent with
the line and counted over older heads does not count for that reader; one counted over the same head waits as a tip.
`checkpoint=True` turns on the group checkpoint, which is refused (it ranks lines by depth) and kept only to show why.

Layers. Whether an offer or an unseat was validly made is CONCLUDED: it reads the row and its concluded
ancestors only (the object's own key; the count over the head it names). Whether the seat is live now is
DERIVED: pairing, withdrawals, the cut and the walk. No instant, digest or list position is read.

stands(S, root, k, s, o): the bounded walk. A self-rooted seat has its offer's signer as root, a counted seat
has ("group", o), a conferred seat has the root of the seat it is under.
"""
import contextlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import causal_kernel as CK  # noqa: E402
import cut as CUT           # noqa: E402
import checkpoint as CP     # noqa: E402

K, R = CK.K, CK.row
sys.path.insert(0, os.path.join(ROOT, "models", "kernel_lib"))
from reexpress import ranked as RANKED, runoff as RUNOFF  # noqa: E402   the ranked count and its runoff order, already written over the library
DEPTH = 5                                       # CC 3.4.7: a delegation chain is at most five links

# ---- table data ----------------------------------------------------------------------------------------
# what a seat holds at zero hops (the root holds what it may confer), and what it may confer over which object
# CC 4.5.4 community law: "A community has members and duty holders, and no other tier." A founding record seats the
# duty holders it names, each by its own signature on it (scope `duty`); "Whoever founds a community alone is its first
# duty holder." A holder of any one duty is a duty holder. `founder` is kept only in the infrastructure community's
# sense (its operators, CC 3.2 T7), where it holds membership and no duty.
DUTIES = ("moderate", "review", "slash", "takedown")
HOLDS = {"duty": ("member",) + DUTIES, "founder": ("member",), "owner": ("steward",)}
CONFERS = {  # scope held -> (scopes it may confer, "same": over the same object | "holder": over the holder's own key)
    "duty": (("duty",) + DUTIES, "same"),     # alone only while the one duty holder (LONE); otherwise by the count
    "owner": (("resolve_deferral", "infra:attest", "operator"), "same"),
    "self": (("resolve_deferral", "takedown", "author", "custodian", "operator"), "same"),
    "root": (("attest", "infra:attest", "assure:age", "assure:capacity", "infra:attest_assurance", "infra:detect"), "holder"),
}
# what the holder of a seat over an object may end over that same object by a row of its own (a cut, so it takes
# standing). CC 2.4.1.1: "Its owner revokes it under the owner-binding, and that ends the owner-binding's standing.
# ... Only the key's own revocation ends its liveness, and neither of the others does" (the sentence of 2026-11-16;
# until 2026-11-23 this table read the owner's revocation as ending the key's registration). So the owner's
# revocation ends the owner's OWN seat, the binding, and nothing of the key's. The owner seat is the owner-binding: the
# owner's row and the key's own signature on it (CC 3.2, The first binding). The ender must be the ONE live owner
# over the ender's own past: `owner_of` "resolves to at most one key", and with two the key "MUST NOT be treated as
# owned by any of them" (CC 3.2), so with two live owners neither alone revokes (derived from those two sentences).
ENDS = {"owner": ("owner",)}
# seats whose ending is final: a revocation is "never withdrawn" (CC 2.4.1.1), so no offer re-seats the same key in the
# same scope over the same object once a concluded revocation of that slot is in its past.
# A roster seat named here (a room key's seat: `member`, `agent`) is final over a private room only (CC 3.1.3.2: "a
# member admitted again makes a fresh one"; the steward's decision of 2026-11-25 on CIRISConstitution#224: "a removed
# room key is not seated again", of any end of the seat, a resignation included). See _revoked_before.
FINAL = ("registered", "member", "agent")
# CC 4.5.4 (iv): "A duty seat is conferred by a strict majority of the duty holders, and withdrawn by a strict majority
# of the other duty holders, the holder concerned not counted. Where there are two holders or more, neither takes fewer
# than two voices. A lone duty holder confers alone, with the new holder's acceptance." Two policy names, counted
# over the duty holders at the head the row names; a seat conferred alone stands only if its signer was then the
# one duty holder, read over the offer's own past.
DUTY_POLICY = {"duty_confer": "confer", "duty_withdraw": "withdraw"}
MUT = set()       # named mutations, switched on by a check (formal/causal_kernel/check_rosters.py, the key instance)


def role_of(r):
    """The role a row states, as the seat rule reads it: the ONE reading of `role` (rust `role_of`). `role: member` on
    a row of scope `member` is no role (the role equals the scope; Server's invite states it). MUTATION
    member_role_blocks: it is a role (the reading before 0.6.8, which concludes nothing)."""
    w = r.get("role")
    if w == "member" and r.get("scope") == "member" and "member_role_blocks" not in MUT: return None
    return w


def policy_table(path=None):
    """policy row -> a predicate met(yes, n), from the enact rule of manifests/governance_policy.json."""
    path = path or os.path.join(ROOT, "data", "governance_policy.json")
    out = {}
    for f in json.load(open(path, encoding="utf-8"))["families"]:
        e = f.get("enact_rule") or {}
        if e.get("kind") == "fraction":
            num, den = e["num"], e["den"]
            # CC 4.5.13: "Enact is met by strictly more than its fraction of the base" (the table's decider,
            # enact_votes = n * base // d + 1); n/n, the whole set, is every member (votes() reads n >= d as the base)
            out[f["family"]] = ("atleast", num, den) if num >= den else ("strict", num, den)
        elif e.get("kind") == "strict_majority":
            out[f["family"]] = ("strict", 1, 2)
        elif e.get("kind") == "one_of_n":
            out[f["family"]] = ("one", 1, 1)
        elif e.get("kind") == "protocol":
            out[f["family"]] = ("protocol", 0, 0)               # the room's declared protocol: its founding record's
        elif e.get("kind") == "ranked_irv":
            out[f["family"]] = ("ranked", 0, 0)                  # the count is the ranked tally (formal/ranked_choice)
        else:
            out[f["family"]] = ("not_a_count", 0, 0)             # role_at: a seat, not a threshold
    return out


POLICY = policy_table()


ASSENT_BY_DEFAULT = ("self_roster_evict",)


def target_voice_cells(path=None):
    """policy row -> its `counted.target_voice` cell (data/governance_policy.json): `yes` the target of an addition is a
    full voice of the floor; `assent` the target of an eviction assents to it, and only assents (CC 3.3.6.4, "At two keys
    the quorum path is both keys"); `no` the target of an eviction is no voice of it."""
    path = path or os.path.join(ROOT, "data", "governance_policy.json")
    out = {f["family"]: ((f.get("counted") or {}).get("target_voice") or {}).get("value")
           for f in json.load(open(path, encoding="utf-8"))["families"]}
    # the rule, not an option (CC, 2026-12-16): the target of a removal from a self roster assents, whatever the vendored row
    # still states; a reader that wants the cell `no` states it (check_target_assent.py's `under`)
    for fam in ASSENT_BY_DEFAULT:
        out[fam] = "assent"
    return out


TARGET_VOICE = target_voice_cells()


def target_assents(policy):
    """The policy row reads `target_voice: assent`: the key an eviction names counts toward its approval where it signs the
    proposal or assents by an answer row, and its raised counts for nothing. MUTATION target_assent_unread: no assent
    of the target counts, as the cell `no` reads."""
    return TARGET_VOICE.get(policy) == "assent" and "target_assent_unread" not in MUT


def acts_table(path=None):
    """The act-to-policy binding (data/governance_policy_acts.tsv): one row per (act, scope, community kind), the policy
    rows it may take, and whether the counted row states one of them (`row`) or the act fixes it (`fixed`: the row
    states it or none, and a row stating another policy concludes nothing)."""
    path = path or os.path.join(ROOT, "data", "governance_policy_acts.tsv")
    out = []
    for line in open(path, encoding="utf-8"):
        if line.startswith("#") or not line.strip() or line.startswith("act\t"): continue
        act, scope, kind, policy, choice = line.rstrip("\n").split("\t")[:5]
        out.append((act, scope, kind, tuple(policy.split("|")), choice))
    return tuple(out)


# A row the model reads before the Constitution's table carries it, read only where the table has no row for its (act,
# scope, kind): a community's onward acceptance edge (trust_rows.py) is counted over its authority set as a duty
# conferral is (CC 4.5.4's authority_set(C), the ruling of 2026-11-27), being added to rc23-next. Drop it when it lands.
# A community's license seat (trust_rows.py, the issuer's standing) is conferred and withdrawn by its duty holders, as a
# detector seat is (the ruling of 2026-11-27): seat_confer / seat_withdraw of scope `license`. An affiliation's is its
# officers' act under its protocol (the officers ruling, built on persist-gaps).
# An affiliation's license seat is its body's act under its declared protocol (the ruling: its officers; until the
# officer body lands, body_of reads its members).
ACTS = acts_table()     # read by policy_in_force (the refusal), with the binding on (BOUND); policy pin 48f8195b

# The kind of an object (the acts table's `community_kind`, the policy table's `corridor` reading), from its founding row's
# scope: the scopes named here found an accord or a self roster; every other founding row founds a community. A key
# object is a self roster. An object with no founding row has no kind and no act.
# a founding row of scope `key` founds a voice's roster of room keys (CC 3.1.3.2): the table's kind `voice`, bound to the
# self roster's rows; a self roster's founding scope is `self`
KINDS = {"member": "community", "duty": "community", "holder": "accord", "self": "self", "key": "voice"}
# a person's own rosters: a self roster and a voice's roster of room keys (the table's kind `voice` is the self roster's
# door for a voice's keys), read alike by the person a key counts as
SELF_KINDS = ("self", "voice")


# THE PLACE A LIST IS READ IN (ONE_LIST.md, CIRISKernel#230). A list's place is its founding record's `room` (a voice's: the one private
# room), and OUTSIDE (None) where it has none (a self's). A reading in a place reads the lists placed there and no others; a reading with
# no place (ANY, the default of every caller and scene that existed before) reads every list of a key together, as before. A count over a
# private room reads the place of that room (count_persons); every other count reads OUTSIDE.
class _AnyPlace:
    def __repr__(self): return "ANY"
ANY = _AnyPlace()
PLACE = [ANY]


@contextlib.contextmanager
def in_place(place):
    """Read in `place` (a private room's id, None for outside every private room; ANY: every list, as before)."""
    PLACE.append(place)
    try: yield
    finally: PLACE.pop()


def list_place(g):
    """The place of the list founded by record g: the room a voice's founding record names, None (outside) for a self's."""
    return g.get("room") if KINDS.get(g.get("scope")) == "voice" else None


def in_this_place(g):
    """Whether the list founded by g is read in the place being read (every list where no place is)."""
    return PLACE[-1] is ANY or "place_unread" in MUT or list_place(g) == PLACE[-1]


def kind_of(by, obj, is_key=False):
    """The kind of obj: `self` for a key object; else, for a founding row, its scope read through KINDS, a community
    where KINDS names none (the binding reaches every room, whatever scope founds it); None for an object with no
    founding row held."""
    if is_key: return "self" if "key_kind_unread" not in MUT else None
    g = by.get(obj)
    if g is None or g["kind"] != "offer" or g.get("obj") != g["id"]: return None
    if "kind_unread" in MUT: return "community"                  # MUTATION: every founding row a community
    # the group kind of the founding record (a family record carries `family_key_id`): `family` or `community`; a
    # community's cohort_subkind then splits off an infrastructure community
    if g.get("group_kind") == "family": return "family"
    k = KINDS.get(g["scope"]) if "kind_partial" in MUT else KINDS.get(g["scope"], "community")   # MUTATION kind_partial
    # a community's record says whether it is an infrastructure community: `cohort_subkind` (any other value, or none,
    # is a community)
    if k == "voice" and "room_key_no_person" in MUT: return "community"   # MUTATION: a voice's roster read as a community: its room keys map to no person (lane G)
    if k == "community" and g.get("cohort_subkind") == "infrastructure" and "subkind_unread" not in MUT:
        return "infrastructure"
    # an affiliation (CC 3.4.7, CC 4.4.3.12: a licensing authority) is a community record whose `declared_cohort` is
    # `affiliations`
    if k == "community" and g.get("declared_cohort") == "affiliations" and "affiliation_unread" not in MUT:
        return "affiliation"
    return k


def roster_seat_offer(by, o, who):
    """o is an offer that seats a key in a self roster or a voice's roster of room keys, and is not `who`'s to withdraw. The
    founding row of a person's list is one (D12c): its withdrawal, by anybody, ends nothing; a voice's founding row is none. CC 3.3.6.4: "a seat in a self roster ends only by the roster's count", so nobody's
    withdrawal ends it. CC 3.1.3.2, of a room key: "Its seat in the voice is ended by the voice's own count or by the
    key's own withdrawal", so the key it seats leaves by withdrawing it and nobody else's withdrawal ends it. Such a
    withdrawal ends no seat. It is still a row its signer signed: where it names a newer head of a room, that signer's row
    at the old head is behind it as behind any other row (recount_on_growth). MUTATIONS roster_seat_ended: it ends the seat
    as any other offer's; room_key_stays: a room key's own withdrawal ends nothing either;
    founding_withdrawal_ends: the list's founding row is read as any other row."""
    if "roster_seat_ended" in MUT or o is None or o["kind"] != "offer": return False
    k = kind_of(by, o.get("obj"))
    if o.get("obj") == o["id"]: return k == "self" and "founding_withdrawal_ends" not in MUT
    return k == "self" or (k == "voice" and (who not in o["to"] or "room_key_stays" in MUT))


def union_row(r, by):
    """r is a counted unseat of a duty seat. CC 4.5.13: "A counted withdrawal of a seat ends it where its voices meet
    either count, the members' recall or the duty holders' own, and it states neither." So every such row is read by
    the union of the two counts, each over the row's own head, whatever `counted` or duty policy it states: the stated
    `counted` narrows nothing. MUTATION union_one_count: only the stated (or defaulted) count is read."""
    if "union_one_count" in MUT or r["kind"] != "unseat" or r.get("conf") != "group": return False
    if MUT & {"body_free", "recall_by_policy"}: return False
    obj, sc = r.get("obj"), r.get("scope")
    return sc is not None and kind_of(by, obj) == "community" and is_duty(sc, declared(by, obj)) \
        and sc not in ROSTER_SEATS and sc != "license" and not (sc == "detect" or sc.startswith("detect:")) \
        and sc not in ("record", "founder", "member")


DOORS = ("duty", "member")


def door_met(S, r, door, void=frozenset(), P=None):
    """Union row r's count at ONE door ("duty": the duty holders' withdrawal, CC 4.5.4; "member": the members' recall,
    CC 4.5.13), over r's own past and head (or over the rows P, r's head as given), with the keys `void` taken out of
    its voices."""
    memo = S.__dict__.setdefault("_doorc", {})
    key = (r["id"], door, frozenset(void), None if P is None else (tuple(r.get("head", ())), frozenset(q["id"] for q in P)))
    if key not in memo:
        if P is None: P = [q for q in S.Cs if q["id"] in S.anc.get(r["id"], ())]
        past = lambda a, b: a in S.anc.get(b, ())
        by = {q["id"]: q for q in P}
        f = in_force(r, by)
        g = next((g for g in f["all"] if g.get("counted") == door), None) if f is not REFUSED and "all" in f else None
        memo[key] = g is not None and _count_under(
            dict(r, **g, void_voices=frozenset(void) | r.get("void_voices", frozenset())), P, past, by)
    return memo[key]


def union_doors_all(S, r):
    """The doors read for a union row's voices (all, less a dropped line under the union_no_*_line mutations)."""
    return tuple(d for d in DOORS if not (d == "member" and "union_no_member_line" in MUT)
                 and not (d == "duty" and "union_no_duty_line" in MUT))


def union_bodies(S, r):
    """The bodies (`counted` values) a row sits on for the readers of its line (rule 4, head work, the tips): its own,
    and for a union row (union_row) BOTH doors' lines ("the row is on both lines"); whether a voice's standing on one
    door's line carries a count is judged per door where rule 4 reads it (t_void: door_met). MUTATIONS union_one_line:
    the line its stated `counted` names only; union_no_member_line, union_no_duty_line: that door's line dropped."""
    if "union_one_line" in MUT or not union_row(r, S.by): return (r.get("counted", "member"),)
    return union_doors_all(S, r)


def act_of(r, by, is_key=False):
    """The act a counted row is, decided from its kind, its scope and its object, never from the policy it states:
    (act, scope class, kind) as the acts table writes them, or None (not a counted act, or an object with no kind).
        community  an offer whose `content` names an unseat of the same seat (object, scope, keys) is the lift, of
                   that seat's scope (the table binds the agent's); an offer or unseat of a roster seat is an admission
                   or a removal of that seat; one of a detector seat (`detect:*`) is the holders' conferral or
                   withdrawal of that seat; an offer of `moderate` under the ranked count is the election's seating
                   (THE ONE ACT READ FROM THE STATED POLICY, for this tag: the election is not answered safely by it);
                   another offer of a duty is the duty holders' conferral; an unseat of a duty is the recall, read
                   by the union of the two counts (CC 4.5.13: "it states neither"; `counted` is ignored, union_row). Any other scope, or none, is no
                   act.
        accord     a counted row over the selection (`selection`) is a steward purge; any other is a standing act.
        self, voice  an offer or unseat of a key, or of the roster's own seat, admits or removes a key (a voice's room
                   keys: a founding scope `key`, CC 3.1.3.2).
    Nothing opens an election (CC 4.5.13): the acts table has no row for one.
    A moderator's lone removal is a removal by its shape; whether it is counted at all is the seat rule's."""
    # the halt's confirmation (the ruling of 2026-11-28): a cosigned accord:lifecycle:confirmed row naming a halt of the
    # accord it is over is halt_confirm, counted by accord_halt (MUTATION confirmation_no_act)
    if r["kind"] == CONFIRMED and "confirmation_no_act" not in MUT:
        return ("halt_confirm", "halt", "accord") if confirmed_halt(r, by) is not None and kind_of(by, r.get("obj")) == "accord" else None
    if r["kind"] not in ("offer", "unseat") or r.get("conf") != "group": return None
    obj, sc, offer = r.get("obj"), r.get("scope"), r["kind"] == "offer"
    kind = kind_of(by, obj, is_key)
    if kind is None: return None
    if sc is None and kind != "accord": return None    # no scope: no act (as the crate)
    if kind == "family":
        # a family's acts (the table's family rows): an admission and a removal of a member, a promotion to and a
        # demotion from the founder role (counted as an admission and as a removal: F1), a change of the record and its
        # dissolution. No duty seat, no moderator, no agent (F4)
        if sc == "record" and offer:
            return ("dissolve" if r.get("dissolved_at") is not None else "record_change", "record", kind)
        if sc == "agent":
            # an agent's seat over a family: admitted and removed under the family's protocol, lifted by the members'
            # check (the table's rows of scope `agent`, kind `family`)
            c = lifted(r, by)
            if offer and c is not None and c["kind"] == "unseat" and c.get("obj") == obj and c.get("scope") == sc \
                    and tuple(c.get("to", ())) == tuple(r.get("to", ())): return ("lift", sc, kind)
            return ("admit" if offer else "remove", sc, kind)
        if sc in ("member", "founder"): return ("admit" if offer else "remove", "member", kind)
        return None
    if kind == "community":
        c = lifted(r, by)
        if offer and sc == "act" and c is not None and family(c) in LIFTABLE and c.get("obj") == obj:
            return ("lift", "act", kind)                     # the lift of a duty holder's lone act
        if offer and c is not None and c["kind"] == "unseat" and c.get("obj") == obj and c.get("scope") == sc \
                and tuple(c.get("to", ())) == tuple(r.get("to", ())) and "lift_unread" not in MUT:
            return ("lift", sc, kind)                        # the seat re-seated: the table's row is of scope `agent`
        if sc in ROSTER_SEATS: return ("admit" if offer else "remove", sc, kind)
        # a license seat (the issuer's standing over the community, trust_rows.py): conferred and withdrawn by the duty
        # holders' count; its holder is no duty holder
        if sc == "license" and "license_seat_unread" not in MUT:
            return ("seat_confer" if offer else "seat_withdraw", "license", kind)
        # a detector seat (CC 4.5.7: `detect:{list id}`, conferred and "withdrawn by the count of (iv)"): no declared duty
        if (sc == "detect" or sc.startswith("detect:")) and "detect_unread" not in MUT:
            return ("seat_confer" if offer else "seat_withdraw", "detect", kind)
        # a change of the community's record (its consensus_protocol, say): the act record_change
        if sc == "record" and offer and r.get("dissolved_at") is not None: return ("dissolve", "record", kind)
        if sc == "record" and offer and "record_unread" not in MUT: return ("record_change", "record", kind)
        dec = declared(by, obj)
        if not is_duty(sc, dec): return None
        if offer:
            # THE ONE ACT READ FROM THE STATED POLICY: the election is not answered safely by this tag, and a caller must
            # not rely on a ranked seating (CIRISConstitution#241: the election is out of 0.5.0)
            # the election seats `moderate` alone (CC 4.5.13): a ranked offer of another duty is that duty's conferral
            if K.rule(POLICY, r.get("policy"), ("unknown",))[0] == "ranked" and "election_unread" not in MUT \
                    and (sc == "moderate" or "election_any_duty" in MUT):
                return ("election_seating", "moderate", kind)
            return ("duty_confer", "duty", kind)
        if "recall_by_policy" in MUT:
            holders = K.rule(POLICY, r.get("policy"), ("unknown",))[0] == "duty"
            return ("duty_withdraw" if holders else "recall", "duty", kind)
        # the body counted is the act's (CC 4.5.4 (iv), 4.5.13): the duty holders exactly (`duty`) withdraw a duty, the
        # members exactly (persons: agents and nodes are in no base) recall its holder; any other body is no act
        # CC 4.5.13: a counted withdrawal of a seat "states neither" count: the union of the two counts reads it, and
        # the `counted` it states is ignored (union_row; MUTATION union_one_count reads it as before)
        if union_row(r, by): return ("recall", "duty", kind)
        counted = r.get("counted", "member")
        if "body_free" in MUT: return ("duty_withdraw" if is_duty(counted, dec) else "recall", "duty", kind)
        if counted == "duty": return ("duty_withdraw", "duty", kind)
        if counted == "member": return ("recall", "duty", kind)
        return None
    if kind == "infrastructure":
        # the founders' own roster, and a node's seat (placed and removed by the founders' count; no voice, no base)
        if sc == "record" and offer and "record_unread" not in MUT and "infra_record_frozen" not in MUT:
            return ("record_change", "record", kind)
        return ("admit" if offer else "remove", sc, kind) if sc in ("founder", NODE) else None
    if kind == "accord":
        # a steward purge (CC 2.4.1.1, CC 3.3.2): a counted row over the selection the trust root's holders count
        if sc == "selection" and "purge_unread" not in MUT: return ("purge", "selection", kind)
        return ("standing_act", "any", kind)
    if kind == "affiliation":
        # an affiliation's acts (the table's affiliation rows, CC 4.4.3.12): an appointment of a member (the appointee's
        # acceptance is the second consent), a removal of one (affiliation_removal), a promotion to and a demotion from
        # the officer role (counted as an appointment and as a removal, as a family's founder role), a change of the
        # record and its dissolution. No duty seat
        if sc == "record" and offer:
            return ("dissolve" if r.get("dissolved_at") is not None else "record_change", "record", kind)
        if sc in ("member", OFFICER) and (not offer or "affiliation_admit_unread" not in MUT):
            return ("admit" if offer else "remove", "member", kind)
        if sc == "license" and "license_seat_unread" not in MUT:
            return ("seat_confer" if offer else "seat_withdraw", "license", kind)
        return None
    if kind in ("self", "voice"):
        # a self roster's keys, and a voice's room keys (CC 3.1.3.2: the self roster's door, kind `voice`)
        own = by.get(obj, {}).get("scope")
        return ("admit" if offer else "remove", "key", kind) if sc is not None and sc in ("key", own) else None
    return None


# The closed set of protocols a community's record may declare (CC 3.3.4; data/consensus_protocols.tsv, its `kind`
# column): each a count over a body, for an admission and for a removal. A word outside the set is no protocol. A
# quorum's number, and a weighted count's weights and threshold, are the RECORD's (the word, and the record row that
# states it), never a counted row's. The kind each word parses to, read by met()/count_of() as a policy row is.
PROTOCOL_KINDS = ("founder_only", "unanimous", "majority", "quorum:{m}/{n}", "weighted:{rubric}")


def protocol_sheet(path=None):
    """data/consensus_protocols.tsv as data: the head of each kind (protocol_rule's kind) -> its row's cells."""
    path = path or os.path.join(ROOT, "data", "consensus_protocols.tsv")
    out = {}
    for line in open(path, encoding="utf-8"):
        if line.startswith("#") or not line.strip() or line.startswith("kind\t"): continue
        kind, count_set, rule, removal_set, removal_rule = line.rstrip("\n").split("\t")[:5]
        head = kind.split(":")[0] if kind.split(":")[0] in ("quorum", "weighted") else kind
        out[head] = dict(count_set=count_set, rule=rule, removal_set=removal_set, removal_rule=removal_rule)
    return out


SHEET = protocol_sheet()


def removal_floor(path=None):
    """A community's removal floor, read from the policy table's community_remove row (its floor cell, `2 voices` at
    pin a304b485: "never fewer than two voices, so a room of two removes nobody"); 0 where the cell states none."""
    path = path or os.path.join(ROOT, "data", "governance_policy.json")
    for f in json.load(open(path, encoding="utf-8"))["families"]:
        if f["family"] == "community_remove":
            fl = f.get("floor_rule") or {}
            return fl.get("count", 0) if fl.get("kind") == "voices" else 0
    return 0


REMOVAL_FLOOR = removal_floor()
# CC 4.5.13: "In a community the floor is never fewer than two voices"; CC 3.1.3.2: "A removal has no such second voice,
# so one signature never removes". The text's floor stands where the table's cell is missing or reads less: a
# community's counted removal takes at least two voices besides the keys it removes (community_floor). A FAMILY's counted
# removal of a member (a person's seat) takes the same floor under every protocol but one (the owner's decision of
# 2026-12-24, reversing the ruling of 2026-11-30 that a family has none): at least two voices besides the member
# removed, under majority, unanimous, quorum and weighted, so in a family of two nobody is removed and resignation is
# the exit. The one exception, kept here and named so it is easy to change, is `founder_only` (FAMILY_FLOOR_EXEMPT):
# one active founder removes alone. A member's lone removal of an AGENT's key is no counted removal of a member and
# is unchanged; so is a demotion from the founder role (not asked: CC 3.1.3.2 states the floor for a removal of a
# member). What binds a family under every protocol is also that an admission is two consents, founder_only included.
FLOOR_TWO = 2
FAMILY_REMOVAL_FLOOR = 2
FAMILY_FLOOR_EXEMPT = ("founder_only",)


def community_floor():
    """The voices a community's counted removal takes besides the keys it removes: the table's cell, never fewer than
    the text's two (MUTATION removal_floor_cell_only: the cell alone, so a law with no cell removes on one voice)."""
    return REMOVAL_FLOOR if "removal_floor_cell_only" in MUT else max(REMOVAL_FLOOR, FLOOR_TWO)


def _count(w):
    """A whole number of the protocol word: one to nine digits, no leading zero (one spelling per number)."""
    return int(w) if 1 <= len(w) <= 9 and w.isascii() and w.isdigit() and w[0] != "0" else None


def protocol_rule(word):
    """The protocol a record's word names: (kind, m, n) with kind one of PROTOCOL_KINDS' heads and m, n a quorum's
    numbers (None otherwise), or None for a word outside the set."""
    if not isinstance(word, str): return None
    if word in ("founder_only", "unanimous", "majority"): return (word, None, None)
    if "protocol_set_open" in MUT: return (word, None, None)     # MUTATION: any word is a protocol (read as majority)
    if word.startswith("quorum:") and word.count("/") == 1:
        m, n = (_count(x) for x in word[len("quorum:"):].split("/"))
        if m is not None and n is not None and m <= n: return ("quorum", m, n)
        return None
    if word.startswith("weighted:") and len(word) > len("weighted:"): return ("weighted", None, None)
    return None


def founders_of(by, obj):
    """The founders an infrastructure community's founding row seats: its signers that are among its `to` (a founding
    row seats the keys that signed it; a signer it does not name is seated in nothing, and is no founder). Its own word
    is checked against their number; every later count reads the founder seats at its own heads (P1, Q5)."""
    g = by.get(obj)
    if g is None: return 0
    return len(signers(g) if "founders_all_signers" in MUT else signers(g) & frozenset(g["to"]))   # MUTATION


def infrastructure_rule(word):
    """The word an infrastructure community's record may state (CC 3.2, "Live and stalled"): `quorum:M/N`, M an
    absolute count of founder voices, at least 2, and the strict majority of N (N // 2 + 1); N the cap on its active
    founders. The rule (kind, m, n), or None for any other word (`quorum:1/1`, `quorum:2/5`, `quorum:3/3`, `majority`:
    federation_community_consensus_protocol_violation, the kernel concludes nothing under it). M is never recomputed
    from the founders held, and a leaving never lowers it."""
    pr = protocol_rule(word)
    if pr is None or pr[0] != "quorum" or pr[1] < 2: return None
    if pr[1] != pr[2] // 2 + 1 and "infra_any_quorum" not in MUT: return None   # MUTATION: any quorum
    return pr


def stalled_recovery(r, P, past):
    """The one row an infrastructure room admits without its founders' count while stalled (CC 3.2): a widening whose
    only change is one added founder seat, for a key named by a row (`bundle`) counted at a strict majority over the
    holders of the bundle in force of the root the room stands under, whose `scope` names this room, signed by the
    named key. With no trust root read (TRUST_ROOT), the kernel holds no bundle holders, so such a row is UNDECIDED: the
    reason `stalled_recovery_needs_bundle`
    (the seat rule concludes nothing for it), or None for a row of another shape. The checks for when the trust root's
    fold is in the kernel: the counted row names the bundle in force; its `scope` names this room; the key's identity
    type includes `user` and excludes `node`; the widening is signed by the named key; only while stalled; only one
    founder seat; nothing else changed."""
    by = {q["id"]: q for q in P}
    if r["kind"] != "offer" or r.get("bundle") is None or r.get("scope") != "founder": return None
    if kind_of(by, r.get("obj")) != "infrastructure" or len(r.get("to", ())) != 1 or r["to"][0] not in signers(r): return None
    rec = protocol_record(by, r["obj"])
    pr = infrastructure_rule(rec.get("consensus_protocol")) if rec is not None else None
    if pr is None: return None
    founders = members_at(P, past, r["obj"], r.get("head", ()), "founder") - count_left(P, past, r["obj"], "founder")
    return "stalled_recovery_needs_bundle" if len(founders) < pr[1] + 1 else None


def stalled_recovery_waits(r, P, past):
    """stalled_recovery, naming the row it waits on: the grant the widening names (`bundle`), where r is a stalled
    room's recovery widening; None where stalled_recovery is None (MUTATION waits_names_nothing: None always)."""
    if "waits_names_nothing" in MUT: return None
    return r["bundle"] if stalled_recovery(r, P, past) is not None else None


def recovery_waits(r, P, past):
    """The row a refused recovery widening waits on: with no trust root read, the grant a stalled widening names; with
    one, the row the root lacks (Root.grant_waits) where the refusal is the grant's own. None: the refusal is about rows
    held."""
    view = TRUST_ROOT[-1]
    if view is None: return stalled_recovery_waits(r, P, past)
    ok, why = recovery_verdict(r, P, past)
    if ok or why in ("not_a_recovery", "recovery_changes_more", "not_stalled", "not_signed_by_named_key",
                     "grant_scope_not_this_room", "grant_identity_not_user"):
        return None
    return view[0].grant_waits(r["bundle"], view[1])


# the row the seat rule being asked waits on (seat_rule_why): [row id, the row it waits on], innermost last
_WAITS = []


def seat_rule_why(r, P, past, table=None, other=None):
    """seat_rule, telling a row that waits from one that concludes nothing: True or False over the rows read, or
    ("waits", x) where it concludes nothing only for want of row x, which the caller does not hold. The rule over a kept
    row reads only its concluded ancestors, which no arrival changes; the one read outside them is the trust root's, for
    a stalled room's recovery widening (recovery_waits). False concludes nothing with all it reads held."""
    _WAITS.append([r["id"], None])
    try:
        v = seat_rule(r, P, past, table, other)
        w = _WAITS[-1][1]
    finally:
        _WAITS.pop()
    return ("waits", w) if not v and w is not None else bool(v)


def group_of(rows, gid):
    """The group a reference naming it BY ID ALONE resolves to (an acceptance edge to a community, a licence's
    authority, overseen_by, a root grant's room token, a listing's group: the Constitution's ruling that such a
    reference never picks between two founding rows). The founding rows held under gid: those whose own id is gid or
    that declare it (`group_id`). Exactly one: its id (the object). Two or more: ("rivals", their ids ascending), and the
    reference concludes nothing. None held: None (MUTATION group_first_founding: the first of the rivals)."""
    held = sorted({r["id"] for r in rows if r.get("obj") == r["id"]
                   and (r["id"] == gid or r.get("group_id") == gid)})
    if not held: return None
    if len(held) == 1 or "group_first_founding" in MUT: return held[0]
    return ("rivals", tuple(held))


def group_at(by, head):
    """The group a reference naming a row of its chain resolves to: the object of held row `head`, whatever other
    founding rows share its declared id. None where it is not held or carries no object."""
    r = by.get(head)
    return r.get("obj") if r is not None else None


def infra_live(S, obj, at):
    """Infrastructure room obj's liveness at held row `at` (CC 3.2, "Live and stalled"): the founder seats at `at` as a
    head (the concluded rows at or before it), less the keys whose leaving is among them, against the M of the record
    in force there: "live", or ("stalled", active, M). None where `at` is not held or not concluded, or obj is no
    infrastructure room there with a quorum word (MUTATION live_at_m: live at M; live_at_founding: the seats read at
    the founding row, not at `at`)."""
    if at not in S.by or not S.C.get(at): return None
    P = [q for q in S.Cs if q["id"] in S.anc[at] or q["id"] == at]
    by = {q["id"]: q for q in P}
    past = lambda a, b: a in S.anc.get(b, ())
    if kind_of(by, obj) != "infrastructure": return None
    rec = protocol_record(by, obj)
    pr = infrastructure_rule(rec.get("consensus_protocol")) if rec is not None else None
    if pr is None: return None
    active = members_at(P, past, obj, (obj,) if "live_at_founding" in MUT else (at,), "founder")
    active = active - count_left(P, past, obj, "founder")
    m = pr[1]
    return "live" if len(active) >= m + (0 if "live_at_m" in MUT else 1) else ("stalled", len(active), m)
def affiliation_removal(r, by):
    """A counted removal of a member of an affiliation (the acts row remove / member / affiliation:
    affiliation_member_action | cosigned_act)."""
    return r["kind"] == "unseat" and r.get("conf") == "group" and r.get("scope") in ("member", OFFICER) \
        and kind_of(by, r.get("obj")) == "affiliation"


# ---- the countersign of a one-seat affiliation's act against a member (CC 4.4.3.12; the Constitution's
# formal/affiliation/Affiliation.lean, `admitted` and `validCountersign`) -----------------------------------------
# the record member that names the body that conferred or oversees the affiliation (the Constitution's ruled name:
# optional, one group id, changed like any record member; absent, only the designated official countersigns)
OVERSEEN_BY = "overseen_by"
OFFICER = "officer"     # the canonical MemberRole of an affiliation's deciding seat (CC 4.4.3.12)


def authority_body(Q, obj):
    """The keys a group's own authority is counted over (one source of the body rule, for the seat rule's readers):
    an affiliation's officers (CC 4.4.3.12, the ruling on officers; MUTATION affiliation_body_members: its members);
    any other community's duty holders (CC 4.5.4). `Q` a Seats reading."""
    if kind_of(Q.S.by, obj) == "affiliation":
        return Q.holders("member" if "affiliation_body_members" in MUT else OFFICER, obj)
    return Q.holders("duty", obj)


def protocol_body(Q, obj):
    """The keys a group's declared protocol is counted over: an affiliation's officers, any other community's members."""
    if kind_of(Q.S.by, obj) == "affiliation" and "affiliation_body_members" not in MUT: return Q.holders(OFFICER, obj)
    return Q.holders("member", obj)


def record_newest(by, obj):
    """The newest versions of obj's record over `by` (its counted changes, scope `record`; the founding row where there is none),
    each a whole record; none where the founding row is not held."""
    g = by.get(obj)
    if g is None or g["kind"] != "offer" or g.get("obj") != g["id"]: return []
    vs = [q for q in by.values() if q["kind"] == "offer" and q.get("conf") == "group" and q.get("obj") == obj
          and q.get("scope") == "record" and in_force_change(q, by)]
    if not vs: return [g]
    anc = {q["id"]: K.ancestors(by, q["id"]) for q in vs}
    return [q for q in vs if not any(q["id"] in anc[x["id"]] for x in vs)]


def record_value(by, obj, field):
    """The value a field of obj's record in force has over `by` (the concluded rows of a row's past): the newest
    versions of the record there (its counted changes, scope `record`; the founding row where there is none), each a
    whole record. None where they disagree, or where the record states none."""
    g = by.get(obj)
    if g is None or g["kind"] != "offer" or g.get("obj") != g["id"]: return None
    vs = [q for q in by.values() if q["kind"] == "offer" and q.get("conf") == "group" and q.get("obj") == obj
          and q.get("scope") == "record" and in_force_change(q, by)]
    if not vs or "official_at_founding" in MUT: return g.get(field)      # MUTATION: the founding record alone
    anc = {q["id"]: K.ancestors(by, q["id"]) for q in vs}
    newest = [q for q in vs if not any(q["id"] in anc[x["id"]] for x in vs)]
    vals = {q.get(field) for q in newest}
    return vals.pop() if len(vals) == 1 else None


def deciding_seats(P, past, obj, heads):
    """An affiliation's deciding seats at the heads: its officers (CC 4.4.3.12, the ruling on officers), the members
    whose seat carries the `officer` role there (the founding record's signers listed with it, and those appointed or
    promoted with it since, less demotions, lay-downs and leavings). A member with no role is subject to the body's
    power and no voice (a charter granting one is not read: a gap). MUTATION officer_from_founders: the founding
    record's seated signers, while members (the reading before the ruling)."""
    if "officer_from_founders" in MUT:
        g = {q["id"]: q for q in P}.get(obj)
        if g is None: return frozenset()
        return (signers(g) & frozenset(g["to"])) & members_at(P, past, obj, heads, "member")
    return members_at(P, past, obj, heads, OFFICER)


AFFILIATION_PATHS = ("affiliation_member_action", "cosigned_act")


def affiliation_path(r, P, past):
    """The one reading of an affiliation's two paths (the Constitution's ruling), wherever the acts row's choice
    `affiliation_member_action|cosigned_act, row` is read (a removal and the lone acts, through affiliation_count; a
    change of the record, a dissolution, a license seat, through in_force; an accepted trust edge, in trust_rows):
    affiliation_member_action is the one-officer countersigned path, its voices exactly one officer and the eligible
    outside voice on the act's row (G15), so a body of two officers or more does not meet it; cosigned_act is the
    officers under the declared protocol, the path of two officers or more. The officers are counted BY PERSON, at the
    act's own heads over its own object (an edge's: its body). True where the row states neither path (MUTATION
    affiliation_path_unread: either path for any body)."""
    word = r.get("policy")
    if word not in AFFILIATION_PATHS or "affiliation_path_unread" in MUT: return True
    obj = act_obj(r)
    if kind_of({q["id"]: q for q in P}, obj) != "affiliation": return True
    n = len(as_persons(deciding_seats(P, past, obj, act_heads(r, P, past)), P, obj))
    return n == 1 if word == "affiliation_member_action" else n >= 2


def affiliation_count(r, P, past):
    """The path the row states first (affiliation_path), then Affiliation.lean `admitted` for a removal: the body's own signature (every voice a deciding seat, at least
    one), and where the body has one deciding seat, the act stands as a PROPOSAL (CC 4.5.5's reconsideration path):
    it concludes, and is in force only where a countersign names it (Seats); a body of two or more seats decides on
    two voices at least, the member removed not counted (CC 4.5.13; MUTATION two_voices_unread: on one)."""
    # the path the row states, before the officers are read (affiliation_path)
    if not affiliation_path(r, P, past): return False
    obj = r["obj"]
    seats = deciding_seats(P, past, obj, r.get("head", ()))
    vs = voices(r, P)
    off = frozenset(k for k in vs if officer_key(P, k, seats, obj))     # the officers' voices, by person
    if not off: return False
    if len(as_persons(seats, P, obj)) == 1:
        # the officer's voice, and any outside voice on the row an eligible countersigner (G15): its decision
        # (MUTATION outside_voice_taken: any outside voice taken)
        return "outside_voice_taken" in MUT or vs - off <= countersigners(r, P, past)
    if off != vs: return False
    targets = act_targets(r, {q["id"]: q for q in P})
    yes = persons_of(vs, seats, P, obj, room=obj) - as_persons(targets, P, obj) - frozenset(rep_of(P, t, room=obj) for t in targets)
    return len(yes) >= (1 if "two_voices_unread" in MUT else 2)


def officer_key(P, k, seats, obj, near=None):
    """Key k is one of the officers' keys over P, BY PERSON (ruled on CIRISConstitution#224, as every count): a key
    of the deciding seats, or another live key of an officer's person (its own device). The person is read in P, the
    act's own past, as every count reads it (the rival foundings are read at the row too): a verdict for a presented
    row is fixed by its past, so a binding concurrent with the act, or written after it, does not make an outside
    voice the officer's own (the unlinked-keys residual, stated once). MUTATION officers_by_key: the seats' keys
    alone."""
    if k in seats: return True
    if "officers_by_key" in MUT: return False
    op = as_persons(seats, P, obj)
    # a key the affiliation has seated as a machine is no officer's device (KEY_IN_ROOM.md 3): read at the act's own past (`near`, where P holds more than it)
    if machine_here(P, near, obj, k): return False
    return rep_of(P, k, room=obj) in op or rep_of(P, k, member=True) in op


def against_member(u, by):
    """u is one of the four acts against a member of an affiliation (CC 4.4.3.12): a removal, a quarantine, a slashing
    verdict, a takedown of the member's content (the table's affiliation rows, policy pin 8ec76cce)."""
    return affiliation_removal(u, by) or (family(u) in LONE_ACTS and kind_of(by, u.get("obj")) == "affiliation")


# ---- THE re-count on growth (the DRY item; r81 B2 generalised to every conferral, attack-r's r95 f2/f5) -----------
def body_change(q, o):
    """A change of group `o`'s body: a counted act over it (conf group, naming its head), or a single key's own or
    conferred offer of a seat over it other than a roster seat (a lone conferral of a duty, an officer or license seat)."""
    if q["kind"] not in ("offer", "unseat") or q.get("obj") != o or q["id"] == o:
        return False
    if q.get("conf") == "group":
        return bool(q.get("head"))
    return q.get("conf") in ("self", "seat") and q.get("scope") not in ("member", AGENT)


def growth_of(S, o):
    """The rows that GROW group `o`'s body among the concluded rows S holds: its changes that seat (body_change, an
    offer) and the acceptances completing them (a one-officer body's countersign is a voice on the act's own row,
    G15). An end is no growth: the end rule reads it (an end cuts what it ends that is not in its past; MUTATION
    growth_ends_read: an end read as growth too)."""
    grows = lambda q: body_change(q, o) and (q["kind"] == "offer" or "growth_ends_read" in MUT)
    return [q for q in S.Cs if grows(q) or (q["kind"] == "accept" and q.get("of") in S.by and grows(S.by[q["of"]]))]


def _duty_scope(S, o, sc):
    return sc is not None and (sc == "duty" or is_duty(sc, declared(S.by, o)))


def one_batch(S, q, c, o):
    """One key's concurrent lone conferrals over one group are ONE BATCH (the Constitution's ruling of 2026-11-29, the
    duty ruling stated once): growth row `c` (or the offer it accepts) and act `q`, both a single key's own or
    conferred offer over `o` by the same key, of any seat a lone key may confer (a duty, an officer seat, a license,
    any non-roster seat), are no growth against each other; each is read at the head it names. Unchanged: growth from
    another signer, a counted act, and the signer's own LATER row still re-count it; a row behind the reader's line
    or a self-fork is void before any batching; a one-officer affiliation's outside countersign and the lone-offer
    rule apply to each row. The stated residual: a lone holder's concurrent conferrals are not judged against each
    other until the room's next counted change. MUTATION lone_batch_unread (no batch), lone_batch_duty_only (the
    reading before the ruling: duty conferrals only)."""
    if "lone_batch_unread" in MUT:
        return False
    off = S.by.get(c.get("of")) if c["kind"] == "accept" else c
    lone = lambda x: x is not None and x["kind"] == "offer" and x.get("conf") in ("self", "seat") \
        and ("lone_batch_duty_only" not in MUT or _duty_scope(S, o, x.get("scope")))
    return lone(q) and lone(off) and off["signer"] == q["signer"]


def concurrent_growth(S, q, o, void=frozenset()):
    """The growth of `o`'s body the reader holds concurrent with row `q` (neither in the other's past), none void
    (MUTATION growth_held_unread: none read)."""
    if "growth_held_unread" in MUT:
        return []
    # (an acceptance of a void offer is void growth too: it completes nothing; and growth from behind q is none,
    # behind_act: an acceptance of an offer in q's own past among it, so its accepter alone voids nothing by timing,
    # r97 A1)
    return [c for c in growth_of(S, o) if c["id"] != q["id"] and c["id"] not in void and c.get("of") not in void
            and c["id"] not in S.anc[q["id"]] and q["id"] not in S.anc[c["id"]] and not one_batch(S, q, c, o)
            and not behind_act(S, c, q)]


def behind_act(S, c, q):
    """Growth row `c` (or the offer it accepts) is BEHIND act `q`: every head it names is in q's own past, and q names
    a head c's line has not reached (a row written at an older head than q's, from the old past). It is no growth
    against q: q was counted at a newer head, and a row from behind it is the one re-counted (the Constitution's ruling
    on the batch, r98: the signers' own later row makes their new row at the old head a self-fork; the reader's line
    past the head makes it behind the line). MUTATION behind_grows: it is growth too."""
    if "behind_grows" in MUT: return False
    x = S.by.get(c.get("of")) if c["kind"] == "accept" else c
    if x is None: return False
    hx, hq = set(x.get("head", ())), set(q.get("head", ()))
    if not hx or not hq or not hx <= S.anc[q["id"]]: return False
    reached = hx | {a for h in hx for a in S.anc.get(h, ())}
    return not hq <= reached


def with_growth(S, q, o, void=frozenset(), growth=None):
    """The concluded rows `q`'s authority over `o` is re-counted over: its own past, with the concurrent growth the
    reader holds (`growth`, else concurrent_growth) and their pasts (the body at the newest counted changes the reader
    holds)."""
    ids = set(S.anc[q["id"]])
    for c in (concurrent_growth(S, q, o, void) if growth is None else growth):
        ids |= {c["id"]} | set(S.anc[c["id"]])
    # the grown body drops the ends the reader holds (r97 V1, V2): every end of a seat over `o` that does not have q
    # in its past (an end after q cuts nothing of it), read by the count's own end reading over these rows (members_at
    # reads each withdrawal in the past with the heads; a counted removal is a change, read at the newest heads)
    # (MUTATION growth_ends_unread: the grown body keeps them)
    if "growth_ends_unread" not in MUT:
        for e in S.Cs:
            if e["id"] in void or q["id"] in S.anc[e["id"]] or e["id"] in ids: continue
            if any(ob == o for _, _, ob in ends_of(e, S.by)):
                ids |= {e["id"]} | set(S.anc[e["id"]])
    return [x for x in S.Cs if x["id"] in ids]


def deciding_growth(S, q, o, void=frozenset()):
    """The growth of the DECIDING body of counted act `q` (the body it is counted over, `counted`) the reader holds
    concurrent with it: the concurrent growth (concurrent_growth) that seats a key in that body (its scope, by the
    standing it gives: a duty for any duty; an officer by the officer role; a founder by the founder role), no change
    of the record (a protocol's or the record's own change has its own fold), and no conferral of the same deciding
    voices of a duty beside a duty conferral (a holder's, or the same holders', concurrent conferrals of duties are one
    batch, as the tips fold reads them). MUTATION growth_any_body: any concurrent growth."""
    g = concurrent_growth(S, q, o, void)
    if "growth_any_body" in MUT: return g
    by = S.by
    bodies = union_bodies(S, q)
    body = bodies[0]
    cls = lambda sc: "duty" if _duty_scope(S, o, sc) else sc
    def offer_of(c):
        return by.get(c.get("of")) if c["kind"] == "accept" else c
    def seats_body(x):
        if x is None or x.get("scope") == "record": return False      # (an end is no growth: growth_of)
        if body == OFFICER: return role_of(x) == OFFICER or x.get("scope") == OFFICER
        if body == "founder": return role_of(x) == "founder" or x.get("scope") == "founder"
        return any(cls(x.get("scope")) == cls(b) for b in bodies)
    # its deciding voices: the signers WITH STANDING at its heads (members, founders, officers there), not the seated keys' own yes;
    # a stranger's signature is no voice of the batch (MUTATION batch_signers_as_presented: the signer set as presented)
    _past = lambda a_, b_: a_ in S.anc.get(b_, ())
    def own(x):
        raw = signers(x) - frozenset(x.get("to", ()))
        if "batch_signers_as_presented" in MUT or not x.get("head"): return raw
        st = frozenset().union(*(members_at(S.Cs, _past, x.get("obj"), x["head"], sc) for sc in ("member", "founder", OFFICER)))
        return (raw & st) or raw
    # one batch: the same deciding voices' duty conferrals (causally one row at that head, which those voices could
    # write anyway; the lead's ruling on r97 B4/B5); one at a later head is no batch with one behind it: the row from
    # behind is re-counted against its signers' own later change (recount_on_growth, the Constitution's ruling, B6)
    # and one body's concurrent COUNTED changes (offer, conf "group", stating a head) by the same deciding voices at the
    # SAME head set, of the same seat of the same body, are one batch, each read at the head it names, not growth
    # against each other (the Constitution's ruling, 2026-12-01, CC 2.7.7 and 2.7.8: the lone-conferral batch carried to counted changes of the roster itself;
    # a person's concurrent device adds all stand). Another voice set at the head (r95 f5 Q8), or the same voices at
    # another head (r97 B6, r99 k3-k4), is no batch.
    def counted_change(x):
        return x["kind"] == "offer" and x.get("conf") == "group" and bool(x.get("head"))
    def same_batch(x):
        if cls(q.get("scope")) == "duty" and cls(x.get("scope")) == "duty" and own(x) == own(q): return True
        return counted_change(q) and counted_change(x) and own(x) == own(q) \
            and x.get("obj") == q.get("obj") and cls(x.get("scope")) == cls(q.get("scope")) and set(x["head"]) == set(q["head"])
    return [c for c in g if seats_body(offer_of(c)) and not same_batch(offer_of(c))]


def recount_on_growth(S, q, o=None, void=frozenset(), other=None):
    """THE re-count on growth (one reading for the seat walk and the trust walk): act `q` over group `o` (its object),
    CONCURRENT with growth of `o`'s body the reader holds (concurrent_growth), still holds over the grown body: over
    its own past with that growth and their pasts (with_growth), at the newest counted changes there. True where no
    growth is concurrent with it (an act the growth has in its past stands as made).
        a lone conferral   a single key's own or conferred offer (conf self or seat) of an authority seat: by the one
                           gate (authority_gate), its signer the body over the grown rows;
        a counted act      a conferral the count concludes (conf group): its count met again at the newest counted
                           changes among the grown rows (MUTATION counted_recount_unread). An election's acceptance (its set
                           and its landing) and a lift are read by their own counts, not here;
        any other act      `other(T)` where the caller gives one (the trust walk's edge: its owner's authority set),
                           else it stands.
    MUTATION recount_unread: no re-count read."""
    if "recount_unread" in MUT: return True
    # a deputy's edge seats nobody (CC 4.5.5: "A deputy acts under its delegator's seat and holds no seat of its own"; CC 4.5.4), so there is no body for growth to
    # re-count it over: it counts where the seat it hangs from is live, asked of the act (deputy_act_reason). MUTATION deputy_edge_recount: it is re-counted as
    # a lone conferral, and a room with a second duty holder loses it (and every act under it) to any roster growth concurrent with it
    if "deputy_edge_recount" not in MUT and q["kind"] == "offer" and deputy_edge(q, S.by): return True
    o = q.get("obj") if o is None else o
    # a person's device list and a voice's list of room keys: no row gives way because its signer signed something newer
    # elsewhere (D16); two changes at one head, each with its own majority, are both in (D11). Rooms keep the re-count.
    # MUTATION device_list_recount: a device list is re-counted too
    if "device_list_recount" not in MUT and kind_of(S.by, o) in SELF_KINDS: return True
    counted = q["kind"] == "offer" and q.get("conf") == "group" and q.get("head")
    growth = deciding_growth(S, q, o, void) if counted else concurrent_growth(S, q, o, void)
    # and an act from BEHIND its signers' own later counted change the reader holds (q's heads strictly in that
    # change's past, q not in it, one of q's deciding voices among its signers, no change of the record): q is
    # re-counted at the newest counted changes, whatever that change confers (the Constitution's batch ruling: the
    # signers' own later row, a license conferral as much as a duty one, makes their row at the old head their
    # self-fork; r99 k4; MUTATION ahead_unread: only the deciding body's growth)
    if "ahead_unread" not in MUT:
        mine = signers(q) - frozenset(q.get("to", ()))
        # (a change built on a row from behind q is no change ahead of q: it merges the stale line, r99 k3)
        stale_line = lambda c: "stale_line_ahead" not in MUT and any(behind_act(S, S.by[x], q) for x in S.anc[c["id"]]
                                   if x in S.by and x not in S.anc[q["id"]] and x != q["id"] and x in S.C and S.C[x])
        # ANY held row the signers signed on the room after q's heads (a vote, an admission, an acknowledgement, a
        # message naming a later head: the Constitution's rule 2), its heads the ones it names, or the changes over
        # the room among the rows it names (MUTATION ahead_changes_only: only their counted changes)
        def later_heads(c):
            if c.get("head"): return tuple(c["head"])
            return tuple(n for n in c.get("names", ()) if n in S.by and change(S.by[n], o, S.by))
        def on_room(c):
            if "ahead_changes_only" in MUT: return change(c, o, S.by) and c.get("scope") != "record"
            if c.get("scope") == "record": return False
            return c.get("obj") == o or c.get("room") == o or any(
                n in S.by and change(S.by[n], o, S.by) for n in c.get("names", ()))
        growth = growth + [c for c in S.Cs if c["id"] not in void and c["id"] != q["id"] and c not in growth
                           and on_room(c) and q["id"] not in S.anc[c["id"]] and signers(c) & mine
                           and later_heads(c) and behind_act(S, q, dict(c, head=later_heads(c)))
                           and not stale_line(c)
                           # a withdrawal of a seating in a self roster ends no seat, and is still a row its signer signed:
                           # it counts here as any other (the Constitution's ruling of 2026-12-18; no sentence of the text
                           # sets it apart). MUTATION seating_withdrawal_not_ahead: it is no later row of its signer
                           and not ("seating_withdrawal_not_ahead" in MUT and c["kind"] == "withdraw"
                                    and roster_seat_offer(S.by, S.by.get(c.get("target")), c["signer"]))]
    if not growth: return True
    T = with_growth(S, q, o, void, growth)
    byT = {x["id"]: x for x in T}
    if q["kind"] == "offer" and q.get("conf") in ("self", "seat"):
        return "seat_recount_unread" in MUT or authority_gate(q, T, byT)
    if q["kind"] == "offer" and q.get("conf") == "group" and q.get("head") and "counted_recount_unread" not in MUT:
        # an election's seating (election_count, election_standing) and a lift (the members at both heads) are read by their own counts
        if is_election(q) or (act_of(q, byT) or (None,))[0] == "lift": return True
        past = lambda a, b: a in S.anc.get(b, ())
        heads = newest_changes(T, past, o, byT)
        return count_met(dict(q, head=heads), T, past)
    return other(T) if other is not None else True


def affiliation_act(u, by):
    """u is a counted act of an affiliation that needs the countersign while the body has ONE officer (the
    Constitution's ruling on item 8): every counted act but the admission of a member, so the four acts against a
    member, an officer's appointment or removal, a change of the record (the official, overseen_by, the protocol, the
    licence classes; a dissolution), a license seat's conferral or withdrawal. An officer's own lay-down is no counted
    act and needs none (MUTATION countersign_against_member_only: only the four acts against a member, the reading
    before the ruling)."""
    if u["kind"] in ("delegates_to", "licensure"):              # an onward trust edge it signs, or its own licence
        return kind_of(by, act_obj(u)) == "affiliation" and "edge_countersign_unread" not in MUT
    if kind_of(by, u.get("obj")) != "affiliation": return False
    if "countersign_against_member_only" in MUT: return against_member(u, by)
    if family(u) in LONE_ACTS: return True
    if u["kind"] not in ("offer", "unseat") or u.get("conf") != "group": return False
    return not (u["kind"] == "offer" and u.get("scope") == "member" and role_of(u) != OFFICER)   # an admission


def act_obj(u):
    """The affiliation a counted act is of: its `obj`; for an onward trust edge (`delegates_to`) its `on_behalf`; for
    a licence (`licensure`) its `authority`."""
    if u["kind"] == "delegates_to": return u.get("on_behalf")
    if u["kind"] == "licensure": return u.get("authority")
    return u.get("obj")


def act_heads(u, P, past):
    """The heads an act's deciding seats are read at: those it states, or (an edge, which states none) the newest
    counted changes over its affiliation in its own past P."""
    return tuple(u.get("head", ())) or newest_changes(P, past, act_obj(u), {q["id"]: q for q in P})


def needs_countersign(u, P, past):
    """u, a concluded counted act of a one-officer affiliation (affiliation_act), is a proposal until countersigned."""
    by = {q["id"]: q for q in P}
    if not affiliation_act(u, by): return False
    obj = act_obj(u)
    seats = deciding_seats(P, past, obj, act_heads(u, P, past))
    # officers are counted by person: two keys of one person in the roster are one officer (MUTATION officers_by_key)
    return len(seats if "officers_by_key" in MUT else as_persons(seats, P, obj)) == 1


def countersigned(S, r):
    """The one reading trust_rows takes of the countersign (an onward edge, or any counted act of an affiliation): row
    r of state S stands for S's reader where it needs no countersign (no one-officer affiliation's act at its own past)
    or is decided over S's concluded rows (decided_in: a countersign naming it, rule 4, overseer_cut)."""
    by = {q["id"]: q for q in S.rows if S.C.get(q["id"])}
    past = lambda a, b: a in K.ancestors(S.by, b)
    Pr = [q for q in by.values() if past(q["id"], r["id"])]
    return not needs_countersign(r, Pr, past) or decided_in(r, by, past)


def countersigners(u, Pu, past, held=None):
    """The eligible outside voices on act u's OWN row (the Constitution's G15: a countersign is the outside key's voice
    on the act, its own statement over the act's row, not a separate row naming it): u's signers outside its deciding
    seat that are the designated official of the record in force in u's own past Pu, or a review holder of the body
    the record's overseen_by names, at the newest counted changes over it there. The seat is read by person (officer_key)
    (MUTATIONS countersign_inside_seat, overseers_unread). `held`: the rows a reader holds (rows_for_act): the link from a
    device to its person is read from all of them, whether or not the act names it. A seat that made a key a machine's is read in u's own past (MUTATION
    countersign_seat_held: in the rows held, so a later seating of the officer's device makes its voice an outside one)."""
    PP = Pu if held is None or "countersign_held_unread" in MUT else held   # MUTATION countersign_held_unread
    byu = {q["id"]: q for q in Pu}
    obj = act_obj(u)
    seats = deciding_seats(Pu, past, obj, act_heads(u, Pu, past))
    # outside the seat by person: another key of the officer's own person is the officer (MUTATION countersign_inside_seat)
    outside = signers(u) if "countersign_inside_seat" in MUT else \
        frozenset(k for k in signers(u) if not officer_key(PP, k, seats, obj, None if "countersign_seat_held" in MUT else Pu))
    off = record_value(byu, obj, "official")
    body = record_value(byu, obj, OVERSEEN_BY)
    ov = overseers(Pu, past, body) if body is not None and "overseers_unread" not in MUT else frozenset()
    # the designated official and an overseer are persons, from any live device (acts_for, read in u's own past)
    if "countersign_by_key" in MUT: return frozenset(k for k in outside if k == off or k in ov)
    return frozenset(k for k in outside if (off is not None and acts_for(k, frozenset((off,)), PP, obj, past, u["id"]))
                     or acts_for(k, ov, PP, body if body is not None else obj, past, u["id"]))


def decided_in(u, by, past, held=None):
    """A proposal u (a one-officer affiliation's act) is decided over the rows `by` (a row's concluded past, or a
    reader's): an eligible outside voice is on u's own row (countersigners), and no end of that voice's overseer seat
    there lacks u in its past (overseer_cut). The decision and its countersign are one row, so a later withdrawal
    naming the act has both in its past: an act held on the officer's voice alone is decided by no other row."""
    Pu = [q for q in by.values() if past(q["id"], u["id"])]
    byu = {q["id"]: q for q in Pu}
    off = record_value(byu, act_obj(u), "official")
    body = record_value(byu, act_obj(u), OVERSEEN_BY)
    return any(k == off or not overseer_cut(u, by, past, body, k) for k in countersigners(u, Pu, past, held))


def in_force_change(q, by):
    """A change of a record read in a row's past (`by`): a one-officer affiliation's change is in force there only once
    decided there (its countersign in that past: a later row's own past decides whether it reads the change)."""
    if "countersign_unread" in MUT: return True
    past = lambda a, b: a in K.ancestors(by, b)
    Pq = [x for x in by.values() if past(x["id"], q["id"])]
    return not needs_countersign(q, Pq, past) or decided_in(q, by, past)


def overseer_cut(c, rows, past, body, k=None):
    """By the end rule, an end of countersigner k's `review` seat over the overseeing body (its withdrawal naming the
    scope, or an unseat of it) that does not have the countersigned act c in its past cuts k's voice on it: an
    ex-overseer countersigns nothing (MUTATION overseer_end_unread)."""
    if "overseer_end_unread" in MUT or body is None: return False
    k = c["signer"] if k is None else k
    return any((w["kind"] == "withdraw" and w["signer"] == k and w.get("scope") == "review"
                and (rows.get(w.get("target")) or {}).get("obj") == body or
                w["kind"] == "unseat" and k in w.get("to", ()) and w.get("scope") == "review" and w.get("obj") == body)
               and not past(c["id"], w["id"]) for w in rows.values())


def overseers(P, past, body):
    """The review holders of the overseeing body, at the newest counted changes over it in P (the act's own past)."""
    by = {q["id"]: q for q in P}
    if by.get(body) is None: return frozenset()
    return members_at(P, past, body, newest_changes(P, past, body, by), "review")


# the trust root this node reads (models/trust_root/root.py): (Root, reader), or None. With none, a stalled recovery is
# undecided; with one, it is judged (recovery_verdict)
TRUST_ROOT = [None]   # not ROOT: that name is the repository's path, which the table readers above take by default


class root_view:
    """`with root_view(R, rd):` the seat rule judges a stalled recovery against root R as reader rd reads it."""
    def __init__(self, R, rd): self.v = (R, rd)
    def __enter__(self): TRUST_ROOT.append(self.v)
    def __exit__(self, *a): TRUST_ROOT.pop()


def root_seat_reason(r, rows, anc):
    """(True, None), or (False, reason): is `r` the seat a root grant gives (CC 3.2, cross-object rest 5; CC 3.1.2.1, CC
    2.6.1.9: on a reply to a root's grant "the author is the owner of the key the grant names and the sub is the grantee")?
    `r`, an offer of conf `root`, is the OWNER's acceptance of the grant: it names the grant (`bundle`), is to the key the
    grant names, of the grant's duty (its scope), over the room the grant names, and cites (`cites`) the owner binding of
    that key it is made under. It stands while the grant resolves at the reader of the root view (root.grant_in_force:
    its voices a strict majority of the holders in force there, and the scope in force carrying its duty), names a key
    an owner-binding can bind (not a person's: `grantee_has_no_owner`), and the acceptance reads as the owner's through
    the standing reading (check_conferral_two.owner_of_acceptance, the one reading the crate's standing::owner_of
    states): `acceptance_by_grantee` (signed by the grantee's own key, named first), `acceptance_other_binding`,
    `owner_binding_other_key`, `acceptance_not_by_owner`. With no
    root read it seats nothing. `rows`: the concluded rows read; `anc(id)`: the ids in a row's past.
    MUTATIONS root_seat_unchecked (no grant read), root_seat_any_duty (the duty not read), grantee_signs_root (the
    grantee's own signature seats it, no acceptance read), no_owner_read (a person's key is bound as a node's)."""
    if "root_seat_unchecked" in MUT: return True, None
    view = TRUST_ROOT[-1]
    if view is None: return False, "no_root_read"
    Rt, rd = view
    g = Rt.grants.get(r.get("bundle"))
    if g is None or not Rt.grant_in_force(r["bundle"], rd)[0]: return False, "grant_not_in_force"
    if g["scope"] != r.get("obj"): return False, "grant_scope_not_this_room"
    if g["duty"] != r.get("scope") and "root_seat_any_duty" not in MUT: return False, "grant_duty_not_this_seat"
    ident = tuple(g.get("identity", ()))
    if "user" in ident and "node" not in ident and "no_owner_read" not in MUT: return False, "grantee_has_no_owner"
    if tuple(r.get("to", ())) != (g["to"],): return False, "acceptance_other_grantee"
    if "grantee_signs_root" in MUT:
        return (True, None) if r["signer"] == g["to"] else (False, "acceptance_other_grantee")
    import check_conferral_two as CT
    node = g["to"]
    bound = [q for q in rows if q["kind"] == "offer" and q.get("scope") == "owner" and q.get("obj") == node]
    ids = {q["id"] for q in bound}
    allrows = {x["id"]: x for x in rows}

    def behalf(q):
        """The group a binding names in `on_behalf_of` (CC 3.4, "A key held for an organisation"), read as the kernel reads a founding
        record (kind_of): an affiliation, any other kind (the binding concludes nothing), or not held (the reading waits on it)."""
        g = q.get("on_behalf_of")
        if g is None: return {}
        k = kind_of(allrows, g)
        return {"behalf": "affiliation" if k == "affiliation" else ("missing:%s" % g if k is None else "other")}
    held = [{"id": q["id"], "kind": "binding", "signer": q["signer"], "node": node,
             "owner": q["to"][0] if len(q["to"]) == 1 else None,
             "on": next((n for n in q["names"] if n in ids and n != q["id"]), None), **behalf(q)} for q in bound]
    acc = {"id": r["id"], "kind": "acceptance", "signer": r["signer"], "cites": list(r.get("cites") or ())}
    held.append(acc)
    by = {q["id"]: q for q in held}
    why = CT.owner_of_acceptance(acc, by, held, anc, {node: CT.CE.GRANTEE})
    if isinstance(why, tuple):
        return (False, "cited_binding_not_held" if why[0] == "undecided" else why[0])     # a row (or its group) to fetch: a wait
    return (True, None)


def root_seat_rule(r, rows, anc):
    """The seat a root grant gives, as a bool (root_seat_reason)."""
    return root_seat_reason(r, rows, anc)[0]


def recovery_verdict(r, P, past):
    """A stalled infrastructure room's recovery widening (CC 3.2), judged against the trust root this node reads:
    (True, None), or (False, reason). The six checks:
        1  the grant it names (`bundle`) resolves for this node (root.grant_in_force): it exists, counted at a strict
           majority of the live holders of the bundle it names under a charter carrying its duty, that bundle is in
           this node's lineage, and the scope in force here still carries the duty (MUTATION
           recovery_inforce_unread: any grant that exists as a row);
        2  the grant's `scope` names this room (MUTATION recovery_scope_unread);
        3  the key's identity type includes `user` and excludes `node` (MUTATION recovery_identity_unread);
        4  the widening is signed by the key the grant names (MUTATION recovery_signer_unread);
        5  only while stalled: fewer than M + 1 founders at its heads (MUTATION recovery_stalled_unread);
        6  one founder seat, and nothing else changed (MUTATION recovery_more_unread)."""
    view = TRUST_ROOT[-1]
    if view is None: return (False, "stalled_recovery_needs_bundle")
    Rt, rd = view
    by = {q["id"]: q for q in P}
    if r["kind"] != "offer" or r.get("scope") != "founder" or kind_of(by, r.get("obj")) != "infrastructure":
        return (False, "not_a_recovery")
    rec = protocol_record(by, r["obj"])
    pr = infrastructure_rule(rec.get("consensus_protocol")) if rec is not None else None
    if pr is None: return (False, "not_a_recovery")
    if "recovery_more_unread" not in MUT and (len(r.get("to", ())) != 1 or r.get("consensus_protocol") is not None
                                               or r.get("cosigners")):
        return (False, "recovery_changes_more")
    founders = members_at(P, past, r["obj"], r.get("head", ()), "founder") - count_left(P, past, r["obj"], "founder")
    if len(founders) >= pr[1] + 1 and "recovery_stalled_unread" not in MUT: return (False, "not_stalled")
    gid = r.get("bundle")
    g = Rt.grants.get(gid)
    if g is None: return (False, "grant_unknown")
    if "recovery_inforce_unread" in MUT:
        if not Rt.grant_row(gid): return (False, "grant_count_short")
    else:
        ok, why = Rt.grant_in_force(gid, rd)
        if not ok: return (False, why)
    if g["scope"] != r["obj"] and "recovery_scope_unread" not in MUT: return (False, "grant_scope_not_this_room")
    if ("user" not in g["identity"] or "node" in g["identity"]) and "recovery_identity_unread" not in MUT:
        return (False, "grant_identity_not_user")
    if "recovery_signer_unread" not in MUT and (r["to"][0] != g["to"] or r["signer"] != g["to"]):
        return (False, "not_signed_by_named_key")
    return (True, None)


def merge_tip_rows(P, past, t):
    """Tip t's own side among the rows P: t, its past, and the rows built on it (no counted change, t being a
    newest: a member's own end after the tip is on its side)."""
    return [q for q in P if q["id"] == t or past(q["id"], t) or past(t, q["id"])]


def merge_tip_roster(P, past, obj, t, side=True):
    """Tip t's roster as its own line gives it, READER-INDEPENDENT: read over t's past alone, with S'' and T over it,
    and no reader's line (MUTATION merge_tip_reader: read under the reader's void as the row is concluded for it).
    (members, {duty: holders})."""
    sub = merge_tip_rows(P, past, t) if side else [q for q in P if q["id"] == t or past(q["id"], t)]
    if "merge_tip_reader" not in MUT: _RVOID.append(frozenset()); _VOID.append(frozenset())
    try:
        Q = Seats(CK.State(sub, {q["id"]: True for q in sub}), roster=True, pairs=False)
        dec = declared({q["id"]: q for q in sub}, obj)
        ds = set(DUTIES) | set(dec) | {"founder", NODE}
        return frozenset(Q.holders("member", obj)), {d: frozenset(Q.holders(d, obj)) for d in sorted(ds)}
    finally:
        if "merge_tip_reader" not in MUT: _RVOID.pop(); _VOID.pop()


def merge_content(P, past, obj, tips):
    """The roster a merge of `tips` must state (fixed): every member seated at any named tip, less every member a
    removal or the member's own end on any named tip's line took out; and the duty seats standing on any tip for a
    member it seats, less those an end on any tip took. Removed stays removed; nobody is dropped who was not removed."""
    at = {t: merge_tip_roster(P, past, obj, t) for t in tips}
    # what each tip's line once seated and no longer does: the roster at every counted change on that line
    by = {q["id"]: q for q in P}
    ever = {}
    for t in tips:
        line = [q for q in P if (q["id"] == t or past(q["id"], t)) and q.get("obj") == obj and q.get("conf") == "group" and q["kind"] in ("offer", "unseat")
                or q["id"] == obj]
        rs = [merge_tip_roster(P, past, obj, q["id"], side=False) for q in line] + [at[t]]
        ever[t] = (frozenset().union(*[r[0] for r in rs]) if rs else frozenset(),
                   {d: frozenset().union(*[r[1].get(d, frozenset()) for r in rs]) for d in at[t][1]})
    gone = frozenset().union(*[ever[t][0] - at[t][0] for t in tips])
    members = frozenset().union(*[at[t][0] for t in tips]) - gone
    duties = {}
    for d in sorted(set().union(*[set(at[t][1]) for t in tips])):
        held = frozenset().union(*[at[t][1].get(d, frozenset()) for t in tips])
        if d not in ("founder", NODE): held &= members      # a duty is held by a member; a founder or node by its seat
        ended = frozenset().union(*[ever[t][1].get(d, frozenset()) - at[t][1].get(d, frozenset()) for t in tips])
        if held - ended: duties[d] = held - ended
    return members, duties


def merge_concludes(r, P, past):
    """A roster merge concludes where: it names two or more tips of its room, none in another's past, and they are the
    newest counted changes in its past; it is counted on EACH named tip separately, by that tip's own members as that
    tip's own line gives them, under the room's protocol as an admission is counted there, never over a reader's fold
    (MUTATION merge_over_fold: over the members at all its heads together); and it states exactly the fixed roster
    (merge_content; MUTATION merge_free_roster: any roster)."""
    obj, tips = r["obj"], tuple(r.get("head", ()))
    by = {q["id"]: q for q in P}
    if len(tips) < 2 or any(t not in by for t in tips): return False
    infra = kind_of(by, obj) == "infrastructure"
    if any(past(a, b) for a in tips for b in tips): return False
    acts = [q for q in P if q.get("obj") == obj and q.get("conf") == "group" and q["kind"] in ("offer", "unseat") or q["id"] == obj]
    newest = {q["id"] for q in acts if not any(past(q["id"], x["id"]) for x in acts)}
    if newest != set(tips): return False
    # a merge naming a tip S''-void over the merge row's OWN past concludes nothing (reader-independent: its past holds
    # every tip), so its fixed content never enacts a void removal or admission (MUTATION merge_void_tip: it may)
    if "merge_void_tip" not in MUT and set(tips) & void_changes(r, P): return False
    # a roster version is "cosigned under the group's consensus_protocol" (CC 3.1.3 group:roster; ruled 2026-11-30):
    # each tip counts a merge under the room's protocol, cosigned_act (MUTATION merge_two_thirds: as community_invite,
    # the reading before)
    rr = dict(r, merge=False, scope="member", to=("__merge__",),
              policy=r.get("policy", "community_invite" if "merge_two_thirds" in MUT else "cosigned_act"))
    if infra:
        if not merge_infra_count(r, P, past, obj, tips): return False
    elif "merge_over_fold" in MUT:
        if not count_met(rr, P, past): return False
    else:
        for t in tips:
            sub = merge_tip_rows(P, past, t)
            rt = dict(rr, head=(t,), names=(t,))
            _RVOID.append(frozenset()); _VOID.append(void_changes(rt, sub))
            try:
                if not count_met(rt, sub, past): return False
            finally:
                _RVOID.pop(); _VOID.pop()
    if "merge_free_roster" in MUT: return True
    members, duties = merge_content(P, past, obj, tips)
    # a merge states its member roster and carries no duty seats (the Constitution's N5): the duty seats, an
    # infrastructure room's founders and nodes among them, are the fold of the conferral, withdrawal, resignation and
    # election rows in its past over the roster it states (merge_content derives them, the word check reads them)
    if frozenset(r.get("members", r["to"])) != members: return False
    return not infra or merge_word_ok(r, P, past, obj, tips, len(duties.get("founder", ())))


def merge_infra_founders(P, past, obj, t):
    """The active founders at tip t (T7, read at that tip): the founder seats at it less those who left."""
    sub = merge_tip_rows(P, past, t)
    _RVOID.append(frozenset()); _VOID.append(frozenset())
    try:
        line = [q for q in sub if q["id"] == t or past(q["id"], t)]
        return members_at(line, past, obj, (t,), "founder") - count_left(sub, past, obj, "founder")
    finally:
        _RVOID.pop(); _VOID.pop()


def merge_infra_rule(P, past, obj, t):
    """(M, N) of the record's word in force at tip t."""
    sub = merge_tip_rows(P, past, t)
    rec = protocol_record({q["id"]: q for q in sub}, obj)
    return infrastructure_rule(rec.get("consensus_protocol")) if rec is not None else None


def merge_infra_count(r, P, past, obj, tips):
    """An infrastructure room's merge is a founders' amendment on EACH tip: M of that tip's active founders sign it,
    and a STALLED tip (at most M active founders) signs none, a merge being widening and removal both (MUTATION
    merge_stalled_signs: a stalled tip's founders count). Nodes never sign or count."""
    v = voices(r, P)
    for t in tips:
        pr = merge_infra_rule(P, past, obj, t)
        if pr is None: return False
        m = pr[1]
        founders = merge_infra_founders(P, past, obj, t)
        if len(founders) <= m and "merge_stalled_signs" not in MUT: return False
        if len(v & founders) < m: return False
    return True


def merge_word_ok(r, P, past, obj, tips, n_founders):
    """The word: a merge keeps each tip's `quorum:M/N` while the founders it states are at most N, and states the new
    word above N (N its founders, M their strict majority, never below the M in force). Stating fewer than M + 1
    founders is valid; the merged room is stalled after (MUTATION merge_word_unread)."""
    if "merge_word_unread" in MUT: return True
    stated = protocol_rule(r["consensus_protocol"]) if r.get("consensus_protocol") else None
    for t in tips:
        pr = merge_infra_rule(P, past, obj, t)
        if pr is None: return False
        m, n = pr[1], pr[2]
        if n_founders <= n:
            if stated is not None and stated != pr: return False
        else:
            if stated is None or stated[0] != "quorum" or stated[2] != n_founders or stated[1] != n_founders // 2 + 1 \
                    or stated[1] < m:
                return False
    return True


def is_amendment(q, obj):
    """A change of community obj's record that states its consensus_protocol: a counted offer of scope `record` over
    obj (the act record_change), carrying the new protocol."""
    return q["kind"] == "offer" and q.get("conf") == "group" and q.get("obj") == obj and q.get("scope") == "record" \
        and q.get("consensus_protocol") is not None


def protocol_record(by, obj):
    """The record row whose consensus_protocol is in force in a row's past (`by`: the concluded rows of that past, and
    the order among them read over those rows alone: a row not concluded carries nothing): the newest amendment of the
    record there (a counted change of the object, so a row that has it in its past has it in force), or the founding
    record. None where obj has no founding row, or where the newest amendments disagree (two concurrent changes naming
    different protocols: none is in force). A seat outlasts a change of protocol: no seat is judged again under the new
    one (CC 4.5.4)."""
    g = by.get(obj)
    if g is None or g["kind"] != "offer" or g.get("obj") != g["id"]: return None
    am = [q for q in by.values() if is_amendment(q, obj) and in_force_change(q, by)] if "amendment_unread" not in MUT else []
    if not am: return g
    if "any_amendment" in MUT: return am[0]                    # MUTATION: any change in the past, not the newest
    anc = {q["id"]: K.ancestors(by, q["id"]) for q in am}
    newest = [q for q in am if not any(q["id"] in anc[x["id"]] for x in am)]
    # the newest changes agree when they state the same protocol, with the same numbers (a weighted count's own)
    words = {(q["consensus_protocol"], q.get("need"), frozenset(tuple(p) for p in (q.get("weights") or ()))) for q in newest}
    if len(words) != 1 and "disagreeing_first" not in MUT: return None   # MUTATION: one of the disagreeing changes
    return min(newest, key=lambda q: q["id"])


def protocol_of(by, obj):
    """The room's declared protocol in force in a row's past: protocol_record's consensus_protocol (None where it is
    none, or where no record is in force)."""
    rec = protocol_record(by, obj)
    return None if rec is None else rec.get("consensus_protocol")


def _freeze(v):
    """A value of a record's `record_policy` as a comparable, hashable thing (a map by its sorted items)."""
    if isinstance(v, dict): return tuple(sorted((k, _freeze(x)) for k, x in v.items()))
    if isinstance(v, (list, tuple)): return tuple(_freeze(x) for x in v)
    return v


ABSENT = ("absent",)


def regime_fields(rec, founding=None):
    """The protocol and policy in force at a record version, the four members of CC 2.7.8 "compared by equality": its
    consensus_protocol, consensus_protocol_entrenched (absent reads false, CC 2.6.1 table), policy (the model's `record_policy`: the
    wire's `policy` member of the record; the row's own `policy` is the act's, so it is no part of this) and, for a room, `membership`
    (absent reads public, CC 2.6.1 table and CC 3.3.2 "A founding row with no `membership` reads `public`"). Absent `policy` reads
    absent, and absent is equal only to absent: no sentence gives it another value. A member the caller does not state at all (the
    row's `unread`, a tuple of "entrenched", "policy", "membership") is read as that version's own and equal to nothing but itself:
    two versions that leave it unread wait. A room is private or public by its FOUNDING record and no change moves it ("A later version of
    its record that states another `membership` concludes nothing", CC 3.3.2), so a change that states none has the founding record's
    (`founding`), and only a change the model has not refused for stating another can differ. MUTATIONS regime_protocol_alone (the protocol only, as before the ruling of 2026-12-25),
    regime_entrenched_unread, regime_policy_unread, regime_membership_unread (that member is not compared), regime_unread_equal (an
    unread member compares as absent), regime_absent_wide (an absent policy equals the empty one), regime_by_record_id (versions compare by id: a change that restates the
    same values waits), regime_unread_by_tip (an unread member is a fact of each tip: two tips under one version wait), regime_membership_per_version (a
    change that states no `membership` reads public, not the founding record's)."""
    if rec is None: return None
    if "regime_protocol_alone" in MUT: return rec.get("consensus_protocol")
    if "regime_by_record_id" in MUT: return rec["id"]
    unread = rec.get("unread", ())

    def one(name, key, default, off):
        if off in MUT: return None
        src = rec
        if name == "membership" and founding is not None and key not in rec and name not in unread \
                and "regime_membership_per_version" not in MUT:
            src = founding
        if name in src.get("unread", ()):
            return default if "regime_unread_equal" in MUT else (("unread", object(), name) if "regime_unread_by_tip" in MUT
                                                                 else ("unread", src["id"], name))
        v = src.get(key)
        if "regime_absent_wide" in MUT and v is None and default is ABSENT: return ()      # absent read as the empty map
        return default if v is None else _freeze(v)
    return (rec.get("consensus_protocol"), one("entrenched", "consensus_protocol_entrenched", False, "regime_entrenched_unread"),
            one("policy", "record_policy", ABSENT, "regime_policy_unread"), one("membership", "membership", "public", "regime_membership_unread"))


def regime_of(r, by, obj=None):
    """The regime a counted row is counted under, once the binding reads it: the protocol and policy in force in its past
    (regime_fields of the record version in force there, protocol_record). Each act's own policy is fixed by the acts table, so it is no
    part of the room's regime: tips of an admission and a conferral fold, and tips on either side of a change of any of the four do not.
    Two tips under one record version are equal, whatever the version leaves unread. With the binding off, the row's stated `regime`."""
    if not BOUND or "regime_stated" in MUT: return r.get("regime")
    obj = r.get("obj") or obj                  # a landing names no object: the roster the fold reads is the object
    return regime_fields(protocol_record(by, obj), by.get(obj))


BOUND = True            # the seat rule reads the acts table (roster.py runs its instances with it off: Spec.bound)
REFUSED = object()      # policy_in_force: the row concludes nothing


class binding:
    """`with binding(flag):` the seat rule reads the acts table (True) or not (False) inside the block, as it was after."""
    def __init__(self, flag): self.flag = flag
    def __enter__(self):
        global BOUND
        self.saved, BOUND = BOUND, self.flag
    def __exit__(self, *a):
        global BOUND
        BOUND = self.saved


def community_rule(word, need=None, weights=None):
    """The protocol a community's record may declare (CC 3.3.4, closed by CC 4.5.13 and the Constitution's Q1, Q3): a
    word of the set (protocol_rule) under which no one voice admits or removes, and not founder_only (a family's, not a
    community's). None for any other: `quorum:1/{n}`, `founder_only`, a weighted record one of whose weights reaches
    its threshold (federation_community_consensus_protocol_violation)."""
    pr = protocol_rule(word)
    if pr is None: return None
    if pr[0] == "founder_only" and "founder_only_community" not in MUT: return None
    if "one_voice_community_protocol" in MUT: return pr                      # MUTATION: a one-voice protocol is one
    if pr[0] == "quorum" and pr[1] == 1: return None
    if pr[0] == "weighted":
        keys = [k for k, _ in (weights or ())]
        if len(keys) != len(set(keys)) and "weights_twice_at_change" not in MUT: return None   # a key weighed twice
        # a weight is a whole number: a negative one states no weights (the crate's u64 cannot express one)
        if any(w < 0 for _, w in (weights or ())) and "negative_weight" not in MUT: return None
        if need is not None and any(w >= need for _, w in (weights or ())): return None
    return pr


def _protocol_part(r, by, need, weights):
    """The room's protocol in force at r (a protocol row): {policy, need, weights} or REFUSED. See in_force."""
    obj = r.get("obj")
    rec = protocol_record(by, obj)
    if "record_by_founding" in MUT and r.get("scope") == "record": rec = by.get(obj)   # MUTATION
    if rec is None: return REFUSED
    w = rec.get("consensus_protocol")
    infra = kind_of(by, obj) == "infrastructure" and not ("infra_record_simple_majority" in MUT and r.get("scope") == "record")
    if infra:
        # CC 3.1.3.2 and 3.2 read through: the record's M founder voices (absolute, never lowered), over the `founder`
        # seats held at the row's heads; live while they number at least M + 1. Its record MUST be entrenched (no
        # weakening), and its founding word states N = the founders it seats and M their strict majority. A founder
        # seat is added only by a founders' amendment (a change of the record seating the key, below) or the stalled
        # recovery widening (undecided): a plain founder widening concludes nothing
        g = by[obj]
        pr = infrastructure_rule(w)
        if pr is None: return REFUSED
        if not g.get("consensus_protocol_entrenched") and "infra_unentrenched" not in MUT: return REFUSED
        if rec is g and pr[2] != founders_of(by, obj) and "infra_word_n_free" not in MUT: return REFUSED   # founding N
        if r["kind"] == "offer" and r.get("scope") == "founder": return REFUSED
        if r.get("counted", "member") != "founder" and "infra_body_members" not in MUT and "protocol_body_free" not in MUT:
            return REFUSED
        out = dict(policy="P:quorum", need=pr[1], weights=None, infra_mn=(pr[1], pr[2]))
        if r["kind"] == "unseat": out["base_excludes_target"] = True   # the founder removed is not counted
        return out
    family = kind_of(by, obj) == "family"
    if family:
        # a family (CC 3.3.4, 3.1.3.2, 4.5.12.5): every protocol of the set, founder_only and quorum:1/n included, no
        # floor of two voices on an admission (the removal of a member has one, below, except founder_only); its record carries no duty map (F4: duty_holders_on_family), its founder roles apart
        if any(d != "founder" for d, _ in (by[obj].get("duty_holders") or ())): return REFUSED
        pr = protocol_rule(w) if "family_floor_two" not in MUT else community_rule(w, rec.get("need"), rec.get("weights"))
    else:
        pr = community_rule(w, rec.get("need"), rec.get("weights"))
    if pr is None: return REFUSED
    kind, m, _n = pr
    # the body: a family under founder_only counts its active founders (the `founder` role standing at the row's
    # heads: the founding roles and later conferred ones, less demotions and leavings); every other count its members
    # (the one reading, counted_body: an affiliation's body for every counted act is its officers, CC 4.4.3.12)
    body = counted_body(r, by)
    if r.get("counted", "member") != body and "protocol_body_free" not in MUT: return REFUSED
    if family and kind == "founder_only":
        # each act takes one active founder; a removal (a demotion too) one other than the one it names
        out = dict(policy="P:founder_only", need=None, weights=None)
        if r["kind"] == "unseat": out["exclude_target"] = True
        if "family_founders_fixed" in MUT: out["founders_fixed"] = True
        return out
    need, weights = None, None
    if "row_need" in MUT: need = r.get("need")                 # MUTATION: the row's need, not the record's number
    elif kind == "quorum": need = m
    elif kind == "weighted":
        need, weights = rec.get("need"), rec.get("weights")
        keys = [k for k, _ in (weights or ())]
        if len(keys) != len(set(keys)): return REFUSED          # a record weighing one key twice states no weights
        if any(w < 0 for _, w in (weights or ())) and "negative_weight" not in MUT: return REFUSED
    out = dict(policy="P:" + kind, need=need, weights=weights)
    # a removal under the room's protocol (community_remove: "the member being removed is not counted"; the sheet's
    # removal rules for quorum and weighted are the admission rule over the other members): the key it removes is
    # neither counted over nor a voice (unanimous reads its own rule, count_of)
    if r["kind"] == "unseat" and kind != "unanimous" and "removal_counts_target" not in MUT: out["base_excludes_target"] = True
    # in a community the floor is never fewer than two voices, so one voice never decides who is in a room, whatever
    # its size (CC 4.5.13): a counted removal takes two voices besides the member it removes (a family's is below)
    if r["kind"] == "unseat" and not family and "removal_floor_unread" not in MUT:
        out["floor"] = community_floor()
    # a family's counted removal of a member takes two voices besides the member removed (FAMILY_REMOVAL_FLOOR), under
    # every protocol but founder_only (returned above, one active founder alone). MUTATION family_floor_unread
    if r["kind"] == "unseat" and family and r.get("scope") == "member" and kind not in FAMILY_FLOOR_EXEMPT \
            and "family_floor_unread" not in MUT:
        out["floor"] = FAMILY_REMOVAL_FLOOR
    # a family's removal naming only its own signer, on that signature alone, is no leaving (F3: the resignation is)
    if family and r["kind"] == "unseat": out["no_self_removal"] = True
    return out


def shape_word(r, a, pols):
    """The word a `row`-choice act's row takes from its shape, whatever it states, or None (it states its word): a
    counted admission of a member or an agent over a community (act_of's (admit, member|agent, community)), not a
    merge and no landing, is the counted widening, cosigned_act where the acts row lists it (the rulings of 2026-11-30:
    the policy word of a community admission is resolved from the row's shape; no store states a word, and a stated
    one is no input). A merge is read by merge_concludes (under the protocol too). Every other row act of the table
    (an affiliation's two paths) still states its word."""
    if a is None or a[0] != "admit" or a[1] not in ("member", "agent") or a[2] not in ("community", "family"): return None
    if r.get("merge") or tuple(r.get("to", ())) == ("__merge__",) or r.get("landing") is not None: return None
    # a family's counted admission of a member (the ruling of 2026-12-25, CC 3.3.4): it states no word and reads
    # `cosigned_act`, as a community's does; the word `family_lone_admit` is the window's and no counted row's (in_force)
    # MUTATION family_word_required: a family's counted admission stating no word concludes nothing
    if a[2] == "family" and "family_word_required" in MUT: return None
    return "cosigned_act" if "cosigned_act" in pols else None


def in_force(r, by):
    """What a counted row is counted under: {policy, need, weights} (a word of POLICY, the threshold a declared count
    reads, the weights a weighted count reads), {policy, all: [those]} for policies joined by `&` (every one met), or
    REFUSED.
    With the binding on (BOUND), the policy is the row's act's (act_of) in the acts table: a fixed act refuses a
    different stated policy and accepts its own or none; a row's choice is one of those listed, stated or, where it
    states none, its shape's (shape_word: a counted community admission is cosigned_act). A counted row over an object
    with a kind whose act has no row, or that states another policy, is REFUSED; so is a change of the record naming
    a word its room may not declare (community_rule, infrastructure_rule), and a row whose body (`counted`, `over`) is
    not its act's own (body_of). A protocol row (cosigned_act, community_remove,
    wa_adjudication) is counted under the room's protocol in force in the row's past (protocol_record), never one the
    row states, over the protocol's own body and with the record's numbers, never the row's `need`
    (_protocol_part). With the binding off, the row's own policy and need, a protocol row read the same way."""
    stated = r.get("policy")
    word, need, weights = stated, r.get("need"), r.get("weights")
    bound = BOUND and "binding_off" not in MUT
    if bound:
        is_key = r.get("obj") is not None and r.get("obj") not in by
        a = act_of(r, by, is_key)
        if a is None:
            return REFUSED if kind_of(by, r.get("obj"), is_key) is not None else dict(policy=stated, need=need, weights=weights)
        if union_row(r, by) and stated in (None, "duty_withdraw", "moderator_recall"):
            return dict(policy="moderator_recall", all=[dict(policy="duty_withdraw", need=None, weights=None, counted="duty"),
                        dict(policy="moderator_recall", need=need, weights=weights, counted="member")], any=True)
        rule = policy_for(*a)
        if rule is None: return REFUSED
        pols, choice = rule
        if choice == "fixed":
            if stated not in (None, pols[0]) and "stated_policy_free" not in MUT: return REFUSED
            word = pols[0]
        else:
            # the row's shape says the path (the rulings of 2026-11-30, CC 3.1.3.2 "The rule", CC 4.5.13): a counted
            # community admission is counted under its room's declared protocol (cosigned_act), "the count that
            # enacts it is the protocol's", whichever listed word it states: a stated community_invite is no input
            # there (MUTATION stated_word_read: a stated listed word is read, as 0.5.x read it); a word the act may not
            # take still concludes nothing (below). The window path (community_invite) is a landing, which no counted
            # row is (MUTATION row_word_required: a row stating none concludes nothing)
            sw = shape_word(r, a, pols)
            # `family_lone_admit` is met only by the window (a landing is no counted row): a counted row stating it seats
            # nobody by its signatures (MUTATION lone_word_counts: it is counted as the family's own count)
            if a[2] == "family" and stated == "family_lone_admit" and "lone_word_counts" not in MUT: return REFUSED
            if sw is not None and (stated is None and "row_word_required" not in MUT or
                                   stated in pols and "stated_word_read" not in MUT):
                stated = sw
            if stated not in pols and "stated_policy_free" not in MUT: return REFUSED
            word = stated
            # an affiliation's choice between its two paths (affiliation_path), read over the row's own past
            if a[2] == "affiliation" and not affiliation_path(r, list(by.values()), lambda x, y: x in K.ancestors(by, y)):
                return REFUSED
        # a stated regime is a consistency check: it must be the room's protocol in force in the row's past
        if r.get("regime") is not None and r.get("regime") != protocol_of(by, r.get("obj")) and "regime_unread" not in MUT:
            return REFUSED
        # a change of the record that states a protocol names one its room may declare, or concludes nothing (an
        # infrastructure community's: its founders' strict majority, checked by the count at the change's heads)
        if a[0] == "record_change" and r.get("consensus_protocol") is not None and "protocol_set_open" not in MUT:
            w = r["consensus_protocol"]
            ok = infrastructure_rule(w) if a[2] == "infrastructure" and "infra_record_simple_majority" not in MUT \
                else community_rule(w, r.get("need"), r.get("weights"))
            if ok is None: return REFUSED
        # `role: founder` is read on a family's admission of the member seat and on an infrastructure community's
        # founders' amendment, and nowhere else
        if role_of(r) is not None and not ((a[2] == "family" and r.get("scope") == "member" and role_of(r) == "founder") or (
                a[2] == "infrastructure" and r.get("scope") == "record") or (
                a[2] == "affiliation" and r.get("scope") == "member" and role_of(r) == OFFICER)) and "role_on_own_offer" not in MUT:
            return REFUSED
        # an entrenched record (`consensus_protocol_entrenched`): a change of its protocol, or of the flag itself,
        # concludes nothing (F5); every other amendment concludes under the protocol
        if a[0] == "record_change" and not entrenchment_allows(r, by): return REFUSED
        # the body an act counts is the act's own (body_of), over its own object: never one the row states. A
        # protocol row's is its protocol's (_protocol_part); a duty's conferral, withdrawal and recall are read by
        # their own gates (duty_gate, duty_over, act_of's body)
        if "body_from_row" not in MUT and K.rule(POLICY, word, ("unknown",))[0] != "protocol" \
                and a[0] not in ("duty_confer", "duty_withdraw", "recall"):
            # (`over`, another object: H2 in seat_rule refuses it for every count)
            if r.get("counted", "member") != counted_body(r, by, a[0]):
                return REFUSED
    parts = word.split("&") if isinstance(word, str) and "&" in word else [word]
    out = []
    for w in parts:
        if K.rule(POLICY, w, ("unknown",))[0] == "protocol" and "protocol_unread" not in MUT:
            f = _protocol_part(r, by, need, weights)
        else:
            f = dict(policy=w, need=need, weights=weights)
            # with no acts table, a removal of a roster seat over a community under a policy the row states still
            # takes the community's floor (one signature never removes, whatever the policy; MUTATION
            # unbound_removal_floor_unread)
            if not bound and r["kind"] == "unseat" and r.get("scope") in ROSTER_SEATS \
                    and kind_of(by, r.get("obj")) == "community" and "unbound_removal_floor_unread" not in MUT:
                f["floor"] = community_floor()
        if f is not REFUSED: out.append(f)
        elif "record_change_either_policy" not in MUT: return REFUSED   # MUTATION: one joined policy is enough
    if not out: return REFUSED
    if len(out) == 1 and len(parts) == 1: return out[0]
    return dict(policy=word, all=out, any="record_change_either_policy" in MUT)


def entrenchment_allows(r, by):
    """Whether change r of the record is allowed by its entrenchment (F5, the one place it is read; CC 3.3.4 "Consensus-protocol
    amendment", ruled 2026-12-25): a version that names an entrenched head concludes nothing unless it states `consensus_protocol_entrenched:
    true`. Stating it false and leaving it out are the same act ("absent reads false", CC 2.6.1), so a change that states none no longer leaves
    the flag as it is. A version that states a protocol states the protocol in force there (and, under `weighted`, its weights and threshold);
    an infrastructure record's basis stays `founders`. Every head the version names is read in its own past (a version naming two heads of
    which one is entrenched is under the entrenched one). Where none of them is, or it names none, the record in force in its own past is read, so
    naming an older head escapes nothing. A version of a record entrenched at neither is allowed whatever it states. MUTATIONS entrenched_amendable (every
    change allowed), entrenched_omitted_ok (a change that states no flag leaves it: the reading before 2026-12-25),
    entrenched_head_in_force_only (the record in force in the row's past, the named heads unread), entrenched_whole_record."""
    if "entrenched_amendable" in MUT: return True
    obj = r.get("obj")
    recs = []
    for h in r.get("head", ()):
        if h not in by or "entrenched_head_in_force_only" in MUT: continue
        sub = {q: by[q] for q in K.ancestors(by, h) | {h} if q in by}
        rec = protocol_record(sub, obj)
        if rec is not None and rec.get("consensus_protocol_entrenched"): recs.append(rec)
    if not recs:
        rec = protocol_record(by, obj)
        if rec is not None and rec.get("consensus_protocol_entrenched"): recs = [rec]
    if not recs: return True
    if r.get("consensus_protocol_entrenched") is not True and not (
            "entrenched_omitted_ok" in MUT and r.get("consensus_protocol_entrenched") is None and r.get("consensus_protocol") is None):
        return False
    if kind_of(by, r.get("obj")) == "infrastructure":
        # an infrastructure record's entrenchment means no WEAKENING (CC 3.2): its basis stays `founders`, the flag stays,
        # and M is never lowered (the count checks M against the present one, with the founders it reads)
        return r.get("admission_quorum_basis", "founders") == "founders"
    if "entrenched_whole_record" in MUT: return False             # MUTATION: every amendment refused
    if r.get("consensus_protocol") is None: return True
    for rec in recs:
        # under `weighted`, the weights and threshold are the protocol: restating either is a change of it
        pr = protocol_rule(rec.get("consensus_protocol"))
        if pr is not None and pr[0] == "weighted" and "entrenched_weights_free" not in MUT and (
                r.get("need") != rec.get("need") or frozenset(map(tuple, r.get("weights") or ())) !=
                frozenset(map(tuple, rec.get("weights") or ()))):
            return False
        if r["consensus_protocol"] != rec.get("consensus_protocol"): return False
    return True


def is_dissolve(q):
    """A dissolution of the group: a counted offer of scope `record` carrying `dissolved_at` (the act dissolve)."""
    return q["kind"] == "offer" and q.get("conf") == "group" and q.get("scope") == "record" and \
        q.get("dissolved_at") is not None


def dissolved_in(P, obj):
    """A concluded dissolution of obj is among P (a row's concluded past): the group's record is withdrawn, every seat
    over it ends, and no row over it concludes after (the text's refusal `group_dissolved`)."""
    return "dissolve_unread" not in MUT and any(is_dissolve(q) and q.get("obj") == obj for q in P)


def body_of(a, by, obj):
    """The body an act counts (N2: the act's own, never the row's `counted`): an infrastructure community's founders;
    the duty holders (`duty`) for the duty holders' acts (a duty's conferral and withdrawal, a detector seat's); an
    accord's holders; a self roster's own seat (its founding row's scope; `key` for a key object); the members for
    every other act of a community (an admission, a removal, the recall, the lift, the election, a change of the
    record)."""
    act, _sc, kind = a
    if kind == "affiliation": return "member" if "affiliation_body_members" in MUT else OFFICER   # its officers, every act
    if kind == "infrastructure": return "founder"
    if kind == "accord": return "holder"
    if kind == "family": return "member"
    if kind in ("self", "voice"): return by[obj]["scope"] if obj in by else "key"
    if act in ("duty_confer", "duty_withdraw", "seat_confer", "seat_withdraw"): return "duty"
    return "member"


def policy_in_force(r, by):
    """The policy a counted row is counted under (a word of POLICY), or REFUSED: in_force's policy."""
    f = in_force(r, by)
    return REFUSED if f is REFUSED else f["policy"]


def policy_for(act, scope, kind, acts=ACTS):
    """The policy rows an act may take, and whether the counted row chooses (`row`) or the act fixes it (`fixed`):
    the acts table's row for (act, scope class, kind), or None."""
    for a, sc, kd, pol, ch in acts:
        if (a, sc, kd) == (act, scope, kind): return pol, ch
    return None
# A removal runs under the room's own declared protocol (CC 3.3.4; the table's cell is `protocol`). The rooms of
# these scenarios declare two thirds. roster.py runs the other protocols.
POLICY.update({k: ("duty", 0, 0) for k in DUTY_POLICY})          # CC 4.5.4 (iv), read by duty_count, not by met()
# CC 4.5.13, the members' check as a counted row: the re-seating of an agent's key a moderator removed alone. Read by
# lift_count, not by met(): a counted row of this policy that is no such re-seating concludes nothing.
# (kind, numerator, denominator, floor): strictly more than 1/2 of the base, never fewer than two voices. THE ONE
# threshold of the overturn: room_count reads it, and the window's `moderation_overturn` clause is built from it
POLICY["moderation_overturn"] = ("lift", 1, 2, 2)
# CC 4.5.13: "A recall is one row cosigned by more than two thirds of the standing roster ... The floor is two voices"
# (the table's cell reads 2/3): strictly more, with the floor, counted over the roster less the holder it recalls
POLICY["moderator_recall"] = ("recall", 2, 3, 2)
# The count each protocol of the set is read as (in_force names it `P:{kind}`): the protocol rows of the table
# (`protocol` in their enact cell: cosigned_act, community_remove, wa_adjudication) are counted under the room's protocol
# in force, never one a row states. A quorum's m and a weighted count's threshold reach met()/count_of() as `need`.
PROTOCOLS = {"P:majority": ("strict", 1, 2), "P:unanimous": ("unanimous", 0, 0), "P:quorum": ("declared", 0, 0),
             "P:weighted": ("weighted", 0, 0), "P:founder_only": ("one", 1, 1)}
POLICY.update(PROTOCOLS)
# a count a row may state under a law that binds no act (roster.py's instances, the head rules' binding-off cases):
# a strict majority. With the binding on no act takes it
POLICY["majority"] = ("strict", 1, 2)
# CC 4.2.1.1, the ruling of 2026-11-28: the accord's halt fires on one holder's act and is no voice; the act the acts
# table binds to accord_halt is halt_confirm, its confirmation, counted by a strict majority of the standing holders:
# the row's cancel cell (`more than 1/2 confirms`), not its enact (`1/N fires`). This read the enact (one voice) before
POLICY["accord_halt"] = ("strict", 1, 2)
# HELD SHUT in 0.5.0 (the Constitution's ruling): custodian_replace's voice and counted_at are unstated, so its count is
# no count and an act bound to it concludes nothing (law_from_tables: held_shut). This read 2 of 2 before
POLICY["custodian_replace"] = ("not_a_count", 0, 0)
# a stand-in a check states for a count of one voice: no act takes it (with the binding on, a row stating it concludes
# nothing). The checks read accord_halt so before the ruling above
POLICY["one_voice"] = ("one", 1, 1)
# the cases' communities declare a strict majority on their founding records (the builders' default below)
DEFAULT_PROTOCOL = "majority"


def count_of(policy, is_offer, to, mem, v, need=None, weights=None, table=None, signed=None):
    """A count met by voices v (read over the voters) over the members mem, under policy: the crate's count_of. The
    protocols' own kinds (unanimous, weighted) are read here; every other kind by met(). `signed`: every key that
    signed the row (kept for callers; no count reads it since open admission was cut)."""
    kind = K.rule(table or POLICY, policy, ("unknown", 0, 0))[0]
    to = tuple(to)
    if kind in ("unanimous", "weighted"):
        # no key admits itself; under unanimous the member a removal names is no voice either
        yes = [k for k in v & mem if not (is_offer or kind == "unanimous") or k not in to]
        if kind == "weighted":
            w = dict(weights or ())                              # (key, weight) pairs; a key twice is refused before
            return need is not None and need > 0 and sum(w.get(k, 0) for k in yes) >= need
        others = len([k for k in mem if k not in to])
        if is_offer: return bool(mem) and len(yes) == others and all(k not in mem or k in v for k in to)
        return len(yes) == others and 2 * len(yes) > len(mem)
    # no key admits itself (CC 2.7.5), under every count: a key an offer seats is no voice of it, a member re-seated in
    # another role included (the crate's count_of reads the same; MUTATION self_voice_on_offer: it is one)
    if is_offer and "self_voice_on_offer" not in MUT: v = frozenset(k for k in v if k not in to)
    return met(policy, len(v), len(mem), need, table)              # the caller has read v over its voters



def met(policy, yes, n, declared=None, table=None):
    e = K.rule(table or POLICY, policy, ("unknown", 0, 0))
    kind, num, den = e[:3]
    if kind == "atleast": return n > 0 and yes * den >= num * n
    # strictly more than the fraction, never over an empty base (CC 4.5.13; MUTATION enact_at_least: a fraction
    # other than 1/2 read as at least, as 0.5.x read it)
    if kind == "strict" and "enact_at_least" in MUT and (num, den) != (1, 2): return n > 0 and yes * den >= num * n
    if kind == "strict": return n > 0 and yes * den > num * n
    # strictly more than a fraction and never fewer than `least` voices; the recall's threshold (its base, less the
    # holder it recalls, is read by count_met)
    if kind in ("strictfloor", "recall"): return yes * den > num * n and (yes >= e[3] or "floor_unread" in MUT)
    if kind == "one": return yes >= 1
    if kind == "declared": return declared is not None and yes >= declared
    return False


# ---- rows ----------------------------------------------------------------------------------------------
def _slots(to, scope, obj):
    return tuple(("seat", k, scope, obj) for k in ((to,) if isinstance(to, str) else to))


def merge(id, signer, obj, tips, members, cosigners=(), names=(), consensus_protocol=None):
    """A roster merge (the text's `group:roster` version, CC 4.4.3.17, CC 3.1.3.2, CC 2.7.8): a counted change naming two
    or more tips of room `obj`, none in another's past, stating its member roster outright: `members` (a founder of
    an infrastructure room among them, holding member by its founder seat). It carries no duty seats (the
    Constitution's N5): they fold. Counted on each named tip by that tip's own members (merge_count)."""
    keys = tuple(sorted(set(members)))
    return R(id, "offer", signer, tuple(tips) + tuple(names), to=keys, members=keys, scope="member", obj=obj,
             conf="group", head=tuple(tips), cosigners=tuple(cosigners), merge=True, on=_slots(keys, "member", obj),
             consensus_protocol=consensus_protocol)


def is_merge(r):
    return bool(r.get("merge"))


def merge_states(m, k, sc):
    """Merge m states key k in scope sc: `member` in its members. It states nothing of any other scope: a duty seat
    folds (N5)."""
    if sc == "member": return k in m.get("members", m["to"])
    return False if "merge_ends_duties" in MUT else None        # MUTATION: a merge ends every duty seat in its past


def offer(id, signer, to, scope, obj, conf, names=(), **kw):
    if obj == "@" and KINDS.get(scope) == "community":
        kw.setdefault("consensus_protocol", DEFAULT_PROTOCOL)   # a community's record declares its protocol (CC 3.3.4)
    obj = id if obj == "@" else obj                 # "@": the object is this row (a group is its founding row)
    if scope == "owner" and "author" not in kw and to:
        # an owner-binding's payload `author` (CC 2.6.1.3): the owner's own key by default, the one `to` names that
        # signed the row (a scenario written before `author` meant that key); `author=None` states none
        tk = (to,) if isinstance(to, str) else tuple(to)
        kw["author"] = next((k for k in tk if k in tuple(kw.get("cosigners", ())) or k == signer), tk[0])
    return R(id, "offer", signer, names, to=(to,) if isinstance(to, str) else tuple(to), scope=scope, obj=obj,
             conf=conf, on=_slots(to, scope, obj), **kw)


def accept(id, signer, of, names=(), scope=None, obj=None, adult=False):
    """An acceptance of offer `of`, or (of=None) a standing acceptance of any offer of `scope` that names it. `adult`: the row states `adult` (CC 4.5.4, "The holder's
    own statement": a person's acceptance of a conferred duty seat); the host's fact, not stated by default."""
    names = tuple(names) + ((of,) if of and of not in names else ())
    kw = {"on": _slots(signer, scope, obj)} if obj is not None else {}
    if adult: kw["adult"] = True
    return R(id, "accept", signer, names, of=of, scope=scope, obj=obj, **kw)


def proposal(id, signer, to, obj, head, expires_at, role=None, asserted_at=0, names=()):
    """A `membership:proposal:v1` (CC 3.1.3.2): `signer`'s invitation to key `to` into group `obj`, reading roster `head`
    (the head it names: Q11, read there and at no instant), with its required end `expires_at`. It seats no one."""
    to = () if to is None else (to,) if isinstance(to, str) else tuple(to)
    head = (head,) if isinstance(head, str) else tuple(head)
    return R(id, "proposal", signer, tuple(names) + head, to=to, obj=obj, head=head, expires_at=expires_at,
             asserted_at=asserted_at, role=role)


def answer(id, signer, proposal_id, obj, names=()):
    """K's acceptance of a proposal (`refs.answers`, its whole binding to it): a standing acceptance the widening cites."""
    return dict(accept(id, signer, None, tuple(names) + (proposal_id,), scope="member", obj=obj), answers=proposal_id)


def decline(id, signer, proposal_id, names=()):
    """K's decline of a proposal (`refs.answers`)."""
    return R(id, "decline", signer, tuple(names) + (proposal_id,), answers=proposal_id)


def resignation(id, signer, obj, head, names=()):
    """`membership:resignation:v1`: names no target and no scope; it ends the member's stay at the head it names."""
    head = (head,) if isinstance(head, str) else tuple(head)
    return R(id, "withdraw", signer, tuple(names) + head, target=None, resigns=True, obj=obj, head=head)


def withdraw(id, signer, target, names=(), scope=None):
    """A withdrawal of row `target`. `scope`, where given, names the one seat of a founding row it ends (the
    duty a founding holder lays down); with none it ends every seat the target gives its signer."""
    kw = {} if scope is None else {"scope": scope}
    return R(id, "withdraw", signer, tuple(names) + ((target,) if target not in names else ()), target=target, **kw)


def found(id, signer, to, duty_holders=None, cosigners=(), scope="member", **kw):
    """A founding record (CC 4.5.4): `to` its listed members, each seated `member` by its own signature on it;
    `duty_holders` a map from a duty to the members who hold it, each seated in that duty by the same signature.
    The map is carried as sorted (duty, keys) pairs. None: the record carries no such field (the older presentation);
    `{}`: it carries the field and names nobody (founding_refusal)."""
    if duty_holders is None:        # no `duty_holders` field on the record at all: the older presentation (founding_refusal)
        return offer(id, signer, to, scope, "@", "self", cosigners=tuple(cosigners), **kw)
    dh = tuple(sorted((d, tuple(ks)) for d, ks in duty_holders.items()))
    return offer(id, signer, to, scope, "@", "self", cosigners=tuple(cosigners), duty_holders=dh, **kw)


def unseat(id, signer, k, scope, obj, conf, names=(), **kw):
    return R(id, "unseat", signer, names, to=(k,), scope=scope, obj=obj, conf=conf, cuts=_slots(k, scope, obj),
             says="out", **kw)


def cosign(id, signer, of, names=()):
    return R(id, "cosign", signer, names, of=of)


signers = lambda r: frozenset((r["signer"],)) if "founding_presenter_read" in MUT and r.get("obj") == r.get("id") \
    else frozenset((r["signer"],) + tuple(r.get("cosigners", ())))      # MUTATION founding_presenter_read: a founding row is its presenter's alone
covers = lambda have, want: have == want or want.startswith(have + ":")


def is_duty(scope, declared=()):
    """A duty: the four the law names, or one the community's record declares (CC 4.5.4 (i): "a record MAY declare
    others"). `declared` is the record's own list (the founding row's `duties`)."""
    return scope == "duty" or scope.split(":")[0] in DUTIES or scope.split(":")[0] in declared


def declared(by, obj):
    """The duties the community's record declares (its founding row's `duties`). A record's declared duty is never a
    roster scope (`member`, `agent`): such an entry is ignored (MUTATION declared_roster_kept)."""
    g = by.get(obj)
    if "declared_last_version" in MUT:      # MUTATION declared_last_version: the newest version that states a list is read
        later = sorted((q for q in by.values() if q.get("obj") == obj and q["id"] != obj and q.get("scope") == "record" and "duties" in q),
                       key=lambda q: q["id"])
        g = later[-1] if later else g
    # `moderate` is "a duty every community's record declares" (CC 4.5.4), whatever the law's list names (the crate
    # reads a law; here DUTIES names it already)
    return (("moderate",) if community(by, obj) else ()) + record_duties(g or {})


def record_duties(g):
    """The duties a record declares (CC 4.5.13 Roles): its list, read from the first version alone (the founding row; a later
    version that states another adds none and drops none), less a roster scope (`member`, `agent`) and less an `infra:*`
    name, which declares no duty ("a capability is not a judgment"). MUTATIONS declared_roster_kept, declared_infra_kept."""
    return tuple(d for d in g.get("duties", ()) if (d not in ("member", "agent") or "declared_roster_kept" in MUT)
                 and (not d.startswith("infra:") or "declared_infra_kept" in MUT))


# the seats over a community its duty holders do NOT place: membership is the roster's own seat, placed by the count
# of the group's consensus_protocol and the joiner's yes (CC 3.1.3.2, CC 3.3.4). Every other seat they place over the
# community is placed by them under CC 4.5.4 (iv), whatever its scope.
ROSTER_SEATS = ("member", "agent", "node")
# CC 4.5.13: an AI agent "acts under its own key and has no vote"; "a recall and an election count its persons alone".
# An agent's key is seated in a scope of its own: on the roster (content, wraps, audience), and in no count.
AGENT = "agent"
NODE = "node"           # a node's seat over an infrastructure community: no voice and in no base, as an agent's


def lists_holders(g):
    """A founding row that names its duty holders (CC 4.5.4): a `duty_holders` map that names at least one key."""
    return any(ks for _, ks in g.get("duty_holders") or ())


FOUNDING_REFUSALS = ("founding_duty_holder_not_signer", "founding_duty_holders_unnamed", "founding_duty_unheld",
                     "duty_holders_after_founding")
ENTRY_REFUSALS = ("founding_duty_holder_node", "founding_duty_holder_agent_owner_unsigned")   # an entry only, never a record


def _entries(o):
    return tuple((d, tuple(ks)) for d, ks in (o.get("duty_holders") or ()))


def agent_owners(P, k):
    """The keys that own key k by a held, unwithdrawn owner binding (an offer of scope `owner` over k, naming its owner in
    `to`), read over P and the key records the reader holds beside it (HELD_RECORDS)."""
    rows = tuple(P)
    gone = {q.get("target") for q in rows if q["kind"] == "withdraw"}
    return {o for q in rows if q["kind"] == "offer" and q.get("scope") == "owner" and q.get("obj") == k
            and q["id"] not in gone for o in q.get("to", ())}


def is_agent_key(P, k):
    return "agent" in machine_kinds(P, k)


# ---- an agent's ADDED KEYS (AGENT_KEYS.md, K1 to K13; CC 3.3.6) ------------------------------------------------------------------------------
# The owner of an agent adds a further key of it by one row (kind `add`: agent, key, cls, own, binding, head, until) and ends one by another (kind
# `evict`: agent, key, tt). Nothing else states a class, so with no `add` among the rows no key is added and nothing below reads anything. The rules are
# agent_keys.py's (the page's model, checked by check_agent_keys.py); THIS is the one reading the seat readings ask. It maps the rows of P into that model's
# vocabulary and asks it, so there is one algorithm and one place that says which row is which:
#   an owner-binding        an offer of scope `owner` over the agent's key, naming its owner in `to`; the agent's own statement on it is `cosigned`, or the
#                           agent as its signer or among its `cosigners` (else the add waits), `until` (its stated end), `target_kind` (its leaf)
#   a key record            an offer of scope `registered` that the key signed (word_of: its own word that it is `agent` or `node`)
#   the binding's end       a withdrawal of the binding
#   an end of a key         a `revoke` row (key, tt: the rows it holds good), signed by the key or by its owner under a binding the row names
# MUTATIONS: cosign_added_unread (an added key's signature on a binding is the agent's statement), added_key_unread (_rep reads no add), add_word_unread (an add is no word of its key's kind), agent_person_unread (the owner is read by key,
# not by person).

AGENT_PLANTS = frozenset(("class_unread", "statement_unread", "any_author", "two_owners_unread", "first_key_end_unread", "ends_in_past_only", "tt_unread",
                          "terms_unread", "add_beside", "two_agents_unread"))        # agent_keys.py's breaks, one per rule of the page


def agent_rows(P):
    """The rows of P in the vocabulary of agent_keys.py."""
    out = []
    added = {q["key"] for q in P if q["kind"] == "add"}      # (the agent's own statement on a binding is its FIRST key's: an added key's is none, CC 2.6.1.4, CC 3.3.6)
    for q in P:
        k, nm = q["kind"], tuple(q.get("names", ()))
        base = {"id": q["id"], "by": q["signer"], "names": nm}
        if k == "offer" and q.get("scope") == "owner" and q.get("obj") is not None:
            for o in q.get("to", ())[:1]:
                out.append(dict(base, kind="bind", agent=q["obj"], owner=o, leaf=q.get("target_kind"), cosign=bool(q.get("cosigned")) or q["signer"] == q["obj"] or q["obj"] in q.get("cosigners", ())
                                or ("cosign_added_unread" in MUT and any(c in added for c in (q["signer"],) + tuple(q.get("cosigners", ())))), until=q.get("until")))
        elif k == "offer" and word_of(q) is not None and q.get("scope") in ("registered",) or k == "offer" and q.get("obj") == q["id"] and word_of(q) is not None:
            kinds = word_of(q)[1]
            out.append(dict(base, kind="rec", key=word_of(q)[0], says="agent" if "agent" in kinds else "node" if "node" in kinds else None))
        elif k == "withdraw" and q.get("target") is not None:
            out.append(dict(base, kind="unbind", binding=q["target"], names=nm or (q["target"],)))
        elif k == "revoke":
            out.append(dict(base, kind="revoke", key=q["key"], tt=tuple(q.get("tt", ()))))
        elif k == "add":
            out.append(dict(base, kind="add", agent=q["agent"], key=q["key"], cls=q.get("cls"), own=bool(q.get("own")), binding=q["binding"], head=q.get("head"),
                            until=q.get("until")))
        elif k == "evict":
            out.append(dict(base, kind="evict", agent=q["agent"], key=q["key"], tt=tuple(q.get("tt", ()))))
        else:
            out.append(dict(base, kind="x", at=q.get("at")))
    return out


import agent_keys as _AK     # the rules of an added key (AGENT_KEYS.md)


def _agent_ask(P, rows, person, fn):
    import agent_keys as AK
    was, AK.person, plants = AK.person, person, set(AK.MUT)
    AK.MUT |= MUT & AGENT_PLANTS              # a planted break of agent_keys.py, named in seat.MUT so that every cache of a reading keys on it
    try: return fn(AK, AK.Held(rows))
    finally: AK.person = was; AK.MUT.clear(); AK.MUT |= plants


def agent_counts(P, x, person=None):
    """WHOSE a row x signed by a key of an added place is (AGENT_KEYS.md K4 to K8): ("agent", A), ("no",) or ("wait", row). `P`: the rows held, x among them;
    `person`: the person a key is the device of (default: each key its own)."""
    rows = agent_rows(P)
    return _agent_ask(P, rows, person or (lambda k: k), lambda AK, S: AK.counts(S, S.by[x["id"]]))


def agent_of_added(P, k):
    """The agent whose identity key k signs as over the rows of P (the row's own past): a row of k that names every tip of P would count as the agent's, or
    None. Read by person (K1: the owner signs from any live device)."""
    by = {q["id"]: q for q in P}
    named = {n for q in P for n in q.get("names", ())}
    tips = tuple(sorted(i for i in by if i not in named))
    j = JUDGED[-1]                               # the row judged, where k signed it: its stated instant reads the terms (K5)
    me = j is not None and j["signer"] == k and j["id"] not in by
    probe = {"id": j["id"] if me else "\0probe", "kind": "x", "signer": k, "names": tips, "at": j.get("at") if me else None}
    held = [q for q in AGENT_HELD[-1] if q["id"] not in by and q["id"] != probe["id"]]     # the ends the reader holds beside the row's own past (K4: one that does not reach it takes its authority)
    person = (lambda q: q) if "agent_person_unread" in MUT else (lambda q: person_in(P, q) or q)
    Q = list(P) + held + [probe]
    for a in sorted({q["agent"] for q in P if q["kind"] == "add" and q["key"] == k}):
        if k in agent_keys_at_row(Q, a, probe["id"], person): return a       # the one function: the keys that count as the agent at the row
    return None


AGENT_HELD = [()]      # the rows the reader holds beside a row's own past: an end of an add, of its binding or of a key that the row does not reach (K4)


class holding_agent:
    """Context: every row the reader holds, so that an end of an added key that is beside a row and does not reach it is read (AGENT_KEYS.md K4)."""
    def __init__(self, rows): self.rows = tuple(q for q in rows if q["kind"] in ("add", "evict", "withdraw", "revoke", "offer"))
    def __enter__(self): AGENT_HELD.append(self.rows)
    def __exit__(self, *a): AGENT_HELD.pop()


def agent_owner_at_row(P, rid, person=None):
    """AN AGENT'S ROW AND ITS OWNER'S SELF (AGENT_KEYS.md part 3; derived 2027-01-02, CIRISConstitution#338): for the row `rid`, signed by a key of an agent (its first key, or an
    added key that counts as the agent at the row: `agent_keys_at_row`), None where it is no agent's row or no owner's binding stands in its own past, else (owner, ended): the
    owner whose binding is in the row's own past and stands there (not ended in that past), and whether the reader holds an end of that binding (the owner's withdrawal of
    it). Two owners' bindings standing there: the agent has no owner at the row (CC 2.4.1.1 rule 5), None. `P`: the rows held. Who a key speaks for at the row is asked
    of `agent_keys_at_row`, no second reading. MUTATIONS agent_owner_past_unread (a binding held beside the row gives the owner), agent_owner_two_unread (two owners: the
    least), agent_owner_end_in_past_unread (a binding ended in the row's past still gives the owner)."""
    person = person or ((lambda q: q) if "agent_person_unread" in MUT else (lambda q: person_in(P, q) or q))
    rows = agent_rows(P)
    def fn(AK, S):
        if rid not in S.by: return None
        k = S.by[rid]["by"]
        agents = sorted({b["agent"] for b in S.of("bind") if b["agent"] == k} | {d["agent"] for d in S.of("add") if d["key"] == k})
        for a in agents:
            if k not in agent_keys_at_row(P, a, rid, person): continue
            owners = {}
            for b in S.of("bind", agent=a):
                if not AK.bind_ok(S, b): continue
                if not (S.under(b["id"], rid) or "agent_owner_past_unread" in MUT): continue
                if any(S.under(e["id"], rid) for e in AK.unbinds(S, b)) and "agent_owner_end_in_past_unread" not in MUT: continue
                owners.setdefault(person(b["owner"]), []).append(b)
            if not owners or (len(owners) > 1 and "agent_owner_two_unread" not in MUT): return None
            o = sorted(owners)[0]
            b = sorted(owners[o], key=lambda r: r["id"])[0]
            return (b["owner"], bool(AK.unbinds(S, b)))
        return None
    return _agent_ask(P, rows, person, fn)


def agent_live(P, k, now=0, person=None):
    """WHICH ADDS OF KEY `k` STAND NOW (AGENT_KEYS.md K10), over the rows held: the ids of the adds no other standing add of the same agent has in its past; none where
    two agents hold the key, and none for a key whose add, binding or key has ended or whose term has reached `now` (the caller's instant). Only a live key is given
    content. This asks about the rows held now, never about one row. MUTATION agent_live_now_unread: no term is read."""
    person = person or ((lambda q: q) if "agent_person_unread" in MUT else (lambda q: person_in(P, q) or q))
    return _agent_ask(P, agent_rows(P), person, lambda AK, S: AK.live(S, k, -1 << 60 if "agent_live_now_unread" in MUT else now))


def agent_first_live(P, a, person=None):
    """Whether the first key of agent `a` is live now: no end of it is held (AGENT_KEYS.md K10: the first key may be ended while its added keys go on)."""
    person = person or ((lambda q: q) if "agent_person_unread" in MUT else (lambda q: person_in(P, q) or q))
    return _agent_ask(P, agent_rows(P), person, lambda AK, S: AK.first_live(S, a))


def agent_keys_at_row(P, a, rid, person=None):
    """THE KEYS THAT COUNT AS AGENT `a` AT THE ROW `rid` (by the row's own past): the keys whose row at `rid` would be the agent's. Its first key, unless an
    end of it stands against the row; each added key of it whose add is in the row's past and stands against every end of the add, of the binding it
    names and of the key, the row held good by each (an end holds a row good that is in its past or that it names in `trusted_through`); an eviction
    beats a concurrent add; a change of owner silences every one; a key added to two agents, both standing there, is neither's. What a deputy, a duty seat,
    a consent and a removal that name the agent reach. Everything else asks this."""
    person = person or ((lambda q: q) if "agent_person_unread" in MUT else (lambda q: person_in(P, q) or q))
    rows = agent_rows(P)
    out = set()
    def fn(AK, S):
        if rid not in S.by: return None
        r0 = S.by[rid]
        try:
            if AK.by_live_key(S, r0, a) or "agent_first_kept" in MUT: out.add(a)        # MUTATION agent_first_kept: an end of the first key is not read
            for d in S.of("add", agent=a):
                S.by[rid] = dict(r0, by=d["key"])
                if AK.counts(S, S.by[rid]) == ("agent", a): out.add(d["key"])
        finally: S.by[rid] = r0
        return None
    _agent_ask(P, rows, person, fn)
    return frozenset(out)


def founding_entries(r, P=()):
    """A founding record's `duty_holders` entries read by the text (CC 4.5.4 "What the five lines give"): (held, dropped),
    `held` a map from each duty the record names to the keys that hold it (a listed member that signed the record; an
    agent's key only where its owner signed too), `dropped` the (duty, key, reason) of every entry that concludes nothing
    for that entry only: a node's key (`founding_duty_holder_node`), an agent's key whose owner did not sign
    (`founding_duty_holder_agent_owner_unsigned`). A key that is neither dropped, nor a listed signer, holds nothing
    (founding_refusal asks whether the record names one: `founding_duty_holder_not_signer`)."""
    sigs, listed = signers(r), set(r["to"])
    held, dropped = {}, []
    for d, ks in _entries(r):
        ok = held.setdefault(d, set())
        for k in ks:
            kinds = placing_kinds(r, P, k)                # at the record: a word of the key in the record's own past (KEY_KIND.md 5f)
            if "node" in kinds and "entry_node_unread" not in MUT: dropped.append((d, k, "founding_duty_holder_node")); continue
            if "agent" in kinds and not (agent_owners(P, k) & sigs) and "entry_agent_owner_unread" not in MUT:
                dropped.append((d, k, "founding_duty_holder_agent_owner_unsigned")); continue
            if k in sigs and k in listed: ok.add(k)
    return held, dropped


def founding_refusal(r, P=()):
    """The named reason a founding record is REFUSED WHOLE, seating nobody (CC 4.5.4 "What the five lines give"), or None.
    A store reads it to explain a room that is not there. Over a community's own founding record (scope `member`; a family's,
    a key's roster and the older presentation, scope `duty`, are not asked):
        founding_duty_holder_not_signer   an entry names a key (not dropped as a node's or an owner-unsigned agent's) that
                                          did not sign the record, or one that signed and is no listed member's
        founding_duty_holders_unnamed     several listed persons sign it and it names none
        founding_duty_unheld              a declared duty (`moderate` always, the record's `duties`) is held by nobody,
                                          after the entries that conclude nothing are dropped (founding_entries)
    A later version of the record that carries `duty_holders` is refused, `duty_holders_after_founding`. A record ONE
    person signs may name none: that person holds every declared duty (lone_founding). The field absent altogether is the
    older presentation (a record stored before the map was written): it stands as it did (MUTATION field_absent_refused
    reads an absent field as a map naming none). A listed person here is a key no held record types a node or an agent.
    MUTATIONS founding_refusals_unread, not_signer_unread, unnamed_unread, unheld_unread, later_version_unread,
    entry_node_unread, entry_agent_owner_unread."""
    if r["kind"] != "offer" or "founding_refusals_unread" in MUT: return None
    if r.get("obj") != r["id"]:
        if r.get("scope") == "record" and r.get("duty_holders") is not None and "later_version_unread" not in MUT:
            return "duty_holders_after_founding"
        return public_declaration(r, P)
    if kind_of({r["id"]: r}, r["id"]) != "community" or r.get("scope") == "duty" or r.get("conf") != "self": return None
    why = public_declaration(r, P)
    if why is not None: return why
    if r.get("duty_holders") is None and "field_absent_refused" not in MUT: return None      # the older presentation
    entries = _entries(r)
    named = any(ks for _, ks in entries)
    persons = {k for k in signers(r) & set(r["to"]) if not no_person_at(r, P, k)}
    if not named:
        return "founding_duty_holders_unnamed" if len(persons) >= 2 and "unnamed_unread" not in MUT else None
    held, dropped = founding_entries(r, P)
    gone = {(d, k) for d, k, _ in dropped}
    if "not_signer_unread" not in MUT and any(
            k not in signers(r) for d, ks in entries for k in ks if (d, k) not in gone):
        return "founding_duty_holder_not_signer"
    if "unheld_unread" not in MUT and any(not held.get(d) for d in ("moderate",) + tuple(
            x for x in record_duties(r) if x != "moderate")):
        return "founding_duty_unheld"
    return None


PRIVATE_REFUSED = "membership_private_refused"            # the text's token (CC 3.1.3.2)
SUBKIND_AFTER_FOUNDING = "cohort_subkind_after_founding"  # this page's own word for a later version that states another subkind: the text says only "concludes nothing" (PUBLIC_ROOMS.md, Open)


def public_declaration(r, P):
    """The refusal of a record's declaration of who reads its room, asked of `public_rooms.declaration_refused` (the one reading):
    a founding record that states `membership: private` with `cohort_subkind: public` is refused, `membership_private_refused`
    (answer 5); a later version of a community's record (scope `record`) that states another `cohort_subkind` than the first
    version's concludes nothing (answer 4), `cohort_subkind_after_founding`. CIRISConstitution#338, PUBLIC_ROOMS.md section 4.
    Only the subkind and the pair are asked: the membership of a later version is not passed. None: the record stands as it did.
    MUTATIONS declaration_pair_unread (a founding record is not asked), declaration_later_unread (a later version is not asked),
    declaration_later_seating_read (a later version's own seating is asked too)."""
    import public_rooms as PR
    first = r if r.get("obj") == r["id"] else next((q for q in P if q["id"] == r.get("obj") and q["kind"] == "offer" and q.get("obj") == q["id"]), None)
    if first is None or kind_of({first["id"]: first}, first["id"]) != "community": return None
    if r is first:
        if "declaration_pair_unread" in MUT: return None
        ans = PR.declaration_refused({"kind": "community", "membership": r.get("membership"), "cohort_subkind": r.get("cohort_subkind")})
    else:
        if r.get("scope") != "record" or "declaration_later_unread" in MUT: return None
        ans = PR.declaration_refused({"kind": "community", "cohort_subkind": r.get("cohort_subkind"),
                                      "membership": r.get("membership") if "declaration_later_seating_read" in MUT else None,
                                      "founding_membership": first.get("membership"), "founding_subkind": first.get("cohort_subkind")}, True)
    if ans[0] == "refused": return PRIVATE_REFUSED if ans[1] == PR.PRIVATE_REFUSED else ans[1]
    return SUBKIND_AFTER_FOUNDING if ans[0] == "concludes_nothing" else None


STANDS, STANDS_NO_MODERATOR, REFUSED_FOUNDING = "stands", "stands_no_moderator", "refused"


def founding_reading(r, P=()):
    """THE public reading of a community's founding record, three answers, so that a new founder cannot leave the member out
    unseen: ("stands", None); ("stands_no_moderator", None); ("refused", reason) with founding_refusal's reason.
    `stands_no_moderator`: the record carries no `duty_holders` member and more than one person signed it, so nobody holds
    `moderate` (or any duty) by the record: it stands, as a record stored before the member existed does (the older
    presentation of founding_refusal). A record ONE person signs without the member is plain `stands`: that person holds every
    declared duty. NOTE (on purpose, for stored rows): an absent member cannot be told from an older record on the wire, so
    the kernel allows it; the room then has no moderator until one is seated (an election or a conferral by the members'
    count), and a client should say so. A record that is not a community's founding record (a family's, a key's roster, a
    later version, a scope `duty` row) reads `stands`, or the later version's refusal. MUTATION founding_reading_unread:
    always `stands`."""
    why = founding_refusal(r, P)
    if why is not None: return (REFUSED_FOUNDING, why)
    if "founding_reading_unread" in MUT: return (STANDS, None)
    if r.get("kind") == "offer" and r.get("obj") == r.get("id") and r.get("conf") == "self" and r.get("scope") != "duty" \
            and kind_of({r["id"]: r}, r["id"]) == "community" and r.get("duty_holders") is None \
            and len({k for k in signers(r) & set(r["to"]) if not no_person_at(r, P, k)}) > 1:
        return (STANDS_NO_MODERATOR, None)
    return (STANDS, None)


def lone_founding(o):
    """A founding record one person signs with no `duty_holders` map (CC 4.5.4: "A record one person signs MAY name
    none, and that person then holds every declared duty"): a community's founding row (scope `member`; a key's or a
    voice's own roster founded alone is no community) whose `to` is one key, signed by that key. Who else
    signed it is nothing to it: a key the record doesn't list has no part in it (MUTATION lone_founder_alone_signs). The older presentation, a lone founder's row of scope `duty`, holds the law's duties through HOLDS and is read
    as before."""
    return o.get("obj") == o["id"] and not o.get("duty_holders") and len(o["to"]) == 1 and o["scope"] == "member" \
        and (signers(o) == frozenset(o["to"]) if "lone_founder_alone_signs" in MUT else o["to"][0] in signers(o)) \
        and "lone_founder_unread" not in MUT and o.get("group_kind") != "family"


def seat_scopes(o, k):
    """The scopes offer `o` seats key k in. One, the offer's own scope, for every offer but a founding row. A founding
    row seats by the signatures on it, with or without a map: a listed member who did not sign it is seated in nothing,
    whatever it accepts later (CC 3.1.3.2, `membership_founding_member_unsigned`); one who signed it in its own scope,
    and where it carries a `duty_holders` map, in each duty whose entry names it."""
    if is_merge(o):
        return ("member",) if k in o.get("members", o["to"]) else ()
    if o["obj"] != o["id"]:
        # an admission carrying `role: founder` (a family's one-row founder admission) seats the founder role too
        # (only on a counted row: an own or uncounted offer's role seats nothing, MUTATION role_on_own_offer)
        counted = o.get("conf") == "group" or "role_on_own_offer" in MUT
        if role_of(o) == "founder" and o["scope"] == "member" and counted and "role_unread" not in MUT:
            return ("member", "founder")
        # an affiliation's appointment carrying `role: officer` seats the officer role too (CC 4.4.3.12)
        if role_of(o) == OFFICER and o["scope"] == "member" and counted and "role_unread" not in MUT:
            return ("member", OFFICER)
        # a founders' amendment of an infrastructure record seats its keys as founders (CC 3.1.3.2)
        if role_of(o) == "founder" and o["scope"] == "record" and counted: return ("founder",)
        return (o["scope"],)
    # a founding row seats by the signatures on it, with or without a map (CC 3.1.3.2: a listed key that did not sign
    # is `membership_founding_member_unsigned`; it joins by an ordinary admission)
    if "unsigned_no_map" in MUT and not o.get("duty_holders"): return (o["scope"],)   # MUTATION: the old exception
    if k not in signers(o) and "unsigned_seated" not in MUT: return ()       # MUTATION: a listed member who did not sign is seated
    if lone_founding(o):
        # the lone signer holds `moderate` always ("a duty every community's record declares") and each duty its record
        # declares (`duties`); not the law's other named duties (CIRISConstitution#241)
        return (o["scope"], "moderate") + tuple(d for d in record_duties(o) if d not in (o["scope"], "moderate"))
    if not o.get("duty_holders") or "holders_unread" in MUT: return (o["scope"],)
    return (o["scope"],) + tuple(d for d, ks in o["duty_holders"] if k in ks and d != o["scope"])


def founding_duty(o, sc):
    """A duty seat a founding row gives by its `duty_holders` map."""
    return (bool(o.get("duty_holders")) or lone_founding(o)) and o["obj"] == o["id"] and sc != o["scope"]


def founds_itself(o):
    """An offer that is its own object: the founding record of a room or of a key roster."""
    return o["kind"] == "offer" and o.get("obj") == o["id"]


def duty_seat(by, o):
    """A seat placed over a community by its duty holders (an object that is a founding row seating duty holders):
    every scope but the roster's own, so a scope the record declares, or any other, follows the holders' count."""
    g = by.get(o["obj"])
    if g is None or g["id"] == o["id"] or not duty_room(by, o["obj"]): return False
    if "duty_list_only" in MUT: return is_duty(o["scope"])      # MUTATION: only the named duties follow the count
    return o["scope"] not in ROSTER_SEATS


def community(by, obj):
    """obj is a community: an object that is its own founding row. The duty-seat rule (a duty seat stands only on
    the roster's seat; an end of the stay ends the duty seats before it) reaches every community, whatever its
    founding row seats (CC 4.5.4: "a non-member holds no duty")."""
    if "member_rule_duty_rooms_only" in MUT: return duty_room(by, obj)   # MUTATION: the rule reaches duty rooms only
    return founding_row(by, obj)


def founding_row(by, obj):
    """The one test of a community: obj names a held offer whose object is itself (a founding row), whatever its scope."""
    g = by.get(obj)
    return g is not None and g["kind"] == "offer" and g["obj"] == g["id"]


def duty_room(by, obj):
    """obj is a community whose founding row seats duty holders (the only place the duty rules engage): a founding row
    of scope `duty`, or one whose `duty_holders` map names a holder."""
    g = by.get(obj)
    return founding_row(by, obj) and (g["scope"] == "duty" or lists_holders(g) or lone_founding(g))


def roster_seat(o, holds=None, sc=None):
    """A seat of the roster's own over a community, given by offer `o` in scope `sc` (default the offer's): a scope
    its duty holders do not place (ROSTER_SEATS: a member's, an agent's), or a founding row's own scope where it holds
    `member`. Every other seat over the community is a duty seat."""
    sc = o["scope"] if sc is None else sc
    if not ((o["id"] == o["obj"] and sc == o["scope"]) or sc in ROSTER_SEATS): return False
    return sc in ROSTER_SEATS or covers(sc, "member") or "member" in K.rule(HOLDS if holds is None else holds, sc, ())


def seat_class(o, sc, holds=None):
    """The presence a seat sc of offer o is in its room, compared by what the scopes hold and not by name: AGENT for an
    agent's seat; `member` for a roster seat that is or holds membership (`member`, a founding scope holding it, as the
    founding `duty` seat does, `founder`); another roster seat's own name; None for a seat that is no presence (a duty,
    a detector)."""
    if sc == AGENT: return AGENT
    held = "member" in K.rule(HOLDS if holds is None else holds, sc, ())
    holds_member = covers(sc, "member") or (held and "class_by_name" not in MUT)   # MUTATION class_by_name: scopes compared by name
    if roster_seat(o, holds, sc): return "member" if holds_member else sc
    if holds_member and not is_duty(sc): return "member"
    return None


def act_room(byx, row):
    """The room row `row` acts in: the community or family that it, or the row it is about (its target, what it answers or accepts, and so on down),
    names as its object or is placed at. None for a row about a list of keys, or about no room."""
    r, seen = row, set()
    while r is not None and r["id"] not in seen:
        seen.add(r["id"])
        for o in (r.get("obj"), r.get("room"), r["id"] if r["kind"] == "offer" and r.get("obj") == r["id"] else None):
            if o is not None and o in byx: return o if community(byx, o) and kind_of(byx, o) not in SELF_KINDS else None
        r = byx.get(r.get("target") or r.get("of") or r.get("answers"))
    return None


BESIDE = [None]      # who signed the rows read beside a roster's heads (signed_in), by row id, while the seats at those heads are built


def signed_in(rows, P, past, by, obj):
    """{id: (the keys it is signed as, whether by a machine, the keys whose seats it ends, whose a seat of its signer is)} for each leaving of room obj among
    `rows` (a resignation, a withdrawal of a seat, of an acceptance, of a removal) and each acceptance: read AS A READER READS IT WHO HOLDS P, the whole past
    the rows are of. A roster read at its heads takes those rows in, and the heads' rows need not hold what says who signed them: the list that names the
    device, the seat that made the key a machine's, or the device's removal from the list beside the row, which takes its authority (R3 of
    PERSONS_AND_DEVICES.md). MUTATION signed_over_head_rows: only the heads' rows are read, so a leaving under a second device is nobody's on the roster a row
    reads."""
    if "signed_over_head_rows" in MUT: return {}
    before, out = (lambda x, y: past(x["id"], y["id"])), {}
    BESIDE.append(None)
    try:
        for r in rows:
            if r["kind"] == "withdraw":
                t = by.get(r.get("target"))
                if not (r.get("obj") == obj if resigns(r) else t is not None and obj in (t.get("obj"), (by.get(t.get("of")) or {}).get("obj"))): continue
            ks = signs_as(by, before, r, P)
            lv, machine = leavers(by, before, r, P) if r["kind"] == "withdraw" else (ks, False)
            out[r["id"]] = (frozenset(ks), machine, frozenset(lv), seat_is_of([x for x in P if x is not r and before(x, r)], r["signer"]))
    finally: BESIDE.pop()
    return out


def given(row):
    """What signed_in says of `row` while the seats at a roster's heads are built, or None."""
    return BESIDE[-1].get(row["id"]) if BESIDE[-1] else None


def seat_is_of(P, k):
    """Whose a seat of key k is, as the base of a count reads it: the person whose list names it over P, or k itself (no link held beside P is read)."""
    LINKS.append(None)
    try: return rep_of(P, k, member=True)
    finally: LINKS.pop()


def signs_as_machine(byx, before, row):
    """Row `row` is signed by a key that a row in its own past has seated, as a machine, in the room it acts in (machine_seated; KEY_IN_ROOM.md 2a):
    the key signs there as itself, and no person's list is read for it. So its leaving ends its own seat and nobody else's, and it takes back no
    person's row and accepts no person's seat. MUTATION seated_key_ends_person (not read: the key signs as the person whose list names it)."""
    if "seated_key_ends_person" in MUT or row["kind"] not in ("withdraw", "accept", "answer"): return False
    if given(row) is not None: return given(row)[1]
    k = row["signer"]
    # cheap first: some counted or founding row of a room has to list the key
    if not any(x["kind"] == "offer" and k in x.get("to", ()) and x.get("scope") not in SELF_KINDS for x in byx.values()): return False
    room = act_room(byx, row)
    if room is None: return False
    near = [x for x in byx.values() if x["id"] != row["id"] and before(x, row)]
    return machine_here(near, near, room, k)


def lists_at_row(P, near, k, named, act=False):
    """BY WHOSE LISTS A ROW OF A ROOM IS READ THAT NAMES ITS AUTHOR, AND WHOM IT NAMES (KEY_IN_ROOM.md 2a, rule 1): (P less the other lists, the author it is read as
    naming). Key k signs the row, `near` is its own past, `named` the author it states (the wire's `iss`, a resignation's `member`; None: not said, and every list is read).
    1. A row that names the signing key ITSELF names k's own name or the person whose list has k, by the first of these that there is:
         a record of k's own in the row's past (own_identity); a list that names k in the row's past; a record of k's own that is only held; a list that is only held.
       "A reader that holds one reads it as it reads a statement of the key signed as the identity", and "Where the key had an identity of its own before it was bound, what it
       signs under that identity speaks for that identity alone" (CC 2.6.1.7). Two lists of other persons: nobody's.
    2. A row that names somebody else is read by that person's list alone, an act and a vote alike: "A statement's key MUST be a key of its `iss`" (CC 2.6.1.7). So a key that two
       persons' lists hold speaks for each in the rows that name them, and nothing it signs later changes whose an earlier row is. What keeps one key from being two voices of one
       count is own_key_each.
    MUTATIONS own_name_is_nobodys (a row under the key's own name is never the person's: 0.19.0), own_name_by_list (a record of k's own in the row's past goes after the
    list), own_name_held_first (one that is only held goes before the list in the row's past), act_by_every_list (an act is read by every list), vote_by_every_list (a vote
    is: up to 0.19.1)."""
    on = lists_naming(P, k)
    every = "act_by_every_list" in MUT if act else "vote_by_every_list" in MUT
    if named is None or not on or named != k and (len(on) < 2 or every) or "own_name_is_nobodys" in MUT and named == k: return P, named
    mine = {named}
    if named == k:
        # (a list is read from its own rows: what was done in rooms says nothing of it, and a reading of it asks for no act's person again)
        by, ids, ends = {q["id"]: q for q in P}, {q["id"] for q in near}, {e["id"] for e in ends_of_key(P, k)}
        rows = [q for q in P if act_room(by, q) is None]
        there, held = [q for q in rows if q["id"] in ids], [q for q in rows if q["id"] not in ends or q["id"] in ids]      # (an end beside the row frees nothing: lists_hold_two)
        past = set(persons_named(there, k)) - {k}
        own = own_identity(there, k) or (not past or "own_name_held_first" in MUT) and own_identity(held, k)
        mine = past | set(persons_named(held, k)) - {k}
        if own and not (mine and "own_name_by_list" in MUT): mine = {k}
        elif len(mine) == 1: named = min(mine)
        elif not mine: return P, named
    return [g for g in P if g["signer"] in mine or not is_self_founding(g)], named


def own_identity(P, k):
    """Key k has an IDENTITY OF ITS OWN by a row of P: a first record that it signed as itself. That is the founding record of a list of its own, or its own word that it is a
    machine's (word_of: an agent's or a node's record, or the owner-binding it signed). None that k signs while a person's list has it, as that record's own past shows, begins
    one: "One that the key authors as itself is the genesis record of nothing" (CC 2.4.1.1; such a founding record concludes nothing). MUTATIONS own_machine_unread (a machine's
    word is none, so an agent's leaving would be that of the person whose list has its key), own_word_after_counts (one signed while a list has the key is one)."""
    if founded_self(P, k): return True
    words = [] if "own_machine_unread" in MUT else [q for q in P if (word_of(q) or (None,))[0] == k]
    past = _past_in(P) if words else None
    return any("own_word_after_counts" in MUT or not set(persons_named([x for x in P if past(x["id"], q["id"])], k)) - {k} for q in words)


def signs_as(by, before, row, held=None):
    """Whose row `row` is (_signs_as), the row known as the one that is judged: the room it is in, and the author it names, are read from it (lists_at_row, rep_of)."""
    if given(row) is not None: return given(row)[0]
    JUDGED.append(row)
    try: return _signs_as(by, before, row, held)
    finally: JUDGED.pop()


def about_list(by, r):
    """Row r is about a list of keys: a change of it, a row that answers, accepts, withdraws or lands one, and a row about such a row in turn (the withdrawal of an
    answer): what the row is about, followed down to the first that names an object, as act_room follows it."""
    seen = set()
    while r is not None and r["id"] not in seen:
        if r.get("obj") is not None: return kind_of(by, r["obj"]) in SELF_KINDS
        seen.add(r["id"]); r = by.get(r.get("target") or r.get("of") or r.get("answers"))
    return False


def _signs_as(by, before, row, held=None):
    """The keys row's signer signs as, read in row's OWN past (`before(x, row)`: x is concluded and in row's past): the
    signer itself and the person it speaks for there (person_set). A seat is its person's: a person's own end of its
    stay, its acceptance of an offer, or its reply to an invitation is its key's from any live device. MUTATION
    stay_by_key: the signer's own key alone (the seat read by key)."""
    if "stay_by_key" in MUT: return frozenset((row["signer"],))
    byx = dict(by)
    byx[row["id"]] = row
    # (a key that signs as itself and names somebody else: the row is nobody's, as rep_of reads every other)
    itself = frozenset((row["signer"],)) if row.get("author") in (None, row["signer"]) or "named_author_unread" in MUT or act_room(byx, row) is None else frozenset()
    if signs_as_machine(byx, before, row): return itself
    # the consent to a machine's seat is the seated key's own, and no person's list is read for it (KEY_IN_ROOM.md 5), so a key that two persons' lists
    # hold, which speaks for no party, takes such a seat as any other key does. MUTATION machine_consent_by_list: it is read by the lists
    if row["kind"] == "accept" and row.get("scope") == AGENT and "machine_consent_by_list" not in MUT: return itself
    # a reader that holds rows (`held`) reads the link from all of them (rep_for_act); a reading inside such a read, and a
    # rule over a row's past, reads the row's own past (the seats it would need are the ones being built)
    # (the links a rule reads beside its past, LINKS, are not handed in here: this reading is part of a seat build)
    LINKS.append(None if held is not None or _DEEP[0] else LINKS[-1])
    try:
        # (a row over a device list, or a voice's list, is read by its own past alone: that list is what the link is read from, and
        # a key's own withdrawal there is not read as if it had already left; MUTATION list_row_held)
        listed = "list_row_held" not in MUT and about_list(byx, row)
        if held is not None and not listed and not _DEEP[0] and "act_link_in_past_only" not in MUT:
            return person_set(list(held), row["signer"], lambda a, b: a in byx and b in byx and before(byx[a], byx[b]), row["id"])
        return person_set([x for x in by.values() if x is not row and before(x, row)], row["signer"],
                          lambda a, b: a in byx and b in byx and before(byx[a], byx[b]), row["id"])
    finally:
        LINKS.pop()


def own_key_live(by, before, row):
    """CC 2.4.1.1 rule 1 for a key that speaks for nobody (ruled 2026-12-18): the key that signed a row takes it back where it
    is still a live key of some person as the act on `row` reads it (act_rows: every end that does not reach the act has taken
    its authority) and has not revoked itself. That is a key two persons' lists hold: it speaks as neither, and it is live,
    unremoved and unrevoked. A key removed from every list it was on, or revoked past its bound, takes nothing back (CC 2.6.1.7:
    its statement is "no ... withdrawal ... of the identity"); a live device of the person withdraws its old rows instead."""
    k = row["signer"]
    byx = dict(by)
    byx[row["id"]] = row
    P = [x for x in by.values() if x is not row and before(x, row)]
    if LINKS[-1]: P = _with_links(P, k)
    rows = act_rows(P, lambda a, b: a in byx and b in byx and before(byx[a], byx[b]), row["id"], k)
    return not key_record_ended(rows, k) and bool(persons_named(rows, k))


def _party(signs, k):
    """The party a key signs as, from its signs_as set: its person's key, itself for a key of no list, None for nobody."""
    if not signs: return None
    return next((x for x in signs if x != k), k)


def withdraws_as_author(by, before, r, t):
    """Whether withdrawal r is by the author of row t, or by a key t seats, as the seat rule reads it in the rows' own pasts
    (R6 of PERSONS_AND_DEVICES.md; CC 2.4.1.1 rule 1; CC 2.6.1.7).
    The signer of t is read as the party it signed as AT t, and r's signer as the party it signs as AT r (signs_as: its person,
    or itself for a key of no list): r is by t's author where the two parties are one. So a row signed on one device of a person
    is taken back from any live device of that person, and a key that was its person's at t and is not at r (removed, the
    removal in r's past) takes nothing back, the rows it signed itself included.
    A key that speaks for nobody at r because two persons' lists hold it still takes back a row it signed itself (own_key_live).
    Over a device list or a voice's list a row is taken back only by the key that signed it (R6): the keys are read, no person.
    The other keys on t (its cosigners, the keys an offer seats) are read as before: a key r's signer signs as.
    MUTATIONS target_by_key (the keys on t against the keys r's signer signs as, the reading before 0.7.11), own_key_refused
    (a key two lists hold takes nothing back), removed_key_takes_back (the key that signed t always takes it back)."""
    mine = signs_as(by, before, r)
    seats = frozenset(t["to"]) if t["kind"] == "offer" else frozenset()
    top = by.get(t.get("target") or t.get("of"))
    over = t.get("obj") or (top.get("obj") if top is not None else None)
    if "target_by_key" in MUT or kind_of(by, over) in SELF_KINDS:
        return bool(mine & (signers(t) | seats))
    s, k = t["signer"], r["signer"]
    if mine & ((signers(t) - {s}) | seats): return True
    if "removed_key_takes_back" in MUT and s == k and mine: return True
    return same_author(by, before, r, t, mine)


def same_author(by, before, r, t, mine=None):
    """Row r is signed by the party that signed row t, each read at its own row (signs_as): any live device of a person for a row of that person,
    a key the room has seated as a machine for its own rows alone. A key that speaks for nobody is the party of a row it signed itself while it is
    live (own_key_live). Over a person's own list of keys "Only the key that signed an answer withdraws it" (CC 3.3.6.4): the keys are read, no person.
    MUTATION list_answer_back_by_person: there too the person's."""
    k, s = r["signer"], t["signer"]
    top = by.get(t.get("target") or t.get("of"))
    over = t.get("obj") or (top.get("obj") if top is not None else None)
    if kind_of(by, over) in SELF_KINDS and "list_answer_back_by_person" not in MUT: return k == s
    pr, pt = _party(signs_as(by, before, r) if mine is None else mine, k), _party(signs_as(by, before, t), s)
    if pr is not None and pr == pt: return True
    return pr is None and s == k and "own_key_refused" not in MUT and own_key_live(by, before, r)


def withdrawal_by_author(S, wid, kept=None):
    """Whether the withdrawal on row `wid` is by the author of the row it names, read over everything the reader HOLDS (R3):
    the one answer for "may this key take that row back" (CC 2.4.1.1 rule 1), for a caller that reads content.
    The withdrawal's signer is read as an authored act reads it at the withdrawal (author_person_at: an end of the key that
    the reader holds and that does not reach the withdrawal has taken its authority). The target's signer is read as the party
    it signed as AT the target: the link from everything held, and only the ends in the target's own past (link_rows), since a
    row keeps its person as its author when its device is removed later (R2). The withdrawal is its author's where the two are
    one party. So any live device of a person takes back a row any of that person's devices signed, a later-removed one's
    included, and a removed key's withdrawal stands only where the removal's request has it in its past or names it as trusted
    (CC 2.6.1.7), for a row it signed before the removal as for one signed after.
    One key that speaks for nobody still takes back a row it signed itself: a key two persons' lists hold, which is live,
    unremoved and unrevoked (ruled 2026-12-18).
    `kept`: for a target whose own past the reader no longer holds (it dropped it, or holds the target itself no more), what
    it kept: (the target's signer, its instant or None, the ids of the key-end rows its past held: key_ends_before, gathered
    while the past was held). The target's party is then read from those in place of the target's past, and the answer is the
    one the full reading gives. A reader that kept nothing waits: an empty set read as "no end" would give a removed key's
    later row to its person (MUTATION kept_ends_unread: the kept ids are not read).
    MUTATIONS same_key_always (the key that signed the target always takes it back), two_lists_own_refused,
    target_by_authority (the target's signer read as an act's, so a later removal beside the row takes its author)."""
    w = S.by.get(wid)
    if w is None or not S.C.get(wid): return False
    past = lambda a, b: a in S.anc.get(b, ())
    k = w["signer"]
    if kept is not None:
        s, at, ids = kept
        if "kept_ends_unread" in MUT: ids = ()
        pt = rep_of(link_rows(list(S.Cs), s, kept=(s, at, ids)), s)
    else:
        t = S.by.get(w.get("target"))
        if t is None or not S.C.get(t["id"]): return False
        s = t["signer"]
        room = room_of_row(list(S.Cs), t["id"])
        pt = rep_of(link_rows(list(S.Cs), s, past, t["id"]), s, room=room, near=own_past(S.Cs, past, t), named=t.get("author")) if "target_by_authority" not in MUT \
            else author_person_at(S, t["id"], s)
    if "same_key_always" in MUT and k == s: return True
    pr = author_person_at(S, wid, k)
    if pr is not None and pr == pt: return True
    if pr is not None or k != s or "two_lists_own_refused" in MUT: return False
    anc = S.anc[wid]
    rows = [q for q in S.Cs if q["id"] in anc or q["id"] == wid]
    own = frozenset(persons_named(rows, k))
    two = lists_hold_two(S.Cs, past, wid, k) or len(own) > 1
    return two and not key_record_ended(rows, k) and not author_unreached(S, wid, k, own)


def machine_place(by, past, o, k):
    """The seat offer o gives key k is a machine's (KEY_IN_ROOM.md 2c): of scope `agent` or `node`, or given by a row that is k's own word or has it in
    its past."""
    if o.get("scope") == NODE: return True
    said = place_reading(o, [q for q in by.values() if past(q["id"], o["id"])], k)
    return bool(said) or (said is None and o.get("scope") == AGENT)


def leavers(by, before, w, held=None):
    """(keys, machine): whose seats in its room the leaving w ends, and whether it is a machine's own (KEY_IN_ROOM.md 5). A MACHINE's leaving ends its
    machine's seats and nobody else's. A PERSON's ends every seat there that counts as theirs, one that names another of their keys included ("whichever
    device signed", CC 4.5.13, rc25), and no machine's seat; and no seat of somebody else, one that names the very key that signs it included: a device the person
    has taken off their list leaves their seat standing, also where it signs in its own name ("It gives no authority in anything the person has a seat in",
    CC 2.6.1.7). Who signs is read as on every row (signs_as). MUTATIONS leaving_by_signing_key: a person's ends only the seats of the key that signed it and of the
    person's first key; leaving_of_named_key: a leaving ends the seat that names the signing key, whosever it is."""
    if given(w) is not None: return given(w)[2], given(w)[1]
    ks = signs_as(by, before, w, held)
    byx = dict(by); byx[w["id"]] = w
    if signs_as_machine(byx, before, w): return ks, True
    v, room = _party(ks, w["signer"]), act_room(byx, w)
    if v is None or room is None: return ks, False
    # the seats it can end are those its own past holds. Whose each is, is read as a base reads it (rep_of, `seat`), over the rows that say who signed: everything
    # the reader holds (`held`), or the row's past with the links beside it. No other leaving is read for it, so this never waits on one
    near = [x for x in by.values() if x["id"] != w["id"] and before(x, w) and x["kind"] != "withdraw"]
    gives = lambda o: o["kind"] == "offer" and o.get("obj") == room
    seats = {k for o in near if gives(o) for k in o.get("to", ())}
    more = frozenset() if not resigns(w) or "leaving_by_signing_key" in MUT else seats - ks
    had = {x["id"] for x in near}
    rows = near if held is None else [x for x in held if x["kind"] != "withdraw" and (x["id"] in had or not gives(x))]
    LINKS.append([q for q in LINKS[-1] if q["kind"] != "withdraw"] if LINKS[-1] and held is None else None)
    # (a key that signs as itself leaves the seat that was its own in the leaving's own past: a list that names the key beside the leaving makes none of its rows, and no
    # seat it has left, that list's person's)
    mine = lambda k: k == v == w["signer"] and rep_of(near, k, member=True, seat=room) == v
    try: return frozenset(k for k in ks | more if (k in ks and (k not in seats or "leaving_of_named_key" in MUT)) or rep_of(rows, k, member=True, seat=room) == v or mine(k)), False
    finally: LINKS.pop()


def accepted_by(by, before, a, k):
    """Acceptance `a` is key k's own, k being the person it signs as (signs_as, read in a's own past)."""
    return a["signer"] == k or k in signs_as(by, before, a)


def consented(by, t, k, before, past=None):
    """Key k consented to offer t: it signed it, or an acceptance of it by k (from any live device of k, read in the
    acceptance's own past: `past(x, a)`) is in the withdrawal's own concluded past (`before`: one naming it, or a
    standing acceptance it names, of its scope and object). A withdrawal of an offer k never consented to is a decline: it
    ends that offer for k and nothing else, and is no end of a stay."""
    if k in signers(t): return True
    return any(a["kind"] == "accept" and (a["signer"] == k or (past is not None and accepted_by(by, past, a, k)))
               and before(a) and (a.get("of") == t["id"] or (
        a.get("of") is None and a["id"] in t.get("names", ()) and a.get("scope") == t.get("scope")
        and a.get("obj") in (None, t.get("obj")))) for a in by.values())


def stay_ends(rows, by, before, holds=None, held=None):
    """The holders' own ends of a stay as a member, among `rows`: (withdrawal, key, community) for each withdrawal by a
    key of an offer of the roster's seat that names it, or of its own acceptance of one (the offer the acceptance
    names, or a standing acceptance's own scope and object). The key is the seat's: a person's own end of its stay is
    its person's from any live device (signs_as), so the withdrawal ends the seat of the key it signs as that the offer
    names. `before(a, w)`: row a is concluded and in w's past; the consent a withdrawal ends is read there only (a row
    written after it, or one that concludes nothing, is none)."""
    out = []
    for w in rows:
        bw = (lambda a, w=w: True) if "consent_any_row" in MUT else (lambda a, w=w: before(a, w))   # MUTATION consent_any_row
        if w["kind"] != "withdraw": continue
        for k in sorted(leavers(by, before, w, held)[0]):
            obj = _stay_end_of(w, k, by, bw, before, holds)
            if obj is not None: out.append((w, k, obj))
    return out


def _stay_end_of(w, k, by, bw, before, holds):
    """The community whose stay withdrawal w ends as key k's own (see stay_ends), or None."""
    t = by.get(w.get("target"))
    if resigns(w):       # names no target: it ends the stay in the group it names (concluded only where one stands)
        return w["obj"] if community(by, w.get("obj")) else None
    if t is None: return None
    # a withdrawal that names a scope ends the stay only where the target gives the signer that seat and it is a
    # roster seat; one naming a duty lays that seat down, and the stay goes on (MUTATION stay_scope_ungated: a
    # roster scope is taken at its word)
    if w.get("scope") is not None and "scope_unread" not in MUT and not (
            t["kind"] == "offer" and roster_seat(t, holds, w["scope"])
            and ("stay_scope_ungated" in MUT or w["scope"] in seat_scopes(t, k))):
        return None
    if t["kind"] == "accept" and accepted_by(by, before, t, k):
        if t["of"] is not None: t = by.get(t["of"])
        elif t.get("obj") is not None and t.get("scope") in ROSTER_SEATS and community(by, t["obj"]):
            # a standing acceptance withdrawn ends a stay only where an offer seating k named it (F5)
            if "decline_ends_stay" in MUT or any(m["kind"] == "offer" and m.get("obj") == t["obj"] and k in m["to"]
                                                 and m.get("scope") == t.get("scope") and t["id"] in m["names"]
                                                 and bw(m) for m in by.values()):
                return t["obj"]
            return None
        else: return None
    if t is None or t["kind"] != "offer" or k not in t["to"]: return None
    # a key that never consented to the offer it withdraws declines it: no end of a stay (MUTATION decline_ends_stay)
    if "decline_ends_stay" not in MUT and not consented(by, t, k, bw, before): return None
    return t["obj"] if community(by, t["obj"]) and roster_seat(t, holds) else None
    return out


def own_record(t, k):
    """Row t is key k's OWN record: a `registered` offer over k that k signed (first_record_key; CC 3.1.3.2: "A room key's self-signed `key:record` row";
    CC 2.4.1.1 rule 1: the key that signed a row takes it back). A belt, with no planted break: a `registered` offer that concludes is a key's own
    record (one over another key, or signed by another, concludes nothing: its seat needs the key's own word), and a withdrawal that concludes is
    its signer's, so no case reaches the comparison."""
    if t["kind"] != "offer" or t.get("scope") != "registered": return False
    return first_record_key(t) == k


def voice_seat_offer(by, o, k):
    """Offer o seats key k over a voice (a community whose roster is room keys); over a person's list too, where MUTATION own_record_self_read."""
    kinds = ("voice", "self") if "own_record_self_read" in MUT else ("voice",)
    return o["kind"] == "offer" and k in o["to"] and o.get("obj") in by and community(by, o["obj"]) and kind_of(by, o["obj"]) in kinds


def own_record_seat(by, w, o):
    """Withdrawal w ends the voice seat o (voice_seat_offer) by being its signer's own withdrawal of its own record (own_record): the
    record, not the offer, being what it names. Ender_parts' `tgt` (the seat's end for person_of and the counts) and voice_own_ends_in (the host's
    list, the finality of the seat) ask it, and the withdrawal of the offer itself is read where they read it. A withdrawal that names
    a scope lays down a seat and ends none here. MUTATION own_record_unread: the record is no end of the seat."""
    t = by.get(w.get("target"))
    k = w["signer"]
    return "own_record_unread" not in MUT and w.get("scope") is None and t is not None and own_record(t, k) and voice_seat_offer(by, o, k)


def end_scope(by, w):
    """The roster seat a key's own end of its stay (stay_ends) ends: the scope the withdrawal names, or else the scope
    of the offer it withdraws (through an acceptance, the offer accepted, or a standing acceptance's own)."""
    if w.get("scope") is not None: return w["scope"]
    t = by.get(w.get("target"))
    if t is None: return None
    if t["kind"] == "accept" and t.get("of") is not None: return (by.get(t["of"]) or {}).get("scope")
    return t.get("scope")


def family_role_seat(by, o, sc):
    """A family's founder role, or an affiliation's officer role, conferred after founding (a promotion, or an admission
    carrying the role): a seat of scope `founder` over a family, or `officer` over an affiliation, that stands only on
    the member's seat, and ends with the member's stay (F1; CC 4.4.3.12)."""
    g = by.get(o.get("obj"))
    if g is None or o["id"] == o["obj"]: return False
    return (sc == "founder" and g.get("group_kind") == "family") or (sc == OFFICER and kind_of(by, o["obj"]) == "affiliation")


def duty_held(by, o, sc=None):
    """A duty seat proper: a seat the duty holders place over their community (duty_seat) whose scope makes its holder a
    duty holder, or a duty seat a founding row gives by its `duty_holders` map. The seat the membership rule reaches."""
    sc = o["scope"] if sc is None else sc
    if founding_duty(o, sc) or family_role_seat(by, o, sc): return True
    # over any community, a seat whose scope makes its holder a duty holder (who may confer it is duty_seat's)
    g = by.get(o["obj"])
    return community(by, o["obj"]) and g["id"] != o["id"] and o["scope"] not in ROSTER_SEATS and is_duty(sc, declared(by, o["obj"]))


def under_root(by, r):
    """Row r hangs from a root grant's seat: following `under` from it reaches a row of conf `root`."""
    seen = set()
    while r is not None and r.get("under") is not None and r["id"] not in seen:
        seen.add(r["id"])
        r = by.get(r["under"])
        if r is not None and r.get("conf") == "root": return True
    return False


def deputy_edge(r, by):
    """CC 4.5.5: "A deputy's edge names the edge it hangs from, its delegator's seat edge, in `refs.also.under`. A conferral of a
    seat names no row there, so a duty-scoped `delegates_to` that names one seats nobody." An offer over a community (not its
    founding row) whose scope is a duty there and that states `under` concludes nothing, whoever signs it (conf `self` or
    `seat`), accepted or not, the lone holder included. Not touched: a scope that is no duty, a counted row, a row stating no
    `under`, and a hop that hangs from a root grant's seat (CC 3.2 "A chain from a root grant": the charter's `sub_delegation`
    and the scopes it carries decide it). MUTATIONS deputy_edge_seats (the edge seats as it did), deputy_edge_root_too (a hop
    under a root seat is read as a deputy's edge too)."""
    if "deputy_edge_seats" in MUT: return False
    obj = r.get("obj")
    if r.get("under") is None or r.get("conf") not in ("self", "seat") or obj == r["id"] or not community(by, obj): return False
    sc = r.get("scope")
    if sc is None or not is_duty(sc, declared(by, obj)): return False
    return "deputy_edge_root_too" in MUT or not under_root(by, r)


def deputy_edge_stands(r, P, by):
    """A deputy's edge r (deputy_edge) concludes where the row it hangs from (`under`) is held: a seat's offer over the room or its founding
    row, or another deputy's edge of the room. It seats nobody (Seats reads no edge as a seat); who may act under it is asked of the act
    (deputy_act_reason)."""
    u = by.get(r.get("under"))
    if u is None: return False
    return u["kind"] == "offer" and (u.get("obj") == r.get("obj") or u["id"] == r.get("obj"))


def deputy_chain(r, by):
    """The edges the act r hangs from, the act's own edge first (the `under_edge` fact of the row), and the seat edge the last hangs from: (seat,
    chain, None), or (None, None, reason). `deputy_depth_exceeded`: more edges than the chain's depth (CC 4.5.5, five by default); `no_edge`: the
    row names no deputy's edge held, or the edges reach no seat row. MUTATION deputy_depth_unread: no depth is read."""
    chain, e, seen = [], by.get(r.get("under_edge")), set()
    while e is not None and deputy_edge(e, by) and e["id"] not in seen:
        seen.add(e["id"]); chain.append(e)
        if len(chain) > DEPTH and "deputy_depth_unread" not in MUT: return None, None, "deputy_depth_exceeded"
        e = by.get(e.get("under"))
    if not chain or e is None: return None, None, "no_edge"
    return e, chain, None


def deputy_act_reason(r, P, past, obj, heads, duty):
    """CC 4.5.4 and CC 4.5.5: "A deputy's act counts under the seat it hangs from, where that seat is live at the head the act names. Where the
    seat its edge names is held and is not live at that head, the act concludes nothing, `deputy_under_not_held`." None where act r (it states
    the edge it acts under, `under_edge`) counts as an act of `duty`; else the reason it counts for nothing:
      no_edge                            the row names no deputy's edge it may act under
      deputy_not_the_signer              the edge's delegate is not the act's signer (its person, from any live device)
      deputy_edge_not_accepted           the delegation is two consents: the deputy never accepted it (a hop: the hop's delegate)
      deputy_scope_not_covered           an edge's scope does not cover the duty, or a hop's scope is wider than the edge it hangs from (attenuation)
      deputy_sub_delegation_not_granted  a further delegation of an edge that grants none (`sub`)
      deputy_depth_exceeded              more than five edges
      deputy_edge_withdrawn              the delegator's or the delegate's withdrawal of an edge of the chain is in the act's past
      deputy_edge_ended                  the end an edge's own row states is closed by a landing in the act's past (seat_end_closed)
      deputy_under_not_held              the seat the top edge hangs from is not held, or is not live at the head the act names
      deputy_key_unannounced             a public room, and the act's signer is a key that is not announced (D8, derived: not in the text)
      deputy_owner_consent               the signer is an agent's key and no grant of its owner's trace consent is in force for the act (D5, D2, derived)
    MUTATIONS deputy_act_unread (no deputy's act counts), deputy_signer_unread, deputy_accept_unread, deputy_scope_unread, deputy_sub_unread,
    deputy_withdrawal_unread, deputy_seat_live_unread."""
    by = {q["id"]: q for q in P}
    seat, chain, why = deputy_chain(r, by)
    if why is not None: return why
    rid = r["id"]
    # the end an edge's own row states closes as a seat's stated end does (answer 7 of the Constitution session, 2027-01-01, CIRISConstitution#338): by a held row
    # that names the edge and its landing; until the landing the edge stands for every act. MUTATION deputy_edge_end_unread
    if "deputy_edge_end_unread" not in MUT:
        ended = seat_end_closed(P, past, by)
        if any(e["id"] in ended for e in chain): return "deputy_edge_ended"
    who = lambda k, base: acts_for(k, frozenset(base), P, obj, past, rid)
    # in a public room a deputy's act counts only from a key that is announced: "The room's rows are served to strangers, and an unannounced joiner's rows could
    # not be" (CC 4.4.3.6) holds of every key that signs a row a public room serves. Derived by the Constitution's session, 2027-01-02, CIRISConstitution#338
    # (D8; "no sentence says it of a deputy and no token names it"); the steward may overturn it (#328). The ONE reading the door uses for a joiner (public_consent),
    # asked of the act's signer; a room that is not public counts every key. The reason is the kernel's own word, `deputy_key_unannounced`. MUTATION
    # deputy_announced_unread: no announcement is asked of a deputy
    if "deputy_announced_unread" not in MUT and not public_consent(by, obj, r["signer"]): return "deputy_key_unannounced"
    if "deputy_signer_unread" not in MUT and not who(r["signer"], chain[0].get("to", ())): return "deputy_not_the_signer"
    for i, e in enumerate(chain):
        if "deputy_accept_unread" not in MUT and not any(a["kind"] == "accept" and a.get("of") == e["id"] and a["signer"] in e.get("to", ()) for a in P) \
                and not (set(e.get("to", ())) & set(signers(e)) - {e["signer"]}): return "deputy_edge_not_accepted"
        if "deputy_scope_unread" not in MUT and not covers(e.get("scope"), duty): return "deputy_scope_not_covered"
        if i + 1 < len(chain):                     # a hop: the edge above it is its signer's, and it grants the onward delegation
            up = chain[i + 1]
            if "deputy_sub_unread" not in MUT and not up.get("sub"): return "deputy_sub_delegation_not_granted"
            if "deputy_scope_unread" not in MUT and not covers(up.get("scope"), e.get("scope")): return "deputy_scope_not_covered"
            if "deputy_signer_unread" not in MUT and not who(e["signer"], up.get("to", ())): return "deputy_not_the_signer"
    if "deputy_withdrawal_unread" not in MUT:
        for w in P:
            if w["kind"] == "withdraw" and w.get("target") in {e["id"] for e in chain} and past(w["id"], rid):
                e = by[w["target"]]
                if person_set(P, w["signer"], past, w["id"]) & (set(e.get("to", ())) | {e["signer"]}): return "deputy_edge_withdrawn"
    if "deputy_seat_live_unread" not in MUT:
        top = chain[-1]
        Q = seats_at(P, past, obj, tuple(heads))
        live = Q is not None and any(rec["offer"] == seat["id"] and Q._has(rec, top.get("scope")) and who(top["signer"], (rec["k"],))
                                     for rec in Q.recs)
        if not live: return "deputy_under_not_held"
    return deputy_agent_consent(r, P, past)


def deputy_agent_consent(r, P, past):
    """An act signed by an AGENT's key as a deputy is bound by its owner's trace consent, whether or not the key holds a seat in the room (CC 4.5.4: "This
    binds the agent's acts and content in a family or a community, and nothing at `self` scope"; "The steward's rule is of the agent and not of the seat: an
    agent interacts outside its owner's own circle only where the owner has opted in to share its traces"; the answers D5 and D2 of the Constitution's session of
    2027-01-02, CIRISConstitution#338, derived from the text; the steward may overturn them, #328). It names the grant under `cites`, placed at the room or in
    the Commons, and it is read in the act's own past by the ONE reading of an agent's consent, agent_consent.acts_under, asked as a deputy's (no seat
    asked). Where an owner-binding ended in the act's past and no grant of a later owner is cited, the act concludes nothing (`deputy_owner_consent`); the edge
    itself stands: it ends only as the text says. A person's key as a deputy is untouched. None where the act counts, else the reason.
    MUTATION deputy_consent_unread: no consent is asked of an agent's deputy act."""
    if "deputy_consent_unread" in MUT: return None
    mine = [q for q in P if q["id"] != r["id"] and past(q["id"], r["id"])]        # the act's own past: its consent is read there, and no row that follows it is asked
    if r["signer"] not in registered_agents(mine) or r["id"] in _CONSENT_ASKED: return None
    import agent_consent as AC
    held = {q["id"] for q in mine}
    # (a row the act names that is held and did not conclude is no part of what the consent reads)
    S = CK.State(mine + [dict(r, names=tuple(n for n in r["names"] if n in held))], None)
    S.C = {q["id"]: True for q in S.rows}
    S.Cs = mine                      # the act is asked as concluded (an owner is read at a concluded row) and is in no set its own reading is gated by
    # (the owner is read over rows that include the act, whose own standing is not what is asked: while the act is asked, a nested ask of the same act passes)
    _CONSENT_ASKED.add(r["id"])
    try: got = AC.acts_under(S, r["id"], deputy=True)[0]
    finally: _CONSENT_ASKED.discard(r["id"])
    return None if got in ("acts", "not_bound") else "deputy_owner_consent"


_CONSENT_ASKED = set()


def holder_or_deputy(r, P, past, obj, heads, duty, by_key=False):
    """Row r is an act of `duty` over the room: its signer holds the duty (lone_holder, THE reading of a lone act), or it is a deputy's act that
    counts under the seat it hangs from (deputy_act_reason). MUTATION deputy_act_unread: no deputy's act counts."""
    if lone_holder(r["signer"], P, past, obj, heads, duty, r["id"], by_key): return True
    return "deputy_act_unread" not in MUT and r.get("under_edge") is not None and deputy_act_reason(r, P, past, obj, heads, duty) is None


def _lone(r, P, by):
    """CC 4.5.4 (iv): a duty conferred by one key stands only if that key is then the one duty holder over the object
    (a person: an agent holding a duty is no holder this count reads)."""
    if "lone_any" in MUT: return True
    Q = seats_of(P)
    held = Q.holders("duty", r["obj"]) - Q.holders(AGENT, r["obj"])
    # and a lone holder with an offer of a duty seat standing confers no other alone (MUTATION lone_offer_self_path:
    # the standing offer unread on this path)
    return held == frozenset({r["signer"]}) and ("lone_offer_self_path" in MUT or not lone_offer_stands(r, P, held))


def authority_gate(r, P, by):
    """THE ONE GATE (the r73 attack) on a single key's offer (conf `self` or `seat`, not a founding row) of a group's
    authority seat over a group: an act of its AUTHORITY BODY (authority_body), concluded only where its signer alone is
    that body, whether or not the founding row names holders. A duty seat: the lone duty holder (_lone, CC 4.5.4 (iv)).
    An officer seat or a license seat over a community record (a community, an infrastructure community, an
    affiliation): its signer alone is the body. So a locked or dissolved group (no body) signs nothing, and a founding
    signer's own offer does not revive it. Any other offer: True."""
    obj, sc = r.get("obj"), r.get("scope")
    # the one other path to a seat of a group's authority: a root grant's seat (conf `root`), only where the grant
    # resolves at the reader of the root view, its scope carrying the duty, for this room and this key (root_seat_rule)
    if r.get("conf") == "root" and "root_through_lone_gate" not in MUT:   # MUTATION: none
        return root_seat_rule(r, P, lambda i, _ids=frozenset(q["id"] for q in P): _ids)
    if duty_seat(by, r) or ("own_duty_ungated" not in MUT and community(by, obj) and is_duty(sc, declared(by, obj))):
        return _lone(r, P, by)
    if sc in (OFFICER, "license") and founding_row(by, obj) and \
            kind_of(by, obj) in ("community", "infrastructure", "affiliation") and "self_seat_ungated" not in MUT:
        return authority_body(seats_of(P), obj) == frozenset({r["signer"]})
    return True


def duty_count(r, P, yes, mem):
    """CC 4.5.4 (iv) over the duty holders at the head: conferral by a strict majority of them, withdrawal by a strict
    majority of the others (the holder concerned not counted); never fewer than two voices where there are two holders.
    A lone duty holder with an offer of a duty seat standing confers no other alone until that offer is accepted or
    withdrawn (lone_offer_stands)."""
    withdraw = DUTY_POLICY[r["policy"]] == "withdraw"
    # CC 4.5.4: "The holder concerned is its person: no key of that person is a voice of the withdrawal, and that person
    # is not in its base" (MUTATION holder_by_key: the holder's own key alone; count_target: the holder not apart)
    if withdraw and "count_target" not in MUT:
        base = mem - (frozenset(r["to"]) if "holder_by_key" in MUT else apart_persons(P, r["obj"], r["to"]))
    else:
        base = mem
    y = yes & base
    lone = len(mem) < 2 and (withdraw or not lone_offer_stands(r, P, mem))
    return 2 * len(y) > len(base) and (len(y) >= 2 or lone or "no_duty_floor" in MUT)


def lone_offer_stands(r, P, mem):
    """The lone holder's own conferral of any duty over r's room still standing in r's past P: an offer of a duty
    scope, signed by a holder in mem, to a key not among them that has not consented to it (neither signed it nor
    accepted it there), not withdrawn there (by its conferrer or the key offered). An offer the key accepted, and then left, is consumed. It counts for the lone test only: the key offered holds nothing until it accepts. MUTATIONS
    lone_offer_unread (never read); lone_offer_same_scope (read for r's own scope only)."""
    if "lone_offer_unread" in MUT: return False
    by = {q["id"]: q for q in P}
    obj = r.get("obj")
    gone = {w["target"] for w in P if w["kind"] == "withdraw"}
    dec = declared(by, obj)
    # an offer the key once accepted is consumed, though the key then withdrew its acceptance (it left the seat): rule
    # (2) makes the conferrer's withdrawal of it no end of the ended seat, so it is no standing offer either (MUTATION
    # left_offer_stands: a withdrawn acceptance leaves the offer standing, and the lone holder can never confer again)
    # (the acceptance is its person's, from any live device: the keys its signer signed as, in its own past)
    pst = _past_in(P)
    accepted = {(a["of"], kk) for a in P if a["kind"] == "accept" and ("left_offer_stands" not in MUT or a["id"] not in gone)
                for kk in ((a["signer"],) if "reply_by_key" in MUT else person_at_row(P, pst, a, a["signer"]))}
    unaccepted = lambda o: any(k not in mem and k not in signers(o) and (o["id"], k) not in accepted for k in o.get("to", ()))
    return any(o["kind"] == "offer" and o["id"] != r["id"] and o.get("obj") == obj and o["id"] != obj
               and o["signer"] in mem and is_duty(o.get("scope"), dec) and unaccepted(o)
               and o["id"] not in gone and ("lone_offer_same_scope" not in MUT or o.get("scope") == r.get("scope"))
               for o in P)


def agent_removal(r):
    """A removal of an agent's key from the roster: an unseat of one key's `agent` seat. The seat's scope says whose it is."""
    if r["kind"] != "unseat" or len(r["to"]) != 1: return False
    return r["scope"] == AGENT or ("agent_unread" in MUT and r["scope"] in ROSTER_SEATS)   # MUTATION: it reaches a person


def removing_standing(by, obj):
    """The seat that removes an agent's key alone over obj (CC 4.5.13): `moderate` in a community; in a family, which
    has no duty holder, a member's seat. It stands in four places: who removes an agent's key alone, who opens the lift's
    window, which standing keeps the removal in force, whose receipt keeps it. A member is a person: an agent's key is
    none (lone_holder reads persons). MUTATION family_standing_unread: a family reads `moderate` as a community does."""
    return "member" if kind_of(by, obj) == "family" and "family_standing_unread" not in MUT else "moderate"


def lone_holder(signer, P, past, obj, heads, duty, rid, by_key=False):
    """F1, THE ONE READING of "a lone act of a holder of `duty`": the signer's person holds `duty` over obj at the heads
    the row names, from any live device (acts_for, the key view read in the row's own past). The lone removal, the
    duty holders' lone acts (quarantine, slash, takedown) and a content withhold are each this reading. MUTATION
    `by_key` (the callers' *_by_key switches): the signer's own key alone."""
    holds = members_at(P, past, obj, heads, duty)
    return signer in holds if by_key else acts_for(signer, holds, P, obj, past, rid, person=duty == "member")


def lone_removal(r, P, past):
    """CC 4.5.13: a moderator of the room removes an agent's key alone. The signer holds `moderate` over the object at
    the head the row names."""
    if not agent_removal(r) or r.get("conf") != "group": return False
    if "moderator_unread" in MUT: return True                       # MUTATION: any key removes an agent's key alone
    # a room's moderator, over the room (CC 4.5.13): over an object that is no community (a key's own roster) an unseat
    # is an ordinary counted row 
    if not community({q["id"]: q for q in P}, r["obj"]): return False
    heads = r.get("head", ())
    # the key removed holds an agent's seat at the head the row names: a person's key is not removed so, whatever
    # scope the unseat states (MUTATION lone_any_key: the key's seat not read)
    # This is also what makes a lift restore and not admit: its re-seating stands on such a removal (MUTATION
    # restores_unseated, the same break seen from the lift)
    if not MUT & {"lone_any_key", "restores_unseated"} and r["to"][0] not in members_at(P, past, r["obj"], heads, AGENT):
        return False
    # a lone act by a key is read through the same end rule: a revoked moderator key's late lone removal does not
    # stand (the key view; MUTATION lone_key_view_unread)
    kv = KEY_VIEW[-1] if "lone_key_view_unread" not in MUT else None
    if kv is not None and not kv(r["id"], r["signer"]): return False
    # the signer holds `moderate` at the newest heads it names, read with the withdrawals in the row's own past (its
    # laying down of the seat there: members_at, MUTATION ends_at_heads_unread)
    return holder_or_deputy(r, P, past, r["obj"], heads, removing_standing({q["id"]: q for q in P}, r["obj"]), "lone_removal_by_key" in MUT)


def reseats(r, by):
    """r is a re-seating citing a removal (`content` an unseat): a lift's row, counted by the objections it names."""
    c = by.get(r.get("content"))
    return r["kind"] == "offer" and c is not None and c["kind"] == "unseat"


def objection_back(a, P, past):
    """Objection `a` was taken back among P (a lift's own past) by the party that signed it, from any live device of a person: then it is none of the
    lift's voices ("A person's live vote rows", CC 4.5.13). A withdrawal the lift does not have in its past changes nothing in it. MUTATION
    withdrawn_objection_counts: an objection the lift names is a voice whatever its signer did after."""
    if "withdrawn_objection_counts" in MUT: return False
    ws = [w for w in P if w["kind"] == "withdraw" and w.get("target") == a["id"]]
    if not ws: return False
    by = {q["id"]: q for q in P}
    return any(same_author(by, lambda x, y: past(x["id"], y["id"]), w, a) for w in ws)


def objection_rows(r, P, past, v):
    """Of each signer in `v` (lift_voices), the own past of each objection of theirs that lift `r` names (own_past)."""
    rem = lifted(r, {q["id"]: q for q in P})
    out = {}
    for a in P:
        if a["kind"] == "answer" and rem is not None and a.get("of") == rem["id"] and a.get("says") == "object" and a["id"] in r["names"] and a["signer"] in v \
                and not objection_back(a, P, past):
            out.setdefault(a["signer"], []).append((own_past(P, past, a), a.get("author")))
    return out


def lift_voices(r, P, past, by):
    """The voices of a re-seating row, or None where it is none: the signers of the objections it names to the lone
    removal it cites, less that removal's author."""
    rem = lifted(r, by)
    if r["kind"] == "offer" and rem is not None and family(rem) in LIFTABLE and r.get("scope") == "act" \
            and rem.get("obj") == r.get("obj") and "lone_act_lift_unread" not in MUT:
        # the lift of a duty holder's lone act (quarantine, slash, takedown): the objections it names to that act. A
        # takedown on an immediate-removal basis is not objectable: the lift concludes nothing (CC 4.5.13)
        if not liftable_basis(rem): return None
        v = frozenset(a["signer"] for a in P if a["kind"] == "answer" and a.get("of") == rem["id"]
                      and a.get("says") == "object" and a["id"] in r["names"] and not objection_back(a, P, past))
        return v if "author_voice" in MUT else v - {rem["signer"]}
    if r["kind"] != "offer" or rem is None or rem["kind"] != "unseat" or not lone_removal(rem, P, past): return None
    # the same seat. The re-seating names the newest counted changes in its own past, as every roster row does (H4),
    # so it no longer names the removal's head; its base is the members at both heads (lift_base)
    if (rem["obj"], rem["scope"], tuple(rem["to"])) != (r["obj"], r["scope"], tuple(r["to"])):
        return None
    # each objection by the end rule, through the key view (MUTATION lift_key_view_unread: every objection counts)
    kv = KEY_VIEW[-1] if "lift_key_view_unread" not in MUT else None
    v = frozenset(a["signer"] for a in P if a["kind"] == "answer" and a.get("of") == rem["id"] and a.get("says") == "object"
                  and a["id"] in r["names"] and (kv is None or kv(a["id"], a["signer"])) and not objection_back(a, P, past))
    return v if "author_voice" in MUT else v - {rem["signer"]}      # MUTATION author_voice: the author's objection counts


def room_count(yes, base):
    """The members' check of one member's act (the overturn, the lift, the count's receipt of a lone removal): more
    than half of the base, never fewer than two voices (MUTATION lift_no_floor: no floor). Whatever policy or need a
    row states, these counts are read by this rule alone."""
    _, n, d, floor = POLICY["moderation_overturn"]
    if "lift_half_lifts" in MUT:        # MUTATION: half of the base is enough (not "more than half")
        return d * len(yes) >= n * len(base) and (len(yes) >= floor or "lift_no_floor" in MUT)
    return d * len(yes) > n * len(base) and (len(yes) >= floor or "lift_no_floor" in MUT)


def lift_base(r, P, past, by):
    """(over, voters) of a lift: the persons seated at BOTH the removal's head and the lift's own heads (the newest
    counted changes in the lift's past, H4). A member removed, or that left, since the removal is out of it; one
    admitted since is out of it too, so a room that grows after a removal cannot pack its lift; a member removed and
    re-admitted is in it. The removal's author is taken apart by the caller. A lift restores: the key held its
    `agent` seat at the removal's head (lone_removal), so a moderator's "removal" of a key never seated, and a strict
    majority's objections, admit nothing past the room's own protocol. The members are persons: the key removed is an
    agent's, no voice and not counted over. MUTATIONS lift_base_lift_head (the base read at the lift's heads alone)
    and lift_base_removal_head (at the removal's head alone)."""
    rem_heads = lifted(r, by).get("head", ())
    if "lift_base_removal_head" in MUT: return counted_keys(P, past, r["obj"], rem_heads)
    mem, vot = counted_keys(P, past, r["obj"], r.get("head", ()))
    if "lift_base_lift_head" in MUT: return mem, vot
    mr, vr = counted_keys(P, past, r["obj"], rem_heads)
    return mem & mr, vot & vr


def lift_count(r, P, past, by, to=lambda ks: ks):
    """The overturn's count (window.py, moderation_overturn) over the objections a re-seating row names: a strict
    majority of the members at the head, the removal's author apart and the key seated apart (each no voice, and
    not counted over); never fewer than two."""
    v = lift_voices(r, P, past, by)
    if v is None: return False
    # the base is the persons at BOTH heads (lift_base: the removal's and the lift's own); the author apart by person
    # (KP1). A lift restores: the key held its `agent` seat at the head the removal names (lone_removal), so a
    # moderator's "removal" of a key never seated, and a strict majority's objections, admit nothing past the room's
    # own protocol; the key removed is an agent's, no voice and not counted over
    mem, vot = map(to, lift_base(r, P, past, by))         # (`to`: whom a reader who asks again holds it to, _count_under)
    author = lifted(r, by)["signer"]
    # the author's own keys are the author (KP1): base and objections by person, the author apart by person
    # (MUTATION lift_author_device, author_voice: the author's keys voices of it; lift_over_all: the author counted over)
    odd = MUT & {"author_voice", "lift_over_all", "lift_author_device"}
    mem, yes = count_persons(P, r["obj"], mem, v, vot, nears=objection_rows(r, P, past, v), acts=() if odd else (lifted(r, by),), past=past)
    if odd:
        a = {author, rep_of(P, author), rep_of(P, author, member=True)}
        if "lift_over_all" not in MUT: mem = mem - a
        if not MUT & {"author_voice", "lift_author_device"}: yes = yes - a
    return room_count(yes, mem)


def founding_many(by, obj):
    """obj is a founding row that seats several keys."""
    g = by.get(obj)
    return g is not None and g["kind"] == "offer" and g["obj"] == g["id"] and len(g["to"]) > 1


def own_keys(by, obj):
    """The object's own key: the object when it is a key; the signers and named subjects of the row when a row."""
    if obj in by:
        return signers(by[obj]) | frozenset(by[obj].get("subjects", ()))
    return frozenset({obj})


# ---- the moderator election (CC 4.5.13 "The moderator election", "One result on every node"; CC 4.5.4 rule 2) ----
# As the text of the Constitution at c44b7c16 states it (models/causal_kernel/ELECTION.md carries every rule with the
# sentence it rests on). NOTHING SIGNED OPENS AN ELECTION. The rows:
#   ballot      kind `ballot`, `ranking` best first, `of` the election id: the tuple ("election", room, tips), tips the
#               sorted ids of the latest seating rows that count, or () for a room never seated (the roster's genesis)
#   decline     kind `decline`, `of` the election id: the candidate's own row, terminal for that election
#   acceptance  the seating itself: an offer of `moderate`, conf group, policy `moderator_election`, signed by the
#               winner, `to` the winner, `of` the election id, `head` the roster it names (refs.head), `set` the ids of
#               the rows it was counted over (the digest's stand-in); its names hold the set, so it waits for it
#   window      kind `ewin` (`window:held`: `eid`, `cand` None for the ballot window or a candidate for its grace, `at`)
#               and kind `eland` (`window:landed`: `held` its held row's id, `at`); both signed by one roster member
# Two layers read an acceptance. THE ROW'S OWN PAST decides whether it concludes (election_count, run by seat_rule): its
# id read in its own past, the room locked there, its set exactly the rows of the election in its past, the floor, and
# the signer one the count can reach. THE ROWS HELD decide whether it stands (election_standing, read by Seats as
# `beaten`): the held landing that closes the ballot window, a candidate passed over only by a held landing of its
# grace, a decline concurrent with the signer's own acceptance, and then the larger set stands.
ELECTION_RANKS = 3               # "Each person ranks up to three": a ballot ranking more is void, the whole ballot
ELECTION_FLOOR = 2               # "The floor of two voices applies" (smaller of two and the electorate's size)
BALLOT_WINDOW_SECS = 86400       # "a vote of 24 hours" (policy row moderator_election)
GRACE_SECS_DEFAULT = 86400       # `election_grace_secs`: "it reads 86,400 seconds where the policy names none"
_EMEMO = {}
# THE LAW's setting of the lock (`law.lock`): "text" (the default: a community with no duty holder is locked, from its founding
# where the founding seats nobody) or "not_read" (a check about counting votes on a roster says so once, at its top). Any
# other value, or none, locks: a forgotten setting never unlocks.
LAW_LOCK = ["text"]
# `law.early_close`: "on" (the default, the rules author having taken it) or "off": where the set holds, from every person of the
# electorate, one ballot that counts, the acceptance needs no landing of the ballot window.
LAW_EARLY = ["on"]
# `law.duty_adult`: "not_read" (the default of this release: the kernel is pinned to rc25, which has no such rule; a duty seat is taken by any acceptance) or "asked" (CC 4.5.4
# "The holder's own statement": a person's acceptance of a conferred or elected duty seat states `adult`, or it takes no duty seat, `duty_acceptance_adult_unstated`;
# check_duty_adult.py says so once, at its top).
LAW_ADULT = ["not_read"]

# The count reads no age row and no guardian's binding, and the lock neither; a duty seat's stated end does nothing until a landing closes
# it (CC 4.5.13, ruled at pin rc24 53f85465; the landing is read since SEAT_END.md, send_held, send_land, seat_end_closed): a member in a minor band is barred at their own node, which
# signs no acceptance for them; they may decline; the members may recall. Nothing of it is read here.

# THE ONE TABLE of what a locked room's rows may still do (CC 4.5.13: "nobody may post, admit or act until a moderator
# is seated"). AWAITING CC, 2026-12-25: the exact list. Row class -> (may it conclude while locked, the class in words).
# Nothing else reads the lock: lock_class names the class of a row and LOCK_TABLE says.
LOCK_TABLE = {
    "ballot":          (True,  "a ballot of the election"),
    "decline":         (True,  "a decline of the election"),
    "acceptance":      (True,  "the election's acceptance"),
    "window_row":      (True,  "a window:held or window:landed row of the election"),
    "fallback_window": (True,  "a window:held or window:landed row of the members' fallback on a report (CC 4.5.13: what the members' vote concludes takes effect)"),
    "check_window":    (True,  "a window:held or window:landed row of the members' check on a holder's act (answer 4: what the members' vote concludes takes effect)"),
    "seat_end_window": (True,  "a window:held or window:landed row of the end a seat's row (or a deputy's edge) states (answer 5: it goes on)"),
    "other_window":    (False, "a window:held or window:landed row of default_content, default_standing, default_irreversible or community_invite (answer 5): stopped, and it does not land after the lock"),
    "resignation":     (True,  "a member's resignation (a lock traps nobody)"),
    "own_withdrawal":  (True,  "a person's withdrawal of their own row"),
    "admit":           (False, "an admission to the roster (member, agent)"),
    "admit_proposal":  (False, "a proposal of an admission (it does not land later)"),
    "admit_acceptance": (False, "the joiner's acceptance of an admission, whenever the admission was counted"),
    "report_vote":     (True,  "an objection, a report, a vote on a moderation action (no row of the model gates them)"),
    "keeps":           (True,  "a membership:keeps row: it seats nobody, moves no duty and shows only rows the room holds (CC 4.5.13)"),
    "remove":          (False, "a removal from the roster"),
    "duty_confer":     (False, "a conferral of a duty by a count"),
    "duty_end":        (False, "the end of a duty seat by a count (a recall)"),
    "other_count":     (False, "any other counted offer or unseat over the room"),
    "post":            (False, "a post to the room (no row of the model: a node's own door)"),
}


def window_opener(r, by):
    """The row that opens the window a `window:held` or `window:landed` row r belongs to, or None: a held row of a seat's end names the seating
    row (`seat`); a landing of one names its held row; a window of the window table names its opener (`of`). For a reading that holds no `by`, none."""
    if by is None: return None
    if r["kind"] == "eland": r = by.get(r.get("held")) or by.get(r.get("of")) or r
    if r.get("seat") is not None: return by.get(r["seat"])
    return by.get(r.get("of"))


def window_room(r, by):
    """The room a `window:held` or `window:landed` row r belongs to, or None: an election's window is its election id's room (`("election", room, tips)`),
    any other window its opener's object."""
    h = (by.get(r.get("held")) or r) if (by is not None and r["kind"] == "eland") else r
    if h.get("eid") is not None: return h["eid"][1]
    return (window_opener(r, by) or {}).get("obj")


LOCK_STOPPED_WINDOWS = ("default_content", "default_standing", "default_irreversible", "community_invite")


def window_class(r, by=None):
    """The class (LOCK_TABLE) of a `window:held` or `window:landed` row in a locked room. The Constitution session's answers of 2027-01-01 on
    CIRISConstitution#338 (5): exactly four windows are stopped, `default_content`, `default_standing`, `default_irreversible` and `community_invite`
    (`other_window`); the others go on: the election's ballot window and a candidate's grace (`window_row`), the end a seat's row states or a deputy's edge states
    (`seat_end_window`, "the end a seat's row states" in the cell of `data/lock_table.tsv`), the members' fallback on a report (`fallback_window`) and the members' check on a holder's act (`check_window`, answer 4).
    MUTATIONS lock_window_all_exempt (every window row exempt), lock_fallback_stopped, lock_check_stopped, lock_election_window_stopped,
    lock_seat_end_window_stopped, lock_every_window_stopped (every window but the election's stopped: the reading of the table's cell)."""
    if "lock_window_all_exempt" in MUT: return "window_row"
    if r["kind"] in ("ewin", "eland"):
        h = by.get(r.get("held")) if (by is not None and r["kind"] == "eland") else r
        if h is None: return "window_row" if r.get("eid") is not None else "other_window"
        if h.get("eid") is not None: return "other_window" if "lock_election_window_stopped" in MUT else "window_row"   # an election's window
        if h.get("seat") is not None: return "other_window" if "lock_seat_end_window_stopped" in MUT else "seat_end_window"  # a seat's or an edge's end
        return "other_window"
    o = window_opener(r, by)
    name = ((o or {}).get("window") or "").split("@")[0]
    if name in LOCK_STOPPED_WINDOWS: return "other_window"
    if name == "moderation_fallback": return "other_window" if "lock_fallback_stopped" in MUT else "fallback_window"
    if "lock_every_window_stopped" in MUT: return "other_window"
    return "other_window" if "lock_check_stopped" in MUT else "check_window"        # the members' check on a holder's act, any window that goes on


def lock_class(r, by=None):
    """The class (LOCK_TABLE) of row r over a room, or None for a row that is no act of the room."""
    k = r["kind"]
    if k == "keeps": return "other_count" if "lock_keeps_stopped" in MUT else "keeps"       # MUTATION lock_keeps_stopped
    if k == "ballot": return "ballot"
    if k == "decline" and r.get("of") is not None and "answers" not in r: return "decline"
    if k in ("ewin", "eland", "receipt", "landing"): return window_class(r, by)
    if k == "withdraw": return "resignation" if resigns(r) else "own_withdrawal"
    if k == "proposal" and r.get("obj") is not None: return "admit_proposal"        # a proposal of an admission: stopped, and it does not land later
    if k == "accept" and by is not None and r.get("answers") in by and by[r["answers"]]["kind"] == "proposal":
        return "admit_acceptance"                  # the joiner's answer to a proposal
    if k == "accept" and by is not None and r.get("of") in by and by[r["of"]]["kind"] == "offer" and \
            by[r["of"]].get("conf") == "group" and by[r["of"]].get("scope") in ROSTER_SEATS:
        return "admit_acceptance"                  # every acceptance of an admission, though it was counted before the lock
    if k in ("offer", "unseat") and r.get("conf") == "group":
        if k == "offer" and is_election(r): return "acceptance"
        sc = r.get("scope")
        if sc in ROSTER_SEATS: return "admit" if k == "offer" else "remove"
        if sc is not None and is_duty(sc): return "duty_confer" if k == "offer" else "duty_end"
        return "other_count"
    return None


def _how():
    """How a reading reads who signed a row, as part of a memo's key: made inside a reading of held rows, which reads each act by its own past alone (_DEEP), or
    with links held beside the rows (LINKS: the memo's value keeps them, so that no id is used again)."""
    return bool(_DEEP[0]), id(LINKS[-1]) if LINKS[-1] else None, _SEAT_END_BUSY[0], PLACE[-1]       # (a reading made while a seat end's landing is read has no duty end in it)


def _pm(tag, P, f, extra=()):
    """One memo for the readings over a set of rows (by the identity of the row objects, held in the value)."""
    key = (tag, frozenset(id(q) for q in P), frozenset(MUT), id(KEY_VIEW[-1]), id(HELD_RECORDS[-1]),
           LAW_EARLY[-1], LAW_LOCK[-1], _RENDS[-1], _RVOID[-1], _UNTAKEN[-1], _how(), extra)
    got = _EMEMO.get(key)
    if got is None:
        got = _EMEMO[key] = (tuple(P), f(), LINKS[-1])
    return got[1]


_UNTAKEN = [frozenset()]      # the rows the reader's roster does not take: S'' roster_void for every reader, the reader's void


def _void_of(P):
    """The changes over the rooms of P that are void by their own past, alike for every reader: S'' over the rows P (void_changes: self-forked, and built on a void
    change unless rescued), for each room a counted act is over, as if one row had them all in its past. None of a reader's line is read: the reader's void and ends
    are `_RVOID` and `_RENDS`, which `_alike` empties."""
    def f():
        out = set()
        for obj in sorted({r["obj"] for r in P if CP.is_counted_act(r, r.get("obj"))}, key=str):
            out |= void_changes({"id": ("roster", obj), "obj": obj, "kind": "roster"}, P)
        return frozenset(out)
    return _pm("voidp", P, f)


def taken(rows, place=None):
    """THE ONE SET of changes an election's answer is read over (CC 4.5.13, "One result on every node"): the rows the reader's roster TAKES (the ruling on r93
    and r103: every `counted`, `end` and `holds` is as the roster takes it, never as concluded): the concluded rows less the changes void by their own past, which
    every reader has alike (`_void_of`, S''), and less nothing of a reader's line. `election_now` (its heads, its seating rows, its id, its set, its cites),
    `election_id`, the lock (`no_duty_holder`) and the seats' own reading of an acceptance (`acceptance_view`) all ask it; a row of an election's answer read over
    the concluded rows directly reads a change that the seats set aside (CIRISKernel#245: a winner told to name a change the seats set aside, an acceptance
    that counts and seats nobody, a room that reads as not locked with no holder). MUTATIONS now_over_concluded, id_over_concluded, view_over_concluded, early_over_concluded (the lock reads `seats_of(taken(P))`, whose own seats drop the same changes, so that place alone has no break that changes an answer): that
    place reads the concluded rows. (A switch that read the rows as concluded, for every place at once, was taken out, #220.)"""
    if ((place == "now" and "now_over_concluded" in MUT) or (place == "id" and "id_over_concluded" in MUT) or (place == "view" and "view_over_concluded" in MUT)
            or (place == "early" and "early_over_concluded" in MUT)): return list(rows)
    out = _UNTAKEN[-1] | _RVOID[-1] | _RENDS[-1]
    if "taken_void_unread" not in MUT: out = out | _void_of(rows)
    return [q for q in rows if q["id"] not in out]


def states_adult(r):
    """The acceptance row r states `adult` (CC 4.5.4, "The holder's own statement": their own word that they are an adult, and no band): the host's fact, not stated by default.
    The one predicate every reading of a person's duty acceptance asks."""
    return bool(r.get("adult"))


def is_election(o, table=None):
    """An acceptance of the election: a counted offer under the ranked count (`moderator_election`). A roster change: it
    names the newest counted changes over the room as its heads (H4) and sits on the reader's line by them; its count is
    its own set's (election_count and election_standing)."""
    return o.get("kind") == "offer" and o.get("conf") == "group" and \
        K.rule(table or POLICY, o.get("policy"), ("unknown",))[0] == "ranked"


def _windows_beside(P, sub):
    """The window rows (`window:held`, `window:landed`) of P that the sub-reading `sub` of it lacks: a reading of the seats at a
    head or on a line reads them with the window rows its reading row holds, since an election's acceptance counts only
    where the node holds the landing that closes the ballot window (CC 4.5.13)."""
    if "windows_beside_unread" in MUT: return []        # MUTATION: a seat's stated end that landed in an act's own past, beside the head it names, is not read
    have = {q["id"] for q in sub}
    return [q for q in P if q["kind"] in ("ewin", "eland") and q["id"] not in have]


def id_seats(E):
    """The seats founding row E gave: each duty seat it gives a signer (its map's, the one-founder's `moderate`, the
    older presentation's `duty`); for an acceptance, its winner's `moderate`. [(offer, key, scope)]."""
    if E.get("obj") == E["id"]:
        return [(E["id"], k, sc) for k in E["to"] for sc in seat_scopes(E, k)
                if (sc != E["scope"] or sc == "duty") and is_duty(sc, record_duties(E))]
    return [(E["id"], E["to"][0], "moderate")] if E.get("to") else []


# ---- the id: named by what every node holds ---------------------------------------------------------------------
def seating_rows(P, past, obj, by=None):
    """The seating rows over room obj among P (a row's concluded causal past): a row that seats a duty holder and counts.
    A founding record that names one (its own id), a conferral of a duty with its acceptance (the conferral's id), and an
    election's acceptance that STANDS in P. An acceptance that lost to a larger set, or ties, is none (CC 4.5.13).
    MUTATION lost_seats: every acceptance is one; MUTATION acceptance_not_seating: none is."""
    by = by or {q["id"]: q for q in P}
    g = by.get(obj)
    out = []
    if g is not None and id_seats(g) and "founding_not_seating" not in MUT: out.append(obj)   # MUTATION: the founding record is no seating row
    said = {}
    for a in P:
        if a["kind"] == "accept" and a.get("of") is not None: said.setdefault(a["of"], set()).add(a["signer"])
    stand = election_standing(P, past) if "acceptance_not_seating" not in MUT else frozenset()
    for q in P:
        if q["kind"] != "offer" or q.get("obj") != obj or q["id"] == obj: continue
        if is_election(q):
            if q["id"] in stand or "lost_seats" in MUT: out.append(q["id"])
            continue
        sc = q.get("scope")
        if sc is None or sc in ROSTER_SEATS or not is_duty(sc, declared(by, obj)) or deputy_edge(q, by): continue      # (a deputy's edge seats nobody)
        if "conferral_not_seating" in MUT: continue                                                   # MUTATION: a conferral is no seating row
        if any(k in signers(q) or k in said.get(q["id"], ()) for k in q.get("to", ())): out.append(q["id"])
    return out


def election_id(P, past, obj):
    """The id of room obj's election read in the causal past P of the row that names it: ("election", obj, tips), the tips
    the latest seating rows (those in no other seating row's causal past) in order of id, () where the room was never
    seated (the roster's genesis). None where P holds no community obj. MUTATION id_all_rows: every row moves it."""
    P = taken(P, "id")
    def f():
        by = {q["id"]: q for q in P}
        if kind_of(by, obj) != "community": return None
        rows = seating_rows(P, past, obj, by)
        tips = tuple(sorted(s for s in rows if "tips_all" in MUT or not any(t != s and past(s, t) for t in rows)))   # MUTATION tips_all
        if "id_all_rows" in MUT: tips = tips + tuple(sorted(q["id"] for q in P if q["kind"] in ("ballot", "decline")))
        return ("election", obj, tips)
    return _pm("eid", P, f, (obj,))


class _alike:
    """The reading of the lock and of an election's acceptance is the row's own causal past and the same on every node (CC 4.5.13, "One
    result on every node"): a reader's line, void and seat ends decide neither whether an acceptance concludes nor whether the lock stops a
    row. MUTATION reader_decides_lock: the reader's void and ends are read there."""
    def __enter__(self):
        if "reader_decides_lock" in MUT: return
        self.pushed = True
        _RVOID.append(frozenset()); _RENDS.append(frozenset())
    def __exit__(self, *a):
        if getattr(self, "pushed", False): _RVOID.pop(); _RENDS.pop()


def _holder_untouched(P, g, ag):
    """Sufficient, never necessary, for "the room has a duty holder": some non-agent holder k of the room, seated by the founding g or by a
    conferral of a duty that k accepted (a counted or the lone holder's own, k a member), whose seat NO row of P can have ended: no
    withdrawal signed by k or by a key of k's person, or aimed at a row that seats k; no unseat naming a key of k's person; no revocation or
    rotation of one; no merge, landing or dissolution; no stated end. In doubt it says no, and the full reading decides (MUTATION
    touched_unread: the rows that can end a seat are not looked at; conferral_unread: only the founding's holders are candidates)."""
    if any(is_dissolve(q) and q.get("obj") == g["id"] for q in P): return False
    by = {q["id"]: q for q in P}
    room, decl = g["id"], declared(by, g["id"])
    cands = {}                                   # holder key -> the rows that seat it
    for _, k, _ in id_seats(g):
        if k not in ag: cands.setdefault(k, set()).add(room)
    if "conferral_unread" not in MUT:
        members = {k for k in g.get("to", ())} | {k for q in P if q["kind"] == "offer" and q.get("obj") == room and q.get("scope") in ROSTER_SEATS
                                                   and q.get("conf") == "group" for k in q.get("to", ())}
        for c in P:
            if c["kind"] != "offer" or c.get("obj") != room or c["id"] == room or c.get("conf") not in ("self", "group") or deputy_edge(c, by): continue
            if not (c.get("scope") and c["scope"] not in ROSTER_SEATS and is_duty(c["scope"], decl)) or len(c.get("to", ())) != 1: continue
            k = c["to"][0]
            # a conferral counted beside a newer counted change of the room (neither in the other's past) is void on the line, and of two
            # tips neither may stand: only a conferral no counted change of the room is concurrent with is a candidate (MUTATION
            # conferral_concurrent_unread: the concurrent change is not looked at)
            if "conferral_concurrent_unread" not in MUT:
                up = CK.ancestors(by, c["id"])
                if any(q["id"] != c["id"] and q["id"] not in up and c["id"] not in CK.ancestors(by, q["id"]) and change(q, room, by) for q in P): continue
            accs = [a for a in P if a["kind"] == "accept" and a.get("of") == c["id"] and a["signer"] == k]
            acc = [a["id"] for a in accs]
            if k in ag or k not in members or not (acc or k in (c["signer"],) + tuple(c.get("cosigners", ()))): continue
            # a person's duty seat stands on an acceptance that states `adult` (CC 4.5.4): the election's own row, or a row that answers the conferral; a second signature is none
            if LAW_ADULT[-1] == "asked" and "duty_adult_unread" not in MUT and not (states_adult(c) if is_election(c) else any(states_adult(a) for a in accs)): continue
            cands.setdefault(k, set()).update([c["id"]] + acc)
    if not cands: return False
    ends = [q for q in P if q["kind"] in ("withdraw", "unseat", "revoke", "landing") or q.get("merge")
            or (q["kind"] == "rec" and q.get("succ_of")) or (is_seat_end_landing(q, by) and "seat_end_shortcut_unread" not in MUT)]
    if "touched_unread" in MUT or not ends: return True
    persons = {x["signer"] for x in P if x["kind"] == "offer" and x.get("obj") == x["id"] and kind_of(by, x["id"]) in SELF_KINDS}
    named_by = {p: keys_named_for(P, p) for p in persons}
    for k in sorted(cands):
        rel = {k}
        for p, named in named_by.items():
            if k in named: rel |= named | {p}
        seating = cands[k] | {x["id"] for x in P if k in x.get("to", ()) and x.get("scope") in ROSTER_SEATS}
        def touches(q):
            if q["kind"] == "withdraw": return q["signer"] in rel or q.get("target") in seating
            if q["kind"] == "unseat": return bool(set(q.get("to", ())) & rel) or q["signer"] in rel
            if q["kind"] == "revoke": return q.get("key", q["signer"]) in rel
            if q["kind"] == "rec": return q.get("succ_of") in rel or q.get("key") in rel
            return True                                                    # a merge, a landing: in doubt
        if not any(touches(q) for q in ends): return True
    return False


def no_duty_holder(P, obj, by=None):
    """A community with no person holding a duty over it in the seats over the causal past P (the agents apart: an agent
    holds no duty as a person). The fact the election needs (CC 4.5.13: "a community with no duty holder left"); from the
    founding where the founding record seats nobody. Families, self rosters, voices, infrastructure rooms and affiliations
    have none (they have no such election). MUTATION lock_any_kind: every kind of room."""
    def f():
      with _alike():
        b = by or {q["id"]: q for q in P}
        if obj not in b or (kind_of(b, obj) != "community" and "lock_any_kind" not in MUT): return False
        g = b[obj]
        # a founding that seats a holder who is no registered agent, and nothing in P that ends a seat (a lay-down, an unseat, a key's
        # revocation, a rotation): not locked, with no need to read the seats
        ag = registered_agents(P)     # every key with an `agent` word among the rows: more than the agents by their seats, so the shortcut says less
        seats_nonagent = any(k not in ag for _, k, _ in id_seats(g))
        if "shortcut_agent_unread" in MUT: seats_nonagent = bool(id_seats(g))        # MUTATION: an agent-only founding takes the shortcut
        if seats_nonagent and not any(
                q["kind"] in ("withdraw", "unseat", "revoke") or (q["kind"] == "rec" and q.get("succ_of")) or (is_seat_end_landing(q, b) and "seat_end_shortcut_unread" not in MUT) for q in P):
            return False
        # a sharper sufficient condition, with no seats built: a duty holder of the founding, no agent, whose seat no row of the past can have
        # ended, still holds, whoever else has left (MUTATION shortcut_off: the full reading only, to compare the two on every world)
        if "shortcut_off" not in MUT and _holder_untouched(P, g, ag): return False
        Q = seats_of(taken(P, "lock"))
        hold = Q.holders("duty", obj) - Q.holders(AGENT, obj)
        if "laydown_by_removed_vacates" in MUT and any(q["kind"] == "withdraw" and q.get("scope") for q in P): hold = set()   # MUTATION: any lay-down, a removed key's too, empties the room
        if "agent_holder_counted" not in MUT: hold = hold - Q.placed("duty", obj, "agent")   # MUTATION: a duty seat that is an agent's place holds the duty
        if "holder_keys_unread" not in MUT:            # a holder with no key of its own identity that stands is no duty holder
            hold = {k for k in hold if holder_stands(P, k)}
        return not hold
    return _pm("nodh", P, f, (obj,))


def room_locked(P, obj, by=None):
    """Room obj is LOCKED in the causal past P (CC 4.5.13: "A community with no duty holder left locks: read-only to
    everyone"): it has no duty holder there (no_duty_holder), from the founding where the founding record seats nobody."""
    return no_duty_holder(P, obj, by)


def lock_since(P, past, obj, by=None):
    """Where a locked room's lock comes from, the host's answer beside `room_locked`: None where the room is not locked in P;
    ("founding",) where nothing in P ends a seat (the founding seated nobody who holds a duty), else ("ends", ids): the rows of P that
    end a seat (a lay-down, an unseat, a key's revocation, a rotation record) and have no other such row after them in P, in order of id.
    They are the rows to look at, not each a proof that it was the last holder's."""
    b = by or {q["id"]: q for q in P}
    if not room_locked(P, obj, b): return None
    ends = [q["id"] for q in P if q["kind"] in ("withdraw", "unseat", "revoke") or (q["kind"] == "rec" and q.get("succ_of")) or (is_seat_end_landing(q, b) and "seat_end_lock_since_unread" not in MUT)]
    if not ends: return ("founding",)
    return ("ends", tuple(sorted(e for e in ends if not any(f != e and past(e, f) for f in ends))))


def lock_blocks(r, P, past, by):
    """The lock stops row r (CC 4.5.13: "nobody may post, admit or act"): r is a counted act over a locked room that
    LOCK_TABLE does not exempt. MUTATION lock_unread: the lock stops nothing."""
    if "lock_unread" in MUT or LAW_LOCK[-1] == "not_read": return False
    c = lock_class(r, by)
    if c is None or LOCK_TABLE[c][0] or (c in ("admit", "admit_proposal", "admit_acceptance") and "lock_admit_exempt" in MUT): return False
    obj = r.get("obj") if r.get("obj") is not None else (by.get(r.get("of")) or by.get(r.get("answers")) or {}).get("obj")
    if obj is None and r["kind"] in ("ewin", "eland", "receipt", "landing"): obj = window_room(r, by)      # a window row: its room
    if obj is None or obj == r["id"] or obj not in by: return False
    return room_locked(P, obj, by)


# ---- the windows: two rows of one member's own ------------------------------------------------------------------
def ewin_held(id, signer, eid, at, cand=None, names=()):
    """`window:held` of an election: the ballot window (cand None) or the grace of candidate `cand`, at the signer's own
    instant `at` (None: it states none)."""
    return R(id, "ewin", signer, tuple(names), eid=eid, cand=cand, at=at)


def ewin_land(id, signer, held, at, names=(), eid=None):
    """`window:landed`: a landing that names the held row `held`, at the signer's own instant `at`. `eid`: the election its held row
    is of (a fixture's convenience for naming it; no rule reads it)."""
    return R(id, "eland", signer, tuple(names) + ((held,) if held not in names else ()), held=held, at=at, eid=eid)


# ---- the end a duty seat's own row states: two rows of one member's own, as the election's windows are (CC 4.5.13) --------
# "The end a seat's own row states closes by the same two rows, the held row naming the seating row. That end has run when the held
# row's `asserted_at` is not before it, and no node's clock is read. Until that landing the seat stands for every row, and the landing is
# an end read at the head it names." The seating row states the end as `expires_at`; the held row is an `ewin` that names the seating row
# (`seat`, and no election), the landing an `eland` that names the held row.
def send_held(id, signer, seat, at, names=()):
    """`window:held` of the end the seating row `seat` states, at the signer's own instant `at` (None: it states none)."""
    return R(id, "ewin", signer, tuple(names) + ((seat,) if seat not in names else ()), eid=None, cand=None, seat=seat, at=at)


def send_land(id, signer, held, at=None, names=()):
    """`window:landed` that names the held row `held` of a seat's end."""
    return R(id, "eland", signer, tuple(names) + ((held,) if held not in names else ()), held=held, at=at, eid=None)


def is_seat_end_landing(q, by):
    """Landing q closes the end of a seat: it names a held row that names a seating row. The one question "is this landing of a seat's end"."""
    return q["kind"] == "eland" and (by.get(q.get("held")) or {}).get("seat") is not None


def seat_end_landings(rows, past, by):
    """The landings among `rows` that close the end a seating row states, [(landing, held, seating row)]: a held row that names a
    seating row (an offer, a founding record too) whose own `expires_at` the held row's `at` is not before, signed by a member of the room
    read at the heads of the held row's own past; a landing that names the held row, signed by the SAME key. An instant missing: not run.
    MUTATIONS seat_end_any_signer (held row and landing by different keys), seat_end_non_member (any signer), seat_end_instant_unread
    (the end read as run), seat_end_before_unread (a held row before the end counts)."""
    def f():
        out = []
        kv = KEY_VIEW[-1]
        for H in rows:
            if H["kind"] != "ewin" or H.get("seat") is None: continue
            s = by.get(H["seat"])
            if s is None or s["kind"] != "offer": continue
            e, a = s.get("expires_at"), H.get("at")
            if "seat_end_instant_unread" not in MUT and (e is None or a is None): continue
            if "seat_end_instant_unread" not in MUT and a < e and "seat_end_before_unread" not in MUT: continue
            if kv is not None and not kv(H["id"], H["signer"]): continue
            obj = s["obj"]
            if "seat_end_non_member" not in MUT:
                sub = [q for q in rows if past(q["id"], H["id"])]
                heads = newest_changes(sub, past, obj, {q["id"]: q for q in sub})
                roster = as_persons(members_at(sub, past, obj, heads, "member"), _np(sub), obj, room=obj)
                if person_for(H["signer"], roster, _np(rows), by, obj, room=obj, near=own_past(rows, past, H), named=H.get("author")) is None: continue
            for L in rows:
                if L["kind"] != "eland" or L.get("held") != H["id"]: continue
                if L["signer"] != H["signer"] and "seat_end_any_signer" not in MUT: continue
                if kv is not None and not kv(L["id"], L["signer"]): continue
                out.append((L, H, s))
        return out
    return f()


def seat_end_closed(rows, past, by):
    """The ids of the seating rows whose stated end a landing among `rows` closes: the one reading of which duty seats the end has reached
    (Seats reads it for the seats; the lock and the election read the seats). MUTATION seat_end_unread: no landing closes one."""
    if "seat_end_unread" in MUT or _SEAT_END_BUSY[0] or not any(q["kind"] == "ewin" and q.get("seat") is not None for q in rows): return frozenset()
    _SEAT_END_BUSY[0] = True          # who is a member of the room is read without any duty seat's end: a duty end moves no roster
    try: return frozenset(s["id"] for _, _, s in seat_end_landings(rows, past, by))
    finally: _SEAT_END_BUSY[0] = False


_SEAT_END_BUSY = [False]


def own_past(rows, past, q):
    """The rows of `rows` in row q's own past, and q: where a vote on a row of its own is read ("A vote is read in the past of the row it is on",
    CC 2.6.1.7), for whether the room has seated its signer as a machine (rep_of's `near`). MUTATION vote_read_at_count: the rows of the row that
    counts it are read, so a seating after the vote takes its voice and one the vote does not know of is read into it."""
    if "vote_read_at_count" in MUT: return None
    return [x for x in rows if x["id"] == q["id"] or past(x["id"], q["id"])]


def _np(rows):
    """The rows less the election's acceptances: a person is its self roster's, never a seat's (the persons of a reading
    are read over these, so an acceptance's standing never waits on itself)."""
    return [q for q in rows if not is_election(q)]


def closing_landings(rows, past, by, E, cand, roster, secs, obj):
    """The landings among the rows held that close the window of election E for `cand` (None: the ballot window): a held
    row naming E (and the candidate), a landing naming that row, both signed by the SAME member of the roster the election
    names (by that member's own two instants, no node's clock), the landing's instant less the held row's at least the
    window's length. An instant missing: not run. MUTATIONS window_any_signer (held row and landing by different keys),
    window_non_member (any signer), window_instant_unread (the window read as run), window_wrong_election (any id)."""
    out = []
    kv = KEY_VIEW[-1]
    for H in rows:
        if H["kind"] != "ewin" or H.get("cand") != cand: continue
        if H.get("eid") != E and "window_wrong_election" not in MUT: continue
        if kv is not None and not kv(H["id"], H["signer"]): continue
        if "window_non_member" not in MUT and person_for(H["signer"], roster, _np(rows), by, obj, room=obj, near=own_past(rows, past, H), named=H.get("author")) is None: continue
        for L in rows:
            if L["kind"] != "eland" or L.get("held") != H["id"]: continue
            if L["signer"] != H["signer"] and "window_any_signer" not in MUT: continue
            if kv is not None and not kv(L["id"], L["signer"]): continue
            a, b = L.get("at"), H.get("at")
            if "window_instant_unread" not in MUT and (a is None or b is None or a - b < secs): continue
            out.append(L)
    return out


def grace_secs(by, obj):
    """`election_grace_secs`, the policy member of the room's record; 86,400 where none is named."""
    g = by.get(obj) or {}
    v = g.get("election_grace_secs")
    return (3600 if "grace_default_wrong" in MUT else GRACE_SECS_DEFAULT) if v is None else v


# ---- the count over an acceptance's set -------------------------------------------------------------------------


def keys_named_for(P, p):
    """The keys the rows of P name as person p's own: p and each key offered into a self roster p founded. ONLY to pick which rows
    concern p (revocations, removals); whether a key stands is person_keys' (the roster as the kernel reads it)."""
    by = {q["id"]: q for q in P}
    selves = [g["id"] for g in P if g["kind"] == "offer" and g.get("obj") == g["id"] and g["signer"] == p
              and kind_of(by, g["id"]) in SELF_KINDS]
    out = {p} | {k for q in P if q["kind"] == "offer" and q.get("obj") in selves for k in q.get("to", ())}
    while True:        # and the keys each was rotated to (a key record naming the key it succeeds)
        more = {q["key"] for q in P if q["kind"] == "rec" and q.get("succ_of") in out and q["key"] not in out}
        if not more: return out
        out |= more


def keys_standing(P, p):
    """The keys of person p that stand over P: `person_keys`, the one reading of a person's keys (the keys of its own roster the roster
    seats as it is read there, removals and self-revocations handled, a stranger's roster listing a key adding nothing), read once per
    past (the memo)."""
    def f():
        Pn = _np(P)
        S = CK.State(Pn, {q["id"]: True for q in Pn})
        keys = person_keys(S, p)
        if "rotation_chain_unread" in MUT: return frozenset(keys)
        # a key that was ROTATED stands only through its successor (key_end.successor, the one reading of a rotation): a key whose
        # revocation does not stand while a rotation of it does (the Constitution's ruling (1) on r114) lives while the key it was
        # rotated to does; a rotated-to key that is revoked leaves the person none (CC 2.4.1.1)
        import key_end as _KE
        roster = self_roster_ends(S)           # the roster's void of a rotation (a counted eviction of the rotated-to key citing it)
        def live(k, seen=()):
            nxt = _KE.successor(S, k, roster=roster)
            if nxt is None or nxt in seen: return not _KE.revocations(S, k, roster)
            return live(nxt, seen + (k,))
        return frozenset(k for k in keys if live(k))
    return _pm("pkeys", P, f, (p,))


def _rotated(P, k):
    """Key k was rotated: a key record names it as the key it succeeds (CC 2.4.1.1; a rotation ends nothing here: only a key's own
    revocation or its roster's eviction does, and a successor speaks for the same person)."""
    return any(q["kind"] == "rec" and q.get("succ_of") == k for q in P)


def holder_stands(P, k):
    """A duty holder's key k still stands: it speaks for a person over P (rep_of), or k, as a person's genesis key, has another key of
    its own that stands."""
    if "rotation_ends_key" in MUT and _rotated(P, k) and not keys_standing(P, k) - {k}: return False       # MUTATION
    rp = rep_of(_np(P), k)
    if (rp is not None and k in keys_standing(P, rp)) or keys_standing(P, k): return True
    if "device_holder_unread" in MUT: return False        # MUTATION: a revoked device key holds nothing, whatever its person has
    # a holder with another standing key of their own identity is still a holder (CC 4.5.4): a revoked device key has no voice of its
    # own, so the person behind it is the one whose own roster SEATED it, with its consent (never one that only names it), and exactly
    # one such person: a key seated in two persons' rosters speaks for neither
    by = {q["id"]: q for q in P}
    persons = {g["signer"] for g in P if g["kind"] == "offer" and g.get("obj") == g["id"] and kind_of(by, g["id"]) in SELF_KINDS}
    if "named_holder_read" in MUT:                         # MUTATION: any roster that names the key, seated or not
        return any(p != k and k in keys_named_for(P, p) and keys_standing(P, p) for p in persons)
    mine = [p for p in persons if p != k and seated_ever(P, p, k)]
    if "device_two_persons" in MUT: return bool(mine) and bool(keys_standing(P, mine[0]))     # MUTATION: a key of two persons speaks for the first
    return len(mine) == 1 and bool(keys_standing(P, mine[0]))


def seated_ever(P, person, k):
    """The person's own roster seated key k, with its consent, whatever has ended its place since (no end of k is read, ends_of_key, and no withdrawal), or k is the
    genesis key: a key that was only offered is none."""
    if k == person: return True
    Pe = [q for q in link_rows(_np(P), k) if q["kind"] != "withdraw"]
    by = {q["id"]: q for q in Pe}
    selves = [g["id"] for g in Pe if g["kind"] == "offer" and g.get("obj") == g["id"] and g["signer"] == person
              and kind_of(by, g["id"]) in SELF_KINDS]
    if not any(k in (q.get("to") or ()) and q.get("obj") in selves for q in Pe): return False          # (the cheap test first: some row there names the key)
    Q = seats_of(Pe)
    return any(k in Q.holders(by[g]["scope"], g) for g in selves)


def election_rows(P, past, obj, E, heads):
    """The rows of election E over room obj in the concluded rows P, and who they are of, at the roster heads `heads`: `roster` (persons), `left`
    (each whose resignation is held), `keyless` (each with no key that stands), the ballots, declines and withdrawals, and `expected`, exactly the
    rows an acceptance over P must have as its set (R15). The one reading of them, for an acceptance (acceptance_view) and for a host that is
    about to write one (election_now)."""
    by = {q["id"]: q for q in P}
    sub = [q for q in P if q["id"] in heads or any(past(q["id"], h) for h in heads)]
    mem = members_at(sub, past, obj, heads, "member") - members_at(sub, past, obj, heads, AGENT)   # an agent is no voice and no candidate
    if "agent_in_roster" in MUT: mem = mem | members_at(sub, past, obj, heads, AGENT)          # MUTATION: it is both
    Pn = _np(P)
    # (a key the room has seated as a machine signs there as itself, rep_of with `room`: its ballot, its decline and its window row are
    # no person's, CC 4.5.4 "in no count and in no base of any count"; read over the rows the election reads, the acceptance's own past)
    roster = as_persons(mem, Pn, obj, room=obj)                                                 # R13
    pw = lambda x, w: x["id"] in by and past(x["id"], w["id"])
    res = [(w, person_for(k, roster, Pn, by, obj, room=obj, near=own_past(P, past, w), named=w.get("author") if k == w["signer"] else None)) for w, k, gg in stay_ends([q for q in P if q["kind"] == "withdraw"], by, pw, held=None if "election_held_unread" in MUT else Pn)
           if gg == obj]
    res = [(w, p) for w, p in res if p is not None]
    left = frozenset(p for _, p in res)
    named = (lambda q: True) if "ballot_any_election" in MUT else (lambda q: q.get("of") == E)
    bals = [q for q in P if q["kind"] == "ballot" and named(q)]
    decs = [q for q in P if q["kind"] == "decline" and q.get("of") == E]
    tgt = {q["id"] for q in bals + decs}
    wds = []
    while True:                      # a withdrawal of a withdrawal of the election's rows is of the election too
        more = [q for q in P if q["kind"] == "withdraw" and q.get("target") in tgt and q["id"] not in tgt]
        if not more: break
        wds += more; tgt |= {q["id"] for q in more}
    # a person with no key that stands (CC 4.5.4: a revoked holder) is of no electorate and no candidate, by the revocations the
    # acceptance names: they are rows of its set as resignations are
    keyless = frozenset() if "keyless_unread" in MUT else frozenset(
        p for p in roster if not keys_standing(P, p) or ("rotation_ends_key" in MUT and _rotated(P, p) and not keys_standing(P, p) - {p}))
    kc = set().union(*[keys_named_for(P, p) for p in keyless]) if keyless else set()
    rev = [q["id"] for q in P if ("rotation_ends_key" in MUT and q["kind"] == "rec" and q.get("succ_of") in kc) or (q["kind"] == "revoke" and q.get("key", q["signer"]) in kc)
           or (q["kind"] == "unseat" and q.get("scope") in ("self", "key") and set(q.get("to", ())) & kc)]     # the removals too
    expected = frozenset(q["id"] for q in bals + decs + wds) | frozenset(w["id"] for w, _ in res) | frozenset(rev)
    return {"by": by, "Pn": Pn, "roster": roster, "left": left, "keyless": keyless, "bals": bals, "decs": decs, "wds": wds, "expected": expected}


def election_folded(b_, have, P, past, obj, E):
    """(electorate, one ballot per person [(person, ranking)], the persons who declined) of the rows election_rows read, the set `have` counted."""
    by, Pn, roster, left, keyless, bals, decs, wds = (b_[k] for k in ("by", "Pn", "roster", "left", "keyless", "bals", "decs", "wds"))
    electorate = (roster if "leaver_votes" in MUT else roster - left) - keyless
    kv = KEY_VIEW[-1] if "ballot_key_view_unread" not in MUT else None
    idok = lambda q: "ballot_id_unread" in MUT or "ballot_any_election" in MUT or \
        election_id([x for x in P if past(x["id"], q["id"])], past, obj) == E
    gone = {w["target"] for w in wds if w["target"] in by and by[w["target"]]["kind"] == "ballot"
            and (w["signer"] == by[w["target"]]["signer"] if "election_ballot_back_by_key" in MUT        # MUTATION: only the key that cast it takes a ballot back
                 else same_author(by, lambda a, b: past(a["id"], b["id"]), w, by[w["target"]])) and (kv is None or kv(w["id"], w["signer"]))}
    if "withdrawal_revives" in MUT:      # MUTATION: a withdrawal that is itself withdrawn withdraws nothing
        dead = {w["target"] for w in P if w["kind"] == "withdraw" and w.get("target") in {x["id"] for x in wds}}
        gone = {w["target"] for w in wds if w["id"] not in dead and w["target"] in by and by[w["target"]]["kind"] == "ballot"
                and w["signer"] == by[w["target"]]["signer"]}
    per, cast = {}, set()
    for b in bals:
        if b["id"] not in have or b["id"] in gone or not b.get("ranking"): continue
        if kv is not None and not kv(b["id"], b["signer"]): continue
        if not idok(b): continue                                                                # R7
        if len(b["ranking"]) > ELECTION_RANKS and "ballot_ranks_unbounded" not in MUT: continue # R10
        who = person_for(b["signer"], electorate, Pn, by, obj, room=obj, near=own_past(P, past, b), named=b.get("author")) if "persons_unread" not in MUT else (
            b["signer"] if b["signer"] in electorate else None)
        if who is None: continue                                                                # R13: any other person
        per.setdefault(who, set()).add(tuple(b["ranking"]))
        cast.add((who, b["signer"]))
    # each voice of a count needs a key of its own (own_key_each): a key that two persons' lists hold casts one person's ballot, whichever persons its ballots name
    placed = own_key_each(cast)
    # R9: agreeing ballots one; disagreeing ballots, neither withdrawn, none until a withdrawal leaves one
    folded = [(p, sorted(s)[0]) for p, s in sorted(per.items()) if p in placed and (len(s) == 1 or "disagree_first" in MUT and s)]
    declined = set()
    dgone = {w["target"] for w in wds if w.get("target") in {x["id"] for x in decs}} if "decline_withdrawn_counts" in MUT else set()
    for d in decs:
        if d["id"] not in have or not idok(d) or d["id"] in dgone: continue
        if kv is not None and not kv(d["id"], d["signer"]): continue
        who = person_for(d["signer"], roster, Pn, by, obj, room=obj, near=own_past(P, past, d), named=d.get("author"))
        if who is not None: declined.add(who)
    if "decliner_no_vote" in MUT: folded = [(p, rk) for p, rk in folded if p not in declined]   # MUTATION: a decliner's ballot dropped
    return electorate, folded, declined


def acceptance_view(a, P, past):
    """Acceptance a read over its own concluded causal past P, or None where it concludes nothing there:
    {"E", "roster" (persons at the head it names), "electorate" (less each whose resignation is in the set), "folded"
    (one ballot per person: [(person, ranking)]), "declined" (persons whose decline is in the set), "floor"}.
    The rules (ELECTION.md R*): its id read in its own past; the room locked there; no standing acceptance of its election
    in that past; its set exactly the ballots, withdrawals, declines and resignations of the election in that past; the
    electorate the persons of the roster at its head less the resigned; the floor min(2, electorate)."""
    P = taken(P, "view")            # the acceptance's own past, less the changes void by it (`taken`)
    def f():
        by = {q["id"]: q for q in P}
        obj, E = a.get("obj"), a.get("of")
        if not (isinstance(E, tuple) and len(a.get("to", ())) == 1): return None
        if kind_of(by, obj) != "community": return None
        if "id_stated_unread" not in MUT and election_id(P, past, obj) != E: return None            # R6
        if "lock_unread_election" not in MUT and not no_duty_holder(P, obj, by): return None       # R26
        # R17 is implied by R6 where the standing acceptance counts as a seating row (the id read in the acceptance's past then names it, and the id
        # it states no longer matches): case A90 shows the answer, and no plant of its own can change one
        if "standing_in_past_unread" not in MUT:                                                    # R17
            st = election_standing(P, past)
            if any(q["id"] in st and q.get("of") == E for q in P if is_election(q)): return None
        heads = tuple(a.get("head", ()))
        if not heads: return None
        b_ = election_rows(P, past, obj, E, heads)
        roster, expected = b_["roster"], b_["expected"]
        have = frozenset(a.get("set", ()))
        if "set_open" in MUT: ok = have <= expected
        elif "set_unread" in MUT: ok = True
        else: ok = have == expected                                                                 # R15
        if not ok: return None
        electorate, folded, declined = election_folded(b_, have, P, past, obj, E)
        n = len(roster) if "floor_named" in MUT else len(electorate)
        floor = ELECTION_FLOOR if "floor_two" in MUT else min(ELECTION_FLOOR, n)
        if len(electorate) == 0 or len(folded) < max(floor, 1): return None                        # R12
        return {"E": E, "roster": roster, "electorate": electorate, "cands": electorate, "folded": folded,
                "declined": frozenset() if "decline_unread" in MUT else frozenset(declined), "floor": floor}
    return _pm("aview", P, f, (a["id"],))


def _window_secs():
    return 3600 if "window_secs_short" in MUT else BALLOT_WINDOW_SECS


def _early_in_past(v):
    """The early close read in the acceptance's own past: every person of its electorate has a counted ballot in its set."""
    return LAW_EARLY[-1] == "on" and "early_past_unread" not in MUT and (len(v["folded"]) == len(v["electorate"]) or "early_all_unread" in MUT and bool(v["folded"]))


def election_count(r, P, past, by):
    with _alike():
        return _election_count(r, P, past, by)


def _election_count(r, P, past, by):
    """Whether acceptance r CONCLUDES (over its own concluded past P): the view holds, and its signer is the winner, or
    the winner's runoff successor once the winners ahead of it declined (the yield itself, once the passed over are
    read, is election_standing's). The seating is the winner's own."""
    if r["kind"] != "offer" or not r.get("to"): return False
    kv0 = KEY_VIEW[-1] if "acceptance_key_view_unread" not in MUT else None
    if kv0 is not None and not kv0(r["id"], r["signer"]): return False
    v = acceptance_view(r, P, past)
    if v is None: return False
    me = r["to"][0]
    # the acceptance rests on the landing it names (a closing landing in its own causal past) or on the early close in its own
    # past; one that has neither concludes nothing, and the winner signs again once they hold the landing
    by_ = {q["id"]: q for q in P}
    # the landing it rests on must be NAMED by the acceptance (CC 4.5.13: "An acceptance that rests on that landing MUST name it. One that
    # names no landing stands by the early close alone"): a landing that is only reached through another row is not named
    # (MUTATION landing_any_in_past: any closing landing in its causal past)
    named_ = lambda L: "landing_any_in_past" in MUT or L["id"] in r.get("names", ())
    if not (_early_in_past(v) or [L for L in closing_landings(P, past, by_, r["of"], None, v["roster"], _window_secs(), r["obj"]) if named_(L)]):
        return False
    order = RUNOFF(v["folded"], sorted(v["cands"] - v["declined"]), 1, declared=False)
    return me in order and (r["signer"] == me or "seating_any_signer" in MUT)


def _acceptances_of(rows, E):
    return [q for q in rows if is_election(q) and q.get("of") == E and q.get("to")]


def passed_over(rows, past, by, E, view, obj):
    """The candidates a held landing of their grace passes over: a held landing that closes the candidate's grace
    (closing_landings), and no acceptance of the candidate that is concurrent with it or before it: an acceptance
    concurrent with that landing is counted with it, one that has the landing in its past counts for nothing (CC 4.5.13,
    "The clock of a window"). MUTATION grace_clock_read: a candidate silent when the node holds the ballot window's
    landing is passed over, whatever landing is held (a node's own clock)."""
    out = set()
    secs = grace_secs(by, obj)
    for c in view["electorate"]:
        Ls = closing_landings(rows, past, by, E, c, view["roster"], secs, obj)
        if "grace_clock_read" in MUT:
            if closing_landings(rows, past, by, E, None, view["roster"], BALLOT_WINDOW_SECS, obj) \
                    and not _acceptances_of(rows, E): out.add(c)
            continue
        if not Ls: continue
        accs = [q for q in _acceptances_of(rows, E) if q["to"][0] == c]
        if "concurrent_landing_passes" in MUT: out.add(c); continue
        if any(all(past(L["id"], x["id"]) for x in accs) for L in Ls): out.add(c)
    return frozenset(out)


def _valid_acceptance(a, rows, past):
    """Acceptance a, concluded, is VALID over the rows held (CC 4.5.13 "One result on every node"): its view holds over its
    own past; the node holds the landing that closes the ballot window; the count over exactly its set yields its signer once
    the candidates who declined (in the set) and those a held landing passed over are struck; no decline of its signer is
    concurrent with it (that seats nobody; a decline that has it in its past concludes nothing); no landing of its signer's
    own grace is in its past. No age row and no guardian's binding is read (CC 4.5.13)."""
    by = {q["id"]: q for q in rows}
    obj, E = a["obj"], a["of"]
    v = acceptance_view(a, [q for q in rows if past(q["id"], a["id"])], past)
    if v is None: return False
    me = a["to"][0]
    Pa = [q for q in rows if past(q["id"], a["id"])]
    landed = bool([L for L in closing_landings(Pa, past, {q["id"]: q for q in Pa}, E, None, v["roster"], _window_secs(), obj)
                   if "landing_any_in_past" in MUT or L["id"] in a.get("names", ())])      # the landing it names
    early = _early_in_past(v)
    if early and "early_reader_unread" not in MUT:
        # the electorate for the early close is also read from the newest heads among the rows the reader holds: a person of
        # that roster the acceptance's head leaves out must have a counted ballot in its set too (else its landing is needed)
        rn = _np(taken(rows, "early"))            # the changes the room's roster takes (`taken`), as the answer reads them
        chg = [q for q in rn if change(q, obj, by)]
        hs = tuple(sorted(q["id"] for q in chg if not any(past(q["id"], x["id"]) for x in chg if x is not q))) or (obj,)
        mem = members_at(rn, past, obj, hs, "member") - members_at(rn, past, obj, hs, AGENT)
        seen = {p for p, _ in v["folded"]}
        extra = as_persons(mem, rn, obj) - v["roster"]
        early = extra <= seen
    if "close_unread" not in MUT and not landed and not early: return False                            # R19
    gone = passed_over(rows, past, by, E, v, obj)
    if "grace_in_past_unread" not in MUT and any(
            past(L["id"], a["id"]) for L in closing_landings(rows, past, by, E, me, v["roster"], grace_secs(by, obj), obj)):
        return False                                                                                  # R20: it counts for nothing
    struck = v["declined"] | (frozenset() if "pass_over_unread" in MUT else gone)
    if "decline_order" in MUT:        # MUTATION: the first of the runoff order that is not struck, not a recount
        order = RUNOFF(v["folded"], sorted(v["cands"]), 1, declared=False)
        won = next((c for c in order if c not in struck), None)
    else:
        won = RANKED(v["folded"], sorted(v["cands"] - struck), 1, declared=False)[0]
    if won != me or me in struck: return False                                                        # R11, R22
    if "late_decline_unseats" in MUT:        # MUTATION: a decline that has the acceptance in its past unseats it
        for d in rows:
            if d["kind"] == "decline" and d.get("of") == E and past(a["id"], d["id"]) and \
                    person_for(d["signer"], v["roster"], _np(rows), by, obj, room=obj, near=own_past(rows, past, d), named=d.get("author")) == me: return False
    if "concurrent_decline_unread" not in MUT:
        for d in rows:
            if d["kind"] != "decline" or d.get("of") != E or past(a["id"], d["id"]): continue
            if person_for(d["signer"], v["roster"], _np(rows), by, obj, room=obj, near=own_past(rows, past, d), named=d.get("author")) == me and not past(d["id"], a["id"]): return False
    return True


def election_standing(rows, past, void=frozenset()):
    """The ids of the acceptances among rows (a causally closed set of concluded rows) that STAND: of the valid acceptances
    of one election the one counted over the larger set (a larger set being a count); two different sets of equal size
    stand for nobody, until an acceptance over their union is held (CC 4.5.13). `void`: rows behind the reader's line."""
    accs = [q for q in rows if is_election(q) and q["id"] not in void]
    if not accs: return frozenset()
    rs = [q for q in rows if q["id"] not in void] if void else rows
    def f():
        groups = {}
        for a in accs:
            if _valid_acceptance(a, rs, past): groups.setdefault((a.get("obj"), a.get("of")), []).append(a)
        out = set()
        for xs in groups.values():
            if "larger_set_unread" in MUT:                       # MUTATION: every valid acceptance stands
                out |= {x["id"] for x in xs}; continue
            top = max(len(set(x["set"])) for x in xs)
            best = [x for x in xs if len(set(x["set"])) == top]
            if len({frozenset(x["set"]) for x in best}) == 1 or "tie_picks" in MUT:
                out |= {x["id"] for x in best}
        return frozenset(out)
    return _pm("stand", rs, f, (tuple(sorted(void)),))


def election_beaten(rows, past, void=frozenset()):
    """The acceptances among rows (a causally closed set of concluded rows) that do not stand, for Seats: a void one (behind
    the reader's line) never does."""
    accs = [q["id"] for q in rows if is_election(q)]
    if not accs: return frozenset()
    if "stand_void_unread" in MUT: void = frozenset()       # MUTATION: a seating behind the reader's line takes part in the choice of the set
    stand = election_standing(rows, past, void)
    return frozenset(i for i in accs if i not in stand)


def election_now(S, obj):
    """THE ELECTION AS IT STANDS over the concluded rows held, for a member's node: who has won so far, what is still missing, and exactly what the
    winner's acceptance must name (0.16.2). ("none", why) where there is no election to read: `no_community`, `not_locked`; else ("open", d):
      id          the election's id (election_id)
      head        the newest counted changes over the room: the acceptance's `refs.head`
      set         exactly the rows it counts (election_rows' expected): its `ack`
      cites       the other rows it names so that its own past reads as this one: the seating rows (with a conferral, its acceptance; for a room
                  never seated the founding record), the ends of the duty seats that are not in the set, and a landing of the grace of each
                  candidate passed over (so a node that holds the acceptance strikes them too)
      electorate, voted (the persons with one ballot that counts), declined, floor
      winner      whom the count over `set` elects, the declined and the passed over struck; None: nobody yet. PROVISIONAL until a landing or
                  `early`: one more ballot may change it
      landings    those that close the ballot window: the acceptance names one, unless `early` (a counted ballot of every person)
      windows     the held rows of this election: [(held row, its candidate or None, its closing landings)]
      passed      the candidates a landing of their grace passes over
    It is read alike for every reader (CC 4.5.13 "One result on every node"). MUTATIONS now_ends_unnamed, now_accepts_unnamed, now_ends_in_set,
    now_passed_unread, now_passed_unnamed, now_floor_unread."""
    with _alike():
        P = taken(list(S.Cs), "now")            # the changes the room's roster takes for every reader (`taken`): the one set
        by = {q["id"]: q for q in P}
        past = lambda a, b: a in S.anc.get(b, ())
        if kind_of(by, obj) != "community": return "none", "no_community"
        if not no_duty_holder(P, obj, by): return "none", "not_locked"
        E = election_id(P, past, obj)
        acts = [q for q in P if q["id"] == obj or change(q, obj, by)]
        heads = tuple(sorted(q["id"] for q in acts if not any(past(q["id"], y["id"]) for y in acts)))
        b_ = election_rows(P, past, obj, E, heads)
        have = b_["expected"] | (frozenset(_seat_end_rows(P, past, obj, by)) if "now_ends_in_set" in MUT else frozenset())
        electorate, folded, declined = election_folded(b_, have, P, past, obj, E)
        floor = min(ELECTION_FLOOR, len(electorate))
        view = {"electorate": electorate, "roster": b_["roster"], "folded": folded}
        passed = frozenset() if "now_passed_unread" in MUT else passed_over(P, past, by, E, view, obj)
        cands = electorate - declined - passed
        met_ = bool(electorate) and (len(folded) >= max(floor, 1) or "now_floor_unread" in MUT)
        winner = RANKED(folded, sorted(cands), 1, declared=False)[0] if met_ and cands else None
        seats = set(E[2]) or {obj}
        if "now_accepts_unnamed" not in MUT:
            seats |= {a["id"] for a in P if a["kind"] == "accept" and a.get("of") in E[2] and a["signer"] in by[a["of"]].get("to", ())}
        ends = set() if "now_ends_unnamed" in MUT else set(_seat_end_rows(P, past, obj, by))
        lands = [(H["id"], H.get("cand"), tuple(sorted(L["id"] for L in closing_landings(
            [x for x in P if x["kind"] != "ewin" or x["id"] == H["id"]], past, by, E, H.get("cand"), b_["roster"],
            _window_secs() if H.get("cand") is None else grace_secs(by, obj), obj)))) for H in P if H["kind"] == "ewin" and H.get("eid") == E
            and person_for(H["signer"], b_["roster"], b_["Pn"], by, obj, room=obj, near=own_past(P, past, H), named=H.get("author")) is not None]
        # the landing that passes a candidate over: named, so that a node that holds the acceptance strikes them too
        over_ = set() if "now_passed_unnamed" in MUT else {ls[0] for _, c, ls in lands if c in passed and ls}
        return "open", {"id": E, "head": heads, "set": tuple(sorted(have)), "cites": tuple(sorted((seats | ends | over_) - have - set(heads))),
                        "electorate": electorate, "voted": frozenset(k for k, _ in folded), "declined": frozenset(declined), "floor": floor, "winner": winner,
                        "landings": tuple(sorted(l for _, c, ls in lands if c is None for l in ls)),
                        "early": LAW_EARLY[-1] == "on" and bool(electorate) and len(folded) == len(electorate),
                        "windows": tuple(sorted(lands, key=lambda x: x[0])), "passed": passed}


def _seat_end_rows(P, past, obj, by):
    """The rows of P that end a duty seat over room obj, or a stay it rests on, or leave its holder no key: what a row must have in its past to
    read the room as locked. Read wide (a row that ends nothing by itself does no harm in a past)."""
    g = by[obj]
    held = {k for _, k, _ in id_seats(g)}
    rows = {obj}
    for q in P:
        if q["kind"] == "offer" and q.get("obj") == obj and q["id"] != obj:
            rows.add(q["id"])
            if is_election(q) or (q.get("scope") is not None and is_duty(q["scope"], declared(by, obj))): held |= set(q.get("to", ()))
    rows |= {a["id"] for a in P if a["kind"] == "accept" and a.get("of") in rows}
    keys = set().union(*[keys_named_for(P, k) | ({rep_of(_np(P), k)} - {None}) for k in held]) if held else set()
    keys |= set().union(*[keys_named_for(P, k) for k in list(keys)]) if keys else set()
    out = []
    for q in P:
        if q["kind"] == "withdraw" and q["signer"] in keys and (q.get("target") in rows or (resigns(q) and q.get("obj") == obj)): out.append(q["id"])
        elif q["kind"] == "unseat" and q.get("obj") == obj: out.append(q["id"])
        elif q["kind"] == "unseat" and set(q.get("to", ())) & keys: out.append(q["id"])
        elif q["kind"] == "revoke" and q.get("key", q["signer"]) in keys: out.append(q["id"])
        elif q["kind"] == "rec" and q.get("succ_of") in keys: out.append(q["id"])
        elif is_seat_end_landing(q, by) and (by.get(by[q["held"]]["seat"]) or {}).get("obj") == obj and "seat_end_unnamed" not in MUT: out.append(q["id"])     # the landing of a stated end (CC 4.5.13)
    return out


def election_row(q, E, electorate, by, rows, past, obj):
    """q is a resignation row of election E's room: a member's own end of its stay (stay_ends over obj) by a key of one of
    `electorate` (persons), from any live device (CC 4.5.13: the set covers "every ballot, withdrawal, decline and
    resignation row of the election")."""
    if q is None or q["kind"] != "withdraw": return False
    ends = stay_ends([q], by, lambda x, w: x["id"] in by and past(x["id"], w["id"]), held=None if "election_held_unread" in MUT else rows)
    return any(g == obj and k in electorate for _, k, g in ends)       # the key the end is of (signs_as: its person's, from any device)


# ---- derived: the live seats ---------------------------------------------------------------------------
OWNER_BINDING_FAMILY = "ownership:{relation}:{target_kind}:{version}"


def owner_binding(family):
    """The one recogniser of an owner binding on the wire (CC 3.2, "Who owns a key"), BY ITS FAMILY ALONE (the
    Constitution's ruling for 0.5.1): a row whose header family resolves (audience.family_of) to the ownership family.
    One row, two statements: the owned key's (the presented signer, its iss the row's sub) and the owner's (the
    second consent). The payload table requires delegation_purpose "owner_binding" on that family and the store's
    door enforces it, so there is no second test: a self:delegates_to row with that purpose is no binding. Seats reads
    no family: a store's seat-row adapter presents each row this accepts as an offer of scope `owner` over the owned
    key, which Seats.owner, nodes_of and standing.py read. The crate's twin is seat::owner_binding."""
    import audience as AU
    return AU.family_of(family) == OWNER_BINDING_FAMILY


def ender_parts(S, RE0=frozenset(), by_arrival=False):
    """The readings of withdrawals that Seats and the window recount share: the concluded withdrawals, the stays a resignation
    ends, who is a duty seat, and `off_ended(o, k, sc, ok)`: whether a withdrawal (one that `ok` admits) ends the seat of key k
    that offer o gives, by scope sc. The one function that reads whose withdrawal ends an offer: a count's signer, a cosigner or
    a key with no standing ends nothing, and who is presented as signer changes no answer."""
    Cs = S.Cs
    wd = [w for w in K.sel(Cs, kind="withdraw") if w["id"] not in RE0]
    pos = {r["id"]: i for i, r in enumerate(S.rows)}
    rs = {w["id"]: {o["id"] for o in resigned_stays(w, S.by, lambda a, b: a in S.anc.get(b, ()))}
          for w in wd if resigns(w)}                                    # a resignation names no target: the stays it ends
    ended = lambda row: any(w["target"] == row["id"] or row["id"] in rs.get(w["id"], ()) for w in wd)   # the concluded layer checked who signed it
    # a holder's withdrawal ends its own seat; the conferrer's (a signer who is not seated by the row) ends the offer
    # MUTATION by_arrival: a withdrawal held after the offer's acceptance comes too late (first held wins)
    late = lambda w, o: by_arrival and any(pos[a["id"]] < pos[w["id"]] for a in K.sel(Cs, kind="accept", of=o["id"]))
    # the conferrer of a counted offer is the count: the lone withdrawal of the key that signed the row ends nothing
    # a duty seat over a community: duty holders are equals (CC 4.5.4 (iii)), so the key that conferred it does not end it
    # alone; it ends by its holder's withdrawal or a count (duty_withdraw, or the members' recall)
    eq = lambda o: duty_seat(S.by, o) and "duty_ranked" not in MUT
    # a withdrawal that names a scope ends that one seat of the row it withdraws (a founding holder lays down a duty)
    # the election (C4): seatings over equal sets of one election are one seat, so the holder's withdrawal of any
    # of them ends it (MUTATION twin_withdrawal_unread)
    past_ = lambda a, b: a in S.anc.get(b, ())
    # the keys a row's signer signs as, read in the row's own past (a person's acceptance or withdrawal of its own seat
    # is its person's, from any live device: signs_as)
    _signs = {}
    def signs(row):
        if row["id"] not in _signs:
            _signs[row["id"]] = signs_as(S.by, lambda x, y: bool(S.C.get(x["id"])) and x["id"] in S.anc.get(y["id"], ()), row, S.Cs)
        return _signs[row["id"]]
    # the keys whose seats in the room a withdrawal ends: the leaver's own, never the seat of somebody else that names the key it is signed with (leavers)
    _leaves = {}
    def leaves(w):
        if w["id"] not in _leaves:
            _leaves[w["id"]] = leavers(S.by, lambda x, y: bool(S.C.get(x["id"])) and x["id"] in S.anc.get(y["id"], ()), w, S.Cs)[0]
        return _leaves[w["id"]]
    twins = {}
    if any(is_election(o) for o in Cs) and "twin_withdrawal_unread" not in MUT:
        el = [o for o in Cs if is_election(o)]
        key = {o["id"]: (o.get("obj"), o.get("of"), frozenset(o.get("set", ()))) for o in el}
        for o in el: twins[o["id"]] = {x["id"] for x in el if key[x["id"]] == key[o["id"]]}
    tgt = lambda w, o: w["target"] == o["id"] or o["id"] in rs.get(w["id"], ()) or own_record_seat(S.by, w, o) or (
        w["target"] in twins.get(o["id"], ()) and bool(signs(w) & set(o["to"])))
    # a seat the duty holders of a community place (lone or counted) is not ended by its conferrer's withdrawal after the
    # acceptance: duty holders are equals (CC 4.5.4 (iv); CC 2.7.5 "any bound voice ends the relation alone"; the
    # Constitution's ruling 1). A placer that is one key and no body (a delegation, owner-binding, or grant by the object's
    # own key; the object is no community's duty room, so `eq` is false) is ended by its conferrer's withdrawal from its
    # head on (ruling 4). MUTATION duty_ranked: no exemption for a duty seat.
    # an owner-binding is ended only by a voice of it (binding_voice): a cosigner presented beside its voices ends nothing
    # (MUTATION act_link_unwired: the device's link read in the withdrawal's own past alone)
    voice_ = lambda o, w: not is_binding(o) or (binding_voice(o, w, [x for x in Cs if x["id"] in S.anc[w["id"]]]) if "act_link_unwired" in MUT
                                                else binding_voice(o, w, list(Cs), lambda a, b: a in S.anc.get(b, ())))
    off_ended = lambda o, k, sc, ok=None: any((ok is None or ok(w)) and tgt(w, o) and not roster_seat_offer(S.by, o, w["signer"]) and voice_(o, w) and (k in leaves(w)
                                                             or ("counted_voice_withdraws" in MUT and o["conf"] == "group" and bool(signs(w) & signers(o)) and duty_seat(S.by, o))       # MUTATION: a member's later row lowers a met count
                                                             or (not signs(w) & set(o["to"]) and o["conf"] != "group"
                                                             and not eq(o) and (not founds_itself(o) or "founding_unlisted_withdraws" in MUT)))
                                     and (w.get("scope") in (None, sc) or "scope_unread" in MUT) and not late(w, o) for w in wd)
    return wd, pos, rs, ended, late, eq, past_, twins, tgt, voice_, off_ended, signs


ANY_ROOM = object()      # the owner question of no room (OWNERS.md rule 1/3)

class Seats:
    def __init__(self, S, holds=HOLDS, confers=CONFERS, depth=DEPTH, by_arrival=False, own=None, checkpoint=False, drop=None,
                 roster=True, pairs=True, gate=None):
        """`gate`: the concluded set the person-registration gate of the owner reading is read from (T1 clarification,
        2026-12-04; owner_at_rows passes the whole set a reader holds); None reads it over S. `roster`: a reader's roster (the public reading): S'' is read over the rows it holds, as if a row had them all
        in its past, and a change void there neither adds nor removes members (the second review of 58b). The readings
        of a line inside the kernel (one tip, a head's past) pass False."""
        # every founding record of one key is the ONE genesis head of its roster (one_head_state): a roster reading, the rows
        # stay as admitted
        self.hm = head_map(S.Cs) if "one_head_unread" not in MUT else {}
        self.S0 = S                         # the rows as held, every first record of a key among them (roster_change asks by their ids)
        if self.hm: S = one_head_state(S, self.hm)
        # the reader's roster is read over the rows as they conclude FOR THIS READER (reader_state)
        # and over the concurrent founders' amendments it holds (C2)
        if roster and (getattr(S, "_reader", None) != own or (pairs and not getattr(S, "_paired", False))) and (
                own is not None or (pairs and "wait_reader_unread" not in MUT and held_pairs(S))):
            S = reader_state(S, own)
        self.S, self.holds, self.confers, self.own = S, holds, confers, own
        self.gate = gate
        # the reader's line is read before the cut: a counted act void for this reader cuts nothing for it (CC 2.7.8).
        # L: the acts behind the reader's line and those built on them, every row taken as counting; then the cut
        # without them, and the acts built on one the cut voids (MUTATION cut_before_line: the cut reads them too)
        # an election's seating sits on the line by the heads it names, as any roster change (the ruling of
        # 2026-11-26: no special placement)
        # (MUTATION line_after_cut: the first pass reads the cut, not every row as counting)
        first = CUT.Cut(S) if "line_after_cut" in MUT else CP.EVERY
        L = CP.void(S, first, own, checkpoint) if own is not None and "cut_before_line" not in MUT else frozenset()
        # the roster's own S'' void: the changes self-forked over the rows held cut nothing and seat nothing (MUTATION
        # void_cuts_in_roster: they do)
        if roster and "void_cuts_in_roster" not in MUT:
            L = L | roster_void(S)
        # the changes that name a void one as a head and are rescued count, without it (the head rules)
        RV, RR = (roster_void(S), roster_rescued(S)) if roster and "void_cuts_in_roster" not in MUT else (frozenset(), frozenset())
        self.cut = C = CUT.Cut(S, without=L)
        Cs = S.Cs
        # one view of a seat end (r104): a lay-down behind the reader's line ends no seat in its roster, as it is no
        # vacancy for its elections; the holder keeps the seat for it and lays it down again at its line. (The switch that
        # let the roster take it while the election does not is taken out, #220: see reader_ends)
        RE0 = reader_ends(S, own) if roster and own is not None else frozenset()
        wd, pos, rs, ended, late, eq, past_, twins, tgt, voice_, off_ended, signs = ender_parts(S, RE0, by_arrival)
        # (MUTATION line_void_unlisted: the acts of the first pass not listed as void)
        self.stale = V = (frozenset() if "line_void_unlisted" in MUT else L) | CP.void(S, C, own, checkpoint, rescued=RR, void_heads=RV)     # counted acts built on one that does not count (unless rescued), or behind the reader's line
        V0 = V
        self.open_requests = frozenset()        # the counted changes of a list whose count is not met here (below)
        self.single = frozenset()               # the counted rows that a single act's end does not reach (single_acts_void), in `stale` too
        self.contested = frozenset()
        if "contested_unread" not in MUT:      # two concurrent widenings spending one acceptance seat nobody
            self.contested = contested_pairs(S, lambda m: m["id"] in V0 or not C.counts(m))
            V = self.stale = V | frozenset(x for pr in self.contested for x in pr)
        if "merge_revives" in MUT:      # MUTATION: a roster merge revives the voided rows in its past
            V = self.stale = frozenset(v for v in V if not any(is_merge(m) and v in S.anc[m["id"]] for m in S.Cs))
        # the election's acceptances that do not stand (election_standing): read over the concluded rows, as the fold at tips is
        _RENDS.append(reader_ends(S, own) if roster else frozenset())     # the seat ends behind the reader's line
        try:
            self.beaten = beaten = election_beaten(Cs, past_, V) if any(is_election(o) for o in Cs) else frozenset()
        finally:
            _RENDS.pop()
        # a self roster's counted change stands at this reading only where its count is met over the rows of the reading,
        # the answers among them (quorum_standing, CC 3.3.6.4: "a strict majority of the roster approving gives landed at
        # once"); one that does not seats nothing and cuts nothing, and a row built on it is void with it
        # (MUTATION answers_unread: the count read over the proposal's own past alone, as before 0.6.12)
        if "answers_unread" not in MUT:
            pend = frozenset(q["id"] for q in Cs if self_roster_change(q) and q["id"] not in V
                             and quorum_standing(Cs, lambda i: S.anc[i], q) != "landed")
            # the removals that together would leave a device list with nobody conclude nothing here too (D9b)
            pend |= frozenset(q["id"] for q in Cs if q["id"] in group_void(S) and q["id"] not in V and q["kind"] == "unseat")
            # a request that is open here is void for this reading, but the landing that carries it is a change (roster_change)
            self.open_requests = pend - group_void(S)
            if pend:
                self.stale = V = V | pend | open_window_void(S, Cs, pend, V)
        # a change whose head is a landing that no longer stands is counted over the list as that head reads, like any other (CC
        # 3.3.6.4; MUTATION undone_head_voids: it is out of force with its head)
        if "landing_head_unread" not in MUT:
            dead = dead_landing_heads(S, Cs, V) if "undone_head_voids" in MUT else fallen_counts(S, Cs, V)
            if dead:
                self.stale = V = V | named_on(S, Cs, dead)
        # a count met by one person's key alone, and an end of that key that does not reach it, is no act: no authority, and what is built on it counts
        # while it does (single_acts_void; CC 2.6.1.7, the Constitution session's answers of 2027-01-01 on issue #226). MUTATION single_built_unread: the
        # rows built on it count
        single = single_acts_void(S, Cs, C, V, own) if roster or not SINGLE_GATE[0] else frozenset()
        if single:
            self.single = single
            self.stale = V = V | single | (frozenset() if "single_built_unread" in MUT else frozenset(x["id"] for x in Cs if S.anc[x["id"]] & single))
        unseats = [u for u in K.sel(Cs, kind="unseat") if C.counts(u) and u["id"] not in V]

        def decided(u):
            """A one-seat affiliation's removal is a proposal: in force only where a countersign naming it counts for
            the reader, and no withdrawal of it by the acting seat that does not have that countersign in its past is
            held (the seat's withdrawal clears the proposal; MUTATION countersign_unread: no countersign asked)."""
            if "countersign_unread" in MUT: return True
            Pu = [q for q in Cs if q["id"] in S.anc[u["id"]]]
            if not needs_countersign(u, Pu, past_): return True
            return decided_in(u, {q["id"]: q for q in Cs}, past_)
        unseats = [u for u in unseats if decided(u)]
        # every other undecided proposal of a one-officer affiliation (an officer's appointment, a license seat, a change
        # of its record, a dissolution) is void for this reading as a row behind the line is: it seats, cuts and
        # declares nothing until a countersign naming it counts here
        undecided = frozenset(q["id"] for q in Cs if q["kind"] == "offer" and C.counts(q) and q["id"] not in V
                              and not decided(q))
        self.stale = V = V | undecided
        # the re-count on growth (recount_on_growth; r81 B2 generalised): a conferral of an authority seat (no roster
        # seat, and no change of the record: that is the record's own reading) concurrent with growth of its body the
        # reader holds is re-counted over the grown body; one that fails seats nothing, and every row built on it is void
        # with it
        # The re-counts agree (attack-r's M3): read to a fixed point, each pass over the previous pass's result (a
        # conferral that failed is no growth, and what rests on it is void, for the next), until no seat changes
        # (MUTATION recount_one_pass: one pass, each read over the rows as concluded)
        cand = [q for q in Cs if C.counts(q) and q["id"] not in V and q["kind"] == "offer"
                and body_change(q, q.get("obj")) and q.get("scope") not in ("member", AGENT, "record")] \
            if "lone_regrowth_unread" not in MUT else []
        built = lambda f: frozenset(x["id"] for x in Cs if S.anc[x["id"]] & f)
        # (inflationary: a conferral that failed stays failed, and the others are read again over that result, so
        # the passes cannot oscillate; each pass only adds)
        regrown = frozenset()
        for _ in range(len(cand) + 1):
            Vn = V | regrown | built(regrown)
            nxt = regrown | frozenset(q["id"] for q in cand if q["id"] not in Vn
                                      and not recount_on_growth(S, q, None, Vn - {q["id"]}))
            if nxt == regrown or "recount_one_pass" in MUT:
                regrown = nxt
                break
            regrown = nxt
        if regrown:
            self.stale = V = V | regrown | frozenset(q["id"] for q in Cs if S.anc[q["id"]] & regrown)
        # a moderator's lone removal is an act under its `moderate` standing, in force only while the end rule says so
        # (out_of_force). `drop`: the lone removals already judged out of force over the whole set, for a reading of
        # one line of it (the tips, the fold) or of the set with every removal taken as made (`frozenset()`)
        if drop is None:
            drop = out_of_force(S, unseats, holds, confers, depth, own, checkpoint) if "end_unread" not in MUT else frozenset()
        unseats = [u for u in unseats if u["id"] not in drop]
        # CC 2.7.7 rule 5: counted removals that remove each other's voices concurrently are contested, and neither is
        # in force (a voice concurrent with its own removal is no voice). Judged over the whole set, and carried with
        # the lone removals out of force into a reading of one line of it (the tips, the fold)
        # a dissolution is a cut over every seat of its group, so it is contested as a removal is (the ruling on FA6;
        # MUTATION dissolve_uncontested: a dissolution is read apart from rule 5)
        dis = [q for q in Cs if is_dissolve(q) and C.counts(q) and q["id"] not in V and q["id"] not in drop] \
            if "dissolve_uncontested" not in MUT else []
        # every other counted act over the group's voices too (the ruling on the superseded version, (b)): an offer
        # counted by voices, not an election's acceptance (its count is its set's: election_count) and not a lift (its voices are the
        # objections it names, counted over the persons at both heads)
        acts = [o for o in Cs if o["kind"] == "offer" and o.get("conf") == "group" and C.counts(o) and o["id"] not in V
                and o["id"] not in drop and o["id"] not in beaten and not is_election(o) and not reseats(o, S.by)
                and not is_dissolve(o)]                       # (a dissolution is read as a cut, above)
        contested = contested_out(S, unseats + dis, acts)
        unseats = [u for u in unseats if u["id"] not in contested]
        self.dropped = drop | contested
        # a self roster's lone-path eviction that LANDED (its `landed` landing concluded: the window's outcome, as every
        # window) ends the target's seat as a counted eviction does: one ends reading (MUTATION landed_eviction_unread)
        if "landed_eviction_unread" not in MUT:
            unseats = unseats + landed_evictions(S, Cs, V)

        left = stay_ends(wd, S.by, lambda a, w: bool(S.C.get(a["id"])) and a["id"] in S.anc[w["id"]], holds, S.Cs)   # the holders' own ends of a stay as a member
        gone = {(k, g) for _, k, g in left}
        # the ends this roster TAKES, (key, row, object): its counted removals from a roster seat that count, are not
        # void for the reader, not out of force and not contested, and the holders' own ends of a stay. The one reading
        # of a departure: the election's close reads it (departures), so the election and the roster cannot disagree
        self.ended = [(k, u, u["obj"]) for u in unseats if u.get("scope") in ROSTER_SEATS for k in u["to"]] + \
            [(k, w, g) for w, k, g in left]

        by_machine = {w["id"]: leavers(S.by, lambda a, b: bool(S.C.get(a["id"])) and a["id"] in S.anc.get(b["id"], ()), w, S.Cs)[1] for w in wd if resigns(w)}

        def same_class(w, o, sc, k):
            """End w (a key's own end of its stay) ends o's seat sc of key k: the two seats are the same presence (seat_class)."""
            if resigns(w):       # a person's leaving ends every member's seat of theirs, a machine's its machine's seats (leavers)
                return seat_class(o, sc, holds) in ("member", "agent") and ("leaving_both_kinds" in MUT or "resign_by_key" in MUT
                    or machine_place(S.by, lambda a, b: a in S.anc.get(b, ()), dict(o, scope=sc), k) == by_machine[w["id"]])
            t = S.by.get(w.get("target"))
            t = S.by.get(t["of"]) if t is not None and t["kind"] == "accept" and t.get("of") is not None else t
            es = end_scope(S.by, w)
            return es is not None and seat_class(t or o, es, holds) == seat_class(o, sc, holds) is not None

        def resigned(o, k, sc):
            """A seat whose offer is in the past of its holder's own end of its stay is ended by it: a duty seat (the end
            of the stay as a member ends it), and every seat of the key in the roster scope the end ends, whatever row
            seated it (an end is of the key's stay in that scope, not of a row; as a counted removal's cut reaches
            every offer on the slot in its past)."""
            duty = duty_held(S.by, o, sc) and not ("duty_revives" in MUT or "resign_keeps_duty" in MUT)
            stay = "stay_one_row" not in MUT                  # MUTATION stay_one_row: a resignation ends the row it names only
            if not duty and not stay: return False
            return any((k2 == k or ("resigned_any_key" in MUT and not duty)) and g == o["obj"]
                       and ((pos[o["id"]] < pos[w["id"]]) if by_arrival else (o["id"] in S.anc[w["id"]]))
                       and (duty or same_class(w, o, sc, k)) for w, k2, g in left)

        def unseated(o, k, sc):
            for u in unseats:
                # a removal from the roster ends the removed member's duty seats too, "since a non-member holds no duty" (CC 4.5.4)
                held = ("seat", k, sc, o["obj"]) in u["cuts"] or (
                    "member_cut_only" not in MUT and (is_duty(sc) or duty_seat(S.by, o) or founding_duty(o, sc)
                                                       or family_role_seat(S.by, o, sc))
                    and any(("seat", k, r, o["obj"]) in u["cuts"] and holds_roster(S, u, k, o["obj"], r) for r in ROSTER_SEATS))
                if not held: continue
                # MUTATION duty_revives: a removal from the roster ends no duty seat by its past, so the next admission seats the old offer
                if "duty_revives" in MUT and ("seat", k, sc, o["obj"]) not in u["cuts"] and duty_held(S.by, o, sc): continue
                # MUTATION by_arrival: an unseat ends the offers that were held before it, by list position
                if (pos[o["id"]] < pos[u["id"]]) if by_arrival else (o["id"] in S.anc[u["id"]]): return True
            return False

        def whose(row, k):
            """Whose the seat is that key k takes by its yes on `row`, its acceptance or the offer it cosigned: as the base of a count reads a seat, by the
            lists of keys, over the row's own past (and no link held beside it: this is part of a seat build)."""
            if given(row) is not None and k == row["signer"]: return given(row)[3]
            return seat_is_of([x for x in S.Cs if x is not row and x["id"] in S.anc[row["id"]]], k)

        def own_void(row, o, k):
            """A key's own row on a roster seat that is concurrent with its own end of its stay there (neither in the
            other's past) is no voice: its signature on the offer or its acceptance of it (CIRISConstitution#224, ruled:
            the rule a removed key's concurrent rows have, read for the key's own end). Rows of other keys are untouched."""
            if "own_end_unread" in MUT or seat_class(o, o["scope"], holds) is None: return False   # MUTATION: the key's own end voids nothing
            # a consent that does not have the end in its past: concurrent with it, or before it (a standing acceptance
            # given earlier is a consent like any other; F4). MUTATION earlier_consent_kept: only a concurrent one is void
            before = lambda w: "earlier_consent_kept" not in MUT and row["id"] in S.anc[w["id"]]
            # (whose seat it is: the key's, and the person's whose list names the key. So a person who leaves under one device takes back the yes another of
            # their devices gives beside that. MUTATION own_void_by_key: the seat's own key alone)
            ks = {k} if "own_void_by_key" in MUT or not left else {k, whose(row, k)}
            return any((k2 in ks or "own_void_any_key" in MUT) and g == o["obj"] and ("own_end_any_seat" in MUT or same_class(w, o, o["scope"], k))
                       and (S.concurrent(w["id"], row["id"]) or before(w)) for w, k2, g in left)

        def offer_withdrawn_before(a, o):
            """CC 2.4.1.1: a withdrawal "retires its target as a cut does ... An act under the target that the withdrawal has
            among its ancestors stands. One that has the withdrawal in its own past does not count." An acceptance with a
            conferrer's withdrawal of its offer in its own past does not count, though a group or duty offer is no longer
            ended by that withdrawal (`off_ended`). Accept-then-withdraw is unchanged (a count once met is final, CC 2.7.5;
            CC 4.5.4 (iv)): the acceptance counted where it was made. A lone conferrer's withdrawal CONCURRENT with the
            acceptance (derived by the Constitution, fail-closed): at the withdrawal's head the accepter is no holder, so the
            withdrawal is the conferrer's own, and no seat stands from the join on. MUTATIONS accept_after_withdraw_counts
            (the acceptance counts); concurrent_withdraw_unread (a concurrent lone withdrawal ends nothing)."""
            if "accept_after_withdraw_counts" in MUT: return False
            lone = len(signers(o)) == 1 and "concurrent_withdraw_unread" not in MUT
            if "withdraw_before_any_signer" in MUT:
                return any((w["target"] == o["id"] or o["id"] in rs.get(w["id"], ()))
                           and (w["signer"] in signers(o) if "offer_withdrawn_by_key" in MUT else bool(signs(w) & signers(o)))
                           and (w["id"] in S.anc[a["id"]] or (lone and S.concurrent(w["id"], a["id"]))) for w in wd)
            # the one reading of whose withdrawal ends an offer: `off_ended` (a count's signer, a cosigner, or a stranger ends nothing),
            # and before the acceptance the LONE conferrer's of a duty or counted offer too: the one voice that signed it beside
            # the invited keys (MUTATIONS lone_conferral_kept: it ends nothing; offer_withdrawn_by_key: its signing key alone)
            early = lambda w: w["id"] in S.anc[a["id"]] or (lone and S.concurrent(w["id"], a["id"]))
            by_ = (lambda w: {w["signer"]}) if "offer_withdrawn_by_key" in MUT else signs
            voices = signers(o) - set(o["to"])
            return off_ended(o, a["signer"], o["scope"], early) or (
                bool(voices) and "lone_conferral_kept" not in MUT and not is_binding(o)
                and any(early(w) and w["target"] == o["id"] and not roster_seat_offer(S.by, o, w["signer"]) and voices <= by_(w)
                        and w.get("scope") in (None, o["scope"]) for w in wd))

        def needs_adult(o, k):
            """The seat offer o gives key k is a PERSON's duty seat that an acceptance must state `adult` for (CC 4.5.4, "The holder's own statement"): a conferred or
            elected duty seat of a community, not a founding record (it states none), not a deputy's edge, and not a machine's (an agent's acceptance is its owner's,
            and no `adult` is asked of it: machine_place, the kernel's one reading of a key's kind). MUTATIONS duty_adult_unread (it is never asked),
            duty_adult_agent_asked (an agent is asked too), duty_adult_founding_asked (a founding record is asked too)."""
            if LAW_ADULT[-1] != "asked" or "duty_adult_unread" in MUT or o["kind"] != "offer" or is_merge(o) or o.get("conf") == "root": return False
            if founds_itself(o): return "duty_adult_founding_asked" in MUT and not machine_place(S.by, past_, o, k)      # a founding record is no acceptance and states none
            if not duty_held(S.by, o) or deputy_edge(o, S.by): return False
            return "duty_adult_agent_asked" in MUT or not machine_place(S.by, past_, o, k)

        def accepted(o, k, asked=True):
            # a roster merge restates seats each key already took by its own consent on a named tip
            if is_merge(o) and "merge_consent_asked" not in MUT: return True
            adult = asked and needs_adult(o, k)
            # a person's duty seat takes the acceptance ROW that states `adult`: the election's own acceptance states it on itself, and a second signature on a
            # conferral takes no seat (`duty_acceptance_adult_unstated`); the conferral stands meanwhile, and a later acceptance that states it seats the holder
            if adult and k in signers(o) and is_election(o): return (states_adult(o) or "duty_adult_election_unread" in MUT) and not own_void(o, o, k)
            # a root grant's seat stands on the owner's acceptance of the grant (the offer's signer, read by
            # root_seat_rule), not on the grantee's own: the grantee node consents by its owner's
            if (k in signers(o) and (not adult or "duty_adult_second_signature" in MUT)) or o.get("conf") == "root":
                # a room's founding record is a seat row of the key check (key_row_class): its signer's own revocation reads it by kind
                kvf = KEY_VIEW[-1] if "founding_key_view_unread" not in MUT else None
                if kvf is not None and k in signers(o) and founds_itself(o) and not kvf(o["id"], k): return False
                # the joiner's signature on the admission: a public room counts it only from an announced key (public_consent); where it
                # does not count, the joiner's acceptance is read below
                if not (k in signers(o) and joiner_asked(o) and "joiner_signature_unread" not in MUT and not public_consent(S.by, o["obj"], k)):
                    return not own_void(o, o, k)
            # a node's seat over an infrastructure community stands on the founders' count alone (a node has no agency):
            # by its scope and the object's kind; every other seat needs the seated key's own acceptance
            if o["scope"] == NODE and o.get("conf") == "group" and "node_consent_asked" not in MUT \
                    and kind_of(S.by, o["obj"]) == "infrastructure":
                return True
            if o.get("consent") == "one" and "consent_one_waives" in MUT: return o["conf"] != "seat"   # MUTATION
            for a in [x for x in Cs if x["kind"] == "accept" and ((x["signer"] == k) if "reply_by_key" in MUT else k in signs(x))]:
                paired = (a["of"] == o["id"]) or (a["of"] is None and a["id"] in o["names"] and a["scope"] == o["scope"]
                                                 and a["obj"] in (None, o["obj"]))
                # an acceptance ends by a withdrawal of it that its person signs, from any live device: a removed device's ends
                # nothing (R2; MUTATION acceptance_ended_by_any)
                over = ended(a) if "acceptance_ended_by_any" in MUT or "reply_by_key" in MUT else \
                    any(w["target"] == a["id"] and k in signs(w) for w in wd)
                if paired and not over and C.counts(a) and not own_void(a, o, k) and not offer_withdrawn_before(a, o) \
                        and not (adult and not states_adult(a) and "duty_adult_row_unread" not in MUT): return True
            return False

        # a roster merge states the roster outright: a member or duty seat placed in its past that it does not state is
        # ended by it (MUTATION merge_states_nothing: it adds and ends nothing)
        merges = [m for m in Cs if is_merge(m) and C.counts(m) and m["id"] not in V]

        def merged_out(o, k, sc):
            if "merge_states_nothing" in MUT: return False
            return any(m["id"] != o["id"] and o["id"] in S.anc[m["id"]] and merge_states(m, k, sc) is False for m in merges)

        # a concluded dissolution of a group ends every seat over it (it reads as the withdrawal of the group's record)
        gone = frozenset(q["obj"] for q in Cs if is_dissolve(q) and C.counts(q) and q["id"] not in self.dropped
                         and q["id"] not in V) \
            if "dissolve_leaves_seats" not in MUT else frozenset()
        def first_back(oid, obj, k):
            """D9: the first key of a person's list (the founding row's signer; a voice's list: its first key) is never added
            back once it was removed: an addition that has a standing removal of it in its past seats nothing (an addition
            beside the removal is read by D1, D7, D11). MUTATION first_key_readded: it seats."""
            first = first_key_of(S.by, obj)
            return k == first and any(k in u["to"] and u.get("obj") == obj and u["id"] in S.anc[oid] for u in unseats)

        # a root grant's seat is re-read at the reader: held only while its grant resolves in the reader's root view
        # now, whatever it concluded under (MUTATION root_seat_stored)
        # a node's key is seated in no room but an infrastructure community (CC 3.2 "Infrastructure does not vote", Trust
        # + serve: a node serves "without being a member of any room"): over any other room a seat of a node-typed key,
        # by the founding row or a later admission, is no seat (MUTATIONS node_founder_seated, node_admitted_seated).
        # Over an infrastructure community a node's listed key is seated in scope `node` by the founding row's persons'
        # signatures, its own signature none (CC 3.1.3.2 "A node at founding"; MUTATION founding_node_needs_sign)
        # THE KIND OF A SEAT (KEY_KIND.md 1, 4): asked of the row that gives the seat. A word of the key that is that row or is in its past, among
        # the rows read; a word that is held and is neither changes nothing in the seat
        # (read over the rows AS HELD, self.S0: this reading folds every first record of a key into one head, and a row that names one first
        # record has THAT record in its past and not another. Only a concluded row is a word.)
        S0 = self.S0
        words = {}
        for q in S0.Cs:
            w = word_of(q)
            if w is not None: words.setdefault(w[0], []).append((q["id"], w[1]))
        family = {}
        for rid_, h in self.hm.items(): family.setdefault(h, []).append(rid_)

        # (no end of a key is read: a word that concluded stays the key's word in every placing row that has it in its past, whatever the key
        # signs or ends later. Where a seat survives the key's own revocation, the revocation has the seating row in its past and with it the
        # word, so the two could not differ there; a founding record is read by the words in its own past in the same way)
        firsts = {}
        for q in S0.Cs:
            fk = first_record_key(q)
            if fk is not None: firsts.setdefault(fk, []).append(q["id"])

        def said_of(rid, k):
            """place_reading of row rid for key k: None where nothing says it. Asked only of a key that has a word, a first record or a held fact."""
            if "kind_from_held" in MUT: return frozenset().union(*(kinds for _, kinds in words.get(k, ()))) or None
            r0 = S0.by.get(rid)
            if r0 is None or not (k in words or k in firsts or r0.get("held_kinds")): return None
            anc = S0.anc.get(rid, ())
            return place_reading(r0, [q for q in S0.Cs if q["id"] in anc], k)

        def kat_row(rid, k): return said_of(rid, k) or frozenset()

        def kat(rid, k):
            # the first key of a list that has several first records (every one of them is the list's one head, head_map): its place on the
            # list is a machine's only where EVERY first record is its word or has it in its past. "Of several first records one without the
            # word is enough" for a person's list (KEY_KIND.md 5d). MUTATION head_record_types: the record with the least id alone
            if rid in family and "head_record_types" not in MUT:
                return frozenset.intersection(*(kat_row(x, k) for x in family[rid]))
            return kat_row(rid, k)
        self.kat, self.said_of = kat, said_of

        def node_barred(o, k, sc):
            # a roster of keys (kind self or voice) is no room: a node's or an agent's own roster seats its key (CC 3.1.3.2,
            # CC 3.2 Trust + serve: a node serves "without being a member of any room"; MUTATION node_barred_any_roster)
            roster = kind_of(S.by, o["obj"]) in SELF_KINDS
            if roster and "node_barred_any_roster" not in MUT: return False
            if not o["obj"] in S.by or not community(S.by, o["obj"]) or kind_of(S.by, o["obj"]) == "infrastructure": return False
            if sc not in ROSTER_SEATS and not covers(sc, "member") and sc != "founder" and not roster: return False
            if founds_itself(o) and "node_founder_seated" in MUT: return False
            if not founds_itself(o) and "node_admitted_seated" in MUT: return False
            return "node" in kat(o["id"], k)

        def founded_node(o, k):
            return (founds_itself(o) and kind_of(S.by, o["obj"]) == "infrastructure" and k in o["to"]
                    and k not in signers(o) and "node" in kat(o["id"], k) and "founding_node_needs_sign" not in MUT)

        def scopes_of(o, k):
            if founded_node(o, k): return (NODE,)
            sc_ = seat_scopes(o, k)
            if founds_itself(o) and kind_of(S.by, o["obj"]) == "infrastructure" and "node" in kat(o["id"], k) and sc_:
                return (NODE,)                    # a node that signed the founding is still seated as a node, never a founder
            return sc_

        # the duty seats whose own row states an end that a landing has closed (CC 4.5.13; seat_end_closed): they end as a withdrawal ends them
        closed_ends = seat_end_closed(list(Cs), past_, S.by)
        def placed(take):
            """The (offer, key, scope) seats the offers place, for the keys `take(o, k)` says accepted."""
            return [(o, k, sc) for o in K.sel(Cs, kind="offer") if C.counts(o) and o["id"] not in V and o["obj"] not in gone
                    and o["id"] not in self.dropped
                    and o["id"] not in beaten and (o.get("conf") != "root" or "root_seat_stored" in MUT
                                                  or root_seat_rule(o, Cs, lambda i: S.anc[i]))
                    for k in o["to"] if (take(o, k) or founded_node(o, k)) for sc in scopes_of(o, k)
                    if not off_ended(o, k, sc) and not unseated(o, k, sc) and not resigned(o, k, sc) and not merged_out(o, k, sc)
                    and not first_back(o["id"], o["obj"], k) and not node_barred(o, k, sc)
                    and not (o["id"] in closed_ends and is_duty(sc, declared(S.by, o["obj"])))
                    and not deputy_edge(o, S.by)]               # CC 4.5.5: a deputy's edge seats nobody

        base = placed(accepted)
        # THE ACCEPTANCES OWED: a conferral or an election outcome that stands, whose person holder took no duty seat because no acceptance of theirs states `adult`
        # (`duty_acceptance_adult_unstated`), asked of the same reading that seats: the seat it places, less the seat it placed (acceptances_owed)
        self.owed = tuple(sorted((o["id"], sc, k) for o, k, sc in placed(lambda o, k: needs_adult(o, k) and accepted(o, k, False) and not accepted(o, k))
                                 if is_duty(sc, declared(S.by, o["obj"])))) if LAW_ADULT[-1] == "asked" and "duty_adult_unread" not in MUT else ()

        def step(live):
            at = {(oid, k, sc): (d, root, roots) for oid, k, sc, d, root, roots in live}
            held = {(oid, k): v for (oid, k, _), v in sorted(at.items(), key=lambda x: x[1][0], reverse=True)}
            # a (offer, key) stands on every root any of its seats does (F3): the least depth and root, the whole set
            every = {}
            for (oid, k, _), v in at.items(): every.setdefault((oid, k), set()).update(v[2])
            held = {key: (v[0], v[1], frozenset(every[key])) for key, v in held.items()}
            out = set(live)
            for o, k, sc in base:
                if (o["id"], k, sc) in at: continue
                if o["conf"] == "self":
                    # over a founding row that seats several keys, a signer's own offer stands on that signer's founding seat
                    if o["obj"] == o["id"] or not founding_many(S.by, o["obj"]) or (o["obj"], o["signer"]) in held:
                        out.add((o["id"], k, sc, 0, o["signer"], frozenset({o["signer"]})))
                elif o["conf"] == "group": out.add((o["id"], k, sc, 0, ("group", o["obj"]), frozenset({("group", o["obj"])})))
                elif o["conf"] == "root":                                         # a root grant's seat
                    out.add((o["id"], k, sc, 0, ("root", o.get("bundle")), frozenset({("root", o.get("bundle"))})))
                elif eq(o): out.add((o["id"], k, sc, 0, ("group", o["obj"]), frozenset({("group", o["obj"])})))   # validly made by the lone holder: it stands as an equal
                elif o["conf"] == "seat":
                    up = S.by.get(o.get("under"))
                    hit = held.get((o.get("under"), o["signer"]))
                    if up is not None and hit is not None and self.may_confer(up, o):
                        out.add((o["id"], k, sc, hit[0] + 1, hit[1], hit[2]))
                    elif o.get("under") is None and "authored_unread" not in MUT:
                        # CC 2.4.1.1 "Another standing" (ruled Q21): an act another live standing of its signer
                        # authorises at its head stands on that standing; nothing binds it to one (CONFERRAL_END E7).
                        # It stands while at least one does, placed at the least depth of them. MUTATION
                        # authored_one_standing: it stands only where exactly one standing authorises it
                        cands = [v for (oid2, k2), v in held.items()
                                 if k2 == o["signer"] and oid2 != o["id"] and oid2 in S.by and self.may_confer(S.by[oid2], o)]
                        if "authored_one_standing" in MUT and len(cands) != 1: cands = []
                        if cands:
                            v = min(cands, key=lambda x: (x[0], repr(x[1])))
                            # it stands on every root of every standing that authorises it (F3; MUTATION
                            # authored_root_least: only the least root, so a root-qualified query misses the others)
                            roots = frozenset({v[1]}) if "authored_root_least" in MUT else frozenset().union(*(x[2] for x in cands))
                            out.add((o["id"], k, sc, v[0] + 1, v[1], roots))
            return frozenset(out)

        self.live = K.fix(step, frozenset(), depth + 1)       # one link per pass: at most `depth` links below a root
        # a duty seat stands only where its holder holds the roster's seat over the same community at this reading. The
        # walk is run again without the duty seats of keys that are not members, until none is left (a seat under one falls too)
        while "duty_no_member" not in MUT:
            # (a duty seat that names a further key of a person's list is that person's seat: CC 4.5.4, "A seat that names a further key of a person's list". Whose a seat
            # is, is read at the row that gives it, by the one reading of a seat's person (_member_rep); a seat's stated name is not compared with a person.
            # MUTATION duty_seat_by_name: the stated name is)
            machines = {(S.by[oid]["obj"], k) for oid, k, sc, _, _, _ in self.live
                        if sc == AGENT or ("agent_by_seat_only" not in MUT and "agent" in kat(oid, k))}
            def of_seat(o, k):
                if "duty_seat_by_name" in MUT or (o["obj"], k) in machines: return k         # (a machine's seat is the key's own, whoever lists it)
                LISTS_ONLY.append(True)
                try: return _member_rep(list(Cs), k, o["obj"])          # (all the rows held: the list as the row that gives the seat knows it, or as it was told later, is read inside)
                finally: LISTS_ONLY.pop()
            duty_objs = {o["obj"] for o, _, sc in base if duty_held(S.by, o, sc)}
            mem = {(S.by[oid]["obj"], of_seat(S.by[oid], k)) for oid, k, sc, _, _, _ in self.live
                   if roster_seat(S.by[oid], holds, sc) and S.by[oid]["obj"] in duty_objs}
            # an agent's key holds a duty "by its own statement and its owner's signature" (CC 4.5.4, an agent's key):
            # the one live owner of the agent's key, by an owner-binding in the conferral's past, signed it; the
            # duty seat stands while that binding does (an end of the binding stops the seat, which has it in its
            # past; two owners are none). MUTATIONS agent_duty_owner_unread, agent_owner_end_unread
            # an agent is recognised by its agent seat (over any room) or its agent registration, whatever scope it was
            # admitted under (as ruled for KP5; MUTATION agent_by_seat_only: only an agent seat in that room)
            # (by the seat: an `agent` seat in the room, or a seat there that a row with the key's `agent` word in its past gave)
            agents = {(S.by[oid]["obj"], k) for oid, k, sc, _, _, _ in self.live
                      if sc == AGENT or ("agent_by_seat_only" not in MUT and "agent" in kat(oid, k))}
            # an owner counts only where it qualifies over the rows this build reads, by the one qualification
            # (owner_qualifies; the registration unseen here leaves the duty seat unstanding: fail closed)
            # (MUTATION duty_owner_any_key: the person test dropped here)
            live_ = self.live
            vh = lambda room, sc, k: any(k2 == k and sc2 == sc and S.by[oid]["obj"] == room for oid, k2, sc2, _, _, _ in live_)
            owners = {}
            for oid, k2, sc2, _, _, _ in self.live:
                if sc2 == "owner" and ("duty_owner_any_key" in MUT or owner_qualifies(list(Cs), k2, vh, at=oid)):
                    owners.setdefault(S.by[oid]["obj"], set()).add((k2, oid))
            # the owner's signature on the seating, carried either way (the Constitution's answer): the owner cosigns
            # the conferral row, or the owner cosigns the agent's own acceptance of it (that acceptance names the
            # conferral); the binding in the signed row's past. A row that only cites the binding is no signature
            # (MUTATION owner_acceptance_unread: only the conferral carries it)
            carriers = lambda o, k: [o] + ([] if "owner_acceptance_unread" in MUT else [
                a for a in Cs if a["kind"] == "accept" and (a["signer"] == k or (k in signs(a) and any(q["kind"] == "add" for q in Cs)
                                                                       and "agent_keys_of_unread" not in MUT)) and a.get("of") == o["id"]])
            # the duty is tied to the binding: the binding is in the CONFERRAL's own past (a new binding revives no old
            # conferral, and the end of the one it stands on ends it for good), and the binding's owner signed the
            # seating, on the conferral or on the agent's acceptance (MUTATION binding_on_carrier: any carrier's past)
            tied = lambda o, row, b: b in S.anc[(row if "binding_on_carrier" in MUT else o)["id"]]
            bound = lambda o, k: "agent_duty_owner_unread" in MUT or (lambda ws: len({w for w, _ in ws}) == 1 and any(
                w in signers(row) and tied(o, row, b) for w, b in ws for row in carriers(o, k)))(
                owners.get(k, set()) if "agent_owner_end_unread" not in MUT else owner_bindings(S, k, o))
            # MUTATION resign_keeps_duty: a key that ended its own stay still reads as a member for its duty seats
            keep = [(o, k, sc) for o, k, sc in base if not duty_held(S.by, o, sc) or (
                ((o["obj"], of_seat(o, k)) in mem or ("resign_keeps_duty" in MUT and (k, o["obj"]) in gone))
                and ((o["obj"], k) not in agents or bound(o, k)))]
            if len(keep) == len(base): break
            base[:] = keep
            self.live = K.fix(step, frozenset(), depth + 1)
        # an affiliation with no officer is dissolved at that point (CC 4.4.3.12): every seat over it ends (MUTATION
        # no_officer_locks: it locks, its members kept)
        if "no_officer_locks" not in MUT:
            objs = {S.by[oid]["obj"] for oid, _, _, _, _, _ in self.live}
            with_officer = {S.by[oid]["obj"] for oid, _, sc, _, _, _ in self.live if sc == OFFICER}
            ended = {o for o in objs if o not in with_officer and kind_of(S.by, o) == "affiliation"}
            if ended: self.live = frozenset(x for x in self.live if S.by[x[0]]["obj"] not in ended)
        def as_read(oid, k, sc):
            """The scope of a seat as the kernel reads it: `agent` is the reading of the place and nobody's to state, so a stated `agent` over a key whose first
            records are a person's is a member's seat (a host's word alone silences nobody: KEY_IN_ROOM.md 2c). Where nothing says what the key is, the
            stated scope stands. MUTATION stated_scope_believed: it always stands."""
            return "member" if sc == AGENT and "stated_scope_believed" not in MUT and said_of(oid, k) == frozenset() else sc

        self.recs = [{"id": "%s/%s/%s" % (oid, k, sc), "offer": oid, "k": k, "scope": as_read(oid, k, sc), "obj": S.by[oid]["obj"],
                      "depth": d, "root": root, "roots": roots, "kinds": kat(oid, k)} for oid, k, sc, d, root, roots in self.live]
        # a self roster's lone-path addition that LANDED seats its key, as a counted addition does, and the same ends
        # reading ends it (a later counted or landed eviction, with the landing in its past) (MUTATION
        # landed_add_unread)
        if "landed_add_unread" not in MUT:
            for L, k, sc, obj in landed_adds(S, Cs, V):
                if unseated({"id": L["id"], "obj": obj, "scope": sc}, k, sc): continue
                if first_back(L["id"], obj, k): continue
                self.recs.append({"id": "%s/%s/%s" % (L["id"], k, sc), "offer": L["id"], "k": k, "scope": sc, "obj": obj,
                                  "depth": 0, "root": ("group", obj), "roots": frozenset({("group", obj)}), "landed": True,
                                  "kinds": kat(L.get("of") or L["id"], k)})      # the place is given by the request
        # a family's lone admission that LANDED seats its person as a member (CC 3.3.4): the landing is the seat's row, as a
        # lone-path addition's is, and a counted removal that has it in its past ends it (MUTATION lone_landing_unread)
        for L, p, sc, obj in family_lone_landings(S, Cs, V):
            k = p["to"][0]
            if unseated({"id": L["id"], "obj": obj, "scope": sc}, k, sc): continue
            # the person's own end of their stay, with the landing in its past, ends the seat as it ends any (CC 3.3.4; MUTATION
            # lone_resignation_unread)
            if "lone_resignation_unread" not in MUT and any(k2 == k and g == obj and L["id"] in S.anc[w["id"]] for w, k2, g in left): continue
            self.recs.append({"id": "%s/%s/%s" % (L["id"], k, sc), "offer": L["id"], "k": k, "scope": sc, "obj": obj,
                              "depth": 0, "root": ("group", obj), "roots": frozenset({("group", obj)}), "landed": True,
                              "lone_of": p["id"], "kinds": kat(p["id"], k)})
            # MUTATION lone_ends_old_seat: the lone admission ends every other seat of the family, as a roster that states its members
            if "lone_ends_old_seat" in MUT:
                keep = {k, rep_of([q for q in Cs if q["id"] in S.anc[L["id"]]], p["signer"]) or p["signer"]}
                self.recs = [x for x in self.recs if x["obj"] != obj or x["k"] in keep or x.get("lone_of")]

    def may_confer(self, up, o):
        """May the holder of the seat offered by `up` confer the seat `o` offers? A chain from a root grant (its top seat
        a `root` seat naming the grant, `bundle`) passes on only where the charter in force at the reader carries
        sub_delegation for the grant's duty (Root.sub_delegation through the root view; with no root read the gate is
        closed), every hop bearing a scope the one above covers; the row's own `sub` mark is not read for it (MUTATION
        root_gate_unread: the row's mark read as for any chain)."""
        top, seen = up, set()
        while top.get("conf") == "seat" and top.get("under") in self.S.by and top["id"] not in seen:
            seen.add(top["id"])
            top = self.S.by[top["under"]]
        if top.get("conf") == "root" and top.get("bundle") is not None and "root_gate_unread" not in MUT:
            view = TRUST_ROOT[-1]
            if view is None: return False
            return bool(view[0].sub_delegation(top["bundle"], view[1])) and covers(up["scope"], o["scope"]) \
                and o["obj"] == up["obj"]
        if up.get("sub") and covers(up["scope"], o["scope"]) and o["obj"] == up["obj"]:
            return True                                            # the grant carried sub-delegation: the same or narrower
        scopes, over = K.rule(self.confers, up["scope"], ((), "same"))
        return any(covers(s, o["scope"]) for s in scopes) and o["obj"] == (up["obj"] if over == "same" else o["signer"])

    def _has(self, rec, s):
        if s == "duty" and is_duty(rec["scope"], declared(self.S.by, rec["obj"])): return True   # a holder of any one duty is a duty holder
        return covers(rec["scope"], s) or s in K.rule(self.holds, rec["scope"], ())

    def _member(self, rec):
        """A duty seat follows the folded roster: with several tips, its holder is among the members the fold seats."""
        if rec.get("landed") or "duty_no_member" in MUT or "duty_fold_unread" in MUT \
                or not duty_held(self.S.by, self.S.by[rec["offer"]], rec["scope"]): return True
        fold = self.tips_fold("member", rec["obj"])
        return fold is None or rec["k"] in fold or rec["k"] in (self.tips_fold(AGENT, rec["obj"]) or ()) or seat_person(self.S, rec) in fold   # (a seat that names a further key of a person's list is that person's)

    def acceptances_owed(self, obj):
        """THE ACCEPTANCES OWED over room obj (CC 4.5.4, "The holder's own statement"): for each conferral or election outcome that stands and whose person holder took no duty
        seat, because no acceptance of theirs states `adult` (`duty_acceptance_adult_unstated`), (the conferral or election row, the duty, the person who must sign). Empty where
        nothing is owed; a holder who accepted again, a conferral withdrawn or ended, and a holder who left are not on it. Read from the seat rule's own reading (Seats.__init__ places
        the seats and the seats owed in one pass), never a second copy of who holds what."""
        return tuple(x for x in self.owed if self.S.by[x[0]]["obj"] == obj)

    def stands(self, k, s, o, root=None):
        if not any(self._has(r, s) and (root is None or root in r["roots"]) and self._member(r) for r in K.sel(self.recs, k=k, obj=o)): return False
        fold = self.tips_fold(s, o)                             # with several tips, the fold of their changes
        return fold is None or k in fold

    def dissolved(self, o):
        """Group o is dissolved: a concluded dissolution of it is held, or, with no signer, every member it seated has
        an end of their seat (its roster empty, folded at tips, and its founding row held): no row over it concludes."""
        if any(is_dissolve(q) and q.get("obj") == o and q["id"] not in self.dropped and q["id"] not in self.stale
               for q in self.S.Cs): return True
        # an affiliation with no officer is dissolved at that point (CC 4.4.3.12): not locked, and no election
        # (MUTATION no_officer_locks)
        if kind_of(self.S.by, o) == "affiliation" and "no_officer_locks" not in MUT and not self.holders(OFFICER, o):
            return True
        return founding_row(self.S.by, o) and not self.roster(o) and any(
            g == o for _, _, g in stay_ends(self.S.Cs, self.S.by,
                                          lambda a, w: bool(self.S.C.get(a["id"])) and a["id"] in self.S.anc[w["id"]]))

    def roster(self, o):
        """The room's whole roster over o: its members, its agents (CC 4.5.13) and its nodes (an infrastructure community). Content, wraps and audience read it;
        no count does (a count reads `member`, or the scope it names, less the agents)."""
        return self.holders("member", o) | self.holders(AGENT, o) | self.holders(NODE, o)

    def kinds_of(self, s, o, k):
        """The kinds key k is a machine's by in its seat of scope s over o: asked of the row that gave the seat (KEY_KIND.md 4). Where several
        rows seat it, the seat is a machine's place only where every one of them gives one: a key that a row placed as a person's stays one
        there, whatever a later row that places it again has in its past (so a key cannot take back what it signed as its person by being
        placed a second time with its word). MUTATION kinds_any_seat: a machine's place where one of the rows gives one."""
        o = self.hm.get(o, o)
        got = [r.get("kinds", frozenset()) for r in K.sel(self.recs, obj=o, k=k) if self._has(r, s) and self._member(r)]
        if "kinds_any_seat" in MUT: return frozenset.union(*got) if got else frozenset()
        return frozenset.intersection(*got) if got else frozenset()

    def is_machine(self, r):
        """Seat record r is a MACHINE's (KEY_IN_ROOM.md 2c): its place says so (place_reading), or, where nothing says it, the scope `agent` its row states."""
        return bool(r["kinds"]) or r["scope"] == AGENT

    def roster_keys(self, o, machine):
        """The keys that hold a seat on the roster of room o (a member's or an agent's) that is a machine's, or a person's: the one split every reader of a
        room asks. A key may be in both (a member's seat beside a machine's)."""
        on = self.holders("member", o) | self.holders(AGENT, o)
        oo = self.hm.get(o, o)
        return frozenset(r["k"] for r in K.sel(self.recs, obj=oo) if r["k"] in on and r["scope"] in ("member", "founder", AGENT) and self.is_machine(r) == machine
                         and r["k"] in self.holders(AGENT if r["scope"] == AGENT else "member", o))

    def placed(self, s, o, kind=None):
        """The holders of scope s over o whose seat is a machine's place, of `kind` or of any kind."""
        return frozenset(k for k in self.holders(s, o) if (kind in self.kinds_of(s, o, k) if kind else self.kinds_of(s, o, k)))

    def holders(self, s, o, root=None):
        o = self.hm.get(o, o)
        got = frozenset(r["k"] for r in K.sel(self.recs, obj=o) if self._has(r, s) and (root is None or root in r["roots"]) and self._member(r))
        fold = self.tips_fold(s, o)
        return got if fold is None else got & fold

    def tips(self, o, skip=frozenset()):
        """The frontier of the counted acts on o that count, with its founding row. `skip`: ids of rows left out of it (the
        rows a removal names none of, next_change_names); the memo is not used with it."""
        acts = [r for r in self.S.Cs if r["kind"] in ("offer", "unseat") and r.get("obj") == o and (r.get("conf") == "group" or r["id"] == o)
                and self.cut.counts(r) and r["id"] not in self.stale and r["id"] not in self.beaten and r["id"] not in skip]
        # a self roster's change that landed alone: its head is its landing, the proposal is not (landed_alone)
        if "landing_head_unread" not in MUT:
            acts += [L for L in landed_alone(self.S, self.S.Cs, self.stale) if (self.S.by[L["of"]].get("obj") == o)
                     and self.cut.counts(L) and L["id"] not in skip]
        # a family's lone admission that landed: its head is its landing (a counted row that names it counts the person; one
        # that names the earlier head does not, and the two are tips)
        if "landing_head_unread" not in MUT:
            acts += [L for L, p_, _, _ in family_lone_landings(self.S, self.S.Cs, self.stale) if p_.get("obj") == o
                     and self.cut.counts(L) and L["id"] not in skip]
        return K.frontier(self.S.anc, acts)

    def tips_common(self, s, o):
        """KERNEL.md section 7: with several tips, the keys common to all of them. None with one tip or none."""
        tp = self.tips(o)
        if len(tp) <= 1: return None
        S, out = self.S, None
        for t in tp:
            sub = self._tip_rows(t, o)                                                          # one tip: no further recursion
            Q = Seats(CK.State(sub, {q["id"]: True for q in sub}), self.holds, self.confers, drop=self.dropped, roster=False)
            m = frozenset(r["k"] for r in K.sel(Q.recs, obj=o) if Q._has(r, s))
            out = m if out is None else out & m
        return out

    def _tip_rows(self, t, o):
        """A tip's line: the concluded rows in its past, with the acceptances held that complete an offer there (a seat
        is two consents, (a): an acceptance concluded after the tip completes the seat its offer places at the tip;
        MUTATION fold_acceptance_unread)."""
        S = self.S
        sub = [q for q in S.Cs if q["id"] == t["id"] or q["id"] in S.anc[t["id"]]]
        # the node holds the windows' rows whichever line it reads: an election's acceptance counts in a line the node holds
        # its landing for (CC 4.5.13: "the node holds the landing that closes the ballot window")
        sub = sub + [q for q in S.Cs if q["kind"] in ("ewin", "eland") and q["id"] not in S.anc[t["id"]] and q["id"] != t["id"]]
        if "fold_acceptance_unread" in MUT: return sub
        ids = {q["id"] for q in sub}
        # a device list's change (or a voice's list's) stands by its answers, which are after it: the answers held to the changes
        # of this line are read with it, as members_at reads them (MUTATION fold_answers_unread)
        ans = [q for q in S.Cs if q["kind"] == "answer" and q["id"] not in ids and q.get("of") in ids] \
            if kind_of(S.by, o) in SELF_KINDS and "fold_answers_unread" not in MUT else []
        return sub + [S.by[a] for a in completing(ids, S.Cs, S.by, o, lambda a, b: a in S.anc.get(b, ()))] + ans

    def _at(self, rows):
        """The seats read over a sub-set of the concluded rows (one line: no further recursion into tips)."""
        return Seats(CK.State(rows, {q["id"]: True for q in rows}), self.holds, self.confers, drop=self.dropped, roster=False)

    def tips_fold(self, s, o):
        """KERNEL.md section 7, the fold at tips (models/roster_fork/fold.py): with several tips, the keys holding
        `s` over `o` when every tip's changes are folded. None with one tip or none.
            common   a key every tip seats is in;
            out      a key some tip's line removed is out, unless a later addition of it has that removal in its
                     past. So a key one tip admits and another removes is out;
            in       a key some tip adds is in where the counted offer that adds it meets its count on the voices
                     of keys the fold seats, over the members at its heads that the fold seats: a least fixed
                     point from the common keys;
            wait     tips that differ in protocol or policy (regime_of: the protocol in force in a tip's past and its
                     policy in force, once the binding reads them; with the binding off, a row's stated `regime`)
                     do not fold: the answer is then the common keys, as tips_common gives."""
        tp = self.tips(o)
        if len(tp) <= 1: return None
        if "fold_off" in MUT: return self.tips_common(s, o)
        S = self.S
        memo = self.__dict__.setdefault("_fold_memo", {})
        if (s, o) in memo: return memo[(s, o)]
        lines = []
        for t in tp:
            sub = self._tip_rows(t, o)
            Q = self._at(sub)
            seated = {}                                         # key -> the offers that seat it at this tip
            for r in K.sel(Q.recs, obj=o):
                if Q._has(r, s): seated.setdefault(r["k"], set()).add(r["offer"])
            lines.append((t, sub, {q["id"] for q in sub}, seated))
        common = frozenset.intersection(*[frozenset(sd) for _, _, _, sd in lines])
        union = frozenset.union(*[frozenset(sd) for _, _, _, sd in lines])
        # a tip that is itself a change of the record's protocol is under its new protocol (MUTATION
        # regime_before_change: read in its past, so tips on either side of the change fold)
        own = lambda t: "regime_before_change" not in MUT and t.get("scope") == "record" and t.get("consensus_protocol")
        # a tip that changes the record's founder set (a founder's seating) is a regime of its own too: tips on either
        # side of it wait at their common members (MUTATION regime_protocol_only: only the protocol splits regimes)
        # (a founders' amendment of an infrastructure record, scope `record` with role founder, is such a seating too)
        founders = lambda t: "regime_protocol_only" not in MUT and t["kind"] in ("offer", "unseat") and (
            t.get("scope") == "founder" or (t.get("scope") == "record" and role_of(t) == "founder" and t.get("to")))
        # a family's lone landing is read under its family's protocol: the object of its proposal (the landing states none)
        lone_t = lambda t: dict(t, obj=S.by[t["of"]].get("obj")) if t["kind"] == "landing" and family_proposal(S.by.get(t.get("of")), S.by) else t
        regime = lambda t, sub: (regime_of(lone_t(t), {q["id"]: q for q in sub if q["id"] != t["id"] or own(t)}, o),
                                 t["id"] if founders(t) else None)
        if len({regime(t, sub) for t, sub, _, _ in lines}) > 1 \
                and "regime_folds" not in MUT:
            memo[(s, o)] = common
            return common

        # the offers that name each key (a key no offer in an offer's past names is seated by no subset of that past),
        # and the seats read over one line's rows in an offer's past, by their ids: the same subset is read once (no
        # answer changes; review-54's n tips cost n² reads of one subset)
        named = {}
        for q in S.Cs:
            if q["kind"] == "offer":
                for x in set(_tuple(q.get("to"))) | {k for _, ks in q.get("duty_holders", ()) for k in ks}:
                    named.setdefault(x, []).append(q["id"])
        seen_at = {}
        def at_seen(sub2, off):
            seen = [q for q in sub2 if q["id"] in S.anc[off]]
            key = frozenset(q["id"] for q in seen)
            if key not in seen_at: seen_at[key] = self._at(seen)
            return seen_at[key]

        def survives(k):
            """k is seated at some tip by an offer that every other line either never held k against, or removed k
            in that offer's past."""
            for _, _, _, sd in lines:
                for off in sd.get(k, ()):
                    ok = True
                    prior = any(x in S.anc[off] for x in named.get(k, ()))
                    for _, sub2, ids2, sd2 in lines:
                        if k in sd2: continue
                        if off in ids2: ok = False; break       # this line ended the very seat
                        if not prior: continue                  # nothing in the offer's past names k
                        Q2 = at_seen(sub2, off)
                        if any(Q2._has(r, s) for r in K.sel(Q2.recs, obj=o, k=k)): ok = False; break   # removed beside it
                    if ok: return True
            return False

        cand = [k for k in sorted(union - common, key=str) if survives(k) or "keeps_removed" in MUT]
        out_keys = union - common - frozenset(cand)             # removed on a line and not added again after it

        def count_holds(k, seated):
            """Every counted offer that adds k meets its count on the voices of keys the fold seats, over the
            members at its heads that the fold seats."""
            if "plain_fold" in MUT: return True
            offs = set()
            for _, _, _, sd in lines: offs |= sd.get(k, set())
            for off in offs:
                r = S.by[off]
                if r.get("conf") != "group":
                    sig = r["signer"]
                    # a family's lone landing is its proposer's, as a person: the landing's signer is read as the person it
                    # speaks for, so a removal of the proposer beside the landing holds the admitted person out of the fold
                    # (the ruling of 2026-12-25; MUTATION lone_signer_by_key: the signing key alone)
                    if r["kind"] == "landing" and family_proposal(S.by.get(r.get("of")), S.by) and "lone_signer_by_key" not in MUT:
                        sig = rep_of([q for q in S.Cs if q["id"] in S.anc[off]], sig, room=r.get("obj") or S.by[r["of"]].get("obj")) or sig
                    if sig not in seated and sig in union: return False
                    continue
                # a vote is judged at the past of the row it is on (D11, R3b): a change of a device list or a voice's list of room
                # keys that stands was counted there with its answers (quorum_standing) and is not counted again here, so a
                # removal beside it takes no vote from it. MUTATION fold_seated_base_self: it is counted again
                if "fold_seated_base_self" not in MUT and kind_of(S.by, r["obj"]) in SELF_KINDS: continue
                P = [q for q in S.Cs if q["id"] in S.anc[off]]
                by = {q["id"]: q for q in P}
                f = in_force(r, by)
                if f is REFUSED: return False
                if "all" in f: continue                              # joined policies: a record change, no seat
                r = dict(r, **f)                                     # the count reads the policy in force
                over, counted = r["obj"], r.get("counted", "member")          # H2: no `over`
                if (over, counted) == (o, s): ok = seated if "one_step" not in MUT else (union - out_keys)
                else: ok = self.tips_fold(counted, over)             # another scope's own fold; None: one tip there, and everybody at the heads counts
                if not _count_under(r, P, lambda a, b: a in S.anc.get(b, ()), by, again=(ok,)): return False
            return True

        memo[(s, o)] = common                                   # a count over this scope asked meanwhile reads the common keys
        got = common
        while True:                                             # least fixed point: a voice counts once its key is in
            more = got | frozenset(k for k in cand if k not in got and count_holds(k, got))
            if more == got: break
            got = more
        memo[(s, o)] = got
        return got

    def _out(self, s, o):
        """The keys the fold holds out of scope `s` over `o`: seated at some tip, removed on another line, and not
        added again after that removal. Empty with one tip."""
        tp = self.tips(o)
        if len(tp) <= 1: return frozenset()
        S, sets = self.S, []
        for t in tp:
            sub = self._tip_rows(t, o)
            Q = self._at(sub)
            sets.append(frozenset(r["k"] for r in K.sel(Q.recs, obj=o) if Q._has(r, s)))
        return frozenset.union(*sets) - frozenset.intersection(*sets) - (self.tips_fold(s, o) or frozenset())

    def one(self, s, o):
        """The single holder, where the seat is single-valued (an owner): two live holders is none."""
        return K.group([r for r in K.sel(self.recs, obj=o) if self._has(r, s)], None, "one", "k")

    def owner(self, node, t=None, live=False, room=ANY_ROOM):
        """THE ONE OWNER READING (CC 3.2), for every caller (consent, the node arm, audience; nodes_of is its inverse):
        the one holder of the `owner` seat over key `node` (one(): two live owners is none), after the re-binding rule
        of standing.answers: a concluded owner offer over the node that has an earlier binding's offer in its past
        re-binds it and ends it (a stint, not a rival), whether or not the new owner has accepted yet. Read over the
        rows the caller gives (a reading row's past). A binding is also ended by the OWNER's revocation of the node key
        (CC 2.4.1.1, #114; owner_revoked): the node key stays live. `live`: see owner_rows. MUTATION rebinding_unread: one()
        alone.
        `room`: ANY_ROOM (the default) is the general question (OWNERS.md rules 1 and 3): the owner over the bindings whose
        owner is a person; where no such binding was ever made, the answer over the room-key bindings if they are of one room
        class (a key that lives in one room only), never for a key bound in two. A room id (rule 2, see live_owner_in) is the
        owner in that room: over the bindings whose owner is a room key of a voice of that room; None (a voice whose record
        states no room) reads that class. Two owners of one class are none."""
        return K.group(self.owner_rows(node, t, live, room), None, "one", "k")

    def owner_rows(self, node, t=None, live=False, room=ANY_ROOM):
        """The live owner seats over key `node` after the re-binding rule and the owner's revocation (CC 2.4.1.1 "Who may
        revoke a key", #114: the revocation ends the one binding it names in its head, owner_revoked): the one reading
        owner and owner_binding share. `live` (live_owner, live_binding, nodes_of): a binding whose statement key revoked
        itself is read by the revocation's stated moment at `t` (D12); a caller that reads a key's revocation itself (consent,
        through the key lane) leaves it out, so that it is read once. MUTATION owner_revocation_unread: the owner's revocation
        not read."""
        recs = [r for r in K.sel(self.recs, obj=node) if self._has(r, "owner")]
        # the owner is the binding's payload `author` (CC 2.6.1.3), and the binding seats only where its owner statement
        # is the author's, or a key of the author's person read in the binding's own past (CC 2.6.1.7: a statement's
        # key is a key of its `iss`); any other binding concludes nothing here. MUTATIONS binding_owner_from_kid (the
        # owner is the statement's key, `author` ignored), binding_author_unchecked (any statement key seats)
        G0 = None      # the link and the ends are read over the rows READ (T1: only the registration gate reads beside the cut)
        recs = [r2 for r2 in (binding_authored(self.S, r, G0) for r in recs) if r2 is not None]
        Pc = list(self.S.Cs)
        cls = {}                      # the class of each owner key (owner_class)
        klass = lambda k: cls.setdefault(k, owner_class(Pc, k))
        # the owner must be a person (or a room key) over THE SET READ: a registration
        # arriving later can make an owner qualify, and a record of the owner key typed node or agent (machine_kinds) can take it back (CC 8.3.4);
        # read at a head's past, a past without it gives no owner
        # (MUTATION owner_any_key)
        if "owner_any_key" not in MUT:
            P = list(self.S.Cs)
            G = list(self.gate.Cs) if getattr(self, "gate", None) is not None and "gate_in_past_only" not in MUT else None
            recs = [r for r in recs if owner_qualifies(P, r["k"], gate=G, at=r["offer"])]
        # a binding names a group in `on_behalf_of` (CC 3.4, "A key held for an organisation"): the group held and an affiliation, the
        # binding is a steward's; held and of another kind, it concludes nothing (no owner, no rival, no re-binding of any row); not held,
        # it counts for nothing until the group is (the read is asked again when the group's founding record arrives). MUTATION
        # behalf_unread: the group is not read
        held = {q["id"]: q for q in self.S.Cs}

        def group_ok(offer_id):
            g = held[offer_id].get("on_behalf_of") if offer_id in held else None
            return g is None or "behalf_unread" in MUT or kind_of(held, g) == "affiliation"
        recs = [r for r in recs if group_ok(r["offer"])]
        # a binding by a person, held at all (live or not): the general question is then answered over those alone
        general_held = False
        if room is ANY_ROOM:
            for q in self.S.Cs:
                if q["kind"] == "offer" and q.get("scope") == "owner" and q.get("obj") == node and group_ok(q["id"]):
                    for kk in q["to"]:
                        a = binding_authored(self.S, {"offer": q["id"], "k": kk}, G0)
                        if a is not None and klass(a["k"]) == GENERAL: general_held = True
        if "rebinding_unread" not in MUT:
            S = self.S

            def offer_class(q):         # the class of a binding offer: its owner's; unknown (no owner read): every class
                if "rebind_across_classes" in MUT: return None      # MUTATION: a binding of any class re-binds every class
                ks = [a["k"] for a in (binding_authored(S, {"offer": q, "k": kk}, G0) for kk in S.by[q]["to"]) if a is not None]
                return klass(ks[0]) if ks else None
            rebinds = [(q["id"], offer_class(q["id"])) for q in S.Cs if q["kind"] == "offer" and q.get("scope") == "owner"
                       and q.get("obj") == node and group_ok(q["id"])]
            recs = rebinding_drops(S, recs, rebinds, klass)
        if "owner_revocation_unread" not in MUT:
            recs = [r for r in recs if not owner_revoked(self.S, node, r, G0)]
        # D12: the key that stated the binding, once it revoked itself, states no more: an act before its stated moment
        # stands, at or after it (or with none stated) is void. The person's name outlives the key (the owner is the author)
        if not live: return self._class_rows(recs, klass, room, general_held)
        P0 = list(self.S.Cs)
        # (CC 2.4.1.1: a binding the key's revocation has in its past, stated before its moment, stands, as one the reader held first does;
        # any other falls: the one act rule, revoked_after_act. MUTATION binding_key_end_by_now: any own
        # revocation of the statement key ends the binding)
        pst = lambda a, b: a in self.S.anc.get(b, ())
        def spared(r):
            if "binding_key_end_by_now" in MUT: return not key_revoked(P0, r["by"], t)
            o = dict(self.S.by[r["offer"]], signer=r["by"])
            return not any(e["kind"] == "revoke" and e["signer"] == r["by"] and e.get("key", e["signer"]) == r["by"]
                           and revoked_after_act(e, o, pst, self.S.by) is False for e in P0)
        recs = [r for r in recs if r.get("by") is None or "live_owner_revocation_unread" in MUT
                or not key_revoked(P0, r["by"], t) or spared(r)]
        return self._class_rows(recs, klass, room, general_held)

    @staticmethod
    def _class_rows(recs, klass, room, general_held):
        """The rows of the class asked (OWNERS.md): a room id: the room-key rows of that room; ANY_ROOM: the person's rows
        where a person's binding was ever held, else the room-key rows if they are of one class, else none (a key bound in
        two rooms has no general owner). MUTATIONS owner_classes_together (every row, one class), owner_room_other_rooms
        (a room's question reads every room's), owner_general_in_room (the general class answers a room),
        rebind_across_classes (a binding of one class re-binds the other's)."""
        if "owner_classes_together" in MUT: return recs
        if room is not ANY_ROOM:
            out = [r for r in recs if klass(r["k"]) == ("room", room) or ("owner_room_other_rooms" in MUT and klass(r["k"]) != GENERAL)]
            if "owner_general_in_room" in MUT and not out: out = [r for r in recs if klass(r["k"]) == GENERAL]
            return out
        if general_held: return [r for r in recs if klass(r["k"]) == GENERAL]
        rooms = {klass(r["k"]) for r in recs}
        return recs if len(rooms) == 1 else []

    def owner_binding(self, node):
        """The live owner of `node` and every live binding row that seats it (CC 2.4.1.1: where one row between two keys
        is the whole record, that row is the head; CC 3.4.7.3: a same-owner refresh is idempotent): several rows of one
        owner are one owner, none picked (TEXT, and as shipped); two distinct owners are none."""
        o = self.owner(node)
        if o is None: return None
        return (o, frozenset(r["offer"] for r in self.owner_rows(node) if r["k"] == o))

    def snapshot(self):
        return frozenset((r["k"], r["scope"], r["obj"], r["depth"], r["root"]) for r in self.recs)


# ---- a lone removal in force: the end rule (conferral_end.py, E2 to E8) re-expressed over seat rows ----------------
def holds_roster(S, u, k, obj, r):
    """Unseat u cuts a roster seat key k holds: an offer in u's past seats k over obj in roster scope r (a member's
    seat, the founding seat where it holds `member`, an agent's seat). A cut of a roster scope the key does not hold
    ends no stay, and so no duty seat. (MUTATION roster_cut_any_scope: not read.)"""
    return seated_before([m for m in S.Cs if m["id"] in S.anc[u["id"]]], k, obj, r)


def seated_before(rows, k, obj, r):
    """holds_roster over `rows`, the concluded rows in the unseat's past."""
    if "roster_cut_any_scope" in MUT: return True
    return any(m["kind"] == "offer" and m.get("obj") == obj and k in m["to"]
               and ((m["scope"] == r if "founding_duty_unread" in MUT else r in seat_scopes(m, k))   # MUTATION: the offer's scope
                    or (r == "member" and m["id"] == obj and roster_seat(m))) for m in rows)


def lone_act(u, S):
    """u (a counted unseat that counts) is a moderator's lone removal of an agent's key made under the remover's
    standing: it concludes as a lone removal, and the room's count of it is not met (a removal the persons' count
    carries is the count's act, not the moderator's)."""
    if not agent_removal(u) or u.get("conf") != "group": return False
    P = [q for q in S.Cs if q["id"] in S.anc[u["id"]]]
    past = lambda a, b: a in S.anc.get(b, ())
    return lone_removal(u, P, past) and ("count_unread_lone" in MUT or not count_met(u, P, past))   # MUTATION: the count unread


def head_of_end(S, E, obj):
    """h_e, the head an end acts from (E1): the heads a counted end names; for a withdrawal, the newest counted acts
    on obj in its past (the newest roster heads its signer holds)."""
    if E["kind"] == "unseat": return tuple(E.get("head", ()))
    acts = [q for q in S.Cs if q["id"] in S.anc[E["id"]] and q["kind"] in ("offer", "unseat") and q.get("obj") == obj
            and (q.get("conf") == "group" or q["id"] == obj)]
    return tuple(a["id"] for a in K.frontier(S.anc, acts))


def later(S, hx, he):
    """A head x names has every head of h_e in its past: x is at a later head than the end (E3). A head of h_e that
    is not held makes nothing later."""
    if any(e not in S.by for e in he): return False
    return bool(he) and any(h in S.anc and all(e in S.anc[h] for e in he) for h in hx)


def remover_keys(S, x):
    """The keys a lone act's signer acts as: itself, and the person it speaks for in the act's own past (person_set).
    MUTATION remover_by_key: the signer alone."""
    if "remover_by_key" in MUT: return frozenset((x["signer"],))
    k = x["signer"]
    # a deputy's act stands on the seat it hangs from (CC 4.5.4: "A deputy's act counts under the seat it hangs from"; CC 4.5.13: "A lone removal stands on the
    # `moderate` seat live at the head it names"): the keys it acts as are the delegator's, whose seat the top edge of its chain hangs from, and the deputy has no
    # standing of its own to end. MUTATION deputy_force_unread: the deputy's own keys (it holds nothing, so its act is never in force)
    if x.get("under_edge") is not None and "deputy_force_unread" not in MUT:
        seat, chain, why = deputy_chain(x, S.by)
        if why is None: k = chain[-1]["signer"]
    return person_set(rows_for_act(S, x["id"]), k, lambda a, b: a in S.anc.get(b, ()), x["id"])


def standing_ends(S, x, standing, unseats, not_ends=frozenset()):
    """The rows held that end the remover's standing: a withdrawal of a standing offer by its holder (or by the
    conferrer of an offer that is not counted), of the holder's acceptance of one, or of the holder's stay; a counted
    unseat that cuts the holder's standing seat or its roster seat with a standing offer in its past. Each with the
    standing seats it ends: [(row, seats)]."""
    obj, by = x["obj"], S.by
    # the remover's keys: its signer and the person it speaks for in x's past (a moderator's act is its person's, from
    # any live device); MUTATION remover_by_key: the signer alone
    Ms = remover_keys(S, x)
    sg = lambda w: signs_as(by, lambda a, b: bool(S.C.get(a["id"])) and a["id"] in S.anc.get(b["id"], ()), w, S.Cs)
    by_M = lambda w: bool(Ms & sg(w))
    ids = {o for o, _ in standing}
    of = lambda oids: frozenset(s for s in standing if s[0] in oids)
    out = []
    stay = {w["id"] for w, k, g in stay_ends(K.sel(S.Cs, kind="withdraw"), by,
                                             lambda a, w: bool(S.C.get(a["id"])) and a["id"] in S.anc[w["id"]], None, S.Cs) if k in Ms and g == obj}
    for w in K.sel(S.Cs, kind="withdraw"):
        t = by.get(w["target"])
        if t is None: continue
        if t["kind"] == "offer" and t["id"] in ids and (w.get("scope") is None or (t["id"], w["scope"]) in standing) and (
                by_M(w) or (not sg(w) & set(t["to"]) and t["conf"] != "group" and not duty_seat(by, t))):
            out.append((w, frozenset(s for s in standing if s[0] == t["id"] and w.get("scope") in (None, s[1]))))
        elif t["kind"] == "accept" and by_M(w) and (t["signer"] in Ms or Ms & sg(t)) and t.get("of") in ids:
            out.append((w, of({t["of"]})))
        elif w["id"] in stay and any(o in S.anc[w["id"]] for o in ids):
            out.append((w, of({o for o in ids if o in S.anc[w["id"]]})))
    for u in unseats:
        if u["id"] == x["id"] or not Ms & set(u["to"]) or u["obj"] != obj or not any(o in S.anc[u["id"]] for o in ids): continue
        if u["id"] in not_ends: continue                    # a lone removal out of force ends no standing (no cascade)
        if any(("seat", M, r, obj) in u["cuts"] and holds_roster(S, u, M, obj, r) for M in Ms for r in ROSTER_SEATS):
            out.append((u, of({o for o in ids if o in S.anc[u["id"]]})))
        elif any(("seat", M, sc, obj) in u["cuts"] for M in Ms for _, sc in standing):
            out.append((u, frozenset(s for s in standing if s[0] in S.anc[u["id"]] and any(("seat", M, s[1], obj) in u["cuts"] for M in Ms))))
    return out


def count_receipt(S, q, x):
    """The room's count's receipt of lone removal x (CIRISConstitution#218): a count over the persons of x's room,
    whatever room or scope the row states otherwise, at heads none older than x's (each is x's head or has it in its
    past), the remover no voice of it (as it is no receipter). Its count is the members' check of one member's act
    (room_count): more than half of the persons of the room less the remover, never fewer than two, whatever policy or
    need the row states (a row's own `accord_halt`, or a declared need of none, is no receipt; MUTATION
    receipt_row_policy: the row's policy read)."""
    obj, hx = x["obj"], tuple(x.get("head", ()))
    if "count_receipt_unchecked" not in MUT:                    # MUTATION: room, heads and remover not read
        if q.get("obj") != obj or q.get("over", obj) != obj: return False
        if not q.get("head") or not all(any(h == e or e in S.anc.get(h, ()) for e in hx) for h in q["head"]): return False
    P = [r for r in S.Cs if r["id"] in S.anc[q["id"]]]
    past = lambda a, b: a in S.anc.get(b, ())
    over = q.get("obj") if "count_receipt_unchecked" in MUT else obj
    scope = q.get("counted", "member") if "count_receipt_unchecked" in MUT else "member"
    mem, vot = counted_keys(P, past, over, tuple(q.get("head", ())), scope)
    left = left_in_past(P, over, scope)
    mem, vot = mem - left, vot - left
    if "count_receipt_unchecked" in MUT: yes = persons_of(voices(q, P), vot, P, over)
    # the room less the remover, in the base as in the voices (R5: one rule for a count that judges one member's act,
    # as the overturn and the lift; MUTATION remover_counted_over)
    if "count_receipt_unchecked" in MUT: mem = as_persons(mem, P, over)
    elif "remover_counted_over" in MUT:
        mem, yes = as_persons(mem, P, over), count_persons(P, over, mem, voices(q, P), vot, nears=names_on(q), acts=(x,), past=past)[1]
    else:
        # the room less the remover, by person, in the base as in the voices (KP-C)
        mem, yes = count_persons(P, over, mem, voices(q, P), vot, nears=names_on(q), acts=(x,), past=past)
    if "receipt_row_policy" in MUT: return met(q.get("policy"), len(yes), len(mem), q.get("need"))
    return room_count(yes, mem)


def receipts_of(S, x, duty, unseats, not_ends):
    """The receipts of lone removal x held that may keep it in force, each with whether it is the count's: an `ack`
    whose `of` is x, by a duty holder at x's head other than the remover, or counted (`conf` group) and met over the
    persons at the heads it names (the room's count, the conferrer: CIRISConstitution#218, pin list: a count's own
    receipt). A single key's receipt is void where a counted unseat of a seat that key holds over the room does not
    have the receipt in its past (concurrent with it, or before it): conferral's key_cut (CIRISConstitution#218, pin
    list: a receipt by a key removed at the same time)."""
    out = []
    for q in S.Cs:
        if q["kind"] != "ack" or q.get("of") != x["id"]: continue
        if q.get("conf") == "group":
            if "count_receipt_unread" in MUT: continue          # MUTATION: the count's receipt is not read
            if count_receipt(S, q, x): out.append((q, True))
            elif "failed_count_is_signers" in MUT and q["signer"] in duty: out.append((q, False))   # MUTATION
            continue
        # a duty holder's receipt, from any live device of the holder (read in the receipt's own past)
        Pq = [r for r in S.Cs if r["id"] in S.anc[q["id"]]]
        if not (q["signer"] in duty if "receipt_by_key" in MUT else acts_for(q["signer"], duty, rows_for_act(S, q["id"]), x["obj"], lambda a, b: a in S.anc.get(b, ()), q["id"])): continue
        # a single key's receipt by the end rule, through the key view (MUTATION receipt_key_view_unread)
        kv = KEY_VIEW[-1] if "receipt_key_view_unread" not in MUT else None
        if kv is not None and not kv(q["id"], q["signer"]): continue
        qs = frozenset((q["signer"],)) if "receipt_by_key" in MUT else person_set(rows_for_act(S, q["id"]), q["signer"], lambda a, b: a in S.anc.get(b, ()), q["id"])
        cut = any(qs & set(u["to"]) and u.get("obj") == x["obj"] and u["id"] not in not_ends
                  and q["id"] not in S.anc[u["id"]] and ("receipt_before_kept" not in MUT or u["id"] not in S.anc[q["id"]])
                  and any(holds_roster(S, u, kk, x["obj"], u["scope"]) for kk in qs & set(u["to"]))
                  for u in unseats)
        if cut and "removed_receipt_kept" not in MUT: continue   # MUTATION: a removed key's receipt keeps
        out.append((q, False))
    return out


def lifts_receipts(E, lone_ids, by):
    """An end that states it lifts the receipts of acts under the ended standing (`lifts`; conferral's word): then only
    the count's own receipt keeps (CIRISConstitution#218, pin list: a count end that lifts receipts). CC 2.4.1.1, "What
    stays in force", names three cases: (i) a counted end may lift; (iii) a conferrer that ends its own offer may lift,
    counted or not (its withdrawal of an offer that seats another); (ii) the holder's own end never lifts (its own
    withdrawal, its resignation; the text refuses such a row at the door, `lifts_on_own_end`, and the kernel, handed
    one, reads no lift). A moderator's lone removal lifts nothing."""
    if not E.get("lifts") or "lifts_unread" in MUT: return False
    if E["kind"] == "unseat": return E.get("conf") == "group" and (E["id"] not in lone_ids or "lone_lifts" in MUT)
    # (iii): in a room whose record seats duty holders they are equals and a conferrer's withdrawal ends no duty seat;
    # in one whose record seats none, the lone person duty holder's own offer of `moderate` (an elected moderator's,
    # say) is ended by its withdrawal, and that withdrawal may lift
    t = by.get(E.get("target")) if E["kind"] == "withdraw" else None
    return t is not None and t["kind"] == "offer" and (E["signer"] not in t["to"] or "own_end_lifts" in MUT) \
        and "conferrer_lift_unread" not in MUT


def removal_in_force(S, x, unseats, now, not_ends=frozenset(), lone_ids=frozenset(), scope="moderate"):
    """CC 4.5.13 read with the end rule (CC 2.4.1.1, CC 4.5.5; conferral_end.py): a moderator's lone removal x is an
    act under its `moderate` standing.
        E7      a seat that gave the remover `moderate` at the head x names is live now (`now`, the seats with every
                removal made) and no end of it is held: in force. A seat taken up after x's head authorises nothing
                earlier, and nothing puts the removal back in force once every such seat has an end held: not the
                same offer accepted again, not a new conferral (CC 2.4.1.1: "A receipt ... revives no act")
        E4      an end of its standing is in x's past: not counted, not in force
        E3      x names a head later than the end's head h_e: not counted, not in force
        E8      x is at h_e or before, or concurrent with it: counted, and in force only under a receipt of it that
                does not have the end in its past, by a duty holder at the head x names other than the remover
                (an `ack` row whose `of` is x); never by the remover itself
        E2      otherwise counted at its own head and not in force
    With several ends held, in force only where each keeps it. Where the standing is gone and no end of it is held
    (it fell with a seat above it), E2 and E8 with no end."""
    obj = x["obj"]
    # a family has no duty holder: a member's seat is the standing the lone removal is read on, and a member's receipt keeps it
    if scope == "moderate": scope = removing_standing(S.by, obj)
    Ms = remover_keys(S, x)
    standing, duty, agents, seat_of = set(), None, None, {}
    # the seats at each head x names, with the acceptances in x's own past that complete an offer there (a seat is
    # two consents: the ruling of 2026-11-26 on acceptances, (a))
    Px = [q for q in S.Cs if q["id"] in S.anc.get(x["id"], ())]
    for h in x.get("head", ()):
        sub = [q for q in S.Cs if q["id"] == h or q["id"] in S.anc.get(h, ())]
        sub = sub + _windows_beside(Px, sub)
        # (and the withdrawals of x's past, as members_at reads them)
        Q = seats_at_heads(sub, Px, lambda a, b: a in S.anc.get(b, ()), {q["id"]: q for q in Px}, obj)
        mach = Q.holders(AGENT, obj) | Q.placed("member", obj, False)
        standing |= {(r["offer"], r["scope"]) for r in Q.recs if r["obj"] == obj and Q._has(r, scope) and (r["k"] if "removal_standing_by_name" in MUT else seat_person(S, r, mach)) in Ms}
        d = Q.holders("member" if scope == "member" and "family_receipt_unread" not in MUT else "duty", obj)
        # (whose each holder's seat is, for the remover's own: a seat that names a device of the remover's person is the remover's)
        seat_of.update({r["k"]: (r["k"] if "remover_receipt_by_name" in MUT else seat_person(S, r, mach)) for r in Q.recs if r["obj"] == obj})
        duty = d if duty is None else duty & d
        a = Q.holders(AGENT, obj)
        agents = a if agents is None else agents & a
    duty = frozenset(k for k in (duty or frozenset()) if "remover_receipt" in MUT or seat_of.get(k, k) not in Ms)
    # an agent's receipt is no receipt (CC 2.4.1.1: never the act's own signer's and never a node's; keeping
    # another's act in force is a voice, which an agent does not have): only a person duty holder receipts, for
    # every lone removal, a mutual pair's included (MUTATION agent_receipt_kept)
    if "agent_receipt_kept" not in MUT: duty = duty - (agents or frozenset())
    acks = receipts_of(S, x, duty, unseats, not_ends)
    kept = lambda E: any((E is None or E["id"] not in S.anc[q["id"]]) and (counted or E is None or not lifts_receipts(E, lone_ids, S.by))
                         for q, counted in acks)
    # an end in the past of the head x names did not end the standing live there (a seat taken up again after it)
    # and an end that the remover's own acceptance in x's past has in its past did not end the seat that acceptance
    # takes up again (MUTATION reaccept_unread)
    again = lambda E, sc: "reaccept_unread" not in MUT and any(
        a["kind"] == "accept" and a["signer"] in Ms and E["id"] in S.anc.get(a["id"], ()) and any(a.get("of") == o for o, _ in sc)
        for a in Px)
    found = [(E, sc) for E, sc in standing_ends(S, x, standing, unseats, not_ends)
             if not all(E["id"] == h or E["id"] in S.anc.get(h, ()) for h in x.get("head", ())) and not again(E, sc)]
    ended = frozenset().union(*(sc for _, sc in found)) if found else frozenset()
    mach_now = now.holders(AGENT, obj) | now.placed("member", obj, False)
    live = {(r["offer"], r["scope"]) for r in now.recs if r["obj"] == obj and (r["k"] if "removal_standing_by_name" in MUT else seat_person(S, r, mach_now)) in Ms}
    fold = now.tips_fold(scope, obj)
    stands_now = any(now._has(r, scope) and now._member(r) and (fold is None or r["k"] in fold)
                     for r in now.recs if r["obj"] == obj and (r["k"] if "removal_standing_by_name" in MUT else seat_person(S, r, mach_now)) in Ms)        # (a seat stands as its person's: the remover's, from any live device)
    if stands_now and ("reseat_revives" in MUT or any(s in live and s not in ended for s in standing)):
        return True                                             # MUTATION reseat_revives: any standing now keeps it
    ends = [E for E, _ in found]
    if not ends: return kept(None)
    for E in ends:
        if E["id"] in S.anc[x["id"]] or later(S, x.get("head", ()), head_of_end(S, E, obj)) or not kept(E):
            return False
    return True


# ---- the duty holders' lone acts against a key or content (CC 4.5.5; CC 3.1.9.2; CC 4.4.3.12) ------------------------
# The act each row kind is, and the duty that authorises it: a quarantine marker (`quarantine:{state}`, of a KEY: in a
# private room a room key) and a slashing verdict (`slashing:{outcome}`, about a KEY) under `slash`; a takedown
# notice (of a CONTENT row) under `takedown`. There is no quarantine duty.
# The row families (the Constitution's registered names): `quarantine:{state}`, `slashing:{outcome}`,
# `takedown_notice:{basis}`, `reconsideration:{grounds}`. The family parameter is the kind's suffix (family_param):
# a marker's state, a verdict's outcome, a notice's legal basis (a wire string of the closed set of CC 3.3.2, read by
# liftable_basis alone), a reconsideration's grounds. A reconsideration's outcome is a row member (`outcome`).
LONE_ACTS = {"quarantine": "slash", "slashing": "slash", "takedown_notice": "takedown"}
# the rows the members may lift: the lone acts, and a content flag (`content_class:{class}`, CC 4.5.13), which is a withhold, a lone act of
# `moderate`, where its signer holds that duty at the head it names (content_withhold); the same row of a member is the proposal
LIFTABLE = dict(LONE_ACTS, content_class="moderate")
# CC 4.5.3, CC 3.3.2 `LegalBasis`: a takedown notice's `legal_basis` is a word of a closed set, by its WIRE string (the
# PascalCase variant name never appears on the wire). The immediate-removal bases (the bytes are destroyed on receipt,
# no counter-notice) and the bases that withhold first, with a window. "A removal on an immediate-removal basis is not
# objectable" (CC 4.5.13 "What no lift reaches"): the members' lift reaches only the second set.
# THE TABLE (CC 4.5.3, "Withhold windows and reversal"): a basis to what a holder does with the bytes. None: destroy them on receipt of the notice ("a reachable
# holder MUST destroy the bytes on receipt of the notice"). Seconds: stop serving them and keep them withheld for the window, then delete them ("The windows are
# `Dmca512` 10 days, `DsaArticle16` 14 days, `OsaIllegalContent` 14 days and `CommunityStandards` 30 days", "counted on each holder from the instant it executes
# the tombstone"). The Rust twin is `seat::BASES`.
BASES = {"tvec_terrorist": None, "ncmec_csam": None, "gifct_cip": None, "perceptual_hash_csam": None, "court_order": None,
         "dmca512": 10 * 86400, "dsa_article16": 14 * 86400, "community_standards": 30 * 86400, "osa_illegal_content": 14 * 86400}
IMMEDIATE_BASES = tuple(b for b, w in BASES.items() if w is None)
WITHHOLD_BASES = tuple(b for b, w in BASES.items() if w is not None)
# `avmsd_age_inappropriate` is in the closed set too (it only sets an age gate): it is in neither list above, so it is NOT
# liftable, on purpose (liftable_basis: only the withholding bases are)
OTHER_BASES = ("avmsd_age_inappropriate",)


def basis_requires(basis):
    """What a holder does with the bytes of a takedown notice of `basis` (a wire word), from `BASES`: ("destroy",) on receipt, ("withhold", secs) then delete,
    or ("unknown",) for a basis outside the closed set or none (the kernel cannot say: a host keeps the bytes withheld and destroys nothing). MUTATION
    requires_all_destroy: every basis reads destroy."""
    if "requires_all_destroy" in MUT: return ("destroy",)
    if basis not in BASES: return ("unknown",)
    return ("destroy",) if BASES[basis] is None else ("withhold", BASES[basis])


def liftable_basis(r):
    """Whether the members' lift reaches lone act `r` by its basis (CC 4.5.13 "What no lift reaches"): a takedown notice
    only on a basis that withholds first (WITHHOLD_BASES); an immediate-removal basis is not objectable, and a basis
    outside the closed set, or none stated, is read as not liftable (never as liftable). Every other lone act has no
    basis and is not asked. MUTATIONS lift_immediate_unread (any basis is liftable), lift_unknown_basis_liftable (a basis
    outside both sets is liftable)."""
    if family(r) != "takedown_notice" or "lift_immediate_unread" in MUT: return True
    b = family_param(r)
    if b in WITHHOLD_BASES: return True
    return b not in IMMEDIATE_BASES and "lift_unknown_basis_liftable" in MUT


QUARANTINE_STATES = ("withhold", "release")
SLASH_OUTCOMES = ("proven_rogue", "not_proven")       # a verdict fires only on a proven ground
RECONSIDERATION_GROUNDS = ("new_evidence", "procedural_error", "quorum_compromise")
RECONSIDERATION_OUTCOMES = ("reversed", "partial", "upheld")    # only `reversed` fells a notice on one content row
# PROVISIONAL: the member a release, a takedown notice and a reconsideration name their target row by (the table's
# name follows with the placement cells); read here and nowhere else
ACT_OF = "of"          # a takedown notice's content row
CITES = "cites"        # the wire's refs.also.cites (G23, G24)


def cites(r):
    """The rows a row cites (the wire's `refs.also.cites`; the Constitution's G23, G24): a reconsideration names its
    takedown notice, and a lift the act it lifts, by citing it. (A release is no citation: it names its withhold by
    `target`, G21 as re-ruled.)"""
    c = r.get(CITES, ())
    return (c,) if isinstance(c, str) else tuple(c)


def the_cite(r):
    """The one row r cites, or None: a reconsideration names ITS notice and a lift THE act, so a row whose cites are
    not exactly one names nothing (r98; MUTATION first_cite: the first of several). The one accessor: the rule that
    validates the row and every reader of what it acts on (act_in_force) read the same id."""
    c = cites(r)
    if "first_cite" in MUT: return c[0] if c else None
    return c[0] if len(c) == 1 else None


def cited(r, by, pick=lambda q: True):
    """The row among `by` that r cites (the_cite) where `pick` takes it, or None."""
    q = by.get(the_cite(r))
    return q if q is not None and pick(q) else None


def lifted(r, by):
    """The act a lift cites: a duty holder's lone act, or a lone removal (an unseat)."""
    return cited(r, by, lambda q: family(q) in LIFTABLE or q["kind"] == "unseat")


def family(r):
    """A row's family: its kind before the parameter (`slashing:proven_rogue` -> `slashing`)."""
    return r["kind"].split(":", 1)[0]


def family_param(r):
    """A row's family parameter: its kind after the family (`slashing:proven_rogue` -> `proven_rogue`), or None."""
    parts = r["kind"].split(":", 1)
    return parts[1] if len(parts) == 2 and parts[1] else None
# the halt and its confirmation (CC 4.2.1.1, the Constitution's ruling of 2026-11-28): the halt is one holder's
# `accord:invoke:constitutional:{halt_id}` row, which fires and is no voice; a strict majority of the standing holders
# confirms it by one cosigned `accord:lifecycle:confirmed` row naming (`cites`) the halt
HALT, CONFIRMED = "accord:invoke:constitutional", "accord:lifecycle:confirmed"


def is_halt(q):
    return q["kind"].startswith(HALT + ":")


def confirmed_halt(r, by):
    """The halt a confirmation names, over the confirmation's own object, or None."""
    if r["kind"] != CONFIRMED: return None
    h = cited(r, by, is_halt)
    return h if h is not None and h.get("obj") == r.get("obj") else None


def confirmation_rule(r, P, past):
    """An `accord:lifecycle:confirmed` row concludes where it names a halt of the accord it is over, at the newest
    counted changes in its past, and its signers (signer and cosigners) are a strict majority of the standing holders
    there (accord_halt's cancel cell; the halting holder may sign it as anyone; MUTATION confirmation_one_voice: one
    holder confirms)."""
    by = {q["id"]: q for q in P}
    obj, heads = r.get("obj"), r.get("head", ())
    if confirmed_halt(r, by) is None or kind_of(by, obj) != "accord": return False
    if not heads or newer_head_in_past(heads, None, P, past, obj, signers(r)): return False
    holders = members_at(P, past, obj, heads, "holder")
    v = signers(r) & holders
    return bool(v) if "confirmation_one_voice" in MUT else 2 * len(v) > len(holders)


def marker_key(r, by):
    """The key a quarantine marker or a slashing verdict is about: its `target`; for a release, its withhold's (a
    release names its withhold, not a key)."""
    if r["kind"] == "quarantine:release":
        w = by.get(r.get("target"))
        return None if w is None else w.get("target")
    return r.get("target")


def act_targets(r, by):
    """The keys an act is against: an unseat's `to`; a quarantine marker's or a slashing verdict's `target`; a takedown
    notice's content row's signer (the member whose content it takes down)."""
    if family(r) in ("quarantine", "slashing"): return frozenset((marker_key(r, by),)) - {None}
    if family(r) == "takedown_notice":
        c = by.get(r.get(ACT_OF))
        return frozenset((c["signer"],)) if c is not None else frozenset()
    return frozenset(r.get("to", ()))


def act_target_persons(r, P, past, by):
    """The parties an act is against, BY PERSON: each key act_targets names, with the person it speaks for read where the
    key signed (a takedown's content author, at the content row; any other act's key, at the act). A reviewer or
    releaser who is any of them is the person the act is against, from any device."""
    if family(r) == "takedown_notice":
        c = by.get(r.get(ACT_OF))
        return person_at_row(P, past, c, c["signer"]) if c is not None else frozenset()
    return frozenset().union(*(person_set(P, k, room=act_obj(r)) for k in act_targets(r, by))) if act_targets(r, by) else frozenset()


def act_item(r, by):
    """The act a lone act of a moderator is and the item it is on, as (act, item, room), or None where r is none of them
    (CC 4.5.13 "No second bite"): a takedown notice on its content row (`of`, whatever its basis: a basis is no new
    fact); a quarantine marker or a slashing verdict on the key it is about, each state or outcome its own act; a
    content withhold on the item it names (`of`), each class its own act; a lone removal of an agent's key on that key."""
    f = family(r)
    if f == "takedown_notice" and r.get("of") is not None: return (f, r["of"], r.get("obj"))
    if f in ("quarantine", "slashing"):
        k = marker_key(r, by) if f == "quarantine" else r.get("target")
        return (r["kind"], k, r.get("obj")) if k is not None else None
    if f == "content_class" and r.get("of") is not None: return (r["kind"], r["of"], r.get("obj"))
    if agent_removal(r) and r.get("conf") == "group": return ("agent_removal", r["to"][0], r.get("obj"))
    return None


def lifted_in(P, past, old):
    """Whether act `old` was lifted by the members in the past `P`: a concluded lift (a counted offer of scope `act` that
    cites it, or the re-seating of an agent's key a lone removal took that cites it) among the rows of P, and not taken
    back by its author (a withdrawal of `old` by its author's person in P: the act that was withdrawn was not lifted).
    MUTATION second_bite_withdrawn_lifted (a withdrawn act that was lifted still bars the author)."""
    lifts = [q for q in P if q["kind"] == "offer" and q.get("conf") == "group" and q["id"] != old["id"]
             and (the_cite(q) == old["id"] or q.get("content") == old["id"])
             and (q.get("scope") == "act" or (q.get("scope") == AGENT and old["kind"] == "unseat"))]
    if not lifts: return False
    if "second_bite_withdrawn_lifted" in MUT: return True
    by = {q["id"]: q for q in P}
    taken = any(w["kind"] == "withdraw" and w.get("target") == old["id"]
                and withdraws_as_author(by, lambda x, y: past(x["id"], y["id"]), w, old) for w in P)
    return not taken


def second_bite(r, P, past):
    """CC 4.5.13 "No second bite": "The moderator whose act was lifted MUST NOT take the same act on the same item again."
    The text lets the same moderator act again "on new facts stated in the act", and no row of a member states new facts
    yet (ruled 2026-12-24), so ANY second act of the same kind on the same item by the moderator whose act was lifted
    concludes nothing. The moderator is a PERSON, from any device (person_at_row, each key read in its own row's past);
    another holder may act. "Lifted" is a concluded lift in r's causal past (lifted_in); an act its author withdrew was not
    lifted. MUTATIONS second_bite_unread, second_bite_by_key (the same key alone), second_bite_any_holder (any holder is
    barred), second_bite_item_unread (any item of the same act), second_bite_act_unread (any act on the same item)."""
    if "second_bite_unread" in MUT: return False
    by = {q["id"]: q for q in P}
    mine = act_item(r, by)
    if mine is None: return False
    who = frozenset((r["signer"],)) if "second_bite_by_key" in MUT else person_at_row(P, past, r, r["signer"])
    for old in P:
        if old["id"] == r["id"]: continue
        theirs = act_item(old, by)
        if theirs is None: continue
        if "second_bite_item_unread" in MUT: ok = theirs[0] == mine[0] and theirs[2] == mine[2]
        elif "second_bite_act_unread" in MUT: ok = theirs[1:] == mine[1:]
        else: ok = theirs == mine
        if not ok: continue
        if "second_bite_any_holder" not in MUT:
            there = frozenset((old["signer"],)) if "second_bite_by_key" in MUT else person_at_row(P, past, old, old["signer"])
            if not who & there: continue
        if lifted_in(P, past, old): return True
    return False


def lone_act_rule(r, P, past):
    """A quarantine marker, a slashing verdict or a takedown notice concludes where its shape holds and:
        in a community   it is one duty holder's signature (CC 4.5.4 (iii)): its signer holds the duty that authorises it
                         (`slash`, `takedown`) at the heads it names, the newest counted changes over the room in its own
                         past (H4, as every act read on a seat); never counted (MUTATION lone_act_counted: a count asked);
        in an affiliation  the body's act, counted over its officers (affiliation_count): one officer makes it a proposal,
                         in force only with a countersign (act_in_force).
    Shapes: a marker's state is withhold or release, and a release is its withholder's `supersedes` of the withhold, named by `target` (G21), of the same key,
    in its past; a verdict's outcome is proven_rogue or not_proven; a takedown names (`of`) a content row in its past."""
    by = {q["id"]: q for q in P}
    obj, k, param = r.get("obj"), family(r), family_param(r)
    if k == "quarantine":
        if param not in QUARANTINE_STATES or r.get("target") is None: return False
        if param == "release":
            # a release is the withholding holder's `supersedes` of its own withhold, named by `target` (the
            # Constitution's G21 as re-ruled: the quarantine fold ranks withhold over release, and "released
            # supersedes withheld"); a release of anything else concludes nothing
            w = by.get(r["target"])
            if w is None or w["kind"] != "quarantine:withhold" or w.get("obj") != obj or w.get("target") is None:
                return False
            # only the holder that withheld releases it: another holder's release does nothing (its routes are the
            # members' lift, which cites the act, or a review; MUTATION release_by_any_holder)
            # (its person, from any live device: the withhold's signer read at the withhold, the release's at the release)
            if "release_by_any_holder" not in MUT and not (
                    {w["signer"]} if "release_by_key" in MUT else person_at_row(P, past, w, w["signer"])
            ) & ({r["signer"]} if "release_by_key" in MUT else person_set(P, r["signer"], past, r["id"])):
                return False
    if k == "slashing" and (param not in SLASH_OUTCOMES or r.get("target") is None): return False
    if k == "takedown_notice" and (param is None or r.get(ACT_OF) not in by): return False
    # the target is the room's: a takedown's content row is of obj (its `room`, or its object), and a marker's or a
    # verdict's key is seated over obj at the act's heads (MUTATION target_any_room)
    if k == "takedown_notice" and by[r[ACT_OF]].get("room", by[r[ACT_OF]].get("obj")) != obj \
            and "target_any_room" not in MUT:
        return False
    kind = kind_of(by, obj)
    heads = r.get("head", ())
    if not heads or newer_head_in_past(heads, None, P, past, obj, signers(r)): return False
    if k in ("quarantine", "slashing") and "target_any_room" not in MUT and marker_key(r, by) not in (
            members_at(P, past, obj, heads, "member") | members_at(P, past, obj, heads, AGENT)):
        return False
    if kind == "affiliation":
        return affiliation_count(r, P, past)
    if not community(by, obj): return False
    if "lone_act_counted" in MUT: return count_met(dict(r, counted="duty", policy="duty_confer"), P, past)
    # one duty holder's signature, from any live device of the holder (acts_for: the person, read in the act's past)
    return (holder_or_deputy(r, P, past, obj, heads, LONE_ACTS[k], "lone_act_by_key" in MUT) or detection_owner_signs(r, P, past)) \
        and (len(signers(r)) == 1 or "lone_act_cosigned" in MUT) and not second_bite(r, P, past)   # CC 4.5.13: no second bite


def detection_owner_signs(r, P, past):
    """The one exception to the duty-holder gate of a takedown notice (CC 4.5.3, "Notice admission": "The one exception is `PerceptualHashCsam` on a hash match:
    the owner of the node where the detection occurred signs it"; CC 4.5.7: "The person who owns the node where the detection occurred signs that notice",
    "The owner's notice names that row, and a node admits the notice when its signer owns the node that signed the detection"; #193): a notice on the basis
    `perceptual_hash_csam` that cites exactly one `detection:*` row in its past, signed by a key that is, or speaks as the person of, a live owner of the key
    that signed that row (an owner-binding of the node not withdrawn). A notice that names no detection row, or names a row that is no detection, has no such
    node: the fact is not given, and it reads as no. MUTATIONS hash_owner_unread (the exception is not read: the notice needs the duty), hash_owner_any_signer (a notice that cites a detection row counts, whoever signs it)."""
    if "hash_owner_unread" in MUT or family(r) != "takedown_notice" or family_param(r) != "perceptual_hash_csam": return False
    det = cited(r, {q["id"]: q for q in P}, lambda q: family(q) == "detection")
    if det is None: return False
    owners = agent_owners(P, det["signer"])
    if "hash_owner_any_signer" in MUT: return True
    return bool(owners) and acts_for(r["signer"], owners, P, r.get("obj"), past, r["id"])


def reconsidered(r):
    """A reconsideration's shape: grounds (its family parameter) of the closed set, an outcome of the three."""
    return family_param(r) in RECONSIDERATION_GROUNDS and r.get("outcome") in RECONSIDERATION_OUTCOMES


def recusal_rows(t, rows):
    """The rows whose signers a reviewer of the takedown `t` is recused as (CC 4.5.4, "A reviewer is recused from a reconsideration of an act they took, of
    an item they authored or reported, and of an act that names them"; #189): the act itself (its signer took it) and every `content_class:reported`
    row of the item `t` takes down (its signer reported it). The item's author is read by `act_target_persons`, the act's named parties by it too. A
    report filed privately is no row held here. MUTATIONS recuse_signer_unread, recuse_reporter_unread."""
    out = [] if "recuse_signer_unread" in MUT else [t]
    if "recuse_reporter_unread" not in MUT:
        out += [q for q in rows if family(q) == "content_class" and family_param(q) == "reported" and t.get("of") is not None and q.get("of") == t.get("of")]
    return out


def reconsideration_rule(r, P, past):
    """A `reconsideration:{grounds}` row (the review duty's act, CC 4.5.5): one review holder's signature, at the newest
    counted changes in its past, citing (`cites`, G23) a takedown notice in its past, with outcome `reversed` or not. A
    concluded reversal takes the takedown down (act_in_force)."""
    by = {q["id"]: q for q in P}
    t = cited(r, by, lambda q: family(q) == "takedown_notice")
    if t is None or family(t) != "takedown_notice" or not reconsidered(r): return False
    # no act is reversed by its own target: the author of the content taken down never reconsiders it (self_release)
    # by person: the content's author, read at the content row, and the reviewer, read here, from any device of either
    if "self_release" not in MUT and (
            {r["signer"]} & act_targets(t, by) if "reconsider_target_by_key" in MUT
            else person_set(P, r["signer"], past, r["id"]) & (act_target_persons(t, P, past, by).union(
                *(person_at_row(P, past, q, q["signer"]) for q in recusal_rows(t, P))))): return False
    obj, heads = t.get("obj"), r.get("head", ())
    if not heads or newer_head_in_past(heads, None, P, past, obj, signers(r)): return False
    review = members_at(P, past, obj, heads, "review")
    return r["signer"] in review if "review_by_key" in MUT else acts_for(r["signer"], review, P, obj, past, r["id"])


def end_never_revived(S, r, scope, counts):
    """THE end reading, as key ends and withdrawals read it: an end, once in a row's past, is never revived, and an
    end concurrent with a row cuts it (rule 4). For an act that is itself an END (a release, its withhold's end):
    whether an end of its author's `scope` seat over its room (ends_of: a lay-down, an unseat, the end of its stay)
    that counts is concurrent with r, neither in the other's past, and so cuts it. An end in r's past left r's author
    no standing to make it (the act's own rule refuses it); an end with r in its past cuts nothing (MUTATION
    release_concurrent_kept: no concurrent end read)."""
    if "release_concurrent_kept" in MUT: return False
    obj = r.get("obj")
    ks = remover_keys(S, r)       # the holder that made it, from any live device
    for e in S.Cs:
        if e["id"] == r["id"] or e["id"] in S.anc[r["id"]] or r["id"] in S.anc[e["id"]] or not counts(e): continue
        own = lambda kk: kk in ks or (e["kind"] == "withdraw" and kk == e["signer"] and "remover_by_key" not in MUT and bool(
            ks & signs_as(S.by, lambda a, b: bool(S.C.get(a["id"])) and a["id"] in S.anc.get(b["id"], ()), e, S.Cs)))
        if any(own(kk) and ob == obj and (sc is None or sc == scope or sc in ROSTER_SEATS) for kk, sc, ob in ends_of(e, S.by)):
            return True
    return False


def reviewer_is_author(S, q, td):
    """The reconsideration `q` is signed by a person a reviewer is recused as (`recusal_rows`: the content's author, the act's signer, a reporter of the
    item), read over every row held (rep_for_act): a reconsideration that concluded before the link arrived stays concluded and has no effect.
    MUTATION reconsider_reader_unread: it takes effect."""
    c = S.by.get(td.get("of"))
    if c is None: return False
    anc = lambda a, b: a in S.anc.get(b, ())
    who = person_set(rows_for_act(S, q["id"]), q["signer"], anc, q["id"])
    named = person_set(rows_for_act(S, c["id"]), c["signer"], anc, c["id"]).union(
        *(person_set(rows_for_act(S, x["id"]), x["signer"], anc, x["id"]) for x in recusal_rows(td, S.Cs)))
    return bool(who & named)


def act_in_force(S, act, own=None, duty=None):
    """Whether act `act` (a quarantine marker, a slashing verdict or a takedown notice; or any counted row) is in force
    for the reader holding S (`own`: its key, for its line). A lone act of a community: concluded, and in force by the
    end rule (removal_in_force read for its duty: its signer's standing live, or a receipt by another duty holder
    keeping it); not lifted by the members (a concluded lift, `moderation_overturn` of scope `act`, naming it); a
    takedown not reversed by a concluded reconsideration naming it; a quarantine withhold not lifted by a release in
    force that names it (a withhold outranks a release whatever their instants: only a release naming it lifts it);
    a slashing verdict fires only on a proven ground (`not_proven` is in force as a verdict and fires nothing: False).
    In an affiliation the act is the body's, counted over its officers; with one officer it is decided only by a
    countersign naming it (rule 4: a concurrent withdrawal by the acting seat leaves nothing decided).
    A caller that acts on a row must ask this function, not `stands` alone: an act by a device whose removal does not
    reach it stays concluded (stands) and has no authority (here, in members, seats and receipts).
    `duty`: the duty the act is read under where the row's family is no lone act's (a moderator's content withhold, a `content_class:{class}`
    row, is a lone act of a `moderate` holder: CC 4.5.13); the end rule and the members' lift read it as they read any lone act."""
    r = S.by.get(act)
    if r is None or not S.C.get(act): return False
    if duty is None and family(r) not in LONE_ACTS: return bool(S.C.get(act))
    duty = duty or LONE_ACTS[family(r)]
    Q = Seats(S, own=own)
    if act in Q.stale: return False
    obj = r.get("obj")
    P = [q for q in S.Cs if q["id"] in S.anc[act]]
    past = lambda a, b: a in S.anc.get(b, ())
    held = lambda kind, pred: [q for q in S.Cs if q["kind"] == kind and pred(q) and Q.cut.counts(q) and q["id"] not in Q.stale]
    if kind_of(S.by, obj) == "affiliation":
        if needs_countersign(r, P, past) and "countersign_unread" not in MUT \
                and (not decided_in(r, {q["id"]: q for q in S.Cs}, past, rows_for_act(S, r["id"]))):
            return False
    else:
        unseats = [u for u in S.Cs if u["kind"] == "unseat" and Q.cut.counts(u) and u["id"] not in Q.stale]
        # a release is an END of its withhold (it supersedes it), not a standing act: it is read by the one end reading
        # (end_never_revived), not by the E rules a standing lone act is read by (live standing, or a receipt). So it
        # stands where its author's end has it in its past, and an end concurrent with it cuts it (rule 4). MUTATION
        # release_end_read: the E rules read the release too (review-58's n1: the withhold comes back)
        standing = r["kind"] != "quarantine:release" or "release_end_read" in MUT
        # an owner's notice on a hash match rests on no duty seat, so no end of a seat ends it (#193: its reversal and its lift read as for any notice)
        owner_notice = detection_owner_signs(r, P, past)
        if standing and not owner_notice and "lone_act_end_unread" not in MUT and not removal_in_force(
                S, r, unseats, Seats(S, own=own, roster=False), scope=duty):
            return False
        counts = lambda e: Q.cut.counts(e) and e["id"] not in Q.stale
        if not standing and end_never_revived(S, r, duty, counts):
            return False
        lifted = held("offer", lambda q: q.get("scope") == "act" and the_cite(q) == act and q.get("conf") == "group")
        if lifted and "lone_act_lift_unread" not in MUT: return False
        if family(r) == "takedown_notice" and "reconsideration_unread" not in MUT and [
                q for q in S.Cs if family(q) == "reconsideration" and the_cite(q) == act and q.get("outcome") == "reversed"
                and Q.cut.counts(q) and q["id"] not in Q.stale and (
                    "reconsider_reader_unread" in MUT or not reviewer_is_author(S, q, r))]:
            return False
    if r["kind"] == "quarantine:withhold" and "release_unread" not in MUT:
        if any(act_in_force(S, q["id"], own) for q in S.Cs if q["kind"] == "quarantine:release" and q.get("target") == act):
            return False
    if family(r) == "slashing" and family_param(r) != "proven_rogue" and "unproven_fires" not in MUT: return False
    return True


def content_withhold(S, flag, own=None):
    """What a `content_class:{class}` flag row is to its item (CC 4.5.13, "A moderator's withhold"): "no" (not a withhold: no head, or its
    signer holds no `moderate` at the head it names, a person from any live device: the member's flag is the proposal; not concluded),
    "lifted" (the members lifted it), "stands" (a lone act of `moderate` in force by the end rule, E1 to E8: no carve-out) or "out"
    (out of force: after an end of its signer's `moderate` seat no clean receipt by another holder keeps it). MUTATIONS withhold_head_unread
    (a flag naming no head is a withhold), withhold_duty_unread (any member's flag is a withhold), withhold_end_unread (the end rule is
    not read), withhold_lift_unread (a lift ends nothing)."""
    r = S.by.get(flag)
    if r is None or not S.C.get(flag) or family(r) != "content_class": return "no"
    heads = r.get("head", ())
    if not heads and "withhold_head_unread" not in MUT: return "no"
    obj = r.get("obj")
    P = [q for q in S.Cs if q["id"] in S.anc[flag]]
    past = lambda a, b: a in S.anc.get(b, ())
    if "withhold_duty_unread" not in MUT and not (not heads and "withhold_head_unread" in MUT):
        if not holder_or_deputy(r, P, past, obj, heads, "moderate"): return "no"
    Q = Seats(S, own=own)
    lifted = [q for q in S.Cs if q["kind"] == "offer" and q.get("scope") == "act" and the_cite(q) == flag
              and q.get("conf") == "group" and Q.cut.counts(q) and q["id"] not in Q.stale]
    if lifted and "withhold_lift_unread" not in MUT: return "lifted"
    if "withhold_end_unread" in MUT or "withhold_duty_unread" in MUT or (not heads and "withhold_head_unread" in MUT): return "stands"
    return "stands" if act_in_force(S, flag, own, duty="moderate") else "out"


def contested_out(S, unseats, acts=()):
    """The counted acts that are out of force as contested (CC 2.7.7 rule 5: "Two cuts by keys of equal standing that
    undo each other stay contested. A voice that the other cannot remove settles them"; rule 4 and the paragraph after
    it, on the removed key's rows; CC 2.6.1.9, 2.6.1.11), among the counted removals `unseats` and the other counted
    acts `acts`. A voice of a counted act u is no voice where a counted removal over the same group, concurrent with u
    (neither in the other's past) and in force, removes its key; u is in force only if its count is still met without
    those voices. Only a removal threatens (it alone ends a key's voice), and only one that counts and is not void
    for the reader (the caller passes those: the cut, S'', the line) and is in force here: a contested removal
    takes nothing. A removal that has u in its own past takes nothing (the voice counted before the end), and nor
    does one at a newer head than u's (the key stood there).
    The removals are read as the well-founded fixed point: two that each need a voice the other removes are both out
    of force (the roster stays as it was, and a later count that names both decides); one that needs nothing the
    other removes stands, and the other falls (the one-sided case). Every other counted act ends no voice, so it is
    read after them: it falls where its count fails without the voices the removals in force end. Nothing here is
    special: it is the end rule (a removed key's voice counts only where its removal is in that row's past) read for
    counted rows, whatever they do (the ruling on the superseded version, (b); MUTATION contested_unseats_only: only
    removals are read, the rule until then). The edge: a counted act and a concurrent removal of a voice it needs do
    not both stand; the remedy is to sign the act again forward, by voices seated at the newer head."""
    if "contested_both_out" in MUT: return frozenset()
    # every group (CC 2.7.7 is not scoped by kind; MUTATION contested_scoped_to_kinds: the old family/infrastructure scope)
    # a moderator's lone removal is judged by the end rule and its receipts (out_of_force), not here
    # a device list and a voice's list of room keys are not read here: a vote is judged at the past of the row it is on, so a
    # removal beside a change takes no vote from it (D11, R3b); MUTATION contested_self_list: they are contested too
    own_list = lambda o: "contested_self_list" not in MUT and kind_of(S.by, o) in SELF_KINDS
    grp_u = [u for u in unseats if u.get("conf") == "group" and not lone_act(u, S) and not own_list(u.get("obj")) and (
        "contested_scoped_to_kinds" not in MUT or kind_of(S.by, u.get("obj")) in ("family", "infrastructure"))]
    grp_a = [] if "contested_unseats_only" in MUT else [a for a in acts if a.get("conf") == "group" and not own_list(a.get("obj"))]
    if not grp_u or len(grp_u) + len(grp_a) < 2: return frozenset()
    conc = lambda a, b: a["id"] not in S.anc[b["id"]] and b["id"] not in S.anc[a["id"]]
    # a removed key's concurrent voice counts at its own head and is not in force from the removal's head on: u2's
    # removal voids a voice of u only where u counts from u2's heads on (each head of u2 is a head of u or in its past)
    at_or_after = lambda u, u2: "contested_voice_everywhere" in MUT or all(
        any(h2 == h or h2 in S.anc.get(h, ()) for h in u.get("head", ())) for h2 in u2.get("head", ()))
    pasts = {}
    past_of = lambda u: pasts.setdefault(u["id"], [q for q in S.Cs if q["id"] in S.anc[u["id"]]])
    # the keys a cut removes: an unseat's `to`; a dissolution's, every key holding a seat over its group in its past
    cut_keys = {u["id"]: (frozenset(x["k"] for x in seats_of(past_of(u)).recs if x["obj"] == u.get("obj"))
                          if is_dissolve(u) else frozenset(u["to"])) for u in grp_u}

    def threats_of(u):
        cands = [u2 for u2 in grp_u if u2 is not u and u2.get("obj") == u.get("obj") and conc(u, u2) and at_or_after(u, u2)]
        if not cands: return []
        vs = voices(u, past_of(u))
        return [(u2["id"], cut_keys[u2["id"]] & vs) for u2 in cands if cut_keys[u2["id"]] & vs]
    threats = {u["id"]: t for u in grp_u + grp_a for t in [threats_of(u)] if t}
    if not threats: return frozenset()
    # MUTATION contested_one_sided: every cut in a threat, threatened or threatening, contested (rule 5 read too widely:
    # only mutual dependence is contested, and a one-sided cut stands, rule 4 from the head it names)
    if "contested_one_sided" in MUT:
        return frozenset(threats) | frozenset(i for t in threats.values() for i, _ in t)
    past = lambda a, b: a in S.anc.get(b, ())
    memo = {}

    def holds(u, live):
        if u["id"] not in threats: return True
        void = frozenset(k for i, ks in threats[u["id"]] if i in live for k in ks)
        key = (u["id"], void)
        if key not in memo: memo[key] = still_met(u, pasts[u["id"]], past, void)
        return memo[key]
    d, pos = frozenset(), frozenset(u["id"] for u in grp_u)
    while True:
        d2 = frozenset(u["id"] for u in grp_u if holds(u, pos))
        p2 = frozenset(u["id"] for u in grp_u if holds(u, d))
        if (d2, p2) == (d, pos): break
        d, pos = d2, p2
    # d: the removals in force. Every other act is read against them alone: a contested removal takes nothing (MUTATION
    # contested_takes_voice: an act read against every removal not yet out, the contested ones with them)
    live = pos if "contested_takes_voice" in MUT else d
    return frozenset(u["id"] for u in grp_u if u["id"] not in d) | frozenset(a["id"] for a in grp_a if not holds(a, live))


def out_of_force(S, unseats, holds, confers, depth, own, checkpoint):
    """The lone removals among `unseats` the end rule holds out of force over S."""
    acts = [u for u in unseats if u.get("scope") == AGENT and lone_act(u, S)]
    # the author's withdrawal of its own lone removal restores the seat (CC 4.5.13): the removal is out, whatever else
    # holds, and is no end of anything and no voice (a withdrawn removal is not in force, as one the end rule drops)
    wd = frozenset(u["id"] for u in acts if withdrawn_by_author(S, u))
    acts = [u for u in acts if u["id"] not in wd]
    if not acts: return wd
    nows = {}

    def now(drop):
        if drop not in nows: nows[drop] = Seats(S, holds, confers, depth, own=own, checkpoint=checkpoint, drop=drop, roster=False)
        return nows[drop]
    lone_ids = frozenset(x["id"] for x in acts)
    by = {x["id"]: x for x in acts}
    # No cascade (CIRISConstitution#218, pin list: no cascade): a lone removal out of force ends no standing. (It
    # voids no receipt either, since a receipter is a person and a lone removal removes only an agent.) So an act's
    # verdict waits for the verdict of every other lone removal y that could end its remover's standing (y removes
    # its signer), whether y is in its past (an end it reads under E4 only if y is in force), concurrent
    # with it, or after it (E8). One exception, an ordered pair: where y has x in its past and x could end y's
    # standing too, y is in force only if x is not (x, in force, is an end in y's past), so y cannot be what puts x
    # out of force. x is decided first, without y (y no end of it and no cut in its reading), and y then reads x's
    # verdict: x in force ends y's standing; x out of force ends nothing (MUTATION ordered_pair_cascade: the old
    # order, y decided first with x read as an end before x's own verdict was known). The acts are decided one
    # strongly connected component at a time, in rounds: every component whose waits are decided, against what the
    # rounds before decided out of force. A component of two or more (agent moderators removing each other at one
    # head, a pair or a ring) is decided together, each read as an end of another's: CC 2.7.7 rule 5, "Two cuts by
    # keys of equal standing that undo each other stay contested. A voice that the other cannot remove settles them",
    # read for a set (a person's receipt, or the count's).
    dep = lambda x, y: y is not x and y["obj"] == x["obj"] and y["to"][0] == x["signer"]     # y could end x's standing
    after = {x["id"]: frozenset(y["id"] for y in acts if dep(x, y) and dep(y, x) and x["id"] in S.anc[y["id"]])
             for x in acts}                                       # the ordered pairs x opens
    if "ordered_pair_cascade" in MUT:
        waits = {x["id"]: {y["id"] for y in acts if dep(x, y) and y["id"] not in S.anc[x["id"]]} for x in acts}
        after = {i: frozenset() for i in after}
    else:
        waits = {x["id"]: {y["id"] for y in acts if dep(x, y) and y["id"] not in after[x["id"]]} for x in acts}
    decided, out = {}, set(wd)
    while len(decided) < len(acts):
        pend = [x["id"] for x in acts if x["id"] not in decided]
        reach = {}
        for i in pend:
            seen, todo = set(), [i]
            while todo:
                for j in waits[todo.pop()]:
                    if j not in decided and j not in seen:
                        seen.add(j); todo.append(j)
            reach[i] = seen
        comps = []
        for i in pend:
            comp = frozenset({i} | {j for j in reach[i] if i in reach[j]})
            if comp not in comps and all(j in decided or j in comp for m in comp for j in waits[m]):
                comps.append(comp)
        excl = frozenset() if "cascade" in MUT else frozenset(out)
        got = {}
        for comp in comps:
            for i in sorted(comp):
                if "cycle_one_then_other" in MUT:                    # MUTATION: a component decided in turn
                    excl = frozenset(out | {k for k, v in got.items() if not v})
                ex = excl | after[i]                                 # an ordered pair's later act is no end of the earlier
                got[i] = removal_in_force(S, by[i], unseats, now(ex), ex, lone_ids)
        decided.update(got)
        out |= {i for i, v in got.items() if not v}
    return frozenset(i for i, v in decided.items() if not v) | wd


def withdrawn_by_author(S, u):
    """CC 4.5.13: lone removal u is withdrawn by its author: a counted withdrawal naming it (`target`), signed by u's
    author's person (any live device of it, read in the withdrawal's own past, as the removal itself is read) and
    made with u in its past. It restores the seat and admits nothing: the key's seat is read as it was before u.
    MUTATIONS withdraw_unread (a withdrawal of a lone removal ends nothing), withdraw_by_key (the author's own key
    alone)."""
    if "withdraw_unread" in MUT: return False
    for w in S.Cs:
        if w["kind"] != "withdraw" or w.get("target") != u["id"] or u["id"] not in S.anc[w["id"]]: continue
        if w["signer"] == u["signer"]: return True
        if "withdraw_by_key" in MUT: continue
        past = lambda x, y: x in S.anc.get(y, ())
        if person_at_row(S.Cs, past, w, w["signer"]) & person_at_row(S.Cs, past, u, u["signer"]):
            return True
    return False


def stands(S, root, k, s, o, **kw):
    return Seats(S, **kw).stands(k, s, o, root)


# ---- concluded: was the offer, the unseat, the withdrawal validly made, at the head it names -------------
# ---- a counting row's past: the changes void for it, and the fold of its heads (the ruling of 2026-11-27) ----------
# A counted change in a counting row's past is void for that row where it is self-forked (S''), or where it is void for
# the reader the row is read for (the reader-line exclusion). A void change is no head of the row, need not be named,
# and adds nothing to its members. The members at several heads are the fold of their lines (Seats.tips_fold, the
# guarded fold of CC 2.7.8), not their intersection.
_VOID = [frozenset()]        # the changes void for the counting row being read
_RVOID = [frozenset()]       # the changes void for the reader that row is read for
_RPAIRS = [frozenset()]      # the concurrent founders' amendments the reader holds: (a, b, the keys the two seat)
_RENDS = [frozenset()]       # the seat ends (lay-downs, leavings) behind the reader's line: no vacancy end for it
_RRIVAL = [frozenset()]      # the rival self-roster foundings for the reader: its line took up another of the identity's


def _built_closure(acts, void, stop=lambda q: False):
    """void, and every counted change of acts built on one in it (a head it names in it), but those `stop` keeps (and
    a roster merge, judged by its own count on each tip it names)."""
    out = set(void)
    changed = True
    while changed:
        changed = False
        for q in acts:
            if q["id"] not in out and any(h in out for h in q["head"]) and not stop(q) \
                    and not (is_merge(q) and "merge_blocked_by_void" not in MUT):
                out.add(q["id"]); changed = True
    return out


def void_changes(r, P):
    """S'': the counted changes over r's object in r's past P void for r. The only automatic effect of a key signing two
    things outside an election; it voids a change, never a key.
        self-forked  every counted voice of q (its signers who are members at its heads) has, in P, acknowledged a
                     counted change q is behind (checkpoint.behind: every head q names strictly in the past of that
                     change's own heads, q not in its past); MUTATION self_fork_unread: nothing is void
        T            a self-forked q is void only where, of the members seated at its fork point (its heads), those
                     who signed only the other side outnumber those who signed only q's side (t_void); equal, none on
                     either side included, neither is void: depth decides nothing; MUTATION t_unread: a self-forked
                     change is void; MUTATION fork_by_depth: the S' form, void unless a change it is behind is
                     self-forked too
        built on     a counted change naming a void head is void with it, unless RESCUED (the head rules, ruled
                     2026-11-30): a voice of it never voiced a self-forked change, signed only one side, and was a
                     member at its heads (rescued_changes). Naming a void change as a head adopts nothing: a rescued
                     change counts without it. (MUTATION rescue_unread: a change built on a void one is void, every
                     one; MUTATION rescue_by_merge: rescued where it is a merge of both lines, the reading before)"""
    return _void_memo(r, P)[0]


def rescued_changes(r, P):
    """The counted changes over r's object in r's past P that name a void change as a head and are rescued (see
    void_changes): they count, without the void change."""
    return _void_memo(r, P)[1]


def _void_memo(r, P):
    if not P or "self_fork_unread" in MUT: return frozenset(), frozenset()
    key = (r["id"], r.get("obj"), frozenset(id(q) for q in P), frozenset(MUT) | frozenset(CP.MUT), id(KEY_VIEW[-1]), id(HELD_RECORDS[-1]), _RVOID[-1], _how())
    got = _VOID_MEMO.get(key)
    if got is None:
        got = _VOID_MEMO[key] = (tuple(P), _void_changes(r, P), LINKS[-1])
    return got[1]


_VOID_MEMO = {}


def _void_changes(r, P):
    S = CK.State(list(P), {q["id"]: True for q in P})
    obj = r["obj"]
    acts = CP.counted_acts(S, obj)
    if not acts: return frozenset(), frozenset()
    past = lambda a, b: a in S.anc.get(b, ())
    info = {}
    for q in acts:
        qP = [x for x in P if past(x["id"], q["id"])]
        mem_q = members_at(qP, past, obj, q["head"])
        info[q["id"]] = (voices(q, qP) & mem_q, mem_q)
    # each voice's rows in P over obj; a voice k of q forked against q where a row k signed WITHOUT q in its past
    # acknowledges a change q is behind (a row with q in its past, a merge of both lines, is no fork)
    signed_rows = {}
    def signed(k):
        if k not in signed_rows:
            signed_rows[k] = [a for a in P if (a["signer"] == k or k in a.get("cosigners", ())) and CP.object_of(a, S.by) == obj]
        return signed_rows[k]
    def forked_by(q, k):
        """The changes q is behind that k acknowledged by a row without q in its past."""
        return [c for a in signed(k) if a["id"] != q["id"] and not past(q["id"], a["id"])
                for c in acts if (c["id"] == a["id"] or c["id"] in S.anc[a["id"]]) and CP.behind(S, q, c)]
    def forked(q):
        v = info[q["id"]][0]
        return bool(v) and all(forked_by(q, k) for k in v)
    out = {q["id"] for q in acts if forked(q)}
    if not out: return frozenset(), frozenset()
    if "fork_by_depth" in MUT:
        # the S' form (MUTATION): a self-forked change is void unless a change it is behind is self-forked too, so the
        # side with the longer chain wins where the same voices signed both
        tv = {i for i in out if not any(c["id"] in out for c in acts if CP.behind(S, S.by[i], c))}
    else:
        tv = {i for i in out if t_void(S, P, obj, acts, past, info, S.by[i], out)}
    # a change built on a void one is void with it, unless rescued: a voice of it (a counted voice, a member at its
    # heads) never voiced a self-forked change and signed only one side of the fork (the void change and what is built
    # on it; the changes it is behind and what is built on them, without it in their past). It then counts without
    # the void change, as any counting row reads its count
    line = {i: [c["id"] for c in acts if c["id"] != i and not past(i, c["id"]) and CP.behind(S, S.by[i], c)] for i in tv}
    merge = lambda b: any(past(f, b["id"]) and any(past(c, b["id"]) for c in line[f]) for f in tv)
    forked_voices = frozenset(k for q in out for k in info[q][0])

    def side(k, f, b):
        """The sides of f's fork k signed by a counted voice, b (the row judged) apart: 1 f's (f and what is built on
        it), 2 the other (the changes f is behind and what is built on them); a merge of both lines is on neither."""
        got = set()
        for x in acts:
            if x["id"] == b["id"] or k not in info[x["id"]][0]: continue
            on_f = x["id"] == f or past(f, x["id"])
            on_other = any(x["id"] == c or past(c, x["id"]) for c in line[f])
            if on_f and not on_other: got.add(1)
            elif on_other and not on_f: got.add(2)
        return got

    def rescued(b):
        if "rescue_unread" in MUT: return False
        if "rescue_by_merge" in MUT: return merge(b)
        # MUTATION rescue_counts_forked_voice: a voice of a self-forked change may rescue (both paths)
        forks = [f for f in tv if past(f, b["id"])]
        # a member at its heads read without the void changes and what is built on them (naming a void change as a
        # head adopts nothing: a seat it gives is no standing for the rescue; MUTATION rescue_reads_void_seats)
        if "rescue_reads_void_seats" in MUT:
            ks = info[b["id"]][0]
        else:
            gone = lambda x: any(x == f or past(f, x) for f in forks)
            bP = [x for x in P if past(x["id"], b["id"]) and not gone(x["id"])]
            heads = tuple(h for h in b["head"] if not gone(h))
            # a member of the body the row counts (`counted`: a duty withdrawal's duty holders) at those heads
            ks = voices(b, bP) & members_at(bP, past, obj, heads, b.get("counted", "member")) if heads else frozenset()
            if heads and union_row(b, S.by) and "union_one_line" not in MUT:
                # a union row (CC 4.5.13: "either count") is rescued door by door: the voices of a member of THAT
                # door's body, never forking, rescue it only where that door's count is met with them alone
                vb = voices(b, bP)
                for d in union_doors_all(S, b):
                    ud = {k for k in vb & members_at(bP, past, obj, heads, d)
                          if (k not in forked_voices or "rescue_counts_forked_voice" in MUT)
                          and all(len(side(k, f, b)) < 2 for f in forks)}
                    if ud and door_met(S, dict(b, head=heads), d, vb - ud, bP): return True
                return False
        return any((k not in forked_voices or "rescue_counts_forked_voice" in MUT) and all(len(side(k, f, b)) < 2 for f in forks)
                   for k in ks)
    keep = set()
    def stop(b):
        if rescued(b):
            keep.add(b["id"])
            return True
        return False
    return frozenset(_built_closure(acts, tv, stop)), frozenset(keep)


def _tuple(x):
    return () if x is None else (x,) if isinstance(x, str) else tuple(x)


def t_void(S, P, obj, acts, past, info, q, forked=frozenset()):
    """T at q's fork point (CC: "where two changes at one fork point would each be void by voices that signed both
    chains, the chain stands that the members seated at the fork point who signed only one chain built on; where there
    are none, neither is void"). The fork point is q's heads; its members are those seated there. q is void where the
    fork-point members who signed only the other side outnumber those who signed only q's side; equal (none on either
    side included), neither is void. What counts (the fourth attack):
        counted      a member counts for a side only through a counted change it voiced: posts, acknowledgements,
                     content and acceptances count for nothing (MUTATION t_counts_posts: every row's signers count)
        on the side  q's side is q and the counted changes built on it; the other side is the competing line (the
                     changes q is behind, and the changes they name as heads back to the fork point) and the counted
                     changes built on them, never a row a side merely cites (what a row cites is its author's choice:
                     a member is not recruited by being named); a merge of both lines (a change with q and a change q is behind in its
                     past) is on neither
        standing     a voice counts for a side only where the key held, at the fork point, the seat the voice relies
                     on (a member's seat, or for a duty-counted change a duty), or holds it by a change
                     that is neither on q's side nor itself self-forked: a seat from the self-forked side, or from a
                     sibling fork, is no evidence, and a seat granted by the other line's own non-forked change
                     gives standing (MUTATION t_counts_sided_seat: every seat counts; MUTATION t_strict_standing:
                     only a seat held at the fork point)
        beneficiary  a key's yes on an offer seating it counts it for neither (MUTATION t_counts_beneficiary: it does)
    MUTATION t_unread: a self-forked change is void."""
    if "t_unread" in MUT: return True
    qid = q["id"]
    mem = info[qid][1]
    fp = set(q["head"]) | {x for h in q["head"] for x in S.anc.get(h, ())}
    posts = "t_counts_posts" in MUT
    pool = [a for a in P if CP.object_of(a, S.by) == obj] if posts else list(acts)
    rows = [a for a in pool if a["id"] not in fp]
    behind = [c for c in acts if c["id"] != qid and not past(qid, c["id"]) and CP.behind(S, q, c)]
    # the competing line: each change q is behind and the changes it names as heads back to the fork point (a row it
    # merely cites is not on it)
    chain = set()
    todo = [c["id"] for c in behind]
    while todo:
        x = todo.pop()
        if x in chain or x in fp or x not in S.by: continue
        chain.add(x)
        todo.extend(S.by[x].get("head", ()))
    def on_line(a):
        return a["id"] in chain or any(past(c["id"], a["id"]) for c in behind)
    mine = [a for a in rows if (a["id"] == qid or past(qid, a["id"])) and not any(past(c["id"], a["id"]) for c in behind)]
    other = [a for a in rows if a["id"] != qid and not past(qid, a["id"]) and not past(a["id"], qid) and on_line(a)]
    qP = [x for x in P if past(x["id"], qid)]
    held = {}
    def held_fp(sc):
        if sc not in held:
            held[sc] = mem if sc == "member" else members_at(qP, past, obj, q["head"], sc)
        return held[sc]
    def standing(k, a, scs=None):
        """k's voice on a relies on a seat it held at the fork point, or one seated by a change that is neither on q's
        side nor self-forked. A union row's voice relies on the seat of ONE door at a time (`scs`)."""
        if "t_counts_sided_seat" in MUT: return True
        scs = scs or ["duty" if b == "duty" else "member" for b in union_bodies(S, a)]
        if any(k in held_fp(sc) for sc in scs): return True
        if "t_strict_standing" in MUT: return False
        dec = declared(S.by, obj)
        fits = lambda x: x is not None and any(is_duty(x, dec) if c == "duty" else x == "member" for c in scs)
        return any(o.get("kind") == "offer" and fits(o.get("scope")) and k in _tuple(o.get("to"))
                   and o["id"] != qid and not past(qid, o["id"]) and o["id"] not in forked and past(o["id"], a["id"])
                   for o in P)
    def door_voices(a, ks, allv):
        """A union row's voices at the fork: for each door, the keys standing on THAT door's line, kept only where the
        door's count is met with them alone (CC 4.5.13 "either count", judged per door: a standing on one line never
        carries a count on the other)."""
        out = set()
        for d in union_doors_all(S, a):
            vs = {k for k in ks if standing(k, a, [d])}
            if vs and door_met(S, a, d, allv - vs): out |= vs
        return out
    def keys(rs):
        ben = "t_counts_beneficiary" not in MUT
        out = set()
        for a in rs:
            if ben and a.get("kind") == "accept": continue
            ks = (set(info[a["id"]][0]) if not posts and a["id"] in info else {a["signer"], *a.get("cosigners", ())})
            ks -= set(_tuple(a.get("to"))) if ben and a.get("kind") == "offer" else set()
            allv, ks = set(ks), ks & mem
            if union_row(a, S.by) and "union_one_line" not in MUT and "t_counts_sided_seat" not in MUT:
                out |= door_voices(a, ks, allv)
            else:
                out |= {k for k in ks if standing(k, a)}
        return out
    km, ko = keys(mine), keys(other)
    return len(ko - km) > len(km - ko)


def roster_void(S):
    """S'' over the rows S holds, for each room a counted act is over, as if one row had them all in its past: the
    changes a reader's roster leaves out (they neither add nor remove members)."""
    out = set()
    # over the rows concluded for a reader, its line's void is in force (the crate's roster_void reads the same)
    _RVOID.append(frozenset(getattr(S, "_rvoid", frozenset())))
    try:
        for obj in sorted({r["obj"] for r in S.Cs if CP.is_counted_act(r, r.get("obj"))}, key=str):
            out |= void_changes({"id": ("roster", obj), "obj": obj, "kind": "roster"}, S.Cs)
    finally:
        _RVOID.pop()
    return frozenset(out)


def roster_rescued(S):
    """The changes S'' rescues over the rows S holds (rescued_changes), for each room a counted act is over: they name
    a void change as a head and count without it."""
    out = set()
    _RVOID.append(frozenset(getattr(S, "_rvoid", frozenset())))
    try:
        for obj in sorted({r["obj"] for r in S.Cs if CP.is_counted_act(r, r.get("obj"))}, key=str):
            out |= rescued_changes({"id": ("roster", obj), "obj": obj, "kind": "roster"}, S.Cs)
    finally:
        _RVOID.pop()
    return frozenset(out)


def _ack_void(S, a):
    """The counted acts void for a reader's own counted row a (checkpoint.own_line)."""
    P = [q for q in S.Cs if q["id"] in S.anc.get(a["id"], ())]
    # in the rows concluded for a reader, the changes its line voided are left out of its own counted rows too, and the
    # row's own void is read with them (the crate's ack_void reads the same)
    rv = getattr(S, "_rvoid", frozenset())
    _RVOID.append(frozenset(rv))
    try:
        # one rule for bundles and rosters: an acknowledgement settles only if the acknowledged change counts over that
        # acknowledgement row's OWN PAST (its past, the reader's earlier rows and the line they drew), so an explicit
        # `ack` reads S'' over its own past too, over the room it names (checkpoint.own_line asks it)
        obj = a.get("obj") if a.get("obj") is not None else a.get("room")
        return (void_changes(dict(a, obj=obj), P) if obj is not None else frozenset()) | rv
    finally:
        _RVOID.pop()


CP.ACK_VOID = _ack_void


def reader_void(S, own):
    """The counted changes void for reader `own` by its line (checkpoint.void, every row taken as counting)."""
    # every founding record of one key is the one genesis head (one_head_state): the changes built on either are siblings at it
    hm = head_map(S.Cs) if "one_head_unread" not in MUT else {}
    return CP.void(one_head_state(S, hm) if hm else S, CP.EVERY, own)


def reader_ends(S, own):
    """The seat ends behind reader `own`'s line (the Constitution's ruling on H4: a lay-down is a roster change: it
    names the newest counted changes over its room and sits on the reader's line by them): each withdrawal of a seat
    over a community whose newest named counted changes (its room's founding row where it names none) are all strictly
    in the past of the own heads of a counted act on the reader's line, it not in that act's past (checkpoint.behind,
    sibling-safe). Such an end is no vacancy end for that reader.
    Since the ruling of rc24 a holder's own end is never behind a line, so this set is empty in every reading a check builds (#220:
    540 readings of the room of check_reader_alike with every signer, target, scope and head of the lay-down, and 2052 readings of
    the election checks, none non-empty); it is read only under the superseded `own_end_behind_line`. The three switches that turned
    its parts off (laydown_off_line, laydown_roster_unread, laydown_ack_unread) are taken out: each changed an answer only beside
    that plant. Searched, not proved."""
    if own is None: return frozenset()
    past = lambda a, b: a in S.anc.get(b, ())
    out, lines = set(), {}
    for w in S.Cs:
        if w["kind"] != "withdraw": continue
        t = S.by.get(w.get("target"))
        room = CP.object_of(t, S.by) if t is not None and t["kind"] in ("offer", "accept") else None
        if room is None or room not in S.by or not community(S.by, room): continue
        # CC 4.5.13 (ruled, pin rc24 0e67aeec): "An end a holder signs of their own seat binds every reader that holds it, whatever head
        # that reader has acknowledged, as a resignation does": a withdrawal signed by the holder, or by a live device of the holder's
        # person, of the holder's own seat is never behind a line (MUTATION own_end_behind_line: it is, as H4 had it)
        if "own_end_behind_line" not in MUT:
            holders = set(t["to"]) if t["kind"] == "offer" else {t["signer"]}
            if signs_as(S.by, lambda x, y: bool(S.C.get(x["id"])) and x["id"] in S.anc.get(y["id"], ()), w, S.Cs) & holders: continue
        if room not in lines: lines[room] = CP.own_line(S, own, room)
        if not lines[room]: continue
        hs = newest(tuple(n for n in w["names"] if n in S.by and change(S.by[n], room, S.by)), past) or (room,)
        # behind the line, and in the past of none of its acts: an act on the line built on it (an opening's seating
        # the reader acknowledged) brings it onto the line
        if any(CP.behind(S, dict(w, head=hs), c) for c in lines[room]) and not any(w["id"] in S.anc[c["id"]] for c in lines[room]):
            out.add(w["id"])
    return frozenset(out)


def held_pairs(S):
    """The concurrent founders' amendments the rows S holds (CC 2.7.8's wait, read for the reader holding them): pairs
    of concluded record versions seating founders over one room, neither in the other's past, with no record version
    of that room naming both. (a, b, the keys the two seat, the room)."""
    vs = [q for q in S.Cs if q["kind"] == "offer" and q.get("conf") == "group" and q.get("scope") == "record"
          and q.get("obj") is not None]
    seating = [q for q in vs if role_of(q) == "founder" and q.get("to")]
    if len(seating) < 2: return frozenset()
    past = lambda a, b: a in S.anc.get(b, ())
    return frozenset((a["id"], b["id"], frozenset(a["to"]) | frozenset(b["to"]), a["obj"])
                     for i, a in enumerate(seating) for b in seating[i + 1:]
                     if a["obj"] == b["obj"] and not past(a["id"], b["id"]) and not past(b["id"], a["id"])
                     and not any(q["obj"] == a["obj"] and past(a["id"], q["id"]) and past(b["id"], q["id"]) for q in vs))


def reader_rivals(S, own):
    """The rival self-roster foundings for reader `own` (the ruling on one self roster per identity): of an identity's
    foundings held, the one the reader's LINE takes up (checkpoint.takes_up) is its roster, and the others are rivals
    for it. Where the line takes up neither or both, none is chosen: the reader waits (rosters_of). Read only under
    the plant `two_records_two_rosters` (the reading before the one genesis head, 0.8.1): by default nothing is read, so no
    second break can be planted on it (#220: `rival_line_unread` is taken out)."""
    if own is None or "two_records_two_rosters" not in MUT: return frozenset()
    mine = {}
    for g in S.Cs:
        if is_self_founding(g): mine.setdefault(g["signer"], []).append(g)
    out = set()
    for fs in mine.values():
        if len(fs) < 2: continue
        # each own row only where the reader's key stands by the key view (K1 on the person lane: a thief's row with
        # the stolen key seeds no line; MUTATION line_key_end_unread)
        kv = KEY_VIEW[-1] if "line_key_end_unread" not in MUT else None
        ends_ok = (lambda a: kv(a["id"], own)) if kv is not None else None
        t = CP.takes_up(S, own, [f["id"] for f in fs], MUT | CP.MUT, voices, ends_ok)
        if len(t) == 1: out |= {f["id"] for f in fs if f["id"] not in t}
    return frozenset(out)


def rival_row(r, by, rivals):
    """Row r is a rival founding, or built on one: a row over it, or the acceptance or withdrawal of a row over it."""
    if r["id"] in rivals or r.get("obj") in rivals: return True
    for f in ("of", "target"):
        q = by.get(r.get(f))
        if q is not None and (q["id"] in rivals or q.get("obj") in rivals): return True
    return False


def reader_state(S, own, rule=None):
    """The rows concluded again for reader `own`: the changes void for it by its line (over the rows as concluded for
    every reader) are left out of every counting row's fold and heads, so a count that stands for this reader and not
    for a reader with no row is in its roster, and one refused for it is not (CC 2.7.9: "A reader's own acknowledged
    head closes older heads for that reader only"). MUTATION reader_exclusion_unread: the rows as for every reader."""
    if "reader_exclusion_unread" in MUT: return S
    key = (frozenset(id(q) for q in S.rows), frozenset(S.C.items()), own, frozenset(MUT) | frozenset(CP.MUT), id(KEY_VIEW[-1]), id(HELD_RECORDS[-1]))
    got = _READER_MEMO.get(key)
    if got is not None: return got[1]
    RV = reader_void(S, own) if own is not None else frozenset()
    # the concurrent founders' amendments the reader holds are read into every founders' count (C2)
    PR = held_pairs(S) if "wait_reader_unread" not in MUT else frozenset()
    # the seat ends behind its line are no vacancy ends for it (H4, the election)
    RE = reader_ends(S, own)
    # the rival self-roster foundings for it: its line took up another of the identity's
    RR = reader_rivals(S, own)
    if not RV and not PR and not RE and not RR:
        _READER_MEMO[key] = (tuple(S.rows), S)
        return S
    _RVOID.append(frozenset(RV)); _RPAIRS.append(PR); _RENDS.append(RE); _RRIVAL.append(RR)
    try:
        base = rule or (lambda r, P, past: seat_rule(r, P, past))
        # a roster merge is concluded as for every reader: its count is on each named tip, reader-independent, and a
        # tip the reader holds void does not block it (MUTATION merge_tip_reader: concluded again for the reader, its tips read under its void)
        rl = (lambda r, P, past: bool(S.C.get(r["id"])) if is_merge(r) and "merge_tip_reader" not in MUT
              else base(r, P, past))
        R = CK.concluded(CK.kept(list(S.rows)), rl)
    finally:
        _RVOID.pop(); _RPAIRS.pop(); _RENDS.pop(); _RRIVAL.pop()
    R._reader, R._rvoid, R._paired = own, frozenset(RV), True
    _READER_MEMO[key] = (tuple(S.rows), R)
    return R


_READER_MEMO = {}


def members_at(P, past, obj, heads, scope="member"):
    """The live `scope` seats over obj at the newest of the heads named (seats_at)."""
    if "meet_tips" in MUT: return _members_meet(P, past, obj, heads, scope)
    Q = seats_at(P, past, obj, heads)
    return frozenset() if Q is None else Q.holders(scope, obj)


def placed_at(P, past, obj, heads, scope, kind=None):
    """The holders of `scope` over obj at the heads whose seat is a MACHINE's place: the row that gave the seat is the key's own word of `kind`
    (or of any kind) or has it in its past (KEY_KIND.md 5a to 5c; Seats.placed)."""
    if "meet_tips" in MUT: return frozenset()
    Q = seats_at(P, past, obj, heads)
    return frozenset() if Q is None else Q.placed(scope, obj, kind)


def _with_first_records(sub, rows, void=frozenset()):
    """`sub` with every first record among `rows` of each list that `sub` holds a first record of. Every first record of one key is the ONE head
    of its list (head_map), so a reading that holds the head holds every first record of it among the rows it is given: the first key's place
    on the list is read from them all (KEY_KIND.md 5d), whichever of them a row names. MUTATION first_records_by_name: only the ones named."""
    if "first_records_by_name" in MUT: return sub
    fams = {founding_family(q) for q in sub} - {None}
    if not fams: return sub
    have = {q["id"] for q in sub}
    return sub + [q for q in rows if q["id"] not in have and q["id"] not in void and founding_family(q) in fams]


def seats_at(P, past, obj, heads):
    """The seats over obj at the newest of the heads named, or None where a head is not held, the changes void for the row being read apart
    (they are no heads): read over the union of the heads' pasts, with the withdrawals of P and the acceptances in P
    that complete a seat placed there. One head reads its own line; several are folded (Seats.tips_fold, the guarded
    fold of CC 2.7.8; MUTATION meet_tips: the keys common to every head, as before the ruling of 2026-11-27)."""
    void = _VOID[-1] | _RVOID[-1]
    hs = tuple(h for h in count_heads(heads, P, past) if h not in void)
    if not hs: return None
    ids = {q["id"] for q in P}
    if any(h not in ids for h in hs): return None
    sub = [q for q in P if q["id"] not in void and any(q["id"] == h or past(q["id"], h) for h in hs)]
    sub = _with_first_records(sub, P, void)
    sub = sub + _windows_beside(P, sub)
    by = {q["id"]: q for q in P}
    # MUTATION lone_landing_all_heads: a family's lone landing seats its person at every head, the earlier ones too
    if "lone_landing_all_heads" in MUT:
        have = {q["id"] for q in sub}
        for q in P:
            if q["kind"] == "landing" and q["id"] not in have and (by.get(q.get("of")) or {}).get("kind") == "proposal":
                for i in CK.ancestors(by, q["id"]) | {q["id"]}:
                    if i not in have and i in by: sub.append(by[i]); have.add(i)
    sids = {q["id"] for q in sub}
    # a self roster's change in the heads' past stands by its answers (quorum_standing), which are after it: the answers
    # the row holds of those changes are read with them (a head is the last landed row, and the row naming it holds the
    # answers that landed it)
    ans = [] if "answers_unread" in MUT else [q for q in P if q["kind"] == "answer" and q["id"] not in sids
                                                and q.get("of") in sids and q["id"] not in void]
    return seats_at_heads(sub, P, past, by, obj, ans)


def seats_at_heads(sub, P, past, by, obj, ans=()):
    """The seats over `sub`, the rows at the heads a row of past P names, WITH the rows of P that end or complete a seat placed there: the withdrawals (a
    leaving, a laying down, a remover's own ending: no counted change, so no head is read through; MUTATION ends_at_heads_unread) and the acceptances that
    complete one (completing). Who signed one of those is read as a reader who holds P reads it (signed_in). The one place the seats at a head are built."""
    sids = {q["id"] for q in sub}
    ends = [] if "ends_at_heads_unread" in MUT else [w for w in P if w["kind"] == "withdraw" and w["id"] not in sids]
    acc = [by[a] for a in completing(sids, P, by, obj, past)]
    if not ends and not acc: return seats_of(sub + list(ans))
    BESIDE.append(signed_in(ends + acc, P, past, by, obj))
    try: return seats_of(sub + ends + acc + list(ans))
    finally: BESIDE.pop()


def _members_meet(P, past, obj, heads, scope="member"):
    """The live `scope` seats over obj, read from the rows in the past of the heads only. Several heads: the
    keys common to all of them (KERNEL.md section 7)."""
    out = None
    by = None
    for h in count_heads(heads, P, past):              # the count is read at the newest heads named
        sub = [q for q in P if q["id"] == h or past(q["id"], h)]
        if not any(q["id"] == h for q in sub): return frozenset()
        sub = sub + _windows_beside(P, sub)
        by = by or {q["id"]: q for q in P}
        m = seats_at_heads(sub, P, past, by, obj).holders(scope, obj)
        out = m if out is None else out & m
    return out or frozenset()


def completing(sub_ids, P, by, obj, past):
    """The acceptances in a counted row's own past P that complete a seat placed at its heads (a seat is two
    consents: the ruling of 2026-11-26 on acceptances, (a)), read with the heads' rows: each signed by the key the
    offer seats (bound (4): never a cosignature, never another key's row), of an offer in the heads' past (bound (1):
    no seat is created from outside the heads), the offer not ended in P (bound (2): a withdrawal of it or of the
    acceptance, a counted removal of the key with the offer in its past, or the key's own end of its stay with the
    offer in its past; bound (3): in a private room a key whose stay ended completes nothing). The leavings in P are
    read with the heads too (members_at). MUTATIONS acceptance_unread; acceptance_ends_unread (an ended offer
    completed)."""
    if "acceptance_unread" in MUT: return []
    stays = None
    out = set()
    for a in P:
        if a["id"] in sub_ids: continue
        if a["kind"] != "accept": continue
        o = by.get(a.get("of"))
        if o is None or o["kind"] != "offer": continue
        if o["id"] not in sub_ids: continue
        # (the acceptance is its person's, from any live device: the keys its signer signed as in its own past)
        for k in sorted(kk for kk in ((a["signer"],) if "reply_by_key" in MUT else person_at_row(P, past, a, a["signer"]))
                        if kk in o["to"]):
            if "acceptance_ends_unread" not in MUT:
                if any(w["kind"] == "withdraw" and w["target"] in (o["id"], a["id"]) for w in P): continue
                if any(u["kind"] == "unseat" and k in u["to"] and u.get("obj") == o.get("obj") and past(o["id"], u["id"])
                       for u in P): continue
                stays = stay_ends(P, by, lambda x, w: x["id"] in by and past(x["id"], w["id"]), held=P) if stays is None else stays
                # the key's own end of its stay ends every seating of it in that scope in the end's past (check_room_keys,
                # a second seat row); in a private room a key whose stay ended completes nothing at all
                private = private_room(by, obj)
                if any(k2 == k and g == obj and (private or past(o["id"], w["id"])) for w, k2, g in stays): continue
            out.add(a["id"])
    return sorted(out)


_SEATS_OF = {}


def forget_memos():
    """Empty the module's memos. They are keyed by the identity of row objects and each entry holds its whole concluded
    state; a checker that reads many arrivals of the same rows (each presenting fresh row objects) calls this between
    them, or the run's memory grows with every arrival."""
    for m in (_READER_MEMO, _VOID_MEMO, _EMEMO, _SEATS_OF):
        m.clear()


def key_record_ended(P, k):
    """The key's own end in a row's past, for its person (ruled on CIRISConstitution#224): the key's own
    revocation in either lane (key_end.revocations, read from key_end.key_ends, the one set of a key's ends; CC
    2.4.1.1: "only the key's own revocation ends its liveness") is in P (the row's concluded past). Rotations and
    the roster's voids are the roster's to settle. The key record's stated end is read against the key's own instant on
    the key's own rows (key_end.covers, the half-open end), never here: no foreign clock is read."""
    if "person_end_unread" in MUT: return False                    # MUTATION: the key's own end is not read
    # the key's own revocations among its ONE set of ends (key_end.revocations over key_ends: either lane), over P
    return key_revoked(P, k)


def key_revoked(P, k, t=None):
    """THE ONE REVOCATION READING over the rows P, for every owner and holder reading (live_owner, live_binding,
    nodes_of, live_holders, live_roster, members_at_row; key_end.revoked_at in the crate): the key's own revocations
    among its ends in either lane (key_end.revocations). A key-lane revocation takes effect at its `revoked_after`: at an
    instant `t` before it the key is still live; with no instant any revocation counts. A seat-lane revocation states no
    bound and counts at any instant. MUTATION revoked_after_unread: a key-lane revocation counts at any instant."""
    import key_end as _KE
    P = list(P)
    return any(e["kind"] == "unseat" or t is None or "revoked_after_unread" in MUT or e["ra"] is None or t >= e["ra"]
               for e in _KE.revocations(CK.State(P, {q["id"]: True for q in P}), k))


def evicted_from(S, rid, g, k):
    """Rule 4 for an eviction concurrent with the row: an eviction of k from self roster g (a counted unseat of its own
    scope over g) that concluded, neither in the row's past nor having the row in its own, counts at its own head and
    is out of force from that head on: the key is out for a row that has every head the eviction names in its past."""
    if "concurrent_eviction_unread" in MUT: return False          # MUTATION: a concurrent eviction is not read
    anc = S.anc[rid]
    landed = landed_evictions(S, S.Cs) if "landed_eviction_unread" not in MUT else []
    hm = head_map(S.Cs)                                  # every founding record of a key is one head: an eviction over either is over it
    for e in list(S.Cs) + landed:
        if e["kind"] != "unseat" or hm.get(e.get("obj"), e.get("obj")) != hm.get(g["id"], g["id"]) or e.get("scope") != g["scope"] or k not in e["to"]: continue
        if e["id"] in anc or rid in S.anc[e["id"]]: continue       # in the row's past (read by the walk), or after it
        # a self roster's eviction concluded as a proposal counts as one only where it stands at the reading (landed:
        # quorum_standing); an unlanded one cuts nothing, concurrent or not (0.6.12)
        if self_roster_change(e) and "answers_unread" not in MUT and e["id"] in S.C and not stands(S, e["id"]): continue
        heads = e.get("head", ())
        if heads and all(h == rid or h in anc for h in heads): return True
    return False


_NOT_REFS = frozenset(("id", "kind", "signer", "to", "cosigners", "members", "scope", "family", "conf", "policy", "room",
                       "author", "counted", "role", "says", "held_first"))


def founding_family(g):
    """The family of a founding record of a self: the key that signed it, what it founds (a person's roster, `self`, or a
    voice's room keys, `voice`: apart, CC 3.1.3.2) and its room (a voice's records name its one room; a person's none). Every
    record of one family is the ONE genesis head of that key's roster (CC 2.4.1.1 "Which record begins a self": the first
    record or a renewal of the same key that supersedes its own earlier record; the Constitution session, 2026-12-18)."""
    if not is_self_founding(g): return None
    if "self_voice_counted_together" in MUT:    # MUTATION: a key's self and voice foundings counted as one family, whatever the room
        return (g["signer"], "self", None)
    return (g["signer"], KINDS.get(g.get("scope")), g.get("room"))


def head_map(P):
    """id of a founding record -> the id of its genesis head, over the rows P: the least id of its family held (an
    order-free choice of a NAME only: the records stay distinct rows, both admitted and citable; the roster readers read
    every record of a family as the one head). Only families of two or more records appear. A reading, never a pick of
    which record seats: every record's binds are read at the one head."""
    fam = {}
    for g in P:
        f = founding_family(g)
        if f is not None and all(x["id"] != g["id"] for x in fam.get(f, ())): fam.setdefault(f, []).append(g)
    if "two_records_two_rosters" in MUT: return {}
    if "renewal_not_genesis_head" in MUT:       # MUTATION: a renewal (a record naming an earlier record of its key) is no genesis head
        for f, gs in list(fam.items()):
            ids = {g["id"] for g in gs}
            fam[f] = [g for g in gs if not (set(g.get("names") or ()) & ids)]
    out = {}
    for gs in fam.values():
        if len(gs) > 1:
            h = min(g["id"] for g in gs)
            for g in gs: out[g["id"]] = h
    return out


def _reread(v, ids, skip_last_of_seat=False):
    """v with every id in `ids` (a dict) replaced by what it maps to: a name, a head, an object, a slot's object."""
    if isinstance(v, str): return ids.get(v, v)
    if isinstance(v, (tuple, list)):
        if v and v[0] == "seat" and len(v) == 4: return v[:3] + (ids.get(v[3], v[3]),)
        return type(v)(_reread(x, ids) for x in v)
    return v


def head_past(rows):
    """The rows by id with a founding record of a key that has several (head_map) naming nothing: a genesis head has no past
    (CC 2.4.1.1), so the rows a renewal names are not in the past of a row naming it. None where no key has several records."""
    gs = [g for g in rows if is_self_founding(g)]
    if len(gs) < 2: return None
    hm = head_map(gs)
    if not hm: return None
    return {r["id"]: (dict(r, names=()) if r["id"] in hm and r.get("names") else r) for r in rows}


CK.HEAD_PAST[0] = head_past


def one_head_state(S, hm):
    """The state S as a roster reader reads it: every founding record of one key named by its genesis head (head_map), the other
    records of the family read as that head (a row naming either reads the same), and the head naming nothing (it has no past).
    The rows of S are untouched (each record is admitted alone and concludes as its own row); this is the copy a roster is
    read from."""
    rows = []
    family = {}
    for rid, h in hm.items(): family.setdefault(h, []).append(rid)
    for r in S.rows:
        if hm.get(r["id"], r["id"]) != r["id"]: continue
        if r["id"] in family:
            # the head stands for every first record of the list, so it carries what EVERY one of them says of the first key: its kinds are
            # those each record gives (the record is the key's word, or has it in its past), and it is an agent's voice's only where each
            # is (KEY_KIND.md 5d: "of several first records one without the word is enough" for a person's list). Without this the one
            # record with the least id would decide. MUTATION head_record_types: that record alone
            if "head_record_types" not in MUT:
                recs = [S.by[f] for f in family[r["id"]]]
                r = dict(r, _family_kinds=frozenset.intersection(*(kinds_at(S, f["id"], r["signer"]) for f in recs)),
                         _family_agent_voice=all(agent_voice_founding(f) for f in recs))
        if any(_reread(v, hm) != v for kk, v in r.items() if kk not in _NOT_REFS):
            r = dict(r, **{kk: _reread(v, hm) for kk, v in r.items() if kk not in _NOT_REFS})
            if r.get("names"): r["names"] = tuple(n for n in r["names"] if n != r["id"])
        # the head of a family of several records names nothing here, as in every other reading of it (head_past: "a genesis head has no past",
        # CC 2.4.1.1). The record with the least id may be a later one that names rows of its own list, and those have the head in THEIR past
        # (0.16.3: it kept its names, and a reading of such a list did not end)
        if r["id"] in hm and r.get("names"): r = dict(r, names=())
        rows.append(r)
    # (no add under a voice is dropped here any more. The reading of 2026-12-18 dropped every add under a voice that ANY held first record typed
    # an agent's; by KEY_KIND.md 5d a voice has a person's list where one first record of it is no word of its first key, and an add under a
    # voice whose every first record says agent concludes nothing in the first place: is_agent_voice, read by the rule over the add's own past)
    T = CK.State(rows, {r["id"]: S.C.get(r["id"]) for r in rows})
    for a in ("_reader", "_rvoid", "_paired"):
        if hasattr(S, a): setattr(T, a, getattr(S, a))
    T._raw, T._hm = S, hm                   # the rows as held: a later first record is still a ROW of its key (window.outcome's silence)
    return T


LISTS_ONLY = [False]      # the seat build asks whose a duty seat is: a list is read from its own rows, and no room's (the build of a room is no input to it)


def without_rooms(P):
    """P less the rows over a room (a community, a family, an affiliation, an infrastructure community): what a person's list is read from."""
    by = {q["id"]: q for q in P}
    return [q for q in P if kind_of(by, q.get("obj")) in SELF_KINDS or kind_of(by, q.get("obj")) is None]


def rosters_of(P, k, keep=lambda g: True):
    """The self rosters k holds a live seat of over P (a row's concluded past), in their own scope: their ids, sorted.
    `keep(g)`: a self roster still in play (person_of's rule 4). A key that revoked itself is in none."""
    if key_record_ended(P, k): return []
    # a change void for the reader by its line (reader_void: a sibling of a head whose successor the reader holds in force and has
    # acknowledged, CC 3.3.6.4 and CC 2.7.9) adds no key to the roster it reads (MUTATION reader_void_roster_unread: it does)
    if _RVOID[-1] and "reader_void_roster_unread" not in MUT: P = [q for q in P if q["id"] not in _RVOID[-1]]
    by = {q["id"]: q for q in P}
    selves = [g for g in P if g["kind"] == "offer" and g.get("obj") == g["id"] and in_this_place(g)
              and (kind_of(by, g["id"]) in SELF_KINDS or "person_any_kind" in MUT)]   # MUTATION person_any_kind: any group
    # one self roster per identity (G1, as ruled): a reader's roster for an identity is the founding its LINE takes up
    # (reader_rivals: the other foundings, and every row over them, conclude nothing for that reader, so they are not
    # in P). Two foundings by one identity still in P are held by a reader whose line takes up neither (a fresh
    # reader) or both: it waits and never picks, and neither is that identity's roster (MUTATION rival_roster_kept)
    if "two_records_two_rosters" in MUT:           # the retired reading: two records of one key are two rosters, a rival that waits
        n = {}
        for g in selves: n[g["signer"]] = n.get(g["signer"], 0) + 1
        selves = [g for g in selves if n[g["signer"]] == 1]
    if "person_evict_unread" in MUT:                              # MUTATION: an admission in the past is enough
        return sorted({g["id"] for g in selves if any(q["kind"] == "offer" and q.get("obj") == g["id"] and k in q["to"]
                                                      for q in P)})
    # (the seats of LISTS are wanted, and a list is read from its own rows. What the build reads of rooms on the way nobody uses, so it reads each act there by
    # its own past alone, _DEEP: read from everything held, a lone removal's receipt would ask who is a person again, over these same rows, without end)
    deep, _DEEP[0] = _DEEP[0], True
    try: Q = seats_of(without_rooms(P) if LISTS_ONLY[-1] else P)
    finally: _DEEP[0] = deep
    # (a key whose place on the list is a machine's, its adding row being its word or having it in its past, is none of the list's person's
    # keys: KEY_KIND.md 5c. MUTATION agent_speaks: it is)
    person_place = lambda g: not _list_kinds(Q, g, k)
    return sorted({g["id"] for g in selves if k in Q.holders(g["scope"], g["id"]) and person_place(g) and keep(g)})


def _list_kinds(Q, g, k):
    """The kinds of key k's place on the list g (Seats.kinds_of). MUTATIONS agent_speaks (no place on a list is a machine's), node_speaks (a
    node's place on a list is read as a person's: the reading before 0.16.3)."""
    if "agent_speaks" in MUT: return frozenset()
    kinds = Q.kinds_of(g["scope"], g["id"], k)
    return kinds - {"node"} if "node_speaks" in MUT else kinds


def machine_placed(P, k):
    """Key k holds a live place on a list over P, and every such place is a machine's (KEY_KIND.md 5c, 5d): it is its own key, no voice and no
    key of the list's person."""
    by = {q["id"]: q for q in P}
    Q = seats_of(P)
    on = [g for g in P if g["kind"] == "offer" and g.get("obj") == g["id"] and kind_of(by, g["id"]) in SELF_KINDS and in_this_place(g)
          and k in Q.holders(g["scope"], g["id"])]
    return bool(on) and all(_list_kinds(Q, g, k) for g in on)


def person_in(P, k, keep=lambda g: True):
    """The person key k is over P (a row's concluded past) alone: person_of with no rule 4 (a conclusion reads its
    row's past only; a concurrent eviction is no part of it). `keep(g)`: a self roster g still in play (person_of's
    rule 4). The person is named by its identity key (person_key: the genesis key that signed its rosters' founding
    records). None for no person or two."""
    hit = rosters_of(P, k, keep)
    # a key whose every place on a list is a machine's (an agent's voice's own room key; a key added by a row with its word in its past) is
    # its own key, as _rep reads it: no key of the list's person, and never nobody (KEY_KIND.md 5c, 5d; MUTATION agent_speaks reads no such place)
    if not hit and "agent_speaks" not in MUT and machine_placed(P, k): return k
    # a person is its IDENTITY key (the self roster's object is the identity key, never one roster row or one key
    # record): two rosters founded by one genesis key are one person (MUTATION genesis_unread: each roster a person)
    names = sorted(set(hit)) if "genesis_unread" in MUT else sorted({person_key(P, g) for g in hit})
    if len(names) == 1 or ("person_first" in MUT and names): return names[0]   # MUTATION person_first: the first
    return None


def person_of(S, rid, k, place=ANY):
    """The person key k is at row rid, as a function of rows (ruled on CIRISConstitution#224), with no instant: the
    self roster (an object of kind `self`: a person's own key roster, or a voice's room keys in a private room) where,
    in the row's own past, k is the genesis key (it signed the founding record) or was seated by a counted addition
    (an `identity:occurrence` that landed, self_roster_add), no eviction of it has landed (self_roster_evict), and
    an eviction concurrent with the row follows rule 4 (evicted_from); and the key's own revocation is not in the
    row's past (key_record_ended). The answer is the person's IDENTITY key (the self roster's object is the identity
    key, the genesis key that signed the founding record, never one roster row or one key record), so two rosters
    founded by one genesis key are one person. None where no self roster has k live there, or where rosters of
    several identity keys do (two persons is none, as two owners are). A count is then over persons: one voice,
    however many live keys sign (persons_of)."""
    if not S.C.get(rid): return None
    anc = S.anc[rid]
    P = [q for q in S.Cs if q["id"] in anc]
    # MUTATION counts_take_author_end: the party of a counted voice reads the authored-row ends too (M10.10)
    with in_place(place):
        return person_in(P, k, keep=lambda g: not evicted_from(S, rid, g, k)
                         and not ("counts_take_author_end" in MUT and author_unreached(S, rid, k)))


def key_evictions(S, k):
    """The concluded evictions of key k from a self roster that have landed (rule 4's own set: evicted_from reads these):
    an unseat of k over a self roster, in the roster's own scope; a counted one only where it stands at the reading."""
    landed = landed_evictions(S, S.Cs) if "landed_eviction_unread" not in MUT else []
    out = []
    for e in list(S.Cs) + landed:
        if e["kind"] != "unseat" or k not in e["to"]: continue
        g = S.by.get(e.get("obj"))
        if g is None or g["kind"] != "offer" or g.get("obj") != g["id"] or kind_of(S.by, g["id"]) not in SELF_KINDS \
                or e.get("scope") != g.get("scope"): continue
        if self_roster_change(e) and "answers_unread" not in MUT and e["id"] in S.C and not stands(S, e["id"]): continue
        if "stranger_evicts" not in MUT and not list_had(S, e, k): continue
        out.append(e)
    return out


def list_had(S, e, k):
    """The list that removal `e` is over HAD key k: k took a place on it, by a row that does not come after e. "The roster that seats it revokes it by its count"
    (CC 2.4.1.1, "Three may revoke a key, and no other"). So a list that never had a key ends nothing of it, whatever its own count says: not the key's word, not its
    leaf in a call group, and not what it owns. An addition beside the removal is one the removal ends (a merge keeps the key off the list). A place that a rotation hands on
    is one the list gave: its void of a rotation ends the key that was rotated into. MUTATIONS stranger_evicts; rotated_place_unread; had_after_counts (a place the
    list gives the key after e is one it had)."""
    return _list_had_in(S.Cs, S.by, lambda a, b: a in S.anc[b], e, k)


def key_revocations(S, k):
    """The concluded revocations of key k, either form (key_end.revocations: a key-lane revoke row, a registered
    self-unseat)."""
    import key_end as _KE
    return list(_KE.revocations(S, k))


def end_reaches(S, e, rid):
    """The end e of a key's voice reaches the row rid: rid is among e's ancestors, or e names it in `trusted_through`
    (the row `tt` of e, "the last rows of the revoked key held good"; a named row's own past is among e's reach, the
    `prev` chain). The end row itself is its own. MUTATION trusted_through_ignored: only e's ancestors."""
    return end_reaches_in(S.by, lambda a, b: a in S.anc.get(b, ()), e, rid, e.get("tt", ()))


def end_reaches_in(by, past, e, rid, tt=None):
    """THE ONE READING of what an end of a key reaches (R3 of PERSONS_AND_DEVICES.md), for a voice on a row and for an act
    alike: row `rid` is in the past of the end's REQUEST, or the request names it in `trusted_through`, with what is in its
    past. The request of a one-day removal is its proposal: the waiting row and the landing add nothing, so an act the key
    signs while the day runs is not reached by a landing that has seen it. Any other end is its own request. MUTATIONS
    trusted_through_ignored; end_reach_at_landing: the landing's own past is read."""
    row = by.get(e["id"], e)
    q = by.get(row.get("of"), row) if row["kind"] == "landing" else row
    if tt is None:
        tt = holds_good(row, q)
    frm = row if "end_reach_at_landing" in MUT else q
    if rid in (row["id"], q["id"]) or past(rid, frm["id"]):
        return True
    return "trusted_through_ignored" not in MUT and any(t == rid or past(rid, t) for t in tt)


def first_key_of(by, obj):
    """The first key of a person's list (D9): the founding row's signer; for a voice's list of room keys its first key.
    MUTATION first_key_readded: none, a removed first key can be added back."""
    f = by.get(obj)
    if f is None or "first_key_readded" in MUT or kind_of(by, obj) not in SELF_KINDS: return None
    return f["signer"] if kind_of(by, obj) == "self" else (tuple(f.get("to") or ()) or (None,))[0]


def voice_own_ends_in(P, by, before, k):
    """The ends of key k's seat in a voice by its OWN withdrawal (CC 3.1.3.2: "Its seat in the voice is ended by the voice's own count or by the
    key's own withdrawal"), among the concluded rows P, each as a row the way an eviction is one (`id`, `obj` the voice, `scope` the seat's):
    the withdrawal w of an offer that seats k over a voice (w.target, or its own record, own_record_seat) that k's own signing ends (leavers,
    roster_seat_offer: nobody else's withdrawal of it ends it), the offer in w's past (`before(a, w)`). The one reading of such an end: the
    host's list of ends (key_own_ends) and the finality of a room key's seat (_revoked_before) both ask it. MUTATION own_end_unread: none."""
    if "own_end_unread" in MUT: return []
    out = []
    for w in P:
        if w["kind"] != "withdraw" or k not in leavers(by, before, w, P)[0]: continue
        for o in P:
            if voice_seat_offer(by, o, k) and before(o, w) and w.get("scope") in (None, o["scope"]) and (
                    (w.get("target") == o["id"] and not roster_seat_offer(by, o, w["signer"])) or own_record_seat(by, w, o)):
                out.append(dict(w, obj=o["obj"], scope=o["scope"], to=(k,)))
                break
    return out


def key_own_ends(S, k):
    """voice_own_ends_in over the concluded set S, by ancestry."""
    return voice_own_ends_in(S.Cs, S.by, lambda x, y: bool(S.C.get(x["id"])) and x["id"] in S.anc.get(y["id"], ()), k)


def key_list_ends(S, k):
    """The ends of key k that the list it is on gives, for the host's list of what a room's group owes (CC 3.3.6.4, CC 3.1.3.2): the landed
    evictions (key_evictions) and a room key's own withdrawal (key_own_ends). The one reading of "this key's seat was ended by its list
    or by itself" for a leaf, a vouch, a KeyPackage and a Commit's sender."""
    return list(key_evictions(S, k)) + key_own_ends(S, k)


def reseated_before(S, e, rid, k):
    """A later occurrence seats key k again for row rid after the eviction e (CC 2.6.1.7: "A later occurrence of the identity
    that binds the key, in the row's own past, seats it for that row"): a concluded row seating k over e's roster in its scope
    (a counted offer that stands, or a lone addition that landed, at its landing), in rid's own past, with e in its own past.
    Each eviction is judged alone: one that comes after the occurrence still ends the key. A seating that is concurrent with the
    eviction, or before it, does not seat the key again (CC 3.3.6.4). MUTATION reseat_unread."""
    if "reseat_unread" in MUT: return False
    obj, sc = e.get("obj"), e.get("scope")
    # D9: the list's first key is never added back (a new key for the device). A belt: its re-addition never stands (Seats' first_back),
    # so no seat row below re-seats it
    if k == first_key_of(S.by, obj): return False
    mine = S.anc[rid] | {rid}
    seat_rows = [q["id"] for q in S.Cs if q["kind"] == "offer" and q.get("obj") == obj and q.get("scope") == sc
                 and k in q.get("to", ()) and not (self_roster_change(q) and q["id"] in S.C and not stands(S, q["id"]))]
    seat_rows += [L["id"] for L, k2, sc2, obj2 in landed_adds(S, S.Cs) if k2 == k and sc2 == sc and obj2 == obj]
    # MUTATION later_eviction_reseated: a seating before the eviction seats the key again too
    def after(q):
        return e["id"] in S.anc[q] or ("later_eviction_reseated" in MUT and q in S.anc[e["id"]])
    return any(q in mine and after(q) for q in seat_rows)


def key_evicted_at(S, rid, k, evs=None):
    """The key k is ended for the row rid it signed (CC 3.3.6.4 "A device added back": "Where it keeps its key, each row it signs
    after MUST have its new occurrence in its past, by naming under `voice` a head of the roster that seats it again"): some
    landed eviction of k that the reader holds (key_evictions) is not behind a STANDING RETURN in rid's own past (reseated_before:
    a seating that stands, in rid's past, with that eviction in its own past). A return beside the eviction, or one that
    comes before a later eviction, re-seats nothing for that eviction. A row of k whose past names no return after every
    eviction speaks for nobody; the eviction still ends every leaf and vouch from before the return (M10.5). `evs`: the
    evictions to read (default every one held); a reader of a Commit's past passes those held in it. The one reading for a
    vouch's leaf, a KeyPackage's service and a Welcome's device; `key_evictions` stays the whole-key answer (rule 4 of
    person_of reads it with reseated_before). MUTATION evicted_whole_key: any held eviction ends the key whatever follows."""
    evs = key_list_ends(S, k) if evs is None else evs
    if "evicted_whole_key" in MUT: return bool(evs)
    return any(not reseated_before(S, e, rid, k) for e in evs)


def lists_naming(P, k):
    """The persons whose lists of keys name key k in a row of P, landed or not: the key itself for a founding record of its own, and the first key of each list that an
    addition of k is about. The cheap test before a list is read (lists_hold_two, lists_at_row)."""
    by = {q["id"]: q for q in P}
    selfs = {q["id"] for q in P if q["kind"] == "offer" and q.get("obj") == q["id"] and kind_of(by, q["id"]) in SELF_KINDS and in_this_place(q)}
    return {k for g in selfs if by[g]["signer"] == k} | {
        by[q["obj"]]["signer"] for q in P if q["kind"] in ("offer", "open") and q.get("obj") in selfs and k in (q.get("to") or ())}


def lists_hold_two(P, past, rid, k):
    """An AUTHORED act and a key on two persons' lists (CC 4.4.3.30, ruled 2026-12-17: "a roster key speaks for no party where
    two selves' rosters hold it"): whether two persons' lists hold key k for the act on row `rid`, read from every row HELD. A
    list holds k where k has a standing seat on it over the rows held; a list whose removal of k is in the act's OWN past does
    not hold it for that act. A removal beside the act, or after it, frees nothing: otherwise a removal arriving later would give
    a voice to a row that had none. A vote is not read here: it is read in its counted row's own past (R3b), so that a count
    that concluded stays concluded. MUTATION two_lists_by_past: the lists are read from the act's own past alone."""
    if "two_lists_by_past" in MUT: return False
    if "agent_speaks" not in MUT and machine_placed(P, k): return False   # a key whose places on lists are a machine's is its own
    if len(lists_naming(P, k)) < 2: return False                 # (a key that no two lists name is on no two lists: the cheap test first)
    ends = {e["id"] for e in ends_of_key(P, k)}
    rows = [q for q in P if q["id"] not in ends or past(q["id"], rid)]
    return len(persons_named(rows, k)) > 1


def unreached_ends(S, rid, k, own=frozenset()):
    """The ends of key k the reader holds (a landed eviction from a self roster, or a revocation of either form) that do not reach row rid
    (M10.5): the ONE list author_unreached and the single act (single_acts_void) read. `own`: the persons whose lists hold k in the row's
    past; where there is one, the removal of k from ANOTHER person's list is not read here (the two-lists rule reads it, lists_hold_two;
    MUTATION other_list_end_read)."""
    evs = key_evictions(S, k)
    if own and "other_list_end_read" not in MUT: evs = [e for e in evs if person_key(S.Cs, e.get("obj")) in own]
    return [e for e in key_revocations(S, k) if not end_reaches(S, e, rid)] \
        + [e for e in evs if not end_reaches(S, e, rid) and not reseated_before(S, e, rid, k)]


def author_unreached(S, rid, k, own=frozenset()):
    """Some end of key k that the reader holds does not reach row rid (unreached_ends)."""
    return bool(unreached_ends(S, rid, k, own))


def voice_at(S, rid, k):
    """The voice key k speaks as over the concluded rows in rid's causal past, rid itself included (as Persist's
    Reading.person reads it: Persons.voice, rep_of): its person's key, k itself for a key of no roster (an agent's key
    too), None for a key of two persons or one that revoked itself in that past."""
    if not S.C.get(rid): return None
    anc = S.anc[rid]
    P = [q for q in S.Cs if q["id"] in anc or q["id"] == rid]
    room = room_of_row(P, rid)
    return rep_of(P, k, room=room, named=None if room is None else named_by(P, rid, k))


def author_person_at(S, rid, k, kept=None):
    """The party of an AUTHORED row (M10.5, ruled by the Constitution session 2026-12-04, as Persist reads a voice): the
    voice k speaks as in rid's past (voice_at), unless some end of k's voice the reader holds does not reach the row
    (author_unreached): then none. A key with no held end passes through unchanged (a key in no roster reads as itself).
    For a GRANT, a vote, a vouch's link. For a REVOCATION of consent use author_revoker_at (M10.6'); for a COUNT over
    persons, person_of (head-wise rule 4). MUTATION end_in_past_only: the ends unread (the row's past alone);
    softened_revocation_grants: the revocation's reading given to every row (M10.6'). `kept(e)`: the reader's own row has the row in its past and not the end e (single_acts_void)."""
    p = voice_at(S, rid, k)
    if p is None or "end_in_past_only" in MUT or "softened_revocation_grants" in MUT: return p
    if lists_hold_two(S.Cs, lambda a, b: a in S.anc.get(b, ()), rid, k): return None
    anc = S.anc[rid]
    own = frozenset(persons_named([q for q in S.Cs if q["id"] in anc or q["id"] == rid], k))
    # `kept`: an end the reader has acknowledged the row before (the single act's reader, single_acts_void); none for every other caller
    return None if any(not (kept and kept(e)) for e in unreached_ends(S, rid, k, own)) else p


def author_revoker_at(S, rid, k):
    """The party of a REVOCATION of consent an ended key authored (M10.6', CC): the voice k speaks as in the revocation's
    OWN past, the end read not at all. A revocation the end does not reach still blocks, and keeps its person for ONE
    purpose: that person's later grant from a live key, with the revocation in its past, lifts it. It never grants and
    counts as the person for nothing else. A GRANT by the same key is author_person_at's (none where unreached)."""
    return voice_at(S, rid, k)


_SINGLE_BUSY = []     # inside a reading of the single acts: the seats that reading asks for (the evictions it reads) leave it unread


SINGLE_GATE = [True]      # the single act is read by the entry points alone (`roster`: Seats(S), Seats(S, own=..)), as the crate reads it (Seats::new, Seats::for_reader); False: in every Seats
                          # (check_single_act.py's sentence: an inner reading answers alike with and without it)


def single_kind(q, by):
    """What sort of count the counted row q is, for the single act (CC 2.6.1.7, "An eviction ends authority and not authorship": "One count is read as a
    single act and needs the eviction to reach it"; the Constitution session's answers of 2027-01-01 on issue #226, answers 0 and 4), or None for a row that is
    none: "admission" (a seat of a room), "removal" (a counted removal), "record" (a change of the room's policy), "dissolve" (its end), "duty" (a duty's
    conferral or withdrawal), "officer" (an act of an affiliation, counted over its officers). Not one: a founding record (no count is taken at founding, answer 0),
    a row of a person's own list or a voice's list of room keys (each key is a voice there), an election's acceptance, a lift (its voices are the
    objections), and a moderator's lone removal of an agent's key (its own end rule). A row whose kind is in `MUT` as `single_<kind>_unread` is read as none."""
    if q["kind"] != "offer" and q["kind"] != "unseat" or q.get("obj") is None: return None
    if q.get("obj") == q["id"]: return "admission" if "single_founding_read" in MUT else None
    if q.get("conf") != "group": return None
    kd = kind_of(by, q["obj"])
    if kd is None or kd in SELF_KINDS or is_election(q) or reseats(q, by) or q.get("scope") == "act" or agent_removal(q): return None
    if kd == "affiliation": k = "officer"
    elif is_dissolve(q): k = "dissolve"
    elif q.get("scope") == "record": k = "record"
    elif q["kind"] == "unseat": k = "removal"
    elif is_duty(q.get("scope"), declared(by, q["obj"])) or q.get("counted") == "duty": k = "duty"
    else: k = "admission"
    return None if ("single_%s_unread" % k) in MUT else k


def count_person_keys(q, P, past, by):
    """{person: the keys of it that voice on the counted row q}: the persons (persons_of, one voice each) of the row's counted base whose keys sign it,
    with the keys of each that do. The signature of whoever is admitted is no voice (CC 2.6.1.7: "A signature of whoever is admitted or given a duty is no
    voice for this test"). The base is the body the row counts (counted_body), at the heads it names."""
    body = counted_body(q, by)
    if body is None: return {}
    if q["obj"] == q["id"]:           # (read only under MUTATION single_founding_read: the founding record, whose signers are its count)
        return {p: {k} for k in signers(q) for p in (person_at_row(P, past, q, k) - {k} or {k})}
    if "single_first_signer" in MUT: return {q["signer"]: {q["signer"]}}      # MUTATION: the act of its first signer, whoever else signs
    base = count_base(P, past, q["obj"], q.get("head", ()), body)[1]
    vs = voices(q, P) - (frozenset(q.get("to", ())) if q["kind"] == "offer" else frozenset())
    out = {}
    for k in vs:
        for p in persons_of(frozenset((k,)), base, P, q["obj"], room=q["obj"], nears=names_on(q)):
            out.setdefault(p, set()).add(k)
    return out


def kept_by_reader(S, q, own):
    """THE ACT A READER ACKNOWLEDGED (CC 2.6.1.7, "An act a reader acknowledged while the key had its authority stays as that reader kept it"; the
    Constitution session's answer 3): a function of an end e that says whether a row of the reader's own (checkpoint.own_row: its key signed it) is the row
    `q` or has it in its past, with e not in that row's past. The reader `own` is None for a reader that holds no row of its own (it keeps nothing).
    MUTATION single_reader_unread."""
    if own is None or "single_reader_unread" in MUT: return None
    mine = [a for a in S.rows if CP.own_row(S, a, own) and (a["id"] == q["id"] or q["id"] in S.anc.get(a["id"], ()))]
    return lambda e: any(e["id"] not in S.anc.get(a["id"], ()) or "single_reader_after_end" in MUT for a in mine)


def single_count_keeps(S, q, keys, own=None):
    """THE ONE READING of "is this count met by one person's key alone, and does an end of that key that does not reach it stand" (CC 2.6.1.7; the
    Constitution session's answers of 2027-01-01 on issue #226, answers 1 and 3): the act stands where ONE of the person's keys on the row keeps its
    authority there (author_person_at: every end of the key the reader holds reaches the row, or the reader's own row has the row in its past and not the
    end, kept_by_reader). A second live key of the person on the row holds it. MUTATIONS single_every_key (every key of the person on the row must keep
    it), single_live_unread (the keys are not asked: the row stands)."""
    if "single_live_unread" in MUT: return True
    kept = kept_by_reader(S, q, own)
    held = [author_person_at(S, q["id"], k, kept) is not None for k in keys]
    return all(held) if "single_every_key" in MUT else any(held)


def single_acts_void(S, Cs, C, V=frozenset(), own=None):
    """The rows that concluded and have no authority, for the reader `own`, because the count was met by ONE person's key alone and an end of that key
    the reader holds does not reach the row (CC 2.6.1.7: "One count is read as a single act and needs the eviction to reach it. It is the count in which no
    voice but the ended key's is counted, whether it was met at once or landed after a window"; the Constitution session's answers of 2027-01-01 on issue
    #226). The count rows are single_kind's; a family's lone admission that landed after its window is the proposer's alone (the joiner's yes is no voice).
    Read with the persons and the ends of S: the keys of the person on the row, one of which keeps the row where an end does not reach it
    (single_count_keeps). Only a row some key of its person has an end to: no such end is held, none is void. The rows built on one are void with it
    by the caller (they count while it does: a live key of the person signs the same row again and all counts). MUTATION single_act_unread: none is."""
    if "single_act_unread" in MUT or _SINGLE_BUSY: return frozenset()
    ended = {k for x in Cs if x["kind"] in ("unseat", "revoke", "open", "landing") for k in
             (tuple(x.get("to") or ()) + (x["key"],) if x["kind"] == "revoke" else tuple(x.get("to") or ()) + ((x["target"],) if x.get("target") else ()))}
    if not ended: return frozenset()
    by = S.by
    past = lambda a, b: a in S.anc.get(b, ())
    out = set()
    _SINGLE_BUSY.append(1)
    try:
        for q in Cs:
            if q["id"] in V or not C.counts(q): continue
            if q["kind"] == "landing":
                p = by.get(q.get("of"))
                if q.get("says") != "landed" or p is None or not family_proposal(p, by) or "single_landing_unread" in MUT: continue
                keys = {p["signer"], q["signer"]}
                P = [x for x in Cs if x["id"] in S.anc[q["id"]]]
                people = {}
                for k in keys:
                    for pp in person_at_row(P, past, q, k) - {k} or {k}: people.setdefault(pp, set()).add(k)
            else:
                if single_kind(q, by) is None: continue
                P = [x for x in Cs if x["id"] in S.anc[q["id"]]]
                people = count_person_keys(q, P, past, by)
                if "single_by_key" in MUT: people = {k: {k} for ks in people.values() for k in ks}    # MUTATION: two keys of one person are two voices, no single act
            if len(people) != 1: continue
            keys = next(iter(people.values()))
            if not keys & ended: continue
            if not single_count_keeps(S, q, keys, own): out.add(q["id"])
    finally:
        _SINGLE_BUSY.pop()
    return frozenset(out)


_PERSON_IN = {}


def person_key(P, g):
    """The key a person is named by in a room: its self roster's genesis key, the key that signed the roster's
    founding record (CC 3.1.3.2: "a voice is named by the identity reference of its first room key"; a fedID by its
    genesis key, CC 3.3.6.4)."""
    row = next((q for q in P if q["id"] == g), None)
    return None if row is None else row["signer"]


def registered_agents(P):
    """The keys that have an `agent` word among the rows P (word_of): what a caller reads that hands in a placing row with its past, and what a
    host fills `WithdrawRow.agent` from with agent_keys. A seat's kind is asked of the seat (Seats.kinds_of), never of this. MUTATIONS
    agent_by_seat_only (no word is read), agent_voice_counted (an agent voice's first record is no word here)."""
    if "agent_by_seat_only" in MUT: return frozenset()
    out = set()
    for q in P:
        w = word_of(q)
        if w is not None and "agent" in w[1] and not ("agent_voice_counted" in MUT and q.get("obj") == q["id"]): out.add(w[0])
    return frozenset(out)


def agent_places(P, room=None):
    """The keys that hold an agent's PLACE over `room` (over any object where None) in the seats over P: an `agent` seat, or a seat that a row with
    the key's `agent` word in its past gave (KEY_KIND.md 5a). A key is asked in the room that is read: it can be a person's in another."""
    return frozenset(x["k"] for x in seats_of(P).recs
                     if (room is None or x["obj"] == room) and (x["scope"] == AGENT or "agent" in x.get("kinds", ())))


def agent_keys_of(P, seated):
    """THE ONE AGENT RECOGNITION as keys: the keys of `seated` ((key, scope) pairs) holding an agent seat over any room,
    and the keys P registers as agents (registered_agents). Every agent reading reads it; a caller's WithdrawRow.agent
    is filled from it (or from agent_keys), never from a test of its own."""
    return frozenset(k for k, sc in seated if sc == AGENT) | registered_agents(P)


def agent_keys(P):
    """The keys of AI agents over P (CC 4.5.4: "It is in no count and in no base of any count"): an agent seat over any room, or an agent
    registration, whatever scope the key was admitted under. They are in no count and never speak for a person."""
    return agent_keys_of(P, ((x["k"], x["scope"]) for x in seats_of(P).recs))


def statement_voice(P, kid, iss, own_row=False):
    """What a statement speaks for, given the identity it signed as (CC 2.6.1.7: "A statement's key MUST be a key of its `iss`"; a key that a live occurrence of an
    identity binds MUST sign as that identity, under its own `kid`; it signs under its own reference on two rows only, its proof of possession on an occurrence row and
    its own revocation of itself). "A producer MUST NOT sign any other statement under such a key's own reference. A reader that holds one reads it as it reads a statement
    of the key signed as the identity. Where the key had an identity of its own before it was bound, what it signs under that identity speaks for that identity alone.
    It gives no authority in anything the person has a seat in." (issue #228). So the statement is read by THE SAME function as a row of a room that names its signing key
    (lists_at_row, KEY_IN_ROOM.md 2a rule 1): by the first of the key's own record in the row's past, a list that names the key there, a record only held, a list only held.
    `P`: the rows of the statement row's own past, the row included; `kid` the statement's key; `iss` the identity it signed as (equal to `kid` where it signed under its own
    reference); `own_row`: the row is one of the two rows a seated key signs under its own reference. The answer is (tag, party): ("speaks_for", p): the person whose list
    has the key, or the key itself (its own identity, or on no list); ("kid_not_of_iss", None): `iss` is not `kid` and `kid` does not speak for `iss` over `P`;
    ("seated_key_signs_as_itself", None): `iss` is `kid` and two other persons' lists have it, and the row is not one of the two: nobody's; ("own_row", None): a key that speaks for
    another party (or two) signing as itself on one of the two, read in its role and no voice of that party; ("no_voice", None): `kid` has no voice over `P` (a revoked key, an
    agent's key, an evicted first key), whatever `iss`. MUTATIONS as_itself_unread (a statement of a key that a list has, signed under its own reference, is nobody's: up to 0.20.0),
    as_itself_own_party (it speaks for the key itself), own_row_unread (the two rows are not told apart), iss_unread (any `iss` is admitted), statement_by_every_list (no list is left
    out: a key of one list that names no other keeps the answer, a key of two lists is nobody's whichever `iss`)."""
    v = rep_of(P, kid)
    two = v is None and len(persons_named(P, kid)) > 1 and not key_record_ended(P, kid)
    if v is None and not two: return ("no_voice", None)
    if iss != kid and "iss_unread" in MUT: return ("speaks_for", iss)
    if "statement_by_every_list" in MUT: L, x = P, v
    else:
        L, _ = lists_at_row(P, P, kid, iss)
        x = _past_rep(L, kid) if len(L) < len(P) else v
    if "as_itself_unread" in MUT and iss == kid and v != kid and not own_row: return ("seated_key_signs_as_itself", None)
    if x is not None and x == iss: return ("speaks_for", iss)
    if iss != kid: return ("kid_not_of_iss", None)
    if own_row and "own_row_unread" not in MUT: return ("own_row", None)
    if "as_itself_own_party" in MUT and x is not None: return ("speaks_for", kid)
    if x is not None: return ("speaks_for", x)
    return ("seated_key_signs_as_itself", None)


LINKS = [None]   # the device links a conclusion rule may read beside the row's past: None, the past alone (as before)


def links_of(S):
    """What concluded_linked reads of the set S concluded without links: the rows its device links are read from (the ends among them are read by nobody for the key
    they end: rep_of, ends_of_key; a device list's own rows are counted by key and need no link, so S holds them all), and what concluded."""
    return tuple(S.Cs), frozenset(q["id"] for q in S.Cs)


_CHANGES = ("offer", "unseat", "withdraw", "landing")


def built_on(r, by):
    """The rows `r` builds on among `by`: its heads and the row it acts on (target, of, receipt), and what those build on in
    turn. A row in a head's past that the head does not build on is not among them: its writer may only have seen it."""
    out, st = set(), [r]
    while st:
        q = st.pop()
        hs = q.get("head") or ()
        for x in ((hs,) if isinstance(hs, str) else tuple(hs)) + tuple(q.get(f) for f in ("target", "of", "receipt")):
            if isinstance(x, str) and x in by and x not in out:
                out.add(x)
                st.append(by[x])
    return out


def linked_rule(rule, links):
    """`rule` where the device links the reader holds count (R3), so that a link that arrives adds conclusions and takes none:
    a row that concluded without links stays concluded; any other is asked with the links beside its past. Of its past it
    reads everything but a CHANGE of who holds what (an offer, an end, a withdrawal, a landing) that concludes by a link alone
    and that it does not build on (built_on). Such a change, merely seen, does not count against it: its writer may not have
    held the link, and the two stand as if neither had seen the other. MUTATIONS links_take: the first pass is not kept;
    links_seen_read: every row of the past is read; links_head_past_read: every row in the past of what it builds on is."""
    rows, first = links
    def r2(r, P, past, *a):
        if r["id"] in first and "links_take" not in MUT: return True
        if "links_seen_read" not in MUT:
            on = built_on(r, {q["id"]: q for q in P})
            P = [q for q in P if q["id"] in first or q["kind"] not in _CHANGES or q["id"] in on
                 or ("links_head_past_read" in MUT and any(past(q["id"], h) for h in on))]
        LINKS.append(rows)
        try:
            return rule(r, P, past, *a)
        finally:
            LINKS.pop()
    return r2


def concluded_linked(kept_rows, rule, root=None):
    """The conclusions of `kept_rows` where a rule reads the LINK from a device to its person from everything held (R3 of
    PERSONS_AND_DEVICES.md), though a rule sees a row's past only: concluded once as ever, then with the links that pass holds
    (links_of, linked_rule). No end is handed in: an end in the row's past is in its past, and one beside it is read by the
    reader (act_rows). The answer is a function of the rows held, in any order. MUTATION links_unread: one pass."""
    S = CK.concluded(kept_rows, rule, root)
    if "links_unread" in MUT: return S
    return CK.concluded(kept_rows, linked_rule(rule, links_of(S)), root)


def machine_seated(P, room, k, past=None):
    """Key k HAS been seated in the room `room` as a machine by a row of P: an `agent` seat, or a seat that the key's own word, in the past of
    the row that gives it, makes a machine's place (KEY_KIND.md 5a). P is the past of a row the key signs. Whether or not that seat still stands:
    the seat is read at the row that gave it, so no removal after it is read, and no end of the stay either, whatever its shape: a withdrawal
    of the seating row, a withdrawal of the key's own acceptance, or a resignation (which names no target). Neither a removal nor the key's
    own laying down gives the key a person's voice in that room. A bare `node` seat is another key's row over the key and types nobody
    (the node's consent is not asked); with the key's own `node` word in its seating row's past it is a machine's place. The Constitution's
    reading of 2026-12-31 for CC 4.5.4 ("in no count and in no base of any count") and CC 4.5.13 ("its consent and no voice"): KEY_KIND.md 5b.
    MUTATIONS seated_agent_speaks (no seat is read: the key speaks for the person whose list names it), seated_end_gives_voice (only a seat
    that stands is read: a removal or a withdrawal gives the voice back), seated_resignation_read (only a withdrawal that names the seating
    row is left out, so the key's own resignation, which names none, gives the voice back)."""
    if room is None or "seated_agent_speaks" in MUT: return False
    by = {q["id"]: q for q in P}
    if room not in by or kind_of(by, room) in SELF_KINDS: return False
    # the rows that can have seated it there: the room's founding record and its counted admissions that list the key
    cands = [q for q in P if q["kind"] == "offer" and q.get("obj") == room and k in q.get("to", ())
             and (q.get("conf") == "group" or q["id"] == room)]
    if not cands: return False
    # an ordinary member, answered at once: a machine's seat is of scope `agent`, or its key's own word (or what its held records say, silent_kinds) is there
    if not any(q.get("scope") == AGENT or q.get("held_kinds") for q in cands) and not any(w is not None and w[0] == k for w in map(word_of, P)): return False
    past = past or _past_in(P)
    if "seated_end_gives_voice" in MUT:
        hs = tuple(t["id"] for t in seats_of(P).tips(room))
        return k in agents_at(P, past, room, hs, "member")
    ids = {q["id"] for q in cands}
    # the seat is read at the row that gave it, as that row's own past has it: nothing that is void for the row being judged is read here
    _VOID.append(frozenset()); _RVOID.append(frozenset())
    try:
        for q in cands:
            hs = (q["id"],)
            # no end of the stay is read: a `withdraw` row is read only where it is in the seating row's own past (it is then no end of
            # this seat). Its shape does not matter, nor who signed it
            if "seated_resignation_read" in MUT: P2 = [x for x in P if not (x["kind"] == "withdraw" and x.get("target") in ids)]
            else: P2 = [x for x in P if x["kind"] != "withdraw" or past(x["id"], q["id"])]
            if k in roster_at(P2, past, room, hs, True): return True
            sc = q.get("scope")
            if sc not in (None, AGENT, "member") and k in placed_at(P2, past, room, hs, sc): return True
        return False
    finally:
        _VOID.pop(); _RVOID.pop()


def machine_here(P, near, room, k):
    """THE ONE READING of a key that signs in a room as a machine (KEY_IN_ROOM.md 2a, rule 2): a row in `near`, the past of the row it signs (None: P
    itself), has seated k in `room` as a machine (machine_seated). Every lane asks it here and nowhere else (check_one_reading.py). Such a key is no voice
    and no person there, and its acts are its own. A further key of the agent is not read so yet: it takes the agent's own set, the keys an owner adds to
    it, which this model does not read (KEY_KIND.md 5e)."""
    return room is not None and machine_seated(P if near is None else near, room, k)


def _with_links(P, k):
    """P and the device links held beside it (LINKS), with no end of key k that P does not hold: an end beside a row is the reader's to read."""
    have = {q["id"] for q in P}
    more = list(P) + [q for q in LINKS[-1] if q["id"] not in have]
    gone = {e["id"] for e in ends_of_key(more, k)} - have
    return [q for q in more if q["id"] not in gone]


_BALLOT_VOID = {}


def ballot_void(near):
    """THE CHANGES VOID IN A ROW'S OWN PAST BY ITS OWN ACKNOWLEDGEMENT (READER_KEYS.md, counts): "Any row a member signs over the group acknowledges the counted changes in that row's past"
    (CC 2.7.8), so a vote is read there as a reader that kept a removal in that past reads it: for each counted eviction of a self roster in `near` (the row's own past, and the row), the
    changes void for EVERY key that signed it (reader_void over `near`), and all of those together. A past that holds no eviction voids nothing, so a change made without an eviction is
    never changed by one ("an eviction never changes a count made without it", CC 2.6.1.7). No reader is stated: this is the reading of every reader of the count."""
    key = tuple(sorted(str(q["id"]) for q in near))
    if key not in _BALLOT_VOID:
        if len(_BALLOT_VOID) > 4096: _BALLOT_VOID.clear()
        ends = [q for q in near if q["kind"] == "unseat" and q.get("policy") == "self_roster_evict"]
        out = set()
        if ends:
            S = CK.State(list(near), {q["id"]: True for q in near})
            for e in ends:
                ks = sorted(signers(e), key=repr)
                if ks: out |= set.intersection(*[set(reader_void(S, w)) for w in ks])
        _BALLOT_VOID[key] = frozenset(out)
    return _BALLOT_VOID[key]


def rep_of(P, k, member=False, room=None, near=None, named=None, seat=None, act=False):
    """`_rep_of`, with the row's own acknowledgement read (ballot_void) where the row is a vote of a room read in its own past. MUTATION ballot_ack_unread: it is not."""
    if near is None or room is None or member or act or "ballot_ack_unread" in MUT or not any(q["kind"] == "unseat" for q in near):
        return _rep_of(P, k, member, room, near, named, seat, act)
    v = ballot_void(near)
    if not v - _RVOID[-1]: return _rep_of(P, k, member, room, near, named, seat, act)
    _RVOID.append(_RVOID[-1] | v)
    try: return _rep_of(P, k, member, room, near, named, seat, act)
    finally: _RVOID.pop()


def _rep_of(P, k, member=False, room=None, near=None, named=None, seat=None, act=False):
    """The one voice and one member key k counts as in a count read over P (ruled on CIRISConstitution#224: "one
    voice however many live keys sign", one member however many keys are seated): the key its person is named by
    (its self roster's genesis key, person_key) where k is a live key of exactly one self roster; k itself where k is
    a live key of none (a key that has no roster of its own is its own person). None, no voice and no member: a key
    of two persons; a key that revoked itself (KP6); an agent's key (KP5: never for its owner). A person's genesis key revoking itself ends that key only: its other keys still speak for the person. `member`: the member k counts as in a base,
    where none of those ends a seat: a key of one self roster is its person, any other key itself; `seat`: the room whose seat is asked about, read at the row that
    gives it (_member_rep). Kept per (P, k).
    `room`: the room of the row k signs, where the caller reads a voice, an answer or an act there; `near`: that row's own past, where P holds
    more than it (the links a reader holds beside it). A key that a row of that past has seated in the room as a machine is read as ITSELF
    there, whatever list names it (machine_seated). `act`: the row is an act, no vote (lists_at_row)."""
    import key_end as _KE                                         # its revocations read key_end's planted breaks too
    P_in = P
    if LINKS[-1]:                                                 # inside a rule: the device links the reader holds (R3)
        P = _with_links(P, k)
    # (the key records the reader holds beside P are part of the question: a machine's key is typed by them, machine_key)
    key = (frozenset(id(q) for q in P), k, member, seat, frozenset(MUT), frozenset(_KE.MUT), _RVOID[-1], id(AGENT_HELD[-1]), frozenset(_AK.MUT), PLACE[-1])
    if key not in _PERSON_IN:
        if len(_PERSON_IN) > 4096: _PERSON_IN.clear()       # a bounded memo: each act reads its own set (act_rows), so the keys never repeat
        # (what the persons are built from reads no links: a lone removal in force and two tips beside it ask who is a person again, over the same rows, and
        # with the links beside them that question asks itself without end. The crate's guard is `Links::core`. MUTATION links_read_within: none)
        if "links_read_within" not in MUT: LINKS.append(None)
        try: _PERSON_IN[key] = (tuple(P), _rep(P, k) if not member else _member_rep(P, k, seat))
        finally:
            if "links_read_within" not in MUT: LINKS.pop()
    x = _PERSON_IN[key][1]
    # IN A PRIVATE ROOM each room key of an agent is a voice of its own, admitted and removed by itself (CC 3.3.6): an added key signs there as itself, and is no
    # acceptance or act of another key of the agent. MUTATION agent_private_unread: the added key signs as the agent there too
    if room is not None and x is not None and x != k and "agent_private_unread" not in MUT and any(q["kind"] == "add" for q in P) \
            and private_room({q["id"]: q for q in P}, room) and agent_of_added(P, k) == x:
        x = k
    # the VOICE of such a key is the key itself. The BASE is still read by the list (`member`): a seat that key holds in a person's place
    # counts as its person's, one member with the person's own seat, and the person speaks for it under another key. So the key casts
    # no vote of its own for that seat, and its person has one voice, never two (ruled on CIRISConstitution#224: every count by person).
    # MUTATION seated_key_own_seat: the base reads the key as itself too, a member beside its person.
    # A key that two lists hold speaks for nobody, and where the room has seated it as a machine for itself (no list is read for it there); one that ended
    # itself stays nobody's. `named`: the author the row names (`author`, the wire's `iss`): a row that names somebody else than its signer signs as is kept and is nobody's
    # (KEY_IN_ROOM.md 2a, rule 1; MUTATION named_author_unread). By which lists that is read: lists_at_row
    if room is not None and (not member or "seated_key_own_seat" in MUT) and x != k and (
            x is not None or (not _ELSEWHERE_BUSY and not (PLACE[-1] is not ANY and elsewhere(P, k)) and len(_named_anywhere(P, k)) > 1 and not key_record_ended(P, k))) and machine_here(P, P_in if near is None else near, room, k): x = k
    elif room is not None and not member:
        L, named = lists_at_row(P, P_in if near is None else near, k, named, act)
        if len(L) < len(P): x = _past_rep(L, k)
    return x if room is None or member or named is None or x == named or "named_author_unread" in MUT else None


JUDGED = [None]      # the row a rule is judging: it is not among its own past


def named_by(P, rid, k):
    """The author that row `rid` states (of P, or the row being judged), where k is its signer (a cosigner states none)."""
    r = JUDGED[-1] if JUDGED[-1] is not None and JUDGED[-1]["id"] == rid else next((q for q in P if q["id"] == rid), None)
    return r.get("author") if r is not None and r["signer"] == k else None


def room_of_row(P, rid):
    """The room that row `rid` acts in, by the row itself (act_room), or None: a row about a list of keys, an owner's or a root's row, no room's row. So a
    reading that is given the ROW never has to be told its room, and none can forget to say it. MUTATION room_unsaid: it is not read, and a caller that does not
    say the room reads the key by the lists."""
    if "room_unsaid" in MUT: return None
    r = JUDGED[-1] if JUDGED[-1] is not None and JUDGED[-1]["id"] == rid else next((q for q in P if q["id"] == rid), None)
    # (with no machine among the rows, and no author named on this one, its room changes nothing. MUTATION author_read_beside_machines: the author goes unread there)
    if r is None or (r.get("author") is None or "author_read_beside_machines" in MUT) and not any(
            q.get("scope") == AGENT or word_of(q) is not None or q.get("held_kinds") for q in P): return None
    by = {q["id"]: q for q in P}; by[r["id"]] = r
    return act_room(by, r)


def judging(rule):
    """`rule(r, P, past, ...)` with r known as the row being judged."""
    def f(r, *a, **k):
        JUDGED.append(r)
        try: return rule(r, *a, **k)
        finally: JUDGED.pop()
    f.__name__, f.__doc__ = rule.__name__, rule.__doc__
    return f


def is_self_founding(g):
    """g is the founding record of a self roster (its founding scope read through KINDS as `self`)."""
    return g["kind"] == "offer" and g.get("obj") == g["id"] and KINDS.get(g.get("scope")) in SELF_KINDS \
        and (g.get("group_kind") != "family" or "self_founding_family" in MUT)   # MUTATION: a family read as a self roster


def founded_self(P, k):
    """k signed the founding record of a self roster over P: a person's genesis key (its identity), or a voice's first
    room key (its name): every self kind, so a voice's evicted first room key is no voice of it (0.5.1, review-48 r120;
    MUTATION voice_founder_unread: a self roster's founding only, the reading of 0.5.0)."""
    by = {q["id"]: q for q in P}
    kinds = ("self",) if "voice_founder_unread" in MUT else SELF_KINDS
    return any(g["kind"] == "offer" and g.get("obj") == g["id"] and g["signer"] == k and kind_of(by, g["id"]) in kinds and in_this_place(g)
               for g in P)


def _named_anywhere(P, k):
    """persons_named over every list together (the reading the machine test below has always used: whether two persons' lists hold the key, wherever they are placed)."""
    with in_place(ANY): return persons_named(P, k)


def persons_named(P, k):
    """The persons key k is a live key of over P: the genesis keys (person_key) of the self rosters it holds a live
    seat of, one each. A person is NAMED by its genesis key, so two rosters founded by the same key are one person."""
    if "genesis_unread" in MUT: return list(rosters_of(P, k))      # MUTATION genesis_unread: each roster a person
    return sorted({person_key(P, g) for g in rosters_of(P, k)})


def _member_rep(P, k, room=None):
    """The member that key k counts as in a base: the person whose list names it over P, or k itself (a key of no list, of two persons, one that revoked itself).
    `room`: the room whose seat is asked about. WHOSE A SEAT IS, IS READ AT THE ROW THAT GIVES IT:
      1. the key's own, where that row's past holds a first record the key signed as itself: the seat is that name's, and another person's list takes nothing from it;
      2. else the person's whose list gave the key its place, as that past has it, or as it was told later. No end of the key after that changes it ("it stands
         although the key that accepted it, or signed the founding record, has ended", CC 2.6.1.7; R3a of PERSONS_AND_DEVICES.md: an end changes "the base of" no
         count), no first record the key signs beside or after that, and no second list;
      3. else the key's own.
    So taking a device off one's list adds no member to a room, and leaves nobody else a vote or a leaving there. A seat the room gives the key after the removal is the
    key's own. MUTATION seat_goes_with_key: the list is read as it stands now."""
    names, x = _names_listed(P, k), _listed(P, k)
    if room is None or "seat_goes_with_key" in MUT: return x
    ends = {e["id"] for e in ends_of_key(P, k)}
    if not ends and len(names) < 2: return x                     # (nothing has happened to the key since a list named it)
    past, by = _past_in(P), {q["id"]: q for q in P}
    # the rows that give the key a seat in a person's place (a machine's seat is the key's own, whoever lists it), the newest: an earlier stay is over
    gives = [q for q in P if q["kind"] == "offer" and q.get("obj") == room and k in q.get("to", ()) and not machine_place(by, past, q, k)]
    gives = [s for s in gives if not any(s is not q and past(s["id"], q["id"]) for q in gives)]
    if not gives: return x
    own = {g["id"] for g in P if g["signer"] == k and is_self_founding(g)} if "own_record_takes_seat" not in MUT else set()     # MUTATION: a record of its own, held beside, counts
    # (MUTATION own_name_unread: clause 1 is not read, so a list that adds the key later can take a seat that was given to a name)
    if "own_name_unread" not in MUT and any(past(o, s["id"]) for o in own for s in gives): return k
    # (MUTATION seat_eviction_unread: an eviction in the past of the row that gives the seat is not read there, so the seat is the person's whose list had the key)
    for rows in ([[q for q in P if past(q["id"], s["id"]) and ("seat_eviction_unread" not in MUT or q["id"] not in ends)] for s in gives]                # the list, as the row that gives the seat knows it
                 + [[q for q in P if q["id"] not in own and (q["id"] not in ends or past(q["id"], s["id"]))] for s in gives]      # or as it was told later, less the key's ends
                 + [[q for q in P if q["id"] not in own]]):                                                                            # or as it stands (added after a removal)
        names = _names_listed(rows, k)
        if names: return names[0] if len(names) == 1 else k
    return k


_ELSEWHERE_BUSY = []


def elsewhere(P, k):
    """Key k has a list or a founding record of its own in a place other than the one being read, and none in this one: no standing here
    (CC 3.1.3.2: "the key has standing in that room only"). Never where no place is read."""
    if PLACE[-1] is ANY or "place_unread" in MUT or "elsewhere_unread" in MUT or _ELSEWHERE_BUSY: return False
    # (the lists are read from the seats of the rows, and a count inside that build asks again, over the same rows, without end: inside it a key is
    # read as its own, as before. The crate's guard is the same, a reading that is busy.)
    _ELSEWHERE_BUSY.append(True)
    try:
        with in_place(ANY):
            return bool(rosters_of(P, k)) or founded_self(P, k)
    finally: _ELSEWHERE_BUSY.pop()


def seat_person(S, rec, machines=()):
    """Whose the seat `rec` (a record of Seats.recs) is: the person whose list gave its key the place, read at the row that gives it (_member_rep, KEY_IN_ROOM.md 4), or the
    key's own. The ONE reading of whose a seat is, for a caller that holds a seat and a person: none compares a seat's stated name with a person ("A person's seat is the seat of
    the person whose list gave the key that place, unless the row's past has the eviction that ends it", CC 4.5.4). MUTATION duty_seat_by_name: the stated name."""
    if "duty_seat_by_name" in MUT or rec["k"] in machines: return rec["k"]       # (a machine's seat is the key's own, whoever lists it: `machines` are those of the seats read)
    LISTS_ONLY.append(True)
    try: return _member_rep(list(S.Cs), rec["k"], rec["obj"])
    finally: LISTS_ONLY.pop()


def name_for(P, k, concluded=None):
    """WHAT A PRODUCER WRITES FOR A KEY (CC 3.3.6.4: "A room names a person by the first key of their list, and a producer MUST name them so"): from the rows held (`P`; `concluded`: the ids
    of those that conclude, all of them where not given), one answer from the one reading of whose a seat is (`_member_rep`, the lists read from their own rows): ("named", key) where the key is
    a first key or on no list, or a key taken off its list or one that ended itself (its own name); ("named", first key) where one person's list gave it a person's place; ("wait",) where a
    row held that adds it to a person's list does not conclude yet (its count is not met, or the list's founding is not held); ("cannot_say",) where two persons' lists have it. Never a
    guess. MUTATION name_by_key: the key itself, as a host that reads no list writes it."""
    if "name_by_key" in MUT: return ("named", k)
    ok = {q["id"] for q in P} if concluded is None else set(concluded)
    if "name_wait_unread" not in MUT and any(q["kind"] == "offer" and k in q.get("to", ()) and q.get("conf") == "group" and q.get("scope") == "self" and q["id"] not in ok for q in P):
        return ("wait",)
    LISTS_ONLY.append(True)
    try: rows = without_rooms([q for q in P if q["id"] in ok])
    finally: LISTS_ONLY.pop()
    if key_record_ended(rows, k): return ("named", k)
    names = persons_named(rows, k)
    if len(names) > 1 and "name_two_lists_guessed" not in MUT: return ("cannot_say",)
    return ("named", names[0] if names and "name_first_key_unread" not in MUT else k)


def _names_listed(P, k):
    """The persons whose lists name key k over P, as a member of a base is read: none for a key that ended itself."""
    return [] if key_record_ended(P, k) else [n if "genesis_unread" not in MUT else person_key(P, n) for n in persons_named(P, k)]


def _listed(P, k):
    names = _names_listed(P, k)
    return names[0] if len(names) == 1 else k                     # a revoked key, a key of two persons: still a member


def _rep(P, k):
    if key_record_ended(P, k) and "revoked_voice_kept" not in MUT: return None     # MUTATION: a revoked key keeps its voice
    # an agent's ADDED key reads as the agent's identity over the rows of P, which are the row's own past (AGENT_KEYS.md K4 to K8, agent_of_added). Only
    # where a row of P is an add: no other row states one. MUTATION added_key_unread: none does
    if "added_key_unread" not in MUT and any(q["kind"] == "add" for q in P):
        a = agent_of_added(P, k)
        if a is not None: return a
    # a machine's key (CC 4.5.4: "in no count and in no base of any count"; CC 3.2: "Infrastructure does not vote"; CC 2.6.1.7: never bound under a person) is out
    # before the map: never the voice of the person whose list names it, an agent's or a node's alike. It stays its own key, and is no voice of its
    # own because no count's base holds a machine (a clause one holder's act resolves still reads an agent holder's act). MUTATIONS agent_speaks,
    names = persons_named(P, k)
    if not names and "agent_speaks" not in MUT and machine_placed(P, k): return k
    # a genesis key its own roster evicted is no voice of its person (G33: an eviction ends a key AS THE PERSON'S;
    # the person is its identity, and only a live key of its roster speaks for it). Its own rows read as a bare key's,
    # and the identity the room seats is no voice of it (MUTATION evicted_genesis_speaks)
    if not names:
        # a key whose records are all in OTHER places has no standing in this one (ONE_LIST.md 4, 5: asked, and nobody's is the reading built)
        if elsewhere(P, k): return None
        return None if founded_self(P, k) and "evicted_genesis_speaks" not in MUT else k
    if len(names) > 1 and "person_first" not in MUT: return None   # a key of two persons (two genesis keys)
    g = names[0] if "genesis_unread" not in MUT else person_key(P, names[0])
    # the name outlives a revoked genesis key as it outlives an evicted one (CC 3.3.6.4: "Nothing is reserved to the
    # genesis key"): the revocation ends that key only, and the person goes on while any key of its roster lives.
    # MUTATION genesis_revoked_ends_person: the person ends with its genesis key
    if key_record_ended(P, g) and "genesis_revoked_ends_person" in MUT: return None
    return g


def keys_counted(P, obj):
    """A count over obj is a count of keys, not persons, where obj is a self roster (its own keys are what it counts:
    self_roster_add, self_roster_evict) or a key object."""
    if obj is None: return False
    by = {q["id"]: q for q in P}
    return obj not in by or kind_of(by, obj) in SELF_KINDS


def _end_rows(P):
    """The rows of P that end a key's seat or record: an unseat, a key's revoke, and a landing of a one-day eviction."""
    by = {q["id"]: q for q in P}
    return [q for q in P if q["kind"] in ("unseat", "revoke")
            or (q["kind"] == "landing" and q.get("says") == "landed" and (by.get(q.get("of")) or {}).get("window") == "self_roster_evict")]


def ends_of_key(P, k):
    """The rows of P that end key k's place on a list of keys, or k itself: a removal that names k, the landing of a one-day removal of k, k's revocation. The ONE set that a
    reading of k's place leaves out, where it reads no end or only those some row knows of. The ends of OTHER keys stay in every such reading: the next change of a
    list names them as its head, and without them it does not stand, so a person who took one device off and added another would not be heard from the new one
    ("A device added today can therefore sign a row written yesterday", CC 2.6.1.7). MUTATION list_ends_all_left_out: every end is left out, whosever it is
    (the reading of 0.6 to 0.18)."""
    by, out = {q["id"]: q for q in P}, []
    past = None
    for e in _end_rows(P):
        o = by.get(e.get("of")) if e["kind"] == "landing" else e
        if "list_ends_all_left_out" in MUT: out.append(e)
        elif e["kind"] == "revoke":
            if e.get("key", e["signer"]) == k: out.append(e)
        elif o is not None and (k in (o.get("to") or ()) or o.get("target") == k):
            # a removal of a key that the list did not have when the removal came ends nothing of it (CC 2.4.1.1, "Three may revoke a key, and no other"), so it is no end
            # of the key, and the reading that leaves out the key's ends keeps it (issue 222). MUTATION list_absent_removal_ends: it is an end.
            if "list_absent_removal_ends" not in MUT and _over_own_list(by, o):
                past = past or _past_in(P)
                if not _list_had_in(P, by, past, o, k): continue
            out.append(e)
    return out


def _over_own_list(by, o):
    """Removal o is of a key's place on a list of keys: its object is a self roster's founding record."""
    g = by.get(o.get("obj"))
    return o["kind"] == "unseat" and g is not None and g["kind"] == "offer" and g.get("obj") == g["id"] and kind_of(by, g["id"]) in SELF_KINDS


def _list_had_in(P, by, past, o, k):
    """THE ONE READING of whether the list that removal o is over HAD key k when the removal came: k took a place on it by a row that does not come after o (list_had, over
    the rows P and their past). ends_of_key asks it; so does list_had's own callers' reading of an end."""
    rows = [q for q in P if q["id"] != o["id"] and ("had_after_counts" in MUT or not past(o["id"], q["id"]))]
    person, seen, todo = by[o["obj"]]["signer"], set(), [k]
    # (a reading of a key's place over these rows that asks for this very one again reads the end as an end: the reading before)
    busy = (o["id"], k, frozenset(q["id"] for q in rows))
    if busy in _HAD_BUSY:
        HAD_FIRED.append(busy[:2])       # (counted, so a check can hold that a case makes the guard fire)
        return True
    _HAD_BUSY.add(busy)
    try:
        while todo:
            j = todo.pop()
            if seated_ever(rows, person, j): return True
            seen.add(j)
            if "rotated_place_unread" not in MUT:
                todo += [q["succ_of"] for q in rows if q["kind"] == "rec" and q.get("key") == j and q.get("succ_of") and q["succ_of"] not in seen]
        return False
    finally:
        _HAD_BUSY.discard(busy)


_HAD_BUSY = set()
HAD_FIRED = []


def link_rows(P, k, past=None, rid=None, kept=None):
    """P as the LINK from device k to its person reads it (R3b of PERSONS_AND_DEVICES.md): everything held, with no end of k read (ends_of_key),
    except the ends in the past of the row `rid` the voice is on (an end is read at that row's own past, strictly: a removal
    beside the row, or after it, takes no voice from it). rid None: no end of k at all.
    `kept`: for a row whose own past the reader no longer holds, what it kept of it: (the row's signer, its instant or None,
    the ids of the key-end rows its past held: key_ends_before). Read in place of `rid` and `past`; the answer is the one
    the row's own past would give. MUTATIONS link_ends_all_read: every end held is read (the reading before);
    link_end_concurrent_read: an end beside the row is read too."""
    if "link_ends_all_read" in MUT:
        return P
    ends = {e["id"] for e in ends_of_key(P, k)}
    if not ends:
        return P
    if kept is not None:
        signer, at, ids = kept
        ids = frozenset(ids)
        on_row, in_past, beside = True, (lambda q: q in ids), (lambda q: False)
    else:
        row = {q["id"]: q for q in P}.get(rid)
        signer, at = (row["signer"], row.get("at")) if row is not None else (None, None)
        on_row = rid is not None and past is not None
        in_past = lambda q: past(q, rid)
        beside = lambda q: not past(rid, q) and q != rid
        if row is None: signer = None

    def revoked_for_row(q):
        """A key's own key-lane revocation, against the key's voice on the row: read at the row's past and nowhere else (R3b
        comes before D12, or anyone could undo a finished decision by revoking their own key afterwards). In the past: with
        no moment stated the key's acts are void; with one, the rows before it stand, a row at or after it, or one stating no
        instant, is void. MUTATIONS link_revocation_outside_past: read although it is not in the past;
        link_revocation_moment_unread: any revocation in the past ends the key, whatever the moment."""
        if signer is None or q.get("key") != signer:
            return False
        if not in_past(q["id"]) and "link_revocation_outside_past" not in MUT:
            return False
        if "link_revocation_moment_unread" in MUT or q.get("ra") is None or at is None:
            return True
        return at >= q["ra"]

    def keep(q):
        if q["id"] not in ends:
            return True
        if not on_row:
            return False
        if q["kind"] == "revoke":
            return revoked_for_row(q)
        return in_past(q["id"]) or ("link_end_concurrent_read" in MUT and beside(q["id"]))
    return [q for q in P if keep(q)]


def key_ends_before(S, rid):
    """The ids of the key-end rows (an unseat, a key's revoke, the landing of a one-day eviction: _end_rows) among the concluded
    rows in the past of row `rid`. What a holder keeps of a row's past when it drops that past: with the row's signer and
    instant it is all withdrawal_by_author reads of a target's past (link_rows `kept`)."""
    anc = S.anc.get(rid, ())
    return frozenset(e["id"] for e in _end_rows(S.Cs) if e["id"] in anc)


def rep_at(P, past, rid, k, member=False, room=None):
    """rep_of(P, k) with the end of the key read at the past of row `rid` (link_rows): the person a voice on `rid` speaks for.
    `past(a, b)`: row a is in the past of row b. `room`: the room of that row; a machine's seat of the key there is read at the row's own
    past and nowhere else, as an end is (a seating that the row does not have in its past takes no voice from it)."""
    # MUTATION seated_any_row_held: the seating is read from every row held, so a later seating takes an earlier answer's voice
    if room is None: room = room_of_row(P, rid)
    near = None if room is None or "seated_any_row_held" in MUT else [q for q in P if q["id"] == rid or past(q["id"], rid)]
    return rep_of(link_rows(P, k, past, rid), k, member, room, near, None if room is None else named_by(P, rid, k))


def key_row_class(r, by):
    """The kind of row a key's own revocation reads apart (D12, R3a): "seat" for a room's founding record and an accepted seat, "list" for
    a row of a device list or a voice's list of room keys (its founding row, additions, removals, one-day requests, and
    the answers, receipts and landings OF one of them), None for everything else (own acts, votes, an answer or landing of any
    other window). The one list of exceptions: key_end reads it for every statement, and an act reads it too. `by`: the rows
    held, by id. MUTATION key_row_any_window: an answer or a landing of any window is a list row."""
    if "key_row_class_unread" in MUT: return None
    if founds_itself(r): return "list" if kind_of(by, r["id"]) in SELF_KINDS else "seat"      # (a list's own founding row is a row of the list)
    if r["kind"] == "accept": return "seat"
    if r["kind"] in ("answer", "landing", "receipt"):
        if "key_row_any_window" in MUT and r["kind"] != "receipt": return "list"
        r = by.get(r.get("of"))
    if r is not None and (self_roster_change(r) or (r["kind"] == "open" and r.get("window") in ("self_roster_add", "self_roster_evict"))): return "list"
    return None


def revoked_row_stands(e, r, past, by):
    """Whether row r stands against the key's OWN revocation e (a key-lane `revoke` row signed by r's signer), by the kind of row,
    whatever moment e states: a "list" row stands unless e is in its own past (read as a vote); a "seat" row stands where e has it in
    its past; one e does not have in its past is read by e's moment, as any other act. None: the caller's own rule reads it. MUTATIONS key_row_class_unread (every row
    is the caller's), revoked_list_by_reach (a list row stands only in e's past, as an act does), revoked_seat_unspared (a seat is voided like any act)."""
    # a rotation replaces the key and takes back no seat it holds (R3a; MUTATION rotated_seat_unspared)
    if e.get("kind") == "rec" and e.get("succ_of") is not None and e["succ_of"] in signers(r):
        return True if key_row_class(r, by) == "seat" and "rotated_seat_unspared" not in MUT else None
    if e.get("kind") != "revoke" or e["signer"] not in signers(r): return None      # the key signed or cosigned the row
    c = key_row_class(r, by)
    if c == "list": return past(r["id"], e["id"]) if "revoked_list_by_reach" in MUT else not past(e["id"], r["id"])
    if c == "seat" and past(r["id"], e["id"]) and "revoked_seat_unspared" not in MUT: return True
    return None


def revoked_after_act(e, act, past=None, by={}):
    """A key's OWN revocation (a key-lane `revoke` row) against an act that key signed (D12, row 17a, CC 2.4.1.1), whether or not
    the revocation has the act in its past. A seat the person accepted, a founding record and a device-list row are read by kind
    (revoked_row_stands, the one list). Any other act is read by the cut (CC 2.4.1.1 "An end is a cut"), under a revocation that states a
    moment: it stands where the revocation has it in its past, or where the reader held it first, and in both cases its own instant is before the
    moment (one that states none stands only in the past). Held first: the reader held it before it held the revocation, and nothing else (a settled count is no part of it, CC 2.7.8) (`held_first` on the act: the ids of the
    revocations it was held before, the reader's own fact; absent: not held first). An instant alone spares nothing: it is the word of
    whoever holds the key. Nor does holding it first alone: what is signed with a taken key and sent at once is held first by everybody. No moment spares nothing else. MUTATIONS held_first_any_date (an act held first stands whatever instant it states: the reading of 0.9.1 and 0.10.0), bound_alone (an instant before the moment is enough: the reading
    until 0.9.1), held_first_unread, held_first_revoke_all (a held act stands under a revocation with no moment too).
    MUTATION revoked_after_unread (the moment is not read: the revocation spares an act it has in its past, as an eviction does)."""
    if e.get("kind") != "revoke" or act is None or e["signer"] != act["signer"]: return None   # not this rule's: the reach reading
    in_past = past is not None and past(act["id"], e["id"])
    if "revoked_after_unread" in MUT: return in_past
    v = revoked_row_stands(e, act, past if past is not None else (lambda a, b: False), by)
    if v is not None: return v
    ra, t = e.get("ra"), act.get("at")
    first = e["id"] in act.get("held_first", ()) and "held_first_unread" not in MUT
    if ra is None: return first and "held_first_revoke_all" in MUT
    if first and "held_first_any_date" in MUT: return True
    if first: return t < ra if t is not None else in_past
    if "bound_alone" in MUT: return t < ra if t is not None else in_past
    return in_past and (t is None or t < ra)


def act_rows(P, past, rid, k):
    """P as the person behind an ACT of key k on row `rid` is read (R3 of PERSONS_AND_DEVICES.md): the link from a device to its
    person from everything held, whether or not the act names it, and every end of k held (ends_of_key) EXCEPT one that has the act in its
    request's past or names it as trusted (end_reaches_in: the removal reaches the act, so the act stands). An end beside the act or before it takes its authority. This is
    not link_rows, which reads a VOTE: there a removal beside the row takes nothing (R3b). MUTATIONS act_link_in_past_only:
    the link must be in the act's own past; act_end_unreached_unread: an end that does not reach the act takes nothing.
    Taking a seat a room gave is no such act (R3a): a removal takes it only where the acceptance has the removal in its own past."""
    by = {q["id"]: q for q in P}
    reached = {}
    seat = room_acceptance(by, by.get(rid))
    for e in ends_of_key(P, k):
        own = revoked_after_act(e, by.get(rid), past, by)
        reached[e["id"]] = end_reaches_in(by, past, e, rid) if own is None else own
        if own is None and seat and e["kind"] != "revoke" and not past(e["id"], rid): reached[e["id"]] = True
    ends = set(reached)
    if "act_link_in_past_only" in MUT: P = [q for q in P if q["id"] == rid or q["id"] in ends or past(q["id"], rid)]
    if "act_end_unreached_unread" in MUT: return [q for q in P if q["id"] not in ends or past(q["id"], rid)]
    return [q for q in P if not reached.get(q["id"])]


def room_acceptance(by, a):
    """Row a takes a seat or a duty a room gave (R3a): an acceptance of an offer or an invitation over a room, no device list's and no
    binding's. MUTATION removal_takes_seat: none is read apart, so a removal that doesn't name it takes the seat."""
    if a is None or a["kind"] != "accept" or "removal_takes_seat" in MUT: return False
    t = by.get(a.get("of"))
    obj = a.get("obj") if a.get("obj") is not None else (t or {}).get("obj")
    return obj is not None and community(by, obj) and kind_of(by, obj) not in SELF_KINDS


def rep_for_act(P, past, rid, k, member=False, room=None):
    """rep_of(P, k) as the act on row `rid` reads it (act_rows): the person key `k` acts for there, or None. A key that two
    persons' lists hold for the act acts for nobody (lists_hold_two). `room`: the room the act is in; a machine's seat of the key there
    is read at the act's own past (rep_of)."""
    if room is None: room = room_of_row(P, rid)
    near, named = (None, None) if room is None else ([q for q in P if q["id"] == rid or past(q["id"], rid)], named_by(P, rid, k))
    if near is None or key_record_ended(near, k) or not machine_here(P, near, room, k):
        if lists_hold_two(P if near is None else lists_at_row(P, near, k, named, True)[0], past, rid, k): return None
    return rep_of(act_rows(P, past, rid, k), k, member, room, near, named, act=True)


def as_persons(keys, P, obj=None, room=None, near=None):
    """The persons a set of keys counts as (rep_of), one each, a key that counts as none left out: one member per
    person however many of its keys are seated. A count over a self roster (keys_counted) reads the keys themselves.
    `room`, `near`: as rep_of reads them; they change nothing here, a base is read by the list (a planted break of rep_of's reads them).
    MUTATION persons_unread: the keys themselves."""
    if "persons_unread" in MUT or keys_counted(P, obj): return frozenset(keys)
    if "base_by_key" in MUT: return frozenset(keys)              # MUTATION base_by_key: the base read by key
    # seats are told apart as the row's own past does: a link from outside it merges no two seats the room gave (seat_voice)
    if LINKS[-1] and "links_merge_seats" not in MUT: return frozenset(_past_rep(P, k, True, room, near, obj) for k in keys)
    return frozenset(rep_of(P, k, member=True, room=room, near=near, seat=obj) for k in keys)


def _past_rep(P, k, member=False, room=None, near=None, seat=None, named=None):
    """rep_of over P alone, with no link from outside it (LINKS)."""
    LINKS.append(None)
    try:
        return rep_of(P, k, member, room, near, named, seat)
    finally:
        LINKS.pop()


def seat_voice(k, b, P, room=None, near=None, named=None):
    """The person of the base `b` (as_persons) key `k` speaks for, or None. With device links beside the past (LINKS): who it
    speaks for by the past alone, where that is in the base; else the seat its linked person holds, under that person's name
    or under another of its devices'. So a link that arrives can add a voice to a count and never takes one or merges two
    (R3b of PERSONS_AND_DEVICES.md). Whose that other seat is, is read at the row that gives it (_member_rep), with the links too: a list that names a key later takes
    no seat that was given to a name. MUTATIONS links_merge_seats: the base and the voices are read with the links; linked_voice_takes_seat: the room is not said.
    A key that a row of its vote's past has seated in the room as a machine is no voice of any count there, also where no list names it and a member's
    seat does (KEY_IN_ROOM.md 4; MUTATION seated_unlisted_votes: that key votes for the seat that names it)."""
    if room is not None and not MUT & {"agent_voice", "agent_in_roster"} and not ("seated_unlisted_votes" in MUT and rep_of(P, k) == k) and machine_here(P, near, room, k): return None
    if not LINKS[-1] or "links_merge_seats" in MUT:
        x = rep_of(P, k, room=room, near=near, named=named)
        return x if x is not None and x in b else None
    x = _past_rep(P, k, room=room, near=near, named=named)
    if x is not None and x in b: return x
    x = rep_of(P, k, room=room, near=near, named=named)
    if x is None or x in b: return x
    return min((m for m in b if m is not None and rep_of(P, m, True, seat=None if "linked_voice_takes_seat" in MUT else room) == x), default=None)


def person_for(k, base, P, by=None, obj=None, room=None, near=None, named=None):
    """The member key k speaks for in a count over `base` read over P: its person (rep_of) where that is one of the
    persons `base` counts as; else None (no voice). Over a self roster, k itself where it is in base."""
    if "persons_unread" in MUT or keys_counted(P, obj): return k if k in base else None
    return seat_voice(k, as_persons(base, P, obj, room, near), P, room, near, named)


def own_key_each(pairs):
    """EACH VOICE OF A COUNT NEEDS A KEY OF ITS OWN: of the (person, key) pairs of ONE answer of one count (person gave that answer by key), the persons that can each be given
    a different key from among those they answered by. So one key is at most one voice of an answer, whichever persons its rows name, and a floor of two voices asks two keys;
    two persons who gave the same answer by one key alone are one voice. No row that arrives lowers the number: a further pair only adds a way to place somebody. The persons
    are placed in order, and one that is placed stays placed, so the answer is the same in every order of arrival. Only a key that two persons' lists hold can answer for two
    persons, so every other count reads as before. MUTATION one_key_many_voices: every person counts, and one key held by two lists is two voices."""
    pairs = {(p, k) for p, k in pairs if p is not None}
    persons = sorted({p for p, _ in pairs}, key=repr)
    by_key = {}
    for p, k in pairs: by_key.setdefault(k, set()).add(p)
    if "one_key_many_voices" in MUT or all(len(ps) < 2 for ps in by_key.values()): return frozenset(persons)
    keys_of = {p: sorted({k for q, k in pairs if q == p}, key=repr) for p in persons}
    held = {}                                                    # key -> the person it is given to
    def place(p, seen):
        for k in keys_of[p]:
            if k in seen: continue
            seen.add(k)
            if k not in held or place(held[k], seen):
                held[k] = p
                return True
        return False
    return frozenset(p for p in persons if place(p, set()))


def names_on(r):
    """Whom each signer of counted row r names (`author`: the presenting signer's `iss`; `authors`: each cosigner's, by key), as persons_of's `nears`: each read at r's own
    past. A signer that names nobody is read by the lists, as before."""
    named = dict(r.get("authors") or {}) if "cosigner_author_unread" not in MUT else {}                          # MUTATION: whom a cosigner names is not read
    if r.get("author") is not None: named.setdefault(r["signer"], r["author"])
    return {k: ((None, a),) for k, a in named.items() if a is not None} or None


def persons_of(vs, base, P, obj=None, room=None, near=None, nears=None, less=frozenset()):
    """A count over persons (ruled on CIRISConstitution#224): the persons of `base` (as_persons) that the keys `vs`
    speak for, one voice each, however many of their live keys sign, and each by a key of its own (own_key_each). A key with no person (revoked, an
    agent's, a key of two persons on a row that names neither) is no voice. `nears`: for a key, the rows it answered on, each as (that row's own past, the author it names); `less`:
    the persons set apart, who are no voice and take no key. A count over a self roster's own keys stays a count of keys (keys_counted)."""
    if "persons_unread" in MUT or keys_counted(P, obj): return frozenset(vs) & frozenset(base)
    b = as_persons(base, P, obj, room, near)
    pairs = ((seat_voice(v, b, P, room, near if n is None else n, nm), v) for v in vs for n, nm in (nears or {}).get(v, ((near, None),)))
    return own_key_each((x, v) for x, v in pairs if x is not None and x not in less)


class reading_as:
    """Context: the lists are read FOR A READER (CC 3.3.6.4: "A node acknowledges a change of a key roster once it is in force for that node"; a change that names an earlier head "moves no reader
    that has acknowledged a later bind"): the changes void for reader `own` by its line (reader_void: its own signed rows acknowledge the changes in their past) add and remove no key of any
    list read inside. `own` None: the lists as the rows alone give them, as every reading before. MUTATION reader_keys_unread: a reader is read as none."""
    def __init__(self, S, own): self.rv = frozenset() if own is None or "reader_keys_unread" in MUT else frozenset(reader_void(S, own))
    def __enter__(self): _RVOID.append(_RVOID[-1] | self.rv)
    def __exit__(self, *a): _RVOID.pop()


def person_keys(S, person, place=ANY, reader=None):
    """A person's live keys over the concluded set S, with no instant: the inverse of persons_of. `place`: the place read (ONE_LIST.md): the
    lists placed there alone, a private room's id or None for outside every private room; where none is given, every list of the person
    together, as before (every caller before the page reads so; a caller that answers for a room passes its place). The keys of the self
    rosters founded by the person's genesis key `person` (Seats.holders over each in its own scope, read by
    rosters_of) that count as that person (rep_of: a key of two persons, an agent's key, a key that revoked itself,
    are none of its keys), and the genesis key itself while it counts as itself. A person whose genesis key revoked
    itself keeps its other live keys; one whose only key revoked itself has none. With audience.audiences and nodes_of, the keys a row reaches:
    the node set = audiences o person_keys o nodes_of (ADOPTING.md).
    `reader`: the key of the reader whose acknowledgements read the lists (reading_as; its own signed rows acknowledge the changes in their past): a change void for it by its line adds no key and
    removes none. None (the default): the lists as the rows alone give them, as before."""
    P = list(S.Cs)
    by = {q["id"]: q for q in P}
    with in_place(place), reading_as(S, reader):
        selves = [g["id"] for g in P if g["kind"] == "offer" and g.get("obj") == g["id"] and g["signer"] == person
                  and kind_of(by, g["id"]) in SELF_KINDS and in_this_place(g)]
        cand = {person} | {k for q in P if q["kind"] == "offer" and q.get("obj") in selves for k in q.get("to", ())}
        Q = seats_of(P)
        cand |= {k for g in selves for k in Q.holders(by[g]["scope"], g)}      # a landed lone-path addition seats no offer
        if "person_keys_by_offer" in MUT:                               # MUTATION: every key ever offered, no live read
            return frozenset(cand)
        return frozenset(k for k in cand if rep_of(P, k) == person)


def owners_ever(S, node):
    """Every key that ever owned `node` by an owner-binding over the concluded set S, with no instant: the owner each
    concluded binding of `node` names, read as Seats.owner reads a binding's owner (binding_authored: its `author`, where
    its owner statement is the author's or a key of the author's person in the binding's own past), whether the binding
    is live or ended (withdrawn, re-bound, revoked by its owner). No end and no person gate is read: a link once made
    stays. The one-step link (i) of linked_keys. MUTATION link_owner_live_only: the live owner only."""
    if "link_owner_live_only" in MUT:
        o = Seats(S).owner(node)
        return frozenset() if o is None else frozenset((o,))
    out = set()
    for q in S.Cs:
        if is_binding(q) and q.get("obj") == node:
            for k in q["to"]:
                if k in signers(q):
                    r = binding_authored(S, {"offer": q["id"], "k": k})
                    if r is not None: out.add(r["k"])
    return frozenset(out)


def owned_ever(S, key):
    """Every key that `key` ever owned by an owner-binding over the concluded set S, with no instant: the inverse of
    owners_ever (the object of each concluded binding one of whose owners, read as owners_ever reads them, is `key`),
    whether the binding is live or ended. The one-step link (iv) of linked_keys: an identity is announced where one of its
    nodes is (CC 5.4.6 "An announcement is a binding"), so the walk reaches the nodes a key bound.
    MUTATION link_owned_live_only: the keys it owns now (nodes_of)."""
    if "link_owned_live_only" in MUT:
        return frozenset(nodes_of(S, key))
    objs = []
    for q in S.Cs:
        if is_binding(q) and isinstance(q.get("obj"), str) and q["obj"] not in objs:
            objs.append(q["obj"])
    return frozenset(n for n in objs if key in owners_ever(S, n))


def roster_mates(S, key):
    """Every key seated, ever, in a self roster that `key` was ever seated in, over the concluded set S: the rosters read
    with no end (no eviction, withdrawal or revocation), so an evicted key stays a mate. The one-step link (ii) of
    linked_keys. MUTATION link_roster_live_only: the live rosters (an evicted key is no mate)."""
    P = list(S.Cs)
    by = {q["id"]: q for q in P}
    if "link_roster_live_only" in MUT:
        Q = seats_of(P)
        return frozenset(k for g in rosters_of(P, key) for k in Q.holders(by[g]["scope"], g))
    return frozenset(k for g in rosters_of([q for q in link_rows(P, key) if q["kind"] != "withdraw"], key) for k in _ever_on(P, by[g]["signer"]))


def linked_keys(S, key):
    """The keys one step from `key` over the concluded set S, the links by which an identity is announced (CC 5.4.6: "a
    fresh user key and node key with no self roster shared with, and no row linking it to, any announced identity of the
    person"): (i) its owners by an owner-binding, live or ended (owners_ever); (ii) every key of a self roster it is or was
    seated in, evicted keys included (roster_mates); (iii) every key of the person the key records put it in (rep_of,
    person_keys, and the person's own key); (iv) every key it owns or owned by an owner-binding, the inverse of (i)
    (owned_ever), so a node reaches its owner, the owner's person, and every node any of that person's keys bound. A
    statement signed under two keys is no link (MUTATION link_both_signed: it is).
    MUTATION link_owned_unread: (iv) dropped."""
    out = set(owners_ever(S, key)) | set(roster_mates(S, key))
    if "link_owned_unread" not in MUT:
        out |= set(owned_ever(S, key))
    # (iii) stands as the text has it, though no answer changes by it: a person's keys are the keys of its roster, and (ii) has those (no break
    # is planted on it: none of 766 (key, case) pairs of check_key_person's cases answers otherwise without it, #220)
    P = list(S.Cs)
    p = rep_of(P, key)
    if p is not None:
        out |= set(person_keys(S, p)) | {p}
    if "link_both_signed" in MUT:
        for q in S.Cs:
            sg = signers(q)
            if key in sg: out |= set(sg)
    out.discard(key)
    return frozenset(out)


def nodes_of(S, owner):
    """The node keys `owner` owns over the concluded set S, with no instant: the inverse of THE ONE OWNER READING,
    Seats.owner (a key holds the owner seat only by its own signature or acceptance; the binding's withdrawal or the
    owner seat's unseat ends it; two live owners is none; a re-binding ends the binding before it). Every key object
    of an owner offer whose owner is `owner`, where neither the node key nor the owner revoked itself. Which keys are
    nodes is the key records' (the caller's: identity_type `node`)."""
    P = list(S.Cs)
    objs = {q["obj"] for q in P if q["kind"] == "offer" and q.get("scope") == "owner" and isinstance(q.get("obj"), str)
            and q["obj"] not in S.by}
    if not person_live(S, P, owner, None) and "nodes_revocation_unread" not in MUT: return frozenset()
    Q = Seats(S)
    out = set()
    for n in objs:
        if "nodes_by_offer" in MUT:                                       # MUTATION: the offers, not the owner seat
            held = frozenset(k for q in P if q["kind"] == "offer" and q.get("scope") == "owner" and q.get("obj") == n
                             for k in q["to"])
            if owner not in held or len(held) != 1: continue
        elif "nodes_two_owners_kept" in MUT:                              # MUTATION: each live holder an owner
            if owner not in Q.holders("owner", n): continue
        elif Q.owner(n, live=True) != owner:
            continue
        if key_record_ended(P, n) and "nodes_revocation_unread" not in MUT: continue
        out.add(n)
    return frozenset(out)


def person_keys_ever(S, person):
    """Every key ever seated in a self roster founded by the person's genesis key `person` over the concluded set S, and the
    genesis key itself: the rosters read with no end (no eviction, withdrawal or revocation), so a key since removed stays
    one. The reading for delivery only (who a removal is owed to): no count, seat or ownership answer reads it. The one-step
    link (ii) of linked_keys, taken from the person's own rosters. MUTATION person_keys_ever_live_only: the live keys
    (person_keys)."""
    if "person_keys_ever_live_only" in MUT:
        return frozenset(person_keys(S, person))
    P = list(S.Cs)
    offered = frozenset(k for q in P if q["kind"] == "offer" and q.get("obj") in _selves_of(P, person) for k in q.get("to", ()))
    return frozenset({person}) | offered | _ever_on(P, person)


def _selves_of(P, person):
    """The founding records of the person's own lists of keys among P."""
    by = {q["id"]: q for q in P}
    return frozenset(g["id"] for g in P if g["kind"] == "offer" and g.get("obj") == g["id"] and g["signer"] == person and kind_of(by, g["id"]) in SELF_KINDS)


def _ever_on(P, person):
    """The keys that the person's own list ever seated, each read with no end of its own (seated_ever)."""
    selves = _selves_of(P, person)
    return frozenset(k for k in {person} | {k for q in P if q.get("obj") in selves and q["kind"] != "unseat" for k in (q.get("to") or ())} if seated_ever(P, person, k))


def nodes_ever_of(S, person):
    """The node keys a key of the person `person` ever bound, over the concluded set S, live binding or withdrawn: every node
    with a concluded owner-binding that carries the node's own signature and whose author and statement key are keys of the
    person ever (person_keys_ever, a key since removed included), except a node that now has a live owner who is no key of the person
    (it was sold and bound anew). Read from the bindings presented, whatever their end. For delivery only (who a removal is
    owed to, audience.removal_owed): no count, seat or ownership answer reads it. Beside nodes_of, which reads the live
    binding. MUTATIONS nodes_ever_live_only: the live owner's nodes (nodes_of); nodes_ever_sold_kept: a node now bound to a different live owner stays."""
    keys = person_keys_ever(S, person)
    if "nodes_ever_live_only" in MUT:
        return frozenset(n for k in keys for n in nodes_of(S, k))
    P = list(S.Cs)
    objs = {q["obj"] for q in P if q["kind"] == "offer" and q.get("scope") == "owner" and isinstance(q.get("obj"), str)
            and q["obj"] not in S.by}
    out = set()
    for n in objs:
        mine = False
        for q in P:
            if not (is_binding(q) and q.get("obj") == n) or n not in signers(q):
                continue
            # both the author and the key that states the binding are keys of the person, ever: a removal since ends the
            # binding's authority (binding_authored), never who the rows are owed to
            if q.get("author") in keys and any(k in keys and k in signers(q) for k in q["to"]):
                mine = True
        if not mine:
            continue
        o = live_owner(S, n)
        if o is not None and o not in keys and "nodes_ever_sold_kept" not in MUT:
            continue
        out.add(n)
    return frozenset(out)


def device_list_owed(S, person, received):
    """Which rows of the person's device list a peer is owed (D10, `PERSONS_AND_DEVICES.md`; CC: one device list per person,
    placed at `self`), over the concluded set S. `received`: the ids of that person's device-signed rows the peer may
    receive. The ids of the list rows owed: the founding row of each self roster the person's first key founded, every
    change of the list that is in force, and the key records those name. A change in force is one that landed by its count
    (quorum_standing), or by a one-day window or separate answers whose landing stands (landed_windows, which is also where
    a landing the late answers have undone, and one a newer change has left behind, drop out). A change brings its request, its
    waiting rows (receipts), the landings that stand, the answers over it whenever they arrived (an objection after the
    landing too), and the withdrawals of those answers. A request still open, or refused, or undone, is left out. Nothing is
    owed where `received` holds no row signed by a key of the person: none of this person's list, and none of another's.
    The answer is for the person's own nodes as the server: a row received this way is no reason to serve it on. It is for
    delivery only: no count, seat or ownership answer reads it. No node's address row, and nothing of a private room's list
    (the room's own). MUTATIONS devlist_later_removal_left_out: an in-force removal left out; devlist_landing_without_request:
    a landed one-day change without its request and waiting rows; devlist_open_included: a request still open included;
    devlist_other_person: the rows of every person's list; devlist_late_answers_left_out: only the answers a landing names;
    devlist_records_left_out: no key records; devlist_cited_handed_out: the rows a returned row names are returned too (a
    waiting row's cited row, which may be private, is handed out)."""
    by = S.by
    selves = [g for g in S.Cs if g["kind"] == "offer" and g.get("obj") == g["id"] and g["signer"] == person
              and kind_of(by, g["id"]) in ("self",)]
    if "devlist_other_person" in MUT:
        selves = [g for g in S.Cs if g["kind"] == "offer" and g.get("obj") == g["id"] and kind_of(by, g["id"]) in ("self",)]
    sid = {g["id"] for g in selves}
    if not sid:
        return frozenset()
    ever = person_keys_ever(S, person)
    if "devlist_other_person" not in MUT and not any(
            set(signers(by[r])) & ever for r in received if r in by):
        return frozenset()
    out = set(sid)
    packages = []                                                      # (the change's request, its landings that stand)
    for q in S.Cs:
        if q.get("obj") in sid and self_roster_change(q) and quorum_standing(S.Cs, lambda i: S.anc[i], q) == "landed":
            packages.append((q, ()))
    for w in ("self_roster_evict", "self_roster_add"):
        for L, p, _, o in landed_windows(S, S.Cs, w):
            if o in sid:
                packages.append((p, (L,)))
    if "devlist_open_included" in MUT:
        stood = {p["id"] for p, _ in packages}
        packages += [(x, ()) for x in S.Cs if x["kind"] == "open" and x.get("window") in ("self_roster_evict", "self_roster_add")
                     and x.get("obj") in sid and x["id"] not in stood]
    for p, landings in packages:
        if "devlist_later_removal_left_out" in MUT and (p["kind"] == "unseat" or p.get("window") == "self_roster_evict"):
            continue
        lone = bool(landings)
        if not (lone and "devlist_landing_without_request" in MUT):
            out.add(p["id"])
            out |= {x["id"] for x in S.Cs if x["kind"] == "receipt" and x.get("of") == p["id"]}
        out |= {L["id"] for L in landings}
        named = {n for L in landings for n in L.get("names", ())}
        ans = [x for x in S.Cs if x["kind"] == "answer" and x.get("of") == p["id"]
               and ("devlist_late_answers_left_out" not in MUT or x["id"] in named)]
        out |= {x["id"] for x in ans}
        out |= {x["id"] for x in S.Cs if x["kind"] == "withdraw" and x.get("target") in {a["id"] for a in ans}}
    # a waiting row (or any returned row) that cites a row of the device list itself: that row is handed over with what it rests
    # on (its request, waiting rows, landings, answers and their withdrawals), in force or not, so that the person's own node and
    # a contact read the one list. A cited row that is no row of the list (a private row) is not handed out.
    # MUTATION devlist_cited_list_row_left_out: not handed over
    cited = lambda r: r.get("cites") or ()                      # the one place a returned row's cited ids are read (the wire: refs.also.cites)

    def of_list(x):
        return x.get("obj") in sid or by.get((x.get("of") if x["kind"] in ("landing", "answer", "receipt") else None), {}).get("obj") in sid
    if "devlist_cited_list_row_left_out" not in MUT:
        for i in [i for i in out if by[i]["kind"] in ("receipt", "landing")]:
            for c in cited(by[i]):
                x = by.get(c)
                if x is None or c in out or not of_list(x):
                    continue
                top = by[x["of"]] if x["kind"] in ("landing", "answer", "receipt") and x.get("of") in by else x
                out.add(top["id"])
                out |= {y["id"] for y in S.Cs if y["kind"] in ("receipt", "landing", "answer") and y.get("of") == top["id"]}
                out |= {y["id"] for y in S.Cs if y["kind"] == "withdraw" and y.get("target") in out}
                out.add(c)
    if "devlist_revocations_left_out" not in MUT:
        import key_end as _KE
        for k in ever:
            out |= {e["id"] for e in _KE.revocations(S, k) if e.get("id") in by}
    if "devlist_records_left_out" not in MUT:
        keys = set()
        for i in out:
            r = by[i]
            keys |= {r["signer"]} | set(r.get("to", ())) | ({r["target"]} if r.get("target") else set())
        out |= {q["id"] for q in S.Cs if q["kind"] == "offer" and q.get("scope") == "registered" and q.get("obj") == q["signer"]
                and q["signer"] in keys}
    if "devlist_cited_handed_out" in MUT:
        out |= {n for i in list(out) for n in cited(by[i]) if n in by}
    return frozenset(out)


def next_change_names(S, obj, removing=(), own=None):
    """The rows the next change of the list `obj` must name (PERSONS_AND_DEVICES.md D14b; a row is judged by its own past), over
    the concluded set S: `(heads, cites)`, each sorted. HEADS: the list's newest places (the tips: Seats.tips; the landing of a
    one-day change is its tip), every change in force that another does not have in its past being a tip. CITES: every answer
    through which a change in their past landed (a counted change's assents, `quorum_standing` landed) that is not itself in the
    past of those tips: a yes that landed a change is needed because a later row that names only the head is judged by its own
    past and would count the change without it. A one-day change's landing names its answers, so they are in its past.
    `removing`: the keys the change drafted removes (empty for an addition or any other change). A removal names no change that
    a key it removes landed ALONE (by the one-day path), and none built on one: named as a head it would put the removed key's
    own additions into the count against it. The caller of such a removal sees the newest places BEFORE those changes, and the
    answers behind them; the changes built on a one-day addition of the removed key are not in its past, so they are not in
    force in the removal's own reading, whoever approved them.
    `own`: the key that writes the row. A change of the list that is void for it (D7b: one key carried it alone, beside a change
    `own` signed or acknowledged) is not named, nor one built on it: named as a head it would be in the count of the new row. One
    case names it all the same: the removal of the very key it added. Remove one key at a time, the key that signed first. With
    `own` None every reader's list is read. For the caller that writes the row: no count reads it.
    MUTATIONS next_names_heads_left_out: no tips; next_names_answers_left_out: no cites; next_names_lone_left_out: a one-day
    change's landing is no tip; next_names_exception_unread: a removal names the removed key's lone changes;
    next_names_own_unread: what is void for the writer is named; next_names_void_kept_out: also where it added the key removed;
    next_names_first_records_left_out: the list's other first records are not named."""
    Q = Seats(S)
    # every first record of one key is the one head of its list (head_map): the list is asked by any of them, and a row over any of them is
    # a row of the list
    al = lambda x: Q.hm.get(x, x)
    obj = al(obj)
    skip = set()
    if removing and "next_names_exception_unread" not in MUT:
        mine = {L["id"] for L in landed_alone(S, S.Cs, Q.stale) if al(S.by[L["of"]].get("obj")) == obj
                and S.by[L["of"]]["signer"] in removing}
        bad = mine | {S.by[i]["of"] for i in mine}
        skip = bad | {r["id"] for r in S.Cs if r["id"] not in bad and set(S.anc[r["id"]]) & bad}
    if own is not None and "next_names_own_unread" not in MUT:
        mine_ = Seats(S, own=own)
        seen = {L["id"] for L in landed_alone(S, S.Cs, mine_.stale)}
        adds = lambda r: "next_names_void_kept_out" not in MUT and r is not None and bool(set(r.get("to") or ()) & set(removing)) \
            and r["kind"] in ("offer", "open")
        skip = set(skip) | {i for i in mine_.stale if al(S.by[i].get("obj")) == obj and not adds(S.by[i])} \
            | {L["id"] for L in landed_alone(S, S.Cs, Q.stale) if L["id"] not in seen and al(S.by[L["of"]].get("obj")) == obj
               and not adds(S.by[L["of"]])}
    tips = Q.tips(obj, skip)
    if "next_names_lone_left_out" in MUT:
        tips = [t for t in tips if t["kind"] != "landing"]
    heads = {t["id"] for t in tips}
    past = set(heads)
    for h in heads:
        past |= set(S.anc[h])
    cites = set()
    if "next_names_answers_left_out" not in MUT:
        for c in S.Cs:
            if al(c.get("obj")) == obj and c["id"] in past and self_roster_change(c) \
                    and quorum_standing(S.Cs, lambda i: S.anc[i], c) == "landed":
                cites |= {a["id"] for a in S.Cs if a["kind"] == "answer" and a.get("of") == c["id"]
                          and a.get("says") in ("assent", "approve") and a["id"] not in past}
    # every first record of the list that is held and is not in the past of those tips (KEY_KIND.md 5d): the new change is read by its own past,
    # and the first key's place on the list from the first records that past holds. With all of them named it reads the list as this reader
    # does, whichever first record the tips' own pasts hold and whichever has the lesser id: so whoever holds a first key cannot stop the
    # list's next change by signing a further first record that says `agent` (MUTATION next_names_first_records_left_out)
    fam = founding_family(S.by[obj]) if obj in S.by else None
    if fam is not None and "next_names_first_records_left_out" not in MUT:
        cites |= {g["id"] for g in S.Cs if founding_family(g) == fam and g["id"] not in past}
    return sorted(set() if "next_names_heads_left_out" in MUT else heads), sorted(cites)


def person_live(S, P, o, t=None):
    """The owner `o` (a person, named by its first key, or a voice by its first room key) still has a live key at `t`: one key
    of the person ever seated and not evicted that has not revoked itself (key_revoked, with its stated moment). The test
    "is the owner revoked" for a person is that it has NO live key left: its first key revoking itself leaves its other
    devices (R2, D12); a lone key that revoked itself leaves none. MUTATION person_live_first_key_only: the name's own key."""
    if "person_live_first_key_only" in MUT: return not key_revoked(P, o, t)
    cand = {k for k in {o} | set(person_keys_ever(S, o)) if not key_evictions(S, k)}
    return any(not key_revoked(P, k, t) for k in cand)


def live_owner(S, node, t=None, gate=None, room=ANY_ROOM):
    """The live owner of key `node` over the concluded set S, with no instant: the one owner reading, Seats.owner, as
    nodes_of reads it (its inverse: n is in nodes_of(S, o) exactly when live_owner(S, n) is o). None where no owner
    offer is over the key, where the node key or its owner revoked itself, or where there is no one owner (two live
    owners, a withdrawn or revoked binding, an unaccepted re-binding). audience.receives reads it.
    The owner's revocation of the node key (CC 2.4.1.1, #114) ends the binding it names: no owner, the node key live.
    MUTATION live_owner_revocation_unread: the owner's own revocation not read.
    `room` (OWNERS.md): ANY_ROOM is the general owner (the person's bindings; where none was ever held, the room-key
    bindings of one room class); a room id is the owner in that room (live_owner_in)."""
    P = list(S.Cs)
    if node in S.by or not any(q["kind"] == "offer" and q.get("scope") == "owner" and q.get("obj") == node for q in P):
        return None
    if key_revoked(P, node, t):
        return None
    o = Seats(S, gate=gate).owner(node, t, live=True, room=room)
    if o is None or (not person_live(S, P, o, t) and "live_owner_revocation_unread" not in MUT):
        return None
    return o


def _row_covers(q, t):
    """A row's own signed term covers the instant t: asserted_at <= t < expires_at (a term not stated is open)."""
    return (q.get("asserted_at") is None or q["asserted_at"] <= t) and (q.get("expires_at") is None or t < q["expires_at"])


def live_binding(S, node, t=None, gate=None, room=ANY_ROOM):
    """The live owner of `node` with EVERY binding row that seats it (CC 2.4.1.1: where one row between two keys is the
    whole record, that row is the head; CC 3.4.7.3: a same-owner refresh is idempotent): {"owner", "bindings"}; None
    where live_owner is None. Several live rows of the SAME owner (re-signed at room scope and at federation) are one
    owner, all returned, none picked (TEXT + as shipped: persist owner_of; a trace names them all in refs.head); only
    distinct owners give no owner. `gate`: see Seats. With `t`, only binding rows whose offer covers t. MUTATION binding_picks_least: the
    least row id alone."""
    o = live_owner(S, node, t, gate, room)
    if o is None: return None
    Q = Seats(S, gate=gate)
    ids = sorted({r["offer"] for r in Q.owner_rows(node, t, True, room) if r["k"] == o and (t is None or _row_covers(S.by[r["offer"]], t))})
    if not ids: return None
    if "binding_picks_least" in MUT: ids = ids[:1]
    return {"owner": o, "bindings": ids}


def live_owner_in(S, node, room, t=None, gate=None):
    """The owner of key `node` IN ROOM `room` (OWNERS.md rule 2): the one owner over the bindings whose owner is a room key of
    a voice of that room; bindings in other rooms and by persons are not read; two voices of one room are none; the
    re-binding rule runs within the class. `room` None reads the voices whose record states no room (one class)."""
    return live_owner(S, node, t, gate, room)


def live_binding_in(S, node, room, t=None, gate=None):
    """live_binding of the owner in `room`: {"owner", "bindings"} or None (OWNERS.md rule 4)."""
    return live_binding(S, node, t, gate, room)


def is_binding(t):
    """t is an owner-binding row: an offer of scope `owner` (one row, the owned key's statement and the owner's)."""
    return t["kind"] == "offer" and t.get("scope") == "owner"


def _held_past(G):
    """(rows, past) of the state G as the act reading takes them: every concluded row held, and `a in the past of b`."""
    return list(G.Cs), (lambda a, b: a in G.anc.get(b, ()))


def rebinding_drops(S, recs, rebinds, klass):
    """THE RE-BINDING RULE (CC 2.4.1.1; standing.answers): of the owner seats `recs`, those an owner offer in `rebinds` ((id, class) of each concluded owner
    offer over the node; class None: every class) has the seat's own offer in its causal past, of the seat's class, are ended: a stint, not a rival.
    The one reading of it, for the owner reading (`Seats.owner_rows`) and for a guardian's step-down (`_ender`)."""
    return [r for r in recs if not any(q != r["offer"] and r["offer"] in S.anc[q] and (c is None or c == klass(r["k"])) for q, c in rebinds)]


def binding_authored(S, r, gate=None):
    """The owner seat `r` (owner statement key r["k"], binding offer r["offer"]) read as the binding's `author` (CC
    2.6.1.3: "An authored family's payload carries `author`, the `iss` of the one who authors the row"; CC 2.6.1.7: "A
    statement's key MUST be a key of its `iss`"): the seat with its owner the AUTHOR, where the statement's key is the
    author or a key of the author's person read in the binding's own past; None (the binding concludes nothing) where
    the row states no author or the statement's key is neither. The rule (CC 2.6.1.3, CC 3.2, CC 4.4.3): the binding
    concludes only where the party its statement's key speaks for, read in the binding's own past (the binding
    included), is the one its `author` names: rep_of(P, kid) is not none and is the author; a key that is its own
    author is asked the same. So a key bound under an identity owns nothing by a binding it authors under its own
    reference. The link is read by `rep_for_act` (R3). MUTATIONS binding_link_in_past_only (the reading before: the link in
    the binding's own past), binding_owner_from_kid (the owner is the statement's key and `author` is never
    read), binding_author_unchecked (any statement key seats, its owner the author), binding_author_own_party_unread
    (a statement key that is the author is not asked what party it speaks for)."""
    if "binding_owner_from_kid" in MUT: return r
    o = S.by[r["offer"]]
    a = o.get("author")
    if a is None: return None
    if "binding_author_unchecked" not in MUT and not (r["k"] == a and "binding_author_own_party_unread" in MUT):
        Pb = [x for x in S.Cs if x["id"] == o["id"] or x["id"] in S.anc[o["id"]]]
        v0 = rep_of(Pb, r["k"])
        if "binding_link_in_past_only" in MUT:
            v = v0
        elif v0 is not None and v0 == a:
            # what concluded in the binding's own past stays (a link only adds): it is taken away only by an EVICTION of the
            # key that does not reach the binding (a removed device's act, R3), never by a key's own revocation (read by
            # live_owner, revoked_at, with its stated moment)
            Pa = gate.Cs if gate is not None else S.Cs
            anc = (gate if gate is not None else S).anc
            # (what an eviction reaches is the one reading, end_reaches_in: its request's past and its trusted_through; MUTATION
            # binding_end_past_only: its past alone)
            Sg = gate if gate is not None else S
            pst = lambda x, y: x in Sg.anc.get(y, ())
            gone = any((o["id"] not in anc.get(e["id"], ())) if "binding_end_past_only" in MUT
                       else not end_reaches_in(Sg.by, pst, e, o["id"]) for e in key_evictions(Sg, r["k"]))
            v = None if gone else v0
        else:
            # R3 (PERSONS_AND_DEVICES.md): a device claims a node for its person. The link comes from everything the reader
            # holds, whether or not the row names it; a removal that does not have the binding in its past takes its
            # authority. A key's own revocation is not an end read here (live_owner reads it, with its moment)
            P, past = _held_past(gate if gate is not None else S)
            P = [x for x in P if x["kind"] != "revoke" and not (x["kind"] == "unseat" and x.get("scope") == "registered")]
            v = rep_for_act(P, past, o["id"], r["k"])
        if v is None or v != a: return None
    return dict(r, k=a, by=r["k"])


def binding_voice(t, w, P, past=None):
    """The signer of withdrawal `w` is a voice of owner-binding `t` (CC 2.4.1.1; CC 2.6.1.3): the node key (the row's
    signer), the owner's statement key, the author, or a key of the author's person read in `w`'s own past `P`. A cosigner presented beside them is no voice of the binding, so its withdrawal ends
    nothing. MUTATION binding_stray_cosigner: every presented cosigner is a voice. `P`: the rows of `w`'s past (`w` not
    among them: the past of a withdrawal does not hold it)."""
    s = w["signer"]
    if "binding_stray_cosigner" in MUT: return s in signers(t) or s in t["to"]
    a = t.get("author")
    if past is not None and a is not None:
        # R3 (PERSONS_AND_DEVICES.md): any live device of the person withdraws the binding, the link read from everything held
        # (`P`, every row held, with `past`), and a removed device's withdrawal counts only where the removal has it in its past
        if s == t["signer"]: return True
        # (the withdrawal itself and the rows that have it in their past are not read: they cannot reach it, and reading
        # them would read this very conclusion)
        P = [x for x in P if x["id"] != w["id"] and not past(w["id"], x["id"])]
        v = rep_for_act(P, past, w["id"], s)
        return v is not None and v == a
    if s == t["signer"] or s in t["to"] or s == t.get("author"): return True
    if a is None: return False
    v = rep_of(P, s)
    return v is not None and v == rep_of(P, a)


def owner_revoked(S, node, r, gate=None):
    """The owner seat `r` (owner key r["k"], binding offer r["offer"], over `node`) is ended by the OWNER's revocation of
    the node key (CC 2.4.1.1 "Who may revoke a key", ruled 2026-12-13; #114): a concluded `revoke` row of `node` that
    names the binding in its head, signed by the owner or by a key of the owner's person read in the revocation's OWN
    past (the same voice, rep_of). It ends that binding only; any other signer concludes nothing here (the signer
    table's key_revocation_no_standing). A `revoked_after` on it is ignored (key_revoked reads only the key's own).
    MUTATION owner_revocation_any_binding: it ends every binding of the owner over the node, not the one it names."""
    for q in S.Cs:
        if q["kind"] != "revoke" or q.get("key") != node: continue
        if "owner_revocation_any_binding" not in MUT and r["offer"] not in q.get("head", ()): continue
        if "owner_revoked_link_in_past_only" in MUT:
            if q["signer"] == r["k"]: return True
            P = [x for x in S.Cs if x["id"] in S.anc[q["id"]] or x["id"] == q["id"]]
            v = rep_of(P, q["signer"])
            if v is not None and v == rep_of(P, r["k"]): return True
            continue
        # R3: any live device of the owner's person ends the binding by revoking the node key; the link from everything held,
        # a removed device's revocation counted only where the removal has it in its past. `r["k"]` is the person (the author)
        P, past = _held_past(gate if gate is not None else S)
        v = rep_for_act(P, past, q["id"], q["signer"])
        if v is not None and v == r["k"]: return True
    return False


def owner_at_rows(S, node, at_rows, room=ANY_ROOM):
    """The owner-binding of `node` read at each row of `at_rows` (ids), each in that row's OWN causal past (Constitution
    T1, 2026-12-04; CC 2.4.1.1 rule 5): live_binding over the concluded rows in the row's past, the row itself included.
    A row not held or not concluded gives None. By causal past, never by instant. MUTATION owner_read_at_head: every
    row reads the owner over the whole set; gate_in_past_only: the registration read in the row's past only; gate_reads_end_whole:
    the owner key's revocation read from the whole set.

    Which owner comes from the row's own past (the binding, its withdrawal, the key ends). ONLY the person-registration gate
    (that a registration of the owner key as a person is HELD) is read from the whole concluded set `S` beside the cut: on the
    wire an owner-binding names no row, so the registration is never in a trace's past (Constitution, T1 clarification,
    2026-12-04). The gate reads no end of anything. It moves a reading from no owner to the one owner the binding names where a
    registration is held, AND (CC 8.3.4, machine_kinds) from the owner back to none where a held record or binding types the owner's key `node` or `agent`:
    the old promise "never back" no longer holds, so a reader keeps no owner answer past the arrival of a record of the owner key. Readers holding
    different sets differ only as none vs answer."""
    out = []
    for rid in at_rows:
        if rid not in S.by or not S.C.get(rid):
            out.append(None); continue
        if "owner_read_at_head" in MUT:
            out.append(live_binding(S, node, room=room)); continue
        keep = {q["id"] for q in S.Cs if q["id"] in S.anc[rid]} | {rid}
        got = live_binding(CK.concluded(S.rows, lambda r, P, past: r["id"] in keep), node, gate=S, room=room)
        if got is not None and "gate_reads_end_whole" in MUT and key_revoked(list(S.Cs), got["owner"], None): got = None
        out.append(got)
    return out


def one_owner(S, node, rows):
    """The one owner every row of `rows` names for `node`, each read in its own causal past (T1; CC 3.1.8.1): ("ok", o),
    ("no_rows",), ("no_owner", id) the first row reading no owner (before any split), ("two", a, b) the first two
    distinct owners met. MUTATION owner_split_unseen: the first owner is the answer whatever the others read."""
    if not rows: return ("no_rows",)
    got = owner_at_rows(S, node, rows)
    for rid, g in zip(rows, got):
        if g is None: return ("no_owner", rid)
    one = got[0]["owner"]
    for g in got:
        if g["owner"] != one and "owner_split_unseen" not in MUT: return ("two", one, g["owner"])
    return ("ok", one)


def owner_confers(S, node, caller, scope, t=None):
    """Whether the live owner of `node` has conferred `scope` on `caller` (CC 2.6.1.9: a scoped delegation seats only
    with that statement: the owner's offer and the delegate's own acceptance, both read by Seats): {"owner", "offers"}
    or None. The caller's seat in a scope that COVERS the one asked: a held `secrets` covers a wanted `secrets:reader`,
    never the reverse (TEXT, CC 4.5.5 "Sub-scope matching is directional"; as shipped, persist scope_covers); an
    owner's delegation to its own key confers nothing (Q7). MUTATIONS owner_confers_exact (equal scopes only),
    owner_confers_reversed (the child covers the parent), owner_confers_self (Q7 unread)."""
    b = live_binding(S, node, t)
    if b is None: return None
    owner = b["owner"]
    if owner == caller and "owner_confers_self" not in MUT: return None
    Q = Seats(S)
    mine = [r for r in K.sel(Q.recs, k=caller, obj=owner)
            if Q._has(r, scope) and Q._member(r) and (t is None or _row_covers(S.by[r["offer"]], t))]
    fold = Q.tips_fold(scope, owner)
    if not mine or not (fold is None or caller in fold): return None
    if "owner_confers_exact" in MUT: ok = lambda r: r["scope"] == scope
    elif "owner_confers_reversed" in MUT: ok = lambda r: covers(scope, r["scope"])
    else: ok = lambda r: covers(r["scope"], scope)
    offers = sorted({r["offer"] for r in mine if ok(r)})
    return {"owner": owner, "offers": offers} if offers else None


def members_at_row(S, row_id, room):
    """The keys on `room`'s roster at the head of the held row `row_id`: the row's own head and its concluded past, read
    by members_at, for the `member` seats and the agent seats (TEXT, CC 4.5.13: on the roster for content, wraps and
    audience) and, in an infrastructure community only, the node seats (TEXT CC 4.4.3.19; as shipped, persist
    subject_within_audience). ("wait", id) where the row or a head it names is not held. MUTATIONS members_at_row_self
    (the row itself read as the head), members_at_row_member_only, members_at_row_nodes_anywhere."""
    r = S.by.get(row_id)
    if r is None: return ("wait", row_id)
    heads = tuple(r.get("head", ()))
    for h in heads:
        if h not in S.by: return ("wait", h)
    if "members_at_row_self" in MUT: heads = (row_id,)
    return roster_at_heads(S, [q for q in S.Cs if q["id"] in S.anc[row_id]], room, heads)


def roster_at_heads(S, P, room, heads):
    """members_at_row for a row whose concluded past is P and whose heads are `heads`, held or not yet written."""
    past = lambda a, b: a in S.anc[b]
    out = set(members_at(P, past, room, heads, "member"))
    if "members_at_row_member_only" in MUT: return frozenset(out)
    out |= members_at(P, past, room, heads, AGENT)
    if kind_of(S.by, room) == "infrastructure" or "members_at_row_nodes_anywhere" in MUT:
        out |= members_at(P, past, room, heads, NODE)
    # the same roster as live_roster: less the keys that revoked themselves in the row's own past
    # (MUTATION members_at_row_revoked_unread)
    if "members_at_row_revoked_unread" in MUT: return frozenset(out)
    return frozenset(k for k in out if not key_record_ended(P, k))


def live_holders(S, s, o):
    """The keys holding scope `s` over `o` that have not revoked themselves: Seats.holders less the keys of a
    self-revocation (key_record_ended, the one check live_owner and nodes_of read). MUTATION live_holders_unread."""
    hs = Seats(S).holders(s, o)
    if "live_holders_unread" in MUT: return hs
    return frozenset(k for k in hs if not key_record_ended(list(S.Cs), k))


def live_roster(S, room):
    """THE ONE LIVE ROSTER of `room` over the concluded set S: Seats.roster (the member, agent and node seats: what
    content, wraps and audience read) less the keys that revoked themselves (key_record_ended, the one check live_owner,
    nodes_of and live_holders read). members_at_row is the same reading at a row's own past. MUTATION live_roster_unread."""
    hs = Seats(S).roster(room)
    if "live_roster_unread" in MUT: return hs
    return frozenset(k for k in hs if not key_record_ended(list(S.Cs), k))


def room_key_recipients(S, room, allows=None, agents_on=None):
    """WHO IS GIVEN THE ROOM'S KEY: ONE answer per room (ONE_LIST.md point 3), built from the persons of the room's own place and nothing else.
    In a private room: the live room keys of the seated voices, each read from the voice's roster placed in that room (person_keys in the room's
    place). Elsewhere: the live keys of the seated identities' own rosters (person_keys outside every private room), and the nodes their keys own
    (nodes_of), less each node whose owner's allow list does not name the room; where the room is a person's `self`, also the agent keys the person
    owns on the nodes that serve `self`. `allows(node, room)`: whether the node's owner's allow list names the room (None: every node's does);
    `agents_on(node)`: the keys of the agents owned on the node where it serves `self` (None: no node does). Both are the host's facts of the
    owner's own rows, which the seat model does not hold. Read over the concluded set S, at no instant, as person_keys is. A sorted list.
    MUTATIONS recipients_by_parts: every list together (no place); recipients_nodes_unfiltered: a node the allow list does not name is kept;
    recipients_agents_everywhere: the agents on self's nodes go with every room's key."""
    P = list(S.Cs)
    by = {q["id"]: q for q in P}
    place = None if "recipients_by_parts" in MUT else (room if voiced_room(by, P, room) else None)
    if "recipients_by_parts" in MUT: place = ANY
    with in_place(place):
        if kind_of(by, room) == "self":                          # a person's own room: the person whose list it is
            persons = frozenset((person_key(P, room),))
        else:
            roster = live_roster(S, room)
            persons = as_persons(roster, P, room, room=room) if not keys_counted(P, room) else frozenset(roster)
        out = set()
        for p in persons:
            if p is not None: out |= set(person_keys(S, p, place))
    if place is not ANY and place is not None:
        return sorted(out)                                        # a private room's keys are room keys: no node signs under its own key there
    nodes = set()
    for k in set(out):
        nodes |= set(nodes_of(S, k))
    if allows is not None and "recipients_nodes_unfiltered" not in MUT:
        nodes = {n for n in nodes if allows(n, room)}
    out |= nodes
    if agents_on is not None and (kind_of(by, room) == "self" or "recipients_agents_everywhere" in MUT):
        for n in nodes: out |= set(agents_on(n))
    return sorted(out)


def count_persons(P, obj, base, vs, voters=None, apart=None, nears=None, acts=(), past=None):
    """The one reading of a count by person (ruled on CIRISConstitution#224): (the base, the voices), the base
    counted by member (as_persons), the voices mapped to persons and held to the voting base (`voters`, else the
    base), and who is set apart BY PERSON from both, so their own devices are them: the keys the counted row names (`apart`: a recall's holder, read at that row),
    and the authors of the acts it judges (`acts`: a lift's removal, a receipt's, read at the act: act_author). Every count reads it: the seat rule's count
    and lift, the fold, the count's receipt."""
    # P is the counted row's own past: a key that a row of it has seated in the room as a machine signs there as itself (rep_of): it is
    # no voice of its person. The base is read by the list, so a seat that key holds counts as its person's
    # the count's place: the rosters of a private room's count are the voices' rosters placed in that room; every other count reads the
    # identities' own (ONE_LIST.md point 2)
    with in_place(count_place(P, obj)):
        b = as_persons(base, P, obj, room=obj)
        # (`nears`: votes on rows of their own, each read at its own past, objection_rows)
        ks = frozenset() if apart is None else apart_persons(P, obj, apart)
        for x in acts: ks = ks | act_author(P, past, obj, x)
        # (who is set apart takes no key: the others are placed without them)
        return b - ks, persons_of(vs, base if voters is None else voters, P, obj, room=obj, near=P, nears=nears, less=ks)


def count_place(P, obj):
    """The place a count over `obj` reads its persons in: `obj` itself where it is a private room, else outside every private room (ANY with
    MUTATION count_place_unread: a count reads every list together, as before, though the page's own readings take the place). Which roster a name means is read
    from where the row is placed, never from the name."""
    if "place_unread" in MUT or "count_place_unread" in MUT: return ANY
    if obj is None: return ANY
    return obj if voiced_room({q["id"]: q for q in P}, P, obj) else None


def voiced_room(by, P, obj):
    """`obj` is a private room that has a voice placed in it: a voice's founding record carrying `room` = obj. A private room none of whose voices is
    placed (the room of a world that seats identity keys, as before) is read with every list together, as it always was (ONE_LIST.md 5, asked)."""
    return private_room(by, obj) and any(KINDS.get(q.get("scope")) == "voice" and q.get("room") == obj for q in P)


def deputy_holder(x, by):
    """The holder whose seat the act `x` counts under, where a deputy signed it (`under_edge`): the delegator of the top edge of its chain; else None.
    CC 4.5.4: "A deputy's act counts under the seat it hangs from"; CC 4.5.5: a delegation "attenuates, never expands". In the members' check of the act
    (the lift, the objections, the base they are counted over) that holder is apart as the act's author is: the answer of the Constitution's session of
    2027-01-02 (CIRISConstitution#338; the steward may overturn it, #328). MUTATION deputy_holder_counted: none, so the holder gains a voice by signing
    through a deputy."""
    if x.get("under_edge") is None or "deputy_holder_counted" in MUT: return None
    seat, chain, why = deputy_chain(x, by)
    return chain[-1]["signer"] if why is None else None


def act_author(P, past, obj, x):
    """The keys the author of act `x` counts as where a row of `obj` judges that act (a lift of a removal, the room's receipt of it, an admission of the key it
    removed): the party whose act it was, read AT THE ACT as the standing it was made by is (lone_holder). Nothing that happens to the key afterwards makes the
    act somebody else's, or lets its author judge it: not its removal from the person's list, and not a machine's seat the room gives it (KEY_IN_ROOM.md 2b).
    MUTATION author_at_count: who the key is at the row that counts."""
    k = x["signer"]
    h = deputy_holder(x, {q["id"]: q for q in P})          # a deputy's act: the holder whose seat it counts under is apart as the author is
    if h is not None: return act_author(P, past, obj, dict(x, under_edge=None, signer=h)) | act_author(P, past, obj, dict(x, under_edge=None))
    if keys_counted(P, obj) or "apart_by_key" in MUT: return frozenset((k,))
    if "author_at_count" in MUT: return apart_persons(P, obj, k)
    ks = person_set(P, k, past, x["id"])
    return frozenset((k,)) | ks | frozenset(rep_of(P, j, member=True) for j in ks - {k})


def apart_persons(P, obj, apart):
    """The keys a count sets apart BY PERSON: the named keys and every counted key of their persons (the representative
    and the member key of each), so a person's other devices are it; by key alone where the room counts keys."""
    ks = frozenset({apart}) if isinstance(apart, str) else frozenset(apart)
    if not keys_counted(P, obj) and "apart_by_key" not in MUT:   # MUTATION apart_by_key: only the key itself apart
        # (a key the room has seated as a machine is itself, and nobody whose list names it. MUTATION named_key_by_list: its person by the list is apart too)
        mine = set() if "named_key_by_list" in MUT else {k for k in ks if machine_here(P, None, obj, k)}
        ks = ks | {rep_of(P, k) for k in ks - mine} | {rep_of(P, k, member=True, seat=obj) for k in ks - mine}
    return ks


def holds_good(L, p):
    """The rows a landed eviction holds good (its `trusted_through`): the PROPOSAL's. The one place that says whose. MUTATION landing_tt_read: the landing's."""
    return tuple(L.get("tt", ())) if "landing_tt_read" in MUT else tuple(p.get("tt", ()))


def landed_alone(S, Cs, V=frozenset()):
    """The self rosters' landings that are the head of their change: each frontier landing that STANDS (landed_windows) of
    a proposal that did not land by its count. Where the count landed it, the proposal is the head and the landing is not."""
    out = []
    for w in ("self_roster_evict", "self_roster_add"):
        for L, p, _, _ in landed_windows(S, Cs, w, V):
            if not (self_roster_change(p) and quorum_standing(Cs, lambda i: S.anc[i], p) == "landed"): out.append(L)
    return out


def dead_landings(S, Cs, V):
    """The landings of a self roster's proposal that stand through no landing and landed by no count: undone at this reading."""
    standing = {p["id"] for w in ("self_roster_evict", "self_roster_add") for _, p, _, _ in landed_windows(S, Cs, w, V)}
    dead = set()
    for L in Cs:
        if L["kind"] != "landing" or L.get("says") != "landed": continue
        p = S.by.get(L.get("of"))
        if p is None or p.get("window") not in ("self_roster_evict", "self_roster_add") or p["id"] in standing: continue
        if self_roster_change(p) and quorum_standing(Cs, lambda i: S.anc[i], p) == "landed": continue
        dead.add(L["id"])
    return dead


def dead_landing_heads(S, Cs, V):
    """The rows that name an undone landing as a head (read by the plant undone_head_voids alone)."""
    dead = dead_landings(S, Cs, V)
    return frozenset(x["id"] for x in Cs if set(x.get("head", ())) & dead and x["id"] not in V)


def fallen_counts(S, Cs, V):
    """The counted changes of a device list (or a voice's list of room keys) whose count no longer holds once the one-day changes
    in their past that were undone are taken out (CC 3.3.6.4: "counted over the roster as that head reads, with the landing or
    without it", read at the reader): counted again over their own past and answers without those landings, an undone landing
    named as a head standing for the heads its proposal names. A removed device that comes back by its objection is in the
    count again, so what the other added alone in between does not stand. MUTATION undone_head_own_past: not counted again."""
    dead = dead_landings(S, Cs, V) if "undone_head_own_past" not in MUT else set()
    return falls_without(S, Cs, dead, V)


def falls_without(S, Cs, dead, V=frozenset()):
    """The counted changes of a list (none of V) whose count is not met once the landings `dead` are taken out (fallen_counts)."""
    if not dead: return frozenset()
    def heads(hs, seen=frozenset()):
        out = []
        for h in hs:
            if h in dead and h not in seen: out += heads(S.by[S.by[h]["of"]].get("head", ()), seen | {h})
            else: out.append(h)
        return tuple(dict.fromkeys(out))
    rows = [x for x in Cs if x["id"] not in dead]
    return frozenset(x["id"] for x in Cs if self_roster_change(x) and x["id"] not in V and S.anc[x["id"]] & dead
                     and quorum_standing(rows, lambda i: S.anc[i], dict(x, head=heads(x.get("head", ())))) != "landed")


def named_on(S, Cs, base):
    """`base` and every row that names one of it as a head, directly or through the heads between (a landing stands on the change
    it lands). A row that only has one of them in its past is not built on it (D7: what is not in force puts nothing behind it).
    MUTATION built_by_past: it is."""
    if "built_by_past" in MUT:
        return frozenset(base) | frozenset(x["id"] for x in Cs if S.anc[x["id"]] & frozenset(base))
    out, changed = set(base), bool(base)
    while changed:
        changed = False
        for x in Cs:
            if x["id"] not in out and any(h in out for h in (x.get("head") or ())):
                out.add(x["id"]); changed = True
    return frozenset(out)


def lost_with(S, Cs, L):
    """The changes that are not in force once the landing L is undone: those whose count it carried, and those built on them."""
    return named_on(S, Cs, falls_without(S, Cs, {L}))


def open_window_void(S, Cs, pend, V):
    """The rows built on a self roster's proposal that did not land by its count, which are void with it: every row that names
    the proposal as a head (named_on) EXCEPT its own window's rows (the held row, the answers, the landing, a withdrawal of
    those) and, where the proposal landed through a landing that stands, the rows that have that landing in their past.
    The proposal itself seats and ends nothing here (it is in `pend`). A proposal its count refused comes back through
    no landing. MUTATION open_window_void_all: every row built on it is void (the window's rows too)."""
    if "open_window_void_all" in MUT:
        return frozenset(x["id"] for x in Cs if S.anc[x["id"]] & pend)
    wins = {}
    for w in ("self_roster_evict", "self_roster_add"):
        for L, p, _, _ in landed_windows(S, Cs, w, V):
            if p["id"] in pend: wins.setdefault(p["id"], set()).add(L["id"])
    own = {x["id"] for x in Cs if x["kind"] in ("receipt", "answer", "landing") and x.get("of") in pend}
    own |= {x["id"] for x in Cs if x["kind"] == "withdraw" and x.get("target") in own}
    on = {q: named_on(S, Cs, {q}) for q in pend}
    def void(x):
        if x["id"] in own: return False
        return any(x["id"] in on[q] and x["id"] != q and not (wins.get(q) and wins[q] & S.anc[x["id"]]) for q in pend)
    return frozenset(x["id"] for x in Cs if void(x))


def landed_windows(S, Cs, window, V=frozenset()):
    """The self rosters' landed windows of one `window` that are at their head (head_current), read over BOTH lone-path
    windows: an addition and an eviction at one head, concurrent, cancel as two additions do."""
    if "landing_head_stale_unread" in MUT: return _raw_landed(S, Cs, window, V)
    both = _raw_landed(S, Cs, "self_roster_evict", V) + _raw_landed(S, Cs, "self_roster_add", V)
    return [w for w in head_current(S, both) if w[1].get("window") == window]


def _raw_landed(S, Cs, window, V=frozenset()):
    """THE ONE READING of a self roster's lone-path window that LANDED (CC 3.3.6.4, 4.5.13; the `self_roster_evict` and
    `self_roster_add` windows): each concluded landing that says `landed` of a concluded opener of `window`, with the
    roster's own scope: (landing, opener, scope, roster). A landing ends or seats only where it STANDS (CC 3.3.6.4,
    "Recount" and "The outcome"): the window's outcome under the recount (window.outcome) is `landed` and the landing is
    one of those that state it. A proposal contested, refused or open changes nothing: the target stays seated and the
    key of an addition is not seated. MUTATION landing_recount_unread: a concluded landing that says `landed` stands."""
    import window as WN
    out = []
    for L in Cs:
        if L["kind"] != "landing" or L.get("says") != "landed" or L["id"] in V: continue
        p = S.by.get(L.get("of"))
        if p is None or p.get("window") != window or not S.C.get(p["id"]): continue
        g = S.by.get(p.get("obj"))
        # only a person's own roster has these windows (the crate's roster_change_opener): over any other object the
        # landing is no roster change, and reading it would ask for the persons the seats themselves give
        if g is None or kind_of(S.by, g["id"]) not in SELF_KINDS: continue
        if "landing_recount_unread" not in MUT:
            got = WN.outcome(S, p["id"], "recount", landings=True)
            if not isinstance(got, tuple) or got[0] != "landed" or L["id"] not in got[1]: continue
        out.append((L, p, g.get("scope"), p["obj"]))
    return out


def head_current(S, ws):
    """The landed windows whose change is still at the head it names (H1): a landing seats or ends only where the head its
    proposal names is the newest counted change over the roster in the landing's own past (not counting the proposal's own
    landings), and no other landing of the same roster at that head is concurrent with it (two changes at one head, neither
    in the other's past: neither stands until both are signed again). MUTATION landing_head_stale_unread."""
    def newer(L, p):
        P = [q for q in S.Cs if q["id"] in S.anc[L["id"]] and not (q["kind"] == "landing" and q.get("of") == p["id"])]
        past = lambda a, b: a in S.anc.get(b, ())
        lone = not (self_roster_change(p) and quorum_standing(S.Cs, lambda i: S.anc[i], p) == "landed")
        return newer_head_in_past(p.get("head", ()), None, P, past, p["obj"], signers(p), lone)
    ok = [(L, p, sc, o) for L, p, sc, o in ws if not newer(L, p)]
    # (only two LONE landings cancel each other: a proposal that landed by its count is no fork of a lone landing)
    lone = [(L2, p2, sc2, o2) for L2, p2, sc2, o2 in ok
            if not (self_roster_change(p2) and quorum_standing(S.Cs, lambda i: S.anc[i], p2) == "landed")]
    def forks(L, p):
        return any(L2["id"] != L["id"] and p2["id"] != p["id"] and o2 == p["obj"] and tuple(p2.get("head", ())) == tuple(p.get("head", ()))
                   and L["id"] not in S.anc[L2["id"]] and L2["id"] not in S.anc[L["id"]] for L2, p2, _, o2 in lone)
    return [(L, p, sc, o) for L, p, sc, o in ok if not forks(L, p)]


def landed_adds(S, Cs, V=frozenset()):
    """The keys a landed self_roster_add seats: the opener's `to` (one shape: a `target` alone seats nothing), each that
    consented by its own
    signature on the opener (a seat is two consents)."""
    out = []
    for L, p, sc, obj in landed_windows(S, Cs, "self_roster_add", V):
        # a key already seated at the head the opener names is no roster change: no window lands it, it seats nothing new
        # (CC 3.3.6.4; MUTATION seated_rebind_counts)
        P = [q for q in Cs if q["id"] in S.anc[p["id"]]]
        past = lambda a, b: a in S.anc.get(b, ())
        seated = frozenset() if "seated_rebind_counts" in MUT or kind_of(S.by, obj) != "self" else \
            members_at(P, past, obj, p.get("head", ()), sc)
        for k in tuple(p.get("to") or ()):                         # the opener's `to` alone (no `target` fallback)
            if k in signers(p) and k not in seated: out.append((L, k, sc, obj))   # its own signature on the opener
    return out


# ---- a family's lone admission of a member: the window `family_lone_admit` (CC 3.3.4 "A member whose keys are lost";
# CC 3.1.3.2; CC 3.3.6.4; CC 4.5.13; the rulings of 2026-12-25; FAMILY_LONE_ADMIT.md) -----------------------------------
LONE_ADMIT_FLOOR = 259200            # 72 h: the least window, "set longer and never shorter" (CC 4.5.13, 4.5.12.5)
LONE_ADMIT_FIELD = "lone_admit_window_secs"


def lone_admit_secs(by, p):
    """The length of the window of family proposal `p`, in seconds: the policy member `lone_admit_window_secs` of the
    family's roster version in force at the head the proposal names (the founding record, or the newest record change in
    that head's past); absent, not a number, or under 259 200 it reads as 259 200 (the ruling of 2026-12-25: no unstated
    fact gives a shorter window; the caller supplies nothing). `by`: the rows read, by id. MUTATIONS window_floor_unread
    (a stated number under the floor is kept), window_founding_record_only (the founding record's member alone, no record
    change), window_version_unheaded (the newest version over every row, not the one at the proposal's head),
    window_default_short (an unstated member reads as no window)."""
    obj = p.get("obj")
    if "window_version_unheaded" in MUT: sub = by
    else:
        ids = set(p.get("head", ()))
        for h in tuple(ids):
            if h in by: ids |= K.ancestors(by, h)
        sub = {i: by[i] for i in ids if i in by}
    g = by.get(obj)
    if "window_founding_record_only" in MUT:
        vs = [g] if g is not None else []
    else:
        vs = record_newest(sub, obj)
    one = lambda x: ((0 if "window_default_short" in MUT else LONE_ADMIT_FLOOR) if not (isinstance(x, int) and not isinstance(x, bool))
                     else (x if "window_floor_unread" in MUT else max(x, LONE_ADMIT_FLOOR)))
    got = [one(q.get(LONE_ADMIT_FIELD)) for q in vs] or [one(None)]
    # versions of the record that stand together at the head and differ (a fork of it): never a shorter window than either
    # branch gives (MUTATION window_versions_floor: they read as none, the floor)
    if len(set(got)) > 1 and "window_versions_floor" in MUT: return LONE_ADMIT_FLOOR
    return max(got)


def family_proposal(p, by):
    """Proposal `p` is a membership proposal over a family: the one shape a lone admission rests on."""
    return p is not None and p.get("kind") == "proposal" and kind_of(by, p.get("obj")) == "family"


def family_lone_reason(S, Cs, p, L=None):
    """Why the lone admission of family proposal `p` seats nobody over the rows read (the page's lines 1 to 7, in its
    order), or None: the token of the text (`membership_*`), or `not_a_proposal`, `proposer_gone`, `already_member`. `L`: a landing, read over its own causal past; None: every concluded row held (no landing yet). The
    window itself (objections, its length) is read by window.outcome, not here. MUTATIONS role_unread (a proposal
    stating the founder role seats), agent_subject_seats (an agent subject), any_member_opens (under founder_only any
    member opens it), proposer_end_unread (the proposer's seat ended in the landing's past), second_landing_seats (a
    person already seated is seated again: no `already_member`), acceptance_unread (no acceptance asked)."""
    obj = p.get("obj")
    anc = S.anc[L["id"]] if L is not None else None
    P = [q for q in Cs if anc is None or q["id"] in anc]
    past = lambda a, b: a in S.anc.get(b, ())
    to = tuple(p.get("to", ()))
    if len(to) != 1: return "not_a_proposal"
    k = to[0]
    if role_of(p) not in (None, "member") and "role_unread" not in MUT: return "not_a_proposal"
    # (the subject's kind is asked of the proposal, the row that would give the seat: KEY_KIND.md 4)
    if "agent" in kinds_at_in(P, p["id"], k) and "agent_subject_seats" not in MUT: return "not_a_proposal"
    if proposal_expiry_reason(p) is not None: return "invalid_expiry"
    if "any_member_opens" in MUT:
        sub = [q for q in P if past(q["id"], p["id"])]
        if not emitter_active(p["signer"], sub, past, obj, p.get("head", ()), "member"): return "not_a_proposal"
    elif not proposal_vouched(p, P, past, obj): return "not_a_proposal"
    mem = seats_of(P).holders("member", obj)
    # (MUTATION lone_proposer_by_key: the proposer's seat is the signing key's, not the person's)
    seated_ = (p["signer"] in mem) if "lone_proposer_by_key" in MUT else acts_for(p["signer"], mem, P, obj, past, p["id"], person=True)
    if "proposer_end_unread" not in MUT and not seated_: return "proposer_gone"
    if k in mem and "second_landing_seats" not in MUT: return "already_member"
    pid = p["id"]
    accs = live_replies(P, past, k, pid, "accept")
    if "acceptance_unread" in MUT: return None
    if not accs:
        if live_replies(P, past, k, pid, "decline"): return "membership_declined"
        if any(q["kind"] == "accept" and q.get("answers") == pid for q in P): return "membership_acceptance_withdrawn"
        if taken_back(P, past, p): return "membership_proposal_expired"
        return "no_acceptance"
    why = []
    for a in accs:
        # with no landing to read, the reading is of the rows as if one landed before the proposal's end
        w = dict(L or {"id": "(no landing)"}, obj=obj, role=p.get("role"), asserted_at=L["at"] if L is not None and L.get("at") is not None else p.get("asserted_at"))
        if (a.get("role") or "member") != (p.get("role") or "member") and "acceptance_role_unread" not in MUT:
            why.append("membership_acceptance_mismatch"); continue
        r = admission(w, P, past, k, a)
        if r is None: return None
        why.append(r)
    return why[0]


def family_lone_landings(S, Cs, V=frozenset()):
    """The lone admissions of a family that LANDED and stand (CC 3.3.4, CC 3.3.6.4): each concluded `landed` landing of a
    family's membership proposal that the window's outcome under the recount states, over a proposal and a landing
    that seat the person by every line of the page (family_lone_reason: none gives a reason). A person is seated by the
    landing as a member; the landing is a roster head (landed_change). Returns (landing, proposal, scope, object). MUTATIONS
    landing_recount_unread (a concluded landing that says `landed` stands), lone_landing_unread (no lone landing seats)."""
    if "lone_landing_unread" in MUT or _LONE_BUSY: return []     # (the persons a landing is read by are not given by the landing)
    import window as WN
    out = []
    for L in Cs:
        if L["kind"] != "landing" or L.get("says") != "landed" or L["id"] in V: continue
        p = S.by.get(L.get("of"))
        if p is None or not S.C.get(p["id"]) or not family_proposal(p, S.by): continue
        if "landing_recount_unread" not in MUT:
            _LONE_BUSY.append(1)
            try: got = WN.outcome(S, p["id"], "recount", landings=True)
            finally: _LONE_BUSY.pop()
            if not isinstance(got, tuple) or got[0] != "landed" or L["id"] not in got[1]: continue
        if family_lone_reason(S, Cs, p, L) is not None: continue
        out.append((L, p, "member", p["obj"]))
    return out


_LONE_BUSY = []


def family_lone_state(S, pid, offered=()):
    """The page's answer for family proposal `pid` over the state S (FAMILY_LONE_ADMIT.md section 2), as a pair:
    ("seats", landing), ("refused", None), ("contested", None), ("pending", None), ("nothing", reason) or ("waits", row).
    S is a State from CK.arrive (its `waiting` names what an unkept row lacks); `offered`: the rows offered to it. The
    first line that holds is the answer: a row not held waits for it; a proposal that is no lone admission, a missing or
    refusing reply, an end of the proposer's seat or the person already seated give their reason; then the window: an
    objection refuses at once, a landing that is not the proposer's concludes nothing, the window not run is pending, and
    a landing that stands seats. A reader holding no landing reads the rows as if one landed now (no landing's past)."""
    import window as WN
    wt = getattr(S, "waiting", {})
    p = S.by.get(pid)
    if "lone_waits_unread" not in MUT:         # MUTATION lone_waits_unread: a row not held is read as no row
        if pid in wt: return ("waits", wt[pid][0])
        if p is None: return ("waits", pid)
        # a row of this proposal (a landing, a held row, an answer) that waits for a row it names
        for w in offered:
            if w["id"] in wt and w.get("of") == pid: return ("waits", wt[w["id"]][0])
    elif p is None: return ("nothing", "not_a_proposal")
    if not S.C.get(pid) or not family_proposal(p, S.by): return ("nothing", "not_a_proposal")
    Ls = [q for q in S.rows if q["kind"] == "landing" and q.get("of") == pid]
    conc = [q for q in Ls if S.C.get(q["id"])]
    stands = [L for L in conc if L.get("says") == "landed" and any(
        L["id"] == x[0]["id"] for x in family_lone_landings(S, S.Cs))]
    if stands:
        # a counted removal of the proposer beside the landing (neither in the other's past): the landing counts at its own
        # head, and the person is not seated from the removal's head on, for a reader that holds it (CC 3.3.4; the ruling of
        # 2026-12-25). MUTATION lone_beside_removal_unread: the person is seated
        if "lone_beside_removal_unread" not in MUT:
            Q = Seats(S)
            me = rep_of(S.Cs, p["signer"]) or p["signer"]
            for k, u, o in Q.ended:
                if o == p["obj"] and (u["kind"] == "unseat" or ("lone_beside_resignation" in MUT and u["kind"] == "withdraw")) and (rep_of(S.Cs, k) or k) == me and S.concurrent(u["id"], stands[0]["id"]):
                    return ("nothing", "proposer_gone")
        return ("seats", stands[0]["id"])
    base = conc[0] if conc else (Ls[0] if Ls else None)
    why = family_lone_reason(S, S.Cs, p, base)
    if why is not None: return ("nothing", why)
    got = WN.outcome(S, pid, "recount", landings=True)
    res = got[0] if isinstance(got, tuple) else got
    if res == "refused": return ("refused", None)
    if res == "contested": return ("contested", None)
    # a landing held and not concluded: the proposer's alone, with its own held row, else it concludes nothing
    for L in Ls:
        if S.C.get(L["id"]): continue
        rec = S.by.get(L.get("receipt"))
        if rec is None or rec["kind"] != "receipt" or rec["signer"] != L["signer"] or rec.get("of") != pid \
                or not WN.lone_concluder(L, p, S.rows, lambda a, b: a in S.anc.get(b, ())):
            return ("nothing", "not_concluder")
    for q in S.rows:
        if q["kind"] == "receipt" and q.get("of") == pid and not S.C.get(q["id"]): return ("nothing", "not_concluder")
    if res == "landed": return ("nothing", "landing_not_standing")
    return ("pending", None)




_GROUP_MEMO = {}


def group_void(S):
    """The removals that conclude nothing because, with the others at the same head, they would leave a device list with
    nobody on it (the ruling of 2026-12-16, D9b): the counted removals that stand and the lone-path landings of one self
    roster, read at one head, whose targets together are every live key there. Read at the reading S (the second removal
    arriving takes the first one back), not in a row's own conclusion. MUTATION group_removals_judged_alone."""
    if "group_removals_judged_alone" in MUT or "empty_list_removal_stands" in MUT: return frozenset()
    key = (id(S), frozenset(MUT))
    got = _GROUP_MEMO.get(key)
    if got is not None and got[0] is S: return got[1]
    if _GROUP_BUSY: return frozenset()          # the roster read at the head below is read without this rule
    _GROUP_BUSY.append(1)
    try:
        out = _group_void(S)
    finally:
        _GROUP_BUSY.pop()
    if len(_GROUP_MEMO) > 256: _GROUP_MEMO.clear()       # each entry keeps its state alive: a bounded memo
    _GROUP_MEMO[key] = (S, out)
    return out


_GROUP_BUSY = []


def _group_void(S):
    groups = {}
    for e in S.Cs:
        if e["kind"] == "unseat" and self_roster_change(e) and quorum_standing(S.Cs, lambda i: S.anc[i], e) == "landed":
            groups.setdefault((e.get("obj"), e.get("scope"), tuple(sorted(e.get("head", ())))), []).append((e["id"], set(e.get("to", ())), e))
    for L, p, sc, obj in landed_windows(S, S.Cs, "self_roster_evict"):
        t = p.get("target") if p.get("target") is not None else (p["to"][0] if p["kind"] == "unseat" and len(p.get("to", ())) == 1 else None)
        if t is not None:
            groups.setdefault((obj, sc, tuple(sorted(p.get("head", ())))), []).append((L["id"], {t}, L))
    out = set()
    for (obj, sc, head), xs in groups.items():
        if len(xs) < 2: continue
        row = xs[0][2]
        P = [q for q in S.Cs if q["id"] in S.anc[row["id"]]]
        mem = members_at(P, lambda a, b: a in S.anc[b], obj, head, sc)
        tg = set().union(*(x[1] for x in xs))
        if mem and mem <= tg: out |= {x[0] for x in xs}
    return frozenset(out)


def landed_evictions(S, Cs, V=frozenset()):
    """The self rosters' lone-path evictions that landed (CC 3.3.6.4, 4.5.13: the `self_roster_evict` window): each
    concluded landing that says `landed` of a concluded opener with a target, read as the counted eviction it is, an
    unseat of the target's seat in the roster's own scope (its `cuts`), at the landing."""
    ws = [(L, dict(p, target=t), sc, obj) for L, p, sc, obj in landed_windows(S, Cs, "self_roster_evict", V)
          for t in [p.get("target") if p.get("target") is not None else (p["to"][0] if p["kind"] == "unseat" and len(p.get("to", ())) == 1 else None)]
          if t is not None]
    # two concurrent landed evictions of each other (each one's target the other's opener, over one roster) are
    # contested (rule 4, CC 2.7.7 rule 5): neither lands, as where both object. The recount already contests each (the other's
    # opener and receipt are the target's rows concurrent with its landing), so this is the backstop and no plant breaks it (#220)
    def mutual(L, p, obj):
        return any(
            L2["id"] != L["id"] and o2 == obj and p2["target"] == p["signer"] and p["target"] == p2["signer"]
            and L["id"] not in S.anc.get(L2["id"], ()) and L2["id"] not in S.anc.get(L["id"], ())
            for L2, p2, _, o2 in ws)
    # the end's position is the landing's (its ancestors, its `names` as head); the rows it holds good are the PROPOSAL's
    # `trusted_through` (a field of the eviction's refs; a landing carries no other role: MUTATION landing_tt_read)
    return [dict(L, kind="unseat", to=(p["target"],), scope=sc, obj=obj, head=tuple(L.get("names", ())),
                 tt=holds_good(L, p),
                 cuts=(("seat", p["target"], sc, obj),))
            for L, p, sc, obj in ws if not mutual(L, p, obj) and L["id"] not in group_void(S)
            and not empties_list(dict(p, kind="unseat", to=(p["target"],), scope=sc, obj=obj),
                                 [x for x in S.Cs if x["id"] in S.anc[L["id"]]], lambda a, b: a in S.anc[b])]


def seats_of(rows):
    """The seats over a set of rows, each taken as concluded, kept once built: a head's past is read again by every
    row that names it, and a chain of lone removals reads every earlier one's (the run is polynomial in the chain,
    not exponential). The key is the rows themselves (by identity, held in the value so none is reused), the planted
    breaks switched on, the tables a check may change (what a seat holds, the policies, the enders), and HOW the build reads who signed a row: who the
    rows beside the heads are signed by (BESIDE), whether it is made inside a reading of held rows, which reads each act by its own past alone (_DEEP), and
    the links held beside (LINKS). Without these a build made for one reading answered another, by which was asked first."""
    key = (frozenset(id(q) for q in rows), frozenset(BESIDE[-1].items()) if BESIDE[-1] else None, _how(), bool(_LONE_BUSY), frozenset(MUT) | frozenset(CP.MUT), id(KEY_VIEW[-1]), id(HELD_RECORDS[-1]), repr(sorted(HOLDS.items())), repr(sorted(POLICY.items())),
           repr(sorted(ENDS.items())))
    got = _SEATS_OF.get(key)
    if got is None:
        got = _SEATS_OF[key] = (tuple(rows), Seats(CK.State(list(rows), {q["id"]: True for q in rows}), roster=False), LINKS[-1])     # (held, so that no id is used again)
    return got[1]


def agents_at(P, past, obj, heads, scope="member"):
    """The keys over obj at the heads that are in no count: an AI agent's seat (`agent`), a node's seat (`node`, over an infrastructure
    community), and a seat of `scope` or `member` that is an agent's PLACE (the row that gave it is the key's `agent` word or has it in its past:
    KEY_KIND.md 5a, 5b). Over a list of keys (a person's own, a voice's): the keys whose place on the list is a machine's of either kind (5c)."""
    out = frozenset()
    for sc in (AGENT, NODE):
        if any(q.get("scope") == sc for q in P):
            out |= members_at(P, past, obj, heads, sc)
    by = {q["id"]: q for q in P}
    if obj in by and kind_of(by, obj) in SELF_KINDS:
        return out | placed_at(P, past, obj, heads, by[obj]["scope"], "agent" if "node_speaks" in MUT else None)
    # a key that holds a member's seat in a PERSON's place beside a machine's seat: that seat is the person's and stays in the base, whether or not
    # the machine's seat stands, so no seating and no end of a machine's seat moves a base (KEY_IN_ROOM.md 4; its key casts no vote: seat_voice).
    # MUTATION both_seats_out_of_base: the key is out of the base while it holds the machine's seat, and back in it after
    if "place_counted" in MUT: return out      # MUTATION: a seat in a room that is an agent's place is counted as a person's
    out |= roster_at(P, past, obj, heads, True)
    if "both_seats_out_of_base" not in MUT: out -= roster_at(P, past, obj, heads, False)
    return out if scope in ("member", "founder", AGENT, NODE) else out | placed_at(P, past, obj, heads, scope, "agent")


def roster_at(P, past, obj, heads, machine):
    """Seats.roster_keys at the heads: the keys seated over room obj there in a machine's place, or in a person's."""
    if "meet_tips" in MUT: return frozenset()
    Q = seats_at(P, past, obj, heads)
    return frozenset() if Q is None else Q.roster_keys(obj, machine)


def counted_keys(P, past, obj, heads, scope="member"):
    """(over, voters): the keys a count over `scope` at the heads is taken of, and those whose signatures are its
    voices. Every count of a room is by person (CC 4.5.13: an agent "has no vote"; "a recall and an election count its
    persons alone"), so an agent's key is in neither, whatever scope it holds besides."""
    m = members_at(P, past, obj, heads, scope)
    if scope == AGENT: return m, m
    a = agents_at(P, past, obj, heads, scope)
    over = m | a if "agent_counted_over" in MUT else m - a      # MUTATION: the agent is counted over (no voice)
    voters = m | a if "agent_voice" in MUT else m - a           # MUTATION: the agent's signature is a voice
    return over, voters


def count_base(P, past, obj, heads, scope="member"):
    """(base, voters) of a count over `scope` at the heads, less the keys whose leaving is in the row's past (count_left): the
    one reading of who a counted row is counted over, by key (count_persons reads it by person). The seat rule's count and the
    count of a `keeps` row (keeps_counts) read it here."""
    mem, vot = counted_keys(P, past, obj, heads, scope)
    left = count_left(P, past, obj, scope)
    return mem - left, vot - left


def seated_after(P, past, obj, k, w, seats):
    """Whether P (a counted row's past) holds an offer over obj seating k, by `seats`, that has the leaving w in its own
    past: a seating of the key after its leaving. The one test of a re-admission, read by left_in_past and
    stay_ended_in_past."""
    if "readmit_unread" in MUT: return False
    return any(m["kind"] == "offer" and m.get("obj") == obj and k in m.get("to", ()) and seats(m) and past(w["id"], m["id"])
               for m in P)


def _past_in(P):
    by = {q["id"]: q for q in P}
    return lambda a, b: a in K.ancestors(by, b)


def left_in_past(P, obj, scope="member", past=None):
    """The keys whose own leaving is among P (a version's past) with no seating of the key in that scope after it
    there: a concluded withdrawal, signed by the key, of the acceptance or offer that seats it in `scope` over obj.
    KERNEL.md 6 and 7; RosterHead.lean leaving_binds_by_past: a version that has a key's leaving in its own past does
    not count that key, whatever head it names, unless a re-admission of the key after that leaving is in that past
    too (CIRISConstitution#218, pin list: a re-admitted member counts)."""
    if "leaving_unread" in MUT: return frozenset()
    by = {q["id"]: q for q in P}
    past = past or _past_in(P)
    out = set()
    for w in P:
        if w["kind"] != "withdraw": continue
        # the keys the signer signs as (a person's own leaving is its person's, from any live device), as a reader who holds P reads it: a removal of that
        # device from the list beside the leaving takes its authority. MUTATION leaving_by_own_past: the leaving's own past alone is read, so the person
        # keeps the seat and is left out of every later count
        ks = sorted(leavers(by, lambda x, y: past(x["id"], y["id"]), w, None if "leaving_by_own_past" in MUT else P)[0])
        if resigns(w):       # a resignation leaves the member and agent seats of the stays it ends
            if w.get("obj") == obj:
                stays = resigned_stays(w, by, past)
                for k in ks:
                    if any(o.get("scope") == scope and k in o["to"] for o in stays) \
                            and not seated_after(P, past, obj, k, w, lambda m: m["scope"] == scope):
                        out.add(k)
            continue
        t = by.get(w["target"])
        # a withdrawal that names a scope leaves that one seat of the row it withdraws (a founder's duty laid down)
        ts = w["scope"] if w.get("scope") is not None and "scope_unread" not in MUT else t.get("scope") if t else None
        # a withdrawal naming no scope of an admission (not a founding row) leaves every seat it gives its signer: a
        # founders' amendment's founder seat (scope `record`), an admission's founder role (MUTATION role_left_unread:
        # only the row's own scope)
        for k in ks:
            role = w.get("scope") is None and t is not None and t["kind"] == "offer" and t.get("obj") != t["id"] and \
                "role_left_unread" not in MUT and scope in seat_scopes(t, k)
            if t is None or t.get("obj") not in (obj, None) or (ts not in (scope, None) and not role): continue
            if (t["kind"] == "accept" and accepted_by(by, lambda x, y: past(x["id"], y["id"]), t, k)) \
                    or (t["kind"] == "offer" and k in t["to"]):
                if seated_after(P, past, obj, k, w, lambda m: m["scope"] == scope): continue
                out.add(k)
    return frozenset(out)


def stay_ended_in_past(P, past, obj):
    """The keys whose own end of a stay as a member of obj is among P (a counted row's past) with no admission of the
    key after it there: a count over the duty holders that has such an end in its past does not count that key, since
    the end ended its duty seats. The counted removal needs no such reading: it is a head, read by members_at."""
    if "leaving_unread" in MUT or "resign_keeps_duty" in MUT: return frozenset()
    by = {q["id"]: q for q in P}
    if not community(by, obj): return frozenset()
    return frozenset(k for w, k, g in stay_ends(P, by, lambda a, w: a["id"] in by and past(a["id"], w["id"]), held=P)
                     if g == obj and not seated_after(P, past, obj, k, w, roster_seat))


def count_left(P, past, obj, scope):
    """The keys a count over `scope` at obj leaves out for a leaving in its row's past: the leaving of that seat, and for
    a count over duty holders, the end of the key's stay as a member. A count over another scope is as it was."""
    out = left_in_past(P, obj, scope, past)
    by = {q["id"]: q for q in P}
    # a family's founder role ends with any leaving of the key (its member seat, or the founding row) in the row's
    # past, whatever head that row names. (The switch that left the role out is taken out, #220: it changes what this
    # function returns, but in none of 1944 worlds of a family, a promoted founder's leaving by each signer, target, scope,
    # head and cite, and an admission, a removal and a record change at them, does a row conclude differently: the head rules
    # read the leaving out already. Searched, not proved.)
    role = (scope == "founder" and kind_of(by, obj) == "family") or (scope == OFFICER and kind_of(by, obj) == "affiliation")
    if is_duty(scope, declared(by, obj)) or role: out = out | stay_ended_in_past(P, past, obj)
    return out | list_revoked(P, obj, by)


def own_ends_in(P):
    """Whether any row of P is a key's own end: a key-lane revocation, or an unseat of a `registered` seat (key_end.revocations reads no other)."""
    return any(q["kind"] == "revoke" or (q["kind"] == "unseat" and q.get("scope") == "registered") for q in P)


def list_revoked(P, obj, by=None):
    """The keys a count over a person's device list, or a voice's list of room keys, leaves out because they revoked themselves in the past P
    of the change counted (CC 3.3.6.4: "Both thresholds are counted over it, less each key whose own revocation is in the past of the change"):
    in neither the base nor the voices. A revocation the change does not have in its past is not read, so every reader counts alike. A room's
    count is of persons and reads a key's end by its person. MUTATION list_revoked_unread."""
    if "list_revoked_unread" in MUT: return frozenset()
    if by is not None and kind_of(by, obj) not in SELF_KINDS: return frozenset()
    # (most pasts hold no key's own end, and then there is nothing to read: a key is revoked only by such a row)
    if not own_ends_in(P): return frozenset()
    if by is None and kind_of({q["id"]: q for q in P}, obj) not in SELF_KINDS: return frozenset()
    return frozenset(k for k in {q["signer"] for q in P} | {k for q in P for k in q.get("cosigners", ())} if key_revoked(P, k))


def owner_bindings(S, k, o):
    """The owner-bindings of key k in row o's past, as made (MUTATION agent_owner_end_unread: an end of a binding not
    read): (owner, binding row) for every offer of scope `owner` over k in o's past."""
    return {(w, q["id"]) for q in S.Cs if q["kind"] == "offer" and q.get("scope") == "owner" and q.get("obj") == k
            and q["id"] in S.anc[o["id"]] for w in q["to"]}


def newest_changes(P, past, obj, by):
    """The newest counted changes over obj among P (a row's concluded past), or obj's founding row where there is
    none: the heads a row naming none is read at."""
    chs = [q for q in P if change(q, obj, by)]
    return tuple(q["id"] for q in chs if not any(q is not q2 and past(q["id"], q2["id"]) for q2 in chs)) or (obj,)


def is_founder(S, key, obj, at_row):
    """Whether key is a founder of obj at row `at_row` (an id or a row of S), for a family or an infrastructure
    community (False for any other object): by the reading a count uses, over the row's own concluded past. The
    `founder` seats over obj at the heads the row names, or, for a row naming none, at the newest counted changes
    over obj in its past (the founding row where there is none); persons only. members_at reads every withdrawal in
    the row's past with the heads, so a key whose own leaving is there is no founder, and a family's founder role,
    which stands on the member seat, ends with any leaving of it (count_left's subtraction finds nothing more here).
    The founding row itself has no past: no founder at it. MUTATIONS founder_at_tips (read at the tips of everything
    held, not at the row) and founder_leavings_unread (the withdrawals of the row's past not read)."""
    r = S.by[at_row] if isinstance(at_row, str) else at_row
    if "founder_at_tips" in MUT:
        return kind_of(S.by, obj) in ("family", "infrastructure") and key in Seats(S).holders("founder", obj)
    P = [q for q in S.Cs if q["id"] in S.anc[r["id"]]]
    past = lambda a, b: a in S.anc.get(b, ())
    by = {q["id"]: q for q in P}
    if kind_of(by, obj) not in ("family", "infrastructure"): return False
    # read at the newest counted changes in the row's own past, never at the heads it states: a stale head is read
    # past, as newer_head_in_past refuses it for a count (MUTATION founder_raw_head)
    heads = (tuple(r.get("head", ())) if "founder_raw_head" in MUT else ()) or newest_changes(P, past, obj, by)
    unread = "founder_leavings_unread" in MUT and "ends_at_heads_unread" not in MUT
    if unread: MUT.add("ends_at_heads_unread")
    try:
        founders = counted_keys(P, past, obj, heads, "founder")[0]
    finally:
        if unread: MUT.discard("ends_at_heads_unread")
    return key in founders


def voices(r, P, past=None):
    """The keys that signed r: its signer, its cosigners, and the signers of the cosign rows it names that themselves
    name every head r is counted over. (A cosign row counts only where r names it, so r's own past holds the cosign's:
    a cosign whose past holds a newer counted head than r names leaves r itself with that head in its past, and r then
    concludes nothing by newer_head_in_past. No separate reading of the cosign's past is needed.)"""
    heads = set(r.get("head", ()))
    # a counted row citing a rotation of a key (the self roster's void of it, T3): the old key the rotation claims to
    # succeed is the subject of the dispute and no voice of it (MUTATION disputed_key_voices)
    by_p = {q["id"]: q for q in P}
    disputed = set() if "disputed_key_voices" in MUT else {
        by_p[n]["succ_of"] for n in r.get("names", ()) if n in by_p and by_p[n]["kind"] == "rec" and by_p[n].get("succ_of")}
    kv = KEY_VIEW[-1] if "key_view_unread" not in MUT else None
    # the key view (key_end.counts_by over one causal order of the seat and key lanes): each voice by the end rule,
    # its signature on the row it signed (MUTATION cosigner_key_unchecked: only the counted row's own signer is read)
    ok = (lambda row, k: True) if kv is None else kv
    # (the signer of a row that names another author than its signer signs as in that room is no voice of it: rep_of's `named`)
    off = r.get("author") is not None and r.get("obj") in by_p and kind_of(by_p, r["obj"]) not in SELF_KINDS \
        and rep_of(P, r["signer"], room=r["obj"], named=r["author"]) is None
    own = lambda k: (ok(r["id"], k) or ("cosigner_key_unchecked" in MUT and k != r["signer"])) and not (off and k == r["signer"])
    v = frozenset(k for k in signers(r) if own(k)) | frozenset(
        c["signer"] for c in K.sel(P, kind="cosign", of=r.get("content", r["id"]))
        if c["id"] in r["names"] and heads <= set(c["names"])
        and (ok(c["id"], c["signer"]) or "cosigner_key_unchecked" in MUT))
    # a self roster's counted change: the keys that assent to it by an answer row (CC 3.3.6.4, the quorum path), each
    # through the key view like every voice; a key counts once however it speaks (a set), and one that answers both
    # ways says nothing (answer_keys)
    v = v | answer_keys(r, ok)[0]
    return v - disputed


SELF_ROSTER_POLICIES = ("self_roster_add", "self_roster_evict")
_ANS = [()]        # the answer rows of the reading a self roster's change is counted at (quorum_standing)


def self_roster_change(r):
    """A counted change of a self roster: the proposer's `identity:occurrence` (an offer) or revocation (an unseat) under
    the policy rows `self_roster_add` and `self_roster_evict` (CC 3.3.6.4, 4.5.13)."""
    return r["kind"] in ("offer", "unseat") and r.get("conf") == "group" and r.get("policy") in SELF_ROSTER_POLICIES


def answer_keys(r, ok=None):
    """(assenting keys, raising keys) of the answers read for counted self-roster change r (the rows of `_ANS`: the
    answer rows `objection:assent` and `objection:raised` of the reading, each answering r in `refs.answers`, over r's
    roster object, `obj`): a key that answered both ways says nothing, in neither (CC 3.3.6.4, "One signer that answers
    both ways says nothing"). Each answer by the key view (`ok`: its signer's signature on that row counts by the end
    rule). MUTATIONS answers_unread: none read; stranger_assent: read as any, whoever signed;
    other_proposal_assent: an answer to any proposal over the roster counts for this one; raised_unread: no
    raised row is read."""
    if "answers_unread" in MUT or not self_roster_change(r): return frozenset(), frozenset()
    ok = ok or (lambda row, k: True)
    yes, no = set(), set()
    for a in _ANS[-1]:
        if a["kind"] != "answer" or a.get("obj") != r["obj"]: continue
        if a.get("of") != r["id"] and "other_proposal_assent" not in MUT: continue
        if not ok(a["id"], a["signer"]): continue
        if a.get("says") == "assent": yes.add(a["signer"])
        elif a.get("says") == "raised" and "raised_unread" not in MUT: no.add(a["signer"])
    both = yes & no
    return frozenset(yes - both), frozenset(no - both)


# The answers of a counted roster change its own signer may withdraw (CC, ruled 2026-12-16): an objection only. A yes on a
# device list is never withdrawn: a withdrawal of it does nothing, before the majority as well as after. The one place the choice is made.
WITHDRAWABLE = ("raised",)


def quorum_standing(rows, anc, q):
    """THE ONE READING of a self roster's counted change q at a reading (CC 3.3.6.4, the quorum path): "landed" where a
    strict majority of the roster at the head q names approves, the proposer counted (its own signers and the keys
    that assent by an answer row in the reading: voices); "refused" where a strict majority of the others raised; "open"
    otherwise; "nochange" where q is an occurrence of a key already seated at the head it names of a PERSON's self
    roster (no count, no window, it seats nothing new; a voice's roster of room keys keeps its own rule). `rows`: the concluded rows of the reading, `anc(id)`: a row's ancestors in it. Read at a
    row `at`, the reading is `at`'s past (its answers); at the current reading, every concluded row held. Monotone:
    a row added to the reading adds voices and raised, never removes a seat of the proposal's count; the one
    non-monotone clause is the text's: a key that answers both ways says nothing, BOUNDED causally (effective_answers):
    an answer whose own past already holds the met count (or the cancel count) is disregarded, it "came after the
    landing and changes nothing". The answers are read only through this count: q itself concludes as a proposal and
    stands only where this says landed."""
    ids = anc(q["id"])
    P = _with_first_records([x for x in rows if x["id"] in ids], rows)
    past = lambda a, b: a in anc(b)
    # the answer's object is the roster: its own row, or its identity key (the key that signed its founding row), read as the
    # roster (MUTATION answer_identity_key_unread: the row alone)
    f = next((x for x in rows if x["id"] == q["obj"]), None)
    ident = f["signer"] if f is not None and "answer_identity_key_unread" not in MUT else None
    ans = [a if a.get("obj") == q["obj"] else dict(a, obj=q["obj"]) for a in rows if a["kind"] == "answer"
           and (a.get("obj") == q["obj"] or (ident is not None and a.get("obj") == ident))
           and (a.get("of") == q["id"] or "other_proposal_assent" in MUT)]
    if q.get("policy") == "self_roster_evict" and target_assents(q["policy"]) and "answer_withdrawal_unread" not in MUT:
        # `target_voice: assent`: an answer its own signer withdrew is no answer (CC 2.4.1.1 rule 1), so a key that raised
        # and withdrew it, then assented, says one thing
        gone = {(w["target"], w["signer"]) for w in rows if w["kind"] == "withdraw"}
        ans = [a for a in ans if a.get("says") not in WITHDRAWABLE or (a["id"], a["signer"]) not in gone]
    # the proposer's withdrawal of its own proposal (CC 3.3.6.4): an approval with it in its past approves nothing; a count met
    # before it, or concurrent with it, stands; with it held and no count met the proposal is refused
    # (MUTATION proposer_withdrawal_unread)
    wds = [] if "proposer_withdrawal_unread" in MUT else \
        [w["id"] for w in rows if w["signer"] == q["signer"] and (
            (w["kind"] == "withdraw" and w.get("target") == q["id"])
            or (w["kind"] == "answer" and w.get("of") == q["id"] and w.get("says") == "withdraw"))]
    _VOID.append(void_changes(q, P))
    try:
        return _standing_over(q, P, past, effective_answers(q, P, past, ans, anc, wds), bool(wds))
    finally:
        _VOID.pop()


def empties_list(q, P, past, head=None):
    """A removal that would leave a device list with nobody on it concludes nothing, by any path, and where one row names
    several targets (the ruling of 2026-12-16; a person's last device ends by revoking its own key, D12): over a self
    roster's list at the head the removal names, the live keys less its targets are none. MUTATION empty_list_removal_stands."""
    if "empty_list_removal_stands" in MUT or q["kind"] != "unseat":
        return False
    if kind_of({x["id"]: x for x in P}, q["obj"]) not in SELF_KINDS: return False
    heads = q.get("head", ()) if head is None else head
    if not heads: return False                 # a row naming no head is read by its own rule (act_names_no_head)
    # (a key that revoked itself in the removal's past is no live key of the list: MUTATION empty_list_revoked_live)
    dead = frozenset() if "empty_list_revoked_live" in MUT else list_revoked(P, q["obj"])
    return not (members_at(P, past, q["obj"], heads, q.get("scope")) - dead - frozenset(q.get("to", ())))


def _standing_over(q, P, past, ans, withdrawn=False):
    """quorum_standing's reading of q over its past P with the answers `ans` read (already bounded). `withdrawn`: its
    proposer's withdrawal of it is held: short of a met count it is refused."""
    _ANS.append(ans)
    try:
        if q["kind"] == "offer" and "seated_rebind_counts" not in MUT and q.get("to") \
                and kind_of({x["id"]: x for x in P}, q["obj"]) == "self" \
                and set(q["to"]) <= members_at(P, past, q["obj"], q.get("head", ()), q.get("scope")):
            return "nochange"
        if empties_list(q, P, past): return "open"
        if count_met(q, P, past): return "landed"
        if withdrawn: return "refused"
        if "raised_unread" in MUT: return "open"
        mem, vot = counted_keys(P, past, q["obj"], q.get("head", ()), q.get("counted", "member"))
        left = count_left(P, past, q["obj"], q.get("counted", "member"))
        mem, vot = mem - left, vot - left
        if q["kind"] == "unseat" and "target_raised_counts" not in MUT: vot = vot - frozenset(q.get("to", ()))
        b, rv = count_persons(P, q["obj"], mem, answer_keys(q)[1], vot, apart=q["signer"])
        return "refused" if len(b) and 2 * len(rv) > len(b) else "open"
    finally:
        _ANS.pop()


def effective_answers(q, P, past, ans, anc, wds=()):
    """The answers read for q (CC 3.3.6.4, the causal bound: "An answer that names the landing came after it and
    changes nothing"): an answer is DISREGARDED where its own causal past already holds the proposal and effective
    answers that meet the enact count (landed) or the cancel count (refused) without it. Read in causal order, each
    answer against the effective answers in its own past. So an assent then a raise by one key before the count is met
    say nothing (both ways, answer_keys), a raise whose past holds the met count is ignored (it unseats nobody:
    removal is by eviction), and two answers of one key with neither in the other's past say nothing, always.
    MUTATIONS late_raise_withdraws: a raise with the met count in its past is read (withdraws weight);
    late_assent_withdraws: so is an assent with the cancel count in its past."""
    eff = []
    for a in sorted(ans, key=lambda x: (len(anc(x["id"])), x["id"])):
        if a.get("says") == "assent" and any(w in anc(a["id"]) for w in wds):
            continue                                            # an approval with the proposer's withdrawal in its past approves nothing
        before = [b for b in eff if b["id"] in anc(a["id"])]
        if _standing_over(q, P, past, before) in ("landed", "refused"):
            if a.get("says") == "raised" and "late_raise_withdraws" in MUT: eff.append(a)
            elif a.get("says") == "assent" and "late_assent_withdraws" in MUT: eff.append(a)
            continue
        eff.append(a)
    return eff


def strict_line(S, r, c):
    """The reader's line over a person's device list or a voice's list of room keys (CC 3.3.6.4: "A row naming a head of
    which the reader has acknowledged a successor is a sibling. It is void for that reader"): counted change r over such
    a list is behind acknowledged change c where r names only heads in the past of c itself, when c is IN FORCE, its count
    met over the rows held (quorum_standing says landed). An open, refused or withdrawn proposal draws no line, even
    where the reader signed, answered or acknowledged it. A room, a conferral end and every other object keep the sibling-safe
    line (None: r is over no such list). MUTATION self_line_any_change: any acknowledged change draws it."""
    if kind_of(S.by, r.get("obj")) not in SELF_KINDS: return None
    if "self_line_any_change" in MUT or not self_roster_change(c): return True
    key = (id(S), c["id"], frozenset(MUT))
    got = _STRICT_MEMO.get(key)
    if got is None:
        got = _STRICT_MEMO[key] = (S, quorum_standing(S.Cs, lambda i: S.anc[i], c) == "landed")
    return got[1]


_STRICT_MEMO = {}
CP.STRICT_LINE = strict_line


def line_spares(S, r, c):
    """Whether change r of a device list (or a voice's list of room keys) stands for the reader beside acknowledged change c in
    force (D7b, CC 3.3.6.4), so that two readers with the same rows have the same list whichever of two honest changes came first:
      beside   r is at c's own head (or at one of the heads c joins) and two or more keys met its count (the count's base there holds two or more: more than half of
               that is two). A change one key carried alone is void beside c: a lost first key's addition at the founding head
               (MUTATION line_beside_one_key: one is enough; line_beside_void: no change stands beside c);
      merge    a later change that has both in its past is in force by its count over the list as it is without r and
               without every other change void beside c, so none gives a voice for itself or another (MUTATIONS line_merge_unread; line_merge_own_voice: counted with r in it)."""
    key = (id(S), r["id"], c["id"], "spares", frozenset(MUT))
    got = _STRICT_MEMO.get(key)
    if got is None:
        got = _STRICT_MEMO[key] = (S, _line_spares(S, r, c))
    return got[1]


def met_beside(S, r, c):
    """Change r stands beside c by itself: at c's own head (or one of the heads c joins), its count met by two or more keys."""
    if not (set(r["head"]) <= set(c.get("head", ())) and "line_beside_void" not in MUT and self_roster_change(r)
            and quorum_standing(S.Cs, lambda i: S.anc[i], r) == "landed"): return False
    P = [x for x in S.Cs if x["id"] in S.anc[r["id"]]]
    base = counted_keys(P, lambda a, b: a in S.anc.get(b, ()), r["obj"], r["head"], r.get("counted", "member"))[0]
    if "beside_revoked_counted" not in MUT: base = base - list_revoked(P, r["obj"])          # MUTATION: a key that ended itself is a second voice
    return len(base) >= 2 or "line_beside_one_key" in MUT


def beside_void(S, q, obj, c):
    """Row q is a change of list obj beside c (neither in the other's past) that names only heads in c's past and does not stand there
    by itself (met_beside): a sibling, void for a reader that acknowledged c. A one-day landing is read by its request."""
    p = S.by.get(q.get("of")) if q["kind"] == "landing" and q.get("says") == "landed" else q
    if p is None or p.get("obj") != obj or not (self_roster_change(p) or (q is not p and p.get("window") in SELF_ROSTER_POLICIES)):
        return False
    if q["id"] == c["id"] or q["id"] in S.anc[c["id"]] or c["id"] in S.anc[q["id"]] or p["id"] == c["id"]: return False
    heads = p.get("head") or ()
    return bool(heads) and all(h in S.anc[c["id"]] for h in heads) and not met_beside(S, p, c)


def _line_spares(S, r, c):
    anc = lambda i: S.anc[i]
    if met_beside(S, r, c): return True
    if "line_merge_unread" in MUT: return False
    # what the reader holds void beside c gives d no voice and no head: r, every other change one key carried there, and what is built on
    # one (CC 2.7.8: a version is counted over "the newest counted versions among the heads it names", and a sibling is none for this
    # reader). Two such changes would else speak for each other (MUTATION line_merge_sibling_voices: r alone is left out)
    void = {r["id"]} | ({q["id"] for q in S.Cs if beside_void(S, q, r["obj"], c)} if "line_merge_sibling_voices" not in MUT else set())
    on_r = {x["id"] for x in S.Cs if x["id"] in void or void & S.anc[x["id"]]}
    for d in CP.counted_acts(S, r["obj"]):
        if d["id"] in (r["id"], c["id"]) or not {r["id"], c["id"]} <= set(S.anc[d["id"]]) or not self_roster_change(d): continue
        if "line_merge_own_voice" in MUT:  # planted
            if quorum_standing(S.Cs, anc, d) == "landed": return True
            continue
        hs = tuple(h for h in d["head"] if h not in on_r)
        # (an answer to d is after r through d: it is an answer all the same)
        rows = [x for x in S.Cs if x["id"] not in on_r or x["id"] == d["id"] or (x["kind"] == "answer" and x.get("of") == d["id"])]
        if hs and quorum_standing(rows, anc, dict(d, head=hs)) == "landed": return True
    return False


CP.LINE_SPARES = line_spares


def stands(S, rid):
    """Row `rid` concluded in S and, where it is a self roster's counted change, stands at the reading S is
    (quorum_standing says landed): the reading of "its count is met" the checks ask of a concluded set."""
    r = S.by.get(rid)
    return r is not None and bool(S.C.get(rid)) and (
        not self_roster_change(r) or "answers_unread" in MUT
        or (quorum_standing(S.Cs, lambda i: S.anc[i], r) == "landed" and rid not in group_void(S)))


_STAND_MEMO = {}


def landed_in(by, q):
    """Whether self-roster change q stands over the concluded rows `by` (a row's past): quorum_standing says landed
    (kept by the rows read, since a head's past is read again by every row that names it)."""
    anc = {}
    def up(i):
        if i not in anc: anc[i] = K.ancestors(by, i)
        return anc[i]
    rows = list(by.values())
    ids = up(q["id"])
    key = (id(q), frozenset(id(x) for x in rows if x["id"] in ids or x["kind"] == "answer"), frozenset(MUT),
           id(KEY_VIEW[-1]), id(HELD_RECORDS[-1]), repr(sorted(POLICY.items())))
    got = _STAND_MEMO.get(key)
    if got is None:
        got = _STAND_MEMO[key] = (rows, quorum_standing(rows, up, q) == "landed")
    return got[1]


def cut_threshold(r, P, M):
    """(t, n) for counted row r over its concluded past P, M the members at its heads; None where no t is read. CC 2.7.3,
    2.7.5, 2.7.7 rule 6: an act is settled "once n - t + 1 of the n members there have given receipts, where t can cut
    it": t is the size of the count that can cut it, read from the rule that governs it, the policy in force
    (in_force: the shape's, as the count reads it; the rulings of 2026-11-30: a counted widening's stated word is no
    input) over the base that count reads (n: the members at its heads, less the key a recall or a removal under the
    room's protocol removes). A fraction: the least yes it meets over n (strictly more where it is strict); a
    declared quorum: the record's m; unanimous: n; and never fewer than the floor of two in a community. No t (never
    final): a weighted count (a sum, not a count of members), a declared need a row states itself, a duty holders',
    a lift's or a ranked count, and a row refused its policy. Joined policies (a change of the record): the largest t.
    (MUTATION final_reads_stated: t from the row's stated word, as 0.5.x read it)"""
    by = {q["id"]: q for q in P}
    if "final_reads_stated" in MUT:
        kind = K.rule(POLICY, r.get("policy"), ("unknown", 0, 0))[0]
        if kind == "declared": return None
        base = M - set(r["to"]) if kind == "recall" else M
        t = next((y for y in range(len(base) + 1) if met(r.get("policy"), y, len(base))), None)
        return None if t is None else (t, len(base))
    f = in_force(r, by)
    if f is REFUSED: return None
    parts = f["all"] if "all" in f else [f]
    first = K.rule(POLICY, parts[0]["policy"], ("unknown", 0, 0))[0]
    base = M - set(r["to"]) if first == "recall" or parts[0].get("base_excludes_target") else M
    n = len(base)
    ts = []
    for g in parts:
        k = K.rule(POLICY, g["policy"], ("unknown", 0, 0))[0]
        if k == "declared": t = g.get("need") if g["policy"] == "P:quorum" else None
        elif k == "unanimous": t = n
        elif k in ("strict", "atleast", "strictfloor", "recall", "one"):
            t = next((y for y in range(n + 1) if met(g["policy"], y, n, None)), None)
        else: t = None
        if t is None: return None
        ts.append(t)
    t = max(ts)
    if kind_of(by, r.get("obj")) == "community": t = max(t, FLOOR_TWO)
    if kind_of(by, r.get("obj")) == "family": t = max([t] + [g["floor"] for g in parts if g.get("floor")])
    return t, n


def final_by_ack(S, fid, KS=None, roster=frozenset()):
    """Counted act fid is FINAL BY ACKNOWLEDGEMENT in S: it concluded as a count (its own count met: not a lone act,
    whose receipts are E8's), and CLEAN receipts (`ack` rows of it, `of`) from n - t + 1 of the n members at its
    heads are held, t the count that can cut it (cut_threshold: the policy in force, as the count reads it). S is the rows
    as they concluded with NO key view (the finality spec carries none: a final act is not reopened by a later cut).
    A receipt is clean only where (KS, the key lane with the seat rows in one causal order) its signer's key stands
    at it by the plain end rule, and no end of a key the count's voices are and no cut of the act are in its past
    (MUTATION receipt_unclean_counts)."""
    f = S.by.get(fid)
    if f is None or not S.C.get(fid) or f["kind"] not in ("offer", "unseat") or f.get("conf") != "group": return False
    P = [q for q in S.Cs if q["id"] in S.anc[fid]]
    past = lambda a, b: a in S.anc.get(b, ())
    if not count_met(f, P, past): return False
    M = members_at(P, past, f["obj"], f.get("head", ()), "member")
    ct = cut_threshold(f, P, M)
    if ct is None: return False
    t, n = ct
    if not n: return False
    # every voice of the count: its signers, its cosigners and the signers of the cosign rows it names (the set
    # voices_with reads; MUTATION clean_signers_only: the row's own signers alone)
    KEY_VIEW.append(None)
    try:
        voices_ = signers(f) if "clean_signers_only" in MUT else voices(f, P)
    finally:
        KEY_VIEW.pop()
    def clean(a):
        if KS is None or "receipt_unclean_counts" in MUT: return True
        if a["id"] not in KS.by or not KE_COUNTS[0](KS, a["id"], a["signer"], None, frozenset(), roster): return False
        past_a = KS.anc[a["id"]]
        if any(e["id"] in past_a for k in voices_ for e in KE_ENDS[0](KS, k, roster)): return False
        on = set(f.get("on", ()))
        return not any(q["id"] != fid and (q.get("target") == fid or on & set(q.get("cuts", ())))
                       for q in KS.Cs if q["id"] in past_a)
    # the receipts that block a cut are those of the members the cut is counted over (Settled.ack_blocking_quorum: the blocking
    # list is inside the counted set): where the count leaves out the key it removes, that key's receipt blocks nothing
    # (MUTATION receipt_outside_base_counts: any member's receipt counts)
    base = M if len(M) == n or "receipt_outside_base_counts" in MUT else M - set(f.get("to", ()))
    rec = {a["signer"] for a in S.Cs if a["kind"] == "ack" and a.get("of") == fid and a["signer"] in base and clean(a)}
    return len(rec) >= max(1, n - t + 1)


def self_roster_ends(S):
    """The evictions from a person's self roster that concluded in S: a counted unseat over a self roster (an object of
    kind `self`, the key-person lane's reading) of exactly one key, which held a live seat of that roster in the row's
    past (it removes k itself, from k's own self roster), or a rotated-to key a cited rotation of a key of that roster
    names. The roster acts key_end reads (a rotation's void, T3). Read
    as the rows concluded with no key view; the caller presents the person's self-roster rows. It reads COUNTED evictions
    only: a landed lone-path eviction is not listed (the roster's void of a rotation needs only the counted one)."""
    out = set()
    for e in S.Cs:
        if e["kind"] != "unseat" or e.get("conf") != "group" or len(e.get("to", ())) != 1: continue
        # a self roster's eviction concluded as a proposal is an end only where it landed at the reading (0.6.12)
        if self_roster_change(e) and "answers_unread" not in MUT and not stands(S, e["id"]): continue
        P = [q for q in S.Cs if q["id"] in S.anc[e["id"]]]
        by = {q["id"]: q for q in P}
        g = by.get(e.get("obj"))
        if g is None or (kind_of(by, g["id"]) != "self" and "roster_end_any_object" not in MUT): continue
        k = e["to"][0]
        # it removes k itself from k's own self roster; or k is the rotated-to key of a rotation it cites (refs.also.
        # cites) whose old key holds a seat of that roster (the roster's void of the rotation, T3)
        cited = [by[n] for n in e["names"] if n in by and by[n]["kind"] == "rec" and by[n].get("succ_of") and by[n]["key"] == k]
        if g["id"] in rosters_of(P, k) or any(g["id"] in rosters_of(P, q["succ_of"]) for q in cited) \
                or "roster_end_any_object" in MUT:
            out.add(e["id"])
    return frozenset(out)


# key_end's end rule, for final_by_ack's clean receipts (set by key_end on import: seat does not import key_end)
KE_COUNTS, KE_ENDS = [None], [None]


# The key view (CutSpec::key_view): a callable (row id, key) -> whether key's signature on that row counts by the end
# rule (key_end.counts_by), or None: no key lane read, every voice counts (only for a caller with no key lane).
KEY_VIEW = [None]


def newest(heads, past):
    """The newest of the heads named: a head in the past of another named head is not a head of the count
    (MUTATION all_heads_read: every named head read). Several concurrent newest heads (tips) stay, intersected."""
    hs = tuple(dict.fromkeys(heads))
    if "all_heads_read" in MUT: return hs
    return tuple(h for h in hs if not any(h != o and past(h, o) for o in hs))


def count_heads(heads, P, past):
    """The heads a count is read over (seat.rs counted_heads): the newest of the heads named."""
    return newest(heads, past)


def landed_change(q, obj, by, named=False):
    """A self roster's landed lone-path window over obj is a counted change of it, as the counted eviction or addition
    it is (a head a later count names, H1): a landing that says `landed` of a self_roster_evict or self_roster_add
    opener over obj (MUTATION landed_eviction_unread). `named`: the row names it as its head. Then it is one even where it was undone:
    the change is counted over the list as that head reads, with the landing or without it (CC 3.3.6.4)."""
    if "landed_eviction_unread" in MUT or q["kind"] != "landing" or q.get("says") != "landed": return False
    p = by.get(q.get("of"))
    # a family's lone admission is a counted change of it as well (CC 3.3.4): the landing is a roster head
    if p is not None and family_proposal(p, by) and p.get("obj") == obj and "landing_head_unread" not in MUT:
        return named or landing_in_force(q, p, by)
    # (a proposal that landed by its count is the head, not its landing: landed_alone)
    return p is not None and p.get("window") in ("self_roster_evict", "self_roster_add") and p.get("obj") == obj \
        and not (self_roster_change(p) and "landing_head_unread" not in MUT and landed_in(by, p)) \
        and (named or "undone_landing_counts" in MUT or landing_in_force(q, p, by))


_LANDING_FORCE = {}


def landing_in_force(L, p, by):
    """Landing L of the one-day change p is still in force over the rows `by` (a row's own past): the window's outcome there, under
    the recount, is `landed`, and L is one of the landings that state it. One that was undone (the removed device objected, or gave
    another sign of life) is no change of the list, so it neither bars its victim's own landing nor moves the head a later change must
    name (the ruling of 2026-12-16). Judged from that past alone, so every reader answers alike. MUTATION undone_landing_counts."""
    import window as WN
    key = (L["id"], frozenset(id(x) for x in by.values()), frozenset(MUT))
    got = _LANDING_FORCE.get(key)
    if got is None:
        rows = tuple(by.values())
        if not all(n in by for n in CK.parents(L)):          # its own past is not all here: nothing shows it undone
            return True
        St = CK.State(list(rows), {x: True for x in by})
        out = WN.outcome(St, p["id"], "recount", landings=True)
        ok = isinstance(out, tuple) and out[0] == "landed" and L["id"] in out[1]
        # a family's lone landing is in force only where no line of the page stands against it either (family_lone_reason);
        # MUTATION lone_force_outcome_only: the window's outcome alone
        if ok and family_proposal(p, by) and "lone_force_outcome_only" not in MUT and not _LONE_BUSY:
            ok = family_lone_reason(St, St.Cs, p, L) is None
        got = _LANDING_FORCE[key] = (rows, ok)
    return got[1]


def change(q, obj, by=None):
    """A counted change of obj's roster, q concluded: a roster-changing row that concludes under the policy the room's
    record binds to its act, however many voices that policy needs (the ruling of 2026-11-26). The line's counted act
    (checkpoint.is_counted_act); and a duty holder's own conferral of a duty over the room (an offer `self` or `seat`,
    the lone holder's: it concludes on one voice; MUTATION own_conferral_no_change: it is none). (An outsider's own
    admission to an open room, the one head a single key wrote, went with open:self_admit.)"""
    if CP.is_counted_act(q, obj):
        # a self roster's counted change is a head only where it stands at the reading (quorum_standing)
        return not (self_roster_change(q) and by is not None and "answers_unread" not in MUT and not landed_in(by, q))
    return by is not None and own_conferral(q, obj, by) and "own_conferral_no_change" not in MUT


def own_conferral(q, obj, by):
    """A one-key conferral of a duty over room obj (a community, `by` holding its founding row): an offer of conf
    `self` or `seat` over obj, not its founding row, of a duty scope (an own offer of any other scope is no counted
    change)."""
    return q["kind"] == "offer" and q.get("conf") in ("self", "seat") and q.get("obj") == obj and q["id"] != obj \
        and q.get("scope") not in ROSTER_SEATS and community(by, obj) and is_duty(q.get("scope"), declared(by, obj)) \
        and not deputy_edge(q, by)                         # a deputy's edge changes nothing of the room: it seats nobody (CC 4.5.5)


def honest(rows, ids=None):
    """Cases' helper: the rows with each counted row of `ids` (every counted row, an election's seating apart, where
    `ids` is None) written at the newest counted changes over its object in its own past (H1), naming them: what a
    signer that holds its own past writes. Its past is what it names, read through the rows given."""
    by = {r["id"]: r for r in rows}
    anc = {}
    def up(i):
        if i not in anc:
            anc[i] = set()
            for n in (by[i]["names"] if i in by else ()):
                anc[i] |= {n} | up(n)
        return anc[i]
    def newest_in(r, obj):
        past = [by[i] for i in up(r["id"]) if i in by]
        ch = [q for q in past if change(q, obj, by)]
        return tuple(sorted(q["id"] for q in ch if not any(q["id"] in up(o["id"]) for o in ch)))
    out = []
    for r in rows:
        if ids is None or r["id"] in ids:
            if r["kind"] in ("offer", "unseat") and r.get("conf") == "group" and r.get("head"):
                hs = newest_in(r, r["obj"]) or (r["obj"],)
                r = dict(r, head=hs, names=tuple(dict.fromkeys(tuple(r["names"]) + hs)))
            elif r["kind"] == "withdraw" and by.get(r["target"], {}).get("kind") in ("offer", "accept"):
                room = CP.object_of(by[r["target"]], by)
                if room is not None:                   # a seat's end names the newest counted changes over its room (H4)
                    r = dict(r, names=tuple(dict.fromkeys(tuple(r["names"]) + newest_in(r, room))))
            by[r["id"]] = r
        out.append(r)
    return out


def newer_head_in_past(heads, of, P, past, obj, keys=frozenset(), lone=False):
    """Whether the newest heads named are not the newest counted changes over obj in the row's own past (H1): a
    counted change over obj (`change`) among P, in the past of row `of` (every row of P where `of` is None), that is
    neither one of them nor in the past of one, nor behind an acknowledgement by one of `keys` (H7); or one of them
    that is neither such a counted change nor obj's founding row (H3, H8: no other row is a head of a count). A one-day
    landing bars no counted change at the older head, though it may be named as a head: otherwise what a lost device did by itself
    in a day stands in the way of its own removal (MUTATIONS landed_addition_bars, landed_removal_bars). `lone`: the row read is itself a
    one-day change; a landed one-day change in its past does bar that (it is asked again at the newer head). Over a device list
    only a change built on a head named bars: one beside it, at an older head, changes as much where the row has seen it as where
    it has not (D7c; MUTATION list_beside_bars: it bars)."""
    if "count_heads_unread" in MUT: return False
    # the named heads are an antichain: a named head in another named head's past is refused, not dropped (MUTATION
    # heads_not_antichain: it is dropped, and the count read at the newest)
    if "heads_not_antichain" not in MUT and any(h != o and past(h, o) for h in heads for o in heads): return True
    void = _VOID[-1] | _RVOID[-1]
    hs = tuple(h for h in newest(heads, past) if h not in void)
    by = {q["id"]: q for q in P}
    # MUTATION head_any_row: a named head may be any row
    if "head_any_row" not in MUT and any(h != obj and not (h in by and (change(by[h], obj, by) or landed_change(by[h], obj, by, True)))
                                        for h in hs):
        return True
    # MUTATION changes_any_object: a counted change of any object moves the head; past_disjunct_off: a change behind a
    # named head moves it too
    of_obj = (lambda q: CP.is_counted_act(q, q.get("obj"))) if "changes_any_object" in MUT else \
        (lambda q: change(q, obj, by) or (landed_change(q, obj, by) and (
            lone or ("landed_addition_bars" if by[q["of"]].get("window") == "self_roster_add" else "landed_removal_bars") in MUT)))
    behind = (lambda q: False) if "past_disjunct_off" in MUT else (lambda q: any(past(q["id"], h) for h in hs))
    if kind_of(by, obj) in SELF_KINDS and hs and "list_beside_bars" not in MUT:
        behind_ = behind
        behind = lambda q: behind_(q) or not any(past(h, q["id"]) for h in hs)
    return any(of_obj(q) and (of is None or past(q["id"], of)) and q["id"] not in hs and not behind(q)
               and q["id"] not in void for q in P)




def private_room(by, obj):
    """obj is a private room: a community whose founding row declares `membership` `private` (CC 3.1.3.2). A founding
    row with no `membership` reads public. A room is private or public by its founding row, and no record change moves
    it (people found a new room). A seating this refuses is the text's `membership_room_key_ended`."""
    if "public_final" in MUT: return community(by, obj)          # MUTATION: room-key finality reaches a public room
    return community(by, obj) and by[obj].get("membership") == "private"


def room_key_ended(k, sc, obj, P, past, by):
    """The end of key k's roster seat sc over obj is among P (a row's concluded past), and it stands: a removal that
    is no moderator's lone act (an unseat of that seat whose count is met over its own past, or not counted at all),
    with an offer seating k in sc in its past; or k's own end of its stay (stay_ends: its withdrawal of the offer, of
    its acceptance, or of the founding row). A moderator's lone removal is never final (the members may lift it; out
    of force it ends nothing), so a re-seating with one in its past is a lift or a seating, never refused here."""
    for q in P:
        if q["kind"] != "unseat" or q.get("obj") != obj or k not in q["to"]: continue
        # a room key is one presence in one room: an ended stay in any roster seat bars every roster seat of it (F1;
        # MUTATION end_scope_bound: only the same scope)
        if (q.get("scope") != sc) if "end_scope_bound" in MUT else seat_class(q, q.get("scope")) is None: continue
        Pq = [x for x in P if past(x["id"], q["id"])]
        if "ended_unread" not in MUT and not seated_before(Pq, k, obj, q["scope"]): continue   # it ended no seat of k's (MUTATION ended_unread)
        # every roster unseat over a community that concludes is counted (RK2), so only a lone removal is not final
        if "lone_final" in MUT or count_met(q, Pq, past):   # MUTATION lone_final: a lone removal is final
            return True
    if "second_row_refused" in MUT and any(m["kind"] == "offer" and m.get("obj") == obj and k in m["to"] and m["id"] != obj
                                           for m in P):
        return True                                               # MUTATION: a second seat row of a seated key is refused
    if "resign_not_final" in MUT: return False                   # MUTATION: a resignation is no end of the seat
    return any(k2 == k and g == obj for _, k2, g in stay_ends(P, by, lambda a, w: a["id"] in by and past(a["id"], w["id"]), held=P))


def is_agent_voice(by, obj):
    """obj is an AI agent's voice: a voice (a founding row of scope `key`, KINDS) whose founding row states its key an
    agent's (its `identity` says `agent`, the mark registered_agents reads on a `registered` offer). The Constitution's
    ruling of 2026-11-30 (text owed): "An agent's voice seats no further key by its own count": the voice is its one
    room key, and an add under it concludes nothing (MUTATION agent_voice_adds: the mark unread)."""
    if "agent_voice_adds" in MUT: return False
    if obj not in by: return False
    # KEY_KIND.md 5d (the Constitution's reading of 2026-12-30): a voice has a person's list where SOME first record of it is no word of its
    # first key, and its own count then seats further keys; a first record that says agent takes nothing from that list. An agent's voice has
    # none: every first record of it among the rows read says agent (every first record of one key and room is one head, head_map).
    # MUTATIONS type_one_record (only the record the row names is read), type_any_record (one agent's record is enough: the reading of 2026-12-18)
    if "type_one_record" in MUT: return agent_voice_founding(by[obj])
    f = founding_family(by[obj])
    recs = [q for q in by.values() if f is not None and founding_family(q) == f] or [by[obj]]
    if "type_any_record" in MUT: return any(agent_voice_founding(q) for q in recs)
    return all(agent_voice_founding(q) for q in recs)


# The reader's held key records beyond a row's own past (CC 3.1.3.2 "A node gives no acceptance"; CC 3.2 "Infrastructure
# does not vote"): a key's `identity_type` is a fact of the key, read from every key record the reader holds, whatever
# the order the rows came in. A check sets it (`holding`); with none, a row's own concluded past is what is held.
HELD_RECORDS = [()]


class holding:
    """Context: the key records (`registered` offers) the reader holds beside a row's own past."""
    def __init__(self, rows): self.rows = tuple(rows)
    def __enter__(self): HELD_RECORDS.append(self.rows)
    def __exit__(self, *a): HELD_RECORDS.pop()


def word_of(q):
    """Row q as a key's OWN WORD that it is a machine's (KEY_KIND.md 2): (key, kinds), kinds among `node` and `agent`; None for any other row.
    A key record of the key (a `registered` offer over it) that states `node` or `agent`; the first record of a list (a person's, a voice's) that
    states one, which is the record of its first key; an owner-binding over the key that the key cosigned (in this reference: signed) whose
    `target_kind` is `node` or `agent`, live or ended. Only a row the key itself signed is its word. MUTATIONS typing_signer_unread (any key's row
    over it), binding_kind_unread (a binding's target_kind is not read), any_binding_types (every owner-binding over a key says `agent`)."""
    if q["kind"] == "add":                              # AGENT_KEYS.md K3: the added key's OWN statement over an occurrence of class `agent` that names it
        return (q["key"], frozenset({"agent"})) if q.get("cls") == "agent" and q.get("own") and "add_word_unread" not in MUT else None
    if q["kind"] != "offer": return None
    ident = frozenset(q.get("identity") or ()) & NOT_PERSON
    if q.get("obj") == q["id"]:                         # the first record of a list: the record of its first key
        k = q["signer"]
        if "_family_kinds" in q: ident = q["_family_kinds"]      # a head read for several first records (one_head_state): what every one says
        # MUTATION agent_voice_counted: the first record of a voice is no word of its first key (an agent's voice is a voice in a count)
        if "agent_voice_counted" in MUT and KINDS.get(q.get("scope")) == "voice": return None
        return (k, ident) if ident and KINDS.get(q.get("scope")) in SELF_KINDS and k in q["to"] else None
    k = q.get("obj")
    if k is None or (q["signer"] != k and "typing_signer_unread" not in MUT): return None
    if q.get("scope") == "registered":
        return (k, ident) if ident else None
    if q.get("scope") == "owner":
        if "any_binding_types" in MUT: return (k, frozenset({"agent"}))
        if "binding_kind_unread" in MUT: return None
        tk = q.get("target_kind")
        return (k, frozenset({tk})) if tk in NOT_PERSON else None
    return None


def kinds_in(rows, k):
    """The kinds key k's own words give it among `rows` (a placing row with its past): the union over its words there."""
    out = frozenset()
    for q in rows:
        w = word_of(q)
        if w is not None and w[0] == k: out |= w[1]
    return out


def first_record_key(q):
    """The key whose FIRST RECORD row q is, whatever it says of it: a key record of its own (a `registered` offer over it that it signed), or the
    first record of a list of its own. None for any other row."""
    if q["kind"] != "offer": return None
    if q.get("obj") == q["id"]: return q["signer"] if KINDS.get(q.get("scope")) in SELF_KINDS and q["signer"] in q["to"] else None
    return q["obj"] if q.get("scope") == "registered" and q.get("obj") == q["signer"] else None


def kinds_held(records, k):
    """What the first records of k that a reader HOLDS say of it, all together: a machine's only where every one of them is its word (`node` or
    `agent`), and then every kind they name; else none. What a host hands in as `held_kinds` of a silent seating row (silent_kinds)."""
    own = [q for q in records if first_record_key(q) == k]
    if not own or any(word_of(q) is None for q in own): return frozenset()
    return frozenset().union(*(word_of(q)[1] for q in own))


def silent_kinds(r, past_rows, k):
    """A SILENT SEATING ROW (KEY_KIND.md 5a): row r seats k over a room and its own past holds no first record of k. Then the first records of k
    that the reader holds decide, and the host hands in what they say (`held_kinds`: (key, kinds) pairs, kinds_held): a machine's place only where
    every one of them says so (the Constitution's reading of 2026-12-31 on CC 8.3.4 and CC 2.6.1.8: a statement whose signer's key record is not
    held waits and is never counted, so no reader counts such a seat without a record of its key). Where r's past holds a first record of k the
    fact is not read, and nothing a later row names ever is. No seat on a list of keys is read so. MUTATIONS silent_row_person (the fact is not
    read), silent_fact_over_records (it is read beside a first record in the past), silent_fact_on_list (on a person's list too)."""
    held = dict(r.get("held_kinds") or ()).get(k)
    if not held or "silent_row_person" in MUT or k not in set(r["to"]) | signers(r): return frozenset()
    by = {q["id"]: q for q in past_rows}; by[r["id"]] = r
    if kind_of(by, r.get("obj")) in SELF_KINDS and "silent_fact_on_list" not in MUT: return frozenset()
    if any(first_record_key(q) == k for q in past_rows) and "silent_fact_over_records" not in MUT: return frozenset()
    return frozenset(held) & NOT_PERSON


def place_reading(r, P, k):
    """THE ONE READING of what key k is in the place row r gives it, P the rows of r's own past (KEY_KIND.md 1; KEY_IN_ROOM.md 2c): the kinds it is a
    machine's by there (`node`, `agent`), empty for a person's place, None where nothing says it.
    In a ROOM a seat is a NAME's (CIRISConstitution#335): the first records of the key that r's own past holds decide, all of them together, a machine's place
    only where every one says so; a later record, or a binding, gives no seat its kind. Where that past holds none (a SILENT row) the first records the reader
    holds decide, as the host hands them in (`held_kinds`); without that fact the key's other words in r's past are read, and else nothing says it. But a person's
    list decides before a record that is only held, where that past has it name the key in a person's place: what the key signs beside the row, or after its person
    has taken it off the list, makes no machine's seat of theirs (MUTATION held_record_over_list).
    On a list of keys, and in any other place: a word of the key that is r or is in its past. MUTATION any_word_types_seat: so in a room too (0.18.0)."""
    own = tuple(P) + (r,)
    said = frozenset().union(*(w[1] for w in map(word_of, own) if w is not None and w[0] == k))
    by = {q["id"]: q for q in own}
    if r.get("obj") not in by or not community(by, r["obj"]) or kind_of(by, r["obj"]) in SELF_KINDS or "any_word_types_seat" in MUT:
        return said | silent_kinds(r, P, k)
    firsts = [q for q in own if first_record_key(q) == k]
    if firsts and "silent_fact_over_records" not in MUT:
        return said & frozenset().union(*(word_of(q)[1] for q in firsts)) if all(word_of(q) is not None for q in firsts) else frozenset()
    held = dict(r.get("held_kinds") or ())
    if held.get(k) and not MUT & {"silent_row_person", "held_record_over_list"} and listed_as_person(P, k): return frozenset()
    if k in held and "silent_row_person" not in MUT: return frozenset(held[k]) & NOT_PERSON
    return said or None


def listed_as_person(P, k):
    """A person's list names key k in a PERSON's place among P, the rows of one row's past: an addition the key signed, to a list that another key began, with no machine's
    word of the key in the addition's own past, and no end of that place in P that does not come before the addition."""
    by, past = {q["id"]: q for q in P}, _past_in(P)
    ends = ends_of_key(P, k)
    for a in P:
        g = by.get(a.get("obj"))
        if a["kind"] not in ("offer", "open") or k not in (a.get("to") or ()) or k not in signers(a) or g is None or a["id"] == g["id"] \
                or not is_self_founding(g) or g["signer"] == k: continue
        if placing_kinds(a, [q for q in P if past(q["id"], a["id"])], k): continue
        over = lambda e: e["kind"] == "revoke" or (by.get(e.get("of")) or e if e["kind"] == "landing" else e).get("obj") == g["id"]
        # (MUTATION taken_back_place_decides: a place that the list took back in that past decides all the same)
        if "taken_back_place_decides" in MUT or not any(over(e) and not past(e["id"], a["id"]) for e in ends): return True
    return False


def placing_kinds(r, P, k):
    """place_reading, a place nothing is said of read as a person's."""
    return place_reading(r, P, k) or frozenset()


def no_person_at(r, P, k):
    """not_a_person in the place row r gives k (placing_kinds). MUTATION node_signer_person: `node` unread (only `agent`)."""
    kinds = placing_kinds(r, P, k)
    return "agent" in kinds if "node_signer_person" in MUT else bool(kinds)


def kinds_at(S, rid, k):
    """THE ONE READING of a key's kind (KEY_KIND.md 1): the kinds key k is a machine's by IN THE PLACE that row `rid` gives it: a word of k that is
    `rid` itself or is in its past, among the rows of S. A word that is held and is neither changes nothing there. MUTATION kind_from_held: any
    word of the key among the rows read (the reading of 0.9 to 0.17.0, less the records held beside them)."""
    if "kind_from_held" in MUT: return kinds_in(S.Cs, k)
    r, anc = S.by.get(rid), S.anc.get(rid, ())
    return frozenset() if r is None else placing_kinds(r, [q for q in S.Cs if q["id"] in anc], k)


def machine_kinds(P, k, extra=(), identity=False, reader=None):
    """The kinds key k's own words give it among the rows P (and `extra`): kinds_in. A caller hands the PLACING row with its past (a founding
    record's, a binding's): KEY_KIND.md 4. `identity` and `reader` are read no more (the standing rule of drafts 1 and 2 is gone)."""
    return kinds_in(tuple(P) + tuple(extra), k)


def not_a_person(P, k):
    """Key k is not a person: it is typed `node` or `agent` (machine_kinds). MUTATION node_signer_person: `node` unread (only `agent`).
    (The planted breaks type_from_past and type_any_record_unread are gone with 0.18.0: a key's kind is read at the placing row with its
    past, which was type_from_past's reading, and no held record is read beside it. The break of the other side is kind_from_held, kinds_at.)"""
    if "node_signer_person" in MUT: return "agent" in machine_kinds(P, k)
    return bool(machine_kinds(P, k))


def node_typed(P, k):
    """Key k is a node's: typed `node` (machine_kinds)."""
    return "node" in machine_kinds(P, k)


def no_person_founder(r, P):
    """r is a founding record no person's signature stands behind (CC 3.1.3.2 "A node gives no acceptance", "A node at
    founding"; CC 3.2 "Infrastructure does not vote"): every signer is a node's or an agent's key (not_a_person), in any
    room kind. It is admitted, concludes nothing and seats nobody (the Constitution's answer of 2026-11-30 for an agent,
    CC 4.5.4: `moderate` is a duty every record declares and a record with no person has no owner's signature on it;
    the ruling of 2026-12-18 for a node). Beside any person signing, a node or an agent listed is no founder (rule 4,
    Seats) and the agent holds a duty only with its owner. MUTATION agent_founds_alone: the record concludes; person_rule_any_roster: a key's own roster read as a room."""
    if "agent_founds_alone" in MUT: return False
    # a room's founding only: a person's own roster of keys (a self roster, a voice's roster of room keys) is no room
    if kind_of({r["id"]: r}, r["id"]) in (None, "self", "voice") and "person_rule_any_roster" not in MUT: return False
    return not any(not no_person_at(r, P, k) for k in signers(r))


def infra_person_unsigned(r, P):
    """r is the founding record of an `infrastructure` community that lists a PERSON who did not sign it (CC 3.1.3.2 "A
    node at founding": the founding rule, every listed member signed, counts only the persons the record lists; a node
    listed never signs it). MUTATION infra_person_unsigned_ok: the founding stands whoever signed."""
    if "infra_person_unsigned_ok" in MUT: return False
    if kind_of({r["id"]: r}, r["id"]) != "infrastructure": return False
    return any(not placing_kinds(r, P, k) and k not in signers(r) for k in r["to"])


def agent_voice_founding(g):
    """g is the founding row of an AI agent's voice: a founding row whose kind is `voice` (KINDS) and whose `identity`
    says `agent`. THE ONE reading of the mark on a voice: is_agent_voice (it seats no further key) and
    registered_agents (its room key is in no count) both read it."""
    if "_family_agent_voice" in g: return g["_family_agent_voice"]      # a head read for several first records (one_head_state)
    return kind_of({g["id"]: g}, g["id"]) == "voice" and "agent" in (g.get("identity") or ())


def _revoked_before(r, P, past):
    """Finality (FINAL): offer or acceptance r would seat a key again in a scope whose end is final, with that end in
    its past. A scope that is no roster seat (`registered`): a concluded unseat of the slot in r's past. A roster seat
    (a room key's seat in a private room): room_key_ended, and an acceptance of an offer seating the key is read as
    the offer is (accepting the same offer again after a resignation seats nothing). A row concurrent with the end is
    not refused: the cut voids it (a removal), or it seats (a resignation it does not have in its past)."""
    if "reseat" in MUT: return False
    by = {q["id"]: q for q in P}
    if r["kind"] == "accept":
        if "reaccept_reseats" in MUT: return False              # MUTATION: the same offer accepted again re-seats
        o = by.get(r.get("of"))
        if o is None or o["kind"] != "offer": return False
        obj, seats = o["obj"], [(r["signer"], sc) for sc in seat_scopes(o, r["signer"])]
    else:
        if r["obj"] == r["id"]: return False                    # a founding row has no past
        # a scope that holds a roster seat is read as one (F2)
        presence = seat_class(r, r["scope"]) is not None
        if not presence:
            # a voice's room key whose seat has ended is not seated again (the Constitution's ruling of 2026-11-30, text
            # owed: "The person returns only under a new room key"): scope `key` is final over a VOICE, not over a
            # person's self roster (MUTATION voice_key_reseats: a voice re-seats an evicted key)
            voice = r["scope"] == "key" and kind_of(by, r["obj"]) == "voice" and "voice_key_reseats" not in MUT
            return any(q["kind"] == "unseat" and (q["scope"] in FINAL or voice) and set(q["cuts"]) & set(r.get("on", ()))
                       for q in P) or (voice and "own_end_final_unread" not in MUT and any(     # its own withdrawal is an end of the seat, the text's "every end"
                           past(e["id"], r["id"]) for k in r["to"] for e in voice_own_ends_in(P, by, lambda a, w: a["id"] in by and past(a["id"], w["id"]), k)
                           if e["obj"] == r["obj"]))
        obj, seats = r["obj"], [(k, r["scope"]) for k in r["to"]]
    if "room_key_unread" in MUT or not private_room(by, obj): return False     # MUTATION: room-key finality unread
    each = all if "batch_by_key" in MUT else any                 # MUTATION batch_by_key: one barred key does not bar the batch
    return each(seat_class(o if r["kind"] == "accept" else r, sc) in FINAL and room_key_ended(k, sc, obj, P, past, by)
                for k, sc in seats)


def roster_placement(r, by):
    """Over a group (an object that is its own founding row) a member or agent seat (seat_class not None) is placed or
    removed only by a counted row, the founding record, the key's own end, or (an agent's key) a moderator's lone
    removal, itself a counted row (CC 3.1.3.2, CC 4.5.13, derived on CIRISConstitution#224, RK2): a one key's own row
    (`self`) or a row under a seat (`seat`) of such a seat concludes nothing. A roster seat needs the key's own consent
    under every protocol (RK1): no flag on a row waives it (the Seats walk asks each key's acceptance, a node's seat
    over an infrastructure community alone excepted, by its scope and the kind). Whether a counted row meets the room's
    declared protocol is the binding's read (`act_of`), not this one."""
    obj = r.get("obj")
    if not community(by, obj) or seat_class(r, r.get("scope")) is None: return True
    if r.get("conf") in ("self", "seat") and "own_roster_row" not in MUT: return False   # MUTATION own_roster_row: RK2 unread
    return True


def _ender(r, P, by):
    """An unseat by the holder of a seat over the same object (ENDS). Read over the unseat's own past only: the
    ender's seat stands there, and it is the one live holder of that scope over the object."""
    if "any_key_revokes" in MUT: return True
    up = by.get(r.get("under"))
    if up is None or up["kind"] != "offer" or up["obj"] != r["obj"] or r["signer"] not in up["to"]: return False
    if r["scope"] not in ENDS.get(up["scope"], ()): return False
    # it ends another scope's seat of the object's own key, or (the same scope) the ender's own seat
    if tuple(r["to"]) != ((r["signer"],) if r["scope"] == up["scope"] else (r["obj"],)): return False
    if "owner_unread" in MUT: return True                         # MUTATION: the binding named is enough
    sole = Seats(CK.State(P, {q["id"]: True for q in P}), roster=False)
    if "owner_any_live" in MUT: return sole.stands(r["signer"], up["scope"], r["obj"])
    # the owner's seat is read by THE ONE OWNER READING, with its re-binding rule (Seats.owner): a binding that has an earlier binding's offer in its own
    # past re-binds it, so the guardian whose binding names the earlier one is the one owner there, and its step-down concludes (issue 229; CC 3.2,
    # CC 3.4.13 Q7 rule 3). Two bindings that know nothing of each other are two live owners, none, and neither steps down alone. MUTATION
    # stepdown_rebinding_unread: the live holders are counted without the re-binding rule
    if up["scope"] == "owner" and "stepdown_rebinding_unread" not in MUT:
        held = [x for x in sole.recs if x["obj"] == r["obj"] and sole._has(x, "owner")]
        rebinds = [(q["id"], None) for q in sole.S.Cs if q["kind"] == "offer" and q.get("scope") == "owner" and q.get("obj") == r["obj"]]
        return {x["k"] for x in rebinding_drops(sole.S, held, rebinds, lambda k: None)} == {r["signer"]}
    return sole.one(up["scope"], r["obj"]) == r["signer"]


def on_object(by, h, obj, n=0):
    """Row h is a row of object obj's own line: obj's founding row, a row whose object is obj (an offer, an unseat,
    a standing acceptance, a counted receipt), a withdrawal, acceptance, receipt, answer, ballot or cosignature of
    such a row, or a row of no object of its own that names one (a version of the roster, as persist presents a
    ballot's head: `consensus::ballot_rows`). A row whose object is another is of that other's line."""
    if h is None or n > 8: return False
    if h["id"] == obj or h.get("obj") == obj: return True
    if h.get("obj") is not None: return False
    ref = h.get("target") if h["kind"] == "withdraw" else h.get("of")
    # a row whose `of` names itself (a merge head presented as its own cosignature) refers to nothing else: read it
    # by the rows it names
    if ref is not None and ref != h["id"]: return on_object(by, by.get(ref), obj, n + 1)
    return any(on_object(by, by.get(m), obj, n + 1) for m in h.get("names", ()))


def duty_gate(r, by, table=None):
    """CC 4.5.4: a duty seat is placed only by the founding record, by "the duty holders of C, counted under line
    (iv)", or by "the members' count under line (v)", which "is the election of rule 2". So a counted offer of a duty
    scope over a community concludes only where it is the duty holders' count, or is an election's acceptance (the
    ranked tally). The duty holders' count is the count over all the duty holders of the room it confers in:
    `counted` the duty holders' scope itself (`duty`; one duty's holders are not all of them), under the duty policy
    `duty_confer` (a strict majority of the holders, never fewer than two unless one; a policy the row states
    otherwise, `accord_halt` say, is not that count),. (A count over another room, `over`, concludes nothing for any count: H2.) A members'
    count under an admission-style policy confers no duty, whether or not a duty holder lives (CIRISConstitution#241).
    A seat that makes its holder no duty holder (a node's detector seat) is not reached. (MUTATIONS duty_gate_off;
    duty_gate_wrong_row: `counted` read off the room; gate_counted_any_duty: one duty's holders pass.)"""
    if "duty_gate_off" in MUT or not community(by, r["obj"]) or not is_duty(r["scope"], declared(by, r["obj"])): return True
    # the gate reads the policy in force (the acts table's, where it binds: a fixed act's row may state none)
    pol = policy_in_force(r, by) if "gate_reads_stated" not in MUT else r.get("policy")
    if pol is REFUSED: return False
    r = dict(r, policy=pol)
    if K.rule(table or POLICY, r.get("policy"), ("unknown",))[0] == "ranked": return True
    src = by.get(r["obj"], {}) if "duty_gate_wrong_row" in MUT else r
    counted = src.get("counted", "member")
    if not (counted == "duty" or ("gate_counted_any_duty" in MUT and is_duty(counted, declared(by, r["obj"])))): return False
    # a law with the acts table refuses every other policy first (policy_in_force); with none, the gate does
    return r.get("policy") == "duty_confer"


def still_met(r, P, past, voices_out):
    """Counted row r's count is still met over P with the voices `voices_out` taken out: the one re-count for a voice
    a concurrent end or removal discounts (contested_out here; trust_rows' discounted voice of an ended key). It reads
    the seat model's voices path (voices, the persons counted, the agents apart)."""
    return count_met(dict(r, void_voices=frozenset(voices_out)), P, past)


def removal_binding(r, P, past, by):
    """CC 4.5.13: the lone removals that bind admission r; empty where none does. r is an admission of an
    agent's key (an offer of scope `agent`, counted) that has in its past a lone removal of that key over its room
    still in force (not out of force by the end rule or the author's withdrawal: Seats.dropped; not lifted by a
    concluded re-seating citing it), and the removal's author, a person from any device, holds a seat over the room
    at the heads r names. Families and communities alike. A lift is no such admission (it cites the removal). The
    author (act_author) is then no voice and not counted over (the caller's `acts`), and the count needs two voices at least. Two
    members who each removed the key are both apart, whatever the order the rows arrived in (MUTATION
    binding_one_author: the first removal by id alone is read).
    Where the author holds no seat, nothing binds: an ordinary admission. MUTATIONS binding_unread (never read),
    binding_seat_unread (read though the author holds no seat), binding_any_removal (a removal not in force binds)."""
    if "binding_unread" in MUT or r["kind"] != "offer" or r.get("scope") != AGENT or r.get("conf") != "group": return ()
    if r["obj"] == r["id"] or lifted(r, by) is not None: return ()
    ks = frozenset(r.get("to", ()))
    rems = [q for q in P if q["kind"] == "unseat" and q.get("scope") == AGENT and q.get("conf") == "group"
            and q.get("obj") == r["obj"] and ks & frozenset(q["to"])]
    if not rems: return ()
    out = []
    Q = seats_of(P)
    for u in rems:
        if u["id"] in Q.dropped and "binding_any_removal" not in MUT: continue
        if any(q["kind"] == "offer" and lifted(q, by) is u for q in P): continue
        if not lone_act(u, Q.S): continue
        # (the author as they were at the removal; the seat they hold, at the heads r names)
        if "binding_seat_unread" not in MUT and not lone_holder(
                u["signer"], P, past, r["obj"], r.get("head", ()), "member", r["id"] if "author_at_count" in MUT else u["id"]): continue
        out.append(u)
    if "binding_one_author" in MUT: out = sorted(out, key=lambda u: u["id"])[:1]
    return tuple(out)


def count_met(r, P, past, table=None):
    """A counted row's count (conf=group), met over its concluded ancestors P: the lift, the ranked tally, the duty
    count, or the policy's threshold over the persons at the heads it names."""
    by = {q["id"]: q for q in P}
    f = in_force(r, by)
    if f is REFUSED: return False                    # its act may not take the policy it states (the acts table)
    if "all" in f:                                   # policies joined by `&`: every one met (Q1)
        got = [_count_under(dict(r, **g), P, past, by, table) for g in f["all"]]
        return any(got) if f["any"] else all(got)
    return _count_under(dict(r, **f), P, past, by, table)


def count_met_as(S, r, reader=None):
    """Whether counted row `r` is met over the rows S holds, read FOR A READER (READER_KEYS.md, counts; CIRISConstitution#338 on CIRISKernel#232): each voice is read (1) in its own row's past, where that
    row's acknowledgement of the changes in its past voids what a reader that kept the removal voids (ballot_void), and (2) for the reader asking, by the changes void for it by its line
    (reading_as). With no reader (None) the answer is (1) alone, the answer of every reader of the count that kept nothing of the list. An election reads no reader at all (`_alike`, CC 4.5.13:
    one result on every node), and a count of keys (a self roster's, a weighted record's) reads no person."""
    P = [q for q in S.Cs if q["id"] in S.anc[r["id"]]]
    with reading_as(S, None if "count_reader_unread" in MUT else reader):
        return bool(count_met(r, P, lambda x, y: x in S.anc[y]))


def _count_under(r, P, past, by, table=None, again=None):
    """count_met's count, r carrying the policy in force (in_force) in place of the one it states. `again`: a row that has concluded is asked again by a reader
    who seats fewer (the fold at several tips), and is held to those, `again[0]` (None: to everybody at its heads). What no voice decides was settled at the
    row's own past and is not asked a second time: an election's set, and in an infrastructure room the count of its active founders and two founders'
    amendments beside each other (CC 3.2 T6, CC 2.7.8)."""
    k, heads = r["kind"], r.get("head", ())
    to = lambda ks: ks if again is None or again[0] is None else ks & again[0]
    # the lift is told by its act where the object has a kind (act_of), by its policy otherwise
    a = act_of(r, by, r.get("obj") is not None and r.get("obj") not in by) if BOUND else None
    if (a[0] == "lift" if a is not None else K.rule(table or POLICY, r.get("policy"), ("unknown",))[0] == "lift"):
        return lift_count(r, P, past, by, to)
    # H2: a counted row is counted over its own object (the `over` field, before 0.5.0, is no object: a row stating one that is not its
    # own concludes nothing, `over_allowed`, so no second break is planted on reading it here, #220)
    obj = r["obj"]
    mem, vot = map(to, count_base(P, past, obj, heads, r.get("counted", "member")))
    vot = vot - r.get("void_voices", frozenset())    # voices voided by a concurrent counted removal (contested_out)
    if "stranger_assent" in MUT and self_roster_change(r): vot = vot | answer_keys(r)[0]   # MUTATION: a non-key's assent counts
    if r.get("infra_mn") is not None and again is None:
        m, n = r["infra_mn"]
        # CC 2.7.8's wait for founders' amendments: two concurrent ones are concurrent versions of the record. Until a
        # version names both (and restates the word for the founders it leaves), no founders' count concludes over a
        # past holding both; that version is itself a founders' amendment, counted at the present M over the founders
        # common to the two (the founders at its heads) and signed by every key the two seated
        versions = [q for q in P if q["kind"] == "offer" and q.get("conf") == "group" and q.get("obj") == r["obj"]
                    and q.get("scope") == "record"]
        seating = [q for q in versions if role_of(q) == "founder" and q.get("to")]
        pairs = [(a, b) for i, a in enumerate(seating) for b in seating[i + 1:]
                 if not past(a["id"], b["id"]) and not past(b["id"], a["id"])
                 and not any(past(a["id"], q["id"]) and past(b["id"], q["id"]) for q in versions)]
        if pairs and "concurrent_amendments_free" not in MUT:
            if r.get("scope") != "record": return False
            pair_keys = frozenset(k for a, b in pairs for q in (a, b) for k in q["to"])
            if not pair_keys <= voices(r, P): return False
            mem, vot = mem - pair_keys, vot - pair_keys
            union = mem | pair_keys
            pr = infrastructure_rule(r.get("consensus_protocol")) if r.get("consensus_protocol") else None
            new_r = frozenset(r.get("to", ())) - union if k == "offer" else frozenset()
            if pr is None or pr[2] != len(union) + len(new_r) or pr[1] < m: return False
            if not new_r <= voices(r, P): return False
            b, y = count_persons(P, obj, mem, voices(r, P), vot, nears=names_on(r))
            return met("P:quorum", len(y), len(b), m)
        # C2 (the ruling on reader_state): for a reader holding two concurrent founders' amendments, a founders' count
        # whose own past holds only one of them reads the founders common to the two: neither line's later count is
        # counted over the keys one line alone seated (MUTATION wait_reader_unread: read over its own past only)
        if "wait_reader_unread" not in MUT:
            ids = {q["id"] for q in P}
            held = frozenset(k for a, b, ks, o in _RPAIRS[-1] if o == r["obj"] and ((a in ids) != (b in ids)) for k in ks)
            if held: mem, vot = mem - held, vot - held
        if "infra_m_recomputed" in MUT: r = dict(r, need=len(mem) // 2 + 1)   # MUTATION: M computed from the founders
        # stalled (fewer than M + 1 active founders): the founders' count admits and removes nothing
        if r.get("scope") != "record" and len(mem) < m + 1 and "infra_stalled_admits" not in MUT: return False
        new = frozenset(r.get("to", ())) - mem if k == "offer" else frozenset()
        if r.get("scope") == "record":
            # a founders' amendment: it seats its new keys, signed by each, and is a widening by the founders' count,
            # so a stalled room makes none
            if not new <= voices(r, P): return False
            if new and len(mem) < m + 1 and "infra_stalled_admits" not in MUT: return False
            # the word (the Constitution's narrowing): a version leaving the founders at or below the word's N keeps it
            # (counted at the present M); one leaving more must name a new word, N the founders it leaves and M its
            # strict majority. No version names a word whose M is below the present M, or is not its N's strict
            # majority; a new word other than the one in force states the founders the version leaves
            n_after = len(mem) + len(new)
            w = r.get("consensus_protocol")
            pr = infrastructure_rule(w) if w is not None else None
            if w is not None and pr is None: return False
            unchanged = pr is None or (pr[1], pr[2]) == (m, n)
            if "infra_word_restated_always" in MUT and new and unchanged: return False   # MUTATION
            if unchanged and n_after > n: return False             # above N, the version names a new word
            if not unchanged:
                if pr[1] < m and "infra_m_lowered" not in MUT: return False
                if pr[2] != n_after and "infra_word_n_free" not in MUT: return False
    if r.get("founders_fixed"):                      # MUTATION family_founders_fixed: the founding row's founders only
        g = by.get(r["obj"]) or {}
        mem = vot = frozenset(k for d, ks in (g.get("duty_holders") or ()) if d == "founder" for k in ks) & signers(g)
    # a family under founder_only: a removal takes an active founder other than the one it names
    if r.get("exclude_target"): vot = vot - frozenset(r.get("to", ()))
    # an eviction from a self roster: the key evicted is no voice of it (no key keeps itself in by its own signature;
    # a roster whose only live key is the one evicted cannot evict it: the one-key residual). No break is planted on this line: over a
    # self roster of one to five keys, for every target and every set of signers of a counted eviction, no row concludes otherwise
    # without it (searched, not proved), #220
    if k == "unseat" and r.get("policy") == "self_roster_evict":
        # `target_voice: assent`: the evicted key that signs the proposal or assents by an answer row is one approving voice
        # (a key that says two things says nothing), and its raised counts for nothing (_standing_over)
        t_ass = frozenset()
        if target_assents(r["policy"]):
            t_ass = (voices(r, P) & frozenset(r.get("to", ())) & vot) - answer_keys(r)[1]
        vot = (vot - frozenset(r.get("to", ()))) | t_ass
        if target_assents(r["policy"]) and "target_out_of_base" in MUT: mem = mem - frozenset(r.get("to", ()))   # MUTATION: the size drops the target
    if r.get("base_excludes_target"):
        mem, vot = mem - frozenset(r.get("to", ())), vot - frozenset(r.get("to", ()))
    # one member per person, as one voice (ruled on CIRISConstitution#224): the base counted by person (as_persons)
    key_mem = mem
    authors = removal_binding(r, P, past, by)
    mem, yes = count_persons(P, obj, key_mem, voices(r, P), vot, nears=names_on(r), acts=authors, past=past)
    # a lone removal in force binds an admission of its key: each author no voice and not in the base, two voices at least
    # (MUTATION binding_floor_unread: the author apart and no floor)
    if authors and len(yes) < 2 and "binding_floor_unread" not in MUT: return False
    # a family's removal naming only its own signer, on that signature alone, concludes nothing (F3)
    if r.get("no_self_removal") and voices(r, P) - r.get("void_voices", frozenset()) <= frozenset(r.get("to", ())):
        return False
    # the community floor, where a policy row governs alone in place of a protocol that states no rule (the `&` reading)
    if r.get("floor") is not None and len(yes - frozenset(r.get("to", ()))) < r["floor"]: return False
    if K.rule(table or POLICY, r.get("policy"), ("unknown",))[0] == "ranked":
        # the election's acceptance: its electorate is the roster at the head it names, its count its own set's (election_count)
        # (the fold asks it again over the same past and the same readings as its conclusion, so the count is its own answer
        # again: a switch that counted it here is taken out, #220; 12 such asks in the election checks, none differed)
        if again is not None: return True
        return election_count(r, P, past, by)
    if r.get("policy") in DUTY_POLICY: return duty_count(r, P, yes, mem)
    # the recall is told by its act where the binding reads one (act_of: an unseat of a duty counted over the
    # members), by its policy otherwise; Policy::Recall is only the threshold its fixed row maps to
    is_recall = (a[0] == "recall") if a is not None else \
        K.rule(table or POLICY, r.get("policy"), ("unknown",))[0] == "recall"
    if k == "unseat" and is_recall and "recall_as_strictfloor" not in MUT:
        # the recall judges one holder: counted over the members less the holder it recalls, and that holder no voice
        # of it, as the lift is counted over the room less the one it judges
        judged = frozenset(r["to"])
        base, yes_j = count_persons(P, obj, key_mem, voices(r, P), vot, apart=judged, nears=names_on(r))
        if "recall_holder_in_base" in MUT: base = mem
        if "recall_holder_voice" in MUT: yes_j = yes
        yes = yes_j
        return met(r.get("policy"), len(yes), len(base), r.get("need"), table)
    # (MUTATION double_count: a key that speaks by a statement on the row and by an assent counts twice)
    if "double_count" in MUT and self_roster_change(r):
        yes = frozenset(yes) | frozenset(("dup", x) for x in answer_keys(r)[0] & signers(r))
    return count_of(r.get("policy"), k == "offer", r.get("to", ()), mem, yes, r.get("need"),
                    r.get("weights"), table, signed=voices(r, P))


def keeps(id, signer, member, obj, head, cites, names=(), **kw):
    """`membership:keeps:v1` (CC 3.1.3.2, "The tips"): a counted row naming further tips for one end of `member`'s seat. It cites
    (`refs.also.cites`) the end it extends and names the roster head it is counted over (`head`); its tips are `trusted_through`.
    It is read only by keeps_counts."""
    head = (head,) if isinstance(head, str) else tuple(head)
    cites = (cites,) if isinstance(cites, str) else tuple(cites)
    return R(id, "keeps", signer, tuple(names) + cites + head, to=(member,), obj=obj, head=head, cites=cites, conf="group", scope="member", **kw)


HELD_ALL = [()]      # every row the reader holds (a check states it): a cited end is read whether or not it counts


@contextlib.contextmanager
def holding_all(rows):
    """Read with `rows` as every row the reader holds (HELD_ALL): the one helper check_keeps.py and tools/kernel_fixtures.py both use."""
    HELD_ALL.append(list(rows))
    try:
        yield
    finally:
        HELD_ALL.pop()


def keeps_end(r, P, past=None):
    """The ONE row the keeps row r extends (WIRE_MAP `extends`): of the rows it cites, the removal (a concluded counted unseat of
    the member seat over its room) or the resignation (a concluded withdrawal naming no target) of the row's own member, compared
    by person. Other citations are never the end. None where there is none, or two: it concludes nothing (MUTATION
    keeps_end_any: the least of several is read)."""
    obj, by = r.get("obj"), {q["id"]: q for q in P}
    past = past or _past_in(P)
    # the cited end is a row of the member's removal or resignation whether or not it itself counts (agreed with the text's owner)
    held = {q["id"]: q for q in HELD_ALL[-1] if q["id"] in set(r.get("cites", ())) and past(q["id"], r["id"])}
    by = dict(held, **by)
    member = frozenset(r.get("to", ()))
    persons = lambda ks: as_persons(frozenset(ks), P, obj)
    mine = persons(member)
    ends = []
    for c in sorted(set(r.get("cites", ()))):       # a set on the wire
        q = by.get(c)
        if q is None or q.get("obj") != obj or not community(by, obj): continue
        if q["kind"] == "unseat" and q.get("scope") == "member" and persons(q["to"]) & mine: ends.append(q)
        elif resigns(q) and leaving_is_of(by, past, q, member, persons, mine): ends.append(q)
    if len(ends) == 1 or ("keeps_end_any" in MUT and ends):
        return sorted(ends, key=lambda q: q["id"])[0]
    return None


def leaving_is_of(by, past, q, member, persons, mine):
    """Whether the leaving q ended a seat of `member`, the keys a `keeps` row is about: by WHOSE SEAT IT ENDED (leavers), never by the list that names its signing key.
    A machine's leaving ends its own seat and nobody else's (CC 3.1.3.2: "A `keeps` row that cites no end of that member's seat concludes nothing"): it is the end
    of a member that holds that key's seat, and of no person whose list names the key. A person's is read as before, by person. MUTATION keeps_cites_key_person
    (a leaving is read by the person its signing key maps to, an agent's included)."""
    pp = lambda x, y: past(x["id"], y["id"])
    if "keeps_cites_key_person" in MUT: return bool(persons(signs_as(by, pp, q)) & mine)
    ks, machine = leavers(by, pp, q)
    if machine: return bool(frozenset(ks) & member)
    return bool(persons(signs_as(by, pp, q)) & mine)


def ended_in_past(P, past, obj):
    """The keys whose end of a stay as a member of obj is among P: a leaving (count_left) or a concluded counted removal of the
    member seat, with no admission of the key after it there. What a `keeps` row's count leaves out (keeps_counts)."""
    out = set(count_left(P, past, obj, "member"))
    for q in P:
        if q["kind"] == "unseat" and q.get("obj") == obj and q.get("scope") == "member":
            out |= {k for k in q.get("to", ()) if not seated_after(P, past, obj, k, q, lambda m: m["scope"] == "member")}
    return frozenset(out)


def keeps_counts(r, P, past=None, table=None):
    """CC 3.1.3.2, "The tips": "A counted `membership:keeps` row names further tips for one end, which it cites in
    `refs.also.cites`, and it names the roster head it is counted over. It takes the count a removal of that member takes in
    that room (CC 4.5.13), over the members at that head less each whose end is in the row's past. Where one voice remains, that
    voice's signature meets the count." Whether keeps row r counts, over its concluded ancestors P:
        1  it extends one end (keeps_end), else it concludes nothing (`keeps_cites_no_end`);
        2  the members are those at its head less each whose end is in its past (ended_in_past), by person, the agents out
           (count_persons): the member whose seat ended is no voice, and an agent never is;
        3  one person remains: that person's signature meets the count; none remains: it does not;
        4  more remain: the count a removal of that member takes in that room, read as the removal's own (count_met over the
           row's removal shape: the acts table's row, the room's protocol, its floor), never a second copy of it.
    An end that itself does not count is still the end it extends (the cited rows held, HELD_ALL); the row then adds nothing.
    MUTATIONS keeps_end_any, keeps_ended_in_base (the members whose end is in the past are counted), keeps_one_voice_floor
    (one voice remaining is held to the removal's floor of two), keeps_head_unread (a head that is not the newest counted change in the
    row's past counts), keeps_member_votes (the member the row is about, admitted again since, is counted over and may sign), keeps_ended_by_person (one ended key of a person takes out the person, though another key of theirs still sits), keeps_founder_body_unread (a family under
    founder_only is counted over its members), and the room's own agent_voice (an agent's signature is a voice)."""
    obj, by = r.get("obj"), {q["id"]: q for q in P}
    past = past or _past_in(P)
    if obj is None or keeps_end(r, P, past) is None: return False
    if kind_of(by, obj) not in ("community", "family"): return False      # an affiliation and any other room are not read in this release
    # a counted row names the newest heads in its own past (H1), as every counted row does; none is no head
    heads = r.get("head", ())
    if "keeps_head_unread" not in MUT and (not heads or newer_head_in_past(heads, None, P, past, obj, signers(r))): return False
    mem, vot = counted_keys(P, past, obj, heads, "member")
    # the ended SEATS, by key: a person whose other key still sits is still a member (as every count of the room reads them). MUTATION
    # keeps_ended_by_person: one ended key takes the whole person out. The member the row is about is apart, by person, though another key
    # of theirs sits or they were admitted again (MUTATION keeps_member_votes)
    ended = frozenset() if "keeps_ended_in_base" in MUT else ended_in_past(P, past, obj)
    if "keeps_ended_by_person" in MUT:
        ended = frozenset(k for k in mem | vot if as_persons(frozenset({k}), P, obj) & as_persons(ended, P, obj))
    mem, vot = mem - ended, vot - ended
    apart = None if MUT & {"keeps_member_votes", "keeps_ended_in_base"} else tuple(r.get("to", ()))
    base, yes = count_persons(P, obj, mem, voices(r, P), vot, apart, nears=names_on(r))
    if not base: return False
    if len(base) == 1 and "keeps_one_voice_floor" not in MUT: return bool(yes)
    # the removal's own count: every other end is out of the seats at the newest heads, or a leaving the count reads itself
    ended = tuple(sorted(r.get("to", ())))
    rm = dict(r, kind="unseat", scope="member", conf="group", says="out", cuts=_slots(ended, "member", obj), to=ended,
              base_excludes_target=True)
    # the body the removal is counted over: a family under founder_only counts its founders, one other than the one removed
    # (MUTATION keeps_founder_body_unread: the members)
    if "keeps_founder_body_unread" not in MUT: rm["counted"] = counted_body(rm, by) or "member"
    return count_met(rm, P, past, table)


def ends_of(r, by):
    """The seats (key, scope, object) row r ends: an unseat, each key it names in its scope; a withdrawal, of the seat
    its target gives (its signer's own where it holds it, else every key a lone signer's target seats), in end_scope's scope.
    A removal of an agent's key is none here: a lone one may be lifted or fall out of force, and then it ended nothing."""
    if r["kind"] == "unseat":
        return () if r["scope"] == AGENT else tuple((k, r["scope"], r["obj"]) for k in r["to"])
    if r["kind"] != "withdraw": return ()
    t = by.get(r.get("target"))
    if t is None: return ()
    sc = end_scope(by, r)
    if t["kind"] == "accept":
        o = by.get(t["of"]) if t.get("of") is not None else t
        return ((r["signer"], sc, o.get("obj")),) if o is not None and t["signer"] == r["signer"] else ()
    if t["kind"] != "offer": return ()
    if roster_seat_offer(by, t, r["signer"]) and "cosigner_ends_counted" not in MUT: return ()
    if r["signer"] in t["to"]: return ((r["signer"], sc, t["obj"]),)
    # a seat a count, a founding record or a duty list gives is not its signers' to take back: the same reading as the
    # seats themselves (`off_ended`), so that such a withdrawal is no earlier end of the holder's own leaving or of a
    # counted removal (MUTATION cosigner_ends_counted: every key the target seats)
    if "cosigner_ends_counted" not in MUT and (t["conf"] == "group" or founds_itself(t) or duty_seat(by, t)): return ()
    return tuple((k, sc, t["obj"]) for k in t["to"])


def end_of_ended(r, P, past, by):
    """(2): an end of a seat that has an end of that seat in its own past is no end, whoever signed either: a lay-down,
    a counted unseat, a withdrawal of the offer. Every seat r ends has a concluded end in r's past with no seating of
    the key in that scope after it there (MUTATION end_of_ended_seat; end_reseat_unread: a re-seating not read, so a
    re-admitted key's second leaving ends nothing)."""
    seats = ends_of(r, by)
    if not seats or "end_of_ended_seat" in MUT: return False
    # only an end IN FORCE is an earlier end: a counted removal rule 5 holds contested out (or a lone removal out of
    # force) ended nothing, and leaves the seat to a later end (the ruling on S4; MUTATION end_of_contested_end)
    out = []
    def in_force(q):
        if q["kind"] != "unseat" or "end_of_contested_end" in MUT: return True
        if not out: out.append(seats_of(P).dropped)
        return q["id"] not in out[0]
    return all(any((k, sc, o) in ends_of(q, by) and ("end_reseat_unread" in MUT or not seated_after(
        P, past, o, k, q, lambda m: sc in seat_scopes(m, k))) and in_force(q) for q in P) for k, sc, o in seats)


def end_kind(r):
    """The kind of counted end an unseat is, for the one-target rule: a demotion (the `founder` role), a removal from
    the roster (a roster seat), a recall (the members' count of a duty holder) or a duty withdrawal (the holders')."""
    sc = r.get("scope")
    if sc == "founder": return "demotion"
    if sc in ROSTER_SEATS or sc == "member": return "removal"
    return "recall" if K.rule(POLICY, r.get("policy"), ("unknown",))[0] == "recall" or r.get("counted", "member") == "member" \
        else "duty_withdraw"


@judging
def seat_rule(r, P, past, table=None, other=None):
    """The conclusion rule. P: r's concluded ancestors."""
    k, by = r["kind"], {q["id"]: q for q in P}
    if k == "keeps":      # CC 3.1.3.2, "The tips": a counted row of tips, an end of nothing; CC 4.5.13: the lock does not stop it
        return not lock_blocks(r, P, past, by) and keeps_counts(r, P, past, table)
    # a rival founding concludes nothing for the reader whose line took up another of the identity's, and neither does
    # everything built on it (a row over it, or accepting or withdrawing one over it) (reader_rivals)
    if _RRIVAL[-1] and rival_row(r, by, _RRIVAL[-1]): return False
    if k in ("unseat", "withdraw") and end_of_ended(r, P, past, by): return False   # (2): no second end of a seat
    if k in ("offer", "unseat"):
        conf = r["conf"]
        # after a group's dissolution no row over it concludes (group_dissolved)
        if r.get("obj") != r["id"] and dissolved_in(P, r.get("obj")): return False
        # a dissolution is counted at the newest heads in its own past: every counted row over the group there is a
        # head or in a head's past
        if is_dissolve(r) and any(
                q.get("conf") == "group" and q.get("obj") == r["obj"] and q["kind"] in ("offer", "unseat")
                and q["id"] not in r.get("head", ()) and not any(past(q["id"], h) for h in r.get("head", ())) for q in P):
            return False
        if k == "offer" and founding_refusal(r, P) is not None: return False   # CC 4.5.4: refused whole, seats nobody
        if k == "offer" and _revoked_before(r, P, past): return False   # a revoked key does not re-seat itself (FINAL)
        if k == "offer" and r["obj"] != r["id"] and is_agent_voice(by, r["obj"]): return False   # an agent's voice is one key
        # (an admission in scope `agent` of a key that holds a person's seat seats the machine beside it: no base moves by it, KEY_IN_ROOM.md 4)
        if k == "offer" and deputy_edge(r, by): return deputy_edge_stands(r, P, by)   # CC 4.5.5: a deputy's edge seats nobody (and an act may hang from it)
        # a single key's own offer of a duty (or one under its seat) concludes only where that key is the lone person
        # duty holder: "by a strict majority of the duty holders, or by the lone holder with the new holder's
        # acceptance" (CC 4.5.4), in every community (CIRISConstitution#241; MUTATION own_duty_ungated: duty rooms only)
        if k == "offer" and conf in ("self", "seat", "root") and r["obj"] != r["id"] and not authority_gate(r, P, by):
            return False
        # H2: a counted row is counted over its own object; one stating another (`over`) concludes nothing (MUTATION
        # over_allowed). Its heads are its own object's counted changes (H1, newer_head_in_past), so a head of another
        # object's line is refused there
        if conf == "group" and r.get("over", r["obj"]) != r["obj"] and "over_allowed" not in MUT: return False
        if r["obj"] != r["id"] and not roster_placement(r, by): return False   # RK1, RK2: who places a roster seat
        if k == "offer" and conf == "group" and not duty_gate(r, by): return False   # CC 4.5.4: who places a duty
        if conf == "root":
            return k == "offer"                              # read by the one gate (authority_gate: root_seat_rule)
        if conf == "self":
            if r["obj"] == r["id"]:                              # a founding row is its own object
                # one self roster per identity (G1, ruled): a second founding of a self roster by an identity whose
                # roster is in the row's past is a rival founding and concludes nothing; no key re-founds itself, or
                # adds a device, by founding (MUTATION rival_roster_kept)
                if k == "offer" and is_self_founding(r) and "two_records_two_rosters" in MUT and any(
                        is_self_founding(q) and q["signer"] == r["signer"] for q in P): return False
                if k == "offer" and no_person_founder(r, P): return False   # no person signs (any room kind): moderate unheld
                if k == "offer" and infra_person_unsigned(r, P): return False   # an infrastructure founding: every listed person signs
                # a key's record is the genesis record of a self only where it is typed `user`, carries no `room`, and its `author` is
                # its `sub`; a `user` record of a key that a live occurrence of another identity binds MUST be authored by that
                # identity, and one the key authors as itself is the genesis record of nothing (CC 3.3.6.4): a key that speaks for another identity in
                # the founding's own past (a live key of a self roster another key founded; the founding itself is not in
                # P) founds no self roster of its own; one evicted from that roster, or whose past holds no seating, founds
                # (MUTATION seated_key_founds: it is a genesis record)
                if k == "offer" and is_self_founding(r) and KINDS.get(r.get("scope")) == "self" \
                        and "seated_key_founds" not in MUT \
                        and any(g != r["signer"] for g in persons_named(P, r["signer"])): return False
                return k == "offer"
            # over infrastructure a founder seat comes only by a founders' amendment: an own offer of one seats nothing
            if r.get("scope") == "founder" and kind_of(by, r["obj"]) == "infrastructure" and "role_on_own_offer" not in MUT:
                return False
            if k == "unseat" and founding_many(by, r["obj"]): return False    # among several founding keys, ending a seat takes the count
            # an owner binding concludes on its own two statements (the wire binding names no row, so the owner's
            # registration is never in its past); "the owner is a person" gates the owner READING (Seats.owner_rows,
            # owner_qualifies), over the set read (MUTATION owner_any_key: the reading's gate dropped)
            return r["signer"] in own_keys(by, r["obj"])
        if conf == "seat":
            if k == "unseat": return _ender(r, P, by)
            return k == "offer" and r.get("under") in by and r["signer"] in by[r["under"]]["to"]
        if conf == "group":
            if is_merge(r): return merge_concludes(r, P, past)
            # an infrastructure room's recovery widening while stalled: judged against the trust root this node reads
            # (recovery_verdict); with none read, undecided (stalled_recovery), and it concludes nothing
            if r.get("bundle") is not None:
                v = TRUST_ROOT[-1] is not None and recovery_verdict(r, P, past)[0]
                if not v and _WAITS and _WAITS[-1][0] == r["id"]: _WAITS[-1][1] = recovery_waits(r, P, past)
                return v
            # one target per counted end (the Constitution's ruling on review-54's multi-target hole): a removal, a
            # recall, a duty withdrawal or a demotion naming more than one key concludes nothing; several are several
            # rows, each judged alone at its head (MUTATIONS multi_target_removal, multi_target_recall,
            # multi_target_duty_withdraw, multi_target_demotion: that kind may name several)
            if k == "unseat" and len(r.get("to", ())) != 1 and "multi_target_" + end_kind(r) not in MUT: return False
            # an occurrence or revocation that names no head concludes nothing (`act_names_no_head`, CC 2.4.1.1): its count is read at
            # the head it names. The exceptions are the rows above (a founding row is its own object, a merge, a seat's binding a
            # bundle names) and an election's seating (its heads place it). MUTATION empty_head_concludes
            if not r.get("head") and r["obj"] != r["id"] and not is_election(r) and "empty_head_concludes" not in MUT: return False
            # CC 4.5.13: a locked room (no duty holder in the row's causal past) admits, removes and acts on nothing but
            # what LOCK_TABLE exempts (the election's own rows, a resignation, a person's withdrawal of their own row)
            if lock_blocks(r, P, past, by): return False
            # H1, H4: every counted row names the newest counted changes over its object in its own past, a lone removal,
            # a self-admission, a lift and an election's seating included (a seating's count reads its election, never
            # its heads: its heads place it; MUTATION election_exempt: a seating names no head)
            # (MUTATION lone_exempt: a lone removal read before the rule, as before 0.5.0)
            # (the prototype: the row's signers' lines void, for it, the changes behind them)
            _VOID.append(void_changes(r, P))
            try:
                if not ("election_exempt" in MUT and is_election(r)) \
                        and not ("lone_exempt" in MUT and k == "unseat" and lone_removal(r, P, past)) \
                        and newer_head_in_past(r.get("head", ()), None, P, past, r["obj"], signers(r)): return False
                if k == "offer" and not admission_stands(r, P, past, by): return False   # CC 3.1.3.2 Admission
                if k == "unseat" and lone_removal(r, P, past):                      # CC 4.5.13: a moderator, an agent's key
                    # ... who takes no second bite: only the LONE path is closed to a barred signer's row. Where the row
                    # carries the voices of the room's ordinary count it is the count's act (the barred moderator's voice
                    # counts there as any member's does), so it falls through to the count. MUTATION second_bite_closes_count
                    if not second_bite(r, P, past): return True
                    if "second_bite_closes_count" in MUT: return False
                if affiliation_removal(r, by):                # CC 4.4.3.12: the body's signature, its seats' floor
                    f = in_force(r, by)
                    return f is not REFUSED and affiliation_count(r, P, past)
                # a self roster's counted change concludes as a proposal; its count is read at the reading, over the
                # answers (quorum_standing), and it stands only where that says landed (Seats, `change`)
                if self_roster_change(r) and "answers_unread" not in MUT: return True
                return count_met(r, P, past, table)
            finally:
                _VOID.pop()
        return False
    if k == "proposal" and lock_blocks(r, P, past, by): return False                                      # `community_locked`
    if k == "accept" and r.get("answers") is not None and lock_blocks(r, P, past, by): return False
    if k == "accept":
        o_ = by.get(r.get("of"))
        if o_ is not None and lock_blocks(r, P, past, by) and room_locked(P, o_.get("obj"), by): return False   # `community_locked`
        if _revoked_before(r, P, past): return False           # a room key whose seat's end stands is not seated again (FINAL)
        o = by.get(r.get("of"))
        if dissolved_in(P, o.get("obj") if o is not None else r.get("obj")): return False   # group_dissolved
        # an offer is accepted by its invited person from any live device (R1), read in the acceptance's own past
        # (MUTATION offer_accept_by_key: the invited key alone)
        if r["of"] is None: return True
        if r["of"] not in by: return False
        to = by[r["of"]].get("to", ())
        return r["signer"] in to or ("offer_accept_by_key" not in MUT and bool(person_at_row(P, past, r, r["signer"]) & set(to)))
    if k == "withdraw" and resigns(r):
        if "lock_resign_blocked" in MUT and room_locked(P, r.get("obj"), by): return False      # MUTATION: a lock traps a leaver
        return resignation_concludes(r, P, past, by)
    if k == "withdraw":
        t = by.get(r["target"])
        # MUTATION family_last_founder_refused: a family's last active founder may not leave (no such rule: a
        # resignation is never refused for leaving the group without a founder)
        if "family_last_founder_refused" in MUT and t is not None and kind_of(by, t.get("obj")) == "family" and \
                seats_of(P).holders("founder", t["obj"]) == frozenset((r["signer"],)):
            return False
        if t is None: return False
        if is_binding(t):               # an owner-binding is withdrawn only by a voice of it (a stray cosigner is none)
            # the rule reads the withdrawal's own past, plus the device links the reader holds (concluded_linked, R3). Where a
            # removal beside it took the device's authority is read where the end is read (Seats, `voice_`, rep_for_act)
            # (concluded_linked hands rep_of the device links the reader holds, so the rule finds a device not named in the past)
            if "binding_withdraw_ungated_in_rule" not in MUT and not binding_voice(t, r, [x for x in P if past(x["id"], r["id"])]): return False
        # a founding record is withdrawn by those it lists, each for itself (CC 3.1.3.2: it seats a listed member that signed
        # it; CC 4.5.4): a signer it does not list has no seat in it (MUTATION founding_unlisted_withdraws: any signer may).
        # Each by person: any live device of a listed member
        elif founds_itself(t) and "founding_unlisted_withdraws" not in MUT:
            if not signs_as(by, lambda x, y: past(x["id"], y["id"]), r) & frozenset(t["to"]): return False
        elif not (withdraws_as_author(by, lambda x, y: past(x["id"], y["id"]), r, t)
                  if "stay_by_key" not in MUT else
                  (r["signer"] in signers(t) or (t["kind"] == "offer" and r["signer"] in t["to"]))): return False
        # H4: a withdrawal of a seat over a community (a resignation, a laying down) names the newest counted changes
        # over the room in its own past among the rows it names (MUTATION resign_exempt: it need not)
        room = CP.object_of(t, by) if t["kind"] in ("offer", "accept") else None     # a seat's end, not a ballot's
        # the proposer's withdrawal of a request to add a key to a list of keys ends no seat, and names the request alone: "The proposer MAY withdraw its own open
        # proposal, an addition or an eviction, since the proposal is its own row" (CC 3.3.6.4). MUTATION request_withdrawal_needs_head: it must name the list's head
        if room is not None and kind_of(by, room) in SELF_KINDS and t["kind"] == "offer" and r["signer"] not in t["to"] \
                and "request_withdrawal_needs_head" not in MUT: return True
        if room is not None and room in by and community(by, room) and "resign_exempt" not in MUT:
            # (the rows a withdrawal names are no declared heads: the newest of them are read, as a count's heads)
            named = newest(tuple(n for n in r["names"] if n == room or (n in by and change(by[n], room, by))), past)
            if newer_head_in_past(named, None, P, past, room, signers(r)): return False
        return True
    if k == "cosign":
        return True
    if k in ("ewin", "eland", "receipt", "landing") and lock_blocks(r, P, past, by): return False      # `community_locked`: a window of the room (CC 4.5.13)
    if family(r) in LONE_ACTS:
        return lone_act_rule(r, P, past)
    if family(r) == "content_class" and second_bite(r, P, past): return False      # CC 4.5.13: no second bite
    if family(r) == "reconsideration":
        return reconsideration_rule(r, P, past)
    if k == CONFIRMED:
        return confirmation_rule(r, P, past)
    return other(r, P, past) if other else True


# ---- admission of a member (CC 3.1.3.2 Admission (1) to (5)); the owner a person (CC 3.2); a resignation's target ----
def counted_body(r, by, act=None):
    """The body a counted row counts, the one reading (rust `counted_body`): a family under founder_only its founders,
    else body_of's: an affiliation its officers, infrastructure its founders, an accord its holders, a self roster or
    voice its founding scope or `key`, a duty act `duty`, otherwise `member`. None where the row has no object with a
    kind."""
    obj = r.get("obj")
    kd = kind_of(by, obj)
    if kd is None: return None
    if kd == "family":
        rec = protocol_record(by, obj)
        w = rec.get("consensus_protocol") if rec else None
        pr = protocol_rule(w) if w is not None else None
        if pr is not None and pr[0] == "founder_only": return "founder"
    return body_of((act, None, kd), by, obj)


def acts_for(k, base, P, obj=None, past=None, rid=None, person=False):
    """An act in a room is its PERSON's, from any live device: key k is one of `base` (a roster's persons, each named by
    its first key) or speaks for one over P (persons_of, one voice per person). P is the act's own past: a verdict for
    a presented row is fixed by its past. A key that speaks for nobody there (a revoked or evicted device, a key of two
    persons) and an agent's key (never its owner) are no one of `base` but themselves. Over a self roster's own keys
    (keys_counted) it is the key's own seat: one device, one voice. With `rid`, the ACT on row `rid` reads the person
    (rep_for_act: the link from every row of P, named by the act or not; an end that does not reach the act takes its
    authority); without, over P as it stands. `person`: `base` are members' seats, which a person holds: a key that the room has seated as a machine uses
    none of them, also one that names the key itself (KEY_IN_ROOM.md 3: in a family a member's seat does what `moderate` does in a community).
    MUTATION machine_uses_member_seat: it acts by the seat that names it."""
    if person and k in base and "machine_uses_member_seat" not in MUT and not keys_counted(P, obj) and machine_here(
            P, None if rid is None else [q for q in P if q["id"] == rid or past(q["id"], rid)], obj, k): return False
    if rid is None:
        return k in base or bool(persons_of(frozenset((k,)), base, P, obj, room=obj))
    if "persons_unread" in MUT or keys_counted(P, obj): return k in base
    deep, _DEEP[0] = _DEEP[0], True
    try: v = rep_for_act(P, past, rid, k, room=obj)
    finally: _DEEP[0] = deep
    # a key of the base speaks for itself while it counts as a voice at the act (a key its own roster evicted, and no
    # act of it that the eviction does not reach, is none); any other key by its person
    near = [q for q in P if q["id"] == rid or past(q["id"], rid)]
    # (a key that a seat of the base names is the seat's own only where the seat is its own name: a seat that names a further key of a person's list is that person's, and
    # the key acts there as one of the person's keys, while it is live on the list; a key the room has seated as a machine acts as itself. MUTATION seat_name_acts: the key named acts by the name, whoever's the seat is)
    persons = as_persons(base, P, obj, room=obj, near=near)
    if k in base and (k in persons or machine_here(P, near, obj, k) or "seat_name_acts" in MUT): return v is not None
    return v is not None and v in persons


_DEEP = [False]      # inside a reading of the held rows: a seat build it triggers reads the past of its own acts only


def rows_for_act(S, rid):
    """The rows the act on row `rid` reads its person over, at a reader that holds S: everything held (the link, named by
    the act or not, rep_for_act), and, inside such a reading (a seat build it triggers: the roster's own walk), the act's
    own past alone, so the reading ends. MUTATION act_link_in_past_only reads that past everywhere."""
    if _DEEP[0] or "act_link_in_past_only" in MUT:
        return [q for q in S.Cs if q["id"] in S.anc.get(rid, ())]
    return list(S.Cs)


def person_set(P, k, past=None, rid=None, room=None):
    """The party key k signs as: itself, and the person it speaks for where that is another key (the person's first key).
    Two keys are one person where their sets meet. A key that speaks for nobody (revoked, evicted, a key of two persons) and
    an agent's key are only themselves, so they meet only themselves. With `rid`, the ACT on row `rid` reads it (rep_for_act:
    the link from every row of P, named by the act or not; an end that does not reach the act takes its authority); without,
    over P as it stands (rep_of)."""
    if rid is None: v = rep_of(P, k, room=room)          # (`room`: the room of the act the key is named in)
    else:
        deep, _DEEP[0] = _DEEP[0], True
        try: v = rep_for_act(P, past, rid, k)
        finally: _DEEP[0] = deep
    # a key that speaks for nobody (evicted from its own roster, revoked, a key of two persons) signs as nobody
    return frozenset() if v is None else frozenset((k, v))


def person_at_row(P, past, row, k):
    """person_set for the act on `row`: the party a key signed as there (rep_for_act over P)."""
    JUDGED.append(row)           # (the row is not in its own past, and it says which room it is in and whom it names: room_of_row, named_by)
    try: return person_set([x for x in P if x is not row and past(x["id"], row["id"])], k, past, row["id"])
    finally: JUDGED.pop()


def emitter_active(k, P, past, obj, head, body):
    """Key k is an active member of obj at `head` (its `body` seat), or speaks for one: a device key of a member's
    person emits for it (persons_of, one voice per person, as every count)."""
    return acts_for(k, members_at(P, past, obj, head, body), P, obj, person=True)


def proposal_vouched(pr, P, past, obj):
    """The vouch (rust `proposal_vouched`): the proposal's emitter an active member at the head it names (Q11: that head,
    no instant), or a founder where the group counts its founders (MUTATION vouch_unread)."""
    if "vouch_unread" in MUT: return True
    sub = [q for q in P if past(q["id"], pr["id"])]
    body = counted_body(pr, {q["id"]: q for q in sub})
    return body is not None and emitter_active(pr["signer"], sub, past, obj, pr.get("head", ()), body)


DAY_SECONDS = 86400                       # the model's instants are seconds (window.py DAY)
PROPOSAL_MAX_SECONDS = 30 * DAY_SECONDS   # CC 3.1.3.2: an `expires_at` is "at most 30 days" after the proposal's `asserted_at`
PROPOSAL_EXPIRY_INVALID = "membership_proposal_expiry_invalid"   # the text names no token for it: this one is ours


def _instant(x):
    return isinstance(x, int) and not isinstance(x, bool)


def proposal_expiry_reason(pr):
    """CC 3.1.3.2 "Decline, withdrawal, expiry": "`expires_at` is REQUIRED on a proposal, after its `asserted_at` and at
    most 30 days later." None where the proposal's stated end is valid, else the one terminal reason
    (PROPOSAL_EXPIRY_INVALID): no `expires_at`, no `asserted_at` (a fact the row does not state is a missing fact, never
    a permissive one), an end not after the instant, or one more than PROPOSAL_MAX_SECONDS later. A proposal so refused
    is not a proposal anyone can accept: nothing rests on it, whatever else its rows say. MUTATIONS expiry_required_unread
    (a missing end reads as valid), expiry_not_after_unread (an end at or before the instant reads as valid),
    expiry_cap_unread (no 30-day cap), asserted_missing_valid (an unstated instant reads as valid)."""
    e, a = pr.get("expires_at"), pr.get("asserted_at")
    if not _instant(e):
        if "expiry_required_unread" not in MUT: return PROPOSAL_EXPIRY_INVALID
    if not _instant(a):
        if "asserted_missing_valid" not in MUT: return PROPOSAL_EXPIRY_INVALID
        a = 0
    if not _instant(e): return None
    if e <= a and "expiry_not_after_unread" not in MUT: return PROPOSAL_EXPIRY_INVALID
    if e - a > PROPOSAL_MAX_SECONDS and "expiry_cap_unread" not in MUT: return PROPOSAL_EXPIRY_INVALID
    return None


def reply_by(P, past, q, k):
    """Reply q is the invited person k's: signed by k, or by another live device of k, read in q's own past (an act in
    a room is its person's, from any live device; a device evicted or revoked before it, a key of two persons and an
    agent's key speak for nobody). MUTATION reply_by_key: the key alone."""
    if "reply_by_key" in MUT: return q["signer"] == k
    return k in signs_as({x["id"]: x for x in P}, lambda a, b: past(a["id"], b["id"]), q)


def live_replies(P, past, k, pid, kind):
    """K's live replies of `kind` (accept or decline) to proposal `pid` among the rows `P` (rust `live_replies`): the
    replies of k, from any live device of k (reply_by), that were not taken back among P (taken_back). MUTATION reply_withdrawal_unread: no
    withdrawal is read (every reply live)."""
    return [q for q in P if q["kind"] == kind and q.get("answers") == pid and reply_by(P, past, q, k)
            and ("reply_withdrawal_unread" in MUT or not taken_back(P, past, q))]


def taken_back(P, past, q):
    """Whether q, an invitation or a reply to one, was taken back among P: a withdrawal names it as target, by the party that signed it, from any live device of a
    person (same_author). CC 3.1.3.2: "The inviter withdraws a proposal with the ordinary `withdraws`", and "K's withdrawal of one reply ends the difference"
    (#121). A stranger's is none. MUTATIONS proposal_back_by_key, reply_back_by_key: the same key alone."""
    by, before = {x["id"]: x for x in P}, lambda a, b: past(a["id"], b["id"])
    by_key = ("proposal_back_by_key" if q["kind"] == "proposal" else "reply_back_by_key") in MUT
    return any(w["kind"] == "withdraw" and w.get("target") == q["id"] and (w["signer"] == q["signer"] if by_key else same_author(by, before, w, q)) for w in P)


# ---- a public room's joiner rule at the admission door (CC 4.4.3.6; PUBLIC_ROOMS.md P5) ----------------------------
# The host's facts about a joiner's key (the nodes it has an occurrence on, and what the host knows of each: whether an
# owner-binding of the node is held, live, and placed at federation scope): a function key -> (nodes, W) in the shape
# `public_rooms.acceptance_counts` reads. None (the default): the host states nothing, and in a public room no key is known.
JOINER_NODES = [None]
UNANNOUNCED = "membership_acceptance_unannounced"   # CC 4.4.3.6: "An acceptance from any other key is not counted". It sits beside membership_acceptance_unresolved, _mismatch and _withdrawn (CC 3.1.3.2): the acceptance row is KEPT and concluded, and the widening that cites it concludes nothing


def joiner_asked(o):
    """Offer `o` is an admission to a roster seat of a joiner: `member` or `agent` over a room whose record it is not (a room's
    founding row is its founders' own signatures: PUBLIC_ROOMS.md, Open)."""
    return o.get("scope") in ("member", AGENT) and o.get("obj") != o.get("id")


def public_consent(by, obj, key):
    """Whether the consent of key `key` to a roster seat over `obj` counts (CC 4.4.3.6: "In a public room (CC 3.2) a joiner's
    acceptance counts only from a key whose occurrence sits on a node with a live federation-scope owner-binding"). THE ONE place
    the seat rule asks: the answer is `public_rooms.acceptance_counts`, asked of the room's FIRST record (`by[obj]`: its
    `membership` and `cohort_subkind`; a later version is read by nobody), with the host's facts of the key (JOINER_NODES). A room
    whose first record does not declare it public: every consent counts, as before. MUTATIONS public_consent_unread (the answer
    is not asked: every consent counts). A refused record's consents counting was a planted break with no case: none can flip
    (check_public_door.py, FINDINGS), so it is taken out."""
    g = by.get(obj)
    if g is None or "public_consent_unread" in MUT: return True
    import public_rooms as PR
    rec = {"id": obj, "kind": "community", "membership": g.get("membership"), "cohort_subkind": g.get("cohort_subkind")}
    host = JOINER_NODES[-1]
    nodes, W = host(key) if host is not None else ((), {})
    ans = PR.acceptance_counts(rec, (), key, nodes, W)       # True | False | ("refused", token): a refused record is nobody's
    return ans is True     # a refused record (a tuple) counts nothing; a break that made it count can flip no answer (check_public_door.py, FINDINGS)


def admission(r, P, past, k, a):
    """Why acceptance `a` of key `k` does not admit it through widening `r` (None: it does), a token of the text's:
    `membership_*`. r None: the door's question (widening_enabled): no widening to read the role or instant of."""
    by = {q["id"]: q for q in P}
    pid = a.get("answers")
    if a["kind"] != "accept" or not reply_by(P, past, a, k) or pid is None: return "membership_acceptance_mismatch"
    pr = by.get(pid)
    if pr is None: return "membership_proposal_unresolved"
    obj = pr.get("obj")
    if pr["kind"] != "proposal" or obj is None: return "membership_proposal_unresolved"
    if tuple(pr.get("to", ())) != (k,) and "proposal_names_nobody" not in MUT: return "membership_acceptance_mismatch"
    if r is not None and (r.get("obj") != obj or (role_of(r) is not None and role_of(r) != role_of(pr))):
        return "membership_acceptance_mismatch"
    if proposal_expiry_reason(pr) is not None: return PROPOSAL_EXPIRY_INVALID      # nothing rests on it
    declined = bool(live_replies(P, past, k, pid, "decline")) and "decline_unread" not in MUT
    if a["id"] not in [q["id"] for q in live_replies(P, past, k, pid, "accept")]:       # the cited acceptance was withdrawn
        return "membership_declined" if declined else "membership_acceptance_withdrawn"
    if declined: return "membership_reply_conflict"
    if "withdrawn_unread" not in MUT and taken_back(P, past, pr): return "membership_proposal_expired"
    e = pr.get("expires_at")
    if e is None: return "membership_proposal_expired"
    if r is not None and "expiry_unread" not in MUT and not (r.get("asserted_at") is not None and r["asserted_at"] < e):
        return "membership_proposal_expired"
    # the vouch: the emitter an active member at the head the proposal names (Q11: that head, no instant), or a founder
    # where the group counts its founders
    if not proposal_vouched(pr, P, past, obj): return "membership_proposal_unresolved"
    # (5): unspent: no widening in the past already seated its key by it
    if "spent_unread" not in MUT and any(
            (r is None or q["id"] != r["id"]) and q["kind"] == "offer" and q.get("conf") == "group"
            and q.get("obj") == obj and k in q.get("to", ()) and a["id"] in q["names"] for q in P):
        return "membership_acceptance_unresolved"
    # a public room: the joiner's acceptance counts only from an announced key (public_consent)
    if "joiner_door_unread" not in MUT and not public_consent(by, obj, a["signer"]):
        return UNANNOUNCED
    return None


def widening_enabled(P, past, acceptance, signer):
    """The door's question (rust `widening_enabled`): None, or the refusal token."""
    a = next((q for q in P if q["id"] == acceptance), None)
    return "membership_acceptance_unresolved" if a is None else admission(None, P, past, signer, a)


def proposal_state(S, pid, now):
    """Where invitation `pid` stands over the concluded state `S` (rust `proposal_state`), as (token, id): `waits` (the
    row not held, id its own), `not_a_proposal`, `invalid` (its stated end is no valid end: proposal_expiry_reason;
    terminal, nothing rests on it), `withdrawn`, `contested`, `declined`, `joined` (id the least widening),
    `accepted` (id the least admitting acceptance), `expired`, `pending`. Precedence in that order (waits and
    not_a_proposal first, then joined (final: its admission was checked over its own past), withdrawn, the replies,
    accepted, expired, pending). `now` is the caller's
    instant: expired is `now >= expires_at`, or no end stated. MUTATIONS expiry_beats_accept (time read before the
    acceptance and the join), decline_not_terminal (a decline read as no reply), joined_unread, withdraw_unread."""
    P = list(S.Cs)
    past = lambda a, b: a in S.anc.get(b, ())
    by = {q["id"]: q for q in P}
    pr = by.get(pid)
    if pr is None: return ("waits", pid)
    obj, to = pr.get("obj"), tuple(pr.get("to", ()))
    if pr["kind"] != "proposal" or obj is None or len(to) != 1: return ("not_a_proposal", None)
    k = to[0]
    if not proposal_vouched(pr, P, past, obj): return ("not_a_proposal", None)
    if proposal_expiry_reason(pr) is not None: return ("invalid", None)       # terminal; nothing rests on it
    accepted = bool(live_replies(P, past, k, pid, "accept"))
    declined = bool(live_replies(P, past, k, pid, "decline")) and "decline_not_terminal" not in MUT
    accs = [q for q in P if q["kind"] == "accept" and reply_by(P, past, q, k) and q.get("answers") == pid]   # the cited ones
    e = pr.get("expires_at")
    expired = e is None or now >= e
    if "expiry_beats_accept" in MUT and expired: return ("expired", None)
    pairs = Seats(S).contested
    cited = sorted(q["id"] for q in P if q["kind"] == "offer" and q.get("conf") == "group" and q.get("obj") == obj
                   and q.get("scope") in ("member", "agent") and k in q.get("to", ())
                   and any(a["id"] in q["names"] for a in accs) and not any(q["id"] in pr_ for pr_ in pairs))
    if cited and "joined_unread" not in MUT: return ("joined", cited[0])
    # a family's lone admission that landed and stands seats the person: joined, the landing its row (MUTATION lone_joined_unread)
    lone = sorted(L["id"] for L, q, _, _ in family_lone_landings(S, S.Cs) if q["id"] == pid) if "lone_joined_unread" not in MUT else []
    if lone: return ("joined", lone[0])
    if "withdraw_unread" not in MUT and taken_back(P, past, pr): return ("withdrawn", None)
    if accepted and declined: return ("contested", None)
    if declined: return ("declined", None)
    ok = sorted(a["id"] for a in live_replies(P, past, k, pid, "accept")
                if admission(None, P, past, k, a) in (None, "membership_acceptance_unresolved"))
    if ok: return ("accepted", ok[0])
    return ("expired", None) if expired else ("pending", None)


def proposer_named(r, by, k):
    """The signer of the proposal row (a `note`) that the acceptance of key k, named by admission r, names, when it is held:
    the proposer is that row's signer, not whichever key a store presents as r's own signer (G2: no rule reads the
    presented signer). None: the acceptance names no held proposal. MUTATION present_proposer_signer: not read."""
    for q in by.values():
        if q["kind"] == "accept" and q.get("of") is None and q["id"] in r["names"] and q["signer"] == k:
            for n in q["names"]:
                if n in by and by[n]["kind"] == "note": return by[n]["signer"]
    return None


def admission_stands(r, P, past, by):
    """The widening arm of the seat rule: each key of a counted admission of the member or agent seat over a community or
    family that is not active at its heads is seated only through an admitted acceptance (MUTATION admission_unread)."""
    if "admission_unread" in MUT: return True
    a = act_of(r, by)
    if a is None or a[0] != "admit" or a[1] not in ("member", "agent") or a[2] not in ("community", "family"): return True
    if is_merge(r) or r.get("landing") is not None or r.get("bundle") is not None: return True
    for k in r["to"]:
        if any(k in members_at(P, past, r["obj"], r.get("head", ()), sc) for sc in ("member", "agent")): continue
        if not any(q["kind"] == "accept" and admission(r, P, past, k, q) is None
                   for q in (by.get(n) for n in r["names"]) if q is not None):
            # a scenario read without its presentation (present): its consent stands as the rows present() gives it,
            # a proposal by the widening's own signer, vouched at the heads
            if PRESENT[-1] and not any(by.get(n, {}).get("answers") is not None for n in r["names"]) \
                    and k in tuple(r.get("cosigners", ())) + tuple(
                    q["signer"] for q in by.values() if q["kind"] == "accept" and q.get("of") is None
                    and q["id"] in r["names"]):
                em = proposer_named(r, by, k) if "present_proposer_signer" not in MUT else None
                if em is None:
                    em = next((x for x in (r["signer"],) + tuple(r.get("cosigners", ())) if x != k), r["signer"])
                if emitter_active(em, P, past, r["obj"], tuple(r.get("head") or ()) or (r["obj"],),
                                  counted_body(r, by) or "member"): continue
            return False
    return True


def contested_pairs(S, void=lambda m: False):
    """The contested pairs of widenings (CC 3.1.3.2 Admission (5); CC 2.7.7 rule 2): counted offers of the member or agent
    seat citing the same acceptance of a proposal for a key they both seat, neither in the other's past, with no DECIDING
    row: a counted change over the SAME group that has both in its own past and is itself neither void (`void`) nor
    contested (read to a fixed point). Each pair is (lesser id, greater id). Void for the walk; their conclusion is
    unchanged. MUTATIONS contested_unread; contested_decider_any_obj (a deciding row of another group decides);
    contested_decider_contested (a contested or void deciding row decides)."""
    ws = [r for r in S.Cs if r["kind"] == "offer" and r.get("conf") == "group" and r.get("scope") in ("member", "agent")
          and r.get("to")]
    cites = lambda r, k: {n for n in r["names"] if S.by.get(n, {}).get("kind") == "accept"
                          and S.by[n].get("answers") is not None and reply_by(S.Cs, lambda a, b: a in S.anc.get(b, ()), S.by[n], k)}
    sharing = []
    for i, a in enumerate(ws):
        for b in ws[i + 1:]:
            if a.get("obj") != b.get("obj") or a["id"] in S.anc[b["id"]] or b["id"] in S.anc[a["id"]]: continue
            if any(k in b["to"] and cites(a, k) & cites(b, k) for k in a["to"]): sharing.append((a, b))
    contested = frozenset()
    while True:
        def decided(a, b):
            return any(m["id"] not in (a["id"], b["id"]) and m.get("conf") == "group" and a["id"] in S.anc[m["id"]]
                       and b["id"] in S.anc[m["id"]]
                       and (m.get("obj") == a.get("obj") or "contested_decider_any_obj" in MUT)
                       and ("contested_decider_contested" in MUT or (not void(m) and m["id"] not in contested))
                       for m in S.Cs)
        pairs = frozenset(tuple(sorted((a["id"], b["id"]))) for a, b in sharing if not decided(a, b))
        now = frozenset(x for pr in pairs for x in pr)
        if now == contested: return pairs
        contested = now


def contested_spends(S):
    """The ids of the widenings that are contested (contested_pairs, no void rows read): void for the walk."""
    return frozenset(x for pr in contested_pairs(S) for x in pr)


def kinds_at_in(rows, rid, k):
    """kinds_at where only rows are at hand: the kinds key k's own words give it in the place row `rid` gives, the past read among `rows`."""
    by = {q["id"]: q for q in rows}
    if rid not in by: return frozenset()
    anc = CK.ancestors(by, rid)
    out = frozenset()
    for q in rows:
        if q["id"] == rid or q["id"] in anc or "kind_from_held" in MUT:
            w = word_of(q)
            if w is not None and w[0] == k: out |= w[1]
    return out


def owner_is_person(P, owner, gate=None, reader=None, at=None):
    """CC 3.2 "Who owns a key": the owner has a concluded `user` registration, SIGNED BY THE OWNER KEY ITSELF, in the past (`user` among its identity
    types: {user, accord_holder} counts, {accord_holder} alone does not) and is not itself steward-bound: no concluded
    owner offer of its own over itself naming another key as owner, not withdrawn. No band on record counts."""
    # `gate`: the rows the registration is read over, where the reader holds more than the row's past (owner_at_rows, T1
    # clarification 2026-12-04); only that a registration is HELD is read there, every end (the binding's withdrawal) stays in P
    G = P if gate is None else gate
    # the registration is the key's OWN record: its signer is the key (CC 3.2: the key's `identity_type` includes `user`)
    # (MUTATION owner_registration_any_signer: any key's registration over it)
    # (the shape is the registered offer over the key, or, for a person's own genesis record, the FOUNDING of their self
    # roster: an offer of conf self (Conf::Own) over its own row, `to` the key; one row one seat kind. MUTATION
    # owner_founding_unread: the founding shape is not read; owner_voice_founding_read: a voice's founding counts too)
    founds = lambda q: (q["kind"] == "offer" and q.get("conf") == "self" and q.get("obj") == q["id"]
                        and (q.get("scope") == "self" or "owner_voice_founding_read" in MUT) and KINDS.get(q.get("scope")) in SELF_KINDS
                        and owner in q["to"])
    reg = any(q["kind"] == "offer" and "user" in (q.get("identity") or ())
              and (q["signer"] == owner or "owner_registration_any_signer" in MUT)
              and ((q.get("scope") == "registered" and q.get("obj") == owner)
                   or (q["signer"] == owner and founds(q) and "owner_founding_unread" not in MUT))
              # (a `user` record that has the key's own machine word in its own past concludes nothing: KEY_KIND.md 5h.
              # MUTATION user_record_after_word_counts: it is a registration)
              and ("user_record_after_word_counts" in MUT or not kinds_at_in(G, q["id"], owner)) for q in G)
    # a withdrawal frees the binding only where admitted: its signer signed the binding or is a key it seats
    # (MUTATION owner_withdrawal_any: any row of the kind, whoever signed it)
    admitted = lambda q, w: "owner_withdrawal_any" in MUT or binding_voice(q, w, [w])
    bound = any(q["kind"] == "offer" and q.get("scope") == "owner" and q.get("obj") == owner and q["signer"] == owner
                and q["to"] and owner not in q["to"]
                and not any(w["kind"] == "withdraw" and w.get("target") == q["id"] and admitted(q, w) for w in P) for q in P)
    # the owner is a machine's at the binding where the binding has the owner's own word in its past (KEY_KIND.md 5g). `at`: the binding;
    # a caller with no binding at hand reads the rows it gives
    if "owner_agent_record_unread" not in MUT:
        have = {q["id"] for q in P}
        rows = tuple(P) + tuple(q for q in G if q["id"] not in have)
        if (kinds_at_in(rows, at, owner) if at is not None else kinds_in(rows, owner)): return False
    return reg and not bound


def owner_qualifies(P, owner, voice_holds=None, gate=None, at=None):
    """The owner of a binding qualifies (CC 3.2 "Who owns a key"): (a) a person (owner_is_person), or (b) in a private room,
    "the same, under room keys": a room key that holds a live `key` seat in a voice roster of the set read, is no
    agent's (registered_agents holds an agent voice's room key, G40) and whose seat has not ended (room_key_ended, G41,
    G42). TEXT (CC 3.2 under room keys) + the steward: room keys belong to members' devices, never to nodes
    (MUTATION owner_room_key_unread: (b) dropped; owner_agent_room_key: an agent's room key owns; owner_ended_room_key:
    owner_seat_ends_unread: an ended one owns)."""
    if owner_is_person(P, owner, gate, at=at): return True
    # a scenario read without its presentation: the owner is registered as a user unless it is an agent (present)
    # (the presentation's own notion, as seat.present has it: a key with a machine word anywhere among the rows is given no `user` record)
    if PRESENT[-1]:
        have = {q["id"] for q in P}
        if not kinds_in(tuple(P) + tuple(q for q in (gate or ()) if q["id"] not in have), owner): return True
    return owner_voice(P, owner, voice_holds) is not None


def owner_voice(P, owner, voice_holds=None):
    """The founding row of the voice (a roster of room keys) in which key `owner` holds a live seat, as a room key
    (CC 3.2 "the same, under room keys"), or None: the room key is no agent's (registered_agents, G40) and its seat has
    not ended (room_key_ended, G41, G42). The least row id of those that fit. The one reading of "a room key" that owner_qualifies and owner_class share."""
    if "owner_room_key_unread" in MUT: return None
    byp = {q["id"]: q for q in P}
    fits = []
    for g in P:
        if g["kind"] != "offer" or g.get("obj") != g["id"] or kind_of({g["id"]: g}, g["id"]) != "voice": continue
        # an agent's voice owns nothing: a voice whose first record is its first key's own word (KEY_KIND.md 5d). A word the first key signs
        # later changes nothing for the voice (MUTATION owner_agent_room_key: an agent's voice owns)
        if "owner_agent_room_key" not in MUT and is_agent_voice(byp, g["id"]): continue
        # the seat walk reads every end of the seat (a withdrawal, a removal, an eviction): G41, G42
        # voice_holds(room, scope, key): the caller's seat reading (default: the seat walk over P; the duty seat's build
        # passes its own live seats)
        held = voice_holds or (lambda room, sc, k: k in seats_of(P).holders(sc, room))
        if "owner_seat_ends_unread" in MUT:
            if owner in g["to"]: fits.append(g)
        elif held(g["id"], g["scope"], owner): fits.append(g)
        elif "owner_voice_first_key_only" in MUT: pass
        elif owner in g["to"]:
            # CC 3.2 under room keys: the voice is NAMED by its first room key, and ANY live key of the voice qualifies it, so
            # removing the first key leaves its nodes owned (an agent's voice owns nothing, above)
            cands = set(g["to"]) | {k for q in P if q["kind"] == "offer" and q.get("obj") == g["id"] for k in q["to"]}
            if any(held(g["id"], g["scope"], k) for k in cands): fits.append(g)
    if not fits: return None
    # the least row id among the voices that fit, whatever the order the rows arrived in (MUTATION owner_voice_first_row: the first met)
    return fits[0] if "owner_voice_first_row" in MUT else min(fits, key=lambda g: g["id"])


GENERAL = "general"        # the class of a binding by a person's key (CC 3.2: the owner outside rooms)
UNSTATED_ROOM = ("room", None)


def owner_class(P, k, gate=None):
    """The class of a binding whose owner is key `k` (OWNERS.md; agreed by the Constitution 2026-12-24: "A person's binding
    gives the owner outside rooms; in a room the owner is the room key bound there; two owners of one kind are none"): a
    room key, a live seat in a voice roster, is `("room", the room its voice's founding record states)`, an unstated room
    being one class of its own (two unstated voices are rivals); any other key is GENERAL. MUTATION owner_classes_together:
    every binding is GENERAL (the classes read together)."""
    if "owner_classes_together" in MUT: return GENERAL
    g = owner_voice(P, k)
    return GENERAL if g is None else ("room", g.get("room"))


def resigns(w):
    return w["kind"] == "withdraw" and w.get("target") is None and bool(w.get("resigns"))


def resigned_stays(w, by, past):
    """The offers a resignation ends: those giving its signer a member or agent seat over the group it names that it
    consented to by the resignation and that stand at the heads it names (a head, or in a head's past)."""
    if not resigns(w): return []
    # the seats of the keys its signer signs as (a person's resignation is its person's, from any live device)
    pp = lambda x, y: past(x["id"], y["id"])
    ks, machine = (frozenset((w["signer"],)), False) if "resign_by_key" in MUT else leavers(by, pp, w)
    both = "leaving_both_kinds" in MUT or "resign_by_key" in MUT      # MUTATION leaving_both_kinds: a leaving ends the seats of both kinds
    out = [o for o in by.values() if o["kind"] == "offer" and o.get("obj") == w.get("obj")
           and o.get("scope") in ("member", "agent") and any(k in o["to"] and (both or machine_place(by, past, o, k) == machine) for k in ks)
           and any(h == o["id"] or past(o["id"], h) for h in w.get("head", ()))
           and any(k in o["to"] and consented(by, o, k, lambda a, w=w: past(a["id"], w["id"]), pp) for k in ks)]
    # a person a family's lone landing seated is a member by the landing: it is the seat their resignation ends (CC 3.3.4;
    # MUTATION lone_resignation_unread: it ends nothing)
    if "lone_resignation_unread" not in MUT:
        out += [dict(L, scope="member", to=tuple(by[L["of"]]["to"]), obj=w.get("obj")) for L in by.values()
                if L["kind"] == "landing" and L.get("says") == "landed" and (by.get(L.get("of")) or {}).get("kind") == "proposal"
                and by[L["of"]].get("obj") == w.get("obj") and any(k in by[L["of"]].get("to", ()) for k in ks)
                and any(h == L["id"] or past(L["id"], h) for h in w.get("head", ()))]
    return out


def resignation_concludes(r, P, past, by):
    """A resignation concludes only where a stay of its signer stands at the head it names (never reaching back)."""
    room = r.get("obj")
    if room is None or not community(by, room) or not r.get("head") or r.get("scope") is not None: return False
    if newer_head_in_past(r["head"], None, P, past, room, signers(r)): return False
    # a stay of the party that leaves: one of its keys seated at the heads, in a place of the kind it leaves as (leavers)
    ks, machine = (frozenset((r["signer"],)), None) if "resign_by_key" in MUT else leavers(by, lambda x, y: past(x["id"], y["id"]), r)
    stands = False
    for sc in ("member", "agent"):
        m = members_at(P, past, room, r["head"], sc)
        if machine is not None and "leaving_both_kinds" not in MUT:
            pl = m if sc == "agent" else placed_at(P, past, room, r["head"], sc)
            m = pl if machine else m - pl
        stands = stands or bool(ks & m)
    return stands and bool(resigned_stays(r, by, past))


# ---- the scenarios' presentation: a widening and an owner binding carry the rows the rules now require --------------
NOT_PERSON = frozenset(("agent", "node"))     # a registration typed so is no person's: a scenario's presentation leaves it as written
PRESENT = [True]     # off in check_admission.py, whose cases state those rows (or their absence) themselves


def present(rows):
    """The rows a scenario written before CC 3.1.3.2 Admission and CC 3.2 "Who owns a key" means, with the rows those
    rules require: a counted widening of the member or agent seat whose joiner consented (cosigned it, named a standing
    acceptance, or accepted it) carries a proposal by the widening's own signer naming the joiner, the joiner's
    acceptance answering it, and cites that acceptance; an owner binding names a `user` registration of its owner. The
    scenarios keep their meaning (X is admitted; O owns N) and gain the rows. A widening with no consent, and a
    scenario that states its own proposal, are left as written. Idempotent."""
    if not PRESENT[-1]: return list(rows)
    rows = list(rows)
    by = {r["id"]: r for r in rows}
    have = {r["id"] for r in rows}
    out = []
    rewrite = {}      # a standing acceptance a widening names, made to answer the proposal given for it
    room = lambda r, x: dict(x, room=r["room"]) if r.get("room") is not None else x
    for r in rows:
        extra = []
        if r["kind"] == "offer" and r.get("conf") == "group" and r.get("scope") in ("member", "agent") \
                and r.get("obj") != r["id"] and not is_merge(r) and r.get("landing") is None and r.get("bundle") is None \
                and by.get(r.get("obj"), {}).get("obj") == r.get("obj"):
            names, touched = tuple(r["names"]), False
            for k in r["to"]:
                if any(by.get(n, {}).get("answers") is not None and by[n]["signer"] == k for n in r["names"]): continue
                std = [a for a in rows if a["kind"] == "accept" and a["signer"] == k and a.get("of") is None
                       and a["id"] in r["names"]]
                acc_of = [a for a in rows if a["kind"] == "accept" and a["signer"] == k and a.get("of") == r["id"]]
                if not (std or acc_of or k in (signers(r) if "present_cosigners_only" not in MUT else r.get("cosigners", ()))): continue
                emitter = proposer_named(r, by, k) if "present_proposer_signer" not in MUT else None
                if emitter is None:
                    emitter = next((x for x in (r["signer"],) + tuple(r.get("cosigners", ())) if x != k), r["signer"])
                head = tuple(r.get("head") or ()) or (r["obj"],)
                rest = tuple(n for n in r["names"] if n not in head)      # as read at the widening
                touched = True
                if std:
                    # the acceptance the widening names answers the proposal: two widenings naming it spend it once
                    pid = "pp~" + std[0]["id"]
                    if pid not in have:
                        extra.append(room(r, proposal(pid, emitter, k, r["obj"], head, PROPOSAL_MAX_SECONDS, role=r.get("role"),
                                                      asserted_at=0, names=tuple(n for n in rest if n != std[0]["id"]
                                                                   and std[0]["id"] not in CK.ancestors(by, n)))))
                        have.add(pid)
                    rewrite[std[0]["id"]] = pid
                    continue
                pid, aid = "pp~%s~%s" % (r["id"], k), "pa~%s~%s" % (r["id"], k)
                if pid not in have:
                    extra.append(room(r, proposal(pid, emitter, k, r["obj"], head, PROPOSAL_MAX_SECONDS, role=r.get("role"),
                                                  asserted_at=0, names=rest)))
                    extra.append(room(r, dict(accept(aid, k, None, (pid,), scope=r["scope"], obj=r["obj"]),
                                              answers=pid)))
                    have.update((pid, aid))
                names += (aid,)
            if touched:
                r = dict(r, names=names)
                if r.get("asserted_at") is None: r["asserted_at"] = 1
        if r["kind"] == "offer" and r.get("scope") == "owner" and r.get("conf") == "self":
            names = tuple(r["names"])
            for o in ((r["author"],) if r.get("author") is not None else r["to"]):
                reg = next((q for q in rows if q["kind"] == "offer" and q.get("scope") == "registered"
                            and q.get("obj") == o and q["id"] not in (r["id"],)), None)
                if reg is not None and "user" in (reg.get("identity") or ()) and reg["id"] in names: continue
                if kinds_in(rows, o): continue                                         # a machine's key is given no `user` record (CC 8.3.4)
                # the owner's own genesis record founds its self roster: that offer is its user registration (named)
                if any(q["kind"] == "offer" and q.get("conf") == "self" and q.get("obj") == q["id"] and q["signer"] == o
                       and KINDS.get(q.get("scope")) in SELF_KINDS and o in q["to"] and q["id"] in names for q in rows):
                    continue
                rid = "ru~" + o
                if reg is None:
                    if rid not in have:
                        extra.append(offer(rid, o, o, "registered", o, "self", identity=("user",)))
                        have.add(rid)
                    names += (rid,)
                else:
                    rid = reg["id"]
                    if rid in names: continue
                    names += (rid,)
            if names != tuple(r["names"]): r = dict(r, names=names)
        out.extend(extra)
        out.append(r)
    out = [dict(q, answers=rewrite[q["id"]], names=tuple(q["names"]) + (rewrite[q["id"]],))
           if q["id"] in rewrite and q.get("answers") is None else q for q in out]
    # a registration row of an owner gains `user` (an existing key record is the owner's registration)
    owners = {o for r in out if r["kind"] == "offer" and r.get("scope") == "owner"
              for o in ((r["author"],) if r.get("author") is not None else r["to"])}
    # (a record that states `node` or `agent` is left as written: a set that holds `user` beside either is malformed, CC 2.4.1.1)
    return [dict(q, identity=tuple(q.get("identity") or ()) + ("user",))
            if q["kind"] == "offer" and q.get("scope") == "registered" and q.get("obj") in owners
            and "user" not in (q.get("identity") or ()) and not (set(q.get("identity") or ()) & NOT_PERSON)
            and not kinds_in(out, q["obj"]) else q
            for q in out]


def merged_rows(rows):
    """MUTATION one_head_merges_rows (the retired rewrite): the records of one key merged into ONE row before admission, the
    others dropped and every reference to them rewritten, so only one concludes and the other has no id to cite."""
    if "one_head_merges_rows" not in MUT: return rows
    rows = list(rows)
    hm = head_map([g for g in rows if is_self_founding(g)])
    if not hm: return rows
    return [dict(r, **{kk: _reread(v, hm) for kk, v in r.items() if kk not in _NOT_REFS}) for r in rows if hm.get(r["id"], r["id"]) == r["id"]]


_kept = CK.kept
CK.kept = lambda offered, wf=CK.WELL_FORMED: _kept(merged_rows(present(offered)), wf)
_arrive = CK.arrive
CK.arrive = lambda order, rule, root=None, wf=CK.WELL_FORMED, wait=True: _arrive(merged_rows(present(order)), rule, root, wf, wait)


# ---- the seat law's table cells, from the Constitution's tables -----------------------------------------------------
class LawRefusal(Exception):
    """The tables do not give the law: `reasons`, (table, row, cell, why) for every cell that stops it, why one of
    unknown (a word the law does not read), duplicate (a second row for one act, scope and kind), no_row (a policy the
    acts table names that the policy table has not), disagrees (two cells of a row disagree)."""
    def __init__(self, reasons):
        self.reasons = list(reasons)
        super().__init__("; ".join(map(str, self.reasons)))


ACT_WORDS = ("admit", "remove", "duty_confer", "duty_withdraw", "seat_confer", "seat_withdraw", "recall", "lift",
             "moderation_fallback", "election_seating", "poll", "record_change", "halt_confirm", "resume",
             "standing_act", "finding", "replace", "change", "dissolve", "keeps",
             # policy pin 8ec76cce (the crate's words on the policy-acts branch)
             "accept", "purge", "quarantine", "slash", "takedown")
SCOPE_WORDS = ("member", "agent", "founder", "node", "duty", "detect", "moderate", "key", "act", "content", "record",
               "halt", "irreversible", "custodian", "any", "trust_edge", "license", "selection")
KIND_WORDS = ("community", "infrastructure", "family", "self", "accord", "affiliation", "body", "custody", "voice")
CHOICE_WORDS = ("fixed", "row")
# the counts CC states for a family whose enact cell is not its seat count
#   duty_confer, duty_withdraw   CC 4.5.4 (iv): over the duty holders (the other duty holders), read by duty_count
#   moderation_overturn          CC 4.5.13, the members' check as a counted row: read by lift_count
#   moderator_recall             CC 4.5.13: "more than two thirds of the standing roster ... The floor is two voices":
#                                enact_rule's fraction, strictly more, with floor_rule's voices
STATED_COUNTS = {"duty_confer": ("duty", 0, 0), "duty_withdraw": ("duty", 0, 0), "moderation_overturn": POLICY["moderation_overturn"]}
# a row whose counted voice or counted_at is unstated is HELD SHUT (no count) unless the Constitution has ruled how it
# counts: affiliation_member_action (one officer and one eligible outside key, the countersigned path) and
# cosigned_act (the body's deciding seats under its declared protocol, as persons). custodian_replace is held shut
VOICES_RULED = ("affiliation_member_action", "cosigned_act")


def held_shut(policy):
    """The families the seat law holds shut, each with the unstated cell that holds it: (policy, family, cell,
    unstated)."""
    out = []
    for f in policy["families"]:
        if f["family"] in VOICES_RULED: continue
        for cell in ("voice", "counted_at"):
            if f["counted"][cell]["value"] == "unstated":
                out.append(("policy", f["family"], "counted." + cell, "unstated"))
    return out
# accord_halt (the ruling of 2026-11-28): the act bound to it is halt_confirm, counted by its cancel cell (`more than 1/2
# confirms`, strict_majority), not its enact (`1/N fires`)


def acts_rows(path):
    """The acts table (governance_policy_acts.tsv) as rows of its own columns, unchanged."""
    out, head = [], None
    for line in open(path, encoding="utf-8"):
        if line.startswith("#") or not line.strip(): continue
        cells = line.rstrip("\n").split("\t")
        if head is None:
            head = cells
            continue
        out.append(dict(zip(head, cells)))
    return out


def law_from_tables(acts, policy):
    """The table cells of the seat law: `policy` (the count each policy row and each protocol names), `acts` (the
    act-to-policy binding) and `removal_floor`, from the acts table's rows (acts_rows) and the governance policy table
    (its families and protocols), unchanged. The rest of the law (duties, holds, confers, ends, final scopes, roster
    seats, depth, kinds) is the text's and no table's. Raises LawRefusal naming every cell that stops it.

    A family held shut (held_shut: a counted voice or counted_at unstated, and no ruling) is no count. A family's count
    is otherwise its enact_rule, as policy_table reads it: a fraction of 1/2 a strict majority (CC 3.3.6.4),
    another at least the fraction; strict_majority; one_of_n one; protocol the room's declared protocol; ranked_irv
    the ranked tally; any other not a count. STATED_COUNTS and moderator_recall are the text's (cited there). A
    protocol `P:{kind}` is its rule: strict_majority, all (unanimous), voices:{m} (the record's m), weight:{rubric},
    role_at:founder:1 (one)."""
    why = []
    no = lambda *r: why.append(r)
    pol = {}
    fams = {f["family"]: f for f in policy["families"]}
    shut = {r[1] for r in held_shut(policy)}
    for fam, f in fams.items():
        e = f["enact_rule"]
        k = e["kind"]
        if fam in shut:
            pol[fam] = ("not_a_count", 0, 0)                 # held shut: no count until the table states its voice
        elif fam in STATED_COUNTS:
            pol[fam] = STATED_COUNTS[fam]
        elif fam == "accord_halt":
            if f["cancel_rule"]["kind"] != "strict_majority": no("policy", fam, "cancel_rule", "disagrees")
            else: pol[fam] = ("strict", 1, 2)
        elif fam == "moderator_recall":
            fl = f["floor_rule"]
            if k != "fraction" or fl["kind"] != "voices": no("policy", fam, "floor_rule", "disagrees")
            else: pol[fam] = ("recall", e["num"], e["den"], fl["count"])
        elif k == "fraction":
            # strictly more than the fraction (CC 4.5.13, the table's decider); n/n is the whole set
            pol[fam] = ("atleast", e["num"], e["den"]) if e["num"] >= e["den"] else ("strict", e["num"], e["den"])
        elif k == "strict_majority": pol[fam] = ("strict", 1, 2)
        elif k == "one_of_n": pol[fam] = ("one", 1, 1)
        elif k == "protocol": pol[fam] = ("protocol", 0, 0)
        elif k == "ranked_irv": pol[fam] = ("ranked", 0, 0)
        else: pol[fam] = ("not_a_count", 0, 0)
    for p in policy["protocols"]["kinds"]:
        name, rule = "P:" + p["kind"].split(":")[0], p["rule"]
        got = {"strict_majority": ("strict", 1, 2), "all": ("unanimous", 0, 0), "role_at:founder:1": ("one", 1, 1)}.get(rule)
        if got is None and rule.startswith("voices:"): got = ("declared", 0, 0)
        if got is None and rule.startswith("weight:"): got = ("weighted", 0, 0)
        if got is None: no("protocols", p["kind"], "rule", "unknown")
        else: pol[name] = got
    out, seen = [], set()
    for a in acts:
        key = (a["act"], a["scope"], a["community_kind"])
        for cell, words in (("act", ACT_WORDS), ("scope", SCOPE_WORDS), ("community_kind", KIND_WORDS), ("choice", CHOICE_WORDS)):
            if a[cell] not in words: no("acts", "|".join(key), cell, "unknown")
        if key in seen: no("acts", "|".join(key), "act", "duplicate")
        seen.add(key)
        pols = tuple(a["policy"].split("|"))
        for p in pols:
            for q in p.split("&"):
                if q not in fams: no("acts", "|".join(key), "policy", "no_row")
        out.append((a["act"], a["scope"], a["community_kind"], pols, a["choice"]))
    rf = fams.get("community_remove", {}).get("floor_rule", {})
    if rf.get("kind") != "voices": no("policy", "community_remove", "floor_rule", "unknown")
    if why: raise LawRefusal(why)
    return {"policy": pol, "acts": tuple(out), "removal_floor": rf["count"]}


# ---- the kind of a concluded roster change (kernel 0.5.2, item E; seat::roster_change) ---------------------------
CHANGE_KINDS = ("offer", "accept", "withdraw", "unseat", "landing")


def roster_scopes(by, obj, is_key=False):
    """The seats a room's roster is: a community's members, agents and nodes (Seats.roster); a self roster's or a
    voice's roster's own scope (its founding row's); over a key object, `key` (G5: an identity's occurrences)."""
    if is_key: return ("key",)
    if kind_of(by, obj) in SELF_KINDS: return (by[obj]["scope"],)
    return ("member", AGENT, NODE)


def roster_keys(Q, obj, is_key=False):
    obj = Q.hm.get(obj, obj)            # any first record of a key names its one list (head_map): asked by another record, it is the head's
    out = frozenset()
    for s in roster_scopes(Q.S.by, obj, is_key):
        out |= Q.holders(s, obj)
    return out


def list_answer(S, x):
    """An answer to a counted change of a self roster or a voice's roster: the row that can complete its count."""
    q = S.by.get(x.get("of")) if x["kind"] == "answer" else None
    return q is not None and self_roster_change(q)


def roster_change(Q, obj, rid, is_key=False):
    """What concluded row `rid` changed on obj's roster, in reading Q (Seats, for a reader or for none): None where the
    row is not held or did not conclude; else (kind, admitted, removed) with kind one of admission, removal,
    resignation, both (a row that seats and unseats: a roster version stating its roster), other.

    Derived from the readings the seat lane already makes, never a second rule: the roster over the concluded rows in
    the row's own past against the roster over those rows and the row (each read as members_at reads a past: no
    reader, every removal taken as made), both without the rows this reading holds void (Q.stale: behind the reader's
    line, built on a void act, re-counted away on growth, undecided) or out of force and contested (Q.dropped). So the
    change is made by the row whose arrival completes it: the acceptance completing a two-consent seat, the widening
    naming a standing acceptance, a lone-path window's landing. A key the row unseats is reported only where this
    reading holds no live seat of it on the roster whose offer is the row or in its past: a removal this reading does
    not take (contested, out of force, void) is not reported. A resignation is a withdrawal whose only unseated key is
    its own signer (MUTATION change_resignation_unread: every unseat a removal); a conferrer's withdrawal of its offer
    that seats another is a removal. (MUTATION change_full_unread: neither the void rows nor the live seats of this
    reading are read.)"""
    S = Q.S
    # any first record of a key names its one list (head_map): asked by a record that is not the head, the answer is the head's (0.16.4: it
    # was asked of a list that the reading no longer has under that id, and every change of it read as none)
    if "change_head_unread" not in MUT: obj = Q.hm.get(obj, obj)
    # of a key's several first records, the first in row order is the one that founded the list, and it is read as the head; a later one
    # changes nothing, whichever has the lesser id (MUTATION change_later_record_admits: each is read as itself, the reading before 0.16.4:
    # the record with the lesser id admitted the first key, also after its removal)
    if rid in Q.hm and "change_later_record_admits" not in MUT:
        S0 = Q.S0
        if not S0.C.get(rid): return None
        first = next(r["id"] for r in S0.rows if Q.hm.get(r["id"]) == Q.hm[rid] and S0.C.get(r["id"]))
        if rid != first: return ("other", frozenset(), frozenset())
        rid = Q.hm[rid]
    if rid not in S.by or not S.C.get(rid): return None
    x = S.by[rid]
    if x["kind"] not in CHANGE_KINDS and not (list_answer(S, x) and "change_answer_unread" not in MUT):
        return ("other", frozenset(), frozenset())
    full = "change_full_unread" not in MUT
    out = lambda q: full and (q["id"] in Q.stale or q["id"] in Q.dropped)
    if out(x): return ("other", frozenset(), frozenset())
    undone = dead_landings(S, S.Cs, Q.stale) if full and "change_undone_landing" not in MUT else frozenset()
    if rid in undone: return ("other", frozenset(), frozenset())
    if full and x["kind"] == "answer" and x["of"] in Q.stale: return ("other", frozenset(), frozenset())    # its count is not met here
    # a request that is open at this reading is no change, but the landing or the answer that carries it is one: the request is
    # in what that row is read over (MUTATION change_open_request_void: it is left out, so its landing changes nothing)
    void = out
    if "change_open_request_void" not in MUT:
        void = lambda q: out(q) and q["id"] not in Q.open_requests
    before = [q for q in S.Cs if q["id"] in S.anc[rid] and not void(q)]

    def read(rows):
        st = CK.State(list(rows), {q["id"]: True for q in rows})
        return roster_keys(Seats(st, roster=False, drop=frozenset()), obj, is_key)
    b, a = read(before), read(before + [x])
    added, gone = a - b, b - a
    scopes = roster_scopes(S.by, obj, is_key)

    def still(k):
        return full and any(r["k"] == k and r["obj"] == obj and any(Q._has(r, s) for s in scopes)
                            and (r["offer"] == rid or r["offer"] in S.anc[rid]) for r in Q.recs)
    gone = frozenset(k for k in gone if not still(k))
    if not added and not gone: return ("other", frozenset(), frozenset())
    if added and gone: return ("both", added, gone)
    if added: return ("admission", added, frozenset())
    if x["kind"] == "withdraw" and gone == {x["signer"]} and "change_resignation_unread" not in MUT:
        return ("resignation", frozenset(), gone)
    return ("removal", frozenset(), gone)


def roster_changes(Q, obj, is_key=False):
    """Every concluded row of Q that changes obj's roster, with its change, in row order."""
    out = []
    for q in Q.S0.Cs:                       # (the rows as held: a first record that is not its list's head is asked by its own id)
        ch = roster_change(Q, obj, q["id"], is_key)
        if ch is not None and ch[0] != "other": out.append((q["id"], ch))
    return out


def roster_removals(Q, obj, is_key=False):
    """The concluded rows of Q whose change unseats a key of obj's roster (a removal, a resignation, or both), in row
    order: the removals a writer's mint must have in its past (epoch.mint_covers). A resignation is among them (CC 5.1:
    "Once a member leaves, subsequent content is sealed under a key that member cannot derive"; CC 4.4.3.22)."""
    return [i for i, ch in roster_changes(Q, obj, is_key) if ch[0] in ("removal", "resignation", "both")]


def room_removals(Q, obj):
    """The rows that took a key off room obj's roster or off a member's list, in row order: obj's own roster removals, and those of
    the self or voice rosters of each key on obj's roster in Q (lists_of): "A device revoked from a member who stays is a removal
    for this purpose" (CC 4.4.3.22). A member since removed has its room removal among the first. (MUTATION
    device_removals_unread: the room's own roster only.) WHAT CHANGED, not whether a writer owes a new key: that is read from who got
    the key (epoch.seal_entitled). A key can go off a list with no row that is a removal (approvals beside each other, an addition
    undone, its own revocation), and a row by a key that is off the list may be one more removal of it, for ever."""
    out = set(roster_removals(Q, obj))
    if "device_removals_unread" not in MUT:
        for g in lists_of(Q, roster_keys(Q, obj)):
            if g != Q.hm.get(obj, obj): out |= set(roster_removals(Q, g))
    return [q["id"] for q in Q.S0.Cs if q["id"] in out]


def lists_of(Q, members):
    """The self and voice rosters of the keys `members`: each roster one of them founded, is on, or was ever put on. A member
    whose first key is off its own list keeps its seat in the room under that key, so the list is not found by the keys live on
    it (MUTATION lists_by_live_key: it is looked for so)."""
    S = Q.S
    if "lists_by_live_key" in MUT:
        P = list(S.Cs)
        return sorted({g for k in members for g in rosters_of(P, k)})
    lists = {g["id"]: g for g in S.Cs if g["kind"] == "offer" and g.get("obj") == g["id"] and kind_of(S.by, g["id"]) in SELF_KINDS}
    out = set()
    for q in S.Cs:
        if q.get("obj") in lists and set(q.get("to") or ()) & members and q["kind"] in ("offer", "open"): out.add(q["obj"])
    return sorted(out)


# the table data/lock_table.tsv (CC 4.5.13, one row a family) reads each class of LOCK_TABLE as (family, label): the one value
LOCK_FAMILY = {
    "ballot": ("ballot:moderator", None), "decline": ("ballot:moderator_decline", None),
    "acceptance": ("ballot:moderator_acceptance", None), "window_row": ("window:{state}", "the ballot window and a candidate's grace"),
    "fallback_window": ("window:{state}", "the members' fallback on a report"),
    "check_window": ("window:{state}", "the members' check on a holder's act"), "seat_end_window": ("window:{state}", "the end a seat's row states"), "other_window": ("window:{state}", "any other window of the room"),
    "resignation": ("membership:{stage}", "resignation"), "own_withdrawal": ("membership:{stage}", "withdrawal of one's own row"),
    "admit": ("membership:{stage}", "proposal"), "admit_proposal": ("membership:{stage}", "proposal"), "admit_acceptance": ("membership:{stage}", "acceptance of an admission"),
    "report_vote": ("ballot:moderation_action", None), "keeps": ("membership:{stage}", "keeps"), "duty_confer": ("duty_seat:end", None), "duty_end": ("duty_seat:end", None),
}
