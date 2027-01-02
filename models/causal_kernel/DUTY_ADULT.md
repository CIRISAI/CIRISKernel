# A person's acceptance of a duty seat states `adult`

The text (`origin/rc26`, checked at `a12d360f`):

- CC 4.5.4, "The holder's own statement (normative)": "A person's acceptance of a conferred or elected duty seat states `adult`: their own word that they are an adult, and no band.
  An acceptance by a person that does not state it takes no duty seat, `duty_acceptance_adult_unstated`. The person accepts again, stating it, and the conferral stands meanwhile.
  A count reads that member in the row, so no count reads an age row (CC 3.2). A false statement is a misdeclaration (CC 3.4.11), and the members recall the seat (CC 4.5.13). A
  founding record is no acceptance and states none, and neither does an agent's acceptance, which its owner signs."
- CC 4.5.4, "The authority set": "Every conferral carries the new holder's own acceptance. A person accepts a seat conferred under line (iv) by an acceptance row that answers the
  conferral, since that row states `adult`, and an election's seat by its acceptance row. An agent's key accepts a conferred seat as any delegate does (CC 2.6.1.9)."
- CC 2.6.1.9: "A person takes a duty seat by the row alone, since a second statement adds no member and the row states `adult`."

## The rules

- **D1. The fact.** An acceptance row carries the host's fact `adult` (model: the row field `adult`; `ST.accept(..., adult=True)`; `states_adult(r)`, the one predicate). Default: not stated.
- **D2. A person's duty seat.** A conferred duty seat (counted, or a lone holder's) of a community, and an elected one, is taken by a person only through a row that states `adult`: for a
  conferral, an acceptance row that answers it; for an election, the acceptance row of the election itself (the offer the winner signs). The holder's SECOND SIGNATURE on a conferral takes
  no duty seat. `Seats.accepted`, with `needs_adult`.
- **D3. The conferral stands meanwhile.** The conferral is not refused, not re-counted and not withdrawn by the missing statement: a later acceptance of the SAME conferral that states
  `adult` seats the holder, whatever an earlier acceptance was (an unstated row, the second signature).
- **D4. Not asked.** The member seat and every acceptance that is not of a duty seat (an admission, a seat of another kind); a founding record (it states none: each holder it names
  holds by their own signature on it); an agent's key (its acceptance is its owner's: the kernel's one reading of a key's kind, `machine_place`); a deputy's edge (it seats nobody).
- **D5. The lock.** A room whose only duty holders were conferred or elected and have not accepted again has no holder: locked, read-only, its election as for any such room. The
  lock's shortcut (`_holder_untouched`) asks the same predicate.
- **D6. The acceptances owed.** `Seats.acceptances_owed(room)`: for each conferral or election outcome that stands and whose person holder took no duty seat by
  `duty_acceptance_adult_unstated` (an acceptance of theirs exists and states nothing), the triple (the conferral or election row, the duty, the person who must sign). Empty where
  nothing is owed; a holder who accepted again is not on it; a conferral withdrawn, ended or whose holder left is not on it. It is built in the same pass as the seats (`placed`), from
  the seat rule's own reading, not a second copy of who holds what. A conferral that NO row of the holder's accepts is not owed in this sense (nothing was stated wrongly): see Asked.
- **D7. The reason.** `duty_acceptance_adult_unstated` is the name the model gives for the seat not taken; a host reads it through D6.

## The law switch

`law.duty_adult` (model `LAW_ADULT`): `asked` (the default: the rule above) or `not_read` (a check about something else says so once, at its top, as `law.lock` is stated: a duty
seat is taken by any acceptance, as before the rule). Every scene records the law it was read under.

## Asked

1. A conferral that the holder never accepted in any form (no second signature, no row) is not in the acceptances owed by D6 as built: the text says "the conferral stands meanwhile" of
   an unstated acceptance. Should Server raise the request for it too (the holder has not accepted at all yet)? As built it is not on the list; a host that wants it reads the conferrals that hold no seat.
2. A deputy's edge to a person: "A person takes a duty seat by the row alone" is stated for a duty seat; the edge seats nobody (CC 4.5.5), so no `adult` is asked of its acceptance.
3. A lone duty holder's conferral (`conf` `seat`, "with the new holder's acceptance") is read as every conferral under line (iv): the acceptance row states `adult`.
