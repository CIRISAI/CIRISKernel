# Lane C (kernel 0.6): the seat rule's four rulings and the counted body

Branch `k06-c-seatrule`. Model: `models/causal_kernel/seat.py`; checker and cases: `check_admission.py`; fixture
`admission.json`; replay `tests/admission.rs` (conformance run: "admission, the owner a person, a resignation's
target, two key records (check_admission.py)"). Nothing here was built or run under cargo (the coordinator builds).

## CHANGELOG paragraphs

**Admission of a member (CC 3.1.3.2 Admission (1) to (5)), a behaviour break.** A counted widening of the `member` or
`agent` seat over a community or a family seats a key not active in the group at its heads only through an admitted
`membership:acceptance:v1` of that key that answers (`refs.answers`) a `membership:proposal:v1` for the same group: the
proposal names that key and only it, its emitter is an active member at the head the proposal names (read at that head,
no instant; a founder where the group counts its founders: `counted_body`), it was neither declined nor withdrawn, the
widening's stated instant is before the proposal's `expires_at` (both as the rows state them, no clock), and no
widening in the widening's past already seated the key by that acceptance. A proposal naming nobody concludes nothing
(the open door is cut for 1.0). A private room, seated by room keys, follows the same rule: the acceptance is signed
under the room key the joiner joins with. New: `SeatKind::Proposal`; `SeatRow::answers`, `expires`, `asserted`;
`seat::Refusal` (the text's tokens) and `seat::widening_enabled`. A key already active is not admitted again (a role
change needs no acceptance). `SeatKind::Decline` is now also a proposal's decline.

**The owner is a person (CC 3.2 "Who owns a key"), a behaviour break.** An owner binding (an offer of scope `owner`)
concludes only where its owner key has a concluded `user` registration in the row's past (`SeatRow::user_registration`)
and is not itself steward-bound. `user` is "contained in the `identity_type`": `{user, accord_holder}` qualifies,
`{accord_holder}` alone does not (Q17, ruled). An owner with no band on record counts.

**A resignation names no target (P12(d)).** `SeatRow::resigns()` on a `Withdraw` with no `target()` and no scope. The
crate derives what it ends: every `member` or `agent` seat of the signer over `obj()` standing at the heads the
resignation names; where no stay stands there it concludes nothing and never reaches back. `consented`/`stay_end`
and the end of a stay (`left_in_past`, `stay_ended_in_past`, the seat walk) read it.

**One counted body (P13).** `seat::counted_body(p, law, spec, row) -> Option<&str>`: `founder` for a founder_only
family and for infrastructure, `officer` (`seat::OFFICER`) for an affiliation, `holder` for an accord, the founding
scope or `key` for a self roster or a voice, `duty` for a duty act, otherwise `member`. The act table's check and the
protocol's check both call it; no answer moves.

## ADOPTING

- Present `membership:proposal:v1` as `SeatKind::Proposal`, not `Other`: `to()` = `subject_key_ids` (exactly one),
  `obj()` the group, `head()` the roster head it names (also among `names()`), `role()`, `expires()` its `expires_at`
  and `asserted()` its `asserted_at`, in one unit. `answers()` on an acceptance and a decline = `refs.answers`.
  Present `membership:decline:v1` as `SeatKind::Decline` with `answers()` (G8's withdrawal presentation is retired).
  A widening names the acceptance among its `names()` (`refs.also.cites`) and states `asserted()`.
- Ask `seat::widening_enabled(&concluded, &law, &spec, &acceptance_id, &signer)` at the door before a widening is
  signed (Admission (1), (2), (5) and the vouch); `Err(r)` has `r.token()`: `membership_acceptance_unresolved` and
  `membership_proposal_unresolved` retry (the row is not held or not admitted); the rest are terminal. There is no
  token for "joins by vouch only". A spent acceptance answers `membership_acceptance_unresolved`: the text gives
  spending no token.
- `SeatRow::user_registration()`: true on a `registered` offer whose `identity_type` contains `user`. Present
  `accord_holder` beside `user` as `user` (it qualifies); `accord_holder` alone is false.
- `SeatRow::resigns()`: true on a `membership:resignation:v1` presented as a `Withdraw` with no `target()`; give it
  `obj()` (the group), `head()` (the roster head it names, also in `names()`). Write no target. This retires G9's
  per-acceptance presentation.
- `counted_body` replaces persist's `counted_word`: call it where the store compared a row's counted word.
- **P12(a), two first key records of one genesis key** (ADOPTING text): the crate answers rivals, never a pick. Two
  concurrent first key records of one genesis key are two founding rows under one declared id: each concludes (neither
  is in the other's past), and a reference to the identity by its id alone answers `seat::group_of` =
  `Err(Rivals([both ids]))`. A store reads nothing through the reference while it is `Rivals`, and does not pick the
  earlier held or the lesser id; a reference naming a row of one chain (`group_at`) resolves on that chain.
- **P12(b), the affiliation body**: an affiliation's counted body is `seat::OFFICER`; persist's `WHAT_AFFILIATION`
  goes (call `counted_body`).

## Rows that move (behaviour breaks)

Every widening in the existing models seated its key by a standing acceptance with no proposal, or by the joiner's
cosignature, and every owner binding had no `user` registration of its owner. All of those now conclude nothing.
`notes/lane-C-moves.txt` lists, per model checker, the cases whose hand-written expectation no longer holds with the
reason (the checker's own "got ... expected" line). The reason is always one of: (A) the widening cites no proposal
answered by an acceptance (the joiner signed the widening, or a standing acceptance named it); (B) the owner binding's
owner has no `user` registration; (C) a resignation presented with a derived target is no longer the shape the model
builds. The regenerated fixtures carry the new answers; the hand-written expectations of those checkers need the
proposal rows added (a helper in `seat.py`: `proposal`, `answer`, `resignation`).

## Limits and defaults built

- Two concurrent widenings citing one acceptance are "contested until a row naming both decides" (text). The seat rule
  reads each over its own past, so both conclude and the walk folds concurrent growth as it did; the contest is not
  built. Open for the Constitution/coordinator.
- "Not itself steward-bound" is read as: no concluded own owner offer of that key over itself naming another key,
  not withdrawn (no live-owner walk inside the seat rule). A minor band on record is not read (no band counts).
- The floor of two voices on an admission: the acceptance is the second voice and no floor is added to an admission
  (there is none today); unchanged.
- A role on a widening is compared with the proposal's role (`membership_acceptance_mismatch`), but the law only lets
  `founder` (family) and `officer` (affiliation) ride a member widening, so the comparison is not exercised by a case.
- The derived resignation is not presented by `ended_seats` (the trust rows' read of ends) or `reader_ends`; a
  resignation ends the stay for the seat walk, the counts and the elections' `stay_end` reading.
- `counted_body` reads a duty act only where the law binds acts (`SeatLaw::acts`); with no acts table a row is
  taken as no duty act, as the protocol check always did.
