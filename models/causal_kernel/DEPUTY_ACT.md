# A deputy's act counts under the seat it hangs from

`seat.py` (`deputy_edge`, `deputy_edge_stands`, `deputy_chain`, `deputy_act_reason`, `holder_or_deputy`), `check_deputy_act.py`. Issue 186 of
the kernel. `SEAT_RULES_0_14.md` section 1 is the part that stood before: a deputy's edge seats nobody.

The text is the Constitution at `origin/rc26`, CC 4.5.4 ("Deputies") and CC 4.5.5 ("Deputization + attenuation"). Both paragraphs read the
same at rc24, the pin of the tables, and at rc26. Nothing here changes at the re-pin.

## The sentences

"*Deputies.* A deputy acts under its delegator's seat and holds none, so a deputy is no named moderator. Its edge names its delegator's seat
edge in `refs.also.under`, and it needs no membership (CC 4.5.5). A deputy's act counts under the seat it hangs from, where that seat is live at
the head the act names. Where the seat its edge names is held and is not live at that head, the act concludes nothing, `deputy_under_not_held`."
(CC 4.5.4.)

"A deputy acts under its delegator's seat and holds no seat of its own. So a deputy is no duty holder: it is not counted among the holders who
confer, and it does not keep a room from locking. ... A duty holder MAY appoint a deputy under its own seat and needs no grant for it, since
holders are equals however they were seated. `sub_delegation` governs whether a deputy may appoint a further one. The delegation is two
consents, the delegator's and the deputy's, and it ends when the delegator's seat ends. ... A further delegation by a deputy whose edge grants
none concludes nothing, `deputy_sub_delegation_not_granted`. Every sub-delegation attenuates, never expands: `child.scope` is within
`parent.scope`. The chain is depth-capped (five by default). An edge beyond that depth concludes nothing, `deputy_depth_exceeded`. A
`withdraws` against any `delegates_to` in the chain ends everything downstream of it. An act with the withdrawal in its own past does not
count. An act at the withdrawal's head, at an older head or at a concurrent one counts at its own head." (CC 4.5.5.)

"No reference implementation counts a deputy's act." (CC 8.3.4; this page ends that line for the model.)

## The new fact

(Named `under_edge`. `acts_under` is taken: `agent_consent.acts_under` asks whether an agent's row acts under its owner's trace consent. `via`, on the conferral and standing rows, is the same fact for a deputy's act in the node-standing reading, and a name a host row would then have twice on two traits; `SeatRow` gets its own.)

An act row states the edge it acts under: `under_edge` in the model, `SeatRow::under_edge` on the host's row trait (the crate), default none, so a
host that fills nothing reads as before 0.20: no act is a deputy's. The row names that edge among the rows it names, so it waits for it.

## The rules

R1. **A deputy's act counts as an act of the duty it names.** An act of a duty that a holder does alone (a quarantine, a slashing verdict, a
takedown notice, a content withhold, a lone removal of an agent's key, a moderator's keep) counts where its signer holds the duty (as before) or
where it is a deputy's act that counts under the seat it hangs from (`holder_or_deputy`, the one reading). A deputy holds no seat: a deputy's
edge still seats nobody, and is still no conferral (plant `deputy_act_unread`: no deputy's act counts).

R2. **Whose edge, and what it covers.** The act's signer is the edge's delegate (its person, from any live device). The delegation is two
consents: the delegate's acceptance of the edge is in the act's past. The edge's scope covers the duty of the act (plants `deputy_signer_unread`,
`deputy_accept_unread`, `deputy_scope_unread`).

R3. **The seat is live at the head the act names.** The top edge of the chain hangs from a seat row of the room, and its delegator holds that seat,
live over the room at the heads the act names. Where the seat is held and is not live there (its holder laid it down with the lay-down in the act's
past), the act concludes nothing, `deputy_under_not_held`. A lay-down concurrent with the act is not in its past: the act counts at its own head
(case D08). An edge hanging from a row that concluded nothing concludes nothing (plant `deputy_seat_live_unread`).

R4. **The edge ends by its own withdrawal.** A withdrawal of an edge of the chain by its delegator, or by its delegate, ends the act under it
where the withdrawal is in the act's past; one concurrent with the act, or at an older head, counts at the act's own head (plant
`deputy_withdrawal_unread`). "Ends with that seat" is R3.

R5. **A further delegation.** A deputy's own edge (a hop) counts only where the edge it hangs from grants `sub_delegation` (`sub` on the row), and
only with a scope within that edge's (plants `deputy_sub_unread`, and `deputy_scope_unread` for attenuation). The reasons are those the text
names.

R6. **Depth.** A chain of five edges counts; a sixth does not, `deputy_depth_exceeded` (plant `deputy_depth_unread`). The depth is `seat.DEPTH`.

R7. **A deputy keeps no room from locking.** The edge seats nobody; a room whose last holder laid every duty down is locked though it has a
deputy (check_deputy_act `extras`; plant `deputy_edge_seats`, which exists).

## What changes in what stood

A deputy's edge used to conclude nothing (0.14.0, `SEAT_RULES_0_14.md` section 1). It now concludes where the row it hangs from is held (an act
can name only a row that concluded), and it still seats nobody: `Seats` reads no edge as a seat, and a deputy's edge is no seating row of an
election, no own conferral and no change of the room's roster heads (`deputy_edge`). Every answer of `check_duty_seats.py` (who holds which seat)
is unchanged; the one difference is that the edge row is now a concluded row.

## One reading, twice

`conferral_end.py` (E6.depth, E6.no_sub, E6.upstream) reads the same two rules, depth and `sub_delegation`, over a node standing's deputy acts
(`via`, `deputy_depth`). The two read different rows (an act with `via` and a flag, here an offer with `under`, a scope and `sub`), so this page
does not call the one from the other. They are two copies of "a chain of at most five edges, each onward hop granted by the edge above it"; to
join them is a change of the shared rows, and it is left to the coordinator (the round of the DRY consolidation).

## Answered (the Constitution session's answers of 2027-01-01 on CIRISConstitution#338)

6. The act names its edge in `refs.also.under`, a set of exactly one, "on the act as on the edge". `under_edge` is that: the host fills it from
   `refs.also.under` of the act.
7. "As a seat's stated end: by the two rows, and against no clock. A held row that names the edge, and its landing, signed as in 3 above. The end has
   run when the held row's `asserted_at` is not before it, and until the landing the edge stands for every act." Built on the seat's end reading
   (`seat_end_closed`, one function): R9 below, cases D20 to D23, plant `deputy_edge_end_unread`. The reason is `deputy_edge_ended`.
8. "As your model has it. Every act a holder does alone, within the edge's scope. No voice in any count, no receipt as a holder, and nothing that is the
   seat's own: accepting it, laying it down, conferring. A further edge only under `sub_delegation`." Cases D24 (a deputy confers: nobody is seated) and
   D25 (a deputy lays the seat down: it ends nothing); D13 to D15 pin the further edge. A deputy is no voice because its edge seats nobody.
9. "Yes. The text says of the edge that it 'seats nobody', never that it concludes nothing ... An edge that names a row not held waits for it."

R9. **An edge's own stated end.** The edge states `expires_at`; a held row naming the edge and its landing close it as they close a seat (R1 to R6 of
`SEAT_END.md`, the edge where the seating row stands). Until the landing the edge stands for every act.
