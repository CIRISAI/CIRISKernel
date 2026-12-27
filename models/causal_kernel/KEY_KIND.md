# A key's kind across its records (rules page, draft 1)

Text: CIRISConstitution rc25 `028097f3`, CC 8.3.4 "A key's kind across its records" (an open item there), CC 2.6.1.7, CC 3.2 "Who owns a key".
Model: `seat.machine_kinds`; check: `check_key_kind.py`. No clock, no arrival order.

**1. The rule.** A key is a machine's where any HELD row types it `node` or `agent`. It is then a machine's in every reading, whatever other
record of it says and in whatever order the rows are held. A record of such a key that states `user` or `accord_holder` gives it nothing.

**2. What types a key.**
- a key record (a `registered` offer over the key) whose identity types include `node` or `agent`;
- an owner-binding over the key whose `target_kind` is `node` or `agent`, live or ended (a withdrawal of the binding does not un-type the key);
- an agent voice's room key.
A binding that states no `target_kind`, or states `person` (a guardian's binding of a ward's key), types nobody. A key no row types is a person's.

**3. A record types its own key** whatever has happened to the key since: a revocation, a rotation, a withdrawal. The key of an agent that revokes
itself, leaving its agent record out of the end's past, is still a machine's.

**4. Which rows are read.** The rows the reader holds, not only the row's own past (as `not_a_person` always did). Whether a row CONCLUDES depends on
its own past alone, and is not changed by this: a later `user` record of an agent's key may conclude, and gives nothing.

**5. One function.** Every reading that asks "is this key a person, a user, an accord holder" reads `machine_kinds`: the counts and founders
(`not_a_person`), node and agent entries and seats (`node_typed`, `is_agent_key`), who qualifies as an owner (`owner_is_person`, `owner_qualifies`).
Before, `owner_is_person` read the `user` record alone: an agent's key with a later self-signed `user` record was an owner wherever its own
binding was withdrawn or not held. Changed answers: that case, and nothing else in the checks.

**6. Not in this page** (open, asked): a grant's own `identity` field (the trust root: root seat, recovery, `manifest.owner_of_identity`); a door's
`persons_only` read of a founding row's `identity_type`; `key_end`'s read of a record's own type for its end ("for its term").

**7. The owner gate can now take a reading back** (`owner_at_rows`, `live_binding`, `Seats.owner`). They said the person gate "can only move a reading from
no owner to the one owner, never back". With 1 to 5 a held record or binding that types the owner's key `node` or `agent` takes an owner reading back
to none, whenever it is held and whether or not it is in the row's past. Case (`check_key_kind.trace_problems`): a trace row names the binding of N
by AG, AG has a `user` record: the row reads the owner AG. An agent record of AG held later and in no past: none; held first: none.
Readings checked for a cached or concluded use of the old promise. In the model: none. `Seats` keeps its answers per object (one held set, one gate);
`refused_peer`'s `_owners_cache`, `_refusals_cache`, `_nkeys_cache` are per concluded state; the seat memos are keyed by the rows and by
`HELD_RECORDS`; none keeps an owner across a change of the held set. For the crate (not read here, to check in its review): a kept owner or
refusal answer must be dropped by a row that types the owner key, not only by a binding over it: `refused_peer_gather::touched_by` for
`Owners(k)` reads bindings over `k` alone, and the reading's other questions (`Seats(k)`, `KeyRows(k)`) must be asked for the OWNER key so that a
`registered` record of it touches them; `Prepared::rests_on` is only as complete as that. Hosts that keep an owner answer across arrivals
(Persist's) must drop it on any record of the owner key.
