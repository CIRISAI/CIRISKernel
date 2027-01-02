# Planted breaks that no test caught: the first pass on `kernel-next-3`

Each break on the lists of #235, #221 and #215 (and every plant of `tools/kernel_crate_plants.sh` that is commented out or marked as not caught)
was run on its own against the tree of `origin/kernel-next-3` (head `0569e615`), by the script's own `plant` step: the tests that read the file
first, then the whole suite. "Caught" means a test failed with the line broken.

Result: every break on the lists is caught today. The scenes that the three issues asked for have come in since the tags they were written at.
Nothing was mended, no scene was written, no plant was taken out or commented out.

| Break (plant name ends with) | File it breaks | Caught today? | What it needs |
|---|---|---|---|
| `lock_election_window_stopped` (#235) | `src/seat/vote.rs` | caught | nothing. `window_room` there already reads the room of an election's window from its election (as the model's `window_room` does), so the break is no longer right for the wrong reason |
| `joiner_signature_unread` (#235) | `src/seat.rs` | caught | nothing. `tests/public_door.rs` (`the_seat_rule_asks_public_rooms`, scenes of `check_public_door.py`, the cases of JOIN with `wa`) fails with the line broken: a founder admitted to the agent seat by its own signature, with no acceptance of that seat, holds no agent seat from a key no node announces |
| `public_consent_refused_counts` (#235) | none | no plant on the list | nothing. It can change no answer (the door asks the joiner rule only after the vouch, and a refused record seats nobody); the reason is written at `check_public_door.py` (REFUSED_DOOR and the comment before it). The plant is already out of the script |
| `list_ends_all_left_out`, four plants: "a rule's links leave every removal out", "a window's answer is read with every removal left out", "an opener and a held row are read with every removal left out", "whose key it ever was is read with every removal left out" (#221 1) | `src/seat.rs`, `src/window.rs` | all four caught | nothing |
| "a key that its list removed signs as nobody, also for a seat of its own" (`act_signs_in`, #221 2) | `src/seat.rs` | caught | nothing |
| "a place the list gave with the key's agent record in view decides too" (`listed_as_person`, #221 3) | `src/seat.rs` | caught | nothing |
| "a record that is only held decides before the person's list" (`held_record_over_list`) | `src/seat.rs` | caught | nothing |
| "R3a: a removal that does not name an acceptance takes the seat (by the key)" (`act_signs_in`, #221 4) | `src/seat.rs` | caught | nothing |
| "a resignation that a `keeps` row cites is its signing key's" (#221 5, was waiting for #219) | `src/seat.rs` | caught | nothing |
| a request withdrawn in a window: `request_withdrawal_needs_head`, `plain_withdrawal_unread`, `plain_withdrawal_any` (#221, not run again) | `src/seat.rs`, `src/window.rs` | all caught | nothing |
| `linked_voice_takes_seat` (#221, not run again) | `src/seat.rs` | caught | nothing |
| `machine_uses_member_seat`, two plants (#221, not run again) | `src/seat.rs` | both caught | nothing |
| a row that names its person, the list not in its past, is nobody's for a reader who holds the list (#221, not run again) | `src/seat.rs` | caught | nothing |
| `first_records_by_name`: the seats at a row's heads; a list change's standing (#215 1) | `src/seat.rs` | both caught | nothing |
| `first_records_by_name`: the seats at a window's heads (the one commented out in the script, line 1799, text `at(q) || first_record(q) ||`) | `src/seat.rs` | caught when run uncommented | nothing. It stays commented out in the script; whether to put the line back is for the owner of the script, since it now passes. It was not changed here |
| `seated_agent_speaks`, four plants (#215 2, and the seated-key plants of the window and the two-keys question) | `src/seat.rs`, `src/window.rs` | all four caught | nothing |
| a node's seat counted in a window's base (#215 3) | `src/seat.rs` | caught | nothing |
| the merge's own count, and a later reader of a countersign (#215 4, 5) | none | no plant left | nothing. #221 records them as gone with the one reading of a key in a room |

## Cannot change an answer

None found on the lists beyond `public_consent_refused_counts`, whose argument is in the model's check (see above).

## Asked

Nothing is open. The first question of #215 (should a one-day request over a list addressed by its first record conclude) was not re-opened here:
the plants that name it (`first_records_by_name`) are caught, so it did not have to be settled to do this pass.

## What was not done

- The commented-out plant at line 1799 of `tools/kernel_crate_plants.sh` was run with the comment taken off in a private copy only.
- The whole plants list was not run; only the breaks named above.

## CIRISKernel#242 (the rows read with a row's heads: one function)

- `rows at heads: the fold at tips reads no window row` (`HeadsRule::TIP`, in_scope read as false): no public answer differs, so no test can catch it. A window row reaches a tip's line only to close a duty seat; `Seats::holders` intersects the fold with the seats of the whole set, which reads the closure, and a member seat is closed by no window row (`SEAT_END.md` R5).
- `place: the seats at a window's heads read only the first record a row names (first_records_by_name)`, put back as a plant of `read_with_heads` for `rows_at_heads`: NOT CAUGHT by the whole suite, as at 0.18.0. It shows only where the heads' own past holds a first record that says `node` or `agent` while another first record of the list is among the rows; no case of the models builds that world yet.
