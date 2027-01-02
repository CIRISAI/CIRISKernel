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

## A notice on a hash match (#193)
6. **T6 The owner of the node of detection signs it.** CC 4.5.3, "Notice admission": "The one exception is `PerceptualHashCsam` on a hash match: the owner of the node where
   the detection occurred signs it (CC 4.5.7)." CC 4.5.7: "The person who owns the node where the detection occurred signs that notice", "The owner's notice names that row
   [the `detection:*` row], and a node admits the notice when its signer owns the node that signed the detection." A notice on the basis `perceptual_hash_csam` that cites
   exactly one `detection:*` row in its past, signed by a key that is, or speaks as the person of, a live owner of the key that signed that row (`agent_owners`: an
   owner-binding of the node not withdrawn), concludes without the `takedown` duty (`detection_owner_signs`). It rests on no duty seat, so no end of a seat ends it; the
   reversal by a review holder still takes it down (`act_in_force`). A notice that names no detection row has no node of detection: the fact is not given and it reads as
   no, so it needs the duty as before. Plants `hash_owner_unread`, `hash_owner_any_signer`.

## A notice on a hash match (#193)
6. **T6 The owner of the node of detection signs it.** CC 4.5.3, "Notice admission": "The one exception is `PerceptualHashCsam` on a hash match: the owner of the node where
   the detection occurred signs it (CC 4.5.7)." CC 4.5.7: "The person who owns the node where the detection occurred signs that notice", "The owner's notice names that row
   [the `detection:*` row], and a node admits the notice when its signer owns the node that signed the detection." A notice on the basis `perceptual_hash_csam` that cites
   exactly one `detection:*` row in its past, signed by a key that is, or speaks as the person of, a live owner of the key that signed that row (`agent_owners`: an
   owner-binding of the node not withdrawn), concludes without the `takedown` duty (`detection_owner_signs`). It rests on no duty seat, so no end of a seat ends it; the
   reversal by a review holder still takes it down (`act_in_force`). A notice that names no detection row has no node of detection: the fact is not given and it reads as
   no, so it needs the duty as before. Plants `hash_owner_unread`, `hash_owner_any_signer`.

## One answer for whether an act is in force (#208)
7. **T7 In force, the members' lift included.** CC 4.5.13, "The members' check": a duty holder's single signature "takes effect at once, and the members may lift it", by
   `objection:raised` rows that name the act; "Short of that count when the window closes, the act stands." The counted lift ROW (`seat.act_in_force`) and the count of
   objections (`moderation.lift_standing`, no row) were two halves. `moderation.in_force(S, act, own, lift)` is the one answer: the act is in force by the end rule, not
   lifted by a counted lift row, a takedown not reversed, AND not lifted by the members' objections, for which the host states the facts of the count (`lift`: the
   arguments of `lift_standing`). `withdraws.takedowns` reads it, so a takedown the members lifted reaches no row.
8. **T8 What no lift reaches** (`lift_reaches`). CC 4.5.13: "A removal on an immediate-removal basis is not objectable." A takedown on one, or on a basis outside the
   closed set, is not lifted by any count (`seat.liftable_basis`); every other lone act is reached. "A moderator's ruling on a report filed privately is not objectable,
   and no objection row names the report or its reporter" and "A removal from the roster, apart from an agent's key, was never a moderator's act and has its own door"
   are no lone act of a duty holder that the kernel holds: a host presents no objection to them, and no case reads them. Plants `in_force_lift_unread`, `lift_reaches_all`
   (`check_act_in_force.py`).
9. **T9 A row that is no act (#251).** `seat.act_in_force` is read for three kinds of row: a quarantine marker, a slashing verdict and a takedown notice. `seat.act_answer`
   is the typed answer over the same arguments: `in_force`, `not_in_force`, or `not_an_act` for every other held row (a member's plain report, a flag by a key that is in no
   room, a content withhold: a flag row is no lone act until its signer is read to hold `moderate`, and that is `content_withhold`'s question, with the signer's own withdrawal
   read by `moderation.item_state`). A row that is not held is `not_in_force`. `act_in_force` keeps its answers: for the three kinds it is `act_answer == in_force`; for any
   other kind it is whether the row concluded, which is "concluded" and not "in force" (derived from the code of 0.22.0; no sentence of the text asked for it). Plants
   `act_answer_concluded`, `act_kind_not_act` (`check_act_in_force.py`).
   **What ends a quarantine marker.** The text: "a withhold outranks a release whatever their instants, holding until a release names the withhold it lifts". The model ends a
   marker by a release that names it and is in force, by the end of its signer's `slash` seat (the end rule), and by the members' lift. The model does NOT end it by its author's
   plain withdrawal of the marker: a `withdraw` row by the author naming it leaves it in force. No sentence of this page says a withdrawal ends a marker; a host that treats one as
   ending it goes beyond the model (a finding, reported and not changed).

## Asked
- **"Reported" and a private report (#189).** CC 4.5.13, "Two acts, not one": "A **report filed privately with the duty holder** (a named moderator) opens no window and
  is not shown to the room". A private report is no row the other readers hold, so the kernel reads no recusal from it. Pulling one way: "an item they ... reported"
  says nothing of the way it was reported. Pulling the other: a recusal only the duty holder can see is unreadable by any node, and a node that concluded a reversal
  cannot be told to undo it. **Does "reported" cover a report filed privately?** Not built: the kernel reads the public `content_class:reported` rows only.
- **"An act that names them" (#189).** For a takedown notice the text does not say which persons besides the content's author the notice names (its claimant is its
  signer, case (a)). **Which persons does a takedown notice name, beyond the signer and the author of the content?** Nothing more is read for a takedown.
- **A private room (#193).** CC 4.5.7, "Detection in a private room": "Ownership is read from the owner-binding inside the room, which is a row of the room and names no
  identity. A node admits the notice when its signer owns, by that row, the room key that signed the detection." The kernel reads the owner-binding rows it holds (as
  `agent_owners` does) and reads no room-key class apart. **Is the owner-binding of a private room read by the same rows as a public room's, with the room key as the
  owner?** Read so; a room key that is the owner's person is read as the person.
- **A private room (#193).** CC 4.5.7, "Detection in a private room": "Ownership is read from the owner-binding inside the room, which is a row of the room and names no
  identity. A node admits the notice when its signer owns, by that row, the room key that signed the detection." The kernel reads the owner-binding rows it holds (as
  `agent_owners` does) and reads no room-key class apart. **Is the owner-binding of a private room read by the same rows as a public room's, with the room key as the
  owner?** Read so; a room key that is the owner's person is read as the person.
- **A takedown that stands again (#208).** A takedown the members lifted, and then a lift withdrawn, or a new takedown that names the same row. CC 4.5.13 says "No second
  bite. The moderator whose act was lifted MUST NOT take the same act on the same item again. Another holder of the duty MAY act on it, and so MAY the same moderator on
  new facts stated in the act." It says nothing of an objection withdrawn after the lift counted (CC rc26 only: "An objection that its signer's person withdrew is no voice
  of a lift that has the withdrawal in its past", and that is read per objection, not for a lift that once stood), nor of what a reader holds of a row that came back in
  between. **Where the lift was counted from objections and one of those objections is later withdrawn, is the act in force again from that withdrawal?** Not built: a
  count is read where the host states it, and no reader's earlier answer is kept.
