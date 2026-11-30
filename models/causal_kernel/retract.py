"""
retract.py: ONE "retracted" answer for an authored row of any family (CC 2.4.1.1, the serving cut), so the store
keeps no rule over rows. A reference: over a target row T and the `withdraws` / `recants` rows that name it, is T
retracted, and so served to no reader (its bytes and words dropped as its family's `descends_on_withdrawal` says)?
The answer is Yes (by the least such withdrawal, with what descends), No (a stable reason), or Undecided (the row
to fetch).

This answers SERVING only. Whether an act stands, a seat is held, a grant is in force or a ballot counts is each
lane's own answer (content, consent, conferral, seat, window, standing): a withdrawal that ends a standing is
read there, by ancestry. A row this answer gives as retracted is served to no reader, the row's former audience
included; what the signer and a named party may keep at `self` scope (CC 2.4.1.1, "What the signer keeps", "What
a named party keeps") is the store's, and that copy is served to no one either.

Sources (the Constitution at the kernel's pin, tag v1.0-rc23-pre2 = 13e13bf; the item-A lane found the files
below identical between the pin and the working tree):
    CC 2.4.1.1 (constitution/part_2_the_grammar.md:356-399): the table of rules 0 to 4, "Any one named party is
        enough", the kept list, the affiliation sentence, "An act under a declared class", "A trace", "Never
        withdrawn", "Only the signer recants".
    CC 3.2 (constitution/part_3_the_namespace.md:1150): "A rule-2 or rule-4 `withdraws` against a live
        owner-binding concludes nothing unless it carries a `wa_adjudication_ref`".
    CC 3.3.6.4 (constitution/part_3_the_namespace.md:2132): "A held row and a landing are never withdrawn".
    formal/standing/Standing.lean `mayWithdraw` and its theorems; formal/withdraws_admission/WithdrawsAdmission.tla
        (the controller configuration, the one that closes).
    The pinned family table data/family_model.json (sha256 ac2716ae...): `subject_may_withdraw`,
        `accountability_record`, `descends_on_withdrawal`, `authorship` per family.
    The maintainer's statement of item B and the Constitution's rulings for 0.5.2 (relayed 2026-11-29): standing
        to retract is the signer's or a named party's, each BY PERSON (any live key of that party; an evicted key
        does not retract); the one subject barred is an affiliation (a keyed agent retracts); a retraction is read
        whenever signed, whether or not it counts or is kept, and a removal of the retracting party's key cuts it;
        only admitted rows are given; rules 3 and 4 are admitted by the caller; a counted row is in scope and is
        retracted only by a counted `withdraws`.

THE FAMILY'S CELLS (`standing_of`, from the table and the text; the crate's `retract::FAMILIES`):
    withdrawn      false for a family the text says is never withdrawn (CC 2.4.1.1 "Never withdrawn": a key
                   revocation, an entity revocation, an occurrence revocation, a key grant, a receipt; CC 3.3.6.4: a
                   window's held row and landing). No table cell says it: `subject_may_withdraw` is false for them,
                   but false there also covers the kept list and counted rows. The list is text-stated (NEVER).
                   "A cosignature already sent" is no family: it is one voice of a counted row, which no lone
                   withdrawal reaches (rule 0 below).
    subject_may    the table's `subject_may_withdraw` for a row one party authors: the cell, or the map's `*` arm
                   (every other arm of every map is false and is a counted arm of `authorship`; checked here).
    signer_only    the table's `accountability_record`: only the signer's own key's party withdraws it, under
                   rule 1; no delegate (CC 2.4.1.1 "A trace": "Only the key that signed a trace withdraws it under
                   rule 1. Its owner does not").
    adjudicated    a rule-2 or rule-4 withdrawal needs a quorum finding (CC 3.2, the recovery gate): the ownership
                   family, the owner-binding made observable. Text-stated (ADJUDICATED).
    descends       the table's `descends_on_withdrawal`: bytes_and_words | row | nothing.

THE TARGET (the caller's facts, each read from the row or answered by another lane):
    signer         T's signing key (`attesting_key_id`).
    subjects       T's `subject_key_ids`: keys, and canonical hashes (a party with no key, rule 3).
    counted        T is a counted row (several statements over one payload, author null, CC 2.6.1.9; the
                   family's `authorship` arm is counted). A row with a second signer (`second_signers`) that one
                   party authors is NOT counted here (an open question, NOTES).
    authority      T is an act of a body under a class its record declares with legal_weight true (CC 2.4.1.1,
                   "An act under a declared class"): True, False, or "?<id>" where the record that decides it is
                   not held ("the withdrawal waits").

A WITHDRAWAL (a `withdraws` or `recants` row naming T, admitted):
    signer         its signing key; for a counted one, the count (not read).
    recants        it is a `recants` (says T was false).
    count          "lone" (one signer), "met" (counted, and it concludes under T's family's protocol at the head it
                   names: the seat lane's Concluded), "short" (counted, and it does not), or "?<id>" (the count
                   cannot be told without that row).
    acting         ("own",) the signer acts for itself (rules 1, 2); ("proxy", H) rule 3 for the canonical-hash
                   party H T names, its chain admitted by the caller; ("delegate", K) rule 4 for K, the delegation
                   admitted by the caller (an owner withdrawing for its agent is one).
    stands         the signer's key stands at the withdrawal: True, False (a removal of the key cuts it: evicted,
                   revoked), or "?<id>". The key view's answer, or the content lane's cut, never authored here.
    adjudicated    it carries a `wa_adjudication_ref` naming a held quorum finding against T (CC 3.2).
    with_target    it is placed where T is: in T's room for a row of a room; True for a row of no room.

THE READINGS (the caller's, the same predicates as content::Named): same_person(a, b), two keys of one party;
not_affiliation(k), the key is no affiliation's (an agent's key passes).

THE RULE for one withdrawal w over T, in the order its reasons decide (each reason is a stable string):
    never_withdrawn     T's family is never withdrawn: nothing reaches it, its producer included.
    other_room          w is placed in another room than T's: each room is judged by its own rows (the content
                        lane's rule 10, conferral_content.py; no CC sentence places a withdrawal: OPEN).
    counted_needs_count T is counted and w is not a counted withdrawal that concludes (rule 0: "Rules 1 to 4 do
                        not reach T: a quorum's act is undone only by a quorum"). A count that concludes retracts T.
    recants_counted     T is counted and w is a counted `recants` that concludes: the sources do not say whether a
                        quorum recants (OPEN; not read).
    count_on_authored   T is one party's and w is counted: rules 1 to 4 name single keys, and rule 0 reaches only
                        a counted T. (A reading: OPEN where a count ends an authored standing; that is the lane's.)
    the producer path   w acts for (own: its signer; delegate: K) a key of T's signer's party (rule 1 by person;
                        rule 4 for a delegate). "The producer always may": no kept list, no affiliation test.
        recants_not_signer  a delegate recants: only T's signer recants.
        signer_only         a delegate withdraws a row its family keeps as its signer's accountability record.
    recants_not_signer  w recants and is not on the producer path: "Only the signer recants".
    the named path      w acts for (own: its signer; proxy: H; delegate: K) a party T names: some key in subjects
                        is that key or another key of its party (by person; a hash only literally, rule 3).
        not_named           no key in subjects is w's party: no rule admits it.
        affiliation         every subject that is w's party is an affiliation's: "An affiliation withdraws no
                            statement about itself, whatever the statement".
        kept_list           T's family is on the kept list (subject_may false): contest only.
        authority_act       T is an act under a declared class (contest only); "?<id>": Undecided.
        needs_adjudication  T's family needs a finding for rules 2 and 4, and w carries none.
    key_cut             the path admits w, and w's signer's key does not stand at it; "?<id>": Undecided.
    Yes                 the path admits w and its key stands.

Over all withdrawals ("Any one named party is enough": none waits for another): Yes by the least withdrawal that
gives Yes; else Undecided with the least row to fetch; else No with the reason of the least withdrawal; with
none, No `unwithdrawn`. A withdrawal of a withdrawal restores nothing: the caller gives only the rows that name T,
and no rule reads what names them. No instant, seat or head is read, and of the room only whether w is in T's: a
retraction is read whenever it is signed, and a party that left the room still retracts.

MUTATIONS (planted breaks, switched on by check_retract.py): see MUT and PLANTS there.

NOTES: what the sources do not settle (each read here as the conservative "not retracted", and not ruled):
    N1 never withdrawn is not a table cell. `subject_may_withdraw` is false for those families but also for the
       kept list and counted rows, and `verbs` is no guide (`self:delegates_to` has no `withdraw` verb and is
       withdrawn; `revocation:*` has one and is never withdrawn, by the text and text_conflicts C429). The list
       is the text's (NEVER). `delivery_ack:*` is a receipt of delivery, not of an act, and is read as
       withdrawable: OPEN.
    N2 a row with a second signer (`second_signers`: an owner-binding, `self:delegates_to` own, `trust:confers`)
       that one party authors is read as authored, not as rule 0's cosigned row, though rule 0 says "`T` carries
       `additional_scrubs[]`". The table's legend reads counted by the authorship arm, and the conferral and
       consent lanes end such a row by one signer. OPEN.
    N3 a counted `recants` (recants_counted) and a counted withdrawal of an authored row (count_on_authored): not
       read. OPEN.
    N4 `formal/standing/Standing.lean` `mayWithdraw` reads `k == r.producer ||` first, so its producer withdraws a
       cosigned row alone; the text's rule 0 ("Rules 1 to 4 do not reach `T`") and the maintainer's statement do
       not. The text is followed (plant producer_on_counted is the Lean reading).
    N5 the trace's "Only the key that signed" is read by person, per the rulings (rule 1 by person); its point is
       that the owner does not. A delegate of the signer is refused (signer_only). OPEN whether a second key of
       an agent signs as the agent.
    N6 other_room is the content lane's rule 10, adopted so the two agree; no CC sentence places a withdrawal.
    N7 a duty-holder's record is read by family (the kept list's families); Standing.lean's `statement` is a
       per-row fact. A row of a peer family that is a duty-holder's record by being filed is not told apart.
    N8 `retirement:decided`'s `decided_by` (CC 7.5.5) is not read: the family is held shut.
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TABLE = os.path.join(ROOT, "data", "family_model.json")
TABLE_SHA256 = "ac2716ae1de3b4e2e36c5f04000ea41fdcac90f53c4918b5ea25ec7a7ff3101f"

# CC 2.4.1.1 "Never withdrawn" (part_2_the_grammar.md:389) and CC 3.3.6.4 (part_3_the_namespace.md:2132)
NEVER = {
    "key:revocation": "CC 2.4.1.1: A `key:revocation:v1` row is withdrawn by nobody",
    "revocation:{entity_type}:{reason}": "CC 2.4.1.1: An entity revocation ... never withdrawn either",
    "identity:occurrence_revocation": "CC 2.4.1.1: an occurrence revocation ... never withdrawn either",
    "key_grant:{axis}": "CC 2.4.1.1: a key grant ... never withdrawn either",
    "act:ack": "CC 2.4.1.1: a receipt ... never withdrawn either",
    "window:{state}": "CC 3.3.6.4: A held row and a landing are never withdrawn",
}
# CC 3.2, the recovery gate (part_3_the_namespace.md:1150)
ADJUDICATED = {
    "ownership:{relation}:{target_kind}:{version}":
        "CC 3.2: A rule-2 or rule-4 `withdraws` against a live owner-binding concludes nothing unless it carries a "
        "`wa_adjudication_ref`",
}
DESCENDS = ("bytes_and_words", "row", "nothing")
REASONS = ("unwithdrawn", "never_withdrawn", "other_room", "counted_needs_count", "recants_counted", "count_on_authored",
           "recants_not_signer", "signer_only", "not_named", "affiliation", "kept_list", "authority_act",
           "needs_adjudication", "key_cut")

MUT = set()


def _v(c):
    return c.get("value") if isinstance(c, dict) and "value" in c else c


def load(path=TABLE):
    with open(path, "rb") as f:
        raw = f.read()
    return raw, json.loads(raw)


def standing_of(row):
    """The cells of one family row of the table: {withdrawn, subject_may, signer_only, adjudicated, descends}."""
    fam = row["family"]
    smw = _v(row["subject_may_withdraw"])
    if isinstance(smw, dict):
        # every arm but `*` is false and is a counted arm of the authorship cell: a counted row is rule 0's
        auth = _v(row["authorship"])
        counted_arms = {a.split("=>")[0].strip() for a in auth.split(";") if "=>" in a and "counted" in a.split("=>")[1]}
        assert set(smw) - {"*"} == counted_arms, (fam, smw, auth)
        assert all(v is False for k, v in smw.items() if k != "*"), (fam, smw)
        assert isinstance(smw["*"], bool), (fam, smw)
        smw = smw["*"]
    assert isinstance(smw, bool), (fam, smw)
    acc = _v(row["accountability_record"])
    assert isinstance(acc, bool), (fam, acc)
    des = _v(row["descends_on_withdrawal"])
    assert des in DESCENDS, (fam, des)
    cells = {"withdrawn": fam not in NEVER, "subject_may": smw, "signer_only": acc,
             "adjudicated": fam in ADJUDICATED, "descends": des}
    if fam in NEVER:
        assert smw is False, (fam, "a family never withdrawn is withdrawn by no subject either")
    return cells


_TABLES = {}


def table(path=TABLE):
    """{family pattern: cells} over every family of the pinned table, with the file's sha256."""
    if path not in _TABLES:
        _TABLES[path] = _table(path)
    return _TABLES[path]


