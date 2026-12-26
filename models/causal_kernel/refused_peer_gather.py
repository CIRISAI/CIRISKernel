"""
refused_peer_gather.py: the gather for a refused peer (REFUSED_PEER_GATHER.md; the full reading is refused_peer.py).

A store cannot hand over every row for each arriving row. The gather says, round by round, which few rows the answer needs, then runs
the EXISTING reading (refused_peer.take) over exactly those rows. It restates no rule of the page: every rule is the full reading's.

    prepare(node, facts, got)                        -> Ready(prep: refusals, rests_on, unstated ids) | Ask(questions, pasts)           (the node's part: the same for every row)
    step(node, row, facts, got, concluded=True)      -> Answer(take) | Ask(questions, pasts)           (the arriving row)
    claim(node, facts, got, claim) / yes(node, facts, got, person)   (1.5, from the prepared part alone)

`got` is what the store has given so far: for each question asked, the rows it returned (an empty tuple is an answer: "asked, none
held"), and for each past question the answer. The caller loops until the step answers. A step is a pure function of its input: it keeps
no state, the same `got` in any order gives the same result, it never repeats a question that is in `got`.

The questions (one index lookup each; none returns a room's or a family's content, none is "rows that mention K"):
    ("Refusals", node)    config:refused_peer and config:admission rows whose subjects are the node, and every such row that states no
                          subject (the store cannot say whom it is about; the step waits on it)                [family, subjects]
    ("Row", id)           that row                                                                            [id]
    ("Ends", id)          withdrawals whose target is id                                                      [kind withdraw, target]
    ("Owners", k)         owner-bindings over key k (their acceptances: Namers(binding))                       [scope owner, obj]
    ("Seats", k)          offers and unseats that name k on a self or voice roster (or a registered seat)    [to; obj]
    ("Roster", name)      the roster rows of a self or voice roster, by its own name (the identity key); a row states it as `group`  [group]
    ("RoomRoster", group) the roster rows of a group, by the group id the row states, with the votes on them   [group; of, target]
    ("NamersIn", id, roles, families)  the votes, receipts and replies on a change or a binding: rows naming id in exactly these roles and families  [of/answers/target/names, kind]
    ("IsNamed", id)       yes or no: does a held row whose signer the node KNOWS name id (the store joins on the known set); only for the arriving row, only at line 5
    ("KeyRows", k)        key records and revocations of k                                                    [kind rec/revoke, key, succ_of]
The past: in_past(b, [a, ...]) -> for each a: yes | no | ("waits", row not held). It is the caller's, exact. The step asks it ONLY where the
row may be from a refused peer (and in prepare), once all rows are in, in one round: for each gathered row b, every other row a that the rows' names
leave open (skipping b == a and the pairs whose reverse is known: a past has no cycle). Then take() runs once. An ordinary message asks none.
STORE CONTRACT: a given row's past is complete (a row with a gap is listed as unreadable, never given), so in_past answers waits only for the arriving
row; if a store answers waits for any pair, the row waits on the row it names. For the arriving row the answer names, among the rows not held that it
names, the least one it names in a role other than `prev` and `further_prev`; only where every row not held is named as `prev` or `further_prev` does it
name one of those. An arriving CONTENT row ignores a gap that is only behind prev (CC 3.1.3.2): the step reads the answer over the rows held.

MUTATIONS (check_refused_peer_gather.py plants each; every one must change an answer): see MUTS there.
"""
import contextlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import causal_kernel as CK  # noqa: E402
import refused_peer as RP  # noqa: E402
import seat as ST  # noqa: E402

K = CK.K
MUT = set()
TABLE = ("Refusals", "Row", "Ends", "Owners", "Seats", "Roster", "RoomRoster", "NamersIn", "IsNamed", "KeyRows")
KNOWN_TABLE = ("Contacts",)         # one question of the known set's own: bindings a person authors addressed to someone [scope owner, to, for_key]
VOTE_ROLES = ("answers", "ack")
VOTE_FAMILIES = ("answer", "cosign", "decline", "accept", "landing", "receipt", "ballot")
NOT_ROWS = ("past", "unreadable")          # got keys that are not questions whose rows are read
UNREAD = RP.UNREAD


