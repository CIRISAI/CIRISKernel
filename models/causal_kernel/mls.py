"""
mls.py: the leaves of a room's MLS group (CC 5.1, CC 5.4.4, `mls:leaf_vouch`); the Rust twin is `mls`
(`leaf_vouch_live`, `members_at`, `delta`).

MLS keys only addressing and live call media. A leaf is a seated member's DEVICE key, never a node key ("People, not
infrastructure, join a room"; "A node key is never a leaf"); its door is the `mls:leaf_vouch` check. A leaf ends when
its device key's occurrence is revoked, its seat ends, or its vouch lapses or is withdrawn.

Rows (dicts): a vouch `{kind: "leaf_vouch", signer: the device key, member: its author (the person), room, valid_from,
valid_until}` (the entry's blinded `leaf_key` and `suite` are the door's, read from the presentation, not here); a
withdrawal `{kind: "leaf_withdraw", signer, target: the vouch}`. Read over the CONCLUDED rows only.

    live vouch    concluded, for the room asked, its term covering the instant (`valid_from <= t < valid_until`, both
                  required: a vouch stating no end, or no instant to read it at, is not live), its device key one of the
                  member's live keys (seat.person_keys: "under a key that is not the member's" is `leaf_vouch_not_by_member`),
                  the device key not revoked (seat.key_revoked, the one reading), not withdrawn (withdraws.admits, the one
                  reading: rule 1 the signer, rule 2 the member the vouch names), not superseded: a later vouch of the same
                  device for the same room that has it in its causal past replaces it, and a newer vouch that is itself
                  withdrawn or lapsed still replaces it (fail closed; no instant decides). Two concurrent vouches of one
                  device are BOTH live and both are reported: no rank.
    M10 (2026-12-04): `mls:commit`, `mls:key_package`, `mls:welcome` and `mls:leaf_vouch` rows signed by a self-roster key that is
                  not the roster's genesis key name in `refs.also.voice` the newest head of that self's key roster in which the
                  signing key is seated; the vouch's `names` carry it here. members_for_commit reads each vouch's member-to-device
                  link in the VOUCH's own causal past, through seat.author_person_at (M10.5: an end of the device's voice the reader
                  holds that does not reach the vouch ends the link); evictions of the device and revocations stay read in the
                  Commit's past. Plant vouch_link_in_head_past.
    A device added back (CC 3.3.6.4, ruled 2026-12-18): an eviction of the device's key ends every leaf, vouch and KeyPackage of it
                  from before the return (M10.5). A vouch or a KeyPackage of the key stands only where every eviction held (the Commit's
                  past for a Commit, the head's for members_at, everything held for service) is behind a standing return in THAT
                  ROW'S OWN PAST, the return having the eviction in its own past (seat.key_evicted_at; a return beside the eviction, or
                  before it, re-seats nothing). A row without the seating head in its past is never a leaf and is not served; a new
                  key for the device needs none of this. Plants evicted_by_whole_key, served_by_whole_key (and seat's evicted_whole_key,
                  later_eviction_reseated).
    members_for_commit  the leaves a Commit's tree may hold (CC 5.1: "A Commit does not name vouches ... The vouch is the
                  leaf's door, checked by whoever reads the tree"; it cannot be a cited row, a room's node never being served
                  a row placed at `self`): members_at, except the vouches are those HELD, not those in the Commit's past.
                  M11'' (2026-12-05): an END of a vouch, its withdrawal or a later vouch of the same device that replaces it,
                  binds a Commit only where the end is in the Commit's causal past (a Commit with the end in its past stands
                  only where its tree does not carry that leaf under that vouch; one without it is untouched); the
                  withdrawal is placed at the room's scope, one per room, and a committer names it under `refs.also.cites`;
                  a Commit that names a Commit with it in its past has it in its own; no `trusted_through` on it. A term's
                  lapse stays read at the Commit's own `asserted_at`. A vouch counts where it is live for the room at the
                  Commit's own `asserted_at` and its member is seated at the head. Seats, removals and revocations stay read in the past
                  of the head. Monotone in the held vouches' liveness only as members_at is; inputs only.
    members_at    the leaves at a roster head: the device keys with a live vouch whose member is seated at that head
                  (seat.members_at_row, by person: seat.as_persons), read over the head row's own concluded past and at
                  the head row's own `asserted_at`; never a node key (a key holding a `node` seat over the room, whether
                  as member or as device).
    delta         the leaves added and removed between two heads; from None is the empty group.

Planted breaks (MUT), each must change a case of check_mls.py:
    node_leaf               a node key is a leaf
    evicted_by_whole_key    any eviction of the device held ends its leaf, whatever return follows (CC 3.3.6.4)
    served_by_whole_key     any eviction of the device held ends its KeyPackage's service, whatever return follows
    vouch_link_in_head_past a Commit reads each vouch's member-to-device link in its own past, not in the vouch's (M10)
    link_ends_held          a held end of a device's key that is not in a Commit's past ends the leaf in that Commit's tree (0.6.20 to 0.16.0)
    vouch_unread            every device of every seated member is a leaf: no vouch read
    revocation_unread       a revoked device key stays a leaf
    withdraw_unread         a withdrawn vouch stays live
    supersede_unread        a superseded vouch stays live
    term_unread             a lapsed (or not yet begun) vouch stays live
    seat_unread             a member not seated at the head keeps its devices as leaves
    not_by_member_unread    a vouch under a key that is not the member's counts
    delta_drops_removal     delta reports no removal

The Commit readings (CC 5.1; the Constitution's formal/mls_commit model, rule 2026-12-01, the text is owed), over rows
`{kind: "commit", head: the roster head it realises (refs.head), prev: the Commit it extends (refs.prev, None on the
first epoch), further: the other branches it names (refs.further_prev), cites: the KeyPackages it spends
(refs.also.cites), leaves: the device keys its tree holds once applied (the caller's reading of the group; None where it
states none)}` and `{kind: "key_package"}`. A Commit is authored, never counted; the Rust twin is `mls::commit_head`,
`mls::commit_delta`, `mls::branch_standing`, `mls::key_package_spent_by`.

    stands        a Commit STANDS where every row it cites (head, prev, further) is held, every Commit it names stands, it
                  states a roster head and its tree (none stated: it does not stand, so it spends no KeyPackage), and its
                  tree holds no leaf that is not a leaf at its roster head (members_for_commit of the Commit row): it realises every removal concluded in the past of its head. A cited row
                  not held is a wait, never a no.
    commit_head   over the Commits the caller names: the standing Commits no standing Commit names (prev or further).
                  ("empty",) where none stands (the group's first epoch is the head), ("one", id), ("fork", [ids]): two
                  Commits on one predecessor are both branches until a later Commit names both; no instant, arrival order or
                  digest picks. A Commit with an unheld name (head, prev, further, a cite) does not stand and is no
                  candidate (RULE.md: "simply does not stand until that arrives"; no one's Commit freezes the head).
                  ("wait", least id) only where none stands and one waits; ("empty",) where none stands and none waits.
    commit_delta  the leaves added and removed from the Commit it extends to the Commit (delta; from None on the first).
    branch_standing  whether the Commit stands: a call key is derived only from a standing branch.
    key_package_spent_by  the standing Commits that cite the KeyPackage (consume-once): spent when not empty. A waiting
                  Commit does not spend. M12: a KeyPackage row stating `last_resort: True` is never spent: several standing
                  Commits may cite it. key_package_served: an ordinary KeyPackage is served while unspent; a last-resort one
                  only while no other held KeyPackage of its signer is unspent among the Commits read.

Planted breaks of the Commit readings (MUT), each must change a case of check_commit.py (the first seven are the TLA
model's mutations):
    rank_by_arrival         a fork keeps the Commit first in the rows' order
    rank_by_instant         a fork keeps the Commit of the earliest instant
    rank_by_digest          a fork keeps the Commit of the least digest
    skip_removal            a Commit stands without realising the removals concluded in its head's past
    key_from_held           a call key may be derived from a held Commit that does not stand
    names_need_not_stand    a Commit stands on Commits it names that do not
    join_reads_prev_only    a deciding Commit shadows only its prev: the other branch stays a head
    spent_by_held           a KeyPackage is spent by any held Commit that cites it
    welcome_reads_ancestry  a Welcome counts only where its Commit stands by the full reading (M13)
    welcome_kp_unread       a Welcome counts without a KeyPackage of the joiner cited by the Commit (M13)
    start_reads_ancestry    a start does not stop the recursion: its own ancestors are read (M13)
    start_shadows           a Commit that stands only as a start shadows the Commits it names (M13')
    member_starts           a counting Welcome makes a start though the reader reads a Commit of its group standing (M13')
    joiner_by_full_reading  arm (a) is "no held Commit of C's group stands by the full reading" (the first form)
    joiner_reads_heads      arm (a) is "no head of the reader's full reading of the group carries a leaf of the reader"
    joiner_founder_unread   arm (a) does not read the Commits the reader signed
    joiner_ack_unread       arm (a) does not read the rows the reader signed after a Commit citing its KeyPackage
    ack_unread              arm (c), the reader's ack of C, is not read
    asked_unread            arm (b), the ask, is not read
    asked_any_signer        an ask by any signer counts
    asked_reused            (b1) counts only Commits that stand fully: one ask serves a second re-add in C's past
    asked_answer_by_full_only  (b1) counts only Commits in C's past
    asked_own_row_unread    (b3) is not read
    asked_own_row_standing  (b3) counts only rows that stand by the full reading
    asked_acceptance_unread an acceptance is no ask
    start_free              any Commit that stands alone is taken as a start (M13)
    last_resort_always_served  a last-resort KeyPackage is served though another KeyPackage of its device is unspent (M12)
    last_resort_spent       a KeyPackage stating `last_resort` is spent like any other (M12)
    wait_unread             none standing and one waiting reads as no head instead of a wait
    wait_blocks_all         one waiting Commit makes the whole head a wait (the first reading of this lane)
    vouch_in_past_only      a Commit's vouches are read only in its causal past (0.6.11)
    withdrawn_vouch_counts  a held withdrawal of a vouch is not read on the Commit path
    vouch_end_held_whole    a Commit reads the ends of a vouch over the whole held set, not its own past (as 0.6.12 to 0.6.20)
    vouch_end_unread        a Commit reads no end of a vouch: neither a withdrawal nor a replacement
    other_room_vouch        a vouch for another room counts on the Commit path

M2, a room's MLS group and suite change (CC rulings M4 to M6; the Rust twin is `mls::branch_standing`, `welcome_counts`; always applied there). Inputs only. A roster head
version row states `mls: {gen: int, suite: int}` or has no `mls`; a Commit row states `mls: {gen, suite}` or none, and an
optional `call` (an opaque string: the id of the call the host minted; absent is the room's chat group; NOT a name, it
never makes a Commit wait); a `key_package` row states `suite` (M9, required) and a Commit may carry `tree: bool` (its `evidence_refs` names the tree blob; admitted only under S1). A higher gen is the successor group, so "a
different group" is a different gen. S0 = 77, S1 = 0xF04D (61517). Read only where the Commit's head row states `mls` or
the Commit does (the gate; old rows state neither, so every reading above is untouched). `stands` adds, after the checks
above:
    (a)  a Commit stands only where its `mls` (gen and suite) equals its head version's; no `mls` on the Commit or on the
         head: it does not stand
    (b)  successor end: a held concluded roster head H2 with the Commit's head in its past and another gen: the Commit
         stands only if it is in H2's causal past (a reader not holding H2 reads it as before)
    (c)  a version's gen is never lower than a gen in its own past
    (d)  a version states only S0 or S1; S0 where a version in its past states S1 is refused (no going back); the same
         gen as a version in its past requires the same suite (no suite change in place). An ill-formed head: no Commit on it
    (11) two held versions from one fork point, neither in the other's past, of a different gen or suite: a Commit of either
         waits for a held version that descends from both: ("wait", the least of the lesser ids of such pairs); never one picked
    prev and further Commits must state the same gen and the same `call` (absent equals absent); every KeyPackage it cites states a `suite` equal to the Commit's `mls.suite` (M9; none stated: the Commit does not stand);
    key_package_spent_by counts only those Commits.
    welcome_counts  `{kind: "welcome", signer, sub, cites: commit id}` counts only where the cited Commit stands (its
                  waits propagate), the Welcome's signer is the Commit's signer, `sub` is seated at the head the
                  Commit names (seat.members_at_row of the Commit row), and a Commit of S1 names its tree (`tree`).
Planted breaks (MUT), each must change a case of check_commit.py Part 6:
    commit_mls_unread (the whole equality of (a))  group_unread (gen only)  suite_unread (suite only)
    end_by_own_past_only  cross_group_prev (the call comparison)  group_reused  concurrent_successor_picks  suite_back
    suite_in_place  welcome_any_signer  welcome_joiner_unseated  key_package_suite_unread  welcome_tree_unread
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import causal_kernel as CK  # noqa: E402
import seat as ST  # noqa: E402
import withdraws as WD  # noqa: E402

MUT = set()
S0, S1 = 77, 0xF04D        # M2: the present suite and its one successor (61517); no other suite is allowed


def vouch(id, device, member, room, vf, vu, names=()):
    """An `mls:leaf_vouch` by `device` for `member` in `room`, in force from `vf` until `vu`."""
    return CK.row(id, "leaf_vouch", device, tuple(names), member=member, room=room, valid_from=vf, valid_until=vu)


def withdraws(id, signer, target, names=()):
    """A `withdraws` of the vouch `target`."""
    return CK.row(id, "leaf_withdraw", signer, tuple(names) + ((target,) if target not in names else ()), target=target)


def _sub(S, row):
    """The concluded past of `row`, as a state of its own."""
    P = [q for q in S.Cs if q["id"] in S.anc[row]]
    return CK.State(P, {q["id"]: True for q in P})


def _withdrawn(S, v, only=None):
    """Whether the vouch v has an admitted withdrawal among S; `only` (a set of ids) limits it to the withdrawals in it."""
    t = WD.row(v["id"], v["signer"], subjects=(v["member"],) if v.get("member") is not None else (),
               family=WD.LEAF_VOUCH)
    return any(w["kind"] == "leaf_withdraw" and w.get("target") == v["id"] and (only is None or w["id"] in only)
               and WD.admits(WD.row(w["id"], w["signer"]), t, {})[0] == "admitted" for w in S.Cs)


def _link_person(S, V, v, d):
    """The person the device d vouches for by the vouch v, for a Commit whose past is S (CC 5.1): the authored-row reading (M10, M10.5) over the
    rows of the Commit's past and of the vouch's own past alone. The removal or revocation of a device's key, and a second list that names the key,
    end the link for a Commit only where they are in the Commit's past: the Commits before stand, whoever sent them, and the next takes the leaf
    out. V: the rows the vouch is held in. MUTATION link_ends_held: every end held is read (0.6.20 to 0.16.0)."""
    if "link_ends_held" in MUT: return ST.author_person_at(V, v, d)
    P = [q for q in V.Cs if q["id"] == v or q["id"] in V.anc[v] or q["id"] in S.C]
    return ST.author_person_at(CK.State(P, {q["id"]: True for q in P}), v, d)


def _evicted_for(S, V, rid, d):
    """The device key d is ended for the row `rid` (a vouch or a KeyPackage, held in V) by an eviction held in S (CC 3.3.6.4: a
    return stands for the row only where it is in the row's own past, after that eviction). S is the past the eviction is read
    in (a Commit's, or the head's); V the rows the row is read in. MUTATION evicted_by_whole_key: any eviction in S ends the key."""
    evs = ST.key_list_ends(S, d)
    if "evicted_by_whole_key" in MUT: return bool(evs)
    return ST.key_evicted_at(V, rid, d, evs)


def _seated(S, room, roster):
    """(persons, machines, nodes): who the keys of `roster` hold their seats for over the concluded state S: the persons, each by name, and the keys a room has
    seated as machines, each its own. A node's seat reads nobody in.
    A MACHINE'S SEAT IS THE KEY'S OWN. An agent's key is seated "in a scope of its own" (CC 4.5.4), and of a vouch "the signer is the member whose leaf it is"
    (CC 3.1.4). So the key that holds an `agent` seat, or a member's seat that is an agent's place (KEY_KIND.md 5a), is owed its leaf under its own name,
    whoever lists it, and no person is read in by that seat. A node's seat gives nobody a leaf (CC 3.1.4: "a node key never vouches"), so it reads no person in
    either. A key that also holds a member's seat in a person's place is read by the list for that seat, as every member's seat is. MUTATION
    machine_seat_by_list: the whole roster is read by the list (the lister of an agent's key was a person of the roster, and the key's own vouch not live)."""
    P = list(S.Cs)
    Q = ST.Seats(S)
    nodes = frozenset() if "node_leaf" in MUT else Q.holders(ST.NODE, room)
    if "machine_seat_by_list" in MUT: return ST.as_persons(roster, P, room), frozenset(), nodes
    machines = (Q.roster_keys(room, True) - Q.placed("member", room, "node")) & frozenset(roster)
    stay = Q.roster_keys(room, False)
    return ST.as_persons(frozenset(k for k in roster if k in stay or not (k in machines or k in nodes)), P, room), machines, nodes


def seated_before(S, room, heads, names=()):
    """Who a row naming the roster heads `heads`, and the rows `names` besides, reads as seated in `room`, asked BEFORE that row exists: (persons, agents), each
    sorted, or ("wait", id) for the least of them not held. Its past is those rows and what lies under them. What members_for_commit reads the members from once
    the row is there, by the same two steps: the roster at the heads (seat.roster_at_heads) and whose seats they are (_seated). MUTATION
    seated_by_heads_alone: the other rows it will name are not read, so somebody whose leaving is among them is still seated."""
    ids = tuple(heads) + (() if "seated_by_heads_alone" in MUT else tuple(names))
    lack = sorted(i for i in tuple(heads) + tuple(names) if i not in S.by)
    if lack: return ("wait", lack[0])
    under = set(ids).union(*(S.anc[i] for i in ids)) if ids else set()
    P = [q for q in S.Cs if q["id"] in under]
    persons, agents, _ = _seated(CK.State(P, {q["id"]: True for q in P}), room, ST.roster_at_heads(S, P, room, tuple(heads)))
    return sorted(persons), sorted(agents)


def leaves_before(S, room, heads, names, t):
    """The leaves a Commit that is not yet a row may carry, asked BEFORE it exists: a Commit naming the roster heads `heads` of `room` and the rows
    `names` besides, standing at the instant `t`. What members_for_commit reads once the row is there, by the same steps: the roster at the heads
    (seat.roster_at_heads), the vouches held and their ends read in the rows named and what lies under them. A sorted list of device keys, or
    ("wait", id) for the least of `heads` and `names` not held."""
    ids = tuple(heads) + tuple(names)
    lack = sorted(i for i in ids if i not in S.by)
    if lack: return ("wait", lack[0])
    under = set(ids).union(*(S.anc[i] for i in ids)) if ids else set()
    P = [q for q in S.Cs if q["id"] in under]
    sub = CK.State(P, {q["id"]: True for q in P})
    roster = ST.roster_at_heads(S, P, room, tuple(heads))
    return sorted(_live(sub, room, roster, t, V=S if "vouch_in_past_only" not in MUT else sub, commit=True))


def _live(S, room, roster, t, V=None, commit=False):
    """{device: ids of its live vouches} over the concluded state S, for the members `roster` counts as, at `t`. The seat
    side (persons, node seats, the device's keys, its revocation) is read over S; the vouches, their withdrawals and
    their ends (M11'': the withdrawal, a later vouch of the device) over V (default S): a Commit's tree reader presents the
    vouches it holds, and reads their ends only where they are in the Commit's past, S (`commit`). A vouch is live where
    `_refusals` finds no refusal of it: the door's reading and this one are one function."""
    if t is None:
        return {}
    V = S if V is None else V
    vs = [q for q in V.Cs if q["kind"] == "leaf_vouch"
          and (q.get("room") == room or (commit and "other_room_vouch" in MUT))]
    out = {}
    for v, why in _refusals(S, room, roster, t, V, commit, vs, first=True).items():
        if not why:
            out.setdefault(V.by[v]["signer"], set()).add(v)
    return out


# the ways a presented vouch is not in force for a leaf (CC 5.1, "The door of a leaf"); the door reads them in the order the text names the
# refusals, whichever of them hold
ABSENT, LAPSED, ENDED, NOT_BY_MEMBER = "absent", "lapsed", "ended", "not_by_member"


def _refusals(S, room, roster, t, V, commit, vs, first=False):
    """{vouch id: the set of reasons it is not live} for each vouch `vs` (rows held in V) over the concluded state S, for the members
    `roster` counts as, at `t`: ABSENT (no instant, no term, or not yet begun), LAPSED (its term is over),
    ENDED (its device key is revoked or evicted, it is withdrawn, or a later vouch of the device replaces it), NOT_BY_MEMBER (no member named, its member is not seated,
    a node's key, a key the room seated as a machine, a device that is not the member's). `first`: stop at the first, in the order these are read
    here (the liveness reading needs only whether there is one). Live is the empty set. The one reading `_live` and the door share."""
    P = list(S.Cs)
    persons, machines, nodes = _seated(S, room, roster)
    persons = persons | machines
    keys, out, was = {}, {}, {}
    # M11'': a Commit reads an END of a vouch (its withdrawal, its replacement) only where it is in the Commit's causal past
    past = None if commit and "vouch_end_held_whole" in MUT else ({q["id"] for q in P} if commit else None)
    for v in vs:
        why = out.setdefault(v["id"], set())
        if t is None:
            why.add(ABSENT)
            continue
        m, d = v.get("member"), v["signer"]
        if m is None or m in nodes or d in nodes:
            why.add(NOT_BY_MEMBER)
        elif m not in persons and "seat_unread" not in MUT:
            # door 4 (derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it, #328): what ends a vouch is
            # listed and closed (its term, its withdrawal in the Commit's past, the removal or revocation of a device's key); the end of a seat in the
            # room is not among them. A key of a person who holds no seat at the head the Commit names is a key that is not the member's.
            # MUTATION seat_end_is_ended: the reading before
            why.add(ENDED if "seat_end_is_ended" in MUT else NOT_BY_MEMBER)
        if first and why: continue
        vf, vu = v.get("valid_from"), v.get("valid_until")
        if "term_unread" not in MUT:
            if vf is None or vu is None or t < vf:
                why.add(ABSENT)
            elif not (vf <= t < vu):
                why.add(LAPSED)
        if first and why: continue
        if m is None:
            continue
        # the leaf of a machine's seat, vouched by that key under its own name: no person's list is read for it, neither a link nor an
        # eviction (a further key of an agent, vouched under the agent's name, is read by the agent's own list below, as before)
        own = m in machines and d == m
        # a key the room HAS seated as a machine is owed the room's keys by that seat alone and as itself: it is no device of a person there while the seat
        # stands, and owed nothing new once it has ended, also where the key itself holds a member's seat (KEY_IN_ROOM.md 6; CC 4.4.3.16 "a removed member
        # receives nothing new"). MUTATION ended_machine_leaf: once its seat has ended the key is read as a device of the person whose list names it
        if not own and "ended_machine_leaf" not in MUT:
            if d not in was: was[d] = ST.machine_here(P, P, room, d)
            if was[d]:
                why.add(NOT_BY_MEMBER)
                if first: continue
        if own:
            pass
        elif "not_by_member_unread" not in MUT and commit and "vouch_link_in_head_past" not in MUT:
            # M10: a Commit reads each vouch's member-to-device link in the VOUCH's own causal past (the device's self-roster
            # add is never in the Commit's past), through the authored-row reading (M10.5: a held end that does not reach
            # the vouch ends the link); an eviction of the device in the Commit's own past still removes the leaf
            # CC 3.3.6.4: an eviction of the device ends the leaf unless a standing return is in the VOUCH's own past
            if _link_person(S, V, v["id"], d) != m:
                why.add(NOT_BY_MEMBER)
            if _evicted_for(S, V, v["id"], d):
                why.add(ENDED)
        elif "not_by_member_unread" not in MUT:
            if m not in keys:
                if "revocation_unread" in MUT:
                    ST.MUT.add("person_end_unread")
                try:
                    keys[m] = ST.person_keys(S, m, ST.count_place(list(S.Cs), room))       # the room's own place (ONE_LIST.md)
                finally:
                    ST.MUT.discard("person_end_unread")
            if d not in keys[m]:
                why.add(NOT_BY_MEMBER)
            if _evicted_for(S, V, v["id"], d):
                why.add(ENDED)
        if first and why: continue
        if "revocation_unread" not in MUT and ST.key_revoked(P, d, t):
            why.add(ENDED)
        if "withdraw_unread" not in MUT and not (commit and ("withdrawn_vouch_counts" in MUT or "vouch_end_unread" in MUT)) \
                and _withdrawn(V, v, past):
            why.add(ENDED)
        if "supersede_unread" not in MUT and not (commit and "vouch_end_unread" in MUT) \
                and any(w["id"] != v["id"] and w["signer"] == d and v["id"] in V.anc[w["id"]]
                        and (past is None or w["id"] in past) for w in vs):
            why.add(ENDED)
    return out


def leaf_vouch_live(S, room, device, t):
    """The live vouches of `device` for `room` at instant `t`, over the whole concluded set S (sorted ids)."""
    return sorted(_live(S, room, ST.live_roster(S, room), t).get(device, ()))


def members_at(S, room, row):
    """The leaves of `room` at the roster head of the held row `row`: a sorted list of device keys, or ("wait", id)."""
    roster = ST.members_at_row(S, row, room)
    if isinstance(roster, tuple):
        return roster
    sub = _sub(S, row)
    t = S.by[row].get("asserted_at")
    if "vouch_unread" in MUT:
        P = list(sub.Cs)
        nodes = ST.Seats(sub).holders(ST.NODE, room)
        return sorted({d for p in ST.as_persons(roster, P, room) for d in ST.person_keys(sub, p, ST.count_place(list(sub.Cs), room))} - set(nodes))
    return sorted(_live(sub, room, roster, t))


def members_for_commit(S, room, commit):
    """The leaves a Commit's tree may hold: the device keys with a vouch HELD in S (not only in the Commit's past: "a Commit
    does not name vouches ... The vouch is the leaf's door, checked by whoever reads the tree") that is live for the room at
    the Commit's own `asserted_at`, whose member is seated at the Commit's roster head, the seats, the removals and the
    revocations read as `members_at` reads them (the head's past). A sorted list, or ("wait", id)."""
    roster = ST.members_at_row(S, commit, room)
    if isinstance(roster, tuple):
        return roster
    sub = _sub(S, commit)
    t = S.by[commit].get("asserted_at")
    return sorted(_live(sub, room, roster, t, V=S if "vouch_in_past_only" not in MUT else sub, commit=True))


def vouches_for_commit(S, room, commit):
    """members_for_commit with the vouches: each device a Commit's tree may hold, mapped to the sorted ids of the vouches it
    stands under (the same reading, `_live` with the Commit's past and every vouch held). Its keys are members_for_commit.
    A dict, or ("wait", id)."""
    roster = ST.members_at_row(S, commit, room)
    if isinstance(roster, tuple):
        return roster
    sub = _sub(S, commit)
    t = S.by[commit].get("asserted_at")
    live = _live(sub, room, roster, t, V=S if "vouch_in_past_only" not in MUT else sub, commit=True)
    return {d: sorted(v) for d, v in sorted(live.items())}


def delta(S, room, frm, to, at=None):
    """(adds, removes) between two heads, each sorted; `frm` None is the empty group; ("wait", id) as members_at (`at`
    reads the leaves of a head row: `members_for_commit` for Commits)."""
    at = at or members_at
    b = at(S, room, to)
    if isinstance(b, tuple):
        return b
    a = []
    if frm is not None:
        a = at(S, room, frm)
        if isinstance(a, tuple):
            return a
    adds, removes = sorted(set(b) - set(a)), sorted(set(a) - set(b))
    if "delta_drops_removal" in MUT:
        removes = []
    return (adds, removes)


# ---- the Commit readings -------------------------------------------------------------------------------------------
def _held(S, i):
    return i in S.by and bool(S.C.get(i))


def _names(r):
    return ([r["prev"]] if r.get("prev") is not None else []) + list(r.get("further") or ())


class _Stands:
    """Whether Commits stand over the concluded state S, memoised: ("wait", id), True or False."""

    def __init__(self, S, room):
        self.S, self.room, self.memo = S, room, {}

    def stands(self, i):
        if i in self.memo:
            return self.memo[i]
        S = self.S
        if not _held(S, i):
            return ("wait", i)
        r = S.by[i]
        if r["kind"] != "commit":
            return False
        self.memo[i] = False          # a cycle of fields (not of names) fails closed
        cited = list(r.get("head") or ()) + _names(r) + list(r.get("cites") or ())
        waits = sorted(x for x in cited if not _held(S, x))
        if waits:
            self.memo[i] = ("wait", waits[0])
            return self.memo[i]
        subs = [self.stands(n) for n in _names(r)]
        if "names_need_not_stand" in MUT:
            subs = [True for _ in subs]
        waits = sorted(x[1] for x in subs if isinstance(x, tuple))
        if waits:
            self.memo[i] = ("wait", waits[0])
        elif not all(x is True for x in subs):
            self.memo[i] = False
        else:
            self.memo[i] = self._core(i, r, True)
        return self.memo[i]

    def loose(self, i):
        """Standing as a reader reads it that holds the trees of only some Commits ("decided against", condition 1): as `stands`,
        except that a Commit stating NO tree is read by every check that needs none (held, a Commit, a head stated and held, its
        cited rows held, its mls its head version's, its names of its own group and themselves loosely standing); a tree that IS
        stated is held to `members_for_commit` as before. True, False or ("wait", id). MUTATIONS da_loose_tree_unread (a stated
        tree is not read), da_loose_head_unread (no head is no failure), da_loose_mls_unread (the mls and the group are not read)."""
        memo = self.__dict__.setdefault("_loose", {})
        if i in memo:
            return memo[i]
        S = self.S
        if not _held(S, i):
            return ("wait", i)
        r = S.by[i]
        if r["kind"] != "commit":
            return False
        memo[i] = False
        cited = list(r.get("head") or ()) + _names(r) + list(r.get("cites") or ())
        waits = sorted(x for x in cited if not _held(S, x))
        if waits:
            memo[i] = ("wait", waits[0])
            return memo[i]
        subs = [self.loose(n) for n in _names(r)]
        w = sorted(x[1] for x in subs if isinstance(x, tuple))
        if w:
            memo[i] = ("wait", w[0])
        elif not all(x is True for x in subs):
            memo[i] = False
        else:
            memo[i] = self._core(i, r, True, loose=True)
        return memo[i]

    def _core(self, i, r, with_names, loose=False):
        """The checks of one Commit read against its own tree (M13: `commit_stands_alone`), written once: it states a head and
        a tree, its tree holds no leaf that is not a leaf at its head, its mls is its head version's and well-formed, its
        cited KeyPackages state its suite. `with_names` adds what it reads of the Commits it names (gen and call)."""
        S = self.S
        if not r.get("head"):
            return bool(loose and "da_loose_head_unread" in MUT)
        if r.get("leaves") is None and not loose:
            return False
        if loose and (r.get("leaves") is None or "da_loose_tree_unread" in MUT):
            ok = True
        elif "skip_removal" in MUT:
            ok = True
        else:
            at = members_for_commit(S, self.room, i)
            ok = ("wait", at[1]) if isinstance(at, tuple) else set(r["leaves"]) <= set(at)
        if loose and "da_loose_mls_unread" in MUT:
            return ok
        return self._m2(i, r, with_names) if ok is True else ok

    def alone(self, i):
        """M13: whether the Commit `i` stands read against its own tree alone, never its prev or further: True, False or
        ("wait", id) (its head or a KeyPackage it cites not held)."""
        S = self.S
        if not _held(S, i):
            return ("wait", i)
        r = S.by[i]
        if r["kind"] != "commit":
            return False
        waits = sorted(x for x in list(r.get("head") or ()) + list(r.get("cites") or ()) if not _held(S, x))
        if waits:
            return ("wait", waits[0])
        return self._core(i, r, False)

    def names_ok(self, r):
        """The Commits a Commit names are of its own group: the same gen and the same call (absent equals absent)."""
        if "mls" not in r:
            return True
        for n in _names(r):
            nr = self.S.by[n]
            if "mls" not in nr or nr["mls"]["gen"] != r["mls"]["gen"]:
                return False
            if "cross_group_prev" not in MUT and nr.get("call") != r.get("call"):
                return False
        return True

    def _version_below(self, heads):
        """The roster version beneath the heads, each a membership row (an admission, a removal, a leaving): it states no `mls` and
        names one head, and a Commit on it takes the group of the version its heads lead down to; everything else is read at
        the membership row itself. A version that states no `mls` ends the walk (None). Of several, the one in no other's
        past. MUTATIONS admission_head_unread: no walk; below_any_version: it passes a version that states none."""
        S, got = self.S, []
        if "admission_head_unread" in MUT:
            return None
        for x in heads:
            while "mls" not in S.by[x]:
                q = S.by[x]
                member = (q["kind"] in ("offer", "unseat", "withdraw") and q.get("scope") != "record") or "below_any_version" in MUT
                h = tuple(q.get("head") or ())
                if not member or len(h) != 1 or h[0] not in S.anc[x]:
                    return None
                x = h[0]
            got.append(x)
        return next((S.by[v] for v in got if not any(o != v and v in S.anc[o] for o in got)), None)

    def _m2(self, i, r, with_names=True):
        """M2 (a room's MLS group and suite change). Read where the Commit's head row states `mls` or the Commit does
        (an old row states neither: untouched). True, False or ("wait", id)."""
        S = self.S
        hr = next((S.by[x] for x in r["head"] if "mls" in S.by[x]), None) or self._version_below(r["head"]) or S.by[r["head"][0]]
        if "mls" not in hr and "mls" not in r:
            return True
        if "mls" not in hr or "mls" not in r:
            return False
        mv, cv, h = hr["mls"], r["mls"], hr["id"]
        heads = [x for x in S.Cs if "mls" in x and x["kind"] not in ("commit", "key_package")]
        past = lambda a, b: a in S.anc[b]
        if "commit_mls_unread" not in MUT:
            if "group_unread" not in MUT and cv["gen"] != mv["gen"]:
                return False
            if "suite_unread" not in MUT and cv["suite"] != mv["suite"]:
                return False
        # a version that is ill-formed: no Commit on it stands (c, d)
        st = mv["suite"]
        if st not in (S0, S1):
            return False
        for p in (x for x in heads if past(x["id"], h)):
            pv = p["mls"]
            if "group_reused" not in MUT and pv["gen"] > mv["gen"]:
                return False
            if "suite_back" not in MUT and st == S0 and pv["suite"] == S1:
                return False
            if "suite_in_place" not in MUT and pv["gen"] == mv["gen"] and pv["suite"] != st:
                return False
        # prev and further are Commits of its own group: the same gen and the same call (absent equals absent)
        if with_names and not self.names_ok(r):
            return False
        # (the rule is about KeyPackages: a withdrawal the Commit follows is cited too and states no suite; MUTATION
        # cited_any_row: read of every cited row)
        if not all(_kp_matches(S.by[k], r) for k in r.get("cites") or ()
                   if S.by[k]["kind"] == "key_package" or "cited_any_row" in MUT):
            return False
        # two concurrent successors (gen or suite differ, neither in the other's past, one fork point): a Commit of either
        # waits, the least id of the lesser of such pairs
        waits = []
        for a in heads:
            for b in heads:
                if a["id"] >= b["id"] or a["mls"] == b["mls"]:
                    continue
                if past(a["id"], b["id"]) or past(b["id"], a["id"]):
                    continue
                if not any(past(p["id"], a["id"]) and past(p["id"], b["id"]) for p in heads):
                    continue
                if mv not in (a["mls"], b["mls"]):
                    continue
                if any(past(a["id"], j["id"]) and past(b["id"], j["id"]) for j in heads):
                    continue
                waits.append(a["id"])
        if waits and "concurrent_successor_picks" not in MUT:
            return ("wait", min(waits))
        # a successor group ends the Commits of the group it leaves: only those in its past stand (b)
        for h2 in heads:
            if past(h, h2["id"]) and h2["mls"]["gen"] != mv["gen"]:
                if "end_by_own_past_only" in MUT:
                    if past(h2["id"], i):
                        return False
                elif not past(i, h2["id"]):
                    return False
        return True


def _kp_matches(kp, r):
    """M9: a KeyPackage states its `suite` (required); it is of the Commit only where that equals the Commit's `mls.suite`.
    One stating no suite is of no Commit."""
    return "mls" not in r or "key_package_suite_unread" in MUT or (kp.get("suite") is not None and kp["suite"] == r["mls"]["suite"])


def branch_standing(S, room, commit):
    """True or False whether `commit` stands, or ("wait", id)."""
    if "key_from_held" in MUT and _held(S, commit) and S.by[commit]["kind"] == "commit":
        return True
    return _Stands(S, room).stands(commit)


def commit_stands_alone(S, room, commit):
    """M13: whether the Commit stands read against its own tree, with no ancestry (never its prev or further): it is held and
    a Commit, states its mls and a tree, its mls is its head version's (well-formed), its tree is a subset of
    members_for_commit, its cited KeyPackages state its suite. True, False or ("wait", id): its head or a KeyPackage it cites
    not held. The full reading (branch_standing) is: every Commit it names stands AND this."""
    return _Stands(S, room).alone(commit)


def commit_head(S, room, commits):
    """The heads of the Commits `commits` names: ("empty",), ("one", id), ("fork", [ids]) or ("wait", id). A Commit that
    waits on a name (or is not held) is no candidate; ("wait", least id) only where none stands and one waits."""
    return _head(S, commits, _Stands(S, room).stands)


def _head(S, commits, stands, only_start=lambda i: False):
    res = {i: stands(i) for i in commits}
    waits = sorted(r[1] for r in res.values() if isinstance(r, tuple))
    if waits and "wait_blocks_all" in MUT:
        return ("wait", waits[0])
    up = sorted(i for i, r in res.items() if r is True)
    shadowed = set()
    for i in up:
        r = S.by[i]
        if only_start(i) and "start_shadows" not in MUT:
            continue              # M13': a Commit that stands only as a start shadows none of the Commits it names
        shadowed |= {r["prev"]} if "join_reads_prev_only" in MUT else set(_names(r))
    heads = [i for i in up if i not in shadowed]
    if len(heads) > 1:
        rows = [r["id"] for r in S.rows]
        if "rank_by_arrival" in MUT:
            heads = [min(heads, key=rows.index)]
        elif "rank_by_instant" in MUT:
            heads = [min(heads, key=lambda i: S.by[i].get("asserted_at"))]
        elif "rank_by_digest" in MUT:
            heads = [min(heads, key=lambda i: S.by[i].get("digest"))]
    if not heads:
        if waits and "wait_unread" not in MUT:
            return ("wait", waits[0])
        return ("empty",)
    return ("one", heads[0]) if len(heads) == 1 else ("fork", heads)


def commit_delta(S, room, commit):
    """The leaves added and removed from the Commit `commit` extends to `commit`: (adds, removes), or ("wait", id)."""
    if not _held(S, commit) or S.by[commit]["kind"] != "commit":
        return ("wait", commit)
    return delta(S, room, S.by[commit].get("prev"), commit, members_for_commit)


def key_package_spent_by(S, room, commits, package):
    """The sorted standing Commits among `commits` that cite `package`; a Commit not held or waiting does not spend."""
    if package in S.by and S.by[package].get("last_resort") is True and "last_resort_spent" not in MUT:
        return []        # M12: a last-resort KeyPackage is never spent
    st = _Stands(S, room)
    out = []
    for i in sorted(commits):
        if not _held(S, i):
            continue
        r = S.by[i]
        if r["kind"] != "commit" or package not in (r.get("cites") or ()):
            continue
        if package in S.by and not _kp_matches(S.by[package], r):
            continue
        if "spent_by_held" in MUT or st.stands(i) is True:
            out.append(i)
    return out


def key_package_served(S, room, commits, package):
    """M12: whether a store serves the KeyPackage `package`: it is held and a KeyPackage, and an ordinary one is served while
    it is unspent and its signer (the device) has not been removed or revoked; a last-resort one (`last_resort: True`) is served only while no other held KeyPackage of its signer (the
    device) is unspent among `commits`."""
    if not _held(S, package) or S.by[package]["kind"] != "key_package":
        return False
    r = S.by[package]
    # a device that is off its person's list, or whose key is revoked, is added to no group: its KeyPackages stop serving
    # (MUTATION ended_device_served)
    # CC 3.3.6.4: a KeyPackage is served for a key that was evicted only where, in the KeyPackage's own past, a standing return
    # follows every eviction held (key_evicted_at); MUTATION served_by_whole_key: any eviction held ends the key whatever follows
    ev = bool(ST.key_evictions(S, r["signer"])) if "served_by_whole_key" in MUT else ST.key_evicted_at(S, package, r["signer"])
    if "ended_device_served" not in MUT and (ev or ST.key_revoked(list(S.Cs), r["signer"])):
        return False
    if r.get("last_resort") is not True:
        return not key_package_spent_by(S, room, commits, package)
    if "last_resort_always_served" in MUT:
        return True
    return all(key_package_spent_by(S, room, commits, q["id"]) for q in S.Cs
               if q["kind"] == "key_package" and q["id"] != package and q["signer"] == r["signer"])


def welcome_counts(S, room, welcome):
    """Whether a Welcome counts: True, False or ("wait", id). Reads the row `{kind: "welcome", signer, sub, cites: the
    Commit id}`; the cited Commit's `signer` and `head` and whether it stands (_Stands, its waits propagated); and the
    roster at the Commit's head (seat.members_at_row) for `sub`. Counts only where the cited Commit stands, the Welcome's
    signer is the Commit's signer, `sub` is a MEMBER seated at the Commit's head, and the Commit spends a KeyPackage of that
    member signed under any of its live device keys (CC 5.1; `_welcome_devices`)."""
    r = _welcome_devices(S, room, welcome)
    return r if isinstance(r, tuple) else bool(r)


def _welcome_devices(S, room, welcome):
    """The device keys that serve the Welcome (CC 5.1): the signers of the KeyPackages the cited Commit spends that are live
    devices of the Welcome's member `sub` (the member's first key or a later one; a key that is not a live device of the member
    does not serve; a device is not itself a member). The member-to-device link is read as a vouch's is (M10, `_live`): in the
    KeyPackage row's own causal past (author_person_at), an eviction or a revocation of the device in the Commit's causal
    past ending it. A sorted list (empty: the Welcome does not count), or ("wait", id)."""
    if not _held(S, welcome):
        return ("wait", welcome)
    w = S.by[welcome]
    if w["kind"] != "welcome" or w.get("cites") is None:
        return []
    c = w["cites"]
    st = _Stands(S, room)
    st = st.stands(c) if "welcome_reads_ancestry" in MUT else st.alone(c)
    if st is not True:
        return st if isinstance(st, tuple) else []
    if "welcome_any_signer" not in MUT and w["signer"] != S.by[c]["signer"]:
        return []
    if ("welcome_tree_unread" not in MUT and S.by[c].get("mls", {}).get("suite") == S1 and not S.by[c].get("tree")):
        return []
    j = w.get("sub")
    if "welcome_joiner_unseated" not in MUT:
        at = ST.members_at_row(S, c, room)
        if isinstance(at, tuple):
            return at
        if j not in at:
            return []
    if "welcome_kp_unread" in MUT:
        return [j]
    sub = _sub(S, c)
    t = S.by[c].get("asserted_at")
    P = list(sub.Cs)
    out = set()
    for k in S.by[c].get("cites") or ():
        if k not in S.by or S.by[k]["kind"] != "key_package":
            continue
        d = S.by[k]["signer"]
        if "welcome_joiner_is_key" in MUT:                    # the joiner read as a key: the KeyPackage is signed by `sub`
            if d == j:
                out.add(d)
            continue
        # M10: the link in the KeyPackage's own past; an eviction or a revocation of the device in the Commit's past ends it
        if ST.author_person_at(S, k, d) != j or _evicted_for(sub, S, k, d) or ST.key_revoked(P, d, t):
            continue
        out.add(d)
    return sorted(out)


# ---- the joiner's reading (M13) ----------------------------------------------------------------------------------------
def _group(r):
    """The group a Commit belongs to: its mls.gen and its call (absent equals absent)."""
    return ((r.get("mls") or {}).get("gen"), r.get("call"))


class _Loose:
    """`_Stands.loose` under the name `stands`."""

    def __init__(self, base): self.stands = base.loose


class _ArmsCtx:
    """What the start arms read over S, found once per call: the Commits that stand by the full reading."""

    def __init__(self, S, room, me, ends=None):
        # `ends` (mls_ended.Ended): "stands" is read with the ends of the senders' leaves (CC 5.1), in the full reading and in the one that needs no tree
        full = _Stands(S, room)
        self.S, self.room, self.full, self.me = S, room, full, me
        self.loose = full.loose if ends is None else ends(S, room, _Loose(full)).stands
        if ends is not None: full = ends(S, room, full)
        self.commits = [r for r in S.Cs if r["kind"] == "commit"]
        self.standing = {r["id"] for r in self.commits if full.stands(r["id"]) is True}
        self.mine = [r for r in S.Cs if r["signer"] in me]                    # every held row signed by a key of `me` (by DEVICE)
        if "ack_by_person" in MUT:                                            # the break: every row of the reader's PERSON
            ps = {ST.author_person_at(S, r["id"], r["signer"]) or r["signer"] for r in self.mine}
            self.mine = [r for r in S.Cs if (ST.author_person_at(S, r["id"], r["signer"]) or r["signer"]) in ps]

    def once(self, key, build):
        """What is found once per call (the arms are asked for every counting Welcome): `build()` the first time, then the same."""
        memo = self.__dict__.setdefault("_once", {})
        if key not in memo:
            memo[key] = build()
        return memo[key]

    def reach(self, row):
        """The Commits a row of the device reaches by MLS rows naming each other ("an acknowledgement is read from MLS rows only"): a Commit reaches itself and its chain (prev, further_prev); a Welcome the Commit it cites; a KeyPackage (a join row, an ask) the
        Commits it names. No other row reaches any: not a message, a resignation, a grant or a roster row."""
        memo = self.__dict__.setdefault("_reach", {})
        i = row["id"]
        if i not in memo:
            S = self.S
            if row["kind"] == "commit":
                memo[i] = _chain(S, i)
            elif row["kind"] == "welcome":
                memo[i] = _chain(S, row["cites"]) if row.get("cites") in S.by else set()
            elif row["kind"] == "key_package":
                out = set()
                for n in row.get("names") or ():
                    if n in S.by and S.by[n]["kind"] == "commit":
                        out |= _chain(S, n)
                memo[i] = out
            else:
                memo[i] = set()
        return memo[i]

    def past_has(self, row, c):
        """Whether the row of the device acknowledges the Commit c, in arms (a), (b3) and (c): only where it NAMES c itself (`direct`): a join row's
        cited Commit, a Welcome's Commit, a Commit's own prev or further_prev; nothing is followed further. MUTATIONS ack_chain (followed through MLS
        rows naming each other, `reach`), ack_past_causal (the causal past: through a resignation's trusted_through, a roster head, any row)."""
        if "ack_past_causal" in MUT:
            return c in self.S.anc[row["id"]]
        if "ack_chain" in MUT:
            return self.chain_has(row, c)
        return c in self.direct(row)

    def chain_has(self, row, c):
        """The same for conditions 6 and 7: by the chain of MLS rows (`reach`), however far (MUTATION ack_past_causal: the causal past)."""
        if "ack_past_causal" in MUT:
            return c in self.S.anc[row["id"]]
        return c in self.reach(row) and c != row["id"]

    def direct(self, row):
        """The Commits a row of the device acknowledges by naming them (nothing followed further): a Commit its `prev` and `further_prev`, and, where the
        reader signed the Commit, every Commit on its `prev` line (not through `further_prev`); a Welcome the Commit it cites; a KeyPackage (a join row, an
        ask) the Commits it names. MUTATIONS ack_own_commit_off, ack_own_further."""
        S = self.S
        if row["kind"] == "commit":
            out = {n for n in _names(row) if n in S.by and S.by[n]["kind"] == "commit"}
            if row["signer"] in self.me and "ack_own_commit_off" not in MUT:
                # a Commit the reader signed acknowledges every Commit on its prev line: whoever signs one holds the group's state on that line
                c, seen = row.get("prev"), set()
                while c in S.by and S.by[c]["kind"] == "commit" and c not in seen:
                    seen.add(c)
                    out.add(c)
                    c = S.by[c].get("prev")
                if "ack_own_further" in MUT:                       # the break: followed through further_prev as well
                    for f in row.get("further") or ():
                        out |= _chain(S, f)
            return out
        if row["kind"] == "welcome":
            return {row["cites"]} if row.get("cites") in S.by else set()
        if row["kind"] == "key_package":
            return {n for n in row.get("names") or () if n in S.by and S.by[n]["kind"] == "commit"}
        return set()

    def cites_mine(self, x):
        """Whether the Commit x CITES a key_package row signed by a key of `me`."""
        return x["kind"] == "commit" and any(k in self.S.by and self.S.by[k]["kind"] == "key_package"
                                             and self.S.by[k]["signer"] in self.me for k in x.get("cites") or ())


def welcome_start_arms(S, room, me, w, ctx):
    """M13' ("a member is not a joiner", CC ruling pending, 2026-12-05): whether the counting Welcome `w` (for a key in `me`,
    citing the Commit C) makes a start: (a) OR (b) OR (c). (i) holds for every start.
    (a) Joiner. BOTH: the reader has signed no held Commit of C's group (same mls.gen, same call; this covers the founder);
        and the reader has signed no held row whose causal past (inclusive) holds a Commit of that group that CITES a
        key_package row signed by a key of `me` (it has never acknowledged a seat in the group).
    (b) Asked. C's causal past holds a row signed by `me` that is its membership:acceptance (placed as a row) of the seat at
        C's roster head, or its `withdraws` of its own mls:leaf_vouch for this room (no liveness is read); AND both of
        (b1) no Commit that CITES a key_package row signed by `me` has the ask in its own past, among the Commits that stand
        for the reader by the full reading or are in C's causal past (C excluded); and (b3) no held row signed by `me`
        (any family, standing or not) has the ask in its causal past.
    (c) Acknowledged. Some held row signed by a key of `me`, other than C, has C in its causal past (C itself not signed by
        `me`): the reader joined at C and has said so."""
    c = w["cites"]
    r = S.by[c]
    grp = _group(r)
    if "member_starts" in MUT:
        return True
    if "joiner_by_full_reading" in MUT:
        a = not any(_group(x) == grp for x in ctx.commits if x["id"] in ctx.standing)
    elif "joiner_reads_heads" in MUT:
        gid = [x["id"] for x in ctx.commits if _group(x) == grp]
        h = _head(S, gid, ctx.full.stands)
        heads = [h[1]] if h[0] == "one" else list(h[1]) if h[0] == "fork" else []
        a = not any(set(S.by[x].get("leaves") or ()) & me for x in heads)
    else:
        founder = "joiner_founder_unread" in MUT or not any(_group(x) == grp for x in ctx.commits if x["signer"] in me)
        acked = "joiner_ack_unread" in MUT or not any(
            any(z["kind"] == "commit" and _group(z) == grp and ctx.cites_mine(z)
                for z in ctx.commits if z["id"] == y["id"] or ctx.past_has(y, z["id"]))
            for y in ctx.mine)
        a = founder and acked
    if a:
        return True
    if "ack_unread" not in MUT and r["signer"] not in me and any(
            y["id"] != c and ctx.past_has(y, c)
            for y in ctx.mine):
        return True
    if "asked_unread" in MUT:
        return False
    anc = S.anc[c]
    for a in _asks(S, room, me, anc):
        if not _ask_answered(S, ctx, a, c, anc):
            return True
    return False


def _asks(S, room, me, within=None):
    """The asks of the reader `me` (A reader's start, "Asked"): its acceptance of a seat in the room, placed as a row, and its withdrawal of its own
    vouch for the room, a vouch whose term has ended as any other. Those rows held among `within` (a set of ids: the cited Commit's past; none: all).
    MUTATIONS asked_any_signer (an ask by any signer counts), asked_acceptance_unread (an acceptance is no ask)."""
    anyone = "asked_any_signer" in MUT
    asks = []
    for q in S.Cs:
        if (within is not None and q["id"] not in within) or not (anyone or q["signer"] in me):
            continue
        # an acceptance PLACED as a row (the acceptances the seat reading derives from an offer's cosigners, ids with "~", are not rows)
        if q["kind"] == "accept" and "~" not in q["id"] and "asked_acceptance_unread" not in MUT:
            asks.append(q["id"])
        elif q["kind"] == "leaf_withdraw":
            t = S.by.get(q.get("target"))
            if t and t["kind"] == "leaf_vouch" and t.get("room") == room and (anyone or t["signer"] in me):
                asks.append(q["id"])
    return asks


def _ask_answered(S, ctx, a, c=None, anc=frozenset()):
    """Whether the ask `a` is answered (A reader's start, "Asked"): (b1) a Commit that cites a KeyPackage row of the reader has it in its past, that Commit
    one that stands for the reader by the reading that uses no start or, where a Commit `c` is cited, one in the cited Commit's past (`anc`), C excluded;
    (b3) a Commit, Welcome or KeyPackage row the reader signed has it in its causal past. `c` none: an ask read beside no cited Commit, as a device
    reads its own (the duty of a device that withdrew). MUTATIONS asked_reused (b1 counts only Commits that stand fully), asked_answer_by_full_only (b1
    counts only Commits in C's past), asked_own_row_unread ((b3) is not read), asked_own_row_standing ((b3) counts only rows that stand by the
    full reading), ack_past_causal."""
    b1 = any(
        x["id"] != c and ctx.cites_mine(x) and a in S.anc[x["id"]]
        and ((x["id"] in anc and "asked_reused" not in MUT) or (x["id"] in ctx.standing and "asked_answer_by_full_only" not in MUT))
        for x in ctx.commits)
    b3 = "asked_own_row_unread" not in MUT and any(
        a in S.anc[y["id"]] and ("asked_own_row_standing" not in MUT or y["id"] in ctx.standing)
        and ("ack_past_causal" in MUT or y["kind"] in ("commit", "welcome", "key_package")) for y in ctx.mine)
    return b1 or b3


def welcome_starts(S, room, me, ends=None):
    """The starts for the reader holding the device keys `me` (a SET: the union over all of them): the Commits cited by a held
    Welcome whose Commit spends a KeyPackage signed by a key of `me`, that key a device serving the Welcome's member (CC 5.1:
    a Welcome for a sibling device of the same member gives no start; `_welcome_devices`), and which counts (a wait does not make a start) and for which
    `welcome_start_arms` holds. One pass over the held rows to find the candidate Welcomes; none: the empty set, and nothing
    more is read. The full standing of the held Commits is found once per call, only where a Welcome counts."""
    me = frozenset(me)

    def spends_mine(w):         # CC 5.1: the reader is a DEVICE; its Welcome's Commit spends a KeyPackage signed by a key of `me`
        return any(k in S.by and S.by[k]["kind"] == "key_package" and S.by[k]["signer"] in me
                   for k in (S.by.get(w["cites"]) or {}).get("cites") or ())

    def mine(w):
        d = _welcome_devices(S, room, w["id"])
        return not isinstance(d, tuple) and bool(set(d) & me)

    if "sibling_starts" in MUT:          # any counting Welcome of a Commit that spends a KeyPackage of `me` starts, serving it or not
        cands = [w for w in S.Cs if w["kind"] == "welcome" and w.get("cites") is not None and spends_mine(w)
                 and welcome_counts(S, room, w["id"]) is True]
    else:
        cands = [w for w in S.Cs if w["kind"] == "welcome" and w.get("cites") is not None and spends_mine(w) and mine(w)]
    if not cands:
        return set()
    ctx = _ArmsCtx(S, room, me, ends)
    ctx.cands = {w["cites"] for w in cands}
    base = {w["cites"] for w in cands if welcome_start_arms(S, room, me, w, ctx)}
    if "decided_against_off" in MUT:
        return base
    # "Decided against" (the fourth case): read over the starts of arms (a) to (c) ONLY, never over a start this case gives
    extra = {w["cites"] for w in cands if w["cites"] not in base and decided_against_arm(S, me, w, ctx, base)}
    return base | extra


def _chain(S, c):
    """The Commits in the past of the Commit `c` by `refs.prev` and `refs.further_prev` alone, `c` itself included, over the rows
    held (a name not held ends that path). Not the causal past: a KeyPackage row a Commit cites, or any other name, is not a link."""
    out, todo = set(), [c]
    while todo:
        i = todo.pop()
        if i in out or not _held(S, i) or S.by[i]["kind"] != "commit":
            continue
        out.add(i)
        todo += _names(S.by[i])
    return out


def decided_against_arm(S, me, w, ctx, starts):
    """Decided against (the fourth case of a reader's start, for calls and rooms alike). The counting Welcome `w`, citing the
    Commit Y, makes Y a start for the reader `me` where EVERY current start s of the reader is decided against: there is a
    Commit X for which ALL hold:
    (1) X stands by the reading with no start, read for a reader that may hold no tree of X or of its chain (`_Stands.loose`);
    (2) X names in `refs.further_prev` a Commit F that is s or has s in its past (by prev and further_prev);
    (3) the Commit P that X names in `refs.prev` is not s and does not have s in its past (same links);
    (4) Y is X or has X in its past (same links);
    (5) every roster head X names is a head Y names or is in the causal past of one.
    The reader's current starts: its starts of Y's group by arms (a) to (c), minus any that another of them has in its past; there
    must be one. A start this case gives is no `s` here, so a start it gives never changes whether anything stands.
    (6) Y is not X and spends a KeyPackage of the reader that has X in its causal past; (7) another person's row, seated at the head it
    names, has X in its causal past (Y counts). Marks da_ask_off (6), da_endorse_off (7), da_endorse_by_key, da_endorse_unseated.
    Marks: da_full_x (1, the first wording), da_x_not_standing (1, alone), da_further_unread (2), da_prev_unread (3), da_prev_exclusive (3 reads P != s only),
    da_cited_unrelated (4), da_head_unread (5), da_causal_past (links are the whole causal past), da_some_start (some current
    start), da_all_starts (every start, not only the current ones), da_further_start_only (2: F is s itself), da_group_unread
    (starts of every group), da_one_x (one X for every start)."""
    y = w["cites"]
    ry = S.by[y]
    grp = _group(ry)
    T = sorted(s for s in starts if "da_group_unread" in MUT or _group(S.by[s]) == grp)
    memo = {}

    def past(c):
        if c not in memo:
            memo[c] = ({c} | S.anc[c]) if "da_causal_past" in MUT else _chain(S, c)
        return memo[c]
    cur = T if "da_all_starts" in MUT else [s for s in T if not any(t != s and s in past(t) for t in T)]
    if "da_full_x" in MUT:                               # the first wording: X stands by the full reading, every tree read
        stands = lambda i: i in ctx.standing
    elif "da_x_not_standing" in MUT:                     # X stands alone
        stands = lambda i: ctx.full.alone(i) is True
    else:                                                # X and its chain stand by every check that needs no tree
        stands = lambda i: ctx.loose(i) is True
    xs = sorted(x["id"] for x in ctx.commits if stands(x["id"]))
    xs = [i for i in xs if "da_cited_unrelated" in MUT or i == y or i in past(y)]
    if "da_head_unread" not in MUT:
        xs = [i for i in xs if all(any(h == g or h in S.anc[g] for g in ry.get("head") or ()) for h in S.by[i].get("head") or ())]

    if "da_ask_off" not in MUT:
        # (6) Y is not X, and Y spends (cites) a KeyPackage of the reader that has X in its causal past: the reader's own ask, before Y
        kps = [k for k in ry.get("cites") or () if k in S.by and S.by[k]["kind"] == "key_package" and S.by[k]["signer"] in ctx.me]
        xs = [i for i in xs if i != y and any(ctx.chain_has(S.by[k], i) for k in kps)]
    if "da_endorse_off" not in MUT:
        # (7) where the reader's roster seats a person other than the reader's and X's signer, a row held and concluded with X in its
        # past is signed by such a person or by another device of the reader's own person, and its signer is seated at the head the row
        # names; where it seats nobody else, or X's signer is the reader's own person, nothing more is asked. The roster is the one at
        # the newest roster heads among the Commits the reader holds, not a head somebody named for X, F or Y (X's signer chooses the head
        # X names, and may sign an F of its own): MUTATIONS da_roster_of_x, da_roster_of_f, da_roster_union.
        def build():
            seen = {}

            def real(r):
                if r["id"] not in seen:
                    p = ST.author_person_at(S, r["id"], r["signer"])
                    seen[r["id"]] = r["signer"] if p is None else p
                return seen[r["id"]]
            person = (lambda r: r["signer"]) if "da_endorse_by_key" in MUT else real     # who is excluded: by person, or (the break) by key
            tips_cache = {}

            def key_persons(k):
                """The persons of a key, read at the newest rows it signed (those no other row of that key has in its past): one reading for a key
                however many rows it signed, not one for each row (MUTATION da_endorse_by_key: the key itself)."""
                if k not in tips_cache:
                    if "da_endorse_by_key" in MUT:
                        tips_cache[k] = frozenset({k})
                    else:
                        rows = [r for r in S.Cs if r["signer"] == k]
                        tips = [r for r in rows if not any(r["id"] in S.anc[o["id"]] for o in rows if o is not r)]
                        read = frozenset(real(r) for r in tips)
                        # a newest row that shows no person (the key reads as itself) says nothing of whose key it is: it is left out where another shows one
                        # (MUTATION da_key_bare_counts: it counts as a person, and the key reads as two)
                        shown = read if "da_key_bare_counts" in MUT else frozenset(q for q in read if q != k)
                        tips_cache[k] = shown or read or frozenset({k})
                return tips_cache[k]
            mine_p = frozenset().union(*[key_persons(k) for k in ctx.me]) if ctx.me else frozenset()

            # the newest roster heads among the held Commits: the heads they name that no other such head has in its past; each is
            # read through a Commit that names it (the roster at that Commit's own heads)
            named = {h for r in ctx.commits if r.get("head") for h in r["head"] if h in S.by}
            top = {h for h in named if not any(g != h and h in S.anc[g] for g in named)}
            newest = sorted({min(r["id"] for r in ctx.commits if h in (r.get("head") or ())) for h in top})

            # an agent is no person: it is in no O, endorses nothing, and where it signs X nothing is waived (an agent alone never moves a person's
            # device). MUTATION da_agent_person reads an agent as a person.
            # (an agent in THIS room: an `agent` seat here, or a seat here that a row with the key's agent word in its past gave: seat.agent_places,
            # KEY_KIND.md 5a. A word of the key that is only held changes nothing in the room. MUTATION da_names_by_key: any agent word held)
            agents = frozenset() if "da_agent_person" in MUT else (
                ST.agent_keys(list(S.Cs)) if "da_names_by_key" in MUT else ST.agent_places(list(S.Cs), ctx.room))
            owners = {}                                   # an agent's owner, read once per key: the one owner reading (`seat.live_owner`)

            def owner_of(k):
                if k not in owners:
                    owners[k] = ST.live_owner(S, k)
                return owners[k]
            return real, person, mine_p, newest, agents, owner_of, key_persons, {}

        # found once per call (the arms are read for every counting Welcome): the persons, the newest rosters, the agents, the owners
        real, person, mine_p, newest, agents, owner_of, key_persons, seat_memo = ctx.once(("c7", "da_endorse_by_key" in MUT, "da_agent_person" in MUT, "da_names_by_key" in MUT), build)

        def endorsed(i):
            x = S.by[i]
            xp = person(x)
            x_agent = xp in agents and xp not in mine_p
            # where an agent signs X its owner goes with it: not in O and no second voice; where no one owner is shown (none, or two) no person can be
            # told apart from the owner and only another device of the reader's own person is a second voice (MUTATION da_owner_in_o keeps the owner in O)
            x_owner = owner_of(xp) if x_agent and "da_owner_in_o" not in MUT else None
            no_voice = x_agent and x_owner is None and "da_owner_in_o" not in MUT
            if xp in mine_p and "da_xsigner_own_off" not in MUT:
                return True
            if "da_roster_of_x" in MUT:
                heads = [i]                                                  # the head X names (X's signer chooses it)
            elif "da_roster_of_f" in MUT:                                    # the head of the Commits F (a Commit M signs may be one)
                heads = [f for f in x.get("further") or () if not cur or any(s in past(f) for s in cur)]
            elif "da_roster_union" in MUT:                                   # the heads of s, every F, X and Y
                heads = list(cur) + list(x.get("further") or ()) + [i, y]
            else:
                heads = newest                                               # the newest roster heads among the rows the reader holds
            others = set()
            for h in heads:
                at = ST.members_at_row(S, h, ctx.room)
                if not isinstance(at, tuple):
                    others |= set(at)
            seated_newest = set(others)                                      # who is seated at the newest heads, before anyone is taken out
            others -= mine_p | {xp} | agents | ({x_owner} if x_owner is not None else set())
            if no_voice:
                others = set()
            if not others and not x_agent and "da_o_unread" not in MUT:
                return True
            for r in S.Cs:
                # a Commit is signed by a person seated at the head IT names; a KeyPackage or a Welcome names no head on the wire, so its signer has to be a
                # person of O (read at the newest heads held). MUTATIONS da_headless_unseated (a row naming no head is not seated: the 0.12.2 reading),
                # da_headless_any (any signer counts where no head is named)
                headless = not r.get("head") and r["kind"] in ("key_package", "welcome")
                if (not r.get("head") and not headless) or (headless and "da_headless_unseated" in MUT) or not ctx.chain_has(r, i):
                    continue
                ps = key_persons(r["signer"])
                if len(ps) != 1:
                    continue                           # a key that shows two persons at its newest rows (or X's signer's at one): no voice at all
                sibling = bool(ps & mine_p) and r["signer"] not in ctx.me and "da_sibling_off" not in MUT
                ok = [q for q in ps if q != xp and (q not in mine_p or sibling) and (q in others or sibling)]
                if headless and "da_headless_any" in MUT:
                    return True
                if not ok:
                    continue
                if headless:
                    # read at the newest heads in every case: another device of the reader's own person counts only while that person is seated there
                    # (MUTATION da_headless_sibling_unseated: the sibling is not asked to be seated)
                    if sibling and "da_headless_sibling_unseated" not in MUT and not (ps & seated_newest):
                        continue
                    return True                       # no head to be seated at: it is in O (or the reader's own other device) and that is all that is asked
                # the roster a row names, read once for each thing it is read from: the heads AND the seat-lane and key rows in the row's past (a member's
                # own leaving binds by causal past, so two rows naming one head may have two rosters). MUTATION da_seat_memo_by_heads: the heads alone
                hk = tuple(r["head"]) if "da_seat_memo_by_heads" in MUT else (tuple(r["head"]), tuple(sorted(
                    q["id"] for q in S.Cs if q["kind"] not in ("commit", "welcome", "key_package", "leaf_vouch", "leaf_withdraw", "note")
                    and q["id"] in S.anc[r["id"]])))
                if hk not in seat_memo:
                    seat_memo[hk] = ST.members_at_row(S, r["id"], ctx.room)
                at = seat_memo[hk]
                if "da_endorse_unseated" in MUT or (not isinstance(at, tuple) and any(q in at for q in ok)):
                    return True
            return False
        xs = [i for i in xs if endorsed(i)]

    def against(xi, s):
        x = S.by[xi]
        p = x.get("prev")
        if "da_further_unread" in MUT:
            two = True
        elif "da_further_start_only" in MUT:
            two = s in (x.get("further") or ())
        else:
            two = any(s in past(f) for f in x.get("further") or ())
        if "da_prev_unread" in MUT:
            three = True
        elif p is None:
            three = False
        elif "da_prev_exclusive" in MUT:
            three = s not in (past(p) - {p})
        else:
            three = s not in past(p)
        return two and three
    if not cur:
        return False
    if "da_one_x" in MUT:
        return any(all(against(xi, s) for s in cur) for xi in xs)
    if "da_some_start" in MUT:
        return any(against(xi, s) for xi in xs for s in cur)
    return all(any(against(xi, s) for xi in xs) for s in cur)


class _StandsFrom:
    """Whether Commits stand FOR a reader whose Welcomes start it (M13), memoised. A Commit stands for the reader where it
    stands by the full reading, OR it is a start, OR it stands alone and every Commit it names stands for the reader. The
    recursion stops at a start. No start: exactly the full reading (the cost of the plain forms: one pass over the held rows
    for the candidate Welcomes). `only_start`: the Commit stands for the reader ONLY because it is a start (M13': it shadows
    none of the Commits it names in the head reading)."""

    def __init__(self, S, room, me, ends=None):
        self.base = _Stands(S, room)
        self.S, self.memo = S, {}
        self.starts = welcome_starts(S, room, me, ends)       # found once per call

    def only_start(self, i):
        return i in self.starts and self.base.stands(i) is not True

    def stands(self, i):
        free = "start_free" in MUT
        if not self.starts and not free:
            return self.base.stands(i)
        if i in self.memo:
            return self.memo[i]
        full = self.base.stands(i)
        if full is True:
            return True
        alone = self.base.alone(i)
        if "start_reads_ancestry" not in MUT and (i in self.starts or (free and alone is True)):
            return True
        if alone is not True:
            return full
        self.memo[i] = False                 # a cycle fails closed
        r = self.S.by[i]
        subs = [self.stands(n) for n in _names(r)]
        waits = sorted(x[1] for x in subs if isinstance(x, tuple))
        if waits:
            self.memo[i] = ("wait", waits[0])
        else:
            self.memo[i] = all(x is True for x in subs) and self.base.names_ok(r)
        return self.memo[i]


def branch_standing_from(S, room, me, commit):
    """branch_standing for a reader holding the device keys `me`, its starts derived from its counting Welcomes (M13)."""
    return _StandsFrom(S, room, me).stands(commit)


def commit_head_from(S, room, me, commits):
    """commit_head with standing for the reader (M13)."""
    sf = _StandsFrom(S, room, me)
    return _head(S, commits, sf.stands, sf.only_start)


def commit_delta_from(S, room, me, commit):
    """commit_delta for the reader (M13): a Commit that is a start whose prev is not held has no earlier group to read:
    its delta is from its own tree, (its leaves, []); any other Commit as commit_delta."""
    if _held(S, commit) and S.by[commit]["kind"] == "commit":
        r = S.by[commit]
        if r.get("prev") is not None and not _held(S, r["prev"]) and commit in welcome_starts(S, room, me):
            return (sorted(r["leaves"] or ()), [])
    return commit_delta(S, room, commit)