def _table(path):
    import hashlib
    raw, d = load(path)
    out = {r["family"]: standing_of(r) for r in d["rows"]}
    for f in list(NEVER) + list(ADJUDICATED):
        assert f in out, ("a text-stated family the table does not hold", f)
    return hashlib.sha256(raw).hexdigest(), out


def _undecided(x):
    return isinstance(x, str) and x.startswith("?")


def one(t, w, rd):
    """("yes", None) | ("no", reason) | ("undecided", id): the rule for one withdrawal w over target t."""
    fam = t["family"]
    same = lambda a, b: a == b or rd["same_person"](a, b)
    if not fam["withdrawn"] and "never_withdrawn_unread" not in MUT:
        return ("no", "never_withdrawn")
    if not w["with_target"] and "other_room_read" not in MUT:
        return ("no", "other_room")
    count = w["count"]
    if t["counted"]:
        if count == "met" or (count == "lone" and "counted_by_lone" in MUT):
            if w["recants"] and "counted_recants_read" not in MUT:
                return ("no", "recants_counted")
            return _stands(w) if count == "lone" else ("yes", None)
        if _undecided(count):
            return ("undecided", count[1:])
        if not ("producer_on_counted" in MUT and count == "lone" and same(w["signer"], t["signer"])):
            return ("no", "counted_needs_count")
    elif count != "lone" and "count_on_authored_read" not in MUT:
        return ("no", "count_on_authored")
    acting = w["acting"]
    principal = w["signer"] if acting[0] == "own" else acting[1]
    # the producer path: rule 1 by person, rule 4 for a delegate of it
    if acting[0] in ("own", "delegate") and (same(principal, t["signer"]) if "producer_by_key" not in MUT
                                             else principal == t["signer"]):
        if acting[0] == "delegate":
            if w["recants"]:
                return ("no", "recants_not_signer")
            if fam["signer_only"] and "delegate_trace" not in MUT:
                return ("no", "signer_only")
        return _stands(w)
    if w["recants"] and "recants_by_named" not in MUT:
        return ("no", "recants_not_signer")
    # the named path: rules 2 (own), 3 (proxy: a hash, literally), 4 (delegate)
    if acting[0] == "proxy" or "by_key" in MUT:
        mine = [s for s in t["subjects"] if s == principal]
    else:
        mine = [s for s in t["subjects"] if same(s, principal)]
    if not mine:
        return ("no", "not_named")
    if not any(rd["not_affiliation"](s) for s in mine) and "affiliation_read" not in MUT:
        return ("no", "affiliation")
    if not fam["subject_may"] and not ("kept_list_unread" in MUT or (acting[0] == "proxy" and "proxy_kept" in MUT)):
        return ("no", "kept_list")
    a = t["authority"]
    if a is True and "authority_unread" not in MUT:
        return ("no", "authority_act")
    if _undecided(a) and "authority_unread" not in MUT:
        return ("undecided", a[1:])
    if fam["adjudicated"] and not w["adjudicated"] and "adjudication_unread" not in MUT:
        return ("no", "needs_adjudication")
    return _stands(w)


def _stands(w):
    s = w["stands"]
    if s is True or "cut_read" in MUT:
        return ("yes", None)
    if _undecided(s):
        return ("yes", None) if "undecided_as_yes" in MUT else ("undecided", s[1:])
    return ("no", "key_cut")


def retracted(t, ws, rd):
    """The answer for target t over the withdrawals ws naming it: {"yes": {"by", "descends"}} | {"no": reason} |
    {"undecided": id}."""
    if not ws:
        return {"no": "unwithdrawn"}
    got = sorted(((w["id"], one(t, w, rd)) for w in ws), key=lambda x: x[0])
    if "first_only" in MUT:
        got = got[:1]
    yes = [i for i, (k, _) in got if k == "yes"]
    if yes:
        return {"yes": {"by": yes[0], "descends": t["family"]["descends"]}}
    und = sorted(x for _, (k, x) in got if k == "undecided")
    if und:
        return {"undecided": und[0]}
    return {"no": got[0][1][1]}
