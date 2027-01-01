# Who a key is in a room (rules page, draft 1)

Status: a draft for the Constitution's session and for Persist to read. Nothing here is modelled or built yet. It follows `KEY_KIND.md` 5b as
shipped in 0.18.0 and replaces its six limits. Every quotation that carries a CC number stands in that number at rc24 (the edition the kernel
pins) and at rc25. The rest is derived from those sentences and from the Constitution session's readings of 2026-12-31; its steward may
overturn it.

## 1. Why one page

0.18.0 reads "whose key is this" a lane at a time. In the crate 80 functions work it out for themselves, and the fix of 0.18.0 was found
incomplete seven times, each time in a lane or a wire shape that nobody had written down. So this page gives one reading, and section 7 gives
the one function that every lane calls.

## 2. The reading

**2a. Who signs.** A row r of a room is signed by key k. In that room, on that row, k is one of three, in this order:
1. **a machine, itself**, where a row in r's past has seated k in that room as a machine, whether or not that seat still stands;
2. **a person**, the one person whose list gives k a person's place, where r's past holds that list and no end of k on it;
3. **itself**, where no list names it.
A key that revoked itself in r's past, or that two persons' lists hold, speaks for nobody, as before. Rule 1 goes first: no person's list is read
for a key the room has seated as a machine.

**2b. At which row.** At the past of the row the key signs, and at no other row: "A vote is read in the past of the row it is on" (CC 2.6.1.7). The
seating is read exactly where the end of the key is read. A count that takes in votes on rows of their own reads each vote at the vote's own row.

**2c. A machine's seat** is an `agent` seat, or a seat that the key's own word, in the past of the row that gives it, makes a machine's place
(`KEY_KIND.md` 5a). A bare `node` seat types nobody.

## 3. What the key's signature gives

Of a key the room has seated as a machine (2a, rule 1):
- **Nothing under a person's name**: no voice, no answer, no act, no content, no taking back of a person's row, no acceptance of a person's seat and no
  resignation of one. An agent's key "is in no count and in no base of any count, whatever scope the count reads" (CC 4.5.4), and "an agent key or a
  node key speaks for itself and never for its owner" (CC 4.4.3.30).
- **What is its own**: its consent to its own seat, its own leaving, the acts its own seat and its own duty carry, its own statements, its own leaf.
  "Its own signature on that admission is its consent and no voice." (CC 4.5.4)
- **The person loses nothing.** They speak in that room under any other key of their list. With that one key they have no voice there until they add
  another; that cost is stated.

## 4. What a seat in its name is worth in a base