# ---- the gathered world -------------------------------------------------------------------------------------------------------
@contextlib.contextmanager
def with_edges(edges):
    """The ancestry the in_past answers give: for each yes (b, a), a is among b's ancestors, whatever rows lie between them that were not
    gathered. The closure of what rows name is kernel_lib.ancestors; this adds the edges, and nothing else."""
    old = K.ancestors

    def anc(by, rid, names="names"):
        got, todo = set(), [rid]
        while todo:
            x = todo.pop()
            ns = (tuple(by[x][names]) if x in by else ()) + tuple(edges.get(x, ()))
            for n in ns:
                if n not in got:
                    got.add(n)
                    todo.append(n)
        return frozenset(got)
    K.ancestors = anc
    try:
        yield
    finally:
        K.ancestors = old


class World:
    """The rows given so far (only the questions in `only`, where it is given), the arriving row among them, and the ancestry the rows' names
    give plus the yes answers of the past questions. The flag of each row is the store's: nothing is concluded again here."""

    def __init__(self, got, row=None, concluded=True, only=None, node=None):
        self.got = got
        rows = {}
        for k, v in got.items():
            if k[0] not in NOT_ROWS and (only is None or k in only):
                if k[0] == "IsNamed":                      # a held row of a known signer names it: stands for it as a row of the node's own
                    if v and node is not None:
                        rows["~named~" + k[1]] = {"id": "~named~" + k[1], "kind": "note", "family": "chat:message", "signer": node,
                                                  "names": (k[1],), "_c": True}
                    continue
                for r in v:
                    rows[r["id"]] = r
        if row is not None:
            rows[row["id"]] = dict(row, _c=bool(concluded))
        self.rows = rows
        self.targets = set() if row is None else {row["id"]}
        self.edges = {}
        for k, v in got.items():
            if k[0] == "past" and v == "yes" and k[1] in rows and k[2] in rows:
                self.edges.setdefault(k[1], set()).add(k[2])

    def closure(self, a):
        """The rows among the gathered ones that a names, through the gathered rows and the yes answers."""
        out, todo = set(), [a]
        while todo:
            x = todo.pop()
            for n in (tuple(self.rows[x]["names"]) if x in self.rows else ()) + tuple(self.edges.get(x, ())):
                if n not in out:
                    out.add(n)
                    todo.append(n)
        return out

    def ans(self, q):
        return self.got.get(q, ()) if q in self.got else ()

    def has(self, q):
        return q in self.got

    def settle(self):
        """The pairs of gathered rows whose order the rows' names leave open: for each row b, in_past(b, every other row a) where a is not
        among b's ancestors and b is not among a's (a past has no cycle), and no answer is held. Asked in one round, once all rows are in."""
        out = []
        ids = sorted(i for i in self.rows if not i.startswith("~named~"))
        cl = {i: self.closure(i) for i in ids}
        for b in ids:
            As = [a for a in ids if a != b and a not in cl[b] and b not in cl[a] and ("past", b, a) not in self.got]
            if As:
                out.append((b, As))
        return out

    def waited(self, row=None):
        """A past answered with a gap (the contract: only for the arriving row; a given row's past is complete): the row waits on the row not held.
        EXCEPT (CC 3.1.3.2 "The series": a content row does not wait for a row it names this way): where `row` is an arriving CONTENT row and the row
        not held is one it names only as `prev` or `further_prev`, the answer is read as the full reading reads it, over the rows held, as if that row
        were not named. A row that is no content row (a change of a roster, a vote, an end, a key row, a binding, a refusal, an admission) waits as before.
        MUTATIONS prev_gap_waits (a content row waits on such a gap too), prev_gap_any_row (any row waits-free for a gap behind prev, content or not),
        gap_any_ignored (a content row ignores every gap, behind prev or not)."""
        w = sorted(v[1] for k, v in self.got.items() if k[0] == "past" and isinstance(v, tuple) and k[1] in self.rows and k[2] in self.rows
                   and not self._behind_prev(row, k[1], v[1]))
        return w[0] if w and "waits_as_no" not in MUT else None

    @staticmethod
    def _behind_prev(row, b, x):
        """The gap x of the past of b lies only behind row's `prev`/`further_prev` and row is a content row."""
        if row is None or b != row["id"] or "prev_gap_waits" in MUT:
            return False
        if not is_content(row) and "prev_gap_any_row" not in MUT:
            return False
        return "gap_any_ignored" in MUT or x in tuple(row.get("series_prev", ()))

    def evaluate(self, f, node=None, refs=None):
        """-> f over the state of these rows (the yes answers of the past added to what the rows name)."""
        with with_edges(self.edges):
            # fresh row objects each reading: seat.py keeps its answers by the identity of the rows read, and an answer read before the
            # yes answers of the past arrived must not be given again after them
            rs = [dict(r) for r in self.rows.values()]
            S = CK.State(rs, {r["id"]: bool(r["_c"]) for r in rs})
            if refs is not None:
                S.__dict__["_refusals_cache"] = {node: refs}
            return f(S)

    def state(self):
        rs = list(self.rows.values())
        with with_edges(self.edges):
            return CK.State(rs, {r["id"]: bool(r["_c"]) for r in rs})


