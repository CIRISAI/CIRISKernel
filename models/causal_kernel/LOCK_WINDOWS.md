# The lock and the windows of a room

`seat.py` (`window_class`, `window_room`, `lock_class`, `lock_blocks`; `LOCK_TABLE`, `LOCK_FAMILY`), the one call in `window.py`'s `rule`,
`check_lock_windows.py` and `check_lock_classes.py`. Issue 187 of the kernel.

The text is the Constitution at `origin/rc26`, CC 4.5.13 ("What the lock reaches") and its table `window:{state}`
(`formal/derivation/lock_reach.tsv` at rc26, `data/lock_table.tsv` here), the cell:

    the ballot window and a candidate's grace=exempt; the members' fallback on a report=exempt; any other window of the room=stopped

"What the lock reaches" reads the same at rc24 and at rc26 for these sentences. Nothing here changes at the re-pin.

## The sentences

"Every other row placed in the room is reached. One that changes who is seated, the record or a duty, and has the lock in its causal
past, concludes nothing, reason `community_locked`. That covers an invitation, its acceptance, a removal, a conferral, an act under a duty
and the opening of a poll. An invitation stopped so does not land after the seating, and is proposed again." (CC 4.5.13.)

"A signal of harm is never stopped: a report, an objection, a member's vote on a report ... What the members' vote concludes takes effect
while the room is locked." (CC 4.5.13.)

"An item a holder quarantined stays held, and its release waits for a holder." (CC 4.5.13.)

## The rules

R1. **Any other window of the room is stopped.** A `window:held` row or a `window:landed` row of a window that is neither the
election's ballot window, a candidate's grace nor the members' fallback on a report, with the lock in its causal past, concludes nothing
(`community_locked`). So a window opened and held before the room locked does not land after it. A row of such a window with no lock in
its causal past (concurrent with the lay-down that locked the room) concludes; so does one in a room that still has a duty holder.
The window of a seat's end (`SEAT_END.md`) is such a window. Class `other_window`; plant `lock_window_all_exempt` (every window row of the room
concludes, as the crate read before).

R2. **The members' fallback on a report is exempt.** Its two rows conclude in a locked room: "What the members' vote concludes takes effect
while the room is locked." Class `fallback_window`; plant `lock_fallback_stopped`.

R3. **The ballot window and a candidate's grace are exempt.** The election's own rows. Class `window_row`; plant
`lock_election_window_stopped`.

R4. **A quarantine's release waits for a holder.** The table stops `quarantine:{state}`, `slashing:{outcome}`, `watchlist:{id}` and
`moderation:{allegation_type}` "as acts under a duty". The model gives them no lock class: a lone act concludes only where its signer
holds the duty that authorises it at the heads it names (`lone_holder`), and a room with no duty holder has none. So the former
holder's release of its own withhold, with the lay-down in its past, concludes nothing and the withhold stays (case Q02). This rule has
no planted break of its own: the lock is the duty reading there, and a break of it is a break of `lone_holder`, whose plants are in
`check_lone_acts.py`.

## How the window rows reach the lock

The one reading of which room a window row is of is `window_room`: an election's window rows name the election id, which names the room;
a seat's end names its seating row; any other window names its opener. `window.rule` asks `lock_blocks` for a receipt or a landing (the
window layer does not call the seat rule for them); `seat_rule` asks it for the election's and the seat's end's rows.

## Asked

1. The members' check on a holder's act (`moderation_overturn`, the members' objections lift an act within 48 hours) is a window of the room
   that is no ballot window, grace or report fallback, so the cell stops its landing in a locked room (case W02). But "An item a holder
   quarantined stays held, and its release waits for a holder" and "What the members' vote concludes takes effect while the room is
   locked" point the other way for a lift by the members. Which reading holds for the landing of the members' check: stopped (the cell)
   or takes effect (the vote)? The model follows the cell. (The objections themselves are exempt: a signal of harm.)
2. Which windows of a community are "any other window of the room" besides the members' check and the seat's end? The model holds the
   fallback as the one exempt window of the window table and reads every other window of a community stopped.
