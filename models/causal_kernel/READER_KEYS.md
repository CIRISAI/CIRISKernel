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

## Counts (the Constitution's answer of 2027-01-02, CIRISConstitution#338 on CIRISKernel#232)

The question was by whose acknowledgements a COUNT reads a key's person. The answer, in its words: "By the ballot's own past, as released." "A counted row reads the key's place on the list in its own past" (CC 4.5.4); "A vote is read in the past of the row it is on. It counts unless that row has the eviction in its past, so an eviction never changes a count made without it" (CC 2.6.1.7). And the row's signer "has acknowledged the changes in the ballot's past ('Any row a member signs over the group acknowledges the counted changes in that row's past', CC 2.7.8), so the list is read there as a reader that kept the removal reads it". A reader's line stays that reader's own in a count too ("That voiding is the reader's own and binds nobody else", CC 2.7.8; "A reader's own acknowledged head closes older heads for that reader only", CC 2.7.9), so two nodes can differ on a count that such a ballot decides, as they differ on every row its signer signs. For a reader that kept nothing it is the first reading.

What is built (`seat.ballot_void`, `seat.rep_of`; the crate's `seat::ballot_void`, `Persons::of_row`, `Persons::vote`):

1. **A count reads each voice in its own row's past, with that row's own acknowledgement.** For each eviction of a self roster in a row's past, the changes void for any key that signed it (`reader_void` over that past) are void in that past, and all of those together. A past that holds no eviction voids nothing, so an eviction never changes a count made without it. With no reader stated this is the whole answer, and it is the answer of every reader that kept nothing of the list.
2. **For the reader asking, the reader's own line on top** (`reader_state`, the rows concluded again for the reader; the crate's `for_reader`). A count that stands for one reader and not for another is the rule of CC 2.7.9, as it is for every row.
3. **An election reads no reader** (CC 4.5.13, "One result on every node"): the election's count is asked inside `_alike`, so its ballots are read by (1) alone. A count of keys (a self roster's, a weighted record's) reads no person.
4. **One function.** The ballot's acknowledgement is asked in one place of the model (`rep_of`) and in the crate where a voice is read in the past of its row: `Persons::of_row` (a counted row), `Persons::vote` (a ballot, a decline, an objection), the lift's count, and the window's two readings. `check_one_reading.py` and `tests/one_reading.rs` name them.

The scene (`check_reader_keys.py`): p1's first device taken off by the two others (`evg`), and another key, pz, added alone by it at the early head (`az`), then pz votes.

- The voice's row has the removal and pz's addition in its past: pz is nobody's, for every reader.
- Its past has pz's addition and not the removal: pz is the person's; for a reader that kept the removal (it signed it) pz is nobody's. The two nodes differ, as the answer says.
- pz taken off by the two keys left (`ev2`), and a row after that: pz is nobody's for every reader, the reader whose own line is pz's addition too (its rows are concluded again, and the removal of pz is a change it cannot set aside).
- The same in an election (ballots) and in a window (an objection): by (1) alone.

"This half is the least settled by the text: on the rows alone pz's addition stands" (the Constitution's words on the first case), so the reading taken is the safer one. The way to one answer for every reader is the list's own: "A change whose count one key met there at once stands, and a key it added is evicted like any other" (CC 2.6.1.7).