def is_content(r):
    """A content row: a message or a post. Not a change of a roster, a vote, an end, a key row, a binding, a refusal or an admission."""
    return r["kind"] == "note" and r.get("family") not in (RP.REFUSAL, RP.ADMISSION) + RP.END_FAMILIES


# ---- what to ask --------------------------------------------------------------------------------------------------------------
def _keys_of(b):
    """The keys a binding row names: its owner statement, its cosigners, its signer, its author."""
    return {x for x in tuple(b.get("to", ())) + tuple(b.get("cosigners", ())) + (b["signer"], b.get("author")) if isinstance(x, str)}


def key_wants(W, k, node=False):
    """What placing key k takes: its seats (and so each roster it is on), its records, and where k may be a node its owner-bindings."""
    out = []
    if not isinstance(k, str):
        return out
    out += [("Seats", k), ("KeyRows", k)]
    if node:
        out.append(("Owners", k))
    for r in W.ans(("Seats", k)):
        g = r.get("group")
        if g is not None and r.get("scope") != "registered":
            out.append(("Roster", g))
    if node:
        for b in W.rows.values():                       # each binding over k: what ends it, the group it is held for
            if ST.is_binding(b) and b.get("obj") == k:
                out.append(("Ends", b["id"]))
                if b.get("on_behalf_of") is not None:
                    out.append(("Row", b["on_behalf_of"]))
    return out


def change_wants(W):
    """What a count of a roster needs: the votes, receipts and replies on each of its changes and on each owner-binding (NamersIn, by exact
    roles and families), the same for each of those in turn, and what ends each (Ends)."""
    out = []
    gave = {r["id"] for k, v in W.got.items() if k[0] in ("Roster", "RoomRoster", "Seats") for r in v}
    for i, r in sorted(W.rows.items()):
        if i in gave and r["kind"] in ("offer", "unseat", "proposal", "open", "accept", "decline", "resignation") or ST.is_binding(r):
            out += [("NamersIn", i, VOTE_ROLES, VOTE_FAMILIES), ("Ends", i)]
        elif r["kind"] in VOTE_FAMILIES and any(r.get(f) in W.rows and ("NamersIn", r[f], VOTE_ROLES, VOTE_FAMILIES) in W.got for f in ("of", "target")):
            out.append(("NamersIn", i, VOTE_ROLES, VOTE_FAMILIES))
    return out


def owner_keys(W, node):
    """The keys the owner-bindings over `node` name: every owner it may have."""
    out = set()
    for b in W.rows.values():                          # the answers to Owners(node), and the arriving row where it is one
        if ST.is_binding(b) and b.get("obj") == node:
            out |= _keys_of(b)
    return out


def person_wants(W, o):
    """What the keys of a person take (seat.person_keys): its key, its roster by its name (the identity key), each key on it."""
    out = key_wants(W, o) + [("Roster", o)]
    for x in W.ans(("Roster", o)):
        for m in tuple(x.get("to", ())):
            out += key_wants(W, m)
    return out


def person_part_wants(W, N, facts):
    """What the keys of the node's person take: the node's seats, records and owner-bindings (and what ends each), the owner's person and its
    keys, the voices the host binds."""
    out = change_wants(W) + key_wants(W, N, node=True)
    for b in W.ans(("Owners", N)):
        if ST.is_binding(b):
            out.append(("Ends", b["id"]))
            if b.get("on_behalf_of") is not None:
                out.append(("Row", b["on_behalf_of"]))
    for o in sorted(owner_keys(W, N)):
        out += person_wants(W, o)
    for vs in RP.voice_sets(facts).values():
        for v in sorted(vs):
            out += person_wants(W, v)
    return out