- **The machine's seat**: nothing, ever.
- **A member's seat in a person's place** that names the key counts as its person's, one member with the person's own seat ("the person is the fedID
  whose self roster the key belongs to", "a tally counts fedIDs", CC 4.5.13). Where no list names the key, the person is the key's own name. Either way
  the key casts no vote for that seat while it is a machine in that room.
- So **no seating and no end of a machine's seat moves a base**, and no end of one changes whose voice a set of signatures gives. This replaces
  0.18.0's reading of a key no list names (limit iv): there the seat left the base while the machine's seat stood and came back with a vote.
- With that, `KEY_KIND.md` 5k (an admission in scope `agent` is refused for a key that holds a person's seat) has no ground left: it was there because
  such an admission took a member out of every count. Proposed: 5k goes, and the admission seats the machine beside the person's seat. Question 2.

## 5. What gives and what ends a machine's seat

- **Given** by the room's count and the key's own consent. The consent is one act in two shapes, the key's signature on the admission or an
  acceptance on a row of its own, and no person's list is read for it in either shape.
- **Ended** by exactly three: the key's own leaving ("An agent's withdrawal of its own seat ends it, and with it the duty seats in its past", CC 4.5.4);
  its owner's withdrawal of what the key signed ("Rule 5 is the owner's erasure of what its agent recorded", "It is one owner's act and needs no
  count", CC 2.4.1.1), the owner read by the owner-binding in the target's own past and never by a device list; or the room's removal, by its
  count or by one moderator.
- **Not ended** by anything of a person's list or a person's seat. The person's own resignation ends the person's seats in that room, a member's seat in a
  person's place that names the machine's key included, and leaves the machine's seat.
- **The mirror**: the key's own leaving ends the key's own seat and nothing of its lister's. This is the first case of the release. In 0.18.0 an agent
  that resigns also unseats the person whose list names it, since a resignation names no target.

## 6. What the key is owed

- The room's key, as the holder of its machine's seat and by nothing else there: "on the roster for content, wraps and audience" (CC 4.5.4), "the signer
  is the member whose leaf it is" (CC 3.1.4). Whoever lists it.
- After that seat has ended, nothing new: "a removed member receives nothing new" (CC 4.4.3.16). Also where its lister holds a seat.
- Its lister is owed by their own seat, on their other keys. A machine's seat reads no person in, and "a node key never vouches" (CC 3.1.4).
- A further key of an agent is read by the agent's own list, as now: "an agent on two nodes holds two keys there" (CC 5.1).

## 7. One function, and the check that holds it

One function answers 2a: given the rows, the row signed, the key and the room, it returns the machine's key, the person, the key itself, or nobody. It is
public, since a host asks the same of content. Every lane calls it. A build check fails where code outside that function builds a person map or maps a
key to a person, with a short list of exceptions, each with its reason (a person's own list and its changes; who owns a key; a trust-root row: none of
them is a row of a room).

| Lane | Row it is read at today | Changes |
|---|---|---|
| A counted row's own signatures: admission, removal, conferral, recall, record | the row | limit iv only |
| The fold of two tips | the counted row | none |
| A lift, and a count's receipt | the row that counts | each objection at its own row |
| A moderator election: ballots, declines, window rows, leavers | the acceptance | each at its own row |
| A window's answers | the answer | none |
| A duty holder's lone act; a countersignature | the act | none |
| An affiliation's officers | not read | read |
| Leaving: a withdrawal of a seat or an acceptance, a resignation | not read | read: the key's own, by 5 |
| An acceptance or a reply to an invitation | not read | read: the key's own, by 5 |
| The taking back of a vote, an answer or a statement | not read | read: nobody else's row |
| A grant placed at the room | not read | read |
| The author of content at the room | the host asks | a kernel answer |
| The call group's leaves | the machine's seat is the key's own | nothing new after the seat's end |

## 8. The acceptance cases

The Constitution session's ten checks of 2026-12-31, each run over every world the generator makes (section 9) and not only on hand-written ones:
1. A key the room has seated as a machine adds no voice to any count of that room, at any row that has that seating in its past.
2. No seating and no end of a machine's seat moves the base of any count.
3. No end of a machine's seat changes which persons a set of signatures gives a voice.
4. A key that holds a machine's seat is owed the room's key by that seat, whoever lists it.
5. No key is owed the room's key but a key of a person seated in a person's place, or a key that holds a machine's seat.
6. A key whose machine's seat has ended is owed nothing new in that room.
7. The end of a machine's seat takes the room's key from that key and from no other.
8. A seat placed on a key without that key's consent changes nothing the key gives or is owed.
9. The consent to a machine's seat is read by no person's list.
10. No end of a person's seat ends a machine's seat.

Written by hand first, because each was met this release: the seated key resigns while its seat stands; it resigns after the room removed it, when it has
no stay of its own; it withdraws the offer, or its own acceptance; its lister resigns; its owner withdraws what it signed; a key on two lists accepts
a machine's seat on a row of its own; a vote signed before the seating, counted after it, in a lift and in an election. Every case of 0.18.0 stays.

## 9. The shapes an act can take

Part 2 of the way to scenes that are exhaustive over the wire. Each intent below has more than one shape. The generator takes every existing case, writes
it again in each shape of each intent in it, and asks for the same answers. The list is to be drawn from the pinned policy and family tables, and a row
family or member that no shape names is an error of the generator, so that nothing on the wire is left out in silence.

A first version (`check_shapes.py`) writes the scenes of three checks in the explicit shapes of an admission and of a leaving: 334 rewritten cases, no
difference on the model of 0.18.0. It showed why the scenes missed shapes: they are written in a short form that one helper (`seat.present`) expands into
one wire shape, so a joiner's consent by a signature on the admission alone was never exercised there. The generator takes that helper's place. Two acts
are two shapes of one act only where they do the same: a resignation ends every seat a key holds, a withdrawal of an offer ends that seat.

| Intent | Shapes |
|---|---|
| The joiner consents | a signature on the admission; an acceptance that names the offer; a standing acceptance the offer names; an acceptance of a proposal |
| A member leaves | a withdrawal of the offer; a withdrawal of their own acceptance; a resignation |
| The room removes | the room's count; one moderator alone |
| A member votes | a signature on the counted row; an answer on a row of its own; a ballot |
| A key says it is a machine's | its own `agent` or `node` record; an owner-binding it cosigned |
| The word is in the placing row's past | named by it; named by a row it names |
| A person acts | their first key; another device; their room key |
| Two rows meet | one in the other's past, either way; concurrent |

## 10. Questions for the Constitution's session

1. **2a, rule 3.** For a key no list names that the room seated as a machine and that also holds a member's seat, section 4 takes your reading: the seat
   stays in the base and the key never votes for it. Is that so also where the member's seat was given AFTER the machine's seat had ended? Proposed: yes, by
   "whether or not that seat still stands"; the person acts there under another key of a list they found.
2. **5k.** May the admission in scope `agent` of a key that holds a person's seat seat it, now that no base moves? Proposed: yes.
3. **A seating row whose past holds no first record of the key it seats.** Is the key's place read from the past of the row that asks, or from first records
   merely held? Proposed: from the past of the row that asks.
4. **A grant.** Which way does a grant lean where the granting row's past does not say whether the grantee is a person or a machine? Proposed: to the machine, which
   asks for an owner.
5. **Statements under both names.** A row the seated key signs with its lister as `iss`, and one under its own: 2a gives both to the key. Is the first refused at
   the door, or kept as the key's own? Proposed: kept, and nobody's under the person's name.
