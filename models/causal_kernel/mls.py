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
    members_for_commit  the leaves a Commit's tree may hold (CC 5.1: "A Commit does not name vouches ... The vouch is the
                  leaf's door, checked by whoever reads the tree"; it cannot be a cited row, a room's node never being served
                  a row placed at `self`): members_at, except the vouches (their withdrawals, their supersession) are those
                  HELD, not those in the Commit's past; a vouch counts where it is live for the room at the Commit's own
                  `asserted_at` and its member is seated at the head. Seats, removals and revocations stay read in the past
                  of the head. Monotone in the held vouches' liveness only as members_at is; inputs only.
    members_at    the leaves at a roster head: the device keys with a live vouch whose member is seated at that head
                  (seat.members_at_row, by person: seat.as_persons), read over the head row's own concluded past and at
                  the head row's own `asserted_at`; never a node key (a key holding a `node` seat over the room, whether
                  as member or as device).
    delta         the leaves added and removed between two heads; from None is the empty group.

Planted breaks (MUT), each must change a case of check_mls.py:
    node_leaf               a node key is a leaf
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
                  Commit does not spend.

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
    wait_unread             none standing and one waiting reads as no head instead of a wait
    wait_blocks_all         one waiting Commit makes the whole head a wait (the first reading of this lane)
    vouch_in_past_only      a Commit's vouches are read only in its causal past (0.6.11)
    withdrawn_vouch_counts  a held withdrawal of a vouch is not read on the Commit path
    other_room_vouch        a vouch for another room counts on the Commit path

M2, a room's MLS group and suite change (CC M1 follow-up; model only, no Rust twin yet). Read only where a Commit's head
row states `mls_group` (the key present, even None), so every reading above is untouched elsewhere. Inputs only: a Commit
row states `group` and `suite` (read from its MLS message); a roster head row states `mls_group` and `mls_suite`; a
`key_package` row may state `group`. The suites are opaque ids, the ordered pair S0 (present) and S1 (its one successor).
`stands` adds, after the checks above:
    (a)  a Commit stands only where its group and suite equal what its head row states; a head stating no group: none on it
    (b)  successor end: a held concluded roster head H2 that has the Commit's head in its past and states another group:
         the Commit stands only if it is in H2's causal past (a reader not holding H2 reads it as before)
    (c)  a head is ill-formed (no Commit on it stands) if it states a group a head in its past stated while a head between
         them (descending from that one) stated another: a group once left never returns
    (d)  a head states only S0 or S1; S0 where a head in its past states S1 is ill-formed (no going back); another suite than
         a head in its past states, with that head's group, is ill-formed (no suite change in place)
    (11) two held roster heads from one fork point, neither in the other's past, stating different groups: no Commit of
         either group stands until a held head descends from both: ("wait", the least id of the two); never one picked
    a Commit's prev and further are Commits of its own group; a KeyPackage it cites that states a group is of it;
    key_package_spent_by counts only Commits of the KeyPackage's group (a KeyPackage stating none matches any).
A Welcome is not modelled here (the door/signers tables cover its signer). Planted breaks (MUT), each must change a case of
check_commit.py Part 6:
    group_unread  suite_unread  end_by_own_past_only  cross_group_prev  group_reused  concurrent_successor_picks
    suite_back  suite_in_place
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
S0, S1 = "s0", "s1"        # M2: the present suite and its one successor, opaque ids; the suites a head may state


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


def _withdrawn(S, v):
    t = WD.row(v["id"], v["signer"], subjects=(v["member"],) if v.get("member") is not None else ())
    return any(w["kind"] == "leaf_withdraw" and w.get("target") == v["id"]
               and WD.admits(WD.row(w["id"], w["signer"]), t, {})[0] == "admitted" for w in S.Cs)


