# A key's kind, by its place (rules page, draft 3)

Text: the Constitution's reading of 2026-12-30 on CC 8.3.4 "A key's kind across its records", CC 2.4.1.1 "Which record begins a self",
CC 2.6.1.7 and CC 3.2 "Who owns a key". It replaces the reading of 2026-12-18 ("a key's type is what any record of it that the reader holds
states") and with it drafts 1 and 2 of this page (0.9 to 0.17.0). The sentences get into the text with its next edition.
Model: `seat.words_of`, `seat.kinds_at`; check: `check_key_kind.py`. No clock, no arrival order, no end of a key, and nothing that is only held.

**1. The rule.** A key is a machine's IN A PLACE where the row that gives it that place is its own word that it is a machine's, or has that
word in its past. A row the key signs in that place is read with the place's kind, whatever that row's own past holds. A word that the
placing row neither is nor has in its past changes nothing in that place, whenever it is held or named later.

**2. A key's own word** is a row the key itself signed, one of three:
- a key record of the key (a `registered` offer over the key) whose identity types include `node` or `agent`; the first record of an agent's
  voice is such a record;
- an owner-binding over the key that the key cosigned, whose `target_kind` is `node` or `agent`, live or ended;
- the key's own statement over an occurrence of class `agent` that names it (not read by this reference yet: 8).
A row another key signed over the key is no word of it. A binding that states no `target_kind`, or `person`, is no word.

**3. A row's past** is the row itself, the rows it names and the rows those name. Nothing is in a row's past by rule: not its signer's
records, not what the reader holds beside it.

**4. The places, and the row that gives each.**

| The place | The row that gives it |
|---|---|
| The first key of a list (a person's own, a voice's) | the list's first record |
| A further key on a list | the row that adds it (for an addition that landed after a day: its request) |
| A seat in a room: member, founder, a duty, `agent`, `node` | the row that seats the key: the founding record, or the admission or conferral |
| A node under its owner, an agent under its owner | the owner-binding (it is the key's word) |
| A seat by delegation (a deferral seat, a root grant) | the row that confers it |

A reading that is asked of no row (who owns this node, who is given this room's key now, which keys are a person's) stands on the row that
gives the key its place.

**5. What follows.**
- **5a. A seat in a room.** A key seated as a member by a row with no word of the key in its past holds a person's seat. A word that turns
  up later changes nothing there: the room ends such a seat by its count, as it ends any seat. A key whose seating row has its `node` word in
  its past is seated in no room but an infrastructure community (as before). An entry that seats a key AS a node or an agent needs the key's
  word in the seating row's past; without it the entry concludes nothing for that key.
- **5b. A count in a room.** The base is the names whose seat is a person's place. The voice of a signature is the name its key speaks for:
  the key's place on that name's list is a person's place (5c), and the name's seat is a person's place.
- **5c. A device on a person's list.** A key added by a row with no word of the key in its past is that person's device, whatever record
  of it is held. Where the adding row is the key's word or has it in its past, the key is a machine's there: no voice of the person, none of
  the person's keys, in no count of the list (`machine_key_under_person`).
- **5d. The first key.** A list whose first record has no word of the first key in its own past is a person's list, and stays one: its other
  keys keep their places, whatever the first key signs later. Of several first records of one key, one without the word in its own past is
  enough; a first record that is the word, or has it in its past, founds no person's list and takes nothing from the others. A name with no
  such first record has no person's list: an agent's own signature adds no key, and an agent's voice (every first record of it says `agent`)
  seats no further key by its own count.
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

**6. What goes.** The key records a reader holds beside the rows are no source of a key's kind any more (`HELD_RECORDS`; in the crate
`CutSpec::held_records`). The standing rule goes ("only where it stands against the key's own ends": drafts 1 and 2, 3a to 3g), and with it
the middle pass of 0.17.0 (`seat::needs_middle_pass`, `Links::ends_only`): no end of a key and no pass is read for a key's kind.

**7. What it costs** (the Constitution's words, shortened).
- A machine whose rows never carry its word reads as a person's. No rule catches that; it is what a fresh `user` key does.
- A key can read as a person's in one room and as a machine's in another.
- A key seated as a person's whose word turns up later keeps that seat until the room removes it.
- A machine's key that signs a separate `user` record has no end by it; only its own revocation ends it.

**8. Not in this page.** The agent's set of a name (the keys an owner adds to an agent: 5e), and with it the third kind of word. A row that
a key with records of both kinds signs in no place at all, as itself: such a row gives its signer no place and no voice in any count. A
grant's own `identity` field at the trust root, and a manifest's: the caller's fact, to be filled by this rule at the granting row. And one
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
