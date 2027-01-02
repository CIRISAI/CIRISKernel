# What a report is after a withhold

Model: `moderation.py` (`seat_key`, `seat_ends`, `row_counts`, `withhold_reading`, `report_word`, `report_result`, `item_result`), checked by
`check_reports.py`. Text: CC 4.5.13 at `v1.0-rc24`, which gets these sentences in its next edition (CC 8.3.4 lists them as open). Before 0.15.0
`report_state` read only whether a withhold stands, so an item whose withhold was taken back after the window closed with no vote was removed, and
`item_state` showed an item whose withhold was out of force.

## The rules
1. **R1 A withhold counts.** A withhold is a `content_class:*` flag on the item signed by a holder of `moderate` at the head it names. It counts at
   a reader unless (a) the end of its signer's seat is in the withhold's own past, or (c) the seat's end is held, the withhold is not in that
   end's past, and no row the reader signed has the withhold in its past and not the end. In (a) and (c) the row answers nothing and is as if not
   held. No arrival order and no instant is read. **The seat** is the one the act stands on: the seat its signer's own key holds at the head it
   names, else the seat held there by the key its signer speaks for (a moderator acts from any live device). A counted end or a counted removal
   from the room ends the seat of the key it names. A lay-down and a resignation are the person's: they end the person's seats, whichever of
   their devices signed.
2. **R2 It answers reports.** A counting withhold answers every report of its item, except a report that has the withhold's end in its past, or
   whose window's landing is in the withhold's past. Reports of one item are one matter.
3. **R3** An answered report is never removed for want of votes, and its votes are not tallied (a moderator acted), except as R6 says.
4. **R4 Taken back.** A withdrawal by the withhold's signer (any live device of the person) that ended a standing withhold: the item is shown
   again. The withdrawal is a keep only where it counts by cases (a) and (c) of R1, read for the withdrawal against the end of the seat the
   withhold stood on; it needs no head. A
   withdrawal signed after the seat's end ends the withhold but is no keep: read as R6.
5. **R5 Lifted.** Lifted by the members: consent-gated, never plain again. Withdrawal in the lift's past: taken back (shown); lift in the
   withdrawal's past: lifted (gated); neither in the other's past: gated.
6. **R6 Out of force.** A counting withhold whose signer's seat ended with no clean receipt by another holder of `moderate`. A clean receipt keeps
   it standing. Another moderator's approve-to-keep that counts then keeps the item. Else the votes are read, those of all the item's reports
   together (R10): shown where every count kept it and at least one did; anything else gates; never removed. Those counts answer a later report as
   any count does. It gates only through a report the withhold answered: an unreported item is shown.
7. **R7** Where the host cannot say (a reading waits or a fact is not given), the item is gated and never removed.
8. **R8** One reading per report (not answered, standing, taken back, lifted, out of force, cannot say) that `report_result` and `item_result`
   both use, so they never disagree.
9. **R9** A new report after a release is a new matter only where it has the release in its past: a producer that holds the release names it.

10. **R10** Several reports of one item: below.
11. **R11 A moderator's approve-to-keep counts** by the cases of R1, its signer having held `moderate` at the head it names (`keep_counts`). It is
    not an act that must stay in force: one signed before its signer's seat ended goes on counting, receipt or none. Before 0.15.0 a host read it
    with `act_in_force`, so an item a moderator kept could be removed because that moderator left.
12. **R12 The item under a withhold that answers no report.** A withhold signed after the votes of a report landed, with the landing in its past,
    answers no report of that window (R2) and still holds the item while it stands, and gates it once lifted. Taken back, it leaves what the
    earlier count decided: the withdrawal is a keep for the reports the withhold answered and for no other.
