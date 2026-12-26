# Does this node take this row from a peer it refuses, and has this contact ended (rules page, draft 2)

Text: CIRISConstitution rc24 `a5c24aa1`, CC 3.4 "A node's refusal of a peer", CC 2.6.8 "A contact kept from a code",
CC 2.4.1.1 "Who may revoke a key", CC 5.4.6 "Who may be shown an address". Two reads over held rows. No clock, no arrival order.

## 1. Does node N take row r

Answer: **Taken**, **NotTaken(refusal row)** or **Waits(row)**. A row not taken is a statement about N, never a verdict on the
peer. A refusal changes no count.

**1.1 The refusals in force.** A `config:refused_peer` row about N, signed by N or by its live owner, naming one peer P, that is not
withdrawn. N and its live owner may each withdraw it. Refusals are no rivals: two that name P both stand until each is
withdrawn. A `refused_peers` set on a `config:admission` row in force is one refusal of each peer it names, and ends with that row.

**1.2 From the peer.** r is from P where its signer is P, a key of P's person, a node P's person owns, or a room key that is P's.
Who carried it is never read.
- A room key is P's where the host states a binding or an opened invitation that says so (a caller fact: room key, person). With
  no such fact it is not P's, and its rows are taken.
- A key is P's person's (a device) where it is seated on a self roster of P over every row held now (all removals and re-adds read), OR it
  was seated and no counting removal of it is in r's own causal past. P need only be AMONG the persons that seat it. A removal counts only
  where it is in r's past and no later seat of that key is also in that past, and it takes the key off the person of the roster it was
  removed from, and no other. A row that names neither the roster nor the seat is still theirs; a row that names the removal and leaves out
  the re-add is theirs; a row whose past holds the removal of a device never re-added is not. The same reading serves a room key's person and
  an owner's person.
- A node is P's where P owns it in r's own past, or over every row held. A node passed on to another person, by a binding that names the
  old one, or whose binding to P is ended by a held row, is no longer P's: a row that names the old binding is P's by its own past, one that
  names nothing is judged by the owner now. Where the node has two live owner-bindings it cosigned
  (read in r's past or over every row held), one of them naming P, it has no one owner: r **waits**, whatever bindings r itself names,
  and only where 1.3 would not take it. The exception: P's binding ended in r's past or in the held rows. If every one of those owners is a refused peer, r is from a refused peer and does not wait. A binding the node has not cosigned
  makes nothing wait. A row from two refused peers is not taken unless a line takes it from each (lines 3 and 4 read per peer).
- Where a node's owner is read for the row's own binding: an owner-binding row is read with its own statement.

**1.3 What is still taken from P.** r is taken where any line holds, whoever turns out to own the signer:
1. r is a row of a room both are in: N's person is seated there, and r's signer is seated at the head r names, the signer itself or
   a person it is a device of (read as in 1.2: seated if ANY person it is a device of is seated). Every such row, addressed or not (a room key grant to N is one). Where the head is not
   held the line cannot be read: the row **waits** for the head, and is never not taken while a line waits and none takes it.
2. r ends something N holds: a withdrawal, a revocation, an eviction, an erasure or a takedown of a held row. Addressed or not.
3. r is a key record or a roster row of P or of a node P owns. Addressed or not.
4. r is an owner-binding of P or of a node P owns, and is no request to N's person.
5. A row N HOLDS names r, whose signer N KNOWS (a row of several voices names by each: one known signer is enough), and r is no request to N's
   person. The set read is the rows HELD when it is asked, never a batch that is arriving (a row not taken is not held, so a refused peer cannot
   name its own rows in). A row by any other key brings in nothing of the peer's. N knows: a key of its own person (its live owner, the keys of the
   owner's person, the voices it states); a device of a live contact of that person (section 2); a key seated now, as a member or an agent, in a
   room its person is seated in, or a device of one so seated; a key in its trust set (a host fact: unset, nobody). The peer's own key is known
   where it shares such a room with N's person. No row is taken in to read this: `take` does not recurse.

Otherwise not taken. A **request** is one of two rows, read from the row alone, and no other:
- a `membership:proposal` that names N's person in `subject_key_ids` (in a private room, by that person's room key);
- an owner-binding whose `for_key_id` names N's person.

N's person is N, its live owner, or any key of that owner's person. In a private room it is also the voice of that person: the room keys on the voice's self roster, read from held rows. Which voice is the
person's is a binding, never a row, so the host states it (one voice per private room). A proposal into a private room whose named key no
held row places, with no voice stated for the room, or a key no held roster seats, **waits** (on `voice:<room>` or `voice_key:<key>`); it is
never read as no request. A proposal into a room whose founding row is not held **waits** for that row, since private or public cannot be told
without it, unless the named key is N's person's (a request) or is on another person's own self roster (no request). One that states no room waits on itself. A named key held rows show to be another person's, or another voice's, is no request. Lines 4 and 5 never take a request. An addressed grant, an
`mls:welcome` or a `deferral:request` is no request: outside a shared room it is taken where a held row names it. An addressed
`identity:occurrence` or its revocation is a roster row (line 3).

**1.4 Bytes.** Refused only where every row that commits to them is not taken.

**1.5 What rests on it.** N returns no room key to a sealed invitation that claims P (the same fact as 1.2). A yes to be shown an
address ends while N refuses its person.

