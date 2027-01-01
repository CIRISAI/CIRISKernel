# Who a key is in a room (rules page, draft 3)

Status: not modelled or built yet. It follows `KEY_KIND.md` 5b as shipped in 0.18.0 and replaces its seven limits. The rule is the Constitution
session's public ruling of 2026-12-31 (UTC), CIRISConstitution#335, the comment "Two things that follow from the rule above". It is derived from the
text, and its steward may overturn it. A quotation with a CC number stands in that number at rc24 (the edition the kernel pins) and at rc25, or at rc25 alone where that is said.
It takes in the session's answers to drafts 1 and 2; section 10 lists them, and what is still asked.

## 1. Why one page

0.18.0 reads "whose key is this" a lane at a time. In the crate 80 functions work it out for themselves. The fix of 0.18.0 was found incomplete eight
times, each time in a lane or a wire shape that nobody had written down; the eighth, a receipt, was wrong in the crate alone. So this page gives one
reading, and section 7 the one function that every lane calls.

## 2. The reading

**2a. Who signs.** Row r of a room is signed by key k and names an author (`iss`). In that room, on that row, in this order:
1. **Nobody**, where k ended itself in r's past (as now), or where r names an author that is not who rules 2 to 4 give. Such a row is kept and never
   refused, and it is nobody's: not the named person's, and not the key's own.
2. **The machine, itself**, where a row in r's past has seated in that room, as a machine, k or the agent whose own set names k. Whether or not that
   seat, or k's place in the set, still stands. No person's list is read for such a key. (AS BUILT in this release: k itself. The agent's own set, the keys an
   owner adds to it, comes with the reading of an agent with several keys; until then such a key reads by the person's list, limit vii of 0.18.0.)
3. **The person** whose list gives k a person's place, where no end of k on that list is in r's past. A key two persons' lists hold is nobody's (as now).
4. **Itself**, where no list names it.

**2b. At which row.** At the past of the row the key signs, and at no other: "A vote is read in the past of the row it is on" (CC 2.6.1.7). The seating
is read where the key's end is read. A count that takes votes from rows of their own reads each at its own row. The agent's own set is read from the same
rows as the person's list would be on that row (in a count, the row's own past), so that neither is read further than the other. The cost is the one an
eviction has: a row that names only what it answers may have a past that stops before the seating, or before the owner's add of a further key, and there
the person's list is read.

**2d. A private room.** A room key is read as its voice, and the voice as its person, by the same rules; no machine's seat is read through a voice. An agent has
no set there: "an agent's voice is one room key", and a second room key of it "is a second voice" (CC 3.1.3.2). From a voice to its person takes the
binding: "A tally of persons there is missing at a node until that node holds the bindings" (CC 4.5.13). Where it is not held the function says that the
person is not known yet, and never "itself".

**2c. A seat is a name's.** A seat's kind is read at the row that gives it, from the first records of the seated name's first key that this row's own past
holds, all of them together: a machine's seat where every one of them says so. A later record of the key gives no seat and changes none.
- **The silent row**: where that past holds no first record of the key, the first records of it that the reader HOLDS decide, every one of them saying so
  (CC 2.6.1.8: a statement whose signer's key record is not held waits, so no reader counts such a seat without one). A founding record is the seating
  row of each key that signs it, so the same is asked there. Nothing another later row names is read.
- Two rows that give one key a seat are two seats, each read at its own row.
- **The scope `agent` is this reading, and nobody states it.** From this release the kernel takes the scope of a seating row, and of a removal, from the row
  itself. Until then a host states it, and a host's word alone could silence a person whose records are clean.
- A seat placed without its key's consent changes nothing the key gives or is owed; over an infrastructure community a node's seat asks no consent, and it
  changes nothing either.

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
  signed" (CC 4.5.13, rc25), and no machine's seat. A machine's ends its own seat and nobody else's. (A counted removal goes the other way: it ends the seat of the
  key it names, and "the person's other seated key keeps its seat", rc25.) The kernel's row does not carry the field today and takes the seats from the signer. That is why an agent that
  leaves also unseats the person whose list names it: the first case of the release.

## 6. What the key is owed

- The room's keys as the holder of its machine's seat, as itself, while it stands ("on the roster for content, wraps and audience", CC 4.5.4), whoever lists
  it, and nothing else there. After it has ended nothing new, also where the key itself holds a member's seat ("a removed member receives nothing new",
  CC 4.4.3.16). A seat that stands again is owed again.
- No person is owed anything by a machine's seat. A further key of an agent is read by the agent's own set, as now.

## 7. One function, and the check that holds it

One public function answers 2a: given the rows, the row signed, the key, the named author and the room, it returns the machine, the person, the key itself or
nobody. Every lane calls it. A build check fails where other code builds a person map or maps a key to a person, with a short list of exceptions, each
with its reason (a person's own list and its changes; who owns a key; a trust-root row: none is a row of a room).

| Lane | What changes |
|---|---|
| A counted row's own signatures; the merge; a window's answers; a lone act and its receipt; a countersignature | nothing but section 4 |
| A lift, a count's receipt, an election's ballots, declines and leavers | each read at its own row, not at the row that counts it |
| A family, where a member's seat does what `moderate` does in a community (CC 4.5.13); the proposal of a lone admission | read at every one of those places |
| A window's opener, held row and landing | the same reading at each |
| Leaving, an acceptance, a reply to an invitation, the taking back of a row, a grant placed at the room, an affiliation's officers | read; today they are not |
| The author of content | a kernel answer by rule 2 alone: "An eviction ends authority and not authorship" (CC 2.6.1.7), so a removed device's content stays its person's |
| The call group's leaves | nothing new after the seat's end |

## 8. The acceptance cases

The eleven checks of CIRISConstitution#335, each over every world the generator makes and not only on hand-written ones. In short: a seated key, and a further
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
names is an error, so that nothing on the wire is left out in silence. `check_shapes.py` is a first version: 334 rewritten cases, no difference on 0.18.0.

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

Nothing is still asked.
