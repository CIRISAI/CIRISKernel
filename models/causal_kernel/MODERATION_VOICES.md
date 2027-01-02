# Who takes a withhold back, and whose voice an objection is (rules page)

`moderation.py` (`_withdrawals`, `lift_facts`, `same_person_at`), `seat.py` (`withdrawal_by_author`, `persons_of`, `person_for`), `check_moderation_voices.py`; the crate `moderation::lift_facts`, `seat::withdrawal_is_its_persons`, `seat::same_person_at`, `Persons::vote_own`. CIRISKernel#248 and #249, from Persist's review of 0.22.0.

The text is CC 2.6.1.7, checked by the coordinator word for word against `v1.0-rc26`:

- "A statement signed as the identity keeps its authority where every other held, concluded eviction of its key reaches it, or is followed by a place on the roster that the statement has in its past. Any other is no receipt, consent, withdrawal, delegation or grant of the identity, and binds no agent and no node."
- "A vote is read in the past of the row it is on. It counts unless that row has the eviction in its past, so an eviction never changes a count made without it. One count is read as a single act and needs the eviction to reach it. It is the count in which no voice but the ended key's is counted, whether it was met at once or landed after a window."

## 1. Who takes a withhold back (#248)

A withhold is its PERSON's act, read AT THE ACT (`seat.act_author`: "Nothing that happens to the key afterwards makes the act somebody else's"). A withdrawal of it is a statement of authority, so it counts where its signer, read at the withdrawal's own row, is that person: `seat.withdrawal_by_author`, the one answer to "may this key take that row back", which the model's `moderation._withdrawals` now asks (the crate's `seat::withdrawal_is_its_persons`, the same reading over rows that need no key lane). A key the room seats as a machine stays itself. The holder a deputy's act counts under is no author of the act's withdrawal (D9: M's release of its deputy's withhold concludes nothing).

Before: both keys were read as persons over every concluded row, by the lists as they stand at the end, so a device taken off the list after the withhold was nobody's, and its person's first key could not take the withhold back (the item stayed `Gated`, and objections signed after the withdrawal counted).

| case | answer |
|---|---|
| the tablet withholds, is taken off A's list, A's first key takes it back | shown (was held) |
| the same with the tablet still listed | shown (unchanged) |
| the removed tablet withdraws, its removal in the withdrawal's past | no withdrawal: held (was shown) |
| the tablet withdraws beside its removal, the removal not reaching it | none: held (was shown) |
| the same, the removal names the withdrawal in `trusted_through` | counts: shown |
| a device added after the withhold takes it back | counts |
| a device of another person | none |
| a deputy's withhold: the deputy takes it back / the holder does | shown / held (unchanged) |
| the tablet lays A's seat down, then is taken off the list after the lay-down | the lay-down ends A's seat (it did not) |
| the second symptom: an objection with a counting withdrawal in its own past | no voice (`objection_after_release` reads the same list) |

### The callers of `persons_over` and `same_person`, each with its verdict

| caller | compares | verdict |
|---|---|---|
| `moderation::withdrawals_of` (model `_withdrawals`) | a withdrawal's signer with the withhold's | mended: `withdrawal_by_author` |
| `seat::lays_down` (model `lays_down`) | a lay-down's signer (and the seat's keys) with the seat's key | mended: `same_person_at`, each read at its own row; case above |
| `seat::seat_ends`, the resignation (model `seat_ends`) | a resignation's signer with the seat's key | mended: `same_person_at` |
| `seat::row_counts`, `same_person(pp, y.signer, own)` (model `row_counts`) | the READER's own key with a row the reader signed | right as it is: the reader is a node reading its own lists as they stand; a reader's line is the reader's own (CC 2.7.9), not an act's signer against a later row |
| `moderation::{objection_after_release, withhold_reading, keep_counts}` (`persons_over`) | builds `pp` for the two above | no comparison of its own |
| `withdraws.same_person` (model only) | persons a host states | no row read: `W["persons"]` is a host fact |
| `audience.rs`, `contact_end.rs`, `refused_peer.rs` (`same_person` closures) | other lanes | not in the scope of this page; they read a host's person facts |

## 2. The members' lift read from the rows (#249)

`moderation::lift_facts` (model `lift_facts`) returns the existing `LiftFacts` from the concluded rows; the host states only the instants.

- **members**: the persons seated at the act's head, the agents less, and the act's author apart (no voice, not counted over).
- **author**: `seat::act_author` (public now): the holder whose seat the act counts under where a deputy acted, the deputy too (D1).
- **each objection** (a concluded `objection:raised` naming the act, by the end rule, not taken back by its person): the PERSON it counts for, read by the function a ballot's voice is read by: `seat.persons_of` / `person_for` with `near` (the model), `Persons::vote_own` (the crate). It is read "in the past of the row it is on": the person the signing key speaks for is read over that row's own past, and the base by the list. One person from two devices is one voice.
- `after_release`: `objection_after_release`. `first_held`: the host's closure `&dyn Fn(&R::Id) -> Option<T>`.

`seat.persons_of` and `seat.person_for` (and the crate's ballot reading, `vote_of`) now read the voice over the row's own past where it is given. So a ballot and an objection from one device always agree (each case below is asked of both).

| case | B's voice |
|---|---|
| B's phone objects beside the phone's removal, the removal not naming it | B's (was nobody's) |
| B's phone takes B's first key off the list, the first key objects beside that | B's (was nobody's) |
| the phone is taken off the list, objects with the removal in its past, and is added again after | nobody's: the objection's own past has the eviction; the later re-adding is not in it (was B's) |
| B's phone and pad both object | one voice |
| the removal is in the objection's own past | nobody's |
| a deputy's act: the holder and the deputy are apart | two voices of two others lift it; the holder's objection is none |
| the single-voice count of the text | the lift's floor is two voices, so a count of one is never a lift; the exception (one voice, the ended key's, needs the eviction to reach it) has nothing to read in a lift |
| the phone revokes itself beside the objection | by the key lane's end rule, read as a ballot's (`KEY_VIEW`): the model here holds no key lane, and the host's key view decides it; not pinned |

## 3. Hosts

`author_person_at` is for a statement of authority (a receipt, a consent, a withdrawal, a delegation, a grant), `author_revoker_at` for a consent revocation, and the count's own reading for a vote or an objection: a host asks `lift_facts` and never picks a person. Guards: `check_one_reading.py` and `tests/one_reading.rs` fail where an `Objection` or the lift's facts are built outside `lift_facts`.
