#!/usr/bin/env python3
"""The Welcome and Commit door (MLS_DOOR.md; CC 5.1, CC 5.4.4; the Rust twin is `mls::vouch_door`, `mls::commit_door`, `mls::device_duty` and
`mls::committer_duty`): four questions a host asks at the door of a group, each asked of the readings mls.py already has and worked out beside none.

    vouch_door      A presented vouch, a room, a leaf: the vouch read, or the FIRST refusal in the order CC 5.1 names them.
    commit_door     The facts a host states about a Commit message: ok, or the first named refusal (none is a refusal at a door: the member does not apply it).
    device_duty     A device's starts and the Commits listed: what the device does next (wait, go, hold its sends, ask again).
    committer_duty  A device that is about to make a Commit: its own leaf, the leaves it removes, those it adds again, what it cites.

What the host states (the kernel reads no MLS bytes): whether the presentation is well formed and discloses one entry; whether the leaf key the LeafNode carries is the
entry's; the four facts of a Commit message; which Commits the device applied; whether the device holds its seat, its host asks, it cannot follow its line; the leaves of
the tree it holds.

Planted breaks (MUT), each must fail check_mls_door.py:
    presentation_unread   a presentation that is not well formed is read like any other
    suite_row_unread      a vouch row that states no suite of the text (77, 61517) is read
    absent_unread         a vouch not held, or not yet begun, is read as ended, not absent
    ended_unread          a vouch that has ended (term, withdrawal, key, later vouch, member gone) is read
    room_unread           a vouch for another room is read
    leaf_unread           a vouch for another leaf key is read
    member_unread         a vouch under a key that is not the member's is read
    order_reversed        the refusals are named in the reverse order
    retired_unread        a vouch for a 0x004D leaf that ends after the stop is read
    retired_first         the stop is read before the five refusals
    external_unread, group_unread, suite_unread, tree_unread, add_unread, leaf_door_unread      that fact of a Commit message is not read
    external_first        an external Commit is named before the group id, the suite and the tree (not at the sender's place)
    leaf_last             the leaf's refusal is named after the Adds
    term_bound_unread     a vouch whose term is over leaf_vouch_max_secs is read
    term_bound_open       a term of one second over the bound is read
    term_bound_closed     a term of exactly the bound is refused
    term_bound_absent     a term over the bound is named absent, not presentation invalid
    commit_order          the facts of a Commit message are read in the reverse order
    wait_unread           a start whose named rows are not held is gone, not a wait
    wait_any              the wait names a row of the Commit that is held, or not the least of the missing
    go_applied            a start the device applied is gone again
    hold_unread           a start that no row of the device acknowledges does not hold its sends
    hold_any_row          a start holds the device's sends until it signs a row of any kind, not one that acknowledges it
    removed_unread        a Commit the device applied that took its leaf out asks for nothing
    ask_unseated          a device that holds no seat asks
    ask_twice             a device with an unanswered withdrawal asks again
    own_any               a leaf whose vouch ended in any way may send an Update
    own_none              a lapsed leaf signs nothing
    removes_unread        the leaves whose vouch has ended are not removed
    removes_all_held      a leaf whose end is not in the Commit's past is removed
    adds_unread           a device that asked is not added again
    adds_any_package      a KeyPackage that is not served is named for an Add
    adds_unseated         a device that holds no seat is added
    cites_unread          the withdrawals are not named
    cites_answered        a withdrawal already answered is named again
    withdrawal_unchecked  a withdrawal by any signer is named
"""
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mls as M  # noqa: E402
import mls_ended as E  # noqa: E402
import seat as ST  # noqa: E402

MUT = set()

# the refusals of a presented vouch, in the order CC 5.1 names them (presentation before the five; the stop last, as the release states it)
PRESENTATION, ABSENT, ENDED, OTHER_ROOM, OTHER_LEAF, NOT_BY_MEMBER, RETIRED = (
    "leaf_vouch_presentation_invalid", "leaf_vouch_absent", "leaf_vouch_ended", "leaf_vouch_other_room", "leaf_vouch_other_leaf",
    "leaf_vouch_not_by_member", "leaf_vouch_suite_retired")
