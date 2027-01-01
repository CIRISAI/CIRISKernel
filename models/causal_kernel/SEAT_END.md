# The end a duty seat's own row states

The rows of the reading are `seat.py` (`send_held`, `send_land`, `seat_end_landings`, `seat_end_closed`; `Seats` reads the last one)
and `check_seat_end.py`, which holds each rule below to a case and each rule to a planted break. Issue 185 of the kernel.

The text is the Constitution at `origin/rc26`, CC 4.5.13 ("One result on every node"), with CC 4.5.4 ("Single-point warning +
recall": "or a member closes the seat at the end its own row states") and CC 3.1.3 (`window:{state}`). The sentences of CC 4.5.4
and CC 4.5.13 used here read the same at rc24, the pin of the tables, and at rc26. Nothing in this page changes at the re-pin.

Before this page the kernel read a stated end as nothing: "a duty seat's stated end does nothing until a landing closes it, which is
no part of this release" (`ELECTION.md` R26, case H06). Case H06 still holds: with no landing the seat stands.

## The rows

| Row | The model's row | Carries |
|---|---|---|
| the seating row | an offer (a founding record, a conferral) | `expires_at`, the end it states |
| held row | kind `ewin` (`window:held`) | `seat` the seating row it names, no election (`eid` none), `at` the signer's own instant |
| landing | kind `eland` (`window:landed`) | `held` the held row it names, signer the held row's |

## The rules

R1. **Two rows close it.** "The end a seat's own row states closes by the same two rows, the held row naming the seating row."
(CC 4.5.13.) "The same two rows" are the election's ballot window's: "a held row, naming the election id where an opener would stand
..., and a landing that names that held row. One key signs the held row and its landing." (CC 4.5.13.) Here the held row names the
seating row. A landing closes the duty seats its seating row gives; nothing else closes a stated end.
Plant `seat_end_unread`.

R2. **When the end has run.** "That end has run when the held row's `asserted_at` is not before it, and no node's clock is read."
(CC 4.5.13.) The end is the seating row's `expires_at`; the held row's instant is `at`. Run: `at` is not before `expires_at`
(equal counts). A held row or a seating row that states no instant is not run: a fact the row does not state is a missing fact, as
in CC 3.1.3.2. Plants `seat_end_before_unread` (a held row before the end counts), `seat_end_instant_unread` (no instant is read).

R3. **Until the landing the seat stands.** "Until that landing the seat stands for every row." (CC 4.5.13.) A held row with no
landing, a landing whose held row is not held (it waits for it), and an end long passed with no row of its closing, all leave the seat
standing, for every row. Case S03 is H06 of `ELECTION.md`.

R4. **Who signs.** The two rows are the election's window rows' kind, so the election's rule for their signer holds: "signed by one
member of the roster ..., one key signs the held row and its landing" (CC 4.5.13). The signer is a member of the room read at the
newest counted changes in the held row's own past; the landing is signed by the held row's signer. The text of the seat's end states
"the same two rows" and no other signer rule. Plants `seat_end_non_member`, `seat_end_any_signer`.

R5. **Which seat.** The end belongs to the seating row that states it, and the landing closes the duty seats that row gives. It
closes no member seat: the text speaks of "the seat" a duty seat is, and a duty seat "stands on a member" (CC 4.5.4), so a holder whose duty
seat has closed stays a member. Another seating row's seats stand (case S11: a conferral's end leaves the conferrer's seat).

R6. **An end like any other.** "The landing is an end read at the head it names." (CC 4.5.13.) A row reads the end where the
landing is in its causal past, as it reads a holder's withdrawal of the seat's row; a row that has the landing beside it (concurrent,
or at an older head) reads the seat as standing (case S14). So the lock (no duty holder in the past), the election (an acceptance
"concludes only where the room is locked in its causal past") and `lock_since` read it with no rule of their own. "Where that end is
the holder's withdrawal of the seat's row, the acceptance names it under cites" (CC 4.5.13): the landing is named there the same way,
so `election_now` lists it in `cites` (plants `seat_end_unnamed`, `seat_end_lock_since_unread`). The lock's shortcut ("nothing in the
past ends a seat") counts the landing (plant `seat_end_shortcut_unread`).

## As built, and what it leaves

* As built: the landing is read as a withdrawal is read, from the rows a reading holds that have it in their past. The text says the
  landing "is an end read at the head it names"; the model gives the landing no head of its own (see Asked 2).
* A landing in a locked room: the window rows of a seat's end are the election's kind of row, which the lock lets conclude
  (`LOCK_TABLE` class `window_row`). Issue 187 ("the lock: a window of the room that is no ballot window...") changes the class of
  these rows; see `LOCK_WINDOWS.md`.

## Answered (the Constitution session's answers of 2027-01-01 on CIRISConstitution#338)

1. "The ballot window's landing. The sentence was written of it and still means it. ... Your model's choice is also right and is stated now: where
   the last seat ended by the landing of its stated end, the acceptance names that landing under `cites`, as it names a holder's withdrawal of the
   seat's row." Built as R6 (`election_now` `cites`).
2. "None: a landing names no head, as the payload table says. 'Read at the head it names' was wrong. The landing is an end as a holder's withdrawal of
   the seat's row is, and it is read at the newest heads of the room's roster in its own past. A row with the landing in its past finds the seat
   ended. Any other row counts at its own head." This is R6 as built: the model gives the landing no head.
3. "The election's rule, as your model reads it. ... a person the room's roster seats at the newest heads in the held row's own past, any live key of
   theirs, and the same key signs the landing." Cases S17 (another key of the same person lands it: nothing) and S18 (any live key signs both:
   the seat closes). The rule R4 above is this answer.

The lock lets these two rows conclude (answer 5: "the end a seat's row states" goes on; `LOCK_WINDOWS.md`). The sentences "Issue 187 changes the class" above are
out of date: the class stays `window_row`.
