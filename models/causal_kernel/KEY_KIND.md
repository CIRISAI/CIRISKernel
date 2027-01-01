# A key's kind, by its place (rules page, draft 3)

Text: the Constitution's reading of 2026-12-31 (UTC) on CC 8.3.4 "A key's kind across its records", CC 2.4.1.1 "Which record begins a self",
CC 2.6.1.7 and CC 3.2 "Who owns a key". It replaces the reading of 2026-12-19 (UTC) ("a key's type is what any record of it that the reader holds
states") and with it drafts 1 and 2 of this page (0.9 to 0.17.0). The sentences get into the text with its next edition.
Model: `seat.word_of`, `seat.kinds_at`, `Seats.kinds_of`; check: `check_key_kind.py`. No clock, no arrival order, no end of a key, and nothing that is only held.

**1. The rule.** A key is a machine's IN A PLACE where the row that gives it that place is its own word that it is a machine's, or has that
word in its past. A row the key signs in that place is read with the place's kind, whatever that row's own past holds. A word that the
placing row neither is nor has in its past changes nothing in that place, whenever it is held or named later.

**2. A key's own word** is a row the key itself signed, one of three:
- a key record of the key (a `registered` offer over the key) whose identity types include `node` or `agent`; the first record of an agent's
  voice is such a record;
- an owner-binding over the key that the key cosigned, whose `target_kind` is `node` or `agent`, live or ended;
- the key's own statement over an occurrence of class `agent` that names it (not read by this reference yet: 8).
A row another key signed over the key is no word of it. A binding that states no `target_kind`, or `person`, is no word. Only a row that
concluded is a word: a record that concludes nothing (5h, or a record of a key signed after the key's own end) says nothing.

**3. A row's past** is the row itself, the rows it names and the rows those name. Nothing is in a row's past by rule: not its signer's
records, not what the reader holds beside it.

**4. The places, and the row that gives each.**

| The place | The row that gives it |
|---|---|
| The first key of a list (a person's own, a voice's) | the list's first record |
| A further key on a list | the row that adds it (for an addition that landed after a day: its request) |
| A seat in a room: member, founder, a duty, `agent`, `node` | the row that seats the key: the founding record, or the admission or conferral (for a family's admission by one member that landed after its window: its proposal) |
| A node under its owner, an agent under its owner | the owner-binding (it is the key's word) |
| A seat by delegation (a deferral seat, a root grant) | the row that confers it |

A reading that is asked of no row (who owns this node, who is given this room's key now, which keys are a person's) stands on the row that
gives the key its place.

**Two rows that give one key the same place** (AS SHIPPED in 0.18.0). Where a key is given one seat by two rows (a member admitted a
second time; a voice's room key added a second time), the place is a machine's only where EVERY one of them gives a machine's place. A key
that a row placed as a person's stays one there, whatever a later row that places it again has in its past: a key cannot take back what it
signed as its person by being placed a second time with its word. (A second addition of a key that is already on a PERSON's list seats
nothing new at all.)

**What this page does not have yet** (the Constitution's rule for a seat in a room, CIRISConstitution#335; it comes with the next
release). A room seats a NAME, and the name's kind is read from the first records of its first key that the seating row's own past holds,
all of them together; a later record of that key types the key on a list and gives no seat. As shipped in 0.18.0 a seat's kind is read
from any word of the seated key that the seating row is or has in its past. The two differ in one case: a clean first record and a later
word of the same key in one seating row's past (0.18.0: a machine's place; the rule: a person's seat). Status of that rule: derived from
the text by the Constitution's session on 2026-12-31, in no edition yet, not yet run on a model, and the Constitution's steward may
overturn it. The same status holds for its reading of points 3 (two rows that give one seat) and 5k below.

**5. What follows.**
- **5a. A seat in a room.** A key seated as a member by a row with no word of the key in its past holds a person's seat (a row that holds no
  first record of the key at all is read below, "The scope a host states"). A word that turns
  up later changes nothing there: the room ends such a seat by its count, as it ends any seat. A key whose seating row has its `node` word in
  its past is seated in no room but an infrastructure community (as before). An entry that seats a key AS a node or an agent needs the key's
  word in the seating row's past; without it the entry concludes nothing for that key.
- **5b. A count in a room.** The base is the names whose seat is a person's place. The voice of a signature is the name its key speaks for:
  the key's place on that name's list is a person's place (5c), and the name's seat is a person's place.
  **A key that the room has seated as a machine signs there as itself.** A key that a row in the past of a row has seated in that row's room
  as a machine gives that row nothing under a person's name: it is no voice, no answer, no act and no content of the person whose list names
  it, whether or not that seat still stands. A machine's seat here is an `agent` seat, or a seat that the key's own word, in the past of the
  row that gives it, makes a machine's place. In a room whose rows in that past never seated it so, the key is read by its place on the
  list. (The Constitution's reading of 2026-12-31 (UTC) for CC 4.5.4, "It is in no count and in no base of any count, whatever scope the
  count reads", and CC 4.5.13, of a lift, "It carries the agent key's own signature as its consent and no voice"; derived, in no edition
  yet, and its steward may overturn it.) Of the four, the kernel reads the first three; the author of content is a host's to read (limit
  ii below). Four things follow from the words:
  - The seating is read like an end, at the past of the row and never from a row that is merely held (CC 2.6.1.7: "A vote is read in the
    past of the row it is on"). A seating that arrives later takes no voice from a row already signed, and a row whose past stops before
    the seating is read by the list.
  - A removal gives the removed key no voice: neither the room's counted removal, nor a moderator's lone removal, nor the key's own laying
    down of that seat hands it the person's voice in that room. The shape of the laying down does not matter: a withdrawal of the seating
    row, a withdrawal of the key's own acceptance, or a resignation, which names no target.
  - The person keeps their voice there under their other keys, and their own seat keeps its place in the base.
  - The base stays by the list. A seat that such a key holds in a person's place counts as its person's, one member with the person's own
    seat. The key casts no vote for that seat, so its person has one voice in the room and never two (CC 4.5.13, "One vote per person":
    "a tally counts fedIDs"; ruled on CIRISConstitution#224: every count is by person).

  The kernel reads it wherever it reads a voice or a person's act in a room: the count of a counted row, a lift, a count's receipt, a
  window's answers, a duty holder's lone act and its receipt, a countersignature, a moderator election (a ballot, a decline, the rows of its window), and
  where the moderation readings ask whether two keys are one person (`seat.machine_seated`, `seat.rep_of` with `room`).

  AS SHIPPED in 0.18.0, seven limits. Each is to be read by one sentence on who a key is in a room, in the release after.
  (i) A vote on a row of its own is read at the past of the row that counts it, not at its own: an objection at the past of the lift row
  that names it, a ballot at the past of the acceptance that counts it. The end of that key is read at the vote's own row, so the two are
  not read at one row there. A key that the room seated as a machine after it had voted, and before that row, is no voice of it. A window
  reads each answer at the answer's own past.
  (ii) A row the kernel does not read through a voice is not read so. The author of a statement placed at the room is the host's to read,
  with `seat::machine_seated_in`. Not read so at all: the taking back of a person's row by another key of that person, an acceptance of a
  seat there by the key as the person's device, a grant placed at the room, and an affiliation's officers. The first of these has one
  shape that an honest agent signs: its own resignation from the room names no target, so it is read as the resignation of the person
  whose list names the key too, and that person's seat there ends with the agent's. It is the first to be cured, in the release after.
  (iii) A row the key signs under the person's name and one it signs under its own are both read as the key's own.
  (iv) One key taken in twice, as a machine and then as a member in a person's place (the other order is refused, 5k; two such rows
  concurrent at one head both seat it). Where NO list names the key, that member's seat is in no base while the machine's seat stands,
  and is a member's seat with a vote once it has ended, as in 0.17.0; so the end of the machine's seat moves a base. The Constitution
  reads it otherwise (2026-12-31, derived): the seat stays in the base at all times, and the key casts no vote for it. Where a list names
  the key, the count is read so already (above); a lone act that a member's seat carries, a family member's lone removal of an agent, is
  still the key's own where that seat names it.
  (v) The room's key. A machine's seat is the key's own: the call group gives the key that holds it its leaf by its own vouch under its
  own name, whoever lists it (no person's list is read for that leaf), and reads no person in by a machine's seat, an agent's or a
  node's (CC 4.5.4 "in a scope of its own"; CC
  3.1.4 "the signer is the member whose leaf it is" and "a node key never vouches"; `mls._live`). What the call group does not read yet:
  once the machine's seat has ended, the key is still read as a device of the person whose list names it, where that person holds a seat.
  The Constitution reads it otherwise (2026-12-31, derived, for CC 4.4.3.16 "a removed member receives nothing new"): the key is owed
  nothing new there. Until the call group reads that, a host leaves such a key out of that person's devices (`seat::machine_seated_in`),
  and puts no agent's or node's key on a person's device list.
  (vi) The consent to a machine's seat. A key that two persons' lists hold speaks for no party (CC 4.4.3.30), and its acceptance of a
  machine's seat on a row of its own is read so too: the admission concludes and seats nobody. The same key's signature on the admission
  itself seats it, and `seat::machine_seated_in`, which reads at the admission's own past, answers that the room has seated it. To be one
  reading: the consent to a machine's seat is the key's own, in both shapes, and no person's list is read for it.
  (vii) A further key of a seated agent. Only the key the room has seated is read as a machine there. Another key of the same agent, put on a
  person's device list by a row that names no word of it, speaks there as that person, also where an owner-binding that says `agent` is in the
  past of the row it signs (0.17.0 did not count it then). Where the agent's own list is in that past as well, two lists hold the key and it
  speaks for nobody. The Constitution reads it otherwise (2026-12-31, derived): the room has seated the agent, and every key of its own set
  signs there as the machine's.
- **5c. A device on a person's list.** A key added by a row with no word of the key in its past is that person's device, whatever record
  of it is held. Where the adding row is the key's word or has it in its past, the key is a machine's there: no voice of the person, none of
  the person's keys, in no count of the list (`machine_key_under_person`).
- **5d. The first key.** A list whose first record has no word of the first key in its own past is a person's list, and stays one: its other
  keys keep their places, whatever the first key signs later. Of several first records of one key, one without the word in its own past is
  enough; a first record that is the word, or has it in its past, founds no person's list and takes nothing from the others. A name with no
  such first record has no person's list: an agent's own signature adds no key, and an agent's voice (every first record of it says `agent`)
  seats no further key by its own count.
  Every first record of one key is the ONE head of its list, so a reading that holds one of them reads every first record of the list among
  its rows: the rows a reader holds for the list's own changes (their count is read over the reading, as their answers are), a row's own past
  for a count in a room. Which of the records has the lesser id decides nothing. One reading stays with the row's own past alone: an add
  under a voice concludes nothing where every first record of the voice IN THE ADD'S OWN PAST says `agent` (the ruling of 2026-11-30, "an
  agent's voice seats no further key by its own count"), so a room key is added to a voice that has both kinds of first record by a row that
  names one that is no word.
- **5e. One name, two lists.** The two are told apart by the door a change comes through, never by what its past holds. A change taken in at
  a head of the list by the list's own count, or by its one-day path, is a change of the person's list, whatever else it has in its past. A
  change that the owner signs and that cites the owner-binding the first key cosigned is a change of the agent's set (8). The keys of a person
  are the person's list alone, and the keys of an agent the agent's set alone, also where one name carries both. A row's past decides one
  thing only: the kind of the place that row gives to the key it places.
- **5f. A founding record of a room.** Its signers and its duty entries are read at the record: a key is a machine's there where the
  record's past holds its word. A record no person signed concludes nothing (as before).
- **5g. The owner of a key.** The binding is the word of the key it binds. The owner is a person there where the binding has no word of the
  owner in its past.
- **5h. A record's term.** A `user` or `accord_holder` record that has the key's own machine word in its own past concludes nothing: it
  founds nothing, covers no instant and lengthens no term. Any other record of the key covers as its own bytes say.
- **5i. An agent's seat, for the rule that binds an agent** (CC 4.5.4; `agent_consent`). A key holds an agent's seat in a room where it holds
  an `agent` seat there, or a member's seat that is an agent's place (5a). A removal of its member's seat is an agent's removal where that
  seat was an agent's place at the heads the removal names, read over the removal's own past. A key seated as a person is bound by no such
  rule and its removal is no agent's removal, whatever word of it is held.
- **5k. An agent's seat is never given to a seated person** (as shipped in 0.18.0 and gone in the release after: no base moves by such an admission any
  more, `KEY_IN_ROOM.md` 4; CC 4.5.4). An offer of scope `agent`
  concludes nothing where a key it seats holds, at the heads the offer names, a member's or a founder's seat in that room that is a person's
  place. An agent's key is in no count of the room whatever other seat it holds, so such an admission would take a member out of every
  count by the admission's count and that one key's signature, where the room's removal is needed. The room ends the person's seat first.
  The seat is read at the heads the offer names, over the offer's own past: a member's admission and an admission in scope `agent` of one
  key that are concurrent at one head both seat it. AS SHIPPED in 0.18.0 the key is then in no count while it holds the agent's seat. The
  Constitution reads it otherwise (its answer of 2026-12-31): the agent's seat binds the key that took it, and the person's seat keeps its
  place in the base. That reading comes with the release that takes a seating row's scope into the kernel.
- **5l. The names of a list's next change** (`seat.next_change_names`). Beside the tips and the answers, every first record of the list
  that is held and is not in the tips' past: a change that names what the function gives reads the list as the reader does, so whoever
  holds a first key cannot stop the list's next change by signing a further first record that says `agent`.
- **5j. The persons of a room's MLS group.** A key is an agent there by its seat in THAT room (an `agent` seat, or a member's seat that is
  an agent's place): a word that is only held, or a seat in another room, makes no agent of a person here.

**No end of a key is read for its kind.** A word that concluded stays the key's word in every placing row that has it in its past,
whatever the key signs or ends later. For a seat the two could not differ anyway: a seat that survives its key's own end has the seating
row in that end's past, and with it the word. A founding record is read by the words in its own past in the same way: a room that no
person founded stays so when the founding key ends itself.

**6. What goes.** The key records a reader holds beside the rows are no source of a key's kind any more (`HELD_RECORDS`; in the crate
`CutSpec::held_records`). The standing rule goes ("only where it stands against the key's own ends": drafts 1 and 2, 3a to 3g), and with it
the middle pass of 0.17.0 (`seat::needs_middle_pass`, `Links::ends_only`): no end of a key and no pass is read for a key's kind.

**7. What it costs** (the Constitution's words, shortened).
- A machine whose rows never carry its word reads as a person's. No rule catches that; it is what a fresh `user` key does.
- A key can read as a person's in one room and as a machine's in another.
- A key seated as a person's whose word turns up later keeps that seat until the room removes it.
- A machine's key that signs a separate `user` record has no end by it; only its own revocation ends it.

**The scope a host states.** Where the signed bytes of an admission state no scope and the host gives the row its scope, it states `agent`
exactly where the row has the key's `agent` word in its own past (`seat.kinds_at_in`), and a removal states the scope of the seat it ends.
A scope taken from a record that is merely held, or held later, would undo rule 1 one layer above this reading.

**A silent seating row** is one whose own past holds no first record of the key it seats, neither a word nor a record free of one. There the
first records of that key that the host HOLDS decide, all together: `agent` where every one of them calls it an agent's or a node's, and at
least one an agent's; else `member`. Once a record free of the word is held the seat is a person's and stays one, and nothing a later row names
is read. (The Constitution's reading of 2026-12-31, derived: a statement whose signer's key record is not held waits and is never counted, CC
2.6.1.8, so no reader counts such a seat without a record of its key.) AS SHIPPED in 0.18.0 this is the host's to state; the kernel reads it itself
in the release after. A host cannot state it of a FOUNDING record that lists an agent and names no record of it: 0.18.0 seats that key as a person. A word's own term is not
read: a record that has run out is the key's word all the same.

**8. Not in this page.** The agent's set of a name (the keys an owner adds to an agent: 5e), and with it the third kind of word. The `agent`
fact of a withdrawal's target (CC 2.4.1.1 rule 5, the owner's withdrawal of its agent's row), which a host fills from `agent_keys`: a key with
an `agent` word or an `agent` seat anywhere among the rows. That reading is not moved: the rule already needs the owner-binding the
withdrawal names in the target's own past. A row that
a key with records of both kinds signs in no place at all, as itself: such a row gives its signer no place and no voice in any count. A
grant's own `identity` field at the trust root, and a manifest's: the caller's fact. A machine's place at the granting row is `node`. `user` is
stated only where that row gives no machine's place AND every record of the key that is held says `user`: a grant seldom has its grantee's
record in its past, and a grant read as a person's asks no owner, so this fact leans to the machine (ADOPTING). It is to become a kernel
answer. And one
part of 5a is not read yet: a seat that a row gives a key AS an agent (scope `agent`) is an agent's seat here whether or not the row has the
key's word in its past. That seat gives no person's place and no vote, so nothing rests on the difference; the released producers write no
such seat. For a node listed in the founding record of an infrastructure community it is read: without the node's word in the record's past
the key is a listed person who did not sign.

**9. Cases** (`check_key_kind.py`).
- A person with three devices; the first is taken off by the two others and then says it is a node's, or an agent's: nothing changes for the
  person, in one pass. The same for a room the person founded alone, a room the person moderates, and a voice in a private room.
- The SECOND device, still on the list or taken off, says it is a machine's after it voted with two others to remove a member: the removal
  stands and the member stays out.
- A device added by a row that names the device's `node` record: no voice of the person, none of the person's keys.
- A key admitted to a room as a member by a row that names its `agent` record: in no count. The same key admitted by a row that does not:
  a person's seat, counted, until the room removes it.
- A founding record that two keys sign whose `node` records it does not name: it stands and seats both as persons. The same record naming
  both records: it concludes nothing.
- A voice, and a person, with two first records of which one says `agent` or `node`: a person's list in both orders of the two ids, and its
  own count adds a key by a row that names either record with the other, or the one that is no word.
- A voice's room key that says it is a node's and is added to the voice a second time by a row that names that record: it stays the voice's
  key. A member seated as a person and admitted a second time by a row that names its agent record: a person's seat until the room removes
  it.
- A room of three persons and a member whose seat is an agent's place: two of the three admit a further member. The same member seated as
  a person is in the count, and two of four are too few.
- The three cases of the Constitution's answer of 2026-12-31. A: a member seated by a row that names no first record, whose first key then
  signs a second first record that says `agent`, which another member cites in a counted row: nothing changes there, and the member's vote
  counts. B: a member whose seat is an agent's place ends its own key: the seat is still an agent's place; and a room that no person
  founded stays so when the founding key ends itself. C: a member seated as a person is admitted in scope `agent`: the admission concludes
  nothing.