def _live(S, room, roster, t, V=None, commit=False):
    """{device: ids of its live vouches} over the concluded state S, for the members `roster` counts as, at `t`. The seat
    side (persons, node seats, the device's keys, its revocation) is read over S; the vouches, their withdrawals and
    their supersession over V (default S): a Commit's tree reader presents the vouches it holds (`commit`)."""
    if t is None:
        return {}
    V = S if V is None else V
    P = list(S.Cs)
    persons = ST.as_persons(roster, P)
    nodes = frozenset() if "node_leaf" in MUT else ST.Seats(S).holders(ST.NODE, room)
    vs = [q for q in V.Cs if q["kind"] == "leaf_vouch"
          and (q.get("room") == room or (commit and "other_room_vouch" in MUT))]
    keys, out = {}, {}
    for v in vs:
        m, d = v.get("member"), v["signer"]
        if m is None or (m not in persons and "seat_unread" not in MUT) or m in nodes or d in nodes:
            continue
        vf, vu = v.get("valid_from"), v.get("valid_until")
        if "term_unread" not in MUT and (vf is None or vu is None or not (vf <= t < vu)):
            continue
        if "not_by_member_unread" not in MUT:
            if m not in keys:
                if "revocation_unread" in MUT:
                    ST.MUT.add("person_end_unread")
                try:
                    keys[m] = ST.person_keys(S, m)
                finally:
                    ST.MUT.discard("person_end_unread")
            if d not in keys[m]:
                continue
        if "revocation_unread" not in MUT and ST.key_revoked(P, d, t):
            continue
        if "withdraw_unread" not in MUT and not (commit and "withdrawn_vouch_counts" in MUT) and _withdrawn(V, v):
            continue
        if "supersede_unread" not in MUT and any(w["id"] != v["id"] and w["signer"] == d and v["id"] in V.anc[w["id"]]
                                                 for w in vs):
            continue
        out.setdefault(d, set()).add(v["id"])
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
        return sorted({d for p in ST.as_persons(roster, P) for d in ST.person_keys(sub, p)} - set(nodes))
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
        elif not r.get("head") or r.get("leaves") is None:
            self.memo[i] = False
        elif "skip_removal" in MUT:
            self.memo[i] = True
        else:
            at = members_for_commit(S, self.room, i)
            self.memo[i] = ("wait", at[1]) if isinstance(at, tuple) else set(r["leaves"]) <= set(at)
        if self.memo[i] is True:
            self.memo[i] = self._m2(i, r)
        return self.memo[i]

    def _m2(self, i, r):
        """M2 (a room's MLS group and suite change), read only where the Commit's head row states `mls_group` (the key
        present, even None): True, False or ("wait", id). Inputs only: the Commit's `group` and `suite`, a roster head's
        `mls_group` and `mls_suite`."""
        S = self.S
        hr = next((S.by[x] for x in r["head"] if "mls_group" in S.by[x]), None)
        if hr is None:
            return True
        g, h = r.get("group"), hr["id"]
        heads = [x for x in S.Cs if "mls_group" in x]
        past = lambda a, b: a in S.anc[b]
        if hr["mls_group"] is None:
            return False
        if "group_unread" not in MUT and g != hr["mls_group"]:
            return False
        if "suite_unread" not in MUT and r.get("suite") != hr.get("mls_suite"):
            return False
        # a head that is ill-formed: no Commit on it stands (c, d)
        ph = [x for x in heads if past(x["id"], h)]
        st = hr.get("mls_suite")
        if st not in (S0, S1):
            return False
        for p in ph:
            if "group_reused" not in MUT and p["mls_group"] == hr["mls_group"] and any(
                    past(p["id"], q["id"]) and q["mls_group"] != hr["mls_group"] for q in ph):
                return False
            if "suite_back" not in MUT and st == S0 and p.get("mls_suite") == S1:
                return False
            if "suite_in_place" not in MUT and p["mls_group"] == hr["mls_group"] and p.get("mls_suite") != st:
                return False
        # the group's Commits: prev and further are of its own group; a KeyPackage cited is of it
        if "cross_group_prev" not in MUT and any(S.by[n].get("group") != g for n in _names(r)):
            return False
        if "group_unread" not in MUT and any(S.by[k].get("group") not in (None, g) for k in r.get("cites") or ()):
            return False
        # two concurrent successor groups: a Commit of either waits for a head that descends from both (11)
        for a in heads:
            for b in heads:
                if a["id"] >= b["id"] or a["mls_group"] is None or b["mls_group"] is None:
                    continue
                if a["mls_group"] == b["mls_group"] or past(a["id"], b["id"]) or past(b["id"], a["id"]):
                    continue
                if not any(past(p["id"], a["id"]) and past(p["id"], b["id"]) for p in heads):
                    continue
                if g not in (a["mls_group"], b["mls_group"]):
                    continue
                if any(past(a["id"], j["id"]) and past(b["id"], j["id"]) for j in heads):
                    continue
                if "concurrent_successor_picks" in MUT:
                    continue
                return ("wait", a["id"])
        # a successor group ends the Commits of the group it leaves: only those in its past stand (b)
        for h2 in heads:
            if past(h, h2["id"]) and h2["mls_group"] is not None and h2["mls_group"] != g:
                if "end_by_own_past_only" in MUT:
                    if past(h2["id"], i):
                        return False
                elif not past(i, h2["id"]):
                    return False
        return True


def branch_standing(S, room, commit):
    """True or False whether `commit` stands, or ("wait", id)."""
    if "key_from_held" in MUT and _held(S, commit) and S.by[commit]["kind"] == "commit":
        return True
    return _Stands(S, room).stands(commit)


def commit_head(S, room, commits):
    """The heads of the Commits `commits` names: ("empty",), ("one", id), ("fork", [ids]) or ("wait", id). A Commit that
    waits on a name (or is not held) is no candidate; ("wait", least id) only where none stands and one waits."""
    st = _Stands(S, room)
    res = {i: st.stands(i) for i in commits}
    waits = sorted(r[1] for r in res.values() if isinstance(r, tuple))
    if waits and "wait_blocks_all" in MUT:
        return ("wait", waits[0])
    up = sorted(i for i, r in res.items() if r is True)
    shadowed = set()
    for i in up:
        r = S.by[i]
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
    st = _Stands(S, room)
    out = []
    for i in sorted(commits):
        if not _held(S, i):
            continue
        r = S.by[i]
        if r["kind"] != "commit" or package not in (r.get("cites") or ()):
            continue
        kg = S.by[package].get("group") if package in S.by else None
        if kg is not None and r.get("group") != kg and "group_unread" not in MUT:
            continue
        if "spent_by_held" in MUT or st.stands(i) is True:
            out.append(i)
    return out
