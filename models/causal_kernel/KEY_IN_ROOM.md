# Who a key is in a room (rules page)

Status: built in 0.19.0, in the model and in the crate; rule 1 of 2a as it stands since 0.19.1. It follows `KEY_KIND.md` 5b as shipped in 0.18.0 and closes six of its seven limits; the seventh, a
further key of a seated agent, waits for the reading of an agent with several keys. The rule is the Constitution
session's public ruling of 2026-12-31 (UTC), CIRISConstitution#335, the comment "Two things that follow from the rule above". It is derived from the
text, and its steward may overturn it. A quotation with a CC number stands in that number at rc24 (the edition the kernel pins) and at rc25, or at rc25 alone where that is said.
It takes in the session's answers to its drafts; section 10 lists them.

## 1. Why one page

0.18.0 read "whose key is this" a lane at a time. In the crate 80 functions worked it out for themselves. The fix of 0.18.0 was found incomplete eight
times, each time in a lane or a wire shape that nobody had written down; the eighth, a receipt, was wrong in the crate alone. So this page gives one
reading, and section 7 the one function that every lane calls. Going through the source once more for that function, and reading every small room instead of
chosen ones (section 8), then found more of the same kind: the last part of 2b, and the last point of 5.

## 2. The reading

**2a. Who signs.** Row r of a room is signed by key k and names an author (`iss`). In that room, on that row, in this order:
1. **Nobody**, where k ended itself in r's past (as now), or where r names an author that is not who rules 2 to 4 give. Such a row is kept and never
   refused, and it is nobody's: not the named person's, and not the key's own. By whose lists that is read:
   - **A row that names a person is read by that person's list alone**, an act and a vote alike, whatever other list has the key: "A statement's key MUST be a key of its
     `iss`" (CC 2.6.1.7). So a key that two persons' lists hold speaks for each in the rows that name them, and nothing it signs later changes whose an earlier row is. (Acts
     since 0.19.1; votes, ballots and the signatures on a counted row since 0.20.0. Section 2f keeps such a key from being two voices.)
   - **A row that names the signing key itself** names who the first of these says, and is read as if it stated them:
     1. a first record of k's own in r's past: k's own name;
     2. a list that has k in r's past: that person;
     3. a first record of k's own that is only held: k's own name;
     4. a list that is only held: that person.

     A first record of its own is one that k signed as itself: the founding record of a list of its own, or its word that it is an agent's or a node's. So an agent that leaves takes
     nobody with it, also where a person's list has its key as a device. Only a row whose past has that list, and neither the agent's seat nor a record of the agent's, is read by
     the list.

     **A statement that is no row of a room** (issue #228, `seat.statement_voice`, `Persons::statement_voice`) is read by the same function, over the statement row's own past: a key that a list has, signing under its own reference, speaks for that person; one with a first record of its own speaks for that name alone; signing as an identity, it speaks for it where that person's list has the key, whatever other list has it. What is left of `seated_key_signs_as_itself` is a key that two other persons' lists have, signing under its own reference (and `own_row` still reads its two rows in their role). The rows the reader holds beyond the row's past are not read by this answer (items 3 and 4 come to items 1 and 2).

     A producer MUST NOT sign such a row with a key that a list has, and older producers did, on every row. "A reader that holds one reads it as it reads a statement of the key
     signed as the identity." And "Where the key had an identity of its own before it was bound, what it signs under that identity speaks for that identity alone. It gives no
     authority in anything the person has a seat in." (Both CC 2.6.1.7.) So k's own name speaks for a seat that this name holds, and for none of the person's, and a person who adds
     a key to their list makes none of the rows theirs that it signed under a name of its own. A record that k signs while a list has it, as that record's own past
     shows, begins no name (CC 2.4.1.1). Where two other persons' lists have k the row is nobody's. (0.19.0 read every such row of a listed key as nobody's.)
2. **The machine, itself**, where a row in r's past has seated in that room, as a machine, k or the agent whose own set names k. Whether or not that
   seat, or k's place in the set, still stands. No person's list is read for such a key. (AS BUILT in this release: k itself. The agent's own set, the keys an
   owner adds to it, comes with the reading of an agent with several keys; until then such a key reads by the person's list, limit vii of 0.18.0.)
3. **The person** whose list gives k a person's place, where no end of k on that list is in r's past. A key two persons' lists hold is nobody's on a row that names nobody (as now), and rule 1 says whose a row is that names somebody.
4. **Itself**, where no list names it.

**2b. At which row.** At the past of the row the key signs, and at no other: "A vote is read in the past of the row it is on" (CC 2.6.1.7). The seating
is read where the key's end is read. A count that takes votes from rows of their own reads each at its own row. The agent's own set is read from the same
rows as the person's list would be on that row (in a count, the row's own past), so that neither is read further than the other. The cost is the one an
eviction has: a row that names only what it answers may have a past that stops before the seating, or before the owner's add of a further key, and there
the person's list is read.

The same holds of a row that another row judges or takes in, and it is where a reading goes wrong unseen:
- **An act that a count judges** (a removal, in the lift of it, in the room's receipt of it, and in an admission of the key it removed) is its author's as
  they were AT THE ACT. The author is no voice of that count and not counted over, whatever has become of the key since: taken off their list, or seated by the
  room as an agent.
- **A leaving, in the past of a row that reads a roster at the heads it names**, is read as a reader who holds that whole past reads it. The rows at those heads need not
  hold the list that says whose device signed. So a person who left under a second device is on no roster that has the leaving in its past: not for a count, not for
  an open decision, not for a lone act, not for the room's keys. And where the person has taken that device off the list BESIDE the leaving, the leaving is nobody's there
  (a removal beside an act takes its authority, R3 of `PERSONS_AND_DEVICES.md`): the person keeps the seat, and the vote.
- **A key that the counted row names** (the holder whose duty is ended, the officer's target) is read at that row, and where the room has seated it as a machine
  it is that key and nobody whose list names it.

**2d. A private room.** A room key is read as its voice, and the voice as its person, by the same rules; no machine's seat is read through a voice. An agent has
no set there: "an agent's voice is one room key", and a second room key of it "is a second voice" (CC 3.1.3.2). From a voice to its person takes the
binding: "A tally of persons there is missing at a node until that node holds the bindings" (CC 4.5.13). Where it is not held the function says that the
person is not known yet, and never "itself".

**2c. A seat is a name's.** A seat's kind is read at the row that gives it, from the first records of the seated name's first key that this row's own past
holds, all of them together: a machine's seat where every one of them says so. A later record of the key gives no seat and changes none.
- **The silent row**: where that past holds no first record of the key, the first records of it that the reader HOLDS decide, every one of them saying so
  (CC 2.6.1.8: a statement whose signer's key record is not held waits, so no reader counts such a seat without one). A founding record is the seating
  row of each key that signs it, so the same is asked there. Nothing another later row names is read.
  A person's list decides before a record that is only held, where that past has the list name the key in a person's place: what the key signs beside the row, or after its person
  has taken it off the list, makes no machine's seat of theirs. Where the list adds the key beside the row or later, the record decides: no add to a list takes a machine's seat.
- Two rows that give one key a seat are two seats, each read at its own row.
- **The scope `agent` is this reading, and nobody states it.** The signed bytes of a seating row, and of a removal, state no scope. What a host states for a
  key whose first records are a person's is a member's seat, and what it states for a key whose every first record says `agent` is an agent's. Where nothing says
  what the key is, the stated scope stands.
- A seat placed without its key's consent changes nothing the key gives or is owed; over an infrastructure community a node's seat asks no consent, and it
  changes nothing either.

**2e. A list of keys.** Three rules hold wherever a key's place on a person's list is read, and each was broken somewhere until this release:
- **A list ends only a key it has had**: "The roster that seats it revokes it by its count, and that ends the seat" (CC 2.4.1.1). A removal counts against a key only where that
  list gave it a place, with its consent, by a row that does not come after the removal. An addition beside the removal is one the removal ends. A place that a rotation hands on is
  one the list gave, so its void of a rotation ends the key that was rotated into.
- **A reading that leaves a key's ends out leaves out that key's alone.** The next change of a list names the last removal as its head, so a reading without any removal loses every
  device added after one: "A device added today can therefore sign a row written yesterday" (CC 2.6.1.7).
  **A removal of a key the list did not have is no end of that key, so that reading keeps it.** "Three may revoke a key, and no other. ... The roster that seats it revokes it by its
  count, and that ends the seat" (CC 2.4.1.1, rc26): a list that removes a key it never had ends nothing, and the addition after it names that removal as the list's newest change, so
  a reading without it loses the addition and the device (issue 222). `seat.ends_of_key` asks `seat._list_had_in`, the one reading of whether the list had the key when the removal came
  (`list_had` is the same function over a concluded set); no caller reads a second copy. The key then counts for its person on a row that names nothing of the list, and is among
  `person_keys_ever`. A removal of a key the list HAD is its end, as before, and so is a removal beside an addition of it (the removal ends it). Where two persons' lists hold the key,
  it speaks for neither (2f's rule for a key of two lists). MUTATION `list_absent_removal_ends` (every removal that names the key is its end, the reading before).
  **Why the reading ends** (the crate passes rows and nothing else; the model's guard answers in two cases, and the page says where). Asking whether a list had a key, for removal `e`,
  reads only the rows that do not come after `e` and are not `e` (`_list_had_in`: `rows` is the rows less `e`, less what comes after it). Inside it, whether the list SEATED the key
  (`seated_ever`) reads those rows, and in them asks the same question for each removal `e2` they hold, over the rows less `e2`. In the CRATE every nested ask is over rows it was handed
  (`removal_had` takes `before()`, which leaves out `op`; `seated_ever` reads `rows` or fewer), so the rows strictly fall with each nesting and the nesting ends: it has no guard.
  In the MODEL the proof did not hold as first written: `seats_of` reads the key lane through `KEY_VIEW`, the harness's view over every row held, and that view asks the list again
  for the same removal and the same rows. The model's guard `_HAD_BUSY` (an ask that comes round again over the same rows answers "an end", the reading before) answers in exactly two
  cases of `check_key_in_room.py`, each a removal of m1's device by that device's own act with the device taken off the list since ("the same, and m1 has taken that device off the list
  since", and "and with that device off the list since"; the pair `('xc', 'm1c')`), and in no other. The check holds the set of answers to that pair (`HAD_FIRED`), so a new case that
  makes the guard answer fails it. The crate has no such path: a host's key view is a fact it hands in. **A host's `KeyView` must answer from facts fixed before the read, and must not call
  the kernel again over rows that hold the removal being asked of** (`ADOPTING.md`). The crate replays both cases from `seat.json` (the scenarios of this check, read under the window rule)
  and answers as the model does, so the guard's answer is the answer the smaller read gives there.
- **Whose a seat is, is read at the row that gives it** (section 4).

**2f. Each voice of a count needs a key of its own.** For one answer of one count (an objection, a yes, a ballot), the voices are the most persons that can each be given a
different key from among those they gave that answer by. So one key is at most one voice of an answer, whichever persons its rows name; two persons who gave the same answer by
one key alone are one voice; and a floor of two voices asks two keys. A yes and a no in one window are two answers, each counted by itself. No row that arrives lowers a count
by this rule: a further row only adds a way to place somebody. Who is set apart from a count (the author of the act it judges, a holder it names) takes no key. Only a key that
two persons' lists hold can answer for two persons, so every other count reads as before. The rule is the Constitution session's of 2027-01-01, derived from CC 2.6.1.7 and
CC 4.5.13 ("A person's live vote rows on one proposal that agree count as one voice"), ahead of the edition that states it. It is one function, `seat.own_key_each`, asked by the seat rule's count, a lift, a window
and an election.

Still open, and asked: which of two persons is the voice where a count weighs its voices, and how two ballots with different rankings by one key are read. Until it is answered
the persons are placed in the order of their names.

## 3. What the signature gives

Of a key that 2a reads as the machine, itself:
- **Nothing under a person's name**: no voice, answer, act or content; no taking back of a person's row, one this same key signed as the person's device
  before the seating included; no acceptance of a person's seat and no end of one.
- **What is its own**: its consent to its own seat, its own leaving, the acts its own seat and duty carry (under the trace rule, CC 4.5.4), its own
  statements, its own leaf.
- **The cost**: the person speaks in that room under any other key of their list, also after the machine's seat has ended. With that one key alone they have
  no voice there, take nothing back there and cannot leave, until they add a device.

## 4. What a seat in its name is worth in a base

- The machine's seat: nothing ("is in no count and in no base of any count, whatever scope the count reads", CC 4.5.4).
- A member's seat in a person's place that names the key: the person's seat, once, with any seat of their own. Where no list names the key the person is the
  key's own name. Either way the key casts no vote for it, before and after the machine's seat ends.
- **Whose a seat is, is read at the row that gives it**: the key's own where that row's past holds a first record the key signed as itself (the seat is that name's, and another
  person's list takes nothing from it); else the person's whose list gave the key its place, as that past has it, or as it was told later; else the key's own. Nothing after that
  changes it: no end of the key ("it stands although the key that accepted it, or signed the founding record, has ended", CC 2.6.1.7; R3a of `PERSONS_AND_DEVICES.md`), no record
  the key signs beside or after it, and no second list. So a person who takes a device off their list keeps the seat that names it. They vote and leave under their other devices,
  and the removed device does neither. A seat given to the key after that is the key's own. Where a seat names the person's first key, that is the person's name, whatever becomes
  of the key.
- So no seating and no end of a machine's seat moves a base, with the one exception of section 8. `KEY_KIND.md` 5k (an admission in scope `agent` refused
  to a key that holds a person's seat) goes in the same release, and not before.

## 5. What gives and what ends a machine's seat

- **Given** by the room's count and the key's own consent, in either shape: its signature on the admission, or an acceptance on a row of its own. No person's
  list is read for the consent. The key's own revocation is read as for any signature.
- **Ended** by the key's own leaving ("An agent's withdrawal of its own seat ends it, and with it the duty seats in its past", CC 4.5.4); by its owner's
  withdrawal of the key's acceptance, where the owner-binding is in that acceptance's own past and the acceptance is a row of its own (CC 2.4.1.1, rules 0
  and 5); by the room's removal, by its count or by the one member who may sign it alone (CC 4.5.13); by the key's own revocation, unless that has the
  acceptance in its past; by the end the seating row states; by the end of the room. By nothing of a person's list or a person's seat.
- It **stands again** by the lift, where a lone removal falls out of force, and by the remover's own withdrawal of it: "The author's withdrawal restores the
  seat and admits nothing" (CC 4.5.13).
- **A resignation names who leaves**: `member`, "The leaving member, equal to the CWT sub" (CC 2.6.1.4). 2a says whether the signing key may say so, and section 4
  which seats are theirs. A person's ends every seat in that room that counts as theirs, one that names another of their keys included, "whichever device
  signed" (CC 4.5.13, rc25), and no machine's seat. A machine's ends its own seat and nobody else's. And no leaving ends a seat of somebody else that names the very key that
  signs it: a removed device's ends nothing of its person's ("It gives no authority in anything the person has a seat in", CC 2.6.1.7). (A counted removal goes the other way: it ends the seat of the
  key it names, and "the person's other seated key keeps its seat", rc25.) Up to 0.18.0 the kernel's row did not carry the field and the seats were taken from the
  signer alone, so an agent that left also unseated the person whose list names it.
- **A yes given beside one's own leaving is void** (ruled on CIRISConstitution#224 for a key; by person here, as every end): whose yes it is, is whose seat it
  takes, read by the list as a base reads it. So a person who leaves under one device is not brought back by another of their devices, admitted beside that.

## 6. What the key is owed

- The room's keys as the holder of its machine's seat, as itself, while it stands ("on the roster for content, wraps and audience", CC 4.5.4), whoever lists
  it, and nothing else there. After it has ended nothing new, also where the key itself holds a member's seat ("a removed member receives nothing new",
  CC 4.4.3.16). A seat that stands again is owed again.
- No person is owed anything by a machine's seat. A further key of an agent is read by the agent's own set, as now.

## 7. One function, and the check that holds it

One function answers 2a: given a row, its own past and the key that signed it, it says who that is, and takes the room and the named author from the row itself, so
that no caller can forget to say them (`seat.signs_as` and `seat.rep_for_act` in the model; in the crate `seat::signs_on`, and `Persons::of_row` for the persons
of a row's count). One more splits a roster into its persons and its machines (`Seats.roster_keys`), and one says who an act's author is to a later count
(`act_author`). Every lane calls them. `check_one_reading.py` and the crate's `tests/one_reading.rs` read the SOURCE and fail where other code maps a key to a
person, with a list of exceptions, each with its reason (a person's own list and its changes; who owns a key; the base, which is read by the list). For
the author of content a host asks `seat::machine_seated_in`.

| Lane | What changed in 0.19.0 |
|---|---|
| A counted row's own signatures; the merge; a window's answers; a lone act and its receipt; a countersignature | nothing but section 4 |
| A lift, a count's receipt, an election's ballots, declines and leavers | each read at its own row, not at the row that counts it |
| A family, where a member's seat does what `moderate` does in a community (CC 4.5.13); the proposal of a lone admission | read at every one of those places |
| A window's opener, held row and landing | the same reading at each |
| Leaving, an acceptance, a reply to an invitation, the taking back of a row, a grant placed at the room, an affiliation's officers | read; before, they were not |
| The author of content | the host's, by rule 2 alone (`seat::machine_seated_in`): "An eviction ends authority and not authorship" (CC 2.6.1.7), so a removed device's content stays its person's |
| The call group's leaves | nothing new after the seat's end |

## 8. The acceptance cases

The eleven checks of CIRISConstitution#335, each over every world a generator makes and not only on hand-written ones. `check_worlds.py` makes every room of three
persons and one agent's key with up to three events among twelve, each event with every past it can have: 5,072 worlds. The agent's own record is held in each, and no row names it. Ten of the eleven sentences hold in every
one; the one on a further key of an agent waits for that reading. Two more hold in every one: a removal from a person's list moves no base and leaves the removed key no vote and no
leaving for the person's seat, and a list that never had the key removes nothing. The crate reads the same worlds and gives the same answers. In short: a seated key, and a further
key of a seated agent, adds no voice; no seating and no end of a machine's seat moves a base or changes whose voice a set of signatures gives; the key is
owed the room's keys by its seat, whoever lists it, and nobody else by it; nothing new after the end, which takes the keys from that key alone; a seat with no
consent changes nothing; no list and no end of a person's seat gives, takes or ends a machine's seat.

**The one exception**, or the generator fails a right answer: a later admission of the same key is not counted over the author of a lone removal of it that is
in force (CC 4.5.13).

Written by hand first, since each was met: the seated key resigns while its seat stands, and after the room has removed it; it withdraws the offer, or its
acceptance; its lister resigns; its owner withdraws; a key on two lists accepts a machine's seat on a row of its own; a vote signed before the seating and
counted after it, in a lift and in an election; a further key of the agent on a person's list, with the agent's own set in the past and not; an agent seated
by a silent admission, and by a silent founding. Every case of 0.18.0 stays. One changes its answer: a founding that two keys sign, whose `node` records it
does not name, is founded by no person once those records are held, and concludes nothing (as in 0.17.0).

## 9. The shapes an act can take

Part 2 of the way to scenes that are exhaustive over the wire (`ROADMAP.md`, "When the scenes are enough"). Each act below has more than one shape. Every case is
written again in each shape and must give the same answers. The list is drawn from the pinned policy and family tables, and a row family or member that no shape
names is an error, so that nothing on the wire is left out in silence. `check_shapes.py` draws the shapes from the acts table (`data/governance_policy_acts.tsv`): 337 rewritten cases, no difference, and it lists the rows of the acts and family tables that no shape names (244 today: 55 acts, 65 act and policy pairs, 15 families, 109 members of families), each of them an error of the check.

| Act | Shapes |
|---|---|
| The joiner consents | a signature on the admission; an acceptance that names the offer; a standing acceptance the offer names; an acceptance of a proposal |
| A member leaves | a withdrawal of the offer; a withdrawal of their acceptance; a resignation that names them |
| The room removes | its count; one moderator; in a family, one member |
| A seat ends by itself | the end its row states; the end of the room |
| The owner ends it | a withdrawal of the key's acceptance |
| A member votes | a signature on the counted row; an answer on its own row; a ballot; a receipt |
| A key says it is a machine's | its own `agent` or `node` record; an owner-binding it cosigned; its statement over an occurrence of class `agent` |
| The word is in the placing row's past | named by it; named by a row it names; not at all, and held |
| A person acts | their first key; another device; their room key |
| The row names its author | the key itself; the person whose list names it; somebody else |
| Two rows meet | one in the other's past, either way; concurrent |

Two notes. A withdrawal of an admission by the one it seats ends that seat and undoes nothing of the admission (CC 2.4.1.1 rule 0 with CC 4.5.4): keep the shape.
A founder's withdrawal of the founding signature that names no duty ends their stay, as now: one answer the text still owes (CIRISConstitution#336).

## 10. Asked and answered

Answered by the session on 2026-12-31, taken in above: no vote for a member's seat given after the machine's seat ended; 5k goes with section 4; the silent row
by every first record held; a row under another's name is kept and nobody's. **A grant** whose row's past does not say what its holder is leans to the
machine: a pipeline's grant "confers nothing until its acceptance is held" (CC 3.1.2.1), which the owner signs, so no kind is needed; for a stalled room's
recovery the person must be shown, read at the widening, which "is signed by the named key itself" (CC 3.2 T7).

Answered on draft 2: the agent's set from the same rows as the list (2b); a room key as its voice, then its person (2d).

Answered after draft 3: an objection that its signer's person withdrew is none of a lift's voices where the lift has the withdrawal in its past ("A person's live
vote rows on one proposal that agree count as one voice", CC 4.5.13); one the lift does not know of changes nothing in it. Any live key of the person takes it
back, and never a key the room has seated as a machine. On a person's own list of keys it is otherwise: "Only the key that signed an answer withdraws it"
(CC 3.3.6.4).

Answered after 0.19.0: the order of rule 1 for a row that names the signing key itself, which is the order of CC 4.5.4 for a seat; and a record signed while a list has the key begins
no name, for a seat as for a row.

## 11. A key grant to a voice whose seat names a further key (0.20.0)

A grant is addressed to the voice and names a key of it: "Each row is addressed to the voice and names its key in `recipient_key`" (CC 4.4.3.16), and in a private room
"the recipients are the room keys of the seated voices" (same). So the host states the PERSON (the voice, by the first key of the list) in `sub` and the device's key in
`recipient_key`, whichever key the seat names. "A room names a person by the first key of their list, and a producer MUST name them so. A reader that meets a further key there
reads the seat in two steps" (CC 4.5.4): "A person's seat is the seat of the person whose list gave the key that place, unless the row's past has the eviction that ends it."
So a seat that names the device seats the voice (`key_grant._voice_seated`, by `seat.as_persons` in the grant's own past); before 0.20.0 the grant read the roster's keys as
they stood, and concluded nothing (`key_grant_recipient_not_seat`) for the person, and nothing (`key_grant_key_not_of_voice`) for the device. The device is never the voice.
Read at the grant's own past: an eviction of the device in the SEAT's own past makes the seat the device's own (the person is not seated by it); an eviction after the seat
leaves the seat the person's and ends the device's place, so a wrap to it is `key_grant_key_not_of_voice`. The minter of an epoch is read so too (`key_grant._live_in_seat`): "the epoch's minter, an active member occurrence at `asserted_at`" (CC 3.3.2). A key the roster holds
for a person's seat mints while its place on that person's list stands in the grant's past, since "The evicted key gives no voice for the seat and is owed nothing by it, and another
key of the list votes and leaves there" (CC 4.5.4); a key of the person that the roster does not hold mints for itself where the person is seated by any of their keys. A device the
person took off the list before the grant mints nothing, though the seat stays the person's; a removal beside the grant, or after it, leaves it standing.
Every other answer of `key_grant` is as before.

Asked after the lane of a further key that leaves: section 12.

## 12. A further room key that leaves by its own withdrawal

Quotations stand at rc26 (CIRISConstitution, `constitution/`). The kernel pins an older edition; a sentence here is checked against rc26 only.

**12a. The text.**
- CC 3.1.3.2, a voice and its keys: "A voice's keys are a roster of its own, kept as the key roster of a self is kept, except that a room key MAY also leave by its own withdrawal."
- CC 3.1.3.2, a private room seats voices: "Its seat in the voice is ended by the voice's own count or by the key's own withdrawal. Its liveness as a key ends only by its own revocation."
- CC 3.1.3.2, a room key is not seated again: "In a private room a room key whose seat has ended is not seated again. This holds of every end of the seat, a resignation included."
  And: "A seating of such a key concludes nothing, `membership_room_key_ended`."
- CC 3.3.6.4, of a person's list: "a seat in a self roster ends only by the roster's count". So a key of a person's list that withdraws its own row keeps its seat.
- CC 2.4.1.1, a withdrawal: "An act under the target that the withdrawal has among its ancestors stands. One that has the withdrawal in its own past does not count."
  The seat ends by ancestry and never at an instant.

**12b. The rule.** A room key of a voice, first or further, that withdraws a row of its own ends its own seat in that voice.
1. **B, the occurrence.** The row is the `identity:occurrence` that seats it. The model read this already (`ender_parts`, `roster_seat_offer`): nobody else's withdrawal of that row ends the seat.
2. **C, the key's own record.** The row is the key's own `key:record` (a `registered` offer the key signed over itself). The Constitution ruled this on 2026-11-30 (G41); its text is owed (12d).
   It ends the seat only; "Its liveness as a key ends only by its own revocation."
3. **Where it reads.** A row that has the withdrawal in its past is nobody's for that key (`person_of`); a row beside it stays the voice's. `person_keys` drops the key.
   A reader that holds the withdrawal owes the key's leaf a removal from the room's group, as for an eviction held (`seat.key_evicted_at`, which asks `key_list_ends`); a later
   row of the key in the group's Commits is read as after an eviction (MLS_ENDED_LEAF.md).
4. **Not seated again.** A seating of that key by a row that has the withdrawal in its past concludes nothing; beside the withdrawal it concludes, as beside an eviction. A new key is added as before.
5. **Not a person's list.** The same withdrawal by a key of a person's list ends nothing.
6. **One reading.** `seat.own_record_seat` says that a withdrawal is the key's own withdrawal of its own record; `seat.voice_own_ends_in` lists the ends (by the occurrence or by the record);
   `ender_parts` (the seat), `key_list_ends` (the host's list) and `_revoked_before` (the finality) ask them. Planted breaks: `own_record_unread`,
   `own_record_self_read`, `own_end_unread`, `own_end_final_unread` (check_key_person.py, cases "KL").

**12c. What changes for a stored row.** A host that read a further key's own withdrawal as no end now has: C, the key leaves; B, the same as before in `person_of` and `person_keys`, but
the host's list of ends names the leaf, and a seating of the key after the withdrawal concludes nothing (it concluded before). A scene with a further room key that withdraws its own record or
its occurrence and is read again after it changes in exactly those answers.

**12d. Asked, and answered 2027-01-02 (CIRISConstitution#338, derived from `v1.0-rc26`; the steward may overturn it). Both are as built.**
1. CC 3.1.3.2 says "Its seat in the voice is ended by the voice's own count or by the key's own withdrawal." It does not say which row the key withdraws. Is it the `identity:occurrence` that seats it, the key's own `key:record`, or either, and does a withdrawal of the `key:record` end the seat and nothing else ("Its liveness as a key ends only by its own revocation")?
   Answered: "Which row: either, and neither ends the key. As built. The exception is written against the rule of a person's list, where 'a key's own revocation of its own occurrence … evicts nothing' (CC 3.3.6). So the occurrence is the row the exception speaks of first. The key record is 'the seat row of a room key' (CC 2.6.1.11), so its withdrawal ends the seat too."
2. CC 2.4.1.1 rule 1 lets "the key that signed `T` (`T.attesting_key_id`)" withdraw T. The new key cosigns its own occurrence ("the new key cosigns it", CC 3.1.3.2) and does not sign it first. Does the new key's withdrawal of the occurrence fall under rule 1, or does the sentence "except that a room key MAY also leave by its own withdrawal" admit it by itself?
   Answered: "By which rule: by that sentence alone. As built. Rule 1 of CC 2.4.1.1 names the key that signed the row, and a further key cosigns its occurrence and does not sign it first. In a person's list the same withdrawal ends nothing."
## 13. A duty seat that names a further key (2027-01-02, CIRISKernel#241)

A room names a person by the first key of their list, and a producer MUST name them so. Where a duty seat (`moderate`, `takedown`, `slash`) names a further key of a person's
list, the person holds the duty. The rule is the Constitution's, CC 4.5.4, "A seat that names a further key of a person's list (normative)", at the tag v1.0-rc26:

"A room names a person by the first key of their list (CC 3.3.6.4), and a producer MUST name them so. A reader that meets a further key there reads the seat in two steps. *Its
kind.* A first record of the key in the row's past decides, as above. With none there, the seat is a person's where that past has the addition that gave the key a person's place
on a list (CC 2.4.1.1), and no eviction that ends the place (CC 3.3.6.4). Otherwise the first records the reader holds decide, and where it holds none, such an addition it holds.
So no later addition makes a machine's seat a person's. *Whose it is.* A person's seat is the seat of the person whose list gave the key that place, unless the row's past has the
eviction that ends it. No later eviction changes that, and no record the key signs later as itself does. The evicted key gives no voice for the seat and is owed nothing by it, and
another key of the list votes and leaves there. So an eviction from a list adds no member to a room and takes none from it. Where the row has the eviction in its past, the name is
the key's own, and the seat is read as above. A seat that names the first key of a list is the person's at every row, before that key's eviction and after it."

So a person's lone takedown, withhold, slashing and lone removal of an agent's key from such a seat, signed by their first key or by any live device of the list, concludes and is
in force exactly as from a seat that names the first key. A receipt of such an act is kept by another duty holder, whichever of their keys their seat names, and never by the same
person's other key. Where the seat row's own past has the device's eviction, or a first record of the device's own, the name is the device's own: the person has nothing by it, and the
device acts for itself. A device taken off the list after the seat leaves the seat the person's: the first key and the other devices act, and the evicted one does not.

**What was built.** One reading of whose a seat is, asked by every place that holds a seat and a person: in the model `seat.seat_person` (over `_member_rep`, the list read from its
own rows and never from the room's seats); in the crate `seat::persons_of_seats` and `Persons::member`. It is asked where a duty seat stands on a member (the seat's person, not its
stated name, is the member), where a duty seat follows the folded roster at several tips, where a lone act's signer is one of the keys the duty's base names (`seat.acts_for`,
`seat::acts_by`: a key that a seat names acts by the name only where the seat is its own), and in the end rule of a lone act (`removal_in_force`: the remover's standing now and at the
head the act names, the receipts that keep it, who is a holder other than the remover). `check_duty_seat_device.py` holds it (the cases of the text above, in every arrival order; the
plants `duty_seat_by_name`, `removal_standing_by_name`, `remover_receipt_by_name`, `seat_eviction_unread`, `seat_goes_with_key`, `seat_name_acts`), the crate replays it
(`tests/duty_seat_device.rs`), and `check_one_reading.py` and `tests/one_reading.rs` fail where code reads the stated key of a seat and is not on their list, each line with its reason.

**What was mended.** Kernel 0.19.1 and 0.20.0 read such a seat by its stated name: the person's lone act from it was read as not in force (in the model it did not conclude either), and a
person's receipt from such a seat kept nothing. A seat that is given before the row that adds the device to the list is held is read at the seat row's own past: "A counted row reads the key's place on the list in its own past" (CC 2.6.1.7), so that is the rule and no open point.

**The scene of the report, and what a producer writes.** The scene behind CIRISKernel#241 is a case of the check and of the replay: a room founded by the device, its map naming the device for
`moderate`, `takedown` and `slash`, the person's first key named nowhere in the room. The person's first key and the device both act and are in force. For a producer, `seat.name_for`
(model) and `seat::name_for(&concluded, &law, &spec, &key) -> Name<Key>` (crate) answer what to write for a key from the same reading: the key itself where it is a first key, is on no list or
was taken off its list; the first key of the list that gave it a person's place; a wait where a held row that adds it does not conclude; and "cannot say" where two persons' lists have it.

## 13. Which rows are read with a row's heads (CIRISKernel#242)

The model has one place: `seat.seats_at` (with `_with_first_records`, `_windows_beside` and `seats_at_heads`). The crate writes the question four times in `src/seat.rs`. Read on 2027-01-02 from the
source; "rule" marks a difference the text or a ruling states, "drift" a copy that differs from the model's one place with no rule behind it.

| Place | Rows of the heads' pasts | First records of a list read | Withdrawals | Acceptances that complete a seat | Answers of the changes read | Window rows (`window:held`, `window:landed`) | Void changes apart | Called by |
|---|---|---|---|---|---|---|---|---|
| model `seats_at` | union of the newest heads' pasts | every first record of a list read | every one in the row's past | yes (`completing`) | of any change in the heads' past | every one in the row's past | yes | every lone act, count and lift (`members_at`) |
| crate `members_at_all` | same, with the head-map alias | same | every one in the row's past | yes | same | every one in the row's past | yes | `members_at`, `members_at_how`, the counts |
| crate `removal_in_force` | the past of each head x names | no (the model's `removal_in_force` reads none either: rule) | those in x's past | yes | no (the model's reads none: rule) | **no: drift** (the model adds `_windows_beside`) | no | the end rule of a lone act |
| crate `rows_at_heads` | the heads' pasts | yes | every one among the rows given | yes | yes | **no: drift** | **no: drift** | `seats_in_scopes_with`, the machine seat (`machine_seated_keys`) |
| crate `Seats::tip_ids` | the tip's past, the head-map alias | no (the model's `_tip_rows` reads none: rule) | none (rule: a tip's line) | yes | only for a list's own change (rule, as the model) | **no: drift** (the model adds them) | no | the fold at tips (`tips_fold`) |

**What was done (CIRISKernel#242).** The three window-row drifts are mended: the crate has ONE function for which rows are read with a row's heads, `seat::read_with_heads` with `HeadsRule::{SEATS_AT, REMOVAL, TIP}` for the
classes that differ by rule (first records, withdrawals, answers), and the four places ask it (`members_at_all`, `rows_at_heads`, `removal_in_force`, `Seats::tip_ids`). The void-change drift of `rows_at_heads` cannot differ:
its callers (`machine_seated_keys`, `seats_in_scopes_with`) build no reading in which a change is void. No public answer was found to differ in a released version: in every world tried the window row reaches the answer
the same way, because the whole-set reading (`Seats::build` over every concluded row) closes the seat either way, and a tip's window row reaches only a duty seat, which the whole set has closed. The cases that pin the window rows
in a lone act's past are `check_duty_seat_device.py` `RAW`. `check_one_reading.py` and `tests/one_reading.rs` fail where other code collects the window rows or the acceptances at heads by hand.