**1.6 A refusal row that states no subject.** A `config:refused_peer` or `config:admission` row names the node it is about (on the wire, its `sub`). A row of
those two families that names none, **and that could be a refusal in force here (signed by the node or by a key of its live owner, as in 1.1)**, may be about this node,
and no reading can tell. It is never read as a refusal about another node. A row signed by anybody else is ignored whatever it leaves out. While one is held, the
answer for every row, whoever it is from, and for bytes, is **Waits(that row)** (the least id where several are held). That is an answer for now: the wait ends
when the row states its subject, or is erased. A row that states several subjects with this node among them is one of these too (on the wire there is exactly one, so which is meant cannot be told); several without this node are about others and ignored. A refusal that states one subject is never one of these. One about another node (a subject stated, and not this
node) stays ignored and never makes this node wait: its peer's rows are taken as if the row were not held. The row asked about is not held while it
arrives, so it never waits on itself.

While one is held, a sealed invitation's claim (1.5) answers **Waits(that row)** too, and so does a yes: neither is returned or read to stand while it may be refused.

**1.7 The flag of the arriving row.** A row arrives with the host's flag whether it concluded (a counted row that lacks further voices has not). The flag is the
host's own business wherever no refusal is read: with no refusal in force, or a row from nobody refused, the answer is **Taken** whatever the flag. For a row from
a refused peer the flag is read by line 2 only: an end (a withdrawal, an unseat, a revocation, an erasure, a takedown) that has not concluded ends nothing, so
line 2 does not take it. Lines 1, 3, 4 and 5 read the row's own fields and its past and never the flag, so a counted row that lacks voices is still taken where
one of them takes it (a row of a room both are in, a roster row of the peer, an owner-binding of the peer's node that is no request, a row a held row of a known
signer names). A row that is not held at all waits on itself.

## 2. Has the contact ended

A contact of person A with C is a live owner-binding by A addressed to C (`for_key_id`). Answer: **Live(bindings)**,
**Ended(end rows)** or **None**.

**2.1 An end** of binding b is a withdrawal of b, or its owner's `key:revocation` naming b in `refs.head`.
**2.2** An end ends b, and every binding of A to C that it has in its causal past.
**2.3** A binding with the end in its own past is a fresh contact.
**2.4** A binding concurrent with the end stands until it is ended itself.
**2.5** The contact is live while any such binding stands. No instant is read.
**2.6** A binding states two keys: the node's (it signs) and the owner's (the key of the owner that signed or cosigned, a device of A or A). It is voided
where either key's OWN revocation does not let it stand, by the one act rule (CC 2.4.1.1 "An end is a cut"; the rule seat.live_owner reads the owner's
statement key by since 0.9.1). Under a revocation that states a moment (`revoked_after`) the binding stands where the revocation has it in its past and its
own instant is before the moment, or where the reader held it before it held the revocation (the reader's own fact, `held_first`) and that instant is before the moment too; under a revocation with
no moment it never stands, held first or not. An instant alone holds nothing up. A rotation of the key is a further end of it, read as the key lane reads
it (the rotation must have the binding in its past, or the reader held the binding first: who renews a key has not left their contacts). A revocation of the key signed by another device ends nothing. The end rows are named among the end rows.
Where the node key's bounded revocation spares the binding, seat.live_owner (which reads the node key before any binding: any revocation of it, no owner)
does not agree with this reading; for the owner's statement key the two agree.

## 3. Settled with the Constitution (2026-12-22)

- A device is theirs by the row's own past. The wait of 1.2 is for two live cosigned bindings only. A contact request is not taken.
- The room line comes first and the request line bounds only the needed kinds. The wait of 1.2 never holds a row 1.3 takes.
- The two requests are the whole list.

- **Changed answers (third round).** Line 5 no longer asks whether the naming row would itself be taken. Of the cases: "a row only the peer's own
  row names" is not taken for a peer the node does not know and taken for one it shares a room with; "a row a third person's held row names" is not
  taken where that person is a stranger to the node (it was taken). Every other answer is unchanged.

- **Owners: the person's and a room key's (OWNERS.md; seat.owner_class).** N's own owner, the person's keys, who may sign and withdraw a refusal, and
  `prepare` are the GENERAL owner (the bindings whose owner is a person). A room key speaks in its room only: a binding of the node by a room key is
  read in its room class alone and is no owner of the node outside rooms (where a general binding was ever held, even a withdrawn one, a room binding
  never takes its place for a general question). A PEER's node (1.2) is the peer's where P is its general owner, OR where the one owner of any room
  class of the node is a room key the host's `room_keys` gives to P; a room binding the map gives to nobody changes nothing; two owners of one class,
  one of them P's, wait (as two general owners do). Changed answers: "a node owned by a voice" (the general owner withdrawn, a voice binds the node):
  was not taken, now waits on `voice:pg` (the voice is no owner outside its room, so its other room keys are not N's person's). Every other answer is
  unchanged; new cases: the node bound by its person and by a room key (one, two, three rooms; the person's binding arriving last; the person's binding
  withdrawn), the peer's node known by a room binding alone (the host gives the key to the peer, to nobody, to another person), two rooms, two voices of one
  class, a room key the peer's beside another person's general owner.
