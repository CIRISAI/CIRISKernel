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
gated, shown. Cases and plants: `check_reports.py` (55 cases in both arrival orders; 12 plants).

## Settled with the text's owner
- A withhold signed after an undefended close stands and is held ("gated" meant only "never removed").
- A signer may always withdraw their own row. A withdrawal that fails (a) or (c) still ends the withhold, is no keep, and reads as out of force
  (R6), also where another holder's clean receipt had kept the withhold standing: gated without votes, shown where `for` carried.
- An answered report's votes are not tallied at all (R3), except R6.
- The seat's end is read as the member's lay-down of the duty, a counted unseat (the members' recall) or the member's own resignation from the
  room, each with a case for (a), (b), (c) and the reader's own row.

## What the model reads as an end (R1, R4)
`seat_ends` takes the ends from `seat.ends_of` and the member's resignation. A counted unseat ends the seat of the key it NAMES, not of its
person: a recall naming another key of the moderator's person ends nothing here (case: the withhold stands, held). A resignation is its
person's from any device, as the seat lane reads it (the link must be in the row's own past). Whose seat ended is the seat lane's answer
(`act_in_force`); `same_person` is kept for who signed a withdrawal and for the reader. Not modelled: a person seated by two keys losing the
duty only when both seats have ended (no case).

Two lay-down shapes did not conclude in the test world, so no case covers them (is it the rule or the world?):
1. A lay-down of the founding row by another device: rows `IW` (room g: p1, p2 hold `moderate`; p3, p4 members), `DEV` (p1's self roster `la`, p1b added
   by `oa` and accepted by `aoa`; p1b admitted to g by the counted `mb1`), the withhold `f1` by p1, then
   `ST.withdraw("ld", "p1b", "g", ("g", "f1"), scope="moderate")`. `ld` is not concluded.
2. A withdrawal of a conferral's acceptance: rows `IW`, `dt` (p1 confers `moderate` on p3, counted, cosigned by p2 only), `ST.accept("ac", "p3",
   "dt")`, the withhold `f3` by p3 at head `dt` naming `ac`, then `ST.withdraw("ld3", "p3", "ac", ("ac", "f3"))`. `ld3` is not concluded. A
   lay-down of the offer `dt` itself does conclude (case).

## R10 Several reports of one item (settled with the text's owner)
"Undefended" belongs to the item's matter, not to one report. A decision on one report answers every other report of the item that does not
have the decision in its past. A decision is a moderator's act that counts (a withhold, a keep) or a count of ballots, whatever it carried. An
item is removed only where no report of it was answered and none had a ballot counted.
Combination (`moderation.combine_reports`, each report read first with the others' decisions by `_effective`): taken down first; a moderator's
act that counts decides as R3 to R6 say, and no ballots are tallied beside it; else over the counts: kept only where every count kept it,
otherwise gated (one counted but uncarried is enough once the window closed); else removed once closed, shown while open. A report that has
the decision in its past is a new matter and is read alone. Only COUNTED ballots answer another report: ballots in a window a withhold answered
were set aside and answer nothing. A contested count sets no gate and writes no tombstone (CC 4.5.13): it answers the item's other reports like any count, and keep beside contested is shown; contested alone is shown. Cases and plants `r10_no_inherit`,
`set_aside_answers`, `keep_beats_against` in `check_reports.py`.
