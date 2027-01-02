# The lock and the windows of a room

`seat.py` (`window_class`, `window_room`, `lock_class`, `lock_blocks`; `LOCK_TABLE`, `LOCK_FAMILY`), the one call in `window.py`'s `rule`,
`check_lock_windows.py` and `check_lock_classes.py`. Issue 187 of the kernel.

The text is the Constitution at `origin/rc26`, CC 4.5.13 ("What the lock reaches") and its table `window:{state}`
(`formal/derivation/lock_reach.tsv` at rc26, `data/lock_table.tsv` here), the cell:

    the ballot window and a candidate's grace=exempt; the members' fallback on a report=exempt; any other window of the room=stopped

"What the lock reaches" reads the same at rc24 and at rc26 for these sentences. The cell of `window:{state}` in `data/lock_table.tsv` is the kernel's own, and it carries these sentences as they are (see below).

## The sentences

"Every other row placed in the room is reached. One that changes who is seated, the record or a duty, and has the lock in its causal
past, concludes nothing, reason `community_locked`. That covers an invitation, its acceptance, a removal, a conferral, an act under a duty
and the opening of a poll. An invitation stopped so does not land after the seating, and is proposed again." (CC 4.5.13.)

"A signal of harm is never stopped: a report, an objection, a member's vote on a report ... What the members' vote concludes takes effect
while the room is locked." (CC 4.5.13.)

"An item a holder quarantined stays held, and its release waits for a holder." (CC 4.5.13.)

## The rules (as the Constitution session answered on 2027-01-01, CIRISConstitution#338, answers 4 and 5)

The cell reads "any other window of the room=stopped". The session's answers: "It takes effect: the cell is wrong, and so is the model where it follows
it. ... an objection is a signal of harm, and 'What the members' vote concludes takes effect while the room is locked.' Any member but the author
lands it, and it is counted over those seated at the head the act names, so it needs no holder." And: "Four are stopped: `default_content`,
`default_standing`, `default_irreversible` and `community_invite`. ... The others go on: the ballot window, a candidate's grace, the members'
fallback on a report, the members' check on a holder's act, and the end a seat's row states." "A window's two rows are reached as what the window
concludes is reached."

R1. **Four windows are stopped.** A `window:held` or `window:landed` row of `default_content`, `default_standing`, `default_irreversible` or
`community_invite`, with the lock in its causal past, concludes nothing (`community_locked`): what was proposed before the room locked does not land
after it. A row with no lock in its past, or in a room that still has a duty holder, concludes. Class `other_window`; plants `lock_window_all_exempt`
(every window row concludes), `lock_every_window_stopped` (the table's cell as it reads: every window but the election's stopped).

R2. **The members' check on a holder's act takes effect.** `moderation_overturn`: its receipt and landing conclude in a locked room. Class
`check_window`; plant `lock_check_stopped`. The members' fallback on a report likewise (class `fallback_window`, plant `lock_fallback_stopped`).

R3. **The ballot window, a candidate's grace, and the end a seat's row (or a deputy's edge) states go on.** Class `window_row`; plants
`lock_election_window_stopped`, `lock_seat_end_window_stopped`. "A room with a standing seat is not locked, so that landing is never after a lock it could change."

R4. **A quarantine's release waits for a holder.** The table stops `quarantine:{state}`, `slashing:{outcome}`, `watchlist:{id}` and
`moderation:{allegation_type}` as acts under a duty. The model gives them no lock class: a lone act concludes only where its signer holds the duty
at the heads it names, and a room with no duty holder has none. So the former holder's release of its own withhold concludes nothing (case Q02) and
the withhold stays. The session: the sentence "will read 'stays held unless the members lift that act'". No planted break of its own: a break of it is a
break of `lone_holder`, whose plants are in `check_lone_acts.py`.

**The cell** is the kernel's own (`data/lock_table.tsv`, which the Constitution vendors), the row `window:{state}`, `by_act`: "the ballot window and a candidate's grace=exempt; the
members' fallback on a report=exempt; the members' check on a holder's act=exempt; the end a seat's row states=exempt; any other window of the room=stopped". Each phrase has a
class in `LOCK_FAMILY` and in the crate's `LOCK_CLASSES`: `window_row`, `fallback_window`, `check_window`, `seat_end_window` (the end a seat's row or a deputy's edge states:
`window_class`, `stopped_window`) and `other_window` (the four stopped windows). `check_lock_classes.py` holds every phrase to a class and every class to the file; a phrase no class
names is caught; the planted break `lock_seat_end_window_stopped` turns the new class.

## How the window rows reach the lock

The one reading of which room a window row is of is `window_room`: an election's window rows name the election id, which names the room;
a seat's end names its seating row; any other window names its opener. `window.rule` asks `lock_blocks` for a receipt or a landing (the
window layer does not call the seat rule for them); `seat_rule` asks it for the election's and the seat's end's rows.

## Asked

Nothing open. Answers 4 and 5 of the session settled the two questions this page carried.
