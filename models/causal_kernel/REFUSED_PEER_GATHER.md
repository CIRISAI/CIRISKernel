# The gather for a refused peer (0.12)

`refused_peer.py` answers over every row held. A store cannot hand over every row for each arriving row. The gather
says, step by step, which few rows the answer needs. **Its answer is the full reading's, always**: that is the one
property everything here is checked against.

## The shape

    step(node, row, facts, got) -> Answer(take) | Ask([question, ...], [past question, ...])

`got` is what the store has given so far: for each question asked, the rows it returned. An empty list is an answer:
"asked, none held". The caller loops until `Answer`. The step is a pure function of its input. It keeps no state, and
the same `got` in any order gives the same result. It never repeats a question that is in `got`.
`row` is the arriving row. It is not held yet; the step reads its fields from the row itself.

## The questions

Each is one index lookup. None is "rows that mention K", and none returns a room's or a family's content.

| question | the rows | asked when |
|---|---|---|
| `Refusals(node)` | `config:refused_peer` and `config:admission` rows about the node | first, always |
| `Row(id)` | that row | a row the reading must read is named and not given |
| `Ends(id)` | withdrawals whose target is `id` | a refusal, an offer, an acceptance or a binding is being read |
| `Owners(k)` | owner-bindings about key `k`, and their acceptances | `k` may be a node |
| `Seats(k)` | offers and unseats on a SELF roster or a voice's roster that name `k` | `k` may be a device |
| `Roster(g)` | the roster rows of self roster or voice `g` (never content) | a key's seat or removal there must be judged |
| `RoomRoster(group)` | the roster rows of the group (never content), by the GROUP ID the arriving row states, not by the founding row's id | only where the row is from a refused peer, for line 1 |
| `Namers(id)` | held rows that name `id`, in any role | for a proposed change of a self or voice roster (its votes, receipts and landing), and, only where the row is from a refused peer, line 5 |
| `KeyRows(k)` | key records and revocations of `k` | only where a line or a signer's standing reads them |

The store maps each to its families and columns; the kernel names no family here beyond the ones `refused_peer.py` reads.

## The past

    in_past(b, [a, ...]) -> for each a: Yes | No | Waits(row not held)

The caller answers it, exactly. A `Yes` is a yes in spite of a gap. A `No` over a past with a gap is not given: it is
`Waits`. A `Waits` that the answer rests on makes the row wait on that row. It is costly, so it is asked last, in one
question for all `a`, and only for:

- a removal of the signer's device from a refused person's roster, where the rows held do not already seat it;
- an owner-binding of the signer that has ended, where the rows held do not already make a refused person its one owner;
- the roster rows of one roster among themselves, where the rows given do not already link them (the answer for two held
  rows never changes, so a store may keep it).

**An ordinary message asks no past question.**

## The order

1. `Refusals(node)`. None in force: `Taken`, after this one question where none is held.
2. Whose the signer is: `Seats`, `Owners`, the host's room keys. If no row held places the signer, now or before, with a
   refused person or a node of one: `Taken` (or the wait the full reading gives where the room-key map is missing).
3. The past, only for what step 2 left open.
4. From a refused peer, or it may be: lines 1 to 5, `RoomRoster` and `Namers` among them.

Steps 1's reading of the node (refusals in force, the keys of the node's person) is the same for every arriving row, so
it is a value the caller may keep until one of the rows it read changes: `prepare` returns it with the questions it rests on.

## What is checked

1. For every case of `check_refused_peer.py` and every row in it: the gather's answer is the full reading's, waits included.
2. The same over random worlds, with the arriving row held out, and in shuffled order of answers.
3. No refusal held: one round. A message from someone never refused: no past question, no `RoomRoster`, no `Namers`.
4. The rows fetched are the same when the store grows tenfold with unrelated rows, and when the room's content does.
5. Every question is one of the table's; none is asked twice; the loop ends.
6. Planted breaks: each question left unasked, each order step skipped, an empty answer read as "not asked", and a
   past `Waits` read as `No`, each caught.

## Voices

`Facts.voices` is a SET of voices per private room (a person who started over has two). A key that is any of them is the
node's person. A room with no entry waits as before; an empty set is an entry: the node has no voice there.

## What Persist's store answers (its reply, 2026-12-24)

- `Seats(k)`, `Roster(g)`: `identity:occurrence` and `identity:occurrence_revocation`, by `occurrence_key_id` or
  `identity_key_id`. Votes on a change are rows naming it, never in the roster question.
- `RoomRoster(group)`: `group:roster` and `membership:*` rows of a group, by an index it adds with 0.12. A group id is not a
  row id, and a store that does not hold the founding cannot tell one from the other, so a row states its group's id beside
  `obj()`, and a wait on a room names it so.
- `Ends`: rows naming X under `target`. `Owners`: bindings about K, acceptances as rows naming the binding.
- It may keep a past `Yes` or `No` between held rows, never a `Waits`.

