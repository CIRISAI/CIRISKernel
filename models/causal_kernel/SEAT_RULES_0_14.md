# The seat rules of 0.14.0

Text: CIRISConstitution rc24 at `c44b7c16`. Model: `seat.py`, checked by `check_duty_seats.py`, `check_delegation.py`, `check_keeps.py`,
`check_lock_table.py`, `check_lock_classes.py` and `check_presenter.py`. Crate: `seat` (`deputy_edge`, `record_duties`, `keeps_counts`).

## 1. A deputy's edge seats nobody (CC 4.5.5)

The sentence: "A deputy's edge names the edge it hangs from, its delegator's seat edge, in `refs.also.under`. A conferral of a seat names no row
there, so a duty-scoped `delegates_to` that names one seats nobody."

1. An offer over a community, other than its founding row, whose scope is a duty there and that states `under`, concludes nothing. It does
   not matter who signs it (`Conf::Own` or `Conf::Seat`), whether it is accepted, or whether the signer is the one holder.
2. The ordinary conferral of the same scope, which names no `under`, is as it was: the lone holder confers with the new holder's
   acceptance, and a counted conferral is counted.
3. Not touched: a scope that is no duty (`detect:*`, `infra:*`, licence, owner, a delegation over a key object), a counted row, a row
   that states no `under`.
4. A hop that hangs from a root grant's seat is not this edge. "A delegation chain starts from a root grant only where the charter of the
   bundle the grant names carries `sub_delegation`. Each link of that chain is covered by a scope that charter carries" (CC 3.2, "A chain
   from a root grant"). Following `under` from the hop reaches a row of `Conf::Root`: the charter decides it, as before.

Cases: `check_duty_seats.py` (the lone holder's edge, as `Conf::Seat` and as `Conf::Own`, unaccepted, a seat that is itself an edge's
delegator, a counted conferral that carries `under`, the control with no `under`) and `check_delegation.py` (the hop under a root grant's
seat in a room that declares the duty). Plants: `deputy_edge_seats`, `deputy_edge_root_too`.

## 2. Declared duties (CC 4.5.13, Roles)

"The declaration is carried on the signed community record as `policy.duties`, a list of duty-scope names, absent meaning none declared. It
is read from the record's first version alone. A later version that states another list adds no duty and drops none. [...] An `infra:*` name
in it declares no duty, since a capability is not a judgment."

1. An `infra:*` name in the list is read as if it were not there: in what the record declares, and in the founding refusal
   (`founding_duty_unheld` is asked of no such name). A bare `infra` is not an `infra:*` name.
2. The list is the founding row's. A later version of the record that states another list adds none and drops none.

Cases: `check_duty_seats.py` (FOUNDING_CASES for the `infra:*` name, DECLARED_CASES for the later versions). Plants: `declared_infra_kept`,
`declared_last_version`.

## 3. The count of a `membership:keeps` row (CC 3.1.3.2, "The tips")

"A counted `membership:keeps` row names further tips for one end, which it cites in `refs.also.cites`, and it names the roster head it is
counted over. It takes the count a removal of that member takes in that room (CC 4.5.13), over the members at that head less each whose end is
in the row's past. Where one voice remains, that voice's signature meets the count. [...] It MAY cite other rows there. A `keeps` row that cites
no removal or resignation row of that member, or more than one, concludes nothing, `keeps_cites_no_end`. A row is read as such an end there
whether or not it counts."

1. The end it extends is the ONE cited row that is a removal or a resignation of the row's member, compared by person. Another citation is
   never the end. None, or two: it concludes nothing.
2. The members are those at the head it names less each seat whose end is in its past (a resignation, or a counted removal), counted by
   person, the agents out. The member whose seat ended is no voice, and an agent never is.
3. One person remains: that person's signature meets the count. None remains: nothing does.
4. More remain: the count a removal of that member takes in that room, the room's protocol over those members with the community's floor of
   two voices (a family's, its own). A room of three after a counted removal: one voice is not enough, two are.
5. The row names the newest heads in its own past, as every counted row does (`newer_head_in_past`, no empty head). A counted removal is a
   newer version, so a keeps row after one names the removal as its head; a resignation makes no version, so the head stays.
6. A family under `founder_only` counts its founders as its removal does: one founder other than the one the end is of, among the founders at
   the head less the ended ones. Where one person remains, that person may sign though no founder.
7. The ended SEATS are taken out, by key: a person whose other room key still sits is still a member and counts, as in every count of the
   room. A resignation ends every seat of the person who signs it. The member the row is about is no voice of it and in no base, by person,
   though another key of theirs sits or they were admitted again.
8. The end it extends is a removal or resignation ROW of the member whether or not that end counts. One that does not count adds nothing.
9. The lock does not stop it (4 below).

An affiliation is not read in this release.

Cases: `check_keeps.py`. Plants: `keeps_end_any`, `keeps_ended_in_base`, `keeps_one_voice_floor`, `agent_voice`, `agent_counted_over`, `keeps_head_unread`, `keeps_ended_by_person`, `keeps_member_votes`, `keeps_founder_body_unread`.

## 4. What the lock reaches (CC 4.5.13)

"A `membership:keeps` row is not stopped: it seats nobody, moves no duty and shows only rows the room holds." `data/lock_table.tsv`
`membership:{stage}` says `keeps=exempt`; the class `keeps` of `seat.LOCK_TABLE` and `LOCK_CLASSES` reads it. Case: a room whose only
moderator left, in `check_keeps.py` (a removal there concludes nothing, a keeps row counts). Plant: `lock_keeps_stopped`.

## 5. An elected lone moderator confers a further duty

What the kernel does, stated, no rule changed: where the one duty holder, elected or founding, offers `takedown` to itself and to another
member by its own signature and each accepts, both seats stand, and the holder stays the one `moderate` holder. Cases: `check_duty_seats.py`.

## 6. Who presents a founding row

A founding row of a room or a family that several persons sign is the same statement whichever of them presents it. `check_presenter.py`
writes every case of `check_duty_seats.py`, `check_lone_acts.py` and `check_election.py` again with each other signer as the presenter: the
answers are the same. A person's or a voice's key list is not of this kind. Plant: `founding_presenter_read`.
