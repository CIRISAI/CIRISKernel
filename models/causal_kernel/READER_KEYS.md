# Which keys are a person's, read for a reader

Text: CIRISConstitution `v1.0-rc26`, CC 3.3.6.4 (the paragraph below, quoted whole), CC 2.7.8, CC 2.7.9. Model: `seat.reading_as`, `seat.person_keys(S, person, place, reader)`, `audience.persons_over(S, reader)`, checked by
`check_reader_keys.py`. Crate: `seat::person_keys_for`, `seat::Persons::over_read`. Issue CIRISKernel#232 (the kernel's part of CIRISPersist#1427).

## The paragraph (CC 3.3.6.4)

"An acknowledgement keeps the row acknowledged and each change in its past ([CC 2.7.8](part_2_the_grammar.md#2.7.8)). A change of a self roster or of a voice's key roster is **beside** a change the reader has kept where every head it names is in that change's past and it is not in that past itself. A change beside a kept change that is in force is a **sibling**. A change is in force where its count is met or a landing of it stands. A kept proposal that is open, refused or withdrawn makes no sibling, whoever acknowledged it. A sibling is void for that reader, and never lands a change by a count over that head ([CC 2.7.8](part_2_the_grammar.md#2.7.8)). A change that names a void change as a head is void with it. Three cases are no sibling. One is a change whose count two or more keys met, where the kept change names the same head. Another is a change that a later change has in its past, together with the kept change, where the later change's count is met without it. That count is read without the change, without every other change beside the kept change that the first case does not cover, and without what is built on any of them. The later change needs a head that this leaves. The third is a change the reader has kept. A node acknowledges a change of a key roster once it is in force for that node. So a producer MUST name in `refs.further_heads` each change in force that it holds and that its head does not have in its past. An eviction leaves two kinds of change unnamed there, and every change built on one. The first is a change that the key it removes landed alone by the lone path. The second is a sibling that is void for the signer of the eviction. Named there, such a change is seen by the eviction and outlasts it. A change whose own past holds a later change, built on the head it names, is void for every reader where that later change is in force there by its count. A merge names every tip the reader has acknowledged. A reader that has acknowledged nothing reads such a row as one tip among several, and its roster is the fold of the tips ([CC 2.7.8](part_2_the_grammar.md#2.7.8)). In a room siblings wait as tips. So a stolen genesis key that names the genesis head moves no reader that has acknowledged a later bind; a reader with no acknowledgement of its own is the residual of [CC 2.7.9](part_2_the_grammar.md#2.7.9)."

(The paragraph goes on with the reference kernel's model; the sentences above are the rule.)

## The rule, and what broke it

"A node acknowledges a change of a key roster once it is in force for that node", and a change that names an earlier head "moves no reader that has acknowledged a later bind". So which keys are a person's is read FOR A READER: by the list changes that reader has acknowledged.

Before this page the readings of a list took a reader's line where a host gave one, and `seat.person_keys`, and the persons `audience` reads, took no reader at all: every reader got the list as the rows alone give it, a change at an early head included. So a first device taken off a list could still add another device alone, by naming an early head, and every reader counted the new key as the person's. That is the rule of the sentence above, broken: for a reader that has acknowledged a later bind, that change is a sibling and void.

## What is built

1. **`person_keys(S, person, place, reader)`** is the keys of the person as the reader's acknowledgements read the list. `reader` is the key of the reader: its own signed rows acknowledge the changes in their past (the reader's line, `reader_void`). A change void for that reader by its line adds no key and removes none.
2. **With no reader (the default)** the answer is the answer of today, exactly: the lists as the rows alone give them, and every stored answer reads as it did. It is neither stricter nor looser than before: a host that states no reader gets what it got. (A reader is a narrowing, for that reader alone: it never adds a key that no reader's reading would give.)
3. **The same one reading** serves every place that maps a key to a person for a reader's own surface. The places that take a reader: `seat.person_keys`, `audience.persons_over` (its voice and its keys), the crate's `seat::person_keys_for` and `Persons::over_read`. Every other caller of these states no reader and is listed with its reason in `check_one_reading.py` (`READER_UNSTATED`) and `tests/one_reading.rs`, so a second reading cannot be written beside it.
4. **What a host states:** the reader's key (`Option<&Key>`), as `Seats::new` and `Seats::for_reader` already take it as `own`. Nothing to compile changes: `person_keys` is the call with no reader.

## Cases (`check_reader_keys.py`, each read in every order of its rows)

- A list whose devices were all added at the first record: with a reader or without, the same keys.
- The line to a first device's removal, nothing else held: every reader reads it alike.
- The removed first device names an early head and adds another alone: with no reader, today's answer lists the new key; a reader that signed the removal does not get it; a reader that acknowledged nothing reads it as today; the reader whose own row is the early-head change reads its own line.
- A set that never held the removal: every reader reads the answer of today.
- A later change that names all of today's heads, carried by two keys, brings the list to one head: every reader reads it alike.

## Asked (for the Constitution; nothing is built for counts)

By whose acknowledgements does a COUNT of a room read a key's person? It is one answer for every reader of the room, and the text does not say (CIRISPersist#1427). Two readers of one room count differently in the smallest case: a list S is founded by `p1`, which adds `p1b` (change `a1b`) and `p1c` (change `a1c`), and the two devices remove `p1` (`evg`, carried by `p1b` and `p1c`); `p1`, off the list, adds `pz` alone at the founding head (`az`). A room counts a vote of `pz`: by the reading of the reader that signed `evg`, `pz` is no key of the person and the vote is nobody's; by the reading of a reader that never held `evg`, `pz` is the person's and the person has a second voice (or the one voice, counted once). "Whose acknowledgements read a key's person in a count of a room, the reader's, the room's, or the count's own signer's?"
