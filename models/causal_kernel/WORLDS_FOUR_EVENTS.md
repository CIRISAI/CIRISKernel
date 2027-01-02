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
