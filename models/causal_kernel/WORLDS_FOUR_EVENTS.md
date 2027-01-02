# check_worlds.py with four events (a finding list, not a mend)

Run on the branch `lane-scenes`, head before this file: every room of three persons and one agent's key with up to four events among twelve, in two starts:
53,298 event sets with pasts, 106,596 worlds. The run was split over four cores with the new option `--part=k/m`
(`python3 -I -B check_worlds.py 4 --part=k/4`, k = 0 to 3); each part read about 26,650 worlds in about 8,800 seconds (2 h 27 min) of wall time on four cores. Nothing in `seat.py` or `window.py` was changed: a sentence that fails is a finding.

Up to three events all sentences hold (the run of 5,072 worlds, KEY_IN_ROOM.md section 8). With four events seven sentences fail, each in worlds of four
events; five sentences hold in every world read (3, 8, 9, 10, 13). Each part prints the smallest world it found for each sentence; the world below is the
first one found, in the lowest part that had it, and it is of four events (no smaller one failed).

| Sentence | What it says | Smallest world found (four events; start) |
|---|---|---|
| 1 | a key the room has seated as a machine adds no voice to a probe | `ea` after `em`+`en`+`xag`; `em`; `en` after `em`; `xag`. Start: A on p1's list. A set of p2 alone does not conclude a probe; with A it does. A is a member in the room's record and holds no agent seat. |
| 2 | no seating and no end of a machine's seat moves the base | `adda`; `ea`; `em` after `ea`; `p1r` after `adda`+`ea`. Start: A on no list. The base is p2, p3 with `ea` and p1, p2, p3 without it. |
| 4 | a key that holds a machine's seat is a leaf of the call group | `ea`; `en` after `ea`; `lone` after `ea`; `em` after `ea`+`en`. Start: A on no list. A holds an agent seat, and is not a leaf. |
| 5 | no key is a leaf but a seated person's key or a machine's seat | `adda` after `em`; `em`; `p1r` after `em`; `xag` after `em`+`p1r`. Start: A on no list. d1 is a leaf: the key of no seated person, holding no machine's seat. |
| 6 | a key whose machine's seat has ended is no leaf | `ea` after `em`+`en`+`xag`; `em`; `en` after `em`; `xag`. Start: A on p1's list. A's seat has ended and A is a leaf. |
| 7 | the end of a machine's seat takes leaves from that key and from no other | `ea`; `eva` after `ea`; `res`; `xag` after `ea`+`res`. Start: A on p1's list. The leaves are p2, p3 with `xag` and A, d1, p1, p2, p3 without it. |
| 12 | a seat the room gave A while p1's list named it stays p1's, and A's own leaving after the removal ends no seat | `adda`; `em`; `eva`; `res` after `em`+`eva`. Start: A on no list. The seats are p1, p2, p3 with `res` and A, p1, p2, p3 without it. |

What the worlds share, as read from the printed rows and not yet settled: a member's seat (`em`) and an agent's seat (`ea`, `en`, `xag`, `lone`) of one key in one
past (sentences 1, 2, 4, 6), and a resignation of p1 (`p1r`) after an add to p1's list (`adda`) or a member's seating (sentences 2, 5). Whether the text allows a
second seating of one key in a past is for its owner; the model lets it conclude (KEY_IN_ROOM.md section 8, the note to sentence 8). The script prints each world in full.

Read again with: `python3 -I -B models/causal_kernel/check_worlds.py 4 --part=0/4` (and 1 to 3), then take for each sentence the smallest world of the four parts.

## The window and the report generators (four events)

`check_worlds_votes.py 4` (9,428 worlds, 8 kinds of event, each read in 5 orders of arrival): sentences 1 to 8 hold. Sentence 9 fails: the removal of p1b that the
landing has in its past, and the answer of p1b does not, takes the answer's voice: the decision reads `open` with the removal and `fallback` without it.
Smallest world (four events, all three of the others beside each other): `land` after `rm`+`y1b`+`y2`; `rm`; `y1b`; `y2`. The hand cases of
check_window_person.py have the removal beside the landing or after it, and the removal before the answer and named by it; none has it in the landing's past alone.
Whether a voice is read at the answer's past (that file's head) or at the landing's past (PERSONS_AND_DEVICES.md R3b, "the row's past") is for the text's owner.
Caught planted breaks: `link_ends_all_read`, `link_end_concurrent_read` (sentence 3), `ballot_withdrawal_unread`, `withdrawal_not_recounted` (sentence 8): 4 of 16.

`check_worlds_reports.py 4` (31,950 world reads, 9 kinds of event, 3 starts): sentences 1 to 7 hold. Its planted breaks are run at up to three events:
`r10_no_inherit`, `out_shows` (sentence 6): 2 of 21. The others change an answer and no comparison, so no sentence of the file is about them; the table of
check_reports.py catches them.


