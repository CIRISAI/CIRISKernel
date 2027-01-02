"""
audience.py: where a row is placed and who it is for, family by family (CC 3.4.5.1, CC 5.2), from the family
model's placement cells (data/family_placement.json, derived from the Constitution's manifests/family_model.json by
tools/family_placement.py). A reference: for a row, the placement it takes, and its audience as KEYS; or the
refusal; or Undecided, naming the family, where the family's cell is not table data. Mapping keys to nodes (the
claimed nodes of a key, CC 5.2's "nodes") is the store's.

The rules.
1. FAMILY. A row's family is matched against the family patterns of the table: a segment `{name}` matches one
   segment, a final `*` one or more. The pattern with the most literal segments that matches decides (an exact
   name beats `accord:*`). Two patterns that tie on a name decide nothing: refused, `family_ambiguous`
   (tools/family_placement.py refuses to write a table with a tie, and the pinned one has none). A family no
   pattern matches is refused: `family_unknown`.
2. PLACEMENT. A row states its cohort scope; the placement is a function of it (the table's `scopes`): self ->
   self_collective; family -> targeted_family; community, affiliations -> targeted_room; species, biosphere,
   federation -> commons; and `addressed`, a row for the keys it names. A family on the default takes any of the
   first four, chosen by the emitter for each row (CC 3.4.5.1: "Scope is per-row; a family is not scope-pinned").
   A family the CC table pins takes only the placements its cell names: any other is refused,
   `placement_not_allowed`. A family whose cell is not table data (a code, prose or gap source) answers
   Undecided naming the family: no default is taken for it.
3. AUDIENCE, as keys: who may be SERVED the row. Served is not readable: a room row's content is sealed under the
   room's epoch keys, and the tier gives a joiner the current epoch's key only (CC 4.4.3.16); key wraps are the
   wrap set's (Seats.roster), not this. Every audience holds the row's signer and the keys the row names (CC 5.2,
   reach: "A row that names a node ... is always served to that node"):
       self_collective   the signer's own keys (the person's)
       targeted_family,  the room's roster as it stands (Seats.roster over the rows held: the current members, the
                         ruling of CC 5.2: a member removed later is owed nothing further), and the keys the row
       targeted_room     names. history_on_join changes no audience: a later joiner is served the older room rows,
                         sealed by keys it lacks; `full` acts only on a kept stream, through its producer's own
                         key grants within the catch-up bound (CC 5.1), the caller's (history_of reads the word;
                         an unknown word is absent and falls through, and the door refuses it). A row there may
                         name only keys within its audience (CC 5.2: "A row placed at family, community or
                         affiliations may name only keys within its audience"), read against the members AT THE
                         ROW'S OWN HEAD, so its placement never changes with a later removal or admission: one
                         naming a key that was off the roster there is refused, `named_outside_audience`, and stays
                         refused after that key joins. The check reads the parties a row names, never its
                         producer: its signer, in every audience already, is not held to it (CC 2.1: a targeted
                         row "names its own producer in attested_key_id and the party it is about in
                         subject_key_ids"; ruled 2026-11-30), so a producer need not be a member at the row's
                         head (a room key's own record, CC 3.1.3.2). The keys a seat offer or unseat over the
                         room seats or removes (seats_of: derived from the row, its `to` where its `obj` is its room) are always
                         within its audience, ahead of that rule. A targeted row names its room, or it is refused,
                         `no_room`
       commons           everyone
       addressed         the keys it names, and its signer
4. COPY (CC 5.2: "a joiner holds the rows its own admission names, and a reply carries the row it answers to a
   later joiner"; a row waits for what it names, CC 2.7.3). Carriage is of rows (`carried`, the one place it is
   stated; the Constitution's proposal c): a room row is carried by a concluded room row of the same room, to that
   row's audience on the room's current roster; nothing reaches a key off the roster (an offered key that never
   accepted gets the offer alone, a removed key its removal alone); a self or addressed row is carried only by a
   concluded row of its own signer or that signer's person; the carrier's signer is already in the row's audience;
   a key grant is never carried (CC 3.3.2): it is served per its placement, which is the content's scope, so it is
   purged, taken down and replicated with the content, and only the key it names can open it; in a room the
   members see that a grant exists and to which key, never the key. The least fixed point, which only grows. A
   row refused or undecided carries nothing and receives nothing. The consequence: a joiner may hold the room's
   whole named reply chain, as ciphertext it cannot read.

5. KEY ROWS (0.5.3; CC 3.1.3: "A key record is placed at federation scope, and a room key's record is placed in its
   room"; "A revocation is placed where the record of the key it revokes is placed"). A key record states no
   `cohort_scope` (its payload table has none); its payload carries `room` iff the key is a room key (CC 2.6.1.4's
   table: "Its presence makes the record a room key's"). So the SELECTOR is the presence of `room`, never a scope
   word: a row of a key family (KEY_FAMILIES) whose caller presents `key_room` is placed by it and its `scope` is not
   read: ("room", r) is a targeted_room placement over r, read as every targeted row is (the roster; named_within at
   its own head, which a record naming only its own key, its producer, does not reach); ("absent",) is the commons; on a revocation the caller presents the same of the record of the key
   it revokes (key_room_of_records: the narrower wins; two rooms are ("two_rooms",), refused `follows_ambiguous`), or
   ("not_held",) where no record of it is held: refused `follows_not_held` (the row waits for it, as
   a follows row waits for the row it follows; `place` has no needs-row answer but this refusal). A row that presents
   no `key_room` (None, the default) is placed by its scope, exactly as before 0.5.3; `key_room` on any other family
   is not read.

6. A GENESIS BUNDLE AND WHAT IT CITES (0.5.3; CC 5.4.6: "The holders' key records and the roster version that seats
   them are public rows of this set", the set a stranger carries; the accord's roster version is its bundle, CC 3.2:
   "Its head is the bundle in force"). A bundle (`ceg-genesis-bundle/2`) is a signed object, not a row: it has no
   family and no cell, and its answer is the commons (bundle()). A row any held genesis bundle of the lineage cites,
   the one in force or a superseded one (ruled 2026-11-30: a verifier follows `prev` back to the first bundle and needs
   each predecessor and the records it cites; its
   `refs.also.cites`: each holder's and each seat's key record, each named transparency service's, each seat's
   binding, CC 2.6.1.4's bundle table) is marked by its caller (`bundle_cited`, False by default) and placed at the
   commons ahead of its family's cell, its scope and its key_room; a family no pattern matches is still refused.
   Which bundles are held and of the lineage is the trust root's reading, the caller's: this lane does not read it.
7. AN IDENTITY OCCURRENCE FOLLOWS ITS BINDINGS (0.5.4; CC 5.4.6, rc23 part_5:1115: "An identity occurrence is placed at
   the cohorts its owner's bindings are placed at ... That is `self`, each group the owner re-signed the binding at,
   ... and `federation` where the owner announced the node"; "A seat in a room places no device there"; ruled
   2026-11-30). place_occurrence(owner, ...): a SET of cohorts, `place` unchanged. `owner` is the caller's: UNOWNED
   (the node is KNOWN to have no owner: the commons), or the live owner-binding ROWS it holds (by the seat lane's one
   owner reading; for a node's own occurrence, the bindings of that node key; for a person's own occurrence, the
   bindings of every node that person owns). Each binding is placed by `place`, so by the scope it STATES (an owner
   binding has no addressed placement: one held only from a contact envelope is not passed). A binding refused or
   undecided contributes nothing and is reported in `left_out` (what to fetch or why), never widening or blocking the
   answer; an empty set is "no placement known", served to no one, never the commons. A seat in a room places no
   device there: only bindings place, and the copy rule does not carry an occurrence (`audiences` is unchanged; the
   caller serves the set). A binding at `self` is the OWNER's self (ruled 2026-11-30): the binding's author's person's
   keys and every node that person's keys own (owner_self), the node keys from the caller (`nodes`, seat.nodes_of).
8. A ROW THAT STATES NO PLACEMENT (0.6.11; CC 2.6.1.11, "What a bundle carries and names"; root_placement.py,
   RootPlacement.tla). A row whose `scope` is None is read by RP.placement_of over its `genesis` (what the reader holds
   of the bundles that name it: "valid", "held" or "absent"; absent is "absent"): an accord invocation or lifecycle row at
   federation FIRST, never waiting and never refused; a key record or seat binding at federation where a bundle Valid under
   the reader's anchor names it, else ("wait", "genesis_bundle"), no end and no refusal; any other family refused,
   `edition2_payload_invalid` with detail `cohort_scope` (CC 2.6.1.11). A row that states a scope is placed by it as before, whatever its value: a placement value is no
   door refusal.

Rows: `id`, `family`, `scope` (a cohort scope word, or "addressed"; None where the row states none, rule 8), `genesis` (rule 8), `room` (the room or family a targeted row is
in; None elsewhere), `key_room` (on a key row, as rule 5; absent elsewhere), `bundle_cited` (rule 6; absent is False), `signer`, `named` (the keys it names: attested, subjects, for_key_id), `recipient` (the one key a row stating `self` is addressed to: its `for_key_id`, else its `sub`; absent where it names none or more than one, rule 9), `kind`, `obj`, `to` (on
a seat offer or unseat), `names` (the rows it names), `concluded` (bool), `history_on_join`. `roster(room)` and
`person` (a Persons) are the caller's: the room's roster as Seats.roster reads it, and the persons as the seat
model's one persons function reads them (persons_over: seat.rep_of and seat.person_keys).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import root_placement as RP  # noqa: E402
ROOT = os.path.dirname(os.path.dirname(HERE))
TABLE = json.load(open(os.path.join(ROOT, "data", "family_placement.json"), encoding="utf-8"))
PLACEMENTS = tuple(TABLE["placements"])
SCOPE_PLACEMENT = {}
for _s in TABLE["scopes"]:
    for _c in _s["cohort_scope"]:
        SCOPE_PLACEMENT[_c] = _s["placement"]
SCOPE_PLACEMENT["addressed"] = "addressed"
FAMILIES = {f["family"]: f for f in TABLE["families"]}
SEAT_FAMILIES = frozenset(f["family"] for f in TABLE["families"] if f.get("seat"))
FOLLOWS = {f["family"]: f["follows"] for f in TABLE["families"] if f.get("follows")}
# the reference by which a row of a follows family names the row it follows (the ruling G34): the role its family
# already uses for that row, where one exists (a custody report's evidence_refs, the content's address; a stream
# head's sub, the stream it heads), else refs.also.cites (a duty cites the permission it attaches to). An owner binding
# (the ownership family) follows nothing (the Constitution's ruling for 0.5.1). The caller resolves a reference to the
# row id
FOLLOWS_REF = {"custody:{kind}": "evidence", "stream:head": "stream", "duty:{kind}": "cites",
               # a viewer's view consent (CC 4.5.13, pre12) is "placed where the item is placed" and names the item
               # under refs.also.cites: exactly one cited row that is no permission (the item; any content family)
               "view_consent:{class}": "cites"}
# for a `cites` reference, the family a cited row must be of: `cites` is the general role and a row may cite other
# things; the followed row is the one cited row of the right family
CITED_AS = {f["family"]: f["cited_as"] for f in TABLE["families"] if f.get("cited_as")}
CITES_CLASS = {"duty:{kind}": "permission", "view_consent:{class}": None}   # None: a row of no cited class (the item)
def is_owner_binding(x):
    """An owner binding (CC 3.2), by seat.owner_binding, the one recogniser: its family alone (the ownership family,
    the Constitution's ruling for 0.5.1). It is placed by its own scope and follows nothing. MUTATION
    binding_by_purpose: the 0.5.0 test (a self:delegates_to row carrying delegation_purpose owner_binding)."""
    import seat as ST
    if "binding_by_purpose" in MUT:
        return family_of(x["family"]) == "self:delegates_to" and x.get("purpose") == "owner_binding"
    return ST.owner_binding(x["family"])


def cited_as(x):
    """What a cited row is, for a follows row's cites: a permission (by its family), or None."""
    return CITED_AS.get(family_of(x["family"]))


def followed_of(r, by=None):
    """The row a row of a follows family follows, by its family's reference (FOLLOWS_REF): (id or None, why). Under
    `cites`, the cited rows of the right family (CITES_CLASS: an owner binding, a permission), read from the held
    rows `by`: exactly one is the followed row; none names none, several of that family are ambiguous, and cited
    rows of other families are not read. MUTATIONS follows_any_ref: any of the references; cites_any_family."""
    role = FOLLOWS_REF.get(family_of(r["family"]))
    by = by or {}
    if "follows_any_ref" in MUT:
        for k in ("evidence", "stream"):
            if r.get(k):
                return r[k], None
        c = r.get("cites") or []
        return (c[0], None) if c else (None, "follows_not_named")
    if role == "cites":
        want = CITES_CLASS.get(family_of(r["family"]))
        c = [x for x in r.get("cites") or ()
             if "cites_any_family" in MUT or (x in by and cited_as(by[x]) == want)]
        if len(c) > 1:
            return None, "follows_ambiguous"
        return (c[0], None) if c else (None, "follows_not_named")
    return (r.get(role), None) if r.get(role) else (None, "follows_not_named")
# the key families, placed by the presence of the record's `room` where the caller presents it (rule 5)
KEY_FAMILIES = ("key:record", "key:revocation")


def key_room(row, fam=None):
    """A key row's `key_room` as rule 5 reads it: ("room", r), ("absent",) or ("not_held",); None where the caller
    presents none or the row is of no key family (`fam`, the resolved family, else resolved here). MUTATIONS
    key_room_unread: never read (the row placed by its scope word); key_room_any_family: read on any family."""
    if "key_room_unread" in MUT:
        return None
    fam = family_of(row["family"]) if fam is None else fam
    if fam not in KEY_FAMILIES and "key_room_any_family" not in MUT:
        return None
    kr = row.get("key_room")
    if kr is None and "key_room_default_absent" in MUT:     # MUTATION: a row presenting none read as no room
        kr = ("absent",)
    return tuple(kr) if kr is not None else None


def bundle():
    """Where a genesis bundle is placed (rule 6): the commons, served to anyone. MUTATION bundle_kept: at no one's
    audience (an empty set of keys)."""
    return ("placed", "commons", frozenset() if "bundle_kept" in MUT else EVERYONE)


def key_room_of_records(rooms):
    """The store's reading behind a revocation's key_room (ruled 2026-11-30): `rooms`, the `room` of each held record
    of the revoked key (None for one that carries none). None held: ("not_held",). The NARROWER placement wins: where
    any record carries a room, ("room", that room); two different rooms: ("two_rooms",), refused `follows_ambiguous`
    (a room key MUST NOT be used in a second room); none: ("absent",). MUTATIONS key_records_widest: a record with no
    room wins; key_records_first_room: the first room named wins over a second."""
    if not rooms:
        return ("not_held",)
    named = []
    for r in rooms:
        if r is not None and r not in named:
            named.append(r)
    if "key_records_widest" in MUT and None in rooms:
        return ("absent",)
    if len(named) > 1 and "key_records_first_room" not in MUT:
        return ("two_rooms",)
    return ("room", named[0]) if named else ("absent",)


def placed_room(row, fam=None):
    """The room a targeted row is placed in: a key row's own room where its caller presents `key_room` (rule 5), else
    its `room`. MUTATION key_room_from_row: a room key's record read by the row's `room`."""
    kr = key_room(row, fam)
    if kr is None or "key_room_from_row" in MUT:
        return row.get("room")
    return kr[1] if kr[0] == "room" else None


DUTY_SEAT_FAMILIES = frozenset(f["family"] for f in TABLE["families"] if f.get("seat") == "duty")
KEY_GRANT = "key_grant:{axis}"            # the key grant family's pattern, read as the resolved family
EVERYONE = "everyone"
# a refusal that carries a detail: the member at fault (CC 2.6.1.11: a row stating no placement is refused
# `edition2_payload_invalid`, detail `cohort_scope`)
PAYLOAD_DETAIL = {"edition2_payload_invalid": "cohort_scope"}
TARGETED = ("targeted_family", "targeted_room")
MUT = set()            # planted breaks, switched on by check_audience.py


def _match(pattern, name):
    """The number of literal segments by which `pattern` matches `name`, or None."""
    p, n = pattern.split(":"), name.split(":")
    if p[-1] == "*":
        if len(n) < len(p):
            return None
        p, n = p[:-1], n[:len(p) - 1]
    elif len(p) != len(n):
        return None
    lit = 0
    for a, b in zip(p, n):
        if a.startswith("{") and a.endswith("}"):
            continue
        if a != b:
            return None
        lit += 1
    return lit


AMBIGUOUS = "ambiguous"
HISTORY = ("full", "from_join")


def family_of(name, families=None):
    """The pattern that decides a family name: the most literal segments among those that match; AMBIGUOUS where
    two patterns tie (refused, `family_ambiguous`); None where none matches. MUTATIONS match_first: the first
    matching pattern in table order; tie_first: the first of a tie."""
    fams = FAMILIES if families is None else families
    hits = [(_match(p, name), p) for p in fams]
    hits = [(k, p) for k, p in hits if k is not None]
    if not hits:
        return None
    if "match_first" in MUT:
        return hits[0][1]
    best = max(k for k, _ in hits)
    top = [p for k, p in hits if k == best]
    return top[0] if len(top) == 1 or "tie_first" in MUT else AMBIGUOUS


# the caller's view of the room: `history(room)`, the history_on_join the room's record states (None where it states
# none; read by history_of for a kept stream, never for an audience); `at_head(room, row)`, the members of the room
# at the row's own head (seat.members_at). `joined` and `past` are no longer read (history changes no audience). A
# targeted row naming a key needs it: there is no fallback to the current roster, which would make placement change
# with a later removal
NO_JOINS = {"joined": lambda room, k: None, "history": lambda room: None, "past": lambda a, b: False,
            "at_head": lambda room, row: None}


def _word(v):
    """A history_on_join word, or None: an unknown word is read as absent (the door refuses it). MUTATION
    word_read: an unknown word is read as stated."""
    return v if v in HISTORY or (v is not None and "word_read" in MUT) else None


def history_of(row, joins):
    """The row's history_on_join (CC 2.1: set per stream by its producer, an envelope member), else the one its
    room's record states, else the default `from_join` (signed_object.cddl). An unknown word is absent and falls
    through. It changes no audience here: who is served is the roster as it stands. It is what a caller reads for
    a KEPT STREAM, where `full` lets the producer's own key grants reach a late joiner within the catch-up bound
    (CC 5.1; the caller's). MUTATION history_unread: always full."""
    if "history_unread" in MUT:
        return "full"
    return _word(row.get("history_on_join")) or _word(joins["history"](row.get("room"))) or "from_join"


def seats_of(row):
    """The keys a seat offer or unseat over the row's own room seats or removes, or a membership proposal over it
    invites (its `to`; a proposal seats nobody, it names its invitee within the audience), derived from the row:
    no caller states them. Only a row of a ROOM SEAT FAMILY (one whose seats a room's body confers: group:roster,
    membership, the moderator's acceptance) seats anyone: a chat row cannot use `to` to pass named_within, and a
    person-level row (identity:occurrence, self:delegates_to) never seats keys into a room's audience. Empty on
    every other row. MUTATIONS seats_any_obj: a seat row over another object too; seats_any_family: a row of any
    family; seats_person_level: the person-level families too; proposal_not_named: a proposal names no one."""
    if row.get("kind") not in ("offer", "unseat", "proposal") or (
            row.get("kind") == "proposal" and "proposal_not_named" in MUT):
        return frozenset()
    fam = family_of(row["family"])
    person_level = ("identity:occurrence", "identity:occurrence_revocation", "self:delegates_to")
    if fam not in SEAT_FAMILIES and "seats_any_family" not in MUT and not (
            "seats_person_level" in MUT and fam in person_level):
        return frozenset()
    if row.get("obj") != row.get("room") and "seats_any_obj" not in MUT:
        return frozenset()
    return frozenset(row.get("to", ()))


class Persons:
    """A person reading for the audience, read through the seat model's ONE persons function (key-person): `voice(k)`,
    the person key k counts as (seat.rep_of; None for a key of two persons, an agent's key, a key that revoked itself,
    a key evicted from its roster), and `keys(p)`, that person's live keys (seat.person_keys). No separate notion of a
    person is kept here."""

    def __init__(self, voice, keys):
        self.voice, self.keys = voice, keys

    def same(self, k, of):
        """k is a key of the person `of` counts as (both have one)."""
        p = self.voice(of)
        if "no_person_is_anyone" in MUT:                       # MUTATION: a key of no person counts as any person
            return p is not None and self.voice(k) in (p, None)
        return p is not None and self.voice(k) == p


def contains(a, b, person):
    """Whether audience `a` contains audience `b` (CC 3.1.3.3): everyone who receives `b` receives `a`.
    EVERYONE contains any audience; no set of keys contains EVERYONE; an empty audience is contained by any. Otherwise every key
    of `b` is reached by `a`: it is in `a`, or a key of its PERSON is (`person.voice`, `person.keys`: the keys seated on that
    person's self roster; a pseudonym's key and an agent's or node's key have no person of the reader's here and reach only as
    themselves, CC 5.4.6). MUTATIONS contains_reversed (b contains a), contains_person_unread (a key reaches only as itself),
    contains_everyone_in_keys (a set of keys contains EVERYONE), contains_empty_not (an empty audience is not contained)."""
    if "contains_reversed" in MUT:
        a, b = b, a
    if a == EVERYONE:
        return True
    if b == EVERYONE:
        return "contains_everyone_in_keys" in MUT
    if not b:
        return "contains_empty_not" not in MUT

    def reach(x):
        if x in a:
            return True
        if "contains_person_unread" in MUT:
            return False
        p = person.voice(x)
        return p is not None and any(y in a for y in person.keys(p))
    return all(reach(x) for x in b)


def persons_over(S, reader=None):
    """The Persons a concluded seat-model set S gives: seat.rep_of over its rows, seat.person_keys over it. `reader`: the key of the reader whose acknowledgements read the lists
    (seat.reading_as); None: the lists as the rows alone give them."""
    import seat as ST
    P = list(S.Cs)

    def voice(k):
        with ST.reading_as(S, None if "reader_audience_unread" in MUT else reader):
            return ST.rep_of(P, k)
    return Persons(voice, lambda p: ST.person_keys(S, p, reader=None if "reader_audience_unread" in MUT else reader))


# The leaves of a family the text alone places outside a group (the table's cell has no per-leaf arm). CC 3.1.2.1, at
# rc24 3395017a: "Of the `membership` family, only a grant's acceptance and its decline are placed outside a group."
# The cell of `membership:{stage}` allows the commons for the family; every other stage at the commons is refused.
OUTSIDE_GROUP = {"membership:{stage}": ("acceptance", "decline")}


def leaf_refused(fam, name, placement):
    """Whether a row of family pattern `fam`, named `name`, placed at `placement`, is refused by the text's leaf rule
    (OUTSIDE_GROUP): at the commons, a stage the text does not place outside a group (MUTATION leaf_unread: every
    stage the cell allows is placed; leaf_any_placement: the rule read at every placement, not the commons alone)."""
    if "leaf_unread" in MUT or fam not in OUTSIDE_GROUP: return False
    if placement != "commons" and "leaf_any_placement" not in MUT: return False
    segs = name.split(":")
    at = fam.split(":").index("{stage}")
    return at >= len(segs) or segs[at] not in OUTSIDE_GROUP[fam]


def place(row, roster, person, joins=NO_JOINS, families=None, may_name=frozenset()):
    """("placed", placement, audience) | ("refused", token) | ("undecided", family pattern) for one row, before
    the copy rule. An audience is a frozenset of keys or EVERYONE. `joins` is the caller's view of the room
    (NO_JOINS). `families` is the table (the pinned FAMILIES; a synthetic one keeps the Undecided path tested).
    `may_name`: keys the row may name beyond the members at its own head: what the row it withdraws names (`withdrawn_names`, #181)."""
    table = FAMILIES if families is None else families
    fam = family_of(row["family"], table)
    if fam is None:
        return ("refused", "family_unknown")
    if fam == AMBIGUOUS:
        return ("refused", "family_ambiguous")
    cell = table[fam]
    # rule 6: a row a held bundle of the lineage cites is served to anyone, ahead of its cell. MUTATIONS
    # bundle_cite_unread; bundle_cite_after_cell: read after the cell (a cell without the commons refuses it)
    cited = row.get("bundle_cited") and "bundle_cite_unread" not in MUT
    if cited and "bundle_cite_after_cell" not in MUT:
        return ("placed", "commons", EVERYONE)
    kr = key_room(row, fam)
    if kr is not None:
        # rule 5: the presence of the record's `room` selects; the scope word is not read
        if kr[0] == "not_held" and "key_unheld_commons" not in MUT:
            return ("refused", "follows_not_held")
        if kr[0] == "two_rooms":
            return ("refused", "follows_ambiguous")
        placement = "targeted_room" if kr[0] == "room" else "commons"
    elif row.get("scope") is None:
        # rule 8: a row that states no `cohort_scope`: placed by RP.placement_of (an accord row at federation; a key
        # record or seat binding at federation where a Valid bundle names it, else waiting; any other family refused)
        reading = RP.placement_of(row["family"], None, row.get("genesis", "absent"))
        if reading[0] == "wait":
            return ("wait", "genesis_bundle")
        if reading[0] == "invalid":
            return ("refused", "edition2_payload_invalid")   # detail PAYLOAD_DETAIL: `cohort_scope`
        placement = SCOPE_PLACEMENT.get(reading[1])
    else:
        placement = SCOPE_PLACEMENT.get(row["scope"])
    if placement is None:
        return ("refused", "scope_unknown")
    if cell["undecided"] is not None:
        if "undecided_defaulted" not in MUT:
            return ("undecided", fam)
        allowed = list(PLACEMENTS[:4])                 # MUTATION: a silent default
    else:
        allowed = cell["allowed"] if "pinned_unread" not in MUT else list(PLACEMENTS[:4])
    # rule 9 (CC 5.1, CC 6.1.9; the Constitution's ruling of 2026-12-02): "There is no `addressed` value of `cohort_scope`,
    # so an addressed row is, on the wire, a row that states `self` and names one recipient." A row stating `self` whose
    # family allows `addressed` and not `self_collective`, and that presents its one `recipient`, is placed addressed:
    # its audience is the signer's self and the recipient. MUTATIONS addressed_self_refused: refused as before;
    # recipient_unread: the recipient is not in the audience; any_family_addressed: any family places it addressed
    as_self = False
    if placement == "self_collective" and row.get("scope") == "self" and row.get("recipient") is not None \
            and "addressed_self_refused" not in MUT:
        if "any_family_addressed" in MUT or ("self_collective" not in allowed and "addressed" in allowed):
            placement, as_self = "addressed", True
    if placement not in allowed and not (as_self and "any_family_addressed" in MUT):
        return ("refused", "placement_not_allowed")
    if leaf_refused(fam, row["family"], placement):
        return ("refused", "placement_not_allowed")
    if cited:
        return ("placed", "commons", EVERYONE)
    named = frozenset(row.get("named", ()))
    me = frozenset({row["signer"]})
    if placement == "commons":
        return ("placed", placement, EVERYONE)
    if placement == "self_collective":
        # AN AGENT'S ROW is placed in the self of the owner whose binding is in the row's own past (AGENT_KEYS.md part 3, derived 2027-01-02, CIRISConstitution#338): the
        # owner's keys and its person's, never a later owner's; and once that binding has ended the agent's key is no longer among those the row is for. The row states
        # `agent_owner` (owner, ended) where the seat lane gives one (seat.agent_owner_at_row); with none, as before. MUTATIONS agent_owner_unread (the fact is not read),
        # agent_end_unread (the agent's key stays in the audience after the end), agent_owner_person_unread (the owner's person is not read)
        ao = row.get("agent_owner")
        if ao is not None and "agent_owner_unread" not in MUT:
            po = person.voice(ao[0])
            owner = {ao[0]} | (frozenset(person.keys(po)) if po is not None and "agent_owner_person_unread" not in MUT else frozenset())
            return ("placed", placement, frozenset(owner) | named | (me if not ao[1] or "agent_end_unread" in MUT else frozenset()))
        p = person.voice(row["signer"])
        return ("placed", placement, me | (frozenset(person.keys(p)) if p is not None else frozenset()) | named)
    if placement == "addressed" and as_self:
        p = person.voice(row["signer"])
        to = frozenset() if "recipient_unread" in MUT else frozenset({row["recipient"]})
        return ("placed", placement, me | (frozenset(person.keys(p)) if p is not None else frozenset()) | to)
    if placement == "addressed":
        return ("placed", placement, me | named)
    room = placed_room(row, fam)
    if room is None:
        return ("refused", "no_room")
    # WHO IS OWED: the current roster (Seats.roster over the rows held), CC 5.2 as ruled: a row is owed to the
    # roster as it stands when the node replicates; a member removed since is owed nothing further
    members = frozenset(roster(room))
    # history_on_join does not change who is SERVED: a later joiner is served the older room rows, sealed by keys it
    # lacks (served is not readable; the tier gives the current epoch's key only, CC 4.4.3.16). `full` acts only on
    # a kept stream, through its producer's own key grants: the caller's (history_of)
    owed = members
    # WHAT IT MAY NAME: the members at the row's own head (named_within, CC 5.2), so a row's placement never
    # changes with a later removal or admission. MUTATION named_within_current: read against the current roster
    at = joins["at_head"](room, row["id"])
    # the check reads the parties a row names, never its producer (CC 2.1: a targeted row "names its own producer in
    # attested_key_id and the party it is about in subject_key_ids"; the ruling of 2026-11-30): the signer is in
    # every audience already, and a producer need not be a member at the row's head (a room key's own record).
    # The producer is outside the check whether it is written as the signing key or as that key's person (ruled
    # 2026-11-30): the person the signer counts as (person.voice, the seat model's one persons function) is not read.
    # MUTATIONS producer_checked: the producer (key and person) held to named_within; producer_person_checked: its
    # person held to it
    producer = me
    p = person.voice(row["signer"])
    if p is not None and "producer_person_checked" not in MUT:
        producer = producer | {p}
    if "producer_checked" in MUT:
        producer = frozenset()
    parties = named - producer
    # an IN-ROOM OWNER BINDING owns a node's (or an agent's) room key, which is no member of the room (CC 3.1.3.2, "A node's
    # room key is neither a voice nor a member"; CC 3.2 "The owner of a room key": the owner signs it under its room key
    # and the key owned cosigns): the key it owns is within its audience, and only that key. MUTATIONS owned_unread (the
    # owned key is held to named_within), owned_any_row (any row naming an owned key), owned_all_named (every key a
    # binding names)
    if "owned_unread" not in MUT and row.get("owned_key") is not None and (
            is_owner_binding(row) or "owned_any_row" in MUT):
        parties = parties - {row["owned_key"]}
    if "owned_all_named" in MUT and is_owner_binding(row):
        parties = frozenset()
    parties = parties - may_name
    if at is None and parties - seats_of(row):
        raise ValueError("audience: the members at %s's own head are the caller's (joins['at_head'])" % row["id"])
    within = members if "named_within_current" in MUT else frozenset(at or ())
    # the keys a seat offer or unseat over the room seats or removes are within its audience, ahead of named_within
    seated = seats_of(row) if "seats_not_within" not in MUT else frozenset()
    # a seat of a DUTY over the room (the moderator's acceptance) seats a member at the row's own head, never an
    # outsider: only such keys pass. MUTATION duty_seats_outsider
    if fam in DUTY_SEAT_FAMILIES and "duty_seats_outsider" not in MUT:
        seated = seated & within
    if "named_within_unread" not in MUT and not (parties - seated) <= within:
        return ("refused", "named_outside_audience")
    return ("placed", placement, owed | me | named | seated)


def _union(a, b):
    return EVERYONE if EVERYONE in (a, b) else a | b


def _within(k, a):
    return a == EVERYONE or k in a


def _meet(a, b):
    if a == EVERYONE:
        return b
    if b == EVERYONE:
        return a
    return a & b


def carried(r, a, d, ad, roster, person):
    """The keys a concluded placed row d naming r carries r to, or None: the copy rule of CC 5.2 as the
    Constitution read it (proposal c, the one place it is stated). Carriage is of ROWS: served is not readable, and
    a row reaches a key that lacks the epoch's key sealed.
        c.1  a room row is carried by a concluded room row of the same room, to the carrier's audience;
        c.2  only to keys on the room's current roster: nothing reaches a key off it (an offered key that never
             accepted, a removed key);
        c.3  a self or an addressed row is carried only by a concluded row of its own signer (or that signer's
             person), into that row's audience (bounded by c.2 where the carrier is a room row). THE CONTRACT: the
             persons are the seat model's (Persons, persons_over: seat.rep_of and seat.person_keys): an evicted or
             revoked key, a key of two persons or an agent's key is no key of the person and carries nothing;
    the gate of CC 5.2 kept: the carrier's signer is already in r's audience. A key grant is never carried: it
    is served per its placement (the content's scope) and opened only by the key it names. MUTATIONS copy_off_roster, copy_any_carrier, copy_any_signer,
    copy_unconcluded, key_grant_carried."""
    if not d.get("concluded") and "copy_unconcluded" not in MUT:
        return None
    if family_of(r["family"]) == KEY_GRANT and "key_grant_carried" not in MUT:
        return None
    if not _within(d["signer"], a[2]) and "copy_any_signer" not in MUT:
        return None
    on_roster = lambda aud, room: aud if "copy_off_roster" in MUT else _meet(aud, frozenset(roster(room)))
    if a[1] in TARGETED:
        if ad[1] not in TARGETED:
            return None
        # (no break is planted on this line: a targeted row's audience holds its room's roster already, and what a carrier adds is
        # the carrier's audience within that roster, so no answer changes with or without it; it states c.1 and stays, #220)
        if placed_room(d) != placed_room(r):
            return None
        return on_roster(ad[2], placed_room(r))
    if d["signer"] != r["signer"] and not person.same(d["signer"], r["signer"]) and "copy_any_carrier" not in MUT:
        return None
    return on_roster(ad[2], placed_room(d)) if ad[1] in TARGETED else ad[2]


def _persons_within(a, b, person):
    """Every PERSON audience a holds is one audience b holds (the ruling: "narrower" is over persons): a key of a is
    within b where b holds it or another key of its person. MUTATION narrower_by_keys: by keys."""
    if b == EVERYONE:
        return True
    if a == EVERYONE:
        return False
    if "narrower_by_keys" in MUT:
        return a <= b
    held = {person.voice(x) for x in b} - {None}
    return all(k in b or (person.voice(k) is not None and person.voice(k) in held) for k in a)


def follow(r, own, followed, rule, person=None, by=None):
    """A row of a `follows` family (FOLLOWS: custody, duty, ownership, stream:head) placed at the scope of the row it
    follows (followed_of: by its family's reference, the ruling G34): its own answer where that holds, else the
    refusal. The followed row must be held and concluded (follows_not_held otherwise). rule "same": the
    placement and the audience of the followed row; "narrower": every person of its audience is a person of the
    followed row's (the Constitution's ruling: over persons, not keys and not the placement word; `person` is the
    person contract, the person's current key roster). rule "same": the placement must equal the followed row's
    (follows_mismatch) and the row's own audience lie within the followed row's by persons (follows_wider); the answer
    is the followed row's placement and audience (a custody receipt reaches whoever its file row reaches; K16/K17). A
    row of a follows family is placed ONLY by this, over its followed row's answer from `audiences`; `place` alone
    is its own scope, never its answer. MUTATIONS follows_unread, follows_exact (the old equality)."""
    if own[0] != "placed" or "follows_unread" in MUT:
        return own
    fid, why = followed_of(r, by)
    if fid is None:
        return ("refused", why)
    if followed is None:
        return ("refused", "follows_not_held")
    # the followed row must CONCLUDE, as a carrier must (carried): a held row that concludes nothing is no row to
    # follow. MUTATION follows_unconcluded
    if by is not None and fid in by and not by[fid].get("concluded") and "follows_unconcluded" not in MUT:
        return ("refused", "follows_not_held")
    if followed[0] != "placed":
        return ("refused", "follows_unplaced")
    if rule == "same":
        if "follows_exact" in MUT:                         # MUTATION: the old equality of placement and audience
            return own if own[1] == followed[1] and own[2] == followed[2] else ("refused", "follows_mismatch")
        if own[1] != followed[1]:
            return ("refused", "follows_mismatch")
        if not _persons_within(own[2], followed[2], person or Persons(lambda k: k, lambda p: (p,))):
            return ("refused", "follows_wider")
        return ("placed", followed[1], followed[2])         # the answer is the followed row's: it inherits its audience
    person = person or Persons(lambda k: k, lambda p: (p,))
    return own if _persons_within(own[2], followed[2], person) else ("refused", "follows_wider")


# WHO IS OWED A SELF ROSTER'S REMOVAL, beyond the audience a row has today (the one place it is stated). After a removal
# lands the removed key is no key of its person, so its proposal, the rows of its window and its own late answer reached it
# by no rule. A PROPOSAL (a row of these families whose caller presents `removal_target`, the key it names) is owed to
# the key it names, live or not, and to the nodes the caller gives (`owed`: the node keys of the person the roster
# belongs to that a key of that person ever bound, seat.nodes_ever_of; delivery only, no count reads it). The rows over it
# are owed the same: its held rows and landings (window:{state}) and the answers over it (objection:{state}) and their
# withdrawals, each by the rows it names (transitively); an answer and a withdrawal of one are owed to everyone the
# proposal is owed to, whoever signed them. Nothing else is owed, and the carriage of rows is not widened by it.
OWED_PROPOSALS = ("identity:occurrence", "identity:occurrence_revocation")
OWED_WINDOW = ("window:{state}",)
OWED_ANSWERS = ("objection:{state}",)


def removal_owed(rows, out, owed):
    """`out` (row id: answer) with the rows of a removal's proposal grown as stated above. `owed(proposal row)`: the keys
    the proposal is owed to beyond its audience (the key it names and the nodes). MUTATIONS owed_unread: none; owed_target_unread:
    the key it names left out of the proposal's own; owed_window_unread: held rows and landings not owed; owed_answers_unread:
    answers not owed; owed_withdrawals_unread: withdrawals of answers not owed; owed_answers_extras_only: an answer owed only
    to the extras, not to the proposal's audience; owed_request_withdrawal_unread: the withdrawal of the request itself not owed (the withdrawal of an
    answer is); owed_any_row: any row naming the proposal or a row over it is owed;
    owed_any_family: a proposal of any family; owed_unplaced: a refused or undecided row is given an audience"""
    if "owed_unread" in MUT:
        return out
    fam = lambda r: family_of(r["family"])
    live = lambda i: out[i][0] == "placed" and out[i][2] != EVERYONE
    grown = dict(out)
    for p in rows:
        if p.get("removal_target") is None or not live(p["id"]):
            continue
        if fam(p) not in OWED_PROPOSALS and "owed_any_family" not in MUT:
            continue
        extra = frozenset(owed(p)) | (frozenset() if "owed_target_unread" in MUT else frozenset({p["removal_target"]}))
        if "owed_target_unread" in MUT:
            extra = extra - {p["removal_target"]}
        over = {p["id"]: "proposal"}
        grew = True
        while grew:
            grew = False
            for r in rows:
                i = r["id"]
                if i in over or not (set(r.get("names", ())) & set(over)) or not (live(i) or "owed_unplaced" in MUT):
                    continue
                f = fam(r)
                role = ("window" if f in OWED_WINDOW else "answer" if f in OWED_ANSWERS else
                        "withdrawal" if r.get("kind") == "withdraw"
                        and any(over.get(n) == "answer" or (over.get(n) == "proposal" and "owed_request_withdrawal_unread" not in MUT)
                                for n in r.get("names", ())) else
                        "any" if "owed_any_row" in MUT else None)
                if role is not None:
                    over[i] = role
                    grew = True
        base = out[p["id"]][2]
        whole = _union(base, extra)
        grown[p["id"]] = ("placed", out[p["id"]][1], whole)
        for i, role in over.items():
            if role == "proposal" or i not in out or out[i][0] != "placed" or out[i][2] == EVERYONE:
                continue
            if role in ("window",) and "owed_window_unread" in MUT:
                continue
            if role == "answer" and "owed_answers_unread" in MUT:
                continue
            if role == "withdrawal" and "owed_withdrawals_unread" in MUT:
                continue
            add = whole if role in ("answer", "withdrawal", "any") and "owed_answers_extras_only" not in MUT else extra
            cur = grown[i]
            grown[i] = ("placed", cur[1], _union(cur[2], add))
    return grown


def withdrawn_names(rows, out, by, roster, person, joins):
    """A WITHDRAWAL MAY NAME WHAT ITS TARGET NAMES, and goes where its target goes (CC 2.4.1.1, "The withdrawal reaches the row's
    audience"; issue #181). The keys a withdrawal of a row may name beyond the members at its own head are the keys its target names, as the
    target was placed: the target's own `named`, read from the target's own placement, never from the list as it stands later. A withdrawal
    refused `named_outside_audience` is placed again with them. Only a target that is placed gives them: a withdrawal whose target was refused,
    or is not held, names nothing of it. MUTATIONS withdrawal_names_unread: none given (the withdrawal is refused once a key it names has left);
    withdrawal_names_any: every key the withdrawal names; withdrawal_target_refused_read: a refused target gives its names too;
    withdrawal_names_of_any_row: a row that is no withdrawal is given them too."""
    if "withdrawal_names_unread" in MUT:
        return
    for r in rows:
        if r.get("kind") != "withdraw" and "withdrawal_names_of_any_row" not in MUT:
            continue
        if out[r["id"]] != ("refused", "named_outside_audience"):
            continue
        may = frozenset()
        for n in r.get("names", ()):
            t = by.get(n)
            if t is None or (out[n][0] != "placed" and "withdrawal_target_refused_read" not in MUT):
                continue
            may |= frozenset(t.get("named", ()))
        if "withdrawal_names_any" in MUT:
            may = frozenset(r.get("named", ()))
        if may:
            out[r["id"]] = place(r, roster, person, joins, may_name=may)


def audiences(rows, roster, person, joins=NO_JOINS, owed=None):
    """{row id: its answer}, the follows rule and then the copy rule applied (carried): a placed row's audience grows
    by the keys every concluded placed row naming it carries it to; the least fixed point, which only grows. Then the
    rows of a removal are owed beyond it (removal_owed; `owed`: the keys a proposal is owed beyond its audience, by default
    none but the key it names)."""
    by = {r["id"]: r for r in rows}
    out = {r["id"]: place(r, roster, person, joins) for r in rows}
    withdrawn_names(rows, out, by, roster, person, joins)
    # follows, along chains of followers: each against its followed row's answer, once that one is settled
    followers = [r for r in rows if out[r["id"]][0] == "placed" and family_of(r["family"]) in FOLLOWS]
    tracking = []                       # the Same followers with the row each follows: they track its audience below
    while followers:
        ready = [r for r in followers if followed_of(r, by)[0] not in {f["id"] for f in followers}]
        if not ready:                                          # a cycle of followers: none is placed
            for r in followers:
                out[r["id"]] = ("refused", "follows_unplaced")
            break
        for r in ready:
            out[r["id"]] = follow(r, out[r["id"]], out.get(followed_of(r, by)[0]), FOLLOWS[family_of(r["family"])],
                                  person, by)
            if out[r["id"]][0] == "placed" and FOLLOWS[family_of(r["family"])] == "same" and followed_of(r, by)[0] in out:
                tracking.append((r["id"], followed_of(r, by)[0]))
        followers = [r for r in followers if r not in ready]
    by = {r["id"]: r for r in rows}
    namers = {i: [] for i in by}
    for d in rows:
        for n in d.get("names", ()):
            if n in namers:
                namers[n].append(d)
    changed = True
    while changed:
        changed = False
        for i, f in tracking:           # a Same follower holds its followed row's audience as carriage has widened it
            if out[f][0] == "placed" and "follows_exact" not in MUT and "follows_untracked" not in MUT:   # MUTATION follows_untracked
                grown = _union(out[i][2], out[f][2])
                if grown != out[i][2]:
                    out[i] = ("placed", out[i][1], grown); changed = True
        for i, a in out.items():
            if a[0] != "placed":
                continue
            for d in namers[i]:
                ad = out[d["id"]]
                if ad[0] != "placed":
                    continue
                add = carried(by[i], out[i], d, ad, roster, person)
                if add is None:
                    continue
                grown = _union(out[i][2], add)
                if grown != out[i][2]:
                    out[i] = ("placed", out[i][1], grown); changed = True
    return removal_owed(rows, out, owed or (lambda p: frozenset()))


def owed_over(S):
    """The `owed` of audiences over a concluded seat-model set S: for a removal's proposal, the node keys of the person whose
    roster it is over that a key of that person ever bound (seat.nodes_ever_of; the person is the founding record's signer
    of the roster `obj` names). The key the proposal names is owed by removal_owed itself."""
    import seat as ST
    by = {q["id"]: q for q in S.Cs}

    def owed(p):
        g = by.get(p.get("obj"))
        return ST.nodes_ever_of(S, g["signer"]) if g is not None else frozenset()
    return owed


UNOWNED = "unowned"


NO_NODES = lambda k: frozenset()


def owner_self(o, person, nodes):
    """The OWNER's self (ruled 2026-11-30; CC 5.4.6: "It is the self cohort over the owner-binding graph that decides
    who reaches the unannounced remainder"): the owner key, its person's live keys (person.keys of person.voice), and
    every node key any of those keys owns (`nodes`, the caller's: seat.nodes_of per key). MUTATIONS
    occ_owner_person_unread: the person's keys not read; occ_owner_nodes_unread: the owned nodes not read."""
    keys = {o}
    p = person.voice(o)
    if p is not None and "occ_owner_person_unread" not in MUT:
        keys |= set(person.keys(p))
    if "occ_owner_nodes_unread" not in MUT:
        for k in list(keys):
            keys |= set(nodes(k))
    return frozenset(keys)


def receives(a, node, person, owner):
    """Whether peer node `node` receives the rows of audience `a` (persist's question): EVERYONE, yes; else whether
    some key of `a` has `node` in its owner_self, the nodes being seat.nodes_of. Read inversely, from the node: some
    key of `a` is the node, a live key of the node's person (person.keys of person.voice), its live owner (`owner`,
    seat.live_owner: the one owner reading, None where the node or its owner revoked itself), or a live key of the
    owner's person. Equal to the composition because person.keys is person.voice's inverse (k and x share a person
    exactly when each is a key of the other's) and live_owner is nodes_of's. A device key goes through its person
    (person.keys of a device key is none). MUTATIONS receives_node_person_unread: the node's own person not read;
    receives_owner_person_unread: the owner's person not read."""
    if a == EVERYONE:
        return True

    def reach(x, mut):
        if x in a:
            return True
        p = person.voice(x)
        return p is not None and mut not in MUT and any(y in a for y in person.keys(p))

    return reach(node, "receives_node_person_unread") or \
        (owner is not None and reach(owner, "receives_owner_person_unread"))


def place_occurrence(owner, roster, person, joins=NO_JOINS, families=None, nodes=NO_NODES):
    """Rule 7. `owner`: UNOWNED, or the list of live owner-binding rows the caller holds for the occurrence. A binding
    placed at `self` is the OWNER's self: its audience is `place`'s widened by owner_self of the binding's author
    (`binding_owner`, the key of the owner's statement; the node key signs the row, but its party at self is its
    author), where the caller presents it; where not, `place`'s answer (narrower, never wider). Answer:
    ("unowned",) for a node known unowned (the commons), else ("cohorts", the set of (placement, audience) the placed
    bindings give, the bindings left out as a sorted list of [binding id, its answer]). MUTATIONS occ_unowned_by_empty:
    no binding held read as unowned; occ_left_out_widens: a binding left out makes the set the commons;
    occ_any_row: a row of any family places the occurrence."""
    if owner == UNOWNED or ("occ_unowned_by_empty" in MUT and not owner):
        return ("unowned",)
    cohorts, left = set(), []
    for b in owner:
        if not is_owner_binding(b) and "occ_any_row" not in MUT:
            left.append([b["id"], ["refused", "placement_not_allowed"]])
            continue
        a = place(b, roster, person, joins, families)
        if a[0] == "placed" and a[1] == "self_collective" and b.get("binding_owner") is not None \
                and "occ_owner_unread" not in MUT:
            a = ("placed", a[1], a[2] | owner_self(b["binding_owner"], person, nodes))
        if a[0] == "placed":
            cohorts.add((a[1], a[2]))
        else:
            left.append([b["id"], list(a)])
    if left and "occ_left_out_widens" in MUT:
        cohorts.add(("commons", EVERYONE))
    return ("cohorts", frozenset(cohorts), sorted(left))


def occurrence_served(a):
    """Who an occurrence's answer is served to: everyone where unowned, else the union of its cohorts' audiences (none
    where no placement is known)."""
    if a[0] == "unowned":
        return EVERYONE
    out = frozenset()
    for _, aud in a[1]:
        out = _union(out, aud)
    return out


def instance(pattern):
    """A family name the pattern matches, for the generated cases: each placeholder and a final `*` filled."""
    return ":".join("x" if s.startswith("{") or s == "*" else s for s in pattern.split(":"))
