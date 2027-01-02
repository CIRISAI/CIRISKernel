# A Commit of a leaf that has ended (CIRISKernel#172)

Text: CC 5.1 "A Commit of a leaf that has ended", CIRISConstitution `origin/rc26` (read again there for this port, 2027-01-01; first written against `rc25` 64b30068, `formal/mls_commit/ended_leaf.py`, RULE.md rows 8 to 18). Model:
`mls_ended.py`, checks `check_mls_ended.py`. It is read OVER the readings of `mls.py`: "stands by the other rules" is `branch_standing`, or
`branch_standing_from` for a reader that has a start.

**Today.** A Commit is read at the roster head it names and at its own past. A device that has been removed can name an older head, so its Commit stands,
is a head, and spends KeyPackages.

## Rules
- **E1 An end of a leaf** is a concluded row, held: a removal or resignation that unseats the leaf's member from the room (`seat.roster_changes`); the
  removal or revocation of the device's key (`seat.key_evictions`, `seat.key_revocations`); the withdrawal of the device's vouch for the room. The lapse of
  a vouch's term is none, and a vouch replaced by a later one is none. The member is the voice the device had in the Commit's own past.
- **E2 Stale.** A Commit is stale where its sender's leaf has an end that is held and is not in the Commit's past.
- **E2b A sender that knows of its own end.** A Commit that has an end of its sender's leaf in its past stands only where a return after that end is there too: read at
  that past, the device is seated, listed, vouched for and not revoked. Otherwise it does not stand, nor does anything built on it, and it realises nothing. So
  naming its own end makes no device's Commit fresh, whatever tree it states.
- **E2c The other Commits of the group.** The removal or revocation of a device's key ends its vouch for a Commit only where that end is in the Commit's past. The
  Commits before it stand, whoever sent them, and the next takes the leaf out. (From 0.6.20 to 0.15.0 such an end that neither had the vouch in its past nor
  named it in `trusted_through` felled every Commit that carried the leaf.)
- **E3 Realiser** of an end: a Commit of the same group (room, `gen` and `call`) with the end in its past, not itself stale. It is realised where such a Commit
  stands by the other rules. That such a Commit's tree lacks the leaf is what the other rules already ask.
- **E4 Settled.** A stale Commit in the line of a kept realiser of any end it lacks stands as history.
- **E5 Out.** A stale Commit that is not settled does not stand where an end it lacks is realised, nor does anything built on it.
- **E6 Waits.** Where none of the ends it lacks is realised it waits, and so does what is built on it. It heads no branch, spends no KeyPackage and gives no new key.
  Its device stays on the line, and a member realises the end by a Commit on that line.
- **E7 Largest set.** The kept Commits are the largest set that meets E4 and E5.
- **E8 A missing row comes first.** A Commit that waits on a row not held says so, before anything here is asked.
- **E9 A reader's start.** For a reader that has a start, the line is read back to the start and no further. A start whose sender's leaf has not ended stands for its
  reader though a Commit beneath it waits: the reader goes in, and may realise the end on it, which settles the line for everybody. A start the ended leaf sent waits,
  and does not stand once the end is realised elsewhere. The end of its sender's leaf does not unmake a start. Where the reading of a start asks whether another Commit stands (an ask already
  answered; a Commit that decides against a start), it is asked with the ends read: one that waits or is out does neither.
- **E10** A reader that does not hold the end reads as before.

## Answers
For a Commit: stands; does not stand; waits for a row not held (which); waits for an end to be realised (which ends). For a group: its heads as before, and,
where a line waits, its tips: the Commits a member extends to realise the end.

## Quotations, CC 5.1 at `origin/rc26` (the port of 2027-01-01)
- E1, E2: "A leaf ends by a row: the removal or resignation of its member, the removal or revocation of its device's key, or the withdrawal of its vouch." "A Commit is *stale* where its sender's leaf has an end that the reader holds and that the Commit does not have in its past."
- E2b: "A Commit that has an end of its sender's leaf in its past stands only where a return of that leaf after that end is in its past too. Otherwise it does not stand, nothing built on it stands, and it realises nothing."
- E3: "A *realiser* of an end is a Commit that has the end in its past and is not itself stale. It realises the end in its own group, the room's group of one `gen` and one `call`, and in no other."
- E4, E5, E6: "A stale Commit is *settled* where it is in the line of a standing realiser of any end it lacks, and there it stands as history. The question is asked of the leaf and not of each end." "A stale Commit that is not settled does not stand where an end it lacks is realised, and nothing built on it stands. Where none of those ends is realised it *waits*, and so does everything built on it. A waiting Commit is the head of no branch and spends no KeyPackage, and no new key is derived under it. A key derived before stays in use, and no member leaves its line because it waits."
- E7: "The Commits that stand are the largest set that meets these rules, so the rows a reader holds give one answer."
- E9: "For a reader that has a start, a Commit's line ends at that start. So a start whose sender's leaf has not ended stands for that reader, whatever waits beneath it. ... A start is read by this paragraph as any Commit is: one that an ended leaf sent waits or does not stand, and it is a start still. Where a case of a reader's start asks whether a Commit stands, it asks with the ends read. So a Commit that waits or does not stand answers no ask and decides against nothing."
- E10: "A reader that does not hold the end reads the Commit by the other rules alone."
- E2c (the last comment on #172, 2026-12-28): "The removal or revocation of a device's key ends its vouch for a Commit only where that end is in the Commit's causal past. So the Commits before it stand, whoever sent them, and the next Commit takes the leaf out." (CC 5.1, the vouch's end). So the group keeps its head after such an end: cases KE.1 to KE.8 of `check_commit.py` (0.16.0) say it, and the answer of #172's last comment, "the group has no head any more", is the reading of 0.12.3 that the text no longer holds.
- New in rc26: "For a Commit, an end of its sender's leaf is read by this paragraph and not by which row the reader held first (CC 2.4.1.1)." `ends_of_leaf` reads no "held first" fact: unchanged.
