# What a takedown is and who may answer it

Models: `seat.py` (`reconsideration_rule`, `reviewer_is_author`, `recusal_rows`, `act_in_force`), `withdraws.py` (`taken_down`). Text: CC 4.5.3 and CC 4.5.4 at
`v1.0-rc26` (the crate's tables are pinned to rc24; where rc26 says something rc24 does not, a line says "changes at the re-pin"). Checks:
`check_lone_acts.py`, `check_acts_by_person.py`.

## Who may reconsider a takedown (#189)
1. **T1 A reviewer is recused in three cases.** CC 4.5.4: "A reviewer is recused from a reconsideration of an act they took, of an item they authored or reported, and
   of an act that names them." A `reconsideration:{grounds}` row by a person the recusal names concludes nothing, and where it arrived before the link that shows the
   person it is concluded and has no effect (`reviewer_is_author`, read over every row held).
2. **T2 By person, not by key.** Every party is read as the person, from any live device of theirs: the reviewer where the reconsideration is signed, the others at their
   own row.
3. **T3 The three cases, as the rows show them** (`recusal_rows`): (a) an act they took: the takedown notice's signer; (b) an item they authored: the content's author
   (`act_target_persons`, as before), or reported: the signer of any `content_class:reported` row of the item; (c) an act that names them: the parties an act is against
   (`act_targets`: an unseat's `to`, a marker's key; for a takedown the content's author, already in (b)).
   Plants `recuse_signer_unread`, `recuse_reporter_unread` (`check_lone_acts.py`, `check_acts_by_person.py`).

## What a notice reaches and what its basis requires (#190)
4. **T4 The table of bases is data** (`seat.BASES`, Rust `seat::BASES`). CC 4.5.3: on an immediate-removal basis (`tvec_terrorist`, `ncmec_csam`, `gifct_cip`,
   `perceptual_hash_csam`, `court_order`) "a reachable holder MUST destroy the bytes on receipt of the notice"; on the others "The windows are `Dmca512` 10 days,
   `DsaArticle16` 14 days, `OsaIllegalContent` 14 days and `CommunityStandards` 30 days", "counted on each holder from the instant it executes the tombstone".
   `seat.basis_requires(basis)`: `("destroy",)`, `("withhold", secs)` (then delete), or `("unknown",)` for a word outside the set: the host keeps the bytes withheld and
   destroys nothing. `IMMEDIATE_BASES` and `WITHHOLD_BASES` are the table's halves. Plant `requires_all_destroy`.
5. **T5 A notice reaches every row of its room that commits to its bytes.** CC 4.5.3, "The same bytes in two rooms": "A duty holder's notice counts for every row of the
   room it is placed in that commits to the bytes it names, and for no row of another room." `withdraws.takedowns(S, row)` answers, for a row, the notices in force
   that reach it, each with its `requires` and the digests it `cut`: the notice that names the row, and a notice placed in the row's room whose content row commits to a
   digest the row commits to, later rows included. The new fact is each row's `digests` (Rust `SeatRow::commits_to`, default none): a row that states none is reached
   only by the notice that names it. What is cut is the digests shared with the notice's content row. `taken_down(S, row)` is the ids of these. Plants `reach_any_room`,
   `reach_only_named`, `reach_cut_all`, `takedown_unforced` (`check_takedown_reach.py`).
   "The tombstone of an undefended report reaches the row the report names, and no other" (CC 4.5.3, same paragraph) is the host's: no row but the named one is cut.

## Asked
- **"Reported" and a private report (#189).** CC 4.5.13, "Two acts, not one": "A **report filed privately with the duty holder** (a named moderator) opens no window and
  is not shown to the room". A private report is no row the other readers hold, so the kernel reads no recusal from it. Pulling one way: "an item they ... reported"
  says nothing of the way it was reported. Pulling the other: a recusal only the duty holder can see is unreadable by any node, and a node that concluded a reversal
  cannot be told to undo it. **Does "reported" cover a report filed privately?** Not built: the kernel reads the public `content_class:reported` rows only.
- **"An act that names them" (#189).** For a takedown notice the text does not say which persons besides the content's author the notice names (its claimant is its
  signer, case (a)). **Which persons does a takedown notice name, beyond the signer and the author of the content?** Nothing more is read for a takedown.
