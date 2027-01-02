# One list per reading (rules page)

Status: the text of the rule and the cases written BEFORE the code (CIRISKernel#230, step 1 of the roadmap). The rule is the Constitution session's
reading of 2026-12-30 on the text of CC 2.4.1.1 and CC 3.1.3.2, checked here against the text at rc26. It is derived from the text, and its steward may overturn it.

## 1. Why one page

Today the model reads every list a key begins together, whichever place is read: `rosters_of`, `rosters_by_key`, `person_keys` and the person map
of a count look at the self's list and at a voice's list as one set. A key that begins a self and a voice, or voices in two rooms, is then one
person in every place. The text says otherwise, and three points follow from it.

## 2. The three points

**Point 1. Each record stands in its own place.** A first record that carries `room` gives the key a place in that room and nowhere else. A first record
with no `room` gives it a place outside every private room and never inside one. Neither ends, revives or changes the key in the other place.
- "The founding records of a voice are read the same way within their one room, and apart from a self's." (CC 2.4.1.1, *Which record begins a self*)
- "The record names the key's one room in `room`, and the key has standing in that room only." (CC 3.1.3.2, *A private room seats voices*)
- "Only the key's own revocation ends its liveness" (CC 2.4.1.1, *Who may revoke a key*). So no record ends a key in another place; a key's own revocation ends it in all.

**Point 2. Which roster a name means is read from where the row is PLACED, never from the name.** In a private room the voice's roster placed in that
room; everywhere else the identity's own. One name can be a self's and a voice's: they are two parties (the same sentence of CC 2.4.1.1: "apart from a self's").

**Point 3. Who is given a room's key is ONE answer per room.** In a private room: the live room keys of the seated voices, read from the rosters
placed in that room. Elsewhere: the live keys of the seated identities' own rosters, less each node whose owner's allow list does not name the room, and
at `self` also the live keys of the agents the person owns on the owner's nodes that serve `self`. (The Constitution session's wording. The text for the
pieces: CC 3.1.3.2 above; "A room key MUST NOT be used in a second room, and a member admitted again makes a fresh one"; CC 3.2 for the owner's allow list.)

## 3. Places

A **place** is one of: a private room (its id), or *outside* (every ordinary room, a family, and every reading that is in no room). A list's place is
its founding record's `room`, and *outside* where it has none. A reading that is given no place reads as before this page (every list together): that is
the reading of every caller and every scene that existed before, and it is never what a count over a room reads.

## 4. The two worlds

World A: key k1 begins a self (`S`, no `room`, a device k2 added) and a voice in room C (`vC`, room C, a device c1 added).
World B: key k1 begins voices in rooms C and D (`vC` with c1, `vD` with d1) and no record without `room`.

Each is read in C, in D, in an ordinary room and outside every room (the last two are one place, *outside*). The answers written from the text, with
`rep(key)` the person a key speaks for and `keys(k1)` the live keys of the person k1:

| World | Place | rep(k1) | rep(k2) | rep(c1) | rep(d1) | keys(k1) |
|---|---|---|---|---|---|---|
| A | C | k1 | none | k1 | none | k1, c1 |
| A | D | none | none | none | none | (none) |
| A | outside | k1 | k1 | none | none | k1, k2 |
| B | C | k1 | | k1 | none | k1, c1 |
| B | D | k1 | | none | k1 | k1, d1 |
| B | outside | none (asked, section 6) | | none | none | (none) |

"none" for a key that has a record in another place: "the key has standing in that room only", and a key with no record in the place read and one
elsewhere is no person there (as a voice's device is no person of the self: check_key_person.py). In A at D, k1 has a record in C and a self outside, and
none in D: none.

## 5. Asked

A key whose records are all in OTHER places than the one read (a key of world B read outside every room, or read in a room it has no record in; k1 of
world A read in D): is it its own key (as a key with no list at all is), or nobody's? The text says "the key has standing in that room only" and says
nothing of such a key elsewhere. The reading built picks nothing: nobody's (`rep` none, no keys of its own).
Answered (the Constitution's session, 2027-01-02, CIRISConstitution#338; derived, its steward may overturn it): nobody's. "A room key read where it has no record: nobody's. As built: 'the key has standing in that room only' (CC 3.1.3.2). A key with no list is its own because nothing says otherwise of it; of a room key the text does."

## 6. What this page leaves as it was

A reading with no place, every scene that asks none, and a count over a room that no voice's roster is placed in.

## 7. What today's model answers (before the build)

`check_one_list.py` run against the model as it was before this page: 16 of the 24 readings differ from the text (no place is read, so every list of
a key counts in every place).
- A in C: k2 is read as k1's (the self's device speaks in the room); keys(k1) has k2.
- A in D: k1, k2 and c1 all read as k1; keys(k1) has all three.
- A outside: c1 is read as k1 (the voice's device speaks outside the room); keys(k1) has c1.
- B in C: d1 read as k1; keys(k1) has d1. B in D: the same with c1.
- B outside: k1, c1 and d1 all read as k1; keys(k1) has all three.

## 8. As built in the model

Place is read only where the room has a voice placed in it (`seat.voiced_room`: a private room and a voice's founding record carrying `room` = the room). A
private room none of whose voices is placed (the worlds of `check_key_in_room.py` seat identity keys in a private room) is read with every list together,
as it always was: reading it by place made 424 readings of that check answer differently, each for the same reason (a device key of a self's list, which
objects or signs in the room, is then nobody's). Asked, second question: in a private room with NO voice placed in it, is a self's device key a voice of
its person (as every earlier case says), or nobody's (as point 1 reads it once a voice is placed)? The reading built picks nothing: as before.
Answered (the same): as built, a device key of a person's own list is a voice of its person there. "I have no sentence for it. I take it from the standing rule that rows written since the mesh went live stand as they ran." A sentence on which rooms the door of CC 3.1.3.2 is for is owed to the text; nothing for the kernel to build.

- `seat.in_place(place)` (a context), `seat.ANY` (no place: every list, as before), `seat.list_place(g)` (a list's place from its founding record's `room`),
  and `seat.PLACE`, the place being read. `rosters_of`, `machine_placed`, `founded_self` and `lists_naming` read the lists of that place alone.
- `seat.person_of(S, rid, k, place=ANY)` and `seat.person_keys(S, person, place=ANY)`: the new argument. With none given they read as they did.
- `seat.elsewhere(P, k)`: a key whose lists and first records are all in other places has no standing in the place read: `rep_of` gives nobody (ONE_LIST.md 5).
- `seat.count_place(P, obj)` and `seat.count_persons`: a count over a private room reads the voices' rosters placed in that room; every other count reads outside.
- `seat.room_key_recipients(S, room, allows=None, agents_on=None)`: the third point, one answer per room, from `person_keys` in the room's place, `nodes_of`
  and the host's two facts (`allows`, `agents_on`, the owner's rows that the seat model does not hold).
- Planted breaks (each changes an answer of `check_one_list.py`): `place_unread`, `elsewhere_unread` (point 1); `count_place_unread` (point 2);
  `recipients_by_parts`, `recipients_nodes_unfiltered`, `recipients_agents_everywhere` (point 3).

Callers that should pass a place, and do not yet (each reads every list together, as before): `mls.py` (`person_keys(S, m)` for a leaf's member, and the
`vouch_unread` reading: the room's place), `audience.persons_over` (`person_keys(S, p)` and `rep_of(P, k)`: the place of the row's room), and
`check_roster_change.entitled_problems` (`person_keys(S, "g1")`: outside). None is changed in this step: each is a change of answer to make by itself.

## 9. As built in the crate (step e)

One function answers each question, and everything that read a person's keys asks it (`tests/one_reading.rs` keeps the guard; the scene file is `one_list.json`, written
by `tools/kernel_fixtures.py` from `check_one_list.py`, replayed by `tests/one_list.rs`).

- `seat::Place<I>`: `Any` (no place: every list of a key together, as before), `Outside`, `Room(id)`. A list's place is read from its founding record by one function
  (`list_place`): a voice's founding record that names a `room` (`SeatRow::room`) gives `Room`; a self's, and a voice's that names none, gives `Outside`.
- `seat::count_place(law, rows, obj)` is the place a count over `obj` reads: `Room(obj)` where `obj` is a private room that has a voice placed in it (`seat.voiced_room`),
  else `Outside`. `seat::room_place(c, law, room)` is the same over a concluded set, for a caller that answers for a room.
- The roster read (`rosters_read`, and with it the keys of no person, the machines and the founders) takes the place; the memo of a reading keeps the place beside the rows.
  A key whose lists and first records are all in other places has no standing in the place read (`PersonsCore::elsewhere`, `seat.elsewhere`): its voice is nobody's.
- `seat::person_keys(c, law, spec, person, place)` and `seat::person_at(c, at, law, spec, k, place)`: the one reading of a person's keys and of a key's person, in a place.
  A count over a room that has voices placed in it reads the voices' lists placed there (the seat rule's count of a self roster change and the lift's count).
- `mls::members_for_commit` and the withdrawn-vouch read of `committer_duty` ask `person_keys` in the room's place (`room_place`): a leaf is a device of a member when the member's
  list PLACED IN THAT ROOM holds it. The model's `mls.py` asks the same (`seat.count_place`).
- `seat::room_key_recipients(c, law, spec, room, allows, agents_on)`: the one answer for who is given a room's key (point 3), from `person_keys` in the room's place,
  `live_roster`, `nodes_of` and the host's two facts. It reads the persons of the room itself, so `tests/one_reading.rs` lists it (`Persons::over_placed(` is now one of the
  hand readings the guard looks for, and `person_keys` and `room_key_recipients` are the two that use it).

What a host has to change: pass a place to `person_keys` and to `person_at` (`Place::Any` reads as before); have `SeatRow::room` give the `room` a voice's founding record names;
pass `allows` and `agents_on` to `room_key_recipients` from the owner's own rows. Callers that still pass `Place::Any` (every list together, as before): the refused-peer readers, the
vote read of a person's keys, `person_keys_ever`'s neighbours, `agent_consent`, and the audience's reader of persons (all named in section 8 for the model).

A caller that HAS a room passes that room's place (`count_place` / `room_place`): each record stands in its own place, and a roster is read from where the row is placed, one answer per
room. So the duty seat's readings (`persons_of_seats`, the seat build's membership test and tips fold, a lone act against the duty's base, `removal_in_force`) read in the room's place. A
private room none of whose voices is placed in it reads outside, and `Place::Any` and `Place::Outside` read the same there. They differ in a room that has a voice placed in it: a key that
a list placed in ANOTHER room names has no standing in that room's place (ONE_LIST.md 5: "its voice is nobody's"), where `Any` reads it as that list's person. No case of the crate's scenes
differs by this (every scene of the suite reads alike in both); the difference at the level of a duty seat has no case yet, and the one-list cases above (`one_list.json`) are what shows it for
`person_at`. `name_for` asks before any room: a producer writes a key's name before a seat in a room is given, so it is listed with that reason, and `tests/one_reading.rs`
(`PLACE_ANY`) lists every reading in no place with its reason.

What a stored row reads differently (nothing fails to parse: no row gains a required field): a key removed from one list that begins another list in ANOTHER place is no longer
live through that other list when it is read in the place of the first (a self's device read in a private room that has a voice placed in it; a voice's device read outside
every room); a key that begins a self and a voice is a person in each place it is read in, and nobody's in a place it has no record in.

An existing case that reads differently, as the rule says it must: `tests/fixtures/private_room.json` (0.12.1, kept by hand, not written by the model) has voices whose founding records name a room `group` that
no row of the scene founds, and seats them in the room under test. Read by place they have no standing there (point 1), so the room's additions did not conclude. `tests/private_room.rs` now places
those voices in the room it counts (the fixture's expected answers are unchanged). A stored voice seated in a private room other than the one its founding record names reads so: nobody's there.

## 10. The rule for a key elsewhere, outside a count; and who asks `room_key_recipients`

`seat.rep_of` has a rule for a key that two persons' lists name and that the room has seated as a machine: with a place being read and the key elsewhere, the machine shortcut is not taken. The rule is
gated on a place being read (`PLACE[-1] is not ANY`). A place is read by four things only: `count_persons`, `person_keys`, `person_of` and `room_key_recipients`. So a lone act of a duty holder, whose a
seat is, an authored row, a statement's voice, a removal's subject, a key grant and a Commit's members (each reads no place) cannot be decided by it. The pins of `check_one_list.py` (`PINS`, the scene
file's `pins`, replayed by `tests/one_list.rs`) state that for the authored row and the statement's voice, over the self-and-voice world and the two-voices world: the model and the crate answer the same
(every key of the person is the person's), with no mirror written. What is NOT shown by a case: a count in which a key that two lists name is also seated as a machine in the counted room; there a
machine is no voice of any count and no member of its base either way, so the two readings are not known to differ, and no case was built that makes them.

`room_key_recipients` is the one composer of a person's keys with the nodes (guarded in the model by `check_one_reading.py` part 4, in the crate by `tests/one_reading.rs`
`who_is_given_a_rooms_key_is_not_composed_by_parts`, each with a control the guard finds). Its callers now: none in the crate's own code beside the test replay. `mls` asks a narrower question, whether device d is a key of member m
(`person_keys` of ONE person in the room's place, which is not the set of the whole room: widening it to the recipients would let a device of another member pass, and change the answer of the vouch
check), and `audience` is given a person's keys by the host (`PersonsOf`), so neither composes the recipients. The model's `mls.members_at` with `vouch_unread` composes by parts and is on the guard's list as a planted break's own reading.