def node_wants(W, N, facts):
    """The node's part: the refusals, their ends and signers, the node's owner and the keys of the owner's person, the voices."""
    out = [("Refusals", N)]
    if not W.has(("Refusals", N)):
        return out
    refs = W.ans(("Refusals", N))
    if not refs and "skip_step_none_in_force" not in MUT and not W.ans(("unreadable", ("Refusals", N))):   # step 1: none in force is Taken
        return out
    keys = set()
    out += person_part_wants(W, N, facts)
    for q in refs:
        out.append(("Ends", q["id"]))
        keys.add(q["signer"])
        for w in W.ans(("Ends", q["id"])):
            keys.add(w["signer"])
    for k in sorted(keys - {N}):
        out += key_wants(W, k)
    return out


# ---- the known set, in parts (REFUSED_PEER_GATHER.md, third round) ---------------------------------------------------------------
KNOWN_PARTS = ("Person", "Contacts", "Room", "Trusted")


def part_wants(W, part, N, facts):
    """What each part of the known set takes. Person: the node's person's keys and voices. Contacts: the live contacts of that person (the
    bindings it authors addressed to someone: Contacts(owner)), each one's keys. Room(group): the room's roster rows and the keys of each
    one seated (and their persons). Trusted: nothing."""
    kind = part[0]
    out = []
    if kind == "Trusted":
        return out
    out += person_part_wants(W, N, facts)
    if kind == "Contacts":
        for o in sorted(owner_keys(W, N)):
            out.append(("Contacts", o))
            for b in W.ans(("Contacts", o)):
                out += [("Ends", b["id"]), ("NamersIn", b["id"], VOTE_ROLES, VOTE_FAMILIES)] + key_wants(W, b.get("for_key"), node=True)
                for k in tuple(b.get("to", ())) + tuple(b.get("cosigners", ())):
                    out += key_wants(W, k)
                out += person_wants(W, b.get("for_key"))
                if b.get("obj") is not None:
                    out += key_wants(W, b["obj"], node=True)
        out += change_wants(W)
    elif kind == "Room":
        out.append(("RoomRoster", part[1]))
        for r in W.ans(("RoomRoster", part[1])):
            for x in tuple(r.get("to", ())):
                out += key_wants(W, x)
                for q in sorted(ever_persons(W, x)):
                    out += person_wants(W, q)
        out += change_wants(W)
    return out


def known(part, node, facts, got):
    """-> ("set", frozenset of keys) | ("ask", questions, pasts): one part of the set of keys the node knows, a gather of its own: the questions
    first, then the set, over the rows of those questions alone. `Person`: ("Person",); `Contacts`: ("Contacts",); `Room`: ("Room", group id);
    `Trusted`: ("Trusted",) (the caller's own set: it asks nothing). `knows(k)` is membership in the union of the parts."""
    if "known_%s_unread" % part[0] in MUT:                      # (a planted break: this part is never gathered)
        return ("set", frozenset())
    if part[0] == "Trusted":
        return ("set", frozenset(RP.known_trusted(facts)))
    mine = set()
    while True:
        W = World(got, only=mine, node=node)
        wants = part_wants(W, part, node, facts)
        new = {q for q in wants if q in got} - mine
        if not new:
            break
        mine |= new
    miss = _missing(W, wants)
    if miss:
        return ("ask", miss, [])
    if part[0] == "Person":
        f = lambda S: RP.known_person(S, node, facts)
    elif part[0] == "Contacts":
        f = lambda S: RP.known_contacts(S, node, facts)
    else:
        rooms = {r["obj"] for r in W.ans(("RoomRoster", part[1])) if r.get("obj") is not None and r["id"] == r["obj"]}
        f = lambda S: set().union(set(), *(RP.known_room(S, node, g, facts) for g in sorted(rooms)))
    pasts = W.settle()
    if pasts:
        return ("ask", [], pasts)
    if W.waited() is not None:
        return ("waits", W.waited())
    return ("set", frozenset(W.evaluate(f)))