ORDER = (PRESENTATION, ABSENT, ENDED, OTHER_ROOM, OTHER_LEAF, NOT_BY_MEMBER, RETIRED)
LEAF_VOUCH_MAX_SECS = 2592000          # constants.tsv: `valid_until - valid_from` of a vouch never exceeds it (admission's, not the door's)


def _first(why):
    """The first of the refusals `why` holds, in the order CC 5.1 names them."""
    order = ORDER[::-1] if "order_reversed" in MUT else ORDER
    if "retired_first" in MUT and RETIRED in why: return RETIRED
    return next((t for t in order if t in why), None)


def vouch_door(S, room, vouch, leaf_is_entry, presentation_ok, t=None, commit=None, stop=None, max_term=LEAF_VOUCH_MAX_SECS):
    """("read", id) where the presented vouch `vouch` is in force for a leaf of `room`, or ("refused", token) with the FIRST refusal in the order CC 5.1
    names them (`ORDER`), or ("wait", id) for a Commit that is not held. The host states `presentation_ok` (the presentation is well formed: its array's
    length, the widths of the leaf key under the suite, one entry disclosed, the leaf key not the signer's) and `leaf_is_entry` (the leaf key the LeafNode
    carries is the entry's: a byte comparison). Read at the instant `t`, or, for a Commit `commit` that is held, at its own instant with the ends read
    only where they are in its causal past (M11''). `stop`: the instant at which 0x004D stops, where the release states one.
    `max_term`: the bound of a vouch's term, `leaf_vouch_max_secs` (2,592,000 s): a vouch whose `valid_until - valid_from` is over it is read at the door of
    its row, from the row alone, as `leaf_vouch_presentation_invalid`, the first of the leaf's refusals (derived by the Constitution's session: MLS_DOOR.md)."""
    why = set()
    if not presentation_ok and "presentation_unread" not in MUT: why.add(PRESENTATION)
    r = S.by.get(vouch)
    if r is None or r["kind"] != "leaf_vouch" or not S.C.get(vouch):
        why.add(ABSENT)
    else:
        if r.get("suite") not in (M.S0, M.S1) and "suite_row_unread" not in MUT: why.add(PRESENTATION)
        vf, vu = r.get("valid_from"), r.get("valid_until")
        if vf is not None and vu is not None and vu - vf > max_term + (1 if "term_bound_open" in MUT else 0) - (1 if "term_bound_closed" in MUT else 0) and "term_bound_unread" not in MUT:
            why.add(ABSENT if "term_bound_absent" in MUT else PRESENTATION)
        if commit is None:
            sub, V, roster, at, is_commit = S, S, ST.live_roster(S, room), t, False
        else:
            roster = ST.members_at_row(S, commit, room)
            if isinstance(roster, tuple): return roster
            sub, V, at, is_commit = M._sub(S, commit), S, S.by[commit].get("asserted_at"), True
            if "vouch_in_past_only" in MUT: V = sub
        vs = [q for q in V.Cs if q["kind"] == "leaf_vouch" and q.get("room") == r.get("room")]
        for w in M._refusals(sub, room, roster, at, V, is_commit, vs)[vouch]:
            if w == M.ABSENT and "absent_unread" not in MUT: why.add(ABSENT)
            elif w in (M.LAPSED, M.ENDED) and "ended_unread" not in MUT: why.add(ENDED)
            elif w == M.NOT_BY_MEMBER and "member_unread" not in MUT: why.add(NOT_BY_MEMBER)
        if r.get("room") != room and "room_unread" not in MUT: why.add(OTHER_ROOM)
        if not leaf_is_entry and "leaf_unread" not in MUT: why.add(OTHER_LEAF)
        if r.get("suite") == M.S0 and stop is not None and r.get("valid_until") is not None and r["valid_until"] > stop \
                and "retired_unread" not in MUT:
            why.add(RETIRED)
    f = _first(why)
    return ("refused", f) if f else ("read", vouch)


# ---- commit_door ----------------------------------------------------------------------------------------------------------------------
# the text gives no token for these four: the crate's own names, owed by the text (REFUSALS.md)
EXTERNAL, GROUP, SUITE, ADD = "mls_commit_external", "mls_commit_group_not_the_rows", "mls_commit_suite_not_the_rows", "mls_commit_add_not_cited"
TREE = "mls_commit_tree_not_the_rows"