## Second round (Persist's review of the questions, 2026-12-24). These replace what stands above where they differ

1. **`Namers` is split.** Every content row names its room's roster head, so "who names X in any role" grows with the room.
   - `NamersIn(id, roles, families)`: the votes, receipts and replies on a change or a binding. The step states the exact roles
     (`answers`, `ack`, `cites`, `target`) and the exact families it can use; the store filters inside the lookup.
   - `IsNamed(id)`: yes or no, "does a row held name it". Asked only for the arriving row, only where line 5 is reached.
2. **Line 5 is the text's**: "a row that a row the node holds names" (CC 3.4). ANY held row, whoever signed it. Before, the naming
   row had to be one the node would take now, which needs its content and has no bound. A row not taken is never held, so a
   refused peer cannot name its own rows in: the arriving row, and any row that arrives with it, is not held. The full reading
   (`refused_peer.py`) changes with it, and its page says: the set read is the rows HELD, never a batch that is arriving.
3. **`Roster(name)`** is asked by the roster's own name: for a self or a voice its identity key, for a room its group id. A row
   states the name of the roster it is on (`group`), so no founding row need be held to ask.
4. **Rows held and not readable.** A row whose signer is not proven is ABSENT, for every question: anyone can store one, so
   waiting on it would let a stranger shut another's messages out. It gives nothing away: a new key could sign as well. The
   store lists, beside the rows, only rows whose signer IS proven and whose past is not all held, each with its signers.
   Such a row counts only where the key the question asks about signed it itself: a seat or an ownership is two consents, so
   what another says of K alone never seats K. So:
   - `Seats(K)`, `Owners(K)`, `KeyRows(K)`: K is among its signers. Then K's own row waits on it.
   - `Refusals(node)`: the node or a key of its live owner signed it. Then every row waits on it.
   - every other question: it is absent. What that leaves standing is the refusal or the seat, never the permissive answer.
   A proof that the row is taken whatever they say (no refusal in force; a line that takes it) stands.
5. **`touched_by(question, row)`**: may this row, landing or erased, change the answer to this question. The store drops a kept
   answer by it. It may say yes too often, never no wrongly.
6. The store may change between rounds: it re-asks each answered question a landed row touches before it gives the answers.
   The answer is then that of the store as it stands at the last round.

Checked further: 1,000 content rows that name the head a widening made, and 1,000 rows of an agent that cite one grant, change no
count of rows fetched; for random worlds and a random row landing or erased, an answer that changed was a question
`touched_by` named; rows landing between two rounds, re-asked by it, give the full reading of the last store; an unreadable
row on each question kind waits only where rule 4 says so; a stranger's proven row that claims K, or that the refused person
signs alone about K, never makes K's row wait.

## Third round: who may name a row in (ruled by the Constitution, 2026-12-24; in rc24 before the cut)

CC 3.4 will read: "The first is a row named by a row the node holds whose signer the node knows. The node knows a key of its own
person, a key in its trust set, a contact of its person, and a key seated in a room its person is in. A row by any other key
brings in nothing of the peer's, and it waits for the row it names." So a fresh key no longer carries a refused person's post in.
This replaces point 2 of the second round.

- `knows(S, N, k)` in refused_peer.py, over the rows held when it is asked: `k` is a key of the node's person (n_keys); or a
  device of a contact of that person (contact_end.py's live contact); or a key seated now, as a member or an agent, in a room
  the node's person is seated in, or a device of one so seated; or in the trust set, which the host states (unset: nobody is).
  The two later kinds of a needed row, and requests, are unchanged.
- Line 5: some held row names r, and `knows` its signer. The signer may be the refused person where they are known (a
  shared room): that is the text.
- `IsNamed(id)` becomes "does a held row whose signer is in the KNOWN set name it", yes or no. Strangers can make any number of
  rows naming it, so the store must never walk them: it keeps the known set and joins on it. The kernel owns who is in the set:
  `knows` decides one key, and `touched_by(Known(k), row)` says when to ask again. The gather itself asks one yes or no.
- Checked: a fresh key names the post: not taken. The same key later seated in a shared room, or made a contact: taken. A
  member who left the shared room no longer counts. 1,000 fresh keys naming one post change no count.
- **The known set, in parts** (Persist keeps it as a table and joins on it). `known(part, node, facts, got)` is a gather of its own,
  questions first and then the set, for one part at a time: `Person` (the node's person's keys and voices), `Contacts` (every
  signing key of each live contact), `Room(group)` (every signing key of each one seated in that room now: a member's devices, in
  a private room the voice's room keys, an agent's key), `Trusted` (the caller's own set, the one it gives `copy::route` as
  `trusted`; it asks nothing). A room the node's person is not seated in gives the empty set. `touched_by(part, row)` for each
  part. `knows(k)` is membership in the union of the parts: checked over the random worlds.
- A row of several voices names by each: one proven voice by a known key is enough.

## Rulings and the simplified past (2026-12-24, after the model)

- **An unreadable refusal by an ENDED owner is absent.** The node or a key of its LIVE owner is the test (rule 4). The check's case (random world 95
  of `unreadable_problems`): the node's owner o1 signs a refusal while its binding is live in the refusal's own past; the binding is later withdrawn;
  the refusal, now held and not readable, is absent, and the peer's row is taken (with the refusal readable it is not taken). The other reading would
  let a former owner hold up every row of the node.
