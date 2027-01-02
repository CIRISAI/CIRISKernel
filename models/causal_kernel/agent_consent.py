"""
agent_consent.py: does an agent act in a room under its owner's trace consent (AGENT_CONSENT.md; CC 4.5.4 "An agent acts in a room
under its owner's trace consent (normative)", CC 3.3.1 `consent:community_trust`). A reference model, no clock, no arrival order.

    acts_under(S, rid)            -> ("not_bound", why) | ("acts", grant id) | ("nothing", why) | ("waits", what)
    may_act(S, k, room, heads)    -> ("yes", [grant ids]) | ("not_seated",) | ("removed", row id) | ("waits", what)
                                     | ("revoked", party, row id) | ("no_grant",)

S is the concluded state (causal_kernel.State) of the rows the reader holds. Everything is read from rows and their causal past (S.anc).
No instant is read: the `at` of a row is never looked at (CC 3.3.1's own fold reads dates; this rule says "its instants are not read").

THE ROWS. A cited row is a PARENT: on the wire `refs.also.cites` is a reference and `names()` carries it, so every id in `cites` is also in
`names` and in the row's causal past. `cites` says the role, `names` the ancestry. An UNSET fact is UNREAD, never a permissive answer:
a field that is None, "" or absent (family: also "unknown") makes the answer ("waits", "fact:<name>:<row id>").
  an acting row   family  room  head (the roster head it names)  cites  verb (accepts | withdraws | recants where it is one)
                  targets (what a withdrawal or an acceptance is of)  about (the key a key row is about)
  a grant         family `consent:community_trust`; attested (the node); subjects (subject_key_ids); placed (a room id or COMMONS)
  a revocation    verb `withdraws` or `recants`, `targets` the grant (or the revocation) it ends
  a room          its founding row (seat.kind_of): `self`, `family`, `community`; one whose founding row is not held waits on it.
An id in the past (names, so cites too) that is not held makes a row WAIT on it: the past is not read while a part of it is missing.

THE EXEMPTIONS (EXEMPT below; the text: "It does not bind its acceptance or withdrawal of its seat, its withdrawal of its own rows, its own
key rows, its own consent rows, its `view_consent` rows, or the rows that carry the room's encryption and delivery"). By FAMILY, the exact
strings of the registry (CC 3.1 tables, 1200/text/part_3_the_namespace.md; the line numbers are that file's), never by row kind where a family
is stated; the two verbs are by VERB and by their target:
  acceptance    verb accepts, every target an offer that seats k (its own seat). Another's seat: bound.
  withdrawal    verb withdraws or recants, every target a row k signed, an offer or acceptance seating k, or a grant naming k (its own
                consent). A target that is someone else's row: bound. A target not held: waits on it.
  the families  EXEMPT below (placed 2026-12-24; AGENT_CONSENT.md section 3 has the registry lines); UNPLACED is bound.

THE ORDER of reasons, the same in both functions: (0) what is needed to read the row (room, head, family stated) waits; the room's kind
self, an exemption: not bound; (1) not seated, or removed; (2) a missing fact or row, waits; (3) revoked; (4) no grant (names no grant, names
none naming k, not by the node or an owner, placed elsewhere). Acts only where no earlier reason holds and a cited grant stands.

REVOCATIONS, over a causal past alone (the row's own; for may_act every row held). A revocation is a row w in the past with verb withdraws or
recants, whose target is a grant naming k (ANY such grant, not only the cited one: an agent on two nodes is silenced by one node's
revocation until that node answers), or a revocation already so; signed by a party of that grant. A PARTY is the person read AT the row
(seat.person_of, consent_state.party_of), else the key: the node and the agent key are parties as keys. A withdrawal of a revocation, by
the same party, is a revocation too (C1.9). Each party is folded apart: p's revocation v is ANSWERED only by a grant naming k that p signs
(as the person at that grant), in the past, with v in ITS past ("later" by causal past). No other party's grant answers it.

MUT, the planted breaks (each must change a case of check_agent_consent.py):
    deputy_seat_asked  self_bound  no_seat_bound  person_seat  exempt_unread:<name>  exempt_by_kind  exempt_unplaced  accept_any  withdraw_any
    key_rows_any  resignation_bound  membership_wire_unread  family_unset_acts  room_unset_not_bound  head_unset_acts  placed_unset_ok  unheld_past_read  no_cite_acts
    subject_unread  author_unread  placed_any  placed_room_only  revocation_unread  revoked_any_time  revoked_dated  revoke_cited_only
    revoke_any_signer  revoke_by_key  revoke_party_at_act  answer_any_party  answer_unnamed  answer_dated  withdrawn_unread
    recant_any_party  grants_independent  misplaced_beside_ok  member_seat_free  withdraw_other_party  first_grant_only  owner_unread  not_owner_revokes  kowner_at_head  node_owner_at_head  kowner_none_permissive  kowner_unconcluded  may_wait_any_gap  class_unread  class_room_always  order_revoked_first  order_grant_first  removed_unread
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import causal_kernel as CK  # noqa: E402
import consent_state as CS  # noqa: E402
import seat as ST  # noqa: E402

MUT = set()
GRANT = "consent:community_trust"
COMMONS = "commons"
WD, RC, AC_ = "withdraws", "recants", "accepts"
UNSET = (None, "", "unknown")
EXEMPT = (            # name, registry families ({..} or * is any non-empty rest): the placement of 2026-12-24
    ("key_rows", ("key:record", "key:revocation", "identity:occurrence", "identity:occurrence_revocation")),
    ("consent_rows", ("consent:state:{stance}", "consent:stream:{kind}", "consent:deletion_sla:{days}", "consent:deletion_complete",
                      "consent:decay:{stage}", "consent:partnership_grant", "consent:partnership_accept", "consent:scope:{kind}",
                      "consent:replication:{version}", GRANT)),
    ("view_consent", ("view_consent:{class}",)),
    ("encryption", ("mls:leaf_vouch", "mls:key_package", "mls:commit", "mls:welcome", "key_grant:{axis}")),
    ("delivery", ("delivery_ack:{stream_id}", "custody:ack")),
    ("deferral", ("deferral:request",)),
    ("capacity", ("capacity:*",)),                     # its signer is always the scorer: a capacity row is never about its own signer (anti-self, CC 3.4.5)
)
UNPLACED = (          # BOUND (ruled so): a measured claim, no delivery row; the rest are not listed
    ("delivery", ("delivery:{class}", "act:ack", "rendezvous:route")),
)
MEMBERSHIP = {"membership:acceptance": "accepts", "membership:resignation": "withdraws"}   # the wire names of the two verbs
SUBJECT = {"key:": "about", "identity:": "identity_key_id"}
KIND_VERB = {"accept": AC_, "withdraw": WD, "recant": RC}


def fam_match(fam, pats):
    for p in pats:
        cut = min([i for i in (p.find("{"), p.find("*")) if i >= 0] or [len(p)])
        if cut == len(p):
            if fam == p:
                return True
        elif fam and fam.startswith(p[:cut]) and len(fam) > cut:
            return True
    return False


def _wait(what):
    return ("waits", what)


def verb_of(r):
    if "membership_wire_unread" in MUT:
        return r.get("verb") or KIND_VERB.get(r["kind"])
    return r.get("verb") or KIND_VERB.get(r["kind"]) or MEMBERSHIP.get(r.get("family"))


def targets_of(r):
    t = r.get("targets") or ((r["target"],) if r.get("target") else None) or ((r["of"],) if r.get("of") else None)
    return tuple(t) if t else tuple(r["names"][:1])


def as_tuple(x):
    return (x,) if isinstance(x, str) else tuple(x or ())


def seats_k(t, k):
    """Row t is an offer or acceptance that seats k: its own seat."""
    return t["kind"] in ("offer", "accept") and (t["signer"] == k or k in as_tuple(t.get("to")) or k in as_tuple(t.get("cosigners")))


def exempt_of(S, r):
    """The exemption name, None, or ("waits", id)."""
    k, v, fam = r["signer"], verb_of(r), r.get("family")
    if "exempt_by_kind" in MUT and r["kind"] in ("accept", "withdraw", "rec", "revoke"):
        return "kind"
    if fam == "membership:resignation" and "resignation_bound" not in MUT and "exempt_unread:withdrawal" not in MUT:
        return "withdrawal"                              # it ends the member's own stay and names no target
    if v in (AC_, WD, RC) and "exempt_unread:" + ("acceptance" if v == AC_ else "withdrawal") not in MUT:
        if "accept_any" in MUT and v == AC_ or "withdraw_any" in MUT and v != AC_:
            return "any"
        ok = True
        for t in targets_of(r):
            tt = S.by.get(t)
            if tt is None:
                return _wait(t)
            if v == AC_:
                ok &= tt["kind"] in ("offer", "proposal") and k in as_tuple(tt.get("to"))
            else:
                ok &= tt["signer"] == k or seats_k(tt, k) or is_grant(tt, k)
        if ok:
            return "acceptance" if v == AC_ else "withdrawal"
    for name, fams in EXEMPT:
        if "exempt_unread:" + name in MUT or not fam_match(fam, fams):
            continue
        if name == "key_rows" and "key_rows_any" not in MUT:
            f = next(x for p, x in SUBJECT.items() if fam.startswith(p))
            if r.get(f) in UNSET:
                return _wait("fact:%s:%s" % (f, r["id"]))
            if r[f] != k and r[f] != r.get("agent_voice"):
                continue
        return name
    if "exempt_unplaced" in MUT and fam_match(fam, [p for _, fs in UNPLACED for p in fs]):
        return "unplaced"
    return None


def person(S, rid, key):
    return _memo(S, ("person", rid, key), lambda: ST.person_of(S, rid, key))


def party_at(S, rid, key):
    """The party a key is at row rid: its person there, else the key (consent_state.party_of)."""
    if "revoke_by_key" in MUT:
        return ("U", key)
    return CS.party_of(person(S, rid, key), key)


def _memo(S, key, f):
    m = S.__dict__.setdefault("_ac_memo", {})
    if key not in m:
        m[key] = f()
    return m[key]


GENERAL = ST.ANY_ROOM


def grant_room(S, g):
    """The class a grant asks (OWNERS.md; agreed by the Constitution 2026-12-24): a grant placed at a PRIVATE room (seat.private_room: a
    community whose founding record says `membership` private) asks both owners, the node's and the agent's, IN that room; a grant placed
    anywhere else (a household, a community by public keys, the Commons) asks the general ones. MUTATIONS class_unread (every grant asks
    the general owners), class_room_always (every grant asks them in the room it is placed at)."""
    placed = g.get("placed")
    if "class_unread" in MUT or placed in UNSET:
        return GENERAL
    if "class_room_always" in MUT:
        return placed
    return placed if placed in S.by and ST.private_room(S.by, placed) else GENERAL


def owner_binding(S, key, at=None, room=GENERAL):
    """{"owner", "bindings"} of `key` in `room`'s class, read in row `at`'s own causal past (seat.owner_at_rows), or over every row held
    (at None: seat.live_binding_in / live_binding); None where no one owner is read (none held, two, withdrawn). Never from a row that
    did not conclude."""
    if (key, at, room) in _AGENT_OWNER:
        return _AGENT_OWNER[(key, at, room)]
    def read():
        if "kowner_unconcluded" in MUT:
            return ST.live_binding(CK.State(list(S.rows), {r["id"]: True for r in S.rows}), key, room=room)
        if at is None:
            return ST.live_binding(S, key, room=room)
        return ST.owner_at_rows(S, key, [at], room=room)[0]
    return _memo(S, ("owner", key, at, room, tuple(sorted(MUT & {"kowner_unconcluded", "kowner_at_head", "node_owner_at_head"}))), read)


def kowner(S, k, at, room=GENERAL):
    """The agent's owner in `room`'s class: ("ok", party) | ("waits", "owner:<k>": no binding of k is held at all, the general class
    only: a stranger can place a grant at any private room) | ("none",) (a binding is held but no one owner of this class reads, or
    none of this class is held in a room: two owners, a withdrawn or revoked binding, one the owner has not accepted)."""
    b = owner_binding(S, k, None if "kowner_at_head" in MUT else at, room)
    if b is None:
        if "kowner_none_permissive" in MUT:
            return ("ok", None)
        held = any(q["kind"] == "offer" and q.get("scope") == "owner" and q.get("obj") == k for q in S.Cs)
        return ("none",) if held or room is not GENERAL else ("waits", "owner:" + k)
    if at is None or "kowner_at_head" in MUT:
        return ("ok", CS.party_of(ST.person_in(list(S.Cs), b["owner"]), b["owner"]))
    return ("ok", party_at(S, at, b["owner"]))


def counts(S, g, k, own):
    """A grant counts for agent k only where the node's owner at the grant (read in its own past, the owner-binding it names, in the class
    the grant asks) is a person who is also k's owner in that class, read in the acting row `own`'s past (own None: over the rows held)."""
    if "owner_unread" in MUT:
        return True
    node = g.get("attested")
    room = grant_room(S, g)
    ko = kowner(S, k, own, room)
    if not node or node == k or ko[0] != "ok" or ko[1] is None:
        return False
    nb = owner_binding(S, node, None if "node_owner_at_head" in MUT else g["id"], room)
    return nb is not None and party_at(S, g["id"], nb["owner"]) == ko[1]


def parties_of(S, g):
    keys = set(g.get("subjects") or ()) | ({g["attested"]} if g.get("attested") else set())
    return {party_at(S, g["id"], k) for k in keys}


def is_grant(g, k):
    return g.get("family") == GRANT and k in (g.get("subjects") or ()) and verb_of(g) not in (WD, RC)


def agent_seat(S, r_or_none, k, room, heads, past=None):
    """Is key k an agent's, seated over `room` at `heads`, over the rows of `past` (ids; None: every concluded row). Its seat is an
    `agent` seat, or a member's seat that is an agent's PLACE: the row that gave the seat is the key's own `agent` word or has it in
    its past (KEY_KIND.md 5a; seat.placed_at). CC 4.5.4 binds "an agent's key", however the room seated it. A word that the seating
    row does not have in its past changes nothing in the seat: the room ends such a seat by its count. MUTATIONS person_seat (a
    person's seat is read), member_seat_free (a member's seat that is an agent's place is not bound)."""
    P = [q for q in S.Cs if past is None or q["id"] in past]
    before = lambda a, b: a in S.anc[b]
    at = lambda scope: ST.members_at(P, before, room, tuple(heads), scope)
    if "person_seat" in MUT:
        return k in at("member")
    return k in (at(ST.AGENT) if "member_seat_free" in MUT else ST.roster_at(P, before, room, tuple(heads), True))


def removal_of(S, k, room):
    """A concluded unseat of k's agent seat over room, the least id; None. An unseat of its `member` seat is one where that seat was an
    agent's PLACE at the heads the unseat names, read over the unseat's own past (seat.placed_at: the row that gave the seat is the key's
    `agent` word or has it in its past, KEY_KIND.md 5a). A member's seat that is a person's place is no agent's seat, whatever the key says
    later. MUTATION removal_by_held_word: the member's seat of a key with an `agent` word anywhere among the rows held (the reading up to
    0.17.0)."""
    before = lambda a, b: a in S.anc[b]
    def agent_member(q):
        if "removal_by_held_word" in MUT: return k in ST.registered_agents(list(S.Cs))
        P = [x for x in S.Cs if x["id"] in S.anc[q["id"]]]
        return k in ST.placed_at(P, before, room, as_tuple(q.get("head")), "member", "agent")
    ids = sorted(q["id"] for q in S.Cs if q["kind"] == "unseat" and q.get("obj") == room and k in as_tuple(q.get("to"))
                 and (q.get("scope") == ST.AGENT or (q.get("scope") == "member" and agent_member(q))))
    return ids[0] if ids else None


def revocations(S, past, k, cited=None, at_row=None, kp=None):
    """[(row, grant id, party)] the revocations of grants that name k among the rows `past` (ids)."""
    if "revoked_any_time" in MUT:
        past = set(S.by)
    out, root = [], {}
    rows = sorted((S.by[i] for i in past if i in S.by and S.C.get(i)), key=lambda q: len(S.anc[q["id"]]))
    for w in rows:
        if verb_of(w) not in (WD, RC):
            continue
        for t in targets_of(w):
            tg = S.by.get(t)
            if tg is None:
                continue
            if is_grant(tg, k) and (cited is None or t in cited or "revoke_cited_only" not in MUT) and (
                    "not_owner_revokes" in MUT or counts(S, tg, k, kp)):
                g = tg
            elif t in root and "withdrawn_unread" not in MUT:
                g = S.by[root[t][0]]                      # a withdrawal of a revocation is a revocation (C1.9)
            else:
                continue
            pw = party_at(S, w["id"], w["signer"]) if "revoke_party_at_act" not in MUT or at_row is None \
                else party_at(S, at_row, w["signer"])
            if "revoke_any_signer" not in MUT:
                if t in root and g["id"] == root[t][0]:
                    if pw != root[t][2] and "withdraw_other_party" not in MUT:
                        continue
                elif pw not in parties_of(S, g):
                    continue
            if verb_of(w) == RC and "recant_any_party" not in MUT and pw != party_at(S, g["id"], g["signer"]):
                continue                                    # only the grant's attester recants (read: the party that signed it)
            root[w["id"]] = (g["id"], w, pw)
            break
    return sorted(((v[1], v[0], v[2]) for v in root.values()), key=lambda x: x[0]["id"])   # by row id: no order of arrival


def answered(S, past, k, v, p, kp=None):
    """Party p's own grant in `past`, naming k, with v in its past."""
    for q in S.Cs:
        if q["id"] not in past or not is_grant(q, k) or not counts(S, q, k, kp):
            continue
        if party_at(S, q["id"], q["signer"]) != p and "answer_any_party" not in MUT:
            continue
        if "answer_unnamed" in MUT or v["id"] in S.anc[q["id"]]:
            return True
    return False


def unanswered(S, past, k, cited=None, at_row=None, at=None, kp=None):
    """The unanswered revocation of the least row id (row, party) of a grant naming k over `past`, or None."""
    if "revocation_unread" in MUT:
        return None
    for v, g, p in revocations(S, past, k, cited, at_row, kp):
        if "revoked_dated" in MUT:
            if not (v.get("at") is not None and at is not None and v["at"] <= at):
                continue
            if any(q.get("at") is not None and v.get("at") is not None and q["at"] > v["at"] and is_grant(q, k)
                   and party_at(S, q["id"], q["signer"]) == p for q in S.Cs):
                continue
            return v, p
        if "answer_dated" in MUT:
            if any(is_grant(q, k) and party_at(S, q["id"], q["signer"]) == p and q.get("at") is not None
                   and v.get("at") is not None and q["at"] > v["at"] for q in S.Cs if q["id"] in past):
                continue
            return v, p
        if not answered(S, past, k, v, p, kp):
            return v, p
    return None


def grant_state(S, k, room, g, kp=None):
    """("stands",) | ("waits", fact) | ("nothing", why) for one grant g that may name k, apart from revocations."""
    if "subject_unread" not in MUT and k not in (g.get("subjects") or ()):
        return ("nothing", "not_named")
    if "author_unread" not in MUT:
        ok = g["signer"] == g.get("attested") or any(
            party_at(S, g["id"], g["signer"]) == party_at(S, g["id"], s)
            for s in g.get("subjects") or () if s not in (k, g.get("attested")))
        if not ok:
            return ("nothing", "grant_author")
    if not counts(S, g, k, kp):
        return ("nothing", "not_owner")           # a stranger's grant naming k: no grant to act under
    placed = g.get("placed")
    if placed in UNSET and "placed_unset_ok" not in MUT:
        return _wait("fact:placed:" + g["id"])
    if "placed_any" not in MUT and placed != room and (placed != COMMONS or "placed_room_only" in MUT):
        return ("nothing", "placed_elsewhere")
    return ("stands",)


def unheld(S, ids):
    """The least id among the ids and their pasts that is not held, or None."""
    if "unheld_past_read" in MUT:
        return None
    miss = {i for i in ids if i not in S.by}
    for i in ids:
        if i in S.anc:
            miss |= {a for a in S.anc[i] if a not in S.by}
    return min(miss) if miss else None


def signs_as(S, r):
    """THE AGENT A ROW'S SIGNER SIGNS AS at the row (CC 3.3.6, "What an added key signs (normative)": "What the key signs is the agent's wherever a rule asks whose a row
    is, and the key needs no owner-binding of its own"; "a seat, a consent or a removal that names the agent reaches every key that signs as it"; AGENT_KEYS.md K11):
    ("agent", A), ("wait", row) or ("no",), the answer of THE ONE function of whose a row is (seat.agent_counts), asked over the row's own past. A key that is no added
    key of any agent at the row is read as itself. MUTATION consent_by_signer: the consent is read for the signing key, not for the agent it signs as."""
    if "consent_by_signer" in MUT:
        return ("no",)
    P = [S.by[i] for i in S.anc.get(r["id"], ()) if i in S.by]
    if not any(q["kind"] == "add" for q in P):
        return ("no",)                           # (no added key is held in the row's past: the signer is itself)
    return ST.agent_counts(P + [r], r)


_AGENT_OWNER = {}      # (agent, row, class): the owner of the agent at a row an added key signs, read by seat.agent_owner_at_row (acts_under)


def acts_under(S, rid, deputy=False):
    """The ONE reading of an agent's consent for the row `rid` (see the module). The agent it is read for is the one the signer signs as at the row (signs_as)."""
    r = S.by.get(rid)
    if r is not None:
        who = signs_as(S, r)
        if who[0] == "agent" and who[1] != r["signer"] and "added_owner_by_key" not in MUT:
            # an added key signs: the agent's owner at the row is the owner of the binding that stands in the row's own past (AGENT_KEYS.md K5: "The end of A's first key is none of
            # these. A stays the agent's name, and its added keys speak for it while the binding stands"), not the owner the agent's first key reads while it has an end held
            P = [S.by[i] for i in S.anc.get(rid, ()) if i in S.by] + [r]
            ao = ST.agent_owner_at_row(P, rid)
            if ao is not None:
                _AGENT_OWNER[(who[1], rid, GENERAL)] = {"owner": ao[0], "bindings": []}
                try: return _acts_under(S, rid, deputy)
                finally: _AGENT_OWNER.pop((who[1], rid, GENERAL), None)
    return _acts_under(S, rid, deputy)


def _acts_under(S, rid, deputy=False):
    r = S.by.get(rid)
    if r is None:
        return _wait(rid)
    k, room, heads = r["signer"], r.get("room"), r.get("head")
    who = signs_as(S, r)
    if who[0] == "wait":
        return _wait(who[1])
    if who[0] == "agent":
        k = who[1]                               # the consent, the seat, the grants and the removal are the agent's
    if r.get("family") in UNSET and "family_unset_acts" not in MUT:
        return _wait("fact:family:" + rid)
    if room in UNSET:
        return ("not_bound", "self") if "room_unset_not_bound" in MUT else _wait("fact:room:" + rid)
    kind = ST.kind_of(S.by, room)
    if kind is None:
        return _wait(room)
    if kind == "self" and "self_bound" not in MUT:
        return ("not_bound", "self")
    ex = exempt_of(S, r)
    if ex:
        return _wait(ex[1]) if isinstance(ex, tuple) else ("not_bound", ex)
    if heads in UNSET and "head_unset_acts" not in MUT:
        return _wait("fact:head:" + rid)
    past = S.anc[rid]
    cites = tuple(r.get("cites") or ())
    # a DEPUTY's act (`deputy`: seat.deputy_act_reason asks it of an agent's key that signs an act under its edge) is bound whether or not the key holds a
    # seat in the room: "The steward's rule is of the agent and not of the seat" (the Constitution's answer D5 of 2027-01-02, CIRISConstitution#338).
    # MUTATION deputy_seat_asked: the seat is asked of a deputy too (the reading before that answer)
    if "no_seat_bound" not in MUT and heads not in UNSET and (not deputy or "deputy_seat_asked" in MUT) and not agent_seat(S, r, k, room, heads, past):
        return ("not_bound", "no_agent_seat")
    miss = unheld(S, (rid,) + cites)
    kp = rid                                      # the owners are read in this row's past
    cg = sorted(c for c in cites if c in S.by and S.by[c].get("family") == GRANT)
    if "first_grant_only" in MUT:
        cg = cg[:1]
    states = [(g, grant_state(S, k, room, S.by[g], kp)) for g in cg]
    kwait = next((x for x in (kowner(S, k, rid, grant_room(S, S.by[g])) for g in cg) if x[0] == "waits"), None) if cg else (
        lambda x: x if x[0] == "waits" else None)(kowner(S, k, rid))
    if not miss and kwait:
        return _wait(kwait[1])
    wait = _wait(miss) if miss else next((x for _, x in states if x[0] == "waits"), None)
    rev = unanswered(S, past, k, tuple(cg), rid, r.get("at"), kp)
    if rev and "grants_independent" in MUT and cg:
        # the cited grants as fully independent alternatives: a revocation stops only the grant it names
        hit = {g for _, g, _ in revocations(S, past, k, tuple(cg), rid, kp)}
        if any(g not in hit and states[i][1][0] == "stands" for i, g in enumerate(cg)):
            rev = None
    if "order_revoked_first" in MUT and rev:
        return ("nothing", "revoked")
    if "order_grant_first" in MUT and not standing_any(states):
        return ("acts", None) if "no_cite_acts" in MUT else ("nothing", "no_grant")
    if wait and (not any(x[0] == "stands" for _, x in states) or miss):
        return wait
    if rev:
        return ("nothing", "revoked")
    if wait and "misplaced_beside_ok" not in MUT:
        return wait                       # a cited grant whose placement is unread may be one placed elsewhere
    # CC 4.5.4: "A row that names a grant placed anywhere else concludes nothing", whatever other grant it names
    if "misplaced_beside_ok" not in MUT and any(x == ("nothing", "placed_elsewhere") for _, x in states):
        return ("nothing", "placed_elsewhere")
    for g, x in states:
        if x[0] == "stands":
            return ("acts", g)
    if not cg:
        return ("acts", None) if "no_cite_acts" in MUT else ("nothing", "no_grant")
    return ("nothing", states[0][1][1])


def standing_any(states):
    return any(x[0] == "stands" for _, x in states)


def relevant_unheld(S, ids):
    """The least id not held among `ids` and their pasts (only those: the rows that matter), or None."""
    return unheld(S, tuple(i for i in ids)) if ids else None


def may_act(S, k, room, heads):
    """May key k act in `room` now, reading the roster at `heads`, over every row held. The order of acts_under. It waits only on rows that
    matter to k: the roster rows at the heads, k's owner-binding, the grants that count for k and the node bindings that make them, their
    revocations and answers, and the rows those need. A gap in a stranger's rows is nobody's wait."""
    held = set(S.by)
    if not agent_seat(S, None, k, room, heads) and "no_seat_bound" not in MUT:
        rm = removal_of(S, k, room) if "removed_unread" not in MUT else None
        return ("removed", rm) if rm else ("not_seated",)
    kp = None                                     # the owners are read over every row held
    cand = sorted(g for g in held if is_grant(S.by[g], k) and S.C.get(g))
    mine = [g for g in cand if counts(S, S.by[g], k, kp)]
    matter = set(heads) | set(mine) | set((owner_binding(S, k) or {}).get("bindings", ()))
    for g in mine:
        cls = grant_room(S, S.by[g])
        matter |= set((owner_binding(S, k, None, cls) or {}).get("bindings", ()))
        matter |= set((owner_binding(S, S.by[g]["attested"], g, cls) or {}).get("bindings", ()))
    matter |= {v[0]["id"] for v in revocations(S, held, k, None, None, kp)}
    miss = unheld(S, tuple(S.by)) if "may_wait_any_gap" in MUT else relevant_unheld(S, matter)
    if miss:
        return _wait(miss)
    states = [(g, grant_state(S, k, room, S.by[g], kp)) for g in cand]
    kw = [x for x in (kowner(S, k, None, grant_room(S, S.by[g])) for g in cand) if x[0] == "waits"] or \
        ([kowner(S, k, None)] if not cand and kowner(S, k, None)[0] == "waits" else [])
    if kw and not any(x[0] == "stands" for _, x in states):
        return _wait(kw[0][1])
    wait = next((x for _, x in states if x[0] == "waits"), None)
    rev = unanswered(S, held, k, None, None, None, kp)
    standing = [g for g, x in states if x[0] == "stands"]
    if wait and not standing:
        return wait
    if rev:
        return ("revoked", rev[1], rev[0]["id"])
    return ("yes", standing) if standing else ("no_grant",)