def commit_door(external, group_is_rows, suite_is_rows, adds_cited, tree_is_rows=True, leaf=None):
    """("ok",) or ("refused", name): the facts a host states of a Commit message (or, for the group id, of a Welcome): the group id in the message is the id the row
    derives; its suite is the row's; its tree is the row's (`tree_is_rows`, default true: a host that states none reads no refusal of it); it is an external Commit
    (its sender is no leaf of the tree: the sender check); the refusal of the leaf's door (`leaf`: the token `vouch_door` answered for the leaf the Commit carries,
    or None); each Add's KeyPackage is byte for byte one the Commit cites. The kernel compares no bytes. The first refusal in the order the text states the checks:
    the message against its row (group id, suite, tree, sender), then the leaf's door, then the Adds.
    None of these is a refusal at a door: the row is admitted, since only a member can read `message`; the member does not apply it, and for that member the
    Commit does not stand, with no token (derived by the Constitution's session: MLS_DOOR.md, Asked 5). The names are the kernel's own."""
    why = []
    if not group_is_rows and "group_unread" not in MUT: why.append(GROUP)
    if not suite_is_rows and "suite_unread" not in MUT: why.append(SUITE)
    if not tree_is_rows and "tree_unread" not in MUT: why.append(TREE)
    if external and "external_unread" not in MUT: why.append(EXTERNAL)
    if leaf is not None and "leaf_door_unread" not in MUT: why.append(leaf)
    if not adds_cited and "add_unread" not in MUT: why.append(ADD)
    if "commit_order" in MUT: why.reverse()
    if "external_first" in MUT and EXTERNAL in why: why.remove(EXTERNAL); why.insert(0, EXTERNAL)
    if "leaf_last" in MUT and leaf in why: why.remove(leaf); why.append(leaf)
    return ("refused", why[0]) if why else ("ok",)


# ---- device_duty ----------------------------------------------------------------------------------------------------------------------
def device_duty(S, room, me, applied, seated, host_asks, cannot_follow):
    """What a device does next: a sorted list of duties, none where nothing is asked of it. `me`: its keys. `applied`: the Commits it applied (its own state;
    the kernel reads no MLS bytes). `seated`: it holds its seat. The starts are `welcome_starts`, read with the ends of the senders' leaves.
        ("wait", start, id)   the start's Commit names in `refs.prev` or `refs.further_prev` a row not held: the least such id; the Welcome is not refused
        ("go", start)         the start has every row named held and is not applied: apply its group
        ("hold", start)       it applied the start and no row of its own acknowledges it: no other row in the room until it places one
        ("ask", why)          it holds its seat and (the three of "Asking to be added again"): "removed" it applied a Commit that took its leaf out, "host" its
                              host asks, "line" it cannot follow its group's line; where no withdrawal of its own is unanswered
        ("asked", id)         a withdrawal of its own that is not answered: no further one
    """
    me = frozenset(me)
    applied = frozenset(applied)
    starts = sorted(M.welcome_starts(S, room, me, ends=E.Ended))
    ctx = M._ArmsCtx(S, room, me, E.Ended)
    out = set()
    for c in starts:
        if c in applied:
            if "go_applied" in MUT: out.add(("go", c))
            if "hold_unread" in MUT: continue
            acked = any(y["id"] != c and (y["kind"] != "" if "hold_any_row" in MUT else c in ctx.direct(y)) for y in ctx.mine)
            if not acked: out.add(("hold", c))
            continue
        lack = sorted(n for n in M._names(S.by[c]) if not M._held(S, n))
        if "wait_any" in MUT: lack = sorted(M._names(S.by[c]))[:1] if lack else lack
        if lack:
            if "wait_unread" not in MUT: out.add(("wait", c, lack[0]))
        else:
            out.add(("go", c))
    open_ = [a for a in M._asks(S, room, me) if S.by[a]["kind"] == "leaf_withdraw" and not M._ask_answered(S, ctx, a)]
    for a in open_: out.add(("asked", a))
    if (seated or "ask_unseated" in MUT) and (not open_ or "ask_twice" in MUT):
        if "removed_unread" not in MUT and any(_took_out(S, x, me) for x in applied):
            out.add(("ask", "removed"))
        if host_asks: out.add(("ask", "host"))
        if cannot_follow: out.add(("ask", "line"))
    return sorted(out)


