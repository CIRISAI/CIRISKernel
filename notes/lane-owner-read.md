# k06-owner-read: "the owner must be a person" gates the owner reading, not the binding's conclusion

Changelog paragraph. On the wire an owner binding (`ownership:{relation}:{target_kind}:{version}`) carries no refs, so
the owner's registration was never in its causal past and 0.6's person check in the seat rule's own-offer arm could
not pass for a binding off the wire. The check moves: an owner binding concludes on its two statements, as in 0.5.x
(a function of its past). Every reading that answers "who owns key K" now applies `owner_qualifies` to the candidate
owner over the concluded set it reads, in the one private function the readings share (`Seats::owner_rows`): a `user`
registration signed by the owner key (the `registered` record, or the founding of its self roster), not steward-bound,
or a live in-room room key that is no agent's. It is monotone in held rows: a registration arriving later can only
make an owner qualify. No answer moves for a binding whose owner is a person. An agent-typed owner's binding
concludes and gives no owner. Rule 5 and `live_binding_at` read the qualification over their own set (the head's
concluded past): a head that does not hold the owner's registration gives no owner, so a rule 5 withdrawal there does
not qualify (fail closed).

ADOPTING. No call changes, no rename. The store passes the owner's registration among the held rows (the self-roster
founding or the `registered` record), anywhere in the set, not in the binding's names. For a rule-5 withdrawal or a
reading at an instant/head, the set handed to `live_binding(_at)`/`Seats::owner` must hold it (the head's concluded
past holds the person's genesis record).

The agent duty seat's `bound` test (the owner binding in a conferral's past, in the seat build) reads its owners through
the same qualification, `owner_qualifies_in` (one free function; `Seats::owner_qualifies` and the build both call it;
the room-key arm takes the caller's seat reading: `Seats::holders` there, the walk's live seats in the build), over the
concluded rows the build reads. An owner that does not qualify counts for nothing there; a build that cannot see the
registration leaves the duty seat unstanding (fail closed). `check_agent_seat.py` gains four cases (agent-typed and
person owner, both row orders) and the plant `duty_owner_any_key`; crate plant "the agent duty seat's owner need not be
a person". `agent_seat` fixture rows change on regeneration (four new cases).

Fixtures to change on regeneration: `admission.json` (owner cases: the last row concludes true everywhere, new `owner`
field; four new cases). Plants: "an owner need not be a person" replaced by "the owner reading ignores person-ness" and
a second gate plant; the three room-key plants are retargeted.
