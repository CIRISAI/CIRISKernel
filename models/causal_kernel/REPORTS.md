# What a report is after a withhold

Model: `moderation.py` (`seat_ends`, `row_counts`, `withhold_reading`, `report_word`, `report_result`, `item_result`), checked by
`check_reports.py`. Text: CC 4.5.13 at `e7fd4ec6`, which gets these sentences in its next edition. Today `report_state` reads only whether a
withhold stands, so an item whose withhold was taken back after the window closed with no vote is removed, and `item_state` shows an item whose
withhold is out of force.

## The rules
1. **R1 A withhold counts.** A withhold is a `content_class:*` flag on the item signed by a holder of `moderate` at the head it names. It counts at
   a reader unless (a) the end of its signer's seat is in the withhold's own past, or (c) the seat's end is held, the withhold is not in that
   end's past, and no row the reader signed has the withhold in its past and not the end. In (a) and (c) the row answers nothing and is as if not
   held. No arrival order and no instant is read.
2. **R2 It answers reports.** A counting withhold answers every report of its item, except a report that has the withhold's end in its past, or
   whose window's landing is in the withhold's past. Reports of one item are one matter.
3. **R3** An answered report is never removed for want of votes, and its votes are not tallied (a moderator acted), except as R6 says.
4. **R4 Taken back.** A withdrawal by the withhold's signer (any live device of the person) that ended a standing withhold: the item is shown
   again. The withdrawal is a keep only where it counts by the same cases as R1, read for the withdrawal against the end of its signer's seat. A
   withdrawal signed after the seat's end ends the withhold but is no keep: read as R6.
5. **R5 Lifted.** Lifted by the members: consent-gated, never plain again. Withdrawal in the lift's past: taken back (shown); lift in the
   withdrawal's past: lifted (gated); neither in the other's past: gated.
6. **R6 Out of force.** A counting withhold whose signer's seat ended with no clean receipt by another holder of `moderate`. No moderator's act
   stands in the window, so the votes are read: `for` carried keeps; anything else gates; never removed. A clean receipt keeps it standing. It
   gates only through a report the withhold answered: an unreported item is shown.
7. **R7** Where the host cannot say (a reading waits or a fact is not given), the item is gated and never removed.
8. **R8** One reading per report (not answered, standing, taken back, lifted, out of force, cannot say) that `report_result` and `item_result`
   both use, so they never disagree.
9. **R9** A new report after a release is a new matter only where it has the release in its past: a producer that holds the release names it.

A takedown under a legal basis, a contested count and a private report stay as they are.

## What the model reads
The seat end of a signer is its own lay-down of `moderate` or a counted unseat naming it (`seat_ends`). R6 is the end rule of
`seat.act_in_force` (E1 to E8, receipts included). The item over several reports is removed where any report reads removed, else taken down, held,
gated, shown. Cases and plants: `check_reports.py` (39 cases in both arrival orders; 8 plants).

## Settled with the text's owner
- A withhold signed after an undefended close stands and is held ("gated" meant only "never removed").
- A signer may always withdraw their own row. A withdrawal that fails (a) or (c) still ends the withhold, is no keep, and reads as out of force
  (R6), also where another holder's clean receipt had kept the withhold standing: gated without votes, shown where `for` carried.
- An answered report's votes are not tallied at all (R3), except R6.
- The seat's end is read as the member's lay-down of the duty, a counted unseat (the members' recall) or the member's own resignation from the
  room, each with a case for (a), (b), (c) and the reader's own row.

## Undecided
- Several reports of one item. `moderation.combine_reports` takes the worst state, so a vote to keep on one report beside a second, concurrent
  report on which nobody voted REMOVES the item the members voted to keep. Asked of the text's owner; the case is marked UNDECIDED.