- **Rule 4's proof clause is "no refusal in force".** A line of 1.3 that takes the row does not stand against an unreadable row of the signer's own
  (Seats, Owners, KeyRows of the arriving row's signer): the row waits.
- **The prepared part asks past questions.** The reading of the refusals tests the order of a refusal, an admission or a withdrawal against the
  owner-bindings and the owner's roster, and of admissions among themselves: so `prepare` ends with one past round over its own rows.
- **The past is one round, not tracked.** Once every wanted row is in, and only where the row may be from a refused peer (or in prepare), the step asks
  for each gathered row b one `in_past(b, [every other row a])` that the rows' names leave open, skipping b == a and the pairs whose reverse is known (a
  past has no cycle); then `take()` runs once. An ordinary message asks none. Store contract: a given row's past is complete (a row with a gap is listed as
  unreadable), so `in_past` answers Waits only for the arriving row; any Waits makes the row wait on the row it names.

The model's roles and families of `NamersIn` are its own row kinds. The wire's are `VOTE_ROLES` and `VOTE_FAMILIES` in the crate.

## Fourth round (0.14): three answers Persist asked for

- **A refusal row that states no subject.** The store gives every row of the two refusal families whose subject is empty beside each `Refusals(node)` answer
  (it cannot say whom the row is about). Where one is given and is signed by the node or a key of its live owner (a row of anybody else is ignored), the step answers `Waits(that row)` (the least) before
  anything else; the arriving row is not held and never waits on itself: not Taken (an unset fact is never the permissive answer), not NotTaken. A row that states a subject, another node's, is not one. `touched_by`
  `Refusals(node)` is a row of those families that names the node or none. The full reading is `refused_peer.unstated` (page 1.6).
- **The flag `concluded` of the arriving row.** The step no longer waits on a row the store has not concluded. With no refusal in force, or a row from nobody
  refused, the answer is Taken; for a row from a refused peer the flag is read by line 2 only (page 1.7). The full reading and the gather agree in every case.
- **A gap behind `prev`** (CC 3.1.3.2 "The series": "A content row does not wait for a row it names this way"). The contract on `in_past` for the arriving row
  was: any `Waits` makes the row wait. It is now: the answer names, among the rows not held that the row names, the least one it names in a role other than
  `prev` and `further_prev`; it names a row named only that way only where there is no other. The step ignores a `Waits(x)` of the ARRIVING CONTENT row where `x`
  is named only as `prev` or `further_prev` by it, and reads the answer as the full reading reads it, over the rows held, as if `x` were not named. A row
  that is no content row (a change of a roster, a vote, an end, a key row, a binding, a refusal, an admission) still waits on any gap. `RefusedPeerRow::is_content`
  and `prev_names` say which, and default to "not content" and "names none", so an adapter that says nothing keeps the old contract.
  **Why it gives a refused person nothing** (checked by `prev_equal_problems`, over every content case and random worlds): the answer for a content row with a
  gap only behind prev is the answer the SAME row gets with that predecessor left out and no gap; its signer could always have signed it without naming it.
  What the missing past lacks: the removals and re-adds of the signer's devices, and the owner-bindings of its node, behind `x`: the full reading reads them in
  the row's own past, and the rows behind `x` are not held. Which direction the answer moves against the answer once those rows are held
  (`gap_direction_problems`: every content case, every held row `h` left out with all that rests on it, the row naming a row that has `h` in its past only
  through prev): over 1,385 such pairs, 17 were more permissive, and in each the row left out is a seat or a binding (an offer); hiding a removal, a withdrawal,
  an end, a key record, a note or a vote only left the answer the same or stricter. Smallest case: the removal of a device `prm` is in the row's past, its re-add
  `rea` lies behind prev and is not held. Held, the re-add answers the removal and the row is the peer's (not taken); not held, the removal counts, the device is
  nobody's, and the row is Taken, as it would be if the re-add had simply not arrived. A Taken is stored, so this page does not claim the gap can only make the
  answer stricter.
- **`claim` and `yes` wait too** while a subject-less refusal the node or its owner signed is held (`Waits(id)` in `RoomKeyAnswer` and `Yes`). A refusal that
  lists several subjects with this node among them counts as subject-less.
