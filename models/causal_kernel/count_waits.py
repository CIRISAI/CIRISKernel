"""
count_waits.py: the held rows a count still waits for (COUNT_WAITS.md; CIRISKernel#250; CC 2.7.3, CC 2.6.1.7). Model only: the crate has no twin until the
Constitution has answered (CIRISConstitution#338).

A report's count reads the rows that answer it: a moderator's withhold, a moderator's approve-to-keep, a member's ballot. A reader may HOLD such a row and find it
does not conclude, because a row it names is not held ("A row waits for what it names."). `waits_for(S, waiting, ...)` lists those rows the count still waits for:

    (a) the row names the report, the item or the act as its target (so it would be an answer in this count);
    (b) it does not conclude only because a row behind its own head is not held (`lacks` are all among its `head`);
    (c) its signer would be a voice of the count (`reading`);
    and the wait has not ended (`end`).

`S` is the concluded State of the kept rows (causal_kernel.arrive: its `waiting` are the held rows that were not kept); `waiting`: [(row, ids it lacks)].

The readings of (c), the signer a voice of the count, each a candidate (COUNT_WAITS.md):
    "past"       the signer's person, read over the held, concluded part of the row's OWN past (the rows it names and theirs that are held), is a member of the base;
    "ever"       the signer was at some held, concluded row a key of a member of the base (`person_keys_ever`); a key no held list ever named is a stranger: it is no voice
    "none"       today's: no row that is not kept is a voice, and a count never waits (what a host does by a rule of its own)
The ends of the wait, each a candidate:
    "gone"       a lacked row has a held withdrawal or tombstone (CC 2.7.3: "A row that names it waits until the reader holds it, its withdrawal or its tombstone"): the
                 row no longer waits
    "window"     the count's own window has closed (`closed`): the count goes on
    "never"      nothing ends it

Planted breaks (MUT), each must change a case of check_count_waits.py:
    target_unread         a row that names no target of the count is waited for
    head_unread           a row that also lacks a row that is no row of its head is waited for
    stranger_waited       a key no held list names is a voice
    ever_reads_live       "ever" reads only the keys listed now
    past_reads_all        "past" reads every held row, not the row's own past
    gone_unread           a lacked row's withdrawal does not end the wait
    state_removes         the state a waiting count reads is `removed`, as today
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import causal_kernel as CK  # noqa: E402
import moderation as M  # noqa: E402
import seat as ST  # noqa: E402

MUT = set()
ENDS = ("withdraw", "tombstone")


def base_persons(S, room, head):
    """The persons of the count's base: the members of `room` at `head`, read over the concluded rows in the past of `head`."""
    P = [q for q in S.Cs if q["id"] in S.anc.get(head, ()) or q["id"] == head]
    past = lambda a, b: a in S.anc.get(b, ()) or a == b
    return frozenset(ST.members_at(P, past, room, (head,), "member"))


def _own_past(S, w):
    """The held, concluded rows in the row `w`'s own past: the held rows it names and theirs."""
    held = [n for n in w["names"] if n in S.by]
    ids = set(held)
    for n in held:
        ids |= set(S.anc[n])
    return [q for q in S.Cs if q["id"] in ids]


def is_voice(S, w, room, base, reading):
    k = w["signer"]
    if reading == "none":
        return False
    if reading == "past":
        P = S.Cs if "past_reads_all" in MUT else _own_past(S, w)
        return bool(ST.as_persons(frozenset({k}), P, None, room) & base) or k in base
    if reading == "ever":
        P = S.Cs
        for person in base:
            keys = ST.person_keys(S, person) if "ever_reads_live" in MUT else ST.person_keys_ever(S, person)
            if k in keys:
                return True
        return "stranger_waited" in MUT
    raise ValueError(reading)


def _ended(S, lacks):
    """Every lacked row has a held withdrawal or tombstone naming it (CC 2.7.3)."""
    if "gone_unread" in MUT:
        return False
    gone = {q.get("target") for q in S.rows if q["kind"] in ENDS}      # held: a withdrawal of a row the reader lacks has no past to conclude over
    return bool(lacks) and all(l in gone for l in lacks)


def waits_for(S, waiting, targets, room, head, reading="ever", end="gone", closed=False):
    """The ids of the held rows, not kept, that the count still waits for, ascending."""
    if end == "window" and closed:
        return []
    base = base_persons(S, room, head)
    out = []
    for w, lacks in waiting:
        named = set(w["names"]) | {w.get("of"), w.get("target")}
        if not (named & set(targets)) and "target_unread" not in MUT:
            continue
        if not set(lacks) <= set(w.get("head") or ()) and "head_unread" not in MUT:
            continue
        if end == "gone" and _ended(S, lacks):
            continue
        if not is_voice(S, w, room, base, reading):
            continue
        out.append(w["id"])
    return sorted(out)


def report_while_waiting(S, item, item_room, report, r, secs, now, waits, own=None):
    """(word, state) of `M.report_result`, except that a count that waits for a held row is never `removed`: the state is `gated` (R7: where the host cannot say, the
    item is gated and never removed). `waits`: what `waits_for` answered."""
    word, state = M.report_result(S, item, item_room, report, r, secs, now, own)
    if waits and state == "removed" and "state_removes" not in MUT:
        return "waits", "gated"
    return word, state
