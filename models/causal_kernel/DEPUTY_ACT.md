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

## An agent as a deputy

`check_agent_deputy.py` (193 cases, each in every arrival order; the crate replays them: `tests/agent_deputy.rs`, fixture `agent_deputy.json`). The deputy is an agent's key AG with a first record of its own, owned by a person O through an owner-binding; M holds `moderate`, `slash` and `takedown`. M's edge names the seat it hangs from; AG accepts with its own key; AG's act states the edge (`under_edge`). Case ids are in brackets.

"An agent ... has its own identity ... and is never an occurrence of theirs"; "The agent's acts under it are its own rows under its own `iss`, never the user's" (CC 4.4.3.19, as quoted by the lane's brief; not re-checked word for word here).

| rule | sentence (CC 4.5.4 "Deputies" / CC 4.5.5, checked at `rc26`) | cases |
|---|---|---|
| 1a. A deputy may be seated in the room as an agent; the seat gives it no duty. | "A deputy acts under its delegator's seat and holds none" | A01, A02 |
| 1b. A deputy needs no membership: an agent with no seat acts. | "A deputy needs no membership and is not counted." | A03, A04, A05 |
| 1c. Where the agent's key is also on O's device list, by a row that names its own record, its act is its own, under its edge, never O's and never nobody's. O may be M, another member, or no member. | "A statement's key MUST be a key of its `iss`" / a key with a record of its own "speaks for that identity alone" (CC 2.6.1.7, KEY_IN_ROOM.md 2a) | A06a to A06f |
| 2. Two consents: the edge, and the acceptance by the agent's own key. The acceptance by O's key is not the deputy's; none: nothing. | "The delegation is two consents, the delegator's and the deputy's" | A07 to A09 |
| 3. Every act a holder does alone counts under the edge, and only one of the edge's duty: a quarantine, a slashing verdict, a takedown notice, a content withhold, a keep, a release of its own withhold, a lone removal of another agent's key. Stating no edge: nothing. | "A deputy does every act a holder does alone, within the scope of its edge." | A10 to A26 |
| 4. It is no voice of a count (an election ballot, a lift), does not keep a room from locking, cannot accept, lay down or confer the seat; a further edge only under `sub_delegation`; the seat laid down in the act's past: nothing; concurrent with it: the act counts. | "It is no voice in a count of holders ... and it does nothing that is the seat's own: accepting it, laying it down or conferring." | A30 to A40, A50 to A55 |
| 5. The members' check on the act: the author is the agent and the holder M is apart as the author is, so M's objection is no voice and M is not counted over (D1, derived). | "a strict majority of the members seated at the head the act names, the act's author apart" (CC 4.5.13). See Answered 1. | A41 to A49, L4*, L6* |
| 6. Ends: M's or the agent's withdrawal of the edge; the edge's stated end and landing; M's seat ended by a lay-down, a resignation, the room's count; the agent's key revoked. An act with the end in its past: nothing; concurrent with it: counts. | "revocable at any link"; "An act with the withdrawal in its own past does not count." | A60 to A71 |
| 8. A chain through a person: with `sub_delegation` it counts, without it not; a wider hop not. | "only if the delegator granted it" | A80 to A82 |

### What was mended (the text decides; model first, then crate)

- **M1. A deputy's act stands on the seat it hangs from.** "A lone removal stands on the `moderate` seat live at the head it names" (CC 4.5.13). The end rule read the act's own signer's standing, and a deputy holds none, so a deputy's act concluded and was never in force (a takedown took nothing down, a withhold held nothing, a removal removed nothing). `seat.remover_keys` now reads the delegator of the top edge of the chain; `seat.py` `removal_in_force`, `end_never_revived` and `moderation.seat_key` read it through that one function. Crate: `removal_in_force`, `end_never_revived`, `seat_key` (`deputy_top_signer`). Plants `deputy_force_unread` and four crate plants.
- **M2. A deputy's edge is not re-counted on growth.** The edge "seats nobody", but the re-count on growth read it as a lone conferral and asked that its signer be the one duty holder: in a room with a second duty holder (any room with a `review` holder), any growth of the roster concurrent with the edge voided the edge and every act under it. `recount_on_growth` now lets a deputy's edge stand. Plant `deputy_edge_recount`.
- **M3. A deputy's lone removal opens its window.** The window rule asked that the act's signer hold `moderate`; a deputy's lone removal of an agent's key never concluded, whoever the deputy was (a person's too). Plant `wn:deputy_opener_unread`.
- **M4 (crate only). A revoked deputy key.** The model reads the end of the key's record in the act's past; the crate did not, for a deputy. It does now (`deputy_key_revoked`). A holder's act after its own key's revocation is, in the crate, concluded and out of force, and in the model not concluded (A70h; the same in both before this lane; left, asked 7).

### Private and public rooms

A private room (P01 to P15): the same core cases; the deputy is an agent's room key, the room's seat rules unchanged. A public room (U01 to U20): the door (`seat.public_consent`) is asked of a joiner's acceptance of a seat, and, since D8 (derived, 2027-01-02), of the key that signs a deputy's act: the act counts only from an announced key (U01, U02, U17, U18 count for nothing; U03, U04, U16 count). The agent's acceptance of an edge is not a seat and is never asked of it. Where the agent also takes an agent's seat from a key that is not announced, the seat is refused (U02). Under a `CutSpec` that wraps the host's, `joiner_nodes` must be delegated, or the door asks nothing of the key (the test's `ElectCut` does delegate it; the cases run under `DictCut`). An agent's deputy act in any room kind also needs its owner's grant (D5, section "Answered" 5), placed at the room or in the Commons.

`refs.also.under` has three uses (CC 2.6.1.3). An agent's row is not a node's row, so an agent's deputy act names its edge there and no owner-binding (P15). The model and the crate keep the two facts in two fields (`under` of an edge, `under_edge` of an act) and read no node's row's owner-binding there at all.

### Answered (the Constitution's session, 2027-01-02, CIRISConstitution#338)

Four are derived and differ from what was built: D1, D5 with D2, and D8, below. Each is "derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it (#328)". The rest were built as the Constitution's session says, and are marked answered, "as built".

1. **D1. The members' check on a deputy's act: who is apart.** Derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it (#328). "The author is the signer, and the holder whose seat the act counts under is apart as the author is. M's objection is no voice and M is not counted over." From "A deputy's act counts under the seat it hangs from" (CC 4.5.4) and a delegation "attenuates, never expands" (CC 4.5.5). A holder must gain nothing against the members by signing through a deputy. Built: in the members' check of an act signed by a deputy (the lift, the objections, the base they are counted over), the holder M whose seat the act counts under is apart exactly as an author is: no voice, and not in the base. Where the deputy is a member too, the deputy and M are both apart. One function: `seat.deputy_holder` (the delegator of the top edge of the chain), read by `seat.act_author`. Before: the agent was the author, so M's objection was a voice and M was counted over (a room of four: M's own act lifted by two of the three others, the same act by M's deputy by three of the four). Cases: A41 to A49 and `L4*`, `L6*` (a room of four and of six, in an ordinary, a private and a public room; M's own act, M's deputy an agent, M's deputy a member); A42 and A44 changed their answer. Plant `deputy_holder_counted`.
2. **D2. The end of O's owner-binding.** Derived (as D1). "As built for the edge: it stands. The act differs, by D5: one that has the end of the owner-binding in its past, and no grant of a later owner, concludes nothing." The delegation "ends when the delegator's seat ends", and by a withdrawal at any link; an owner-binding's end is neither. "The agent's owner is read in the acting row's own past" (CC 4.5.4). Built: the edge stands across the end of an owner-binding; an act that has that end in its past and names no grant of a later owner concludes nothing (A72, A72d); one that names a later owner's grant counts (A72c); the withdrawal concurrent with the act is not in its past (A72b).
3. **D3. A moderator removes the seated agent's key alone.** Answered, as built (2027-01-02): a removed member's edge stands by the letter. The Constitution put a gap to the steward: a moderator's lone removal of an agent that is a deputy and holds no seat. Until the steward answers, this and D4 stand as built (A73, A74). Not built: the gap.
4. **D4. May a deputy remove its own key by a lone removal?** Answered, as built (2027-01-02): it counts (A75).
5. **D5. The owner's trace consent.** Derived (as D1). "An agent's deputy act is bound by its owner's trace consent whether or not the key holds a seat. It names the grant under `cites`, and the grant is placed at the room or in the Commons." From "This binds the agent's acts and content in a family or a community, and nothing at `self` scope" (CC 4.5.4): "The steward's rule is of the agent and not of the seat: an agent interacts outside its owner's own circle only where the owner has opted in to share its traces." Built: an act signed by an agent's key (a key that a row in the act's past registers as an agent's) as a deputy concludes only where its owner's grant is in force for it, read in the act's own past, whether or not the key holds an agent seat in the room. One reading: `agent_consent.acts_under`, asked as a deputy's (`deputy=True`: the seat is not asked); the reason is `deputy_owner_consent`. A person's key as a deputy is untouched. Before: a deputy that held no seat was "not bound" (C01) and acted under no grant; a seated one was bound in the model and in no conclusion. Cases: every act of the agent's in this file now cites the grant `gr`; C01 to C04, G01 to G06. Plants `deputy_consent_unread`, `ac:deputy_seat_asked`.
6. **D6. May a node be a deputy?** Answered, as built (2027-01-02): a node is no deputy; not built is right.
7. **D7. A holder's lone act whose own key was revoked, the revocation in its past.** Answered, as built (2027-01-02): an act that has the end of what it stands on in its own past does not count (A70h; the model's answer stands and the crate agrees).
8. **D8. A deputy's key in a public room.** Derived (as D1). "Differs, and not in the text as a sentence. The reason the text gives for a joiner holds of every key that signs a row a public room serves: 'The room's rows are served to strangers, and an unannounced joiner's rows could not be' (CC 4.4.3.6)." No sentence says it of a deputy and no token names it; both are owed. Built: in a public room a deputy's act counts only from a key whose occurrence sits on a node with a live federation-scope owner-binding, asked of the one reading the door uses for a joiner (`seat.public_consent`, the host's facts of the key: `joiner_nodes`). Not in the text: the reason is the kernel's own word `deputy_key_unannounced` (`evidence/crate_own_tokens.tsv`; owed to the text, `REFUSALS.md`). A room that is not public asks nothing of the key. Before: no announcement was asked of a deputy (U01, U04). Cases U01 to U20; U01 and U02 changed their answer. Plant `deputy_announced_unread`.
9. **D9. May M release an act its deputy made?** Answered, as built (2027-01-02): M's release of its deputy's withhold concludes nothing; M ends the edge.

The host's fact `joiner_nodes` is asked of every key that signs a deputy's act in a public room, not only of a joiner. A host that states none reads every deputy's key there as unannounced.

## An agent as a holder

`check_agent_holder.py` (73 cases, each in every arrival order and each room kind: H for an ordinary room, HP private, HU public; the crate replays them: `tests/agent_holder.rs`, fixture `agent_holder.json`). The agent AG has its own record and an owner O (`o9`, no member of the room); the room has seated AG as an `agent`.

| rule | sentence (CC 4.5.4, read at `rc26` `88705e2`) | cases |
|---|---|---|
| 1. An agent holds a duty seat "by its own statement and its owner's signature". The owner signs the conferral, or the agent's own acceptance of it. The holders confer: the lone holder alone, otherwise by the holders' count, both with the agent's own acceptance. | "An agent's key MAY hold a duty, by its own statement and its owner's signature." "Every conferral carries the new holder's own acceptance. ... An agent's key accepts a conferred seat as any delegate does." | H01 to H07 |
| 2. Without the owner's signature, without the agent's acceptance, or without an agent seat: nothing. | "The membership condition of its duty seat is its agent seat." | H03 to H05 |
| 3. Its lone act counts and is in force on its own seat: a quarantine, a slashing verdict, a takedown, a content withhold, a keep. An agent with no conferral: nothing. | "An agent's act under a duty it holds is read wherever one holder's act resolves the matter." | H01, H20 to H26 |
| 4. It is no voice of a conferral, a withdrawal, a recall or a lift. A person beside it is the lone holder and confers alone; the agent's conferral of a seat seats nobody. | "It is no voice in a conferral, a withdrawal, a recall or a lift. So a person who holds a duty beside an agent's key is the lone holder of it, and confers and withdraws alone." | H08 to H10 |
| 5. It does not keep a room from locking (the model counts persons only; see Asked 1). | "no duty holder left" (CC 4.5.13) | H11 |
| 6. Ends: the owner's binding withdrawn; the agent's key revoked; the agent's own withdrawal of its seat (and the duty seat with it); a moderator's lone removal of its key (the membership condition); the seat's own stated end. An act with the end in its past: nothing; concurrent: counts. | "An agent's withdrawal of its own seat ends it, and with it the duty seats in its past."; "the duty seat stands while that binding does" (model comment; not a sentence of `rc26`) | H12 to H19 |

The three room kinds read alike: every case gives the same answer in an ordinary, a private and a public room. In a public room the agent's seat (and so the duty seat) needs the door: an announced key (HU cases), and HU90 shows that an unannounced key's seat is refused and its conferral finds no agent seat.

### What the lone conferral that did not conclude was

My construction. A lone holder's conferral is a row of `conf` `self` that the new holder cosigns ("A lone duty holder confers alone"); I had written `conf` `seat` with no head, a shape that concludes nobody's seat, a person's too. Built as the text says, it concludes (H01).

### Asked (holder)

1. Does an agent that holds a duty seat keep its room from locking? "A community with no duty holder left locks" (CC 4.5.13) against "An agent's key MAY hold a duty". The model (`no_duty_holder`: "the agents apart") and now the crate say the room locks. Built: locked (H11).
2. **Settled.** A person's or an agent's lone act whose holder's seat states its own end, with the held row and the landing in the act's past, concludes nothing. The landing is an end as a holder's withdrawal of the seat's row is, read in every row that has it in its past, whatever head that row names (answer 2 of the Constitution's session of 2027-01-01 on CIRISConstitution#338; `seat_end_closed`). The model read it so. The crate read the seats at the act's heads without the window rows of the act's own past, so it concluded the act of a holder whose term had run out; mended in `members_at_all`, which reads those rows beside the heads as `seat.py` `_windows_beside` does. H17 and H19 are compared whole: no conclusion is left out of the comparison.
3. An owner in a minor band (issue 105): a binding whose owner is placed in a minor band counts for nothing. Not built here (it needs the age model's rows in a seat scene). Would the duty seat of an agent stand while its owner is so placed?
4. The owner leaves the room (an owner who is a member resigns): does the agent's duty seat end? Not built; the text does not say.
5. Is an agent a candidate of the moderator election? "every member a candidate" and an agent is on the roster, no member: read as no. Not built here; the deputy case A34 shows an agent's ballot is not counted.
6. The owner's signature sits "on the conferral or on the agent's acceptance" in the model (`carriers`); the sentence at `rc26` says only "an agent's acceptance, which its owner signs". Both are built (H01, H02).
7. Does the `adult` statement touch these cases? No: it is stated by a person's acceptance and "neither does an agent's acceptance" state it; no case here has a person accept a duty seat except the person-holder comparison H19 (a person accepting by cosigning). Those would need the statement once that lane lands.

### Mended in the crate

- A holder's own revoked key (a lone act by a key that revoked itself with the revocation in the act's past) concluded in the crate and not in the model. `seat::holder_or_deputy` now refuses it (the same reading for a holder as for a deputy); this settles the deputy page's Asked 7: the model's answer stands, and the crate agrees.
- A holder whose seat's stated end has landed in the act's own past (a person's seat or an agent's): the act concluded in the crate and not in the model. `members_at_all` now reads the held row and the landing of the act's own past beside the heads it names.
- The test wrapper `ElectCut` now passes `joiner_nodes` on (a public room's door reads under it). No existing case changed: the suite is unchanged by it.