13. **R13 Several withholds that answer one report.** Held while any stands; else gated where any was lifted; else shown where any was taken back (the
    withdrawal is a moderator's keep); else, where they all fell, R6.

14. **R14 The lift by objections** (`item_answer`). The members' lift is a count over the instants a node first held the objections, and no row. The
    host says which withholds it counted as lifted, and over which objections. A withhold that counts (R1) and was lifted is lifted (R5), whatever its
    signer did with it since: a count and a withdrawal have no order in the rows, and no arrival order is read. A report that has every one of those
    objections in its past has the lift in its past (R9). `item_answer` also gives what each report makes of the item, with R10 read in.

15. **R15 The item's own room (#177).** A duty holder acts for the room the duty is in. A withhold counts for an item only where it is placed in the
    item's room, and an approve-to-keep counts only where it is placed in the item's room. CC 4.5.13 (rc24 and rc26): "A `content_class:{class}` row
    against an item, placed at the room's scope and signed by a holder of `moderate` over that room, is a withhold", and "A `ballot:moderation_action`
    row whose choice is `for`, signed by a holder of `moderate` over the room, is an approve-to-keep". A flag or a keep of another room is as if not
    held: it answers nothing, holds nothing and gates nothing. **The host hands in the item's room** (`item_room`) to every reading that takes an item
    (`item_result`, `item_answer`, `report_word`, `report_result`, `item_state`, `keep_counts`); it is never read as "the same as the flag's". One function
    lists an item's withholds (`withholds_of`). Plant `item_room_unread`.

16. **R16 A report counts only where its opener counts (#178).** Only a member opens a report's window: the report is the `content_class:reported` proposal, and
    `window.rule` concludes it only where its signer is a member seated at the head it names ("its opener is the `content_class:reported` proposal", CC 4.5.13, "How the
    fallback closes"). A report the host hands in that is not held, or did not conclude under that rule, is as if not held: it opens no window, it is left out of
    `item_result` and of the list of `item_answer`, and nothing is removed for it (`report_counts`, `counted_reports`; plant `report_opener_unread`).

17. **R17 Several keeps, several landings (#179).** A report can have several keeps (two moderators each keep it), and one count can be landed by several members'
    rows. CC 4.5.13: "An approve-to-keep, and a count of votes, answer every other report of the item that does not have them in its past, a concurrent one
    included. A report that has a decision in its past is a new matter as to that decision." Each keep is a decision: it answers another report unless ITS row is
    in that report's past, so a report is answered by the keeps of another report unless it has every one of them in its past (`keeps_answer`). A count of ballots
    is one decision whoever signed its landing: it answers another report only where none of its landings is in that report's past (`count_answers`). The host
    states every keep row (`keep_rows`) and every landing (`landings`) it holds; none stated answers every other report. Plants `keeps_first_only`,
    `landings_first_only`. The second sentence, read for a count landed by several rows, is this page's reading: see "Asked".

18. **R18 An objection signed after the release is no voice (#180).** An objection that has, in its own past, a counting withdrawal of the withhold (R4) was signed
    knowing the withhold was over: it is no voice of the members' lift of it. Where neither has the other in its past there is no order, and the objection counts as
    before (R5, R14). `objection_after_release(S, withhold, objection)` answers it over the rows; the host states the answer as the third field of each objection it
    hands to `lift_standing` and `objections_missing` (`(by, first_held, after_release)`). Plants `after_release_counts`, `release_order_any_withdrawal`.
    **The freshness window argument of both functions is gone.** CC 4.5.13 at `v1.0-rc26`, "The members' check", no longer has the sentence "An objection counts at a
    node only where the node first held it within the freshness window `W` of its signed instant" that `v1.0-rc24` has; the host states no signed instant.
    Changes at the re-pin: rc26 adds "An objection that its signer's person withdrew is no voice of a lift that has the withdrawal in its past." (not built here:
    it is the objection's own withdrawal, a different row from the withhold's).

19. **R19 The removal of an undefended report is held for the window before the bytes go (#188).** CC 4.5.13, "How the fallback closes" (in rc24 and rc26): "The removal
    of an undefended report is withheld for the `CommunityStandards` window of CC 4.5.3 before the bytes are deleted, and a lift by the members within that window
    restores the item, as for a notice of that basis." The answer `removed` says the item is held back at once and its bytes are NOT yet deleted: the host keeps them
    withheld for `removal_withheld(state)` seconds (the `CommunityStandards` window of `seat.BASES`, 30 days), counted on each holder's own clock from the instant it
    executes the tombstone, and then deletes them. Every other state names no window. Plant `removal_window_unread`. **The lift is not read:** CC 8.3.4 lists it open.

Votes beside a moderator's keep decide nothing on that report, and still answer a later report that has the keep in its past and not the votes.

A takedown under a legal basis, a contested count and a private report stay as they are.

## What the model reads
The seat end of a signer is its own lay-down of `moderate`, a counted unseat naming it, or its person's resignation (`seat_ends`). R6 is the end rule of
`seat.act_in_force` (E1 to E8, receipts included). The item over several reports is the first of these that any
report reads: taken down, removed, held, gated, shown. Cases and plants: `check_reports.py` (93 cases in both arrival orders; 20 plants).

## Asked
- **A report by a member who was removed (#178).** A report whose signer was removed from the room, naming the head older than the removal, with the removal
  concurrent with the report (neither in the other's past). `window.rule` concludes it, for the roster at the head it names has the member; where the removal is in the
  report's past, H1 refuses it (an older head than a counted change in its own past), and it does not count. For a withhold the text says it counts "only in two
  cases. The end has the withhold in its past, or a row the reader signed has the withhold in its past and not the end" (CC 4.5.13, "When a moderator's act counts").
  Pulling one way: a report is a member's proposal, and the test of the ends is stated for a moderator's act. Pulling the other: the same sentence's reason (a row
  signed by someone who had already lost the seat should not count). **Does a report by a removed member, concurrent with the removal, count by the reader's own row
  only?** Not built: the model reads the concurrent case as a report that counts.

- **One count, several landings (#179).** The text says a report "that has a decision in its past is a new matter as to that decision" and that a count of votes
  is a decision. It does not say whether a count landed by two rows is one decision or two. Read as one (this page): a report with either landing in its past is a
  new matter as to the count. Read as two: the count answers a report unless every landing is in its past, as a keep does. **Is a count landed by two members' rows
  one decision, new as soon as a report has either landing in its past?** Built as one decision; the other reading is one line (`count_answers`).

- **An objection signed after the withhold was taken back (#180).** CC 4.5.13 says of the lift: "The act is lifted when a strict majority of the members seated at the
  head the act names, the act's author apart, has objected within the 48-hour window", and of the withdrawal: "A lift leaves the item shown only where it has such a
  withdrawal in its past." No sentence says that an objection which has the withdrawal in its own past is no voice. Pulling one way: such an objection was signed of
  an act that was over. Pulling the other: the text counts every member's objection in the window and sets apart only the author, the non-member and (rc26) an
  objection its signer withdrew. **Is an objection that has the withhold's counting withdrawal in its own past no voice of the lift?** Built as the issue states
  it (no voice); a host that states the field false for every objection reads the text as it stands.

- **The lift of an undefended report's removal (#188).** CC 4.5.13 says "a lift by the members within that window restores the item, as for a notice of that basis", and
  CC 8.3.4 lists it as open: "No sentence says which row the objections name, nor whose voice is set apart. The reference kernel answers Removed at the close and
  reads no lift." **Which row do the objections name (the report, the tombstone of the report, the item), and whose voice is set apart (the reporter, the item's
  author)?** Not built: `item_answer` answers `Removed` at the close and reads no lift; the host keeps the bytes withheld for the window.

## Settled with the text's owner
- A withhold signed after an undefended close stands and is held ("gated" meant only "never removed").
- A signer may always withdraw their own row. A withdrawal that fails (a) or (c) still ends the withhold, is no keep, and reads as out of force
  (R6), also where another holder's clean receipt had kept the withhold standing: gated without votes, shown where `for` carried.
- An answered report's votes are not tallied at all (R3), except R6.
- The seat's end is read as the member's lay-down of the duty, a counted unseat (the members' recall, or their removal of the member from the room) or the member's own resignation from the
  room, each with a case for (a), (b), (c) and the reader's own row.

## What the model reads as an end (R1, R4)
`seat_ends` takes the ends from `seat.ends_of` and the member's resignation. A counted unseat ends the seat of the key it NAMES, not of its
person: a recall naming another key of the moderator's person ends nothing here (case: the withhold stands, held). A resignation is its
person's from any device, as the seat lane reads it (the link must be in the row's own past). Whose seat ended is the seat lane's answer
(`act_in_force`); `same_person` is kept for who signed a withdrawal and for the reader. A lay-down is the person's and ends both seats of a person seated by
two keys, and it is read from any device of theirs, the one that signed the withhold or another (`lays_down`; plant `lay_down_by_key`). A withhold
signed on a device that holds no seat stands on the seat of the key it speaks for, so a recall naming that key ends it (`seat_key`; plant
`seat_of_signer`). A counted unseat naming one of a person's two seated keys ends that key's seat only, so the withhold by the other key stands (case). An end is
relevant to a row only where no later seating of that key in `moderate` stands after it in the row's own past (`seat.seated_after`): a
moderator recalled and seated again counts again (cases; plant `reseat_unread`). `seat_ends` reads only ends that count for the reader
(`cut().counts`, not stale); a recall whose count is contested by a concurrent removal of a voice is not concluded and ends nothing (case; the
filter has no plant of its own: such a row never concludes in the model's world).

## R10 Several reports of one item (settled with the text's owner)
A decision on one report answers every other report of the item that does not
have the decision in its past. A decision is a moderator's act that counts (a withhold, a keep) or a count of ballots, whatever it carried, and
one that is concurrent with the report answers it too. A report is undefended only where no decision answers it and no ballot was counted on it. A
report that has a decision in its past is a new matter as to that decision, so an item decided once is still removed on a later report that names the
decision and that nobody answers.
Each report is read first with the others' decisions (`moderation._effective`), and the readings are then combined in the order above
(`moderation.combine_reports`). Within one report: taken down first; a moderator's
act that counts decides as R3 to R6 say, and no ballots are tallied beside it; else over the counts: kept only where every count kept it,
otherwise gated (one counted but uncarried is enough once the window closed); else removed once closed, shown while open. A report that has
the decision in its past is a new matter and is read alone. Only COUNTED ballots answer another report: ballots in a window a withhold answered
were set aside and answer nothing, unless that withhold fell (R6). A contested count sets no gate and writes no tombstone (CC 4.5.13): it answers the item's other reports like any count, and keep beside contested is shown; contested alone is shown. Cases and plants `r10_no_inherit`,
`set_aside_answers`, `keep_beats_against` in `check_reports.py`.
