"""
moderation.py: moderation readings (CC 4.5.13, CC 4.5.5; Server #911 and #914): what a reported item is at an instant,
whether it is shown to one viewer, and the members' lift of a duty holder's act. The Rust twin is `moderation`
(`report_state`, `held_for`, `lift_standing`, `objections_missing`).

Inputs only: no clock (every instant is the caller's), no hash, no crypto. The readings take what the other lanes already
conclude (the window lane's outcome, seat.act_in_force, withdraws.taken_down, the members at a head) and add the one reading
CC 4.5.13 states over them.

report_state(secs, r, now)   r: opened (the window's opening instant, None for a report filed privately: no window), keep (a
                  moderator's approve-to-keep is held), withhold (a moderator's withhold stands), lifted (the members' lift
                  undid a withhold or a takedown inside its window), taken_down (a duty holder's takedown notice under a
                  legal basis stands), vote ("none" | "for" | "against" | "contested" | "uncarried"). In this order:
                    taken_down                      "taken_down"  ("a takedown ... executed without a window")
                    withhold or lifted              "gated"       ("An item restored by a lift returns consent-gated ... never
                                                                   restored to plain view"; a withhold is immediate)
                    no window (private report)      "open"        ("opens no window")
                    keep, or the vote to keep       "keep"        ("a moderator's unilateral approve-to-keep", "a vote-to-keep")
                    the vote against                "gated"       ("auto-hidden behind an active interstitial, and that vote
                                                                   never deletes it": no tombstone, no later count reverses it)
                    the vote contested              "open"        (CC 4.5.13, "How the fallback closes": "Two landings that stand
                                                                   and state different outcomes leave the proposal contested, and
                                                                   nothing changes: no tombstone is written and no gate is set."
                                                                   Open in plain view however late: the close removes nothing)
                    the vote uncarried, the window closed   "gated"  ("Where votes were counted and nothing carries, the item is
                                                                   consent-gated as where `against` carries, and no tombstone is
                                                                   written. One counted vote is enough for this")
                    window closed, no vote counted  "removed"     ("report undefended ... content does not survive")
                    otherwise                       "open"
                  The window closes at opened + secs (half-open: now - opened >= secs, the window lane's reading).
read_vote(keep, against, counted=None)     the vote from two window outcomes ("landed", "refused", "open", "contested"): the count with the
                  ballot word `for` landed and the same ballots with the words swapped; one side landed only. "contested" where
                  either count is contested (two landings that stand state different outcomes: the proposal is contested whatever
                  the other count reads; the text does not say how a contested count and a landed one read together, and
                  nothing-changes is the reading that writes no tombstone and sets no gate). Where neither side landed: "none" only
                  where the caller states that no vote was counted (`counted` False); "uncarried" where one was, and where the
                  caller states nothing (None): an unstated fact never destroys an item. A vote by a key off the roster, and a
                  person's disagreeing ballots, are no counted vote (the caller's count leaves them out).
held_for(S, state, viewer, item, flag)   "shown" | "held" | "shown_by_choice". `view_consent` rows (dicts): {kind:
                  "view_consent", signer, sub, flag, cites: [item ids], placed: bool}; `view_withdraw` {signer, target}. A
                  Gated item is held unless the viewer's own live view-consent naming the item is held: signer and sub both the
                  viewer, the flag the gate answers, the item under cites, placed where the item is, no admitted withdrawal
                  (withdraws.admits, rule 1: the signer's). open/keep: shown. removed/taken_down: held (nothing to show).
lift_standing(members, author, objections, act_held, secs, now, closes=None)   ("lifted",) or ("stands", open). members: the
                  persons seated at the head the act names; author apart. objections: [(by, first_held) or (by, first_held, after_release)].
                  An objection counts where its signer is a member (author apart), it is not `after_release` (it has, in its own past, the
                  counting withdrawal of the act by its signer: it was signed knowing the act was over, `objection_after_release`, #180) and
                  it was first held before the window closed (first_held - act_held < secs, the window opening where the node first held the act).
                  `closes` (the caller states it; None = unstated = True): False for the lift of a lone removal of an agent's key (CC 4.5.13, "The lift of an
                  agent's removal": "The re-seating row reads no window ... It concludes whenever its objections meet the count"):
                  no objection is late then, and the act stands open for ever (("stands", True)). True for every other act; a caller
                  that states nothing keeps the close. There is no freshness window argument (#180): the Constitution has no sentence that
                  an objection counts only where first held within `W` of its signed instant, and the host states no signed instant.
                  Lifted: more than 1/2 of the members (author apart), never fewer than two voices (policy Lift, seat.group_count).
objections_missing(...)      (needed, unheard): needed = voices_needed(n) less the voices counted; unheard = the members (author
                  apart) with no counted objection while the window is open, none after it closed (`closes` False: never closed).

Planted breaks (MUT), each must change a case of check_moderation.py:
    vote_against_deletes     the vote against removes the item
    undefended_survives      a window closed with no keep-decision leaves the item in plain view
    vote_reversed_by_close   the vote against is read as removal once the window closes
    keep_unread              a moderator's approve-to-keep is not read
    withhold_unread          a moderator's withhold is not read
    lift_restores_open       a lifted withhold or takedown returns to plain view
    private_opens_window      a report filed privately opens the window and removes at its close
    takedown_unread          a takedown notice is not read
    other_viewer_consents    a view-consent signed by another viewer shows the item
    sub_unread               a view-consent about another viewer shows the item
    withdrawn_consent_reads  a withdrawn view-consent still shows the item
    stranger_withdraws       a stranger's withdrawal ends a view-consent
    unplaced_consent_reads   a view-consent not placed where the item is shows it
    other_item_consent       a view-consent citing another item shows this one
    class_unread             a view-consent of another flag shows the item
    removed_viewable         a removed or taken-down item is shown to a viewer who consented
    author_objection_counts  the author's own objection is a voice, and the author is counted over
    after_release_counts     an objection that has the act's counting withdrawal in its past counts
    late_objection_counts    an objection first held after the window closed counts
    floor_unread             the floor of two voices is not read
    nonmember_objection_counts   an objection by one not seated at the head counts
    duplicate_counts         one signer's several objections count each
    half_is_majority         exactly half of the members is a majority
    window_open_unread       a closed window is read as open
    uncarried_removes        votes counted with nothing carried remove the item at the close (the reading before 2026-12-24)
    uncarried_gates_open     votes counted with nothing carried gate the item inside the window
    uncarried_beats_keep     they are read before a moderator's keep
    counted_unread           whether a vote was counted is not read
    counted_unset_none       a caller that does not say whether a vote was counted reads as none counted
    contested_as_none        a contested count reads as no vote (the report is removed at the close)
    contested_removes        a contested vote is removed at the window's close
    contested_beats_keep     a contested vote is read before a moderator's keep (it is not: the stronger readings come first)
    agent_lift_closes        the lift of an agent's removal counts no objection first held after the window, and the window closes
    unstated_closes_not      a caller that states nothing reads the window as never closing
    unheard_author           the author is among the unheard
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import causal_kernel as CK  # noqa: E402
import withdraws as WD  # noqa: E402
import seat as ST  # noqa: E402

MUT = set()

LANDED = "landed"


# ---- rows ------------------------------------------------------------------------------------------------------
def view_consent(id, signer, sub, flag, cites, placed=True):
    """A `view_consent:{flag}` row: signed by `signer`, about `sub`, citing the items `cites`."""
    return CK.row(id, "view_consent", signer, (), sub=sub, flag=flag, cites=tuple(cites), placed=placed)


def view_withdraw(id, signer, target):
    """A `withdraws` of the view-consent `target`."""
    return CK.row(id, "view_withdraw", signer, (target,), target=target)


# ---- a report's state ------------------------------------------------------------------------------------------
def read_vote(keep, against, counted=None):
    """The vote from two window outcomes of the moderation_action count (the ballot words as the table reads them, and swapped)."""
    if "contested" in (keep, against) and "contested_as_none" not in MUT:
        return "contested"
    k, a = keep == LANDED, against == LANDED
    if k and not a:
        return "for"
    if a and not k:
        return "against"
    if counted is None and "counted_unset_none" in MUT or "counted_unread" in MUT:
        return "none"
    return "none" if counted is False else "uncarried"


def closed(opened, secs, now):
    return now >= opened and now - opened >= secs


def report_state(secs, r, now):
    if r.get("taken_down") and "takedown_unread" not in MUT:
        return "taken_down"
    if r.get("withhold") and "withhold_unread" not in MUT:
        return "gated"
    if r.get("lifted"):
        return "open" if "lift_restores_open" in MUT else "gated"
    opened = r.get("opened")
    if opened is None:
        if "private_opens_window" in MUT:
            return "removed" if closed(0, secs, now) and r.get("vote", "none") == "none" else "open"
        return "open"
    vote = r.get("vote", "none")
    if vote == "contested" and "contested_beats_keep" in MUT:
        return "open"
    if vote == "uncarried" and "uncarried_beats_keep" in MUT and closed(opened, secs, now):
        return "gated"
    if r.get("keep") and "keep_unread" not in MUT:
        return "keep"
    if vote == "for":
        return "keep"
    if vote == "against":
        if "vote_against_deletes" in MUT:
            return "removed"
        if "vote_reversed_by_close" in MUT and closed(opened, secs, now):
            return "removed"
        return "gated"
    if vote == "contested":
        return "removed" if "contested_removes" in MUT and closed(opened, secs, now) else "open"
    if vote == "uncarried" and "uncarried_gates_open" in MUT:
        return "gated"
    if vote == "uncarried" and closed(opened, secs, now) and "uncarried_removes" not in MUT:
        return "gated"
    if closed(opened, secs, now):
        return "open" if "undefended_survives" in MUT else "removed"
    return "open"


# ---- held for a viewer -----------------------------------------------------------------------------------------
def _withdrawn(S, p):
    t = WD.row(p["id"], p["signer"])
    for w in S.Cs:
        if w["kind"] != "view_withdraw" or w.get("target") != p["id"]:
            continue
        if "stranger_withdraws" in MUT:
            return True
        if WD.admits(WD.row(w["id"], w["signer"]), t, {})[0] == "admitted":
            return True
    return False


def consented(S, viewer, item, flag):
    for r in S.Cs:
        if r["kind"] != "view_consent":
            continue
        if r.get("flag") != flag and "class_unread" not in MUT:
            continue
        if r["signer"] != viewer and "other_viewer_consents" not in MUT:
            continue
        if r.get("sub") != viewer and "sub_unread" not in MUT:
            continue
        if item not in r.get("cites", ()) and "other_item_consent" not in MUT:
            continue
        if not r.get("placed") and "unplaced_consent_reads" not in MUT:
            continue
        if "withdrawn_consent_reads" not in MUT and _withdrawn(S, r):
            continue
        return True
    return False


def held_for(S, state, viewer, item, flag):
    if state in ("open", "keep"):
        return "shown"
    if state in ("removed", "taken_down"):
        if "removed_viewable" in MUT and consented(S, viewer, item, flag):
            return "shown_by_choice"
        return "held"
    if consented(S, viewer, item, flag):
        return "shown_by_choice"
    return "held"


# ---- the members' lift -----------------------------------------------------------------------------------------
def voices_needed(n):
    """More than a half of n, never fewer than two."""
    if "floor_unread" in MUT:
        return n // 2 + 1
    return max(n // 2 + 1, 2)


def _base(members, author):
    if "author_objection_counts" in MUT:
        return set(members)
    return set(members) - {author}


def _closes(closes):
    """The caller's statement: True (the act's window closes: every act but the lift of a lone removal of an agent's key), False (it
    reads no window), None (unstated: keeps the close)."""
    if closes is None:
        return "unstated_closes_not" not in MUT
    return bool(closes) or "agent_lift_closes" in MUT


def _voices(base, objections, act_held, secs, closes=None):
    out = []
    for (by, held, *after) in objections:
        if by not in base and "nonmember_objection_counts" not in MUT:
            continue
        if after and after[0] and "after_release_counts" not in MUT:      # signed knowing the act was over (#180)
            continue
        if _closes(closes) and not (held < act_held or held - act_held < secs) and "late_objection_counts" not in MUT:
            continue
        out.append(by)
    return out if "duplicate_counts" in MUT else sorted(set(out))


def _opened(act_held, secs, now, closes=None):
    if "window_open_unread" in MUT or not _closes(closes):
        return True
    return not closed(act_held, secs, now)


def lift_standing(members, author, objections, act_held, secs, now, closes=None):
    base = _base(members, author)
    voices = _voices(base, objections, act_held, secs, closes)
    yes = len(voices)
    if "half_is_majority" in MUT:
        met = 2 * yes >= len(base) and yes >= (1 if "floor_unread" in MUT else 2)
    else:
        met = yes >= voices_needed(len(base)) if base else False
    if met:
        return ("lifted",)
    return ("stands", _opened(act_held, secs, now, closes))


def objections_missing(members, author, objections, act_held, secs, now, closes=None):
    base = _base(members, author)
    voices = set(_voices(base, objections, act_held, secs, closes))
    needed = max(voices_needed(len(base)) - len(voices), 0)
    unheard = sorted(k for k in base if k not in voices) if _opened(act_held, secs, now, closes) else []
    if "unheard_author" in MUT and author not in unheard and _opened(act_held, secs, now, closes):
        unheard = sorted(unheard + [author])
    return (needed, unheard)


# ---- the moderator's content withhold (CC 4.5.13) --------------------------------------------------------------------
def flag_withdraw(id, signer, target):
    """A `withdraws` of the content flag `target`."""
    return CK.row(id, "flag_withdraw", signer, (target,), target=target)


def _flag_withdrawn(S, f):
    t = WD.row(f["id"], f["signer"])
    return any(w["kind"] == "flag_withdraw" and w.get("target") == f["id"]
               and ("flag_stranger_withdraws" in MUT or WD.admits(WD.row(w["id"], w["signer"]), t, {})[0] == "admitted")
               for w in S.Cs)


def flag_class(f):
    return f["kind"].split(":", 1)[1]


def withholds_of(S, item, item_room):
    """The content flags against `item` that are over the item's own room, ascending by id (CC 4.5.13: a withhold is signed "by a holder of `moderate`
    over that room"; #177). A duty holder acts for the room the duty is in, so a flag placed in another room than the item's is no withhold of it. The
    host hands in the item's room; it is never read as "the same". Every reading of an item's withholds takes its list from here. MUTATION
    item_room_unread: a flag of another room is read."""
    return sorted((f for f in S.Cs if f["kind"].startswith("content_class:") and f.get("of") == item
                   and (f.get("obj") == item_room or "item_room_unread" in MUT)), key=lambda f: f["id"])


def item_state(S, item, item_room, own=None, vote="none", report_class="reported", window_closed=False):
    """What an item is, from the concluded rows (CC 4.5.13): {"item": "held" | "gated" | "shown", "flags": [(id, signer, class)] (every
    withhold that stands, ascending by id), "needs": [classes] a reader's own consent must answer}.
    A WITHHOLD is a `content_class:{class}` row against the item (`of`), at the room's scope, signed by a holder of `moderate` at the head it
    names (a flag that names no head, or whose signer holds no `moderate` there, is the proposal that opens the window, or nothing). It is a
    lone act of that duty and reads through E1 to E8 as slash, takedown and quarantine do, with no carve-out (seat.content_withhold). It ends
    by its signer's withdrawal, or by the members' lift (`moderation_overturn`). Another moderator's act does not end it (a second flag is a
    second withhold), and a reconsideration row alone ends nothing. HELD while any withhold stands; GATED after a lift or a vote against
    (never plain); else SHOWN. `needs`: the class of every withhold that stands or was lifted, and `report_class` where the vote gated it.
    The vote gates where it went against, and, once the report's window has closed (`window_closed`), where votes were counted and nothing
    carried ("consent-gated as where `against` carries"). MUTATIONS item_uncarried_unread, item_uncarried_open (gated while the window is open), item_second_flag_ends (a later flag ends the earlier ones), item_lift_plain (a lifted item is shown), item_withdrawn_unread,
    flag_stranger_withdraws, item_vote_against_unread, item_class_merged (one class's consent serves every withhold) and the seat model's
    withhold_head_unread, withhold_duty_unread, withhold_end_unread, withhold_lift_unread."""
    flags = withholds_of(S, item, item_room)
    stands, lifted = [], []
    for f in flags:
        w = ST.content_withhold(S, f["id"], own)
        if w == "no" or (_flag_withdrawn(S, f) and "item_withdrawn_unread" not in MUT):
            continue
        (stands if w == "stands" else lifted if w == "lifted" else []).append(f)
    if "item_second_flag_ends" in MUT and len(stands) > 1:
        stands = stands[-1:]
    against = vote == "against" and "item_vote_against_unread" not in MUT
    against |= vote == "uncarried" and (window_closed or "item_uncarried_open" in MUT) and "item_uncarried_unread" not in MUT
    if stands:
        state = "held"
    elif (lifted and "item_lift_plain" not in MUT) or against:
        state = "gated"
    else:
        state = "shown"
    needs = {flag_class(f) for f in stands} | {flag_class(f) for f in lifted} | ({report_class} if against else set())
    return {"item": state, "flags": [(f["id"], f["signer"], flag_class(f)) for f in stands], "needs": sorted(needs)}


def item_held_for(S, read, viewer, item):
    """"shown" | "held" | "shown_by_choice": a held or gated item is shown to the reader only where their own standing `view_consent:{class}`
    naming the item answers the class of EVERY withhold on it (the lifted ones too, and the report's where the vote went against)."""
    if read["item"] == "shown":
        return "shown"
    classes = read["needs"][:1] if "item_class_merged" in MUT else read["needs"]
    return "shown_by_choice" if classes and all(consented(S, viewer, item, c) for c in classes) else "held"


# ---- what a report is after a withhold (CC 4.5.13; REPORTS.md R1 to R9) --------------------------------------------------------
# One reading per report, which `report_result` and `item_result` both use, so that they never disagree (R8). The words:
#   not_answered  no counting withhold answers it: report_state reads it as before (the window, the votes)
#   standing      a counting withhold stands: the item is held
#   taken_back    the withhold was ended by its signer's withdrawal that counts: the item is shown
#   lifted        the members lifted it (and no counting withdrawal is in the lift's past): consent-gated, never plain again
#   out_of_force  the signer's seat ended and no clean receipt keeps it: no moderator's act stands, the votes are read
#   cannot_say    a reading waits or a fact is not given: gated, never removed
# MUTATIONS (REPORTS.md): reseat_unread, r10_no_inherit, set_aside_answers, keep_beats_against, key_compare (keys compared as keys), only_standing_read, seat_end_gates, late_withdrawal_keeps, release_in_past_unread, answered_votes_tallied,
# withdrawn_lifted_shows, out_shows, cannot_say_removes.
def same_person(S, a, b, room):
    """Keys `a` and `b` are one person over `room` (the persons reading every count and lone act reads: seat.as_persons, by the list). A key
    the room has seated as a machine acts there as itself, whatever list names it (seat.rep_of with `room`), so it lays down no moderator's
    act as the person whose list names it. MUTATION key_compare: keys are compared as keys."""
    if a == b:
        return True
    if a is None or b is None or "key_compare" in MUT:
        return False

    def one(k):
        # (seated: the voice the room reads gives the key itself where the list gives another person)
        if ST.machine_here(S.Cs, None, room, k): return frozenset({k})
        return ST.as_persons(frozenset({k}), S.Cs, room)
    return bool(one(a) & one(b))


def same_person_at(S, x, a, b, room):
    """Key `a`, which signed the held row `x`, and key `b` are one person AT `x` (CIRISKernel#248): `a` read as a statement of authority is read (seat.author_person_at: kept where every
    held eviction of it reaches `x`), `b` as the voice it speaks as in `x`'s own past (seat.voice_at); a key the room seats as a machine stays itself (voice_at reads it with the
    room). What a lay-down, a resignation and the seat they end are compared by, so that a device taken off a list after the row does not change whose row it was.
    MUTATION same_person_by_end_state: the lists as they stand at the end (`same_person`)."""
    if "same_person_by_end_state" in MUT: return same_person(S, a, b, room)
    if a is None or b is None: return False
    pa = ST.author_person_at(S, x["id"], a)
    return pa is not None and pa == ST.voice_at(S, x["id"], b)


def seat_key(S, act, room):
    """The key whose `moderate` seat over `room` the lone act `act` (a withhold, a keep) stands on: its signer's own where that key holds the duty at
    the head the act names, else the key the signer speaks for that holds it there (a moderator's act is its person's from any live device:
    `seat.remover_keys`). MUTATION seat_of_signer: the signing key, whichever key holds the seat."""
    k = act["signer"]
    if "seat_of_signer" in MUT:
        return k
    P = [q for q in S.Cs if q["id"] in S.anc[act["id"]]]
    holds = ST.members_at(P, lambda a, b: a in S.anc.get(b, ()), room, tuple(act.get("head") or ()), "moderate")
    return k if k in holds else next(iter(sorted(ST.remover_keys(S, act) & holds)), k)


def lays_down(S, q, key, room):
    """The withdrawal `q` is the lay-down, by the person of `key`, of a seat of theirs over `room` that carries `moderate` (the duty or the
    member seat): signed by any device of the person, of an offer (or the founding row) that seats a key of theirs or of an acceptance one of
    their keys signed. It ends the person's seat whichever device signed it and whichever of their keys it seats, as `act_in_force` reads it
    (`standing_ends`). MUTATION lay_down_by_key: only the key that signed it."""
    if q["kind"] != "withdraw" or "lay_down_by_key" in MUT or not same_person_at(S, q, q["signer"], key, room):
        return False
    t = S.by.get(q.get("target"))
    if t is None or ST.end_scope(S.by, q) not in ("moderate", "duty", "member"):
        return False
    if t["kind"] == "accept":
        o = S.by.get(t["of"]) if t.get("of") is not None else t
        return o is not None and o.get("obj") == room and same_person_at(S, t, t["signer"], key, room)
    return t["kind"] == "offer" and t.get("obj") == room and any(same_person_at(S, t, k, key, room) for k in t["to"])


def seat_ends(S, key, room, own=None):
    """The held rows that end the `moderate` seat of the key `key` (`seat_key`) over `room`, read from what seat.py already reads as an end (`ends_of`:
    a counted unseat of the duty or of the member seat ends the seat of the key it NAMES, not of its person) and what a person ends themselves,
    which is the person's from any device (`same_person`): the resignation, and a lay-down of a seat of theirs (`lays_down`)."""
    out = []
    Q = ST.Seats(S, own=own)
    for q in S.Cs:
        if not Q.cut.counts(q) or q["id"] in Q.stale:      # a recall that is contested, cut or behind the reader's line ends nothing
            continue
        if ST.resigns(q) and q.get("obj") == room and same_person_at(S, q, q["signer"], key, room):
            out.append(q["id"])
        elif any(o == room and sc in ("moderate", "duty", "member") and k == key for k, sc, o in ST.ends_of(q, S.by)):
            out.append(q["id"])
        elif lays_down(S, q, key, room):
            out.append(q["id"])
    return out


def row_counts(S, x, act, room, own, withdrawal=False):
    """R1 (a withhold, a keep: the row `x` is the act) and R4 (a withdrawal `x` of the withhold `act`): the row counts at this reader unless
    (a) the end of the seat the act stands on (`seat_key`) is in the row's own past, or (c) a seat end is held, the row is not in that end's
    past, and no row the READER signed has the row in its past and not the end. No arrival order and no instant is read."""
    key = seat_key(S, act, room)
    ends = seat_ends(S, key, room, own)
    # an end is relevant only where no later seating of that key in `moderate` stands after it in the row's own past (a moderator recalled and
    # seated again counts again; MUTATION reseat_unread)
    P = [q for q in S.Cs if q["id"] in S.anc[x]]
    past = lambda a, b: a in S.anc.get(b, ())
    live = lambda e: "reseat_unread" in MUT or not ST.seated_after(P, past, room, key, S.by[e], lambda m: m.get("scope") in ("moderate", "duty"))
    if any(e in S.anc[x] and live(e) for e in ends) and not ("late_withdrawal_keeps" in MUT and withdrawal):
        return False
    for e in ends:
        if e in S.anc[x] or x in S.anc[e]:
            continue
        if not any(same_person(S, y["signer"], own, room) and x in S.anc[y["id"]] and e not in S.anc[y["id"]] for y in S.Cs):
            return False
    return True


def _withdrawals(S, f):
    """The withdrawals of the withhold `f` that its person makes (CIRISKernel#248): the withhold is its PERSON's act, read AT THE ACT (seat.act_author: "Nothing that
    happens to the key afterwards makes the act somebody else's"), and a withdrawal is a statement of authority (CC 2.6.1.7: "A statement signed as the identity keeps its
    authority where every other held, concluded eviction of its key reaches it, or is followed by a place on the roster that the statement has in its past. Any other is
    no receipt, consent, withdrawal, delegation or grant of the identity"): it counts where its signer, read at the withdrawal's own row (seat.author_person_at), is the person
    who made the withhold. A key the room seats as a machine stays itself (voice_at reads it with the room). MUTATION withdraw_by_end_state: the two keys are read as persons
    over every concluded row, by the lists as they stand at the end (`same_person`), as before."""
    if "withdraw_by_end_state" in MUT:
        return [w for w in S.Cs if w["kind"] == "flag_withdraw" and w.get("target") == f["id"] and same_person(S, w["signer"], f["signer"], f.get("obj"))]
    # (`seat.withdrawal_by_author`, THE one answer to "may this key take that row back": the target's signer read at the target, the withdrawal's at the withdrawal. The
    # holder a deputy's act counts under is no author of its withdrawal: M's release of its deputy's withhold concludes nothing, D9)
    return [w for w in S.Cs if w["kind"] == "flag_withdraw" and w.get("target") == f["id"] and ST.withdrawal_by_author(S, w["id"])]


def counting_withdrawals(S, f, own=None):
    """The ids of the withdrawals of the withhold `f` that count (R4): its signer's person's, and not ended by the seat's end by cases (a) and (c) of R1. The one
    list `withhold_row_reading` reads for a keep and `objection_after_release` reads for the order."""
    room = f.get("obj")
    return [w["id"] for w in _withdrawals(S, f) if row_counts(S, w["id"], f, room, own, True)]


def lift_facts(S, act, secs, now, closes=None, first_held=None, own=None):
    """THE MEMBERS' LIFT READ FROM THE ROWS (CIRISKernel#249): `lift_standing`'s arguments for the act `act`, (members, author, objections, act_held, secs, now, closes), or None where the act
    is not held and concluded or the host gives no instant for it. `first_held(id)`: the instant the node first held a row (the only fact left to the host: instants are no row); None
    reads every instant as 0.
      members     the persons seated at the act's head, the agents less, and the act's author (seat.act_author: the holder a deputy's act counts under, the deputy too) apart: no voice, not
                  counted over. A person, read by the list as every count reads it (seat.as_persons)
      author      the holder's person where a deputy acted, else the signer's person at the act
      objections  each concluded `answer` that says `object` of the act, not taken back by its person (seat.objection_back), as (its PERSON, first_held, after_release): the person is
                  `seat.persons_of`, THE function a ballot's voice is read by (`election_folded` reads each ballot by `person_for`, the same reading), over the objection's own past
                  (`near`: "A vote is read in the past of the row it is on. It counts unless that row has the eviction in its past, so an eviction never changes a count made without it",
                  CC 2.6.1.7) and each by the end rule (the key view). One person from two devices is one voice (lift_standing counts a person once). `after_release`:
                  objection_after_release
    MUTATIONS objection_by_signer (the objection counts for its signer's key, as a host passes it), objection_end_state (the persons as the lists stand at the end: the objection's own past is
    not read), author_by_signer (the deputy is the author, the holder a voice), objection_withdrawn_counts."""
    a = S.by.get(act)
    if a is None or not S.C.get(act): return None
    held = first_held or (lambda i: 0)
    at = held(act)
    if at is None: return None
    P = list(S.Cs)
    past = lambda x, y: x in S.anc.get(y, ())
    obj = a.get("obj")
    Pa = [q for q in P if q["id"] in S.anc[act]]
    heads = tuple(a.get("head") or ())
    mem = ST.members_at(Pa, past, obj, heads, "member") - ST.members_at(Pa, past, obj, heads, ST.AGENT)
    authors = ST.act_author(P, past, obj, dict(a, under_edge=None) if "author_by_signer" in MUT else a)
    base = ST.as_persons(mem, Pa, obj) - authors
    holder = None if "author_by_signer" in MUT else ST.deputy_holder(a, S.by)
    author = next(iter(sorted(ST.as_persons(frozenset({holder if holder is not None else a["signer"]}), Pa, obj), key=repr)), a["signer"])
    objs = []
    for o in sorted(S.Cs, key=lambda q: q["id"]):
        if o["kind"] != "answer" or o.get("of") != act or o.get("says") != "object": continue
        if "objection_withdrawn_counts" not in MUT and ST.objection_back(o, P, past): continue
        kv = ST.KEY_VIEW[-1]
        if kv is not None and not kv(o["id"], o["signer"]): continue
        if "objection_by_signer" in MUT:
            who = {o["signer"]}
        else:
            near = None if "objection_end_state" in MUT else ST.own_past(P, past, o)
            who = set(ST.persons_of({o["signer"]}, mem, P, obj, room=obj, nears=None if near is None else {o["signer"]: [(near, o.get("author"))]}, less=authors))
        for w in who:
            h = held(o["id"])
            if h is None: continue
            objs.append((w, h, objection_after_release(S, act, o["id"], own)))
    return (set(base), author, objs, at, secs, now, closes)


def objection_after_release(S, withhold, objection, own=None):
    """Whether the objection row `objection` has, in its own past, a counting withdrawal of the withhold row `withhold` (#180): it was signed knowing the withhold was
    over, and is no voice of its lift. Where neither has the other in its past there is no order, and the objection counts as it did (R5, R14). What a host
    fills the third field of each objection of `lift_standing` from. MUTATION release_order_any_withdrawal: a withdrawal that does not count reads too."""
    f = S.by[withhold]
    ws = [w["id"] for w in _withdrawals(S, f)] if "release_order_any_withdrawal" in MUT else counting_withdrawals(S, f, own)
    return any(w in S.anc[objection] for w in ws)


_LIFTED = [{}]      # the members' lifts that are no row, of the question in hand (item_answer): {withhold id: the objections it was counted over}


def withhold_reading(S, f, own=None):
    """withhold_row_reading, with the members' lifts the host counted (`_LIFTED`): a withhold that counts and that the members lifted is lifted,
    whatever its signer did with it since. A count of objections and a withdrawal have no order in the rows, and no arrival order is read, so the
    lift wins (R5: "neither in the other's past: gated"). MUTATIONS lift_input_unread; lift_input_withdrawn_shows: a withdrawal shows it again."""
    rd = withhold_row_reading(S, f, own)
    if rd is None or f["id"] not in _LIFTED[-1] or "lift_input_unread" in MUT: return rd
    return rd if "lift_input_withdrawn_shows" in MUT and rd[0] == "taken_back" else ("lifted", ())


def lift_named(S, f, report):
    """Report `report` has the members' lift of withhold `f` in its past: every objection it was counted over (a lift is the count, and a few
    of its voices are none). MUTATION lift_input_any_objection."""
    by = _LIFTED[-1].get(f["id"]) or ()
    return bool(by) and (any if "lift_input_any_objection" in MUT else all)(x in S.anc[report] for x in by)


def withhold_row_reading(S, f, own=None):
    """What the `content_class:*` row `f` is: None (no withhold, or it does not count here: as if not held), else (state, the rows that end it):
    state in standing | taken_back | lifted | out_of_force."""
    room = f.get("obj")
    if ST.content_withhold(S, f["id"], own) == "no" or not row_counts(S, f["id"], f, room, own):
        return None
    Q = ST.Seats(S, own=own)
    lifts = [q["id"] for q in S.Cs if q["kind"] == "offer" and q.get("scope") == "act" and ST.the_cite(q) == f["id"]
             and q.get("conf") == "group" and Q.cut.counts(q) and q["id"] not in Q.stale]
    ws = _withdrawals(S, f)
    keeps = counting_withdrawals(S, f, own)
    # a signer may always withdraw their own row: a withdrawal that is no keep (it fails (a) or (c)) still ends the withhold, read as R6
    late = [w["id"] for w in ws if w["id"] not in keeps]
    if lifts:
        if any(k in S.anc[l] for k in keeps for l in lifts) and "withdrawn_lifted_shows" not in MUT:
            return ("taken_back", tuple(keeps))
        if keeps and "withdrawn_lifted_shows" in MUT:
            return ("taken_back", tuple(keeps))
        return ("lifted", tuple(lifts))
    if keeps:
        return ("taken_back", tuple(keeps))
    if late:
        return ("out_of_force", tuple(late))
    if ST.act_in_force(S, f["id"], own, duty="moderate"):
        return ("standing", ())
    return ("out_of_force", tuple(seat_ends(S, seat_key(S, f, room), room, own)))


def report_word(S, item, item_room, report, own=None, cannot_say=False):
    """R2: the one word a report is, from the withholds of its item that count. A withhold answers every report of its item except one
    that has the withhold's END in its past (R9: a new matter) or whose window's landing is in the withhold's past."""
    if cannot_say:
        return "cannot_say"
    flags = withholds_of(S, item, item_room)
    words = []
    for f in flags:
        rd = withhold_reading(S, f, own)
        if rd is None and "seat_end_gates" in MUT and ST.content_withhold(S, f["id"], own) != "no":
            rd = ("out_of_force", ())
        if rd is None:
            continue
        state, ends = rd
        if "only_standing_read" in MUT and state != "standing":
            continue
        if report is not None:
            if (any(e in S.anc[report] for e in ends) or lift_named(S, f, report)) and "release_in_past_unread" not in MUT:
                continue
            if any(q["kind"] == "rlanding" and q.get("of") == report and q["id"] in S.anc[f["id"]] for q in S.Cs):
                continue
        words.append(state)
    # a withdrawal that counts is its signer's approve-to-keep, so it goes before a withhold that merely fell (MUTATION fallen_before_kept)
    for w in ("standing", "lifted") + (("out_of_force", "taken_back") if "fallen_before_kept" in MUT else ("taken_back", "out_of_force")):
        if w in words:
            return w
    return "not_answered"


def report_result(S, item, item_room, report, r, secs, now, own=None, cannot_say=False):
    """(the word, the state of the item this report gives): 'shown' | 'held' | 'gated' | 'removed' | 'taken_down'."""
    word = report_word(S, item, item_room, report, own, cannot_say)
    if word == "not_answered":
        st = report_state(secs, r, now)
        return word, {"open": "shown", "keep": "shown"}.get(st, st)
    if r.get("taken_down") and "takedown_unread" not in MUT:
        return word, "taken_down"
    if word == "cannot_say":
        return word, "removed" if "cannot_say_removes" in MUT else "gated"
    if word == "standing":
        return word, "held"
    if word == "lifted":
        return word, "gated"
    if word == "taken_back":
        if "answered_votes_tallied" in MUT and r.get("vote") == "against":
            return word, "gated"
        return word, "shown"
    # out_of_force (R6): the withhold no longer stands, so another moderator's keep or the votes are read; a keep, or the vote to keep carried,
    # keeps, else gated, never removed
    if "out_shows" in MUT:
        return word, "shown"
    return word, "shown" if r.get("vote") == "for" or (r.get("keep") and "out_keep_unread" not in MUT) else "gated"


def keep_counts(S, keep, item_room, own=None):
    """Whether a moderator's approve-to-keep, the row `keep`, counts at this reader (R11): its signer held `moderate` at the head it names, and it
    counts by the cases of R1 (`row_counts`). It is NOT read as an act in force: a keep signed before its signer's seat ended goes on counting,
    receipt or none, so an item a moderator kept is never removed because that moderator left. MUTATION keep_as_act_in_force."""
    r = S.by.get(keep)
    if r is None or not S.C.get(keep) or not r.get("head") or not isinstance(r.get("obj"), str):
        return False
    if r["obj"] != item_room and "item_room_unread" not in MUT:      # an approve-to-keep is the duty of the item's own room (#177)
        return False
    P = [q for q in S.Cs if q["id"] in S.anc[keep]]
    if not ST.holder_or_deputy(r, P, lambda a, b: a in S.anc.get(b, ()), r["obj"], r["head"], "moderate"):
        return False
    if "keep_as_act_in_force" in MUT:
        return ST.act_in_force(S, keep, own, duty="moderate")
    return row_counts(S, keep, r, r["obj"], own)


def report_counts(S, report):
    """Whether the report row `report` counts (#178): it is held and it concluded under `window.rule`, whose opener is a member seated at the head it
    names (CC 4.5.13: "its opener is the `content_class:reported` proposal. Any member ..."). A report that does not count is as if not held: it opens
    no window, and nothing is removed for it. MUTATION report_opener_unread: every report the host hands in counts."""
    return "report_opener_unread" in MUT or bool(S.C.get(report))


def counted_reports(S, reports):
    """`reports` ([(id, readings)]) less those that do not count (`report_counts`). The one place the list is cut."""
    return [(rid, r) for rid, r in reports if report_counts(S, rid)]


def item_result(S, item, item_room, reports, secs, now, own=None, cannot_say=False):
    """The item over all its reports (one matter, R2, R10). `reports`: [(report id, r)], r as report_state reads it, with optionally `landings` (the ids of
    the rows where the report's ballots landed: several members may sign the landing of one count) and `keep_rows` (the ids of the moderators' keeps:
    two moderators may each keep one report). An item with no report is read by its
    withholds alone (R6: 'this gates only through a report the withhold answered'). A report whose opener does not count is as if not held (#178)."""
    reports = counted_reports(S, reports)
    if not reports:
        word = report_word(S, item, item_room, None, own, cannot_say)
        return word, {"standing": "held", "lifted": "gated", "cannot_say": "gated"}.get(word, "shown")
    res = [_effective(S, item, item_room, rid, r, reports, secs, now, own, cannot_say) for rid, r in reports]
    # R12: a withhold that counts holds the item while it stands, and gates it once lifted, also where it answers none of the reports (their votes had
    # landed before it, or they are new matters). MUTATION item_withhold_unread
    if not cannot_say and "item_withhold_unread" not in MUT:
        whole = report_word(S, item, item_room, None, own)
        if whole in ("standing", "lifted"):
            res.append((whole, {"standing": "held", "lifted": "gated"}[whole]))
    return combine_reports(res)


def lift_reaches(r):
    """Whether the members' lift reaches act `r` at all (CC 4.5.13, "What no lift reaches": "A removal on an immediate-removal basis is not objectable"): every lone act
    but a takedown notice outside the bases that withhold first (`seat.liftable_basis`). MUTATION lift_reaches_all: the immediate-removal basis is reached too."""
    return "lift_reaches_all" in MUT or ST.liftable_basis(r)


def in_force(S, act, own=None, lift=None, duty=None):
    """THE ONE ANSWER (#208): whether a duty holder's act is in force: `seat.act_in_force` (concluded, in force by the end rule, not lifted by a counted lift row, a
    takedown not reversed) AND not lifted by the members' objections, which are no row. `lift`: the facts of the count for this act, `lift_standing`'s arguments
    (members, author, objections, act_held, secs, now[, closes]), or None where the host holds no objection to it. A lift that does not reach the act
    (`lift_reaches`) reads nothing. MUTATION in_force_lift_unread: the objections are not read."""
    if not ST.act_in_force(S, act, own, duty):
        return False
    r = S.by.get(act)
    if lift is None or r is None or "in_force_lift_unread" in MUT or not lift_reaches(r):
        return True
    return lift_standing(*lift) != ("lifted",)


def removal_withheld(state):
    """What a host does with the bytes of an item in `state` (#188): for `removed` (an undefended report), the seconds it keeps them withheld before it deletes
    them, else None. CC 4.5.13, "How the fallback closes": "The removal of an undefended report is withheld for the `CommunityStandards` window of CC 4.5.3
    before the bytes are deleted", counted on each holder's own clock from the instant it executes the tombstone (30 days, `seat.BASES`). The item itself is
    held back at once. MUTATION removal_window_unread: no window is named (the bytes go at once)."""
    if state != "removed" or "removal_window_unread" in MUT:
        return None
    return ST.BASES["community_standards"]


def item_answer(S, item, item_room, reports, secs, now, own=None, cannot_say=False, lifted=None):
    """(item_result, [(report, its word, its state)]) with the members' lifts of the item's withholds that the host counted: `lifted`
    {withhold id: the ids of the objections the lift was counted over}. The lift by objections (lift_standing) is a count over the instants a node
    first held them and is no row, so the rows alone do not show it. Each report's state is read with the decisions of the others (R10): the one a
    host deletes in the name of is `removed`, and it deletes only where the item is removed as well (R12, and R10's order)."""
    reports = counted_reports(S, reports)
    _LIFTED.append(dict(lifted or {}))
    try:
        whole = item_result(S, item, item_room, reports, secs, now, own, cannot_say)
        return whole, [(rid,) + _effective(S, item, item_room, rid, r, reports, secs, now, own, cannot_say) for rid, r in reports]
    finally:
        _LIFTED.pop()


def _effective(S, item, item_room, rid, r, reports, secs, now, own, cannot_say):
    """(word, state) of report `rid` with the decisions of the item's other reports (R10): a decision on one report answers every other report
    that does not have it in its past. A decision is a moderator's act that counts (a withhold: report_word; a keep) or a count of ballots,
    whatever it carried; the ballots of a window a withhold answered were set aside and answer nothing, except where the withhold fell out of force
    (R6): then they are read, and answer as any count does."""
    word, state = report_result(S, item, item_room, rid, r, secs, now, own, cannot_say)
    if word not in ("not_answered", "out_of_force") or state == "taken_down" or "r10_no_inherit" in MUT or "out_shows" in MUT:
        return word, state
    opened = r.get("opened")
    # (#179) a keep is a decision of its own, so it answers this report where ITS row is not in the report's past: `keeps_answer`. A count of ballots is
    # one decision whoever signed its landing: it answers this report only where NONE of its landings is in the report's past: `count_answers`.
    keeps_answer = lambda ks: not ks or any(k not in S.anc[rid] for k in (ks[:1] if "keeps_first_only" in MUT else ks))
    count_answers = lambda ls: not any(l in S.anc[rid] for l in (ls[:1] if "landings_first_only" in MUT else ls))
    keeps, votes = [], []
    for oid, o in reports:
        if o.get("keep") and (oid == rid or keeps_answer(o.get("keep_rows") or [])) and not (word == "out_of_force" and "out_keep_unread" in MUT):
            keeps.append(oid)                                   # a moderator's keep, whatever became of a withhold on its report
        read = ("not_answered",) if "fallen_votes_unread" in MUT and oid != rid else ("not_answered", "out_of_force")
        if report_word(S, item, item_room, oid, own, cannot_say) not in read and "set_aside_answers" not in MUT:
            continue                                            # a withhold answered it and did not fall: its ballots were set aside
        if o.get("vote", "none") != "none" and (oid == rid or count_answers(o.get("landings") or [])):
            votes.append(o["vote"])
    if keeps:
        return word, "shown"
    shut = opened is not None and closed(opened, secs, now)
    against = [v for v in votes if v == "against" or (v == "uncarried" and shut)]
    kept = [v for v in votes if v == "for"]
    if "keep_beats_against" in MUT and kept:
        return word, "shown"
    if against:
        return word, "gated"
    if word == "out_of_force":                                  # never removed, and shown only where a count kept it
        return word, "shown" if kept else "gated"
    if not votes:
        return word, "removed" if shut else "shown"
    return word, "shown"


def combine_reports(res):
    """The item from its reports' (word, state) pairs, each already read with the decisions of the others (R10): taken down first, then removed
    (a report that is a new matter, read alone, with nothing answering it), held, gated, shown."""
    states = [s for _, s in res]
    for s in ("taken_down", "removed", "held", "gated"):
        if s in states:
            return res[states.index(s)][0], s
    return res[0][0], "shown"