def touched_by_part(part, r):
    """May row r, landing or erased, change this part of the known set (Trusted: the caller's own, never)."""
    return part[0] != "Trusted" and touched_known(r)


def ever_persons(W, k):
    """The persons key k may be a device of, from the rows alone: k, and the signer of the founding row of each roster a held row names k on
    (every removal set aside, no count read, no ancestry): a superset of what the full reading can say, and no past question."""
    out = {k}
    for r in W.rows.values():
        if r["kind"] in ("offer", "unseat", "proposal", "open") and not ST.is_binding(r):
            to = r.get("to", ())
            if k in ((to,) if isinstance(to, str) else tuple(to)):
                g = W.rows.get(r.get("obj"))
                if g is not None and g.get("obj") == g["id"]:
                    out.add(g["signer"])
    return out


def placement_wants(W, facts, t):
    """What the placing of row t's signer takes: the signer's seats and records and owners, the room key the host binds to it, the owners'."""
    s = t["signer"]
    rk = (facts.get("room_keys") or {}).get(s)
    out = key_wants(W, s, node=True)
    if rk not in (None, UNREAD):
        out += key_wants(W, rk)
    for o in sorted(owner_keys(W, s)):
        out += key_wants(W, o)
        v = (facts.get("room_keys") or {}).get(o)
        if v not in (None, UNREAD):
            out += key_wants(W, v)
    return out


def placed(W, N, facts, t, peers):
    """Whether row t may be from one of `peers`: its signer (or the room key the host binds to it, or an owner of it) is a peer, or a key a
    peer's person ever seated, or the host cannot read the binding. False is a proof the full reading gives Taken (froms and waits empty)."""
    s = t["signer"]
    rk = (facts.get("room_keys") or {}).get(s)
    ks = {s}
    if rk == UNREAD:
        return True
    if rk is not None:
        ks.add(rk)
    ks |= owner_keys(W, s)
    for k in sorted(ks):                       # a room key that owns the node, as the host's map gives it to a person
        v = (facts.get("room_keys") or {}).get(k) if "room_map_unread" not in MUT else None   # (planted: a room key's person is never read)
        if v == UNREAD:
            return True
        if v is not None:
            ks.add(v)
    for k in ks:
        if k in peers or ever_persons(W, k) & set(peers):
            return True
    return False


def target_wants(W, N, facts, t, peers):
    """What the reading of row t takes where t may be from a refused peer: the lines of 1.3."""
    s = t["signer"]
    out = []
    if "skip_step_lines" in MUT:
        return [("IsNamed", t["id"])]
    out += change_wants(W)
    for q in sorted(ever_persons(W, s)):
        out += key_wants(W, q)
    room = RP._room(t)
    if room is not None:
        out += [("Row", room)] + ([("RoomRoster", t["group"])] if t.get("group") else [])
    for h in tuple(t.get("head", ())):
        out.append(("Row", h))
    kind = t["kind"]
    if kind == "withdraw":
        out.append(("Row", t.get("target")))
    elif kind == "revoke":
        out += [("Row", h) for h in t.get("head", ())] + [("KeyRows", t.get("key"))]
    elif kind == "unseat":
        if t.get("group"):
            out.append(("RoomRoster", t["group"]))
        for k in t.get("to", ()):
            out += key_wants(W, k)
    elif t.get("family") in RP.END_FAMILIES:
        out.append(("Row", t.get("target")))
    if kind == "rec":
        out += key_wants(W, t.get("key", s), node=True)
        out += [("KeyRows", t.get("key", s))]
    if kind in ("offer", "unseat", "accept") and t.get("scope") != "owner" and t.get("obj") is not None:
        g = t["obj"]
        out.append(("Row", g))
        if g not in W.rows:
            out += key_wants(W, g, node=True)
    if ST.is_binding(t):
        for k in tuple(t.get("to", ())) + tuple(t.get("cosigners", ())):
            out += key_wants(W, k)
        out += key_wants(W, t.get("obj"), node=True)
        out.append(("Owners", t.get("obj")))
        if t.get("on_behalf_of") is not None:
            out.append(("Row", t["on_behalf_of"]))
    if kind == "proposal":
        for k in t.get("to", ()):
            out += key_wants(W, k)
        out.append(("Row", t.get("obj")))
    if t.get("key") is not None and kind != "rec":
        out += key_wants(W, t["key"])
    out.append(("IsNamed", t["id"]))
    return out