def _took_out(S, commit, me):
    """Whether the applied Commit left a key of `me` out of the tree its predecessor held."""
    r = S.by.get(commit)
    if r is None or r["kind"] != "commit" or r.get("prev") not in S.by: return False
    before, after = S.by[r["prev"]].get("leaves"), r.get("leaves")
    return before is not None and after is not None and bool((set(before) - set(after)) & me)


# ---- committer_duty -------------------------------------------------------------------------------------------------------------------
def committer_duty(S, room, me, heads, names, t, tree, commits, suite):
    """What a device that is about to make a Commit does: ("wait", id) for the least of `heads` and `names` not held, or a dict
        own     "commit" its own leaf has a vouch in force: it may make any Commit; "update" its vouch has lapsed (its term is over, and nothing else ended it):
                it signs exactly the Update that replaces its leaf, under a vouch placed first that is in force at the Update's instant; "none" otherwise (it asks
                to be added again, or has left)
        removes the leaves of `tree` (the device keys the group's tree holds now, the host's) that are no leaf the Commit may carry: a vouch ended in the past of
                the rows it names, a member not seated there (`leaves_before`), with every withdrawal of `cites` named
        adds    {device: [KeyPackage ids]}: each device that asked (a withdrawal of its vouch for the room, unanswered, held) and holds its seat, with the KeyPackages
                of it that are held, served and state `suite`; the committer picks one. A device with none is removed only
        cites   the unanswered withdrawals of those devices: the Commit names them under `refs.also.cites`
    The Commit's instant is `t`, its roster heads `heads`, the rows it names `names`; `commits`: the Commits the KeyPackages are read among."""
    persons, agents = M.seated_before(S, room, heads, names)
    if persons == "wait": return ("wait", agents)
    asked, cites = {}, []
    for w in sorted(q["id"] for q in S.Cs if q["kind"] == "leaf_withdraw"):
        v = S.by.get(S.by[w].get("target"))
        if v is None or v["kind"] != "leaf_vouch" or v.get("room") != room: continue
        if "withdrawal_unchecked" not in MUT and not M._withdrawn(S, v, {w}): continue      # only the vouch's own signer withdraws it
        d = v["signer"]
        if not (d in agents or any(d in ST.person_keys(S, p) for p in persons)) and "adds_unseated" not in MUT: continue
        if "cites_answered" not in MUT and M._ask_answered(S, M._ArmsCtx(S, room, {d}, E.Ended), w): continue
        cites.append(w)
        asked.setdefault(d, [])
    for d in asked:
        asked[d] = sorted(k["id"] for k in S.Cs if k["kind"] == "key_package" and k["signer"] == d and k.get("suite") == suite
                          and ("adds_any_package" in MUT or M.key_package_served(S, room, commits, k["id"])))
    if "adds_unread" in MUT: asked = {}
    if "cites_unread" in MUT: cites = []
    if "removes_all_held" in MUT: M.MUT.add("vouch_end_held_whole")
    try:
        seen = M.leaves_before(S, room, heads, tuple(names) + tuple(cites), t)
    finally:
        M.MUT.discard("vouch_end_held_whole")
    if isinstance(seen, tuple): return seen
    removes = [] if "removes_unread" in MUT else sorted(set(tree) - set(seen))
    return {"own": _own(S, room, me, heads, tuple(names) + tuple(cites), t), "removes": removes, "adds": {d: asked[d] for d in sorted(asked)}, "cites": sorted(cites)}


def _own(S, room, me, heads, names, t):
    """The duty of the device's own leaf: "commit", "update" or "none" (see committer_duty)."""
    ids = tuple(heads) + tuple(names)
    under = set(ids).union(*(S.anc[i] for i in ids if i in S.anc)) if ids else set()
    P = [q for q in S.Cs if q["id"] in under]
    sub = M.CK.State(P, {q["id"]: True for q in P})
    roster = ST.roster_at_heads(S, P, room, tuple(heads))
    vs = [q for q in S.Cs if q["kind"] == "leaf_vouch" and q.get("room") == room]
    why = M._refusals(sub, room, roster, t, S, True, vs)
    mine = [why[q["id"]] for q in vs if q["signer"] == me]
    if any(not w for w in mine): return "commit"
    if "own_any" in MUT and mine: return "update"
    if "own_none" not in MUT and any(w == {M.LAPSED} for w in mine): return "update"
    return "none"