## Settled (lane `lane-four-events`)

Each finding above was read in its smallest world, printed with its rows, and settled by the text at `rc26`. Not one of the seven was settled by changing an answer on a guess.

**First: may one key hold a member's seat and a machine's seat in one room, in one past?** Yes. CC 4.5.4: "A room seats a name, and the seat is a machine's or a person's",
"Two rows that seat one name give two seats, each read at its own row", and "A member's seat that names such a key in a person's place stays that person's seat, counted once with any seat of their own.
The key casts no vote for it". So the worlds with `em` and `ea` in one past are rooms the text allows, and each row is read at its own past. What a row does not read is a row that is
merely held: a machine's seat is no seat of a person for a leaving (below). Most findings follow from this: sentences 1, 2, 4 and 6 fail only where the seating of the key as a machine is read
wrongly or not at all; 5 and 7 do not follow from it.

| Sentence | Settled as | Why |
|---|---|---|
| 1, 6 | the sentence was too strong | In the smallest world `ea` names `en` as a head, and a concurrent removal (`xag`) cut `en`. A change built on a cut one falls with it (CC 2.7.8: "A change built on a void change is void with it"): the room never seated A as a machine, `R.c["ea"]` is true (it concluded) and `R.stands["ea"]` is false. The sentences now ask only where the seating stands, as sentences 2, 3, 7 and 8 already did by `alike`. |
| 2 | the model was wrong, and one reading of the check | (a) `seat.leavers`: a person's leaving ends the seats of their other keys that the leaving's own past holds. It counted a MACHINE's seat there, so with `ea` in the past of p1's resignation, A became a key whose later member's seat (`em`, beside the resignation) the resignation ended. CC 4.5.4: "A person's ends every seat in the room that counts as theirs, whichever device signed, and no machine's seat", and a leaving binds by its causal past. Mended in `leavers` and in the crate's `leaves`. (b) The check read the base at heads that included one the room's line holds void; a counted row reads "the rest" (CC 2.7.8: "A head the reader holds void is no counted version there, so the count is over the rest"). The check now reads it so. |
| 4 | the model was wrong | `Seats.holders` reads the room without a head its line holds void, and the call group's `members_at_row` did not: in the smallest world A holds an agent seat (holders) and is no leaf (leaves), two answers to one question. `members_at_row` now drops a void head where another head stands (and the crate's `members_at_row`). |
| 5, 7 | the model was wrong (one rule) | KEY_IN_ROOM.md 2b: "A leaving, in the past of a row that reads a roster at the heads it names, is read as a reader who holds that whole past reads it." The code read so the leavings BESIDE the heads (`ends`) and not the leavings in the heads' own past. So a later version (`xag`, `en`, `ea`) that had the leaving in its past read who signed it over its own rows, without the list that names the device or the removal beside it. Both worlds: the leaving was read as it is at the earlier head in one and at the later head in the other. `seats_at_heads` reads every leaving of the past as held by the whole past; the crate's `signed_beside` likewise. |
| 12 | the text does not say | See the question below. The worlds are counted and left out by a named condition (`adda` beside A's own leaving, the seat naming no list): the third clause of the sentence is waiting. |
| votes 9 | a fault of the generator | `check_worlds_votes.py` named the removal `rm`, and the row is `eb`: a row with the removal in its past named a row nobody held and waited. Sentences 3, 4 and 9 read such worlds and the smallest world of sentence 9 was one of them. With the name mended the landing concludes and the decision reads `fallback` with and without the removal, which is what the text says ("A vote is read in the past of the row it is on. It counts unless that row has the eviction in its past, so an eviction never changes a count made without it", CC 2.6.1.7): the vote is read at its own row. The two pages (R3b and the head of check_window_person.py) agree for an answer on a row of its own; R3b's "the row's past" is of the voices that sign one payload. |

**Question for the Constitution (sentence 12).** In a room of three persons, p1's list has A. The room admits A as a member by a row whose past holds no row of p1's list that names A.
Beside that admission p1's list adds A. Then p1's list removes A (a row that has the addition beside it), and A leaves the room by its own resignation, a row that has the removal in its past and the
admission, and not the addition. Does that resignation end the seat that the admission gave? Read as CC 4.5.4 has it ("A person's seat is the seat of the person whose list gave the key that place ... No later eviction
changes that"; "A machine's ends its own seat and no other") the seat is p1's, so a removed device's leaving ends nothing of it. The model reads, by the leaving's own past, a seat that was the key's own,
and ends it. Both the text for whose a seat is (told later) and the text for a leaving (by its causal past) can be read, and the text does not say which decides. Until it says, nothing is changed.

## The planted breaks of the two generators

`check_worlds_votes.py 4` after the mend of the removal's name (the row is `eb`): 9,428 worlds read in 5 orders, sentences 1 to 9 all hold (comparisons made: 7,558). The four breaks the generator
catches are the same as before, and sentence 9 now catches two of them in its own smallest world (`land after rm+y1b+y2; rm; y1b; y2`: `link_ends_all_read` and `link_end_concurrent_read`), which it did not
before for the reason given above. The other twelve are not caught by any sentence, and each is caught by a hand-written check: `seated_agent_speaks` (check_agent_seat.py, check_key_person.py, check_window_person.py),
`window_room_by_key` and `list_ends_all_left_out` (check_window_person.py), `withdrawal_id_only`, `any_word_withdrawn` and `landing_only` (check_window_rows.py), `holders_disagree_unread`
(check_policy_spec.py), `window_both_ways_unread` (check_target_assent.py), `answer_by_kind` (check_count_heads.py), `vote_beside_answer` (check_agent_removal.py), `plain_withdrawal_unread` and
`ballot_back_by_key` (check_key_in_room.py, as `w:` breaks). No sentence of the file can see them: a sentence here says what an event must not change, and each of the twelve changes an answer in the same
way with and without the event (a table of what a word means, a count read by key, a clause of the policy table), so both sides of every comparison move together. They are not added as sentences.

`check_worlds_reports.py`: 19 of its 21 breaks are not caught by a sentence, as before. `check_reports.py` (the hand table, 137 cases) catches all 30 of its breaks, the 21 among them. The reason is
the same: the seven sentences compare a world with itself (order of arrival, a row of someone with no standing, a second report) or with an event taken out; what a report makes of its item (`removed`,
`shown`, `gated`) is a table of answers, which the hand cases hold and a comparison cannot.

## What is not settled

- Sentence 12, third clause: the question above. The worlds are counted and not read (`STATS["waiting"]` of `check_worlds.py`).
- The crate and the model differ in one world of four events, the smallest of sentences 1 and 6 (`ea after em+en+xag; em; en after em; xag`, A on p1's list). The model holds the seating `ea` void (its head
  `en` was cut by the concurrent removal `xag`, CC 2.7.8) and reads A as p1's device: a probe signed by p2 and A concludes and A is a leaf. The crate's stale set holds `ea` void too, and says
  A is no leaf and the probe does not conclude: it reads A as seated as a machine by a row that is void. The two answers differ in `what concludes` and `the leaves` only. The world is a hand world of
  `check_worlds.py` and is left out of the crate's fixture by the named set `CRATE_OPEN`. 305 worlds of four events (the five hand worlds and 300 drawn at random) were read through the crate: this
  world is the one disagreement, 4 readings of it (two orders); the other 304 agree.
- **Question for the Constitution (the world above).** A room seats A as a machine by a row whose head was cut by a removal beside it. CC 2.7.8: "A change built on a void change is void with it". Does a key
  that such a void seating names count as seated as a machine for the rows that have it in their past (no voice of the person whose list names it, CC 4.5.4)? The model says no (nothing seated, so A is p1's device),
  the crate says yes. Until the text says, neither is changed.

## The run of four events after the mends

The four parts (`check_worlds.py 4 --part=k/4`, the code of the commit that made the three mends, 106,596 worlds, 15,600 s each) read: parts 1, 2 and 3, no sentence fails; part 0, sentence 2
fails in one world and no other sentence fails. Sentences 1, 4, 5, 6, 7 and 12 (its third clause aside, see above) hold in every world of four events; 3, 8, 9, 10 and 13 held before and hold now.
The world of sentence 2 in part 0 is `ea; em; lone after ea+em; xag` (A on no list): the lone removal is built on `ea`, whose seating the concurrent `xag` cut, so the lone removal is void (CC 2.7.8) and
the count is over the rest, the tips `em` and `xag`. The check read the base over the tips it had named, the void one with them, and held `A` out of it: the same reading as the other
worlds (the base is read as a counted row reads it), with the void tip replaced by what stands beside it. It is mended in the check (`core`), the world is a hand world, and the answer of the model
was right. The four parts were not run again after that last mend of the check: they take 4.3 hours with the whole machine; the class in which a void tip can stand beside another (four events with both `lone` and `xag`: 6,726 event sets, 13,452 worlds) was read again after it: no sentence fails.

## Answered (CIRISConstitution#338, in CC 4.5.4 at rc27)

1. The leaving that has the removal in its past and not the addition ends the seat, as built. 2. A seat given by a row whose head was cut is no seat, as the model reads it. The crate read it the other way in the
world of sentences 1 and 6 and now reads it as the model does; `CRATE_OPEN` is empty and the 305 worlds of four events read through the crate agree. Both rules have cases (`check_key_in_room.py`, and with them the scene `seat.json`).