def _missing(W, wants):
    seen, out = set(), []
    for q in wants:
        if "skip_" + q[0] in MUT:                                  # (a planted break: this question is never asked)
            continue
        unasked = q not in W.got or ("empty_as_unasked" in MUT and not W.got[q])     # (planted: an empty answer read as "not asked")
        if q[0] != "past" and q[1] is not None and unasked and q not in seen:
            seen.add(q)
            out.append(q)
    return out


def prepare(node, facts, got):
    """-> ("ready", refusals [(id, peer)], the questions it rests on, the ids of the subject-less refusals the node or its owner signed, sorted) | ("ask", questions, pasts). The node's part: the same for every
    arriving row, read over the rows of its own questions alone; a caller keeps it until a row it read changes."""
    mine = set()
    while True:
        W = World(got, only=mine)
        wants = node_wants(W, node, facts)
        new = {q for q in wants if q in got} - mine
        if not new:
            break
        mine |= new
    miss = _missing(W, wants)
    if miss:
        return ("ask", miss, [])
    if not W.ans(("Refusals", node)):
        return ("ready", [], frozenset(mine), [])
    pasts = W.settle()
    if pasts and "skip_prepare_pasts" not in MUT:
        return ("ask", [], pasts)
    if W.waited() is not None:
        return ("waits", W.waited())
    refs, un = W.evaluate(lambda S: (RP.refusals(S, node), RP.unstated_all(S, node)))
    return ("ready", refs, frozenset(mine), un)


def unreadable_wait(node, row, facts, got, refusals=True):
    """Rule 4: the store lists, beside an answer, the rows whose signer is proven and whose past is not all held, each with its signers. One
    counts only where the key the question asks about signed it itself: for Seats, Owners and KeyRows of the arriving row's signer, that row waits on it;
    for Refusals, where the node or a key of its live owner signed it, every row waits. In every other question it is absent.
    (A proof that the row is taken whatever they say is not read here: such a row waits.) -> ("waits", id) | None."""
    if "unreadable_unread" in MUT:
        return None
    keys = None
    for k, v in sorted(got.items(), key=lambda x: str(x[0])):
        if k[0] != "unreadable" or not v:
            continue
        q = k[1]
        if q[0] in ("Seats", "Owners", "KeyRows") and q[1] == row["signer"]:
            hit = [i for i, sg in v if q[1] in sg]
            if hit:
                return ("waits", min(hit))
        elif q[0] == "Refusals" and q[1] == node and refusals:
            if keys is None:
                keys = {node}
                S = World(got, node=node).state()
                o = ST.live_owner(S, node)
                keys |= ({o} | set(ST.person_keys(S, o))) if o is not None else set()
            hit = [i for i, sg in v if keys & set(sg)]
            if hit:
                return ("waits", min(hit))
    return None


def step(node, row, facts, got, concluded=True):
    """-> ("answer", ("taken",) | ("not_taken", id) | ("waits", id)) | ("ask", questions, pasts)."""
    if not concluded and "unconcluded_waits" in MUT:                       # (planted: the old reading, a row not concluded waits on itself)
        return ("answer", ("waits", row["id"]))
    w = unreadable_wait(node, row, facts, got, refusals=False)
    if w is not None:
        return ("answer", w)
    p = prepare(node, facts, got)
    if p[0] == "ask":
        return p[:3] if len(p) > 2 else p
    if p[0] == "waits":
        return ("answer", ("waits", p[1]))
    refs = p[1]
    w = unreadable_wait(node, row, facts, got)                  # (again: the node's owner is read by now)
    if w is not None:
        return ("answer", w)
    W = World(got, row, concluded, node=node)
    u = next((i for i in p[3] if i != row["id"]), None) if "subject_unset_unread" not in MUT else None   # kept by prepare: no reading per row
    if u is not None:                                           # a refusal that states no subject: no row is taken until it does
        return ("answer", ("waits", u))
    if not refs:
        return ("answer", ("taken",))
    peers = sorted({q for _, q in refs})
    wants = []
    t = W.rows[row["id"]]
    pw = _missing(W, placement_wants(W, facts, t))
    if pw:
        return ("ask", pw, [])
    if "skip_step_placement" not in MUT and not placed(W, node, facts, t, peers):
        return ("answer", ("taken",))
    W.targets.add(row["id"])
    wants += target_wants(W, node, facts, t, peers)
    miss = _missing(W, wants)
    if miss:
        return ("ask", miss, [])
    pasts = W.settle()                       # only here: the row may be from a refused peer (an ordinary message answered above asks none)
    if pasts and "skip_step_pasts" not in MUT:
        return ("ask", [], pasts)
    if W.waited(row) is not None:            # the store's contract: a given row's past is complete, a gap is only the arriving row's
        return ("answer", ("waits", W.waited(row)))
    res = W.evaluate(lambda S: RP.take(S, node, row["id"], facts), node, refs)
    if res[0] == "waits" and res[1] == RP._room(row) and row.get("group"):       # a wait on a room names its group id
        res = ("waits", row["group"])
    return ("answer", res)


