# A direct link, and showing a node's address (rules page)

Status: the model and its check are built (`link.py`, `check_link.py`); the crate module is built (`crates/ciris-kernel/src/link.rs`, section 7). This is the lane "direct link" of the kernel's map of Edge's path (`EDGE_PATH.md` rows A24, A25, A30, F06, A60, B40, B41, F38).

A quotation is word for word from the Constitution's branch `rc26`, directory `constitution/`, with its CC number. Each was checked to be in the branch (`git grep -c` of the quotation, one or more hits). Only the bold and italic marks and the link marks of the source are left out between the words of a quotation; no word is.

## 1. Why one page

Edge and Persist each decide five things about a link today, partly from kernel readings: whether a link may go direct and show the peer a network address, whether a node answers for an identity key, which room a room key is in, whether a dialled node is the one a contact code names, and which rows a stranger needs to admit a node's route row. Each is a rule of the text over signed rows. This page gives each ONE function that everything else asks ("one function per question").

The module does not read a row itself. Where the kernel already answers a part, the host asks that function and states the answer as a fact of this page:

| A part of the question | The function that answers it |
|---|---|
| does a node refuse a person (the refusal read first) | `refused_peer::Reader::yes` (the `Yes` of `refused_peer`) |
| the owner of a node | `seat::live_owner` |
| the nodes of an owner | `seat::nodes_of` |
| a person's contact (a live owner-binding addressed to a key) | `contact_end::contact` |
| the route row in force for a node key | `route::in_force` |
| the room a key record states | `audience::key_room_of_records` (question 3: no new function) |

## 2. Question 1: may the link between this node and that peer go direct (A30, F06)

**D1. A direct link shows each end the other's address, and forms only where each end says yes.** The node's end answers for its own person; the link goes direct only where both ends answer yes, and until then it stays on its forwarder.
- "A direct link shows each end the other's network address. So it forms between two people only where each has said yes to the other, and until then the link stays on its forwarder." (CC 5.4.6)
- "Each end answers for its own person, so the yes is kept on that person's devices and is no row." (CC 5.4.6)

**D2. The yes is a fact the host states, given person to person.** It is no row: the kernel reads none. The host states which form it has on its devices: a contact's acceptance, an invitation to a room of two and its acceptance (both are `Person`: they stand until ended), or the act of allowing the members of a room by name (`Room`: it is given for that room).
- "A yes is a person's and is given to a person. It is the acceptance of a contact, or an invitation to a room of two and its acceptance. It is also the act of allowing the members of a room by name." (CC 5.4.6)

