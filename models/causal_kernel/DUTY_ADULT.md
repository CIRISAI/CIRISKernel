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
  the seat rule's own reading, not a second copy of who holds what. A conferral that NO row of the holder's accepts is not owed in this sense (nothing was stated wrongly): see Settled, 1.
- **D7. The reason.** `duty_acceptance_adult_unstated` is the name the model gives for the seat not taken; a host reads it through D6.

## The law switch

`law.duty_adult` (model `LAW_ADULT`, crate `SeatLaw::duty_adult`): `not_read` (**the default of this release**: the kernel is pinned to `rc25`, which has no such rule; a duty seat is
taken by any acceptance, as before) or `asked` (the rule above; read from the re-pin release on). `check_duty_adult.py` states `asked` once at its top. A scene file states
`duty_adult` only where it is `asked`; a file that does not state it reads as not read. Until the re-pin, a host that wants to show a person which acceptances WILL be owed asks the
room answer with the law set to `asked`.

## Settled (the maintainer's decisions)

1. **A conferral that no row of the holder's accepts, in any form, is not on the owed list.** The list is for a holder whose acceptance exists and states nothing. An unaccepted
   conferral is already an offer to sign: the host shows it as it shows any conferral.
2. **`owed` is read over every concluded row, not per head.** With heads asked, only the offers in the heads' past are kept; acceptances are not re-read at the heads.
3. **An agent's or a node's key seated by a conferral is asked no `adult`** (its acceptance is its owner's, CC 4.5.4).
4. **The reason.** The text's token list (`manifests/refusal_tokens.tsv`) names `duty_acceptance_adult_unstated` for "an acceptance by a person that does not state it". Each owed
   entry carries that reason as a type (`OwedWhy::AdultUnstated`), and its `as_str` is exactly that token. Where a person's rows accept and one states it, the entry is gone.