def _prepared_world(got, mine):
    return World(got, only=mine)


STRUCT_KINDS = ("offer", "unseat", "proposal", "open", "accept", "decline", "resignation", "answer", "cosign", "landing", "receipt", "ballot",
                "withdraw", "rec", "revoke")


def touched_by(q, r):
    """May row r, landing or erased, change the answer to question q. The store drops a kept answer by it: it may say yes too often, never
    no wrongly. Each is the question's own lookup fields against the row's. (A past answer between held rows never changes.)"""
    k = q[0]
    if "touched_never_" + k in MUT:                              # (a planted break: this question is never touched)
        return False
    if k == "Refusals":
        return r.get("family") in (RP.REFUSAL, RP.ADMISSION) and (q[1] in tuple(r.get("subjects", ())) or not tuple(r.get("subjects", ())))
    if k == "Row":
        return r["id"] == q[1]
    if k == "Ends":
        return r["kind"] == "withdraw" and r.get("target") == q[1]
    if k == "Owners":
        return ST.is_binding(r) and r.get("obj") == q[1]
    if k == "Seats":
        to = r.get("to", ())
        return r["kind"] in ("offer", "unseat") and (q[1] in ((to,) if isinstance(to, str) else tuple(to)) or r.get("obj") == q[1])
    if k in ("Roster", "RoomRoster"):
        return r.get("group") == q[1]
    if k == "NamersIn":
        return r["kind"] in q[3] and (q[1] in (r.get("of"), r.get("answers"), r.get("target")) or q[1] in r["names"])
    if k == "IsNamed":
        return q[1] in r["names"] or touched_known(r)
    if k == "KeyRows":
        return r["kind"] in ("rec", "revoke") and q[1] in (r.get("key"), r.get("succ_of"))
    if k == "Contacts":
        return ST.is_binding(r) and q[1] in tuple(r.get("to", ())) and r.get("for_key") is not None
    return False


def touched_known(r):
    """May row r change who the node knows (any part): a row of the structure the parts read."""
    return r["kind"] in STRUCT_KINDS or ST.is_binding(r)


def bytes_of(digest, answers):
    """1.4. `answers`: the step's answer for each held row that commits to the digest ({row id: take-result}). Any taken: served; else the least
    wait; else refused by the least refusal; no such row: waits on the digest."""
    if not answers:
        return ("waits", digest)
    got = list(answers.values())
    if any(g[0] == "taken" for g in got):
        return ("taken",)
    if any(g[0] == "waits" for g in got):
        return ("waits", min(g[1] for g in got if g[0] == "waits"))
    return ("refused", min(g[1] for g in got))


def claim(node, facts, got, who):
    p = prepare(node, facts, got)
    if p[0] != "ready":
        return p if p[0] == "ask" else ("answer", ("waits", p[1]))
    return ("answer", World(got, only=p[2]).evaluate(lambda S: RP.returns_room_key(S, node, who), node, p[1]))


def yes(node, facts, got, person):
    p = prepare(node, facts, got)
    if p[0] != "ready":
        return p if p[0] == "ask" else ("answer", ("waits", p[1]))
    return ("answer", World(got, only=p[2]).evaluate(lambda S: RP.yes_stands(S, node, person), node, p[1]))