**D2a. A yes before its row arrives.** Derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it (#328). A device that knows of no yes shows no address, and nothing is lost by it: the link stays on its forwarder. It may take the yes from another device of the same person, and from nobody else. So two things count as the host's fact that a yes is given: the acceptance row held by this device (signed by a live key of its own person's list), or its own person's word from another device of that person (the same row, whoever carries it to this device). What the other person's node says is none. The device is bound to show none until it holds the row or has its own person's word another way, and free to show once it has either. The yes is local, so the kernel reads no row for it: the host states `None` (`YesGiven::No`) until one of the two holds, and the answer is then `NoYes`.

**D3. The end's answer.** A node shows its address only to a node of a person its own person has said yes to, and to the other nodes of its own person.
- "A node shows its address only to a node of a person its own person has said yes to, and to the other nodes of its own person." (CC 5.4.6)

**D4. Sharing a room is no yes.** A room both are in gives no ground, and a member who joins later is allowed by a new yes. (`copy::between` counts a shared room in its `Standing`; it answers another question, and this answer does not ask it.)
- "Joining a room says yes to nobody else, and a member who joins later is allowed by a new yes." (CC 5.4.6)

**D5. A yes given for a room ends with that member's seat, unless the two are contacts.** The host states whether the peer's seat in that room still stands (`seat` rule; `Read`), and the contact reading (`contact_end::contact`: a live contact means the two are contacts).
- "One given for a room ends when that member's seat ends, unless the two are contacts." (CC 5.4.6)

**D6. The refusal ends the yes, and is read first.** Where the node refuses the peer (`refused_peer`'s `Yes`: `Ended(row)`), the answer is no whatever the yes says, for a yes of any form. Where the refusal cannot be told yet (`Waits(row)`), the answer waits and is never yes. Lifting the refusal gives the yes back: "An address already shown is not taken back" concerns an address shown, not the answer now.
- "A yes also ends when its giver's node refuses the peer" (CC 5.4.6)
- "A refusal is lifted by its withdrawal and by nothing else, and the owner MAY withdraw a refusal its node signed." (CC 3.4)

**D7. A wait is not a no.** A seat, contact, own-person or refusal reading that waits on a row not yet held is a wait naming the row. A ground that holds is yes whatever another waits on (but never before the refusal is read).

**D8. The link goes direct** only where this node's end and the peer's end both answer yes (`link::may_go_direct`). The peer's end is the peer's node's answer, stated by the host; not stated is a wait.

**D9. The answer.** End: `Yes(ground)` with ground `OwnPerson`, `Person` (a yes to a person) or `Room` (for a room whose seat stands); `No(reason)` with `Refused(row)`, `NoYes` (no yes is given and the peer is another person's), `RoomEnded` (a yes for a room whose seat ended, the two not contacts); `Waits(rows)`. The text names no token for either (as built). Link: `Direct`, `Forwarder(reason)` (the end that said no), `Waits`.

Not decided here: an address already shown is not taken back (CC 5.4.6); the host does not take it back.

### 2.1 What the kernel does NOT decide and who does
That a yes was given and in which form (a fact on the person's devices). Whether the peer is of the node's own person (the host asks `seat::live_owner` and the persons reading and states `same_person`). Bringing a link direct, and keeping a link on its forwarder.

### 2.2 Findings: where the hosts differ from the text (reported, not built)
- Persist's `may_show_address` reads a yes from a live owner-binding addressed to the peer (`chosen_by_owner_read`) and from a route row addressed to the peer or placed at self (`show_read`). The text says the yes "is no row". Those two grounds are not built here. Hosts that keep them state a yes the person did not give on a device.
- Persist and Edge decide the answer at this end alone (`may_go_direct`); the text needs both ends.
- Persist does not read "a yes given for a room ends when that member's seat ends unless the two are contacts".
- `copy::between` counts `SharedRoom` and a two-way chat grant as standing; neither is a yes.

### 2.3 Points the text does not settle, as built
- Whether the refusal is read first for the node's own person's nodes. As built it is read first for every peer.
- Whether `Person` yeses given by an invitation to a room of two end with that room: as built they stand until refused (the text ends only "one given for a room").

## 3. Question 2: does this node answer for this identity key (A24)

**D9. The same key.** A node answers for its own key.

**D10. The owner answers for a node key.** A node is held by one person who answers for it; a node answers for an identity key where the key's person owns the node.
- "So every `node` key and every `agent` key is held by one person who answers for it" (CC 3.2)

**D11. Held as another person's.** Where the node's own held bindings read one live owner whose person is not the key's person, the node does not answer for the key (`No(HeldAsAnothers)`).

**D12. A node key is answered for by that node alone.** A key whose record says it is a node's is answered for by that node only: another claimer is a no.

**D13. Unknown.** Where no self-signed record of the key is held, or where the person's nodes are not known to the store, the answer is `CannotSay`: it concludes nothing. A read that lacks a row is `Waits` naming it, and never `No`. `CannotSay` and `Waits` are different answers: the first names no row.

Steps are read in this order (as built): the same key; the key's record; node key; the key's person; the person's nodes (yes if the node is among them); the node's live owner's person (no if it is another); otherwise `CannotSay` if no node of the person is known, else `No(NotAmongKnown)`.

### 3.1 Points the text does not settle, as built
- The text at `rc26` has no sentence that says "a node answers for an identity key". D10 is its nearest sentence; D9, D11, D12 and D13 are as built. Question for the Constitution: **"Does a node answer for an identity key only where the key is its own or the key's person owns the node?"**
- **"Is a key whose record says `node` answered for by that node alone?"**
- What the kernel does not decide: which key is the person of the key (`audience::PersonsOf`), and which keys are nodes (the key records' `identity_type`): the host states them.

## 4. Question 3: which room a room key is in (A25)

**D14. A room key's record names its room.** The answer is the room the key's record states: `audience::key_room_of_records` (no new function: a host asks placement's reading, and gets `Room(r)`, `Absent` (not a room key), `RecordNotHeld` (a wait for the record) or `TwoRooms`).
- "A room key's record is one that carries `room`, the id of its one room." (CC 2.4.1.1)
- "The record names the key's one room in `room`, and the key has standing in that room only." (CC 3.1.3.2)
- "A room key MUST NOT be used in a second room, and a member admitted again makes a fresh one." (CC 3.1.3.2)

No function of its own: hosts need the same four answers placement needs. The model's cases pin the reading (`link.room_of_key`, the same as `audience.key_room_of_records`) and the crate's test asks `audience::key_room_of_records` on the same scenes.

## 5. Question 4: a dialled node (A60, B40, B41)

**D15. The anchor.** A contact code names a node by its key's thumbprint; that is the anchor, and nothing is believed before the dialled node's own rows check against it.
- "The code's `node_kid` is the anchor that section requires." (CC 2.6.8)

**D16. Before the seal, two rows cross and nothing else.** The key record is kept only where it is the code's node's own; the route row only where that key signed it, and it is the node's own bind.
- "Nothing but the node's own key record and route row crosses before the seal." (CC 2.6.8)
- "It keeps the key record it receives only where that record's thumbprint equals the code's `node_kid`, and the route row only where that key signed it." (CC 2.6.8)
- "The dialler checks that the signer and subject of each row equal the dialled key before it stores anything" (CC 5.3.3.10)

**D17. The three refusals before the seal, by name.** `code_node_key_mismatch`: the key record is not the dialled node's own (or the plain hello is not the code's node's). `code_route_signer_mismatch`: the route row is not that node's own binding. `code_route_carries_no_transit_key`: the route row carries no transit key. The first failing check in that order is the answer. A row that is held and fails is refused at once, whatever another row is.
- "Before the seal: `code_node_key_mismatch`, where the key record is not the dialled node's own; `code_route_signer_mismatch`, where the route row is not that node's own binding; and `code_route_carries_no_transit_key`." (CC 2.6.8)
- "Each check that fails is refused by name, and nothing is stored." (CC 2.6.8)

**D18. A wait never refuses.** Where the key record or the route row is not yet held, and what is held checks, the answer is a wait naming the row. A hint that fails is a failed dial, never a refusal.
- "A hint that fails is a failed dial and never a refusal of the code." (CC 2.6.8)

**D19. What the link is keyed to.** A code dial that proceeds keys the link to the code's node and to no other.
- "The code's `node_kid` is the anchor that section requires." (CC 2.6.8)

**D20. After the seal, for a user code: the owner's rows.** The owner's key record must be the code's identity's own, and every owner-binding voice must bind the code's node to that identity, with at least one voice by the identity itself ("the binding is of the peer's node key and by the person whose key record comes with it"). A node code has no owner step.
- "After the seal: `code_owner_mismatch`, where the owner's key record is not the code's identity's own; and `code_owner_binding_not_for_node`, where no owner-binding of that identity binds the code's node." (CC 2.6.8)
- "The owner's rows cross sealed, inside the contact request and the acceptance" (CC 2.6.8)
- "A host never registers a peer's key from a code alone: the peer's own signed key record has to arrive." (CC 2.6.8)
The owner rows that arrive with the key record not yet held are a wait; an owner-binding list that arrived empty names no binding of the node, and is refused `code_owner_binding_not_for_node` (as built).

**D21. How many rows a stranger may hand in.** The text gives no number. It says a node "MAY hold any other row a stranger offers" and "MAY evict it at any time"; and that a hold for a link still keying "refuses on overflow by name and never trims". So the bound is the host's resource limit (Persist's stranger bucket; the kernel states none), and what a full bucket does (put back, no refusal of the peer) is the host's. The kernel answers for the rows that ARE handed in.
- "It holds such a row for its own convenience and MAY evict it at any time, within the limit of" (CC 5.2)
- "a bounded hold that refuses on overflow by name and never trims" (CC 5.3.3.10)

### 5.1 Points the text does not settle, as built
- A plain hello that does not match the code's node: the text names no token. As built it is `code_node_key_mismatch`. Question: **"Which token does a dialled node's plain hello that is not the code's node's carry?"**
- The overflow of the bounded hold is refused "by name" and the name is in no row of `refusal_tokens.tsv`. Question: **"What is the name of the refusal that a full pre-seal hold gives?"**
- Which of a user code's up to four nodes a hello is matched against: as built, the node the hello names; the kernel asks for one code node at a time.

## 6. Question 5: which rows, in which order, a stranger needs to admit a node's route row (F38)

**D22. What a stranger needs.** The route row in force, every row it names (transitively), and the key record of every key that signed any of them, less what the receiver already holds. A receiver cannot check a row without the signer's public record.
- "A stranger cannot check a row's hybrid signature without the signer's public record" (CC 5.3.3.10)
- "A row whose attester the receiver can never verify is withheld, not served to be refused." (CC 5.4.6)
- "A room key's self-signed `key:record` row travels with the room's rows, and the row that seats the key names it under `refs.also.cites`." (CC 3.1.3.2)

**D23. The order.** Every row after the rows it names and after the records of its signers; the route row last; where several are free, the lower row id first (the kernel has no clock, so no asserted date breaks a tie). A set that cannot be ordered (the rows name one another in a cycle) is `Cyclic`, final.

**D24. What the receiver holds is dropped and not followed.** The host states the set.

**D25. A row the node does not hold is a lack, never dropped silently.** The set is returned with what was gathered, and the rows lacking; a set with lacks is not whole and the host waits. A key with no held record is a lack of that key's record.

**D26. The bound.** The text gives no number for the rows of a hello. The count is the host's resource limit (Persist: 32, its own constant); over it, the host refuses the whole set and truncates none. The kernel returns the whole set and its count.

Which route row is in force is `route::in_force`'s answer, stated as the `route` id. The module does not decide it.

## 7. The crate

`link.rs` (no_std + alloc, no dependencies). One function for each question:

| Question | Function |
|---|---|
| 1. may this end show the address / may the link go direct | `link::may_show_address`, `link::may_go_direct` |
| 2. does this node answer for this key | `link::answers_for` |
| 3. which room a room key is in | `audience::key_room_of_records` (unchanged) |
| 4a. does a code dial proceed before the seal, and to what is the link keyed | `link::dial_before_seal` |
| 4b. are the owner's rows admitted for the dialled node | `link::owner_rows` |
| 4c. does a code need the owner step | `link::owner_step` |
| 5. the rows a stranger needs | `link::admission_set` |

Refusal tokens served (`as_str` is the text's token, `refusal_tokens.tsv` at `rc26`): `code_node_key_mismatch`, `code_route_signer_mismatch`, `code_route_carries_no_transit_key`, `code_owner_mismatch`, `code_owner_binding_not_for_node`. The reasons of a no of question 1 and 2 have no token in the text; their `as_str` is the crate's own plain name.

## 8. What the host states
Question 1: the yes given by the node's person to the peer's (none, a person's, or for a room), whether the peer is of the node's own person, the refusal reading (`refused_peer`'s `Yes`), the seat reading of the room, the contact reading (`contact_end::Contact`), the peer's end's answer. Question 2: the key's record, its person, the person's nodes, the node's live owner's person. Question 4: the code's node key (and identity key); for each row that crossed: the key it states, its signer, its subject, whether it carries a transit key; the fact that the plain hello's bytes match the code's node. Question 5: the route row in force, the held rows with what each names and who signed it, the key records each key has, the set the receiver holds.

## 9. What the kernel does not decide
Arrival, dialling, closing a link and what a host does with a wait. Whether a signature verifies (the door). The host's stranger bucket and the size of a hello. Which key is a person's, and which is a node's.

## 10. Questions for the Constitution, as listed

Answered as built, 2027-01-02 (CIRISConstitution#338; derived from the text of `v1.0-rc26`, the steward may overturn any, #328): all 7 questions below (L1 to L7). No code changed for them.
1. **"Does a node answer for an identity key only where the key is its own or the key's person owns the node?"**
2. **"Is a key whose record says `node` answered for by that node alone?"**
3. **"Is the refusal of a peer read first for the node's own person's nodes?"**
4. **"Does a host that reads a yes from an owner-binding addressed to the peer, or from a route row, read what the text says, when the text says the yes is no row?"**
5. **"Which token does a dialled node's plain hello that is not the code's node's carry?"**
6. **"What is the name of the refusal that a full pre-seal hold gives?"**
7. **"How many rows may a stranger hand in before the seal?"**
