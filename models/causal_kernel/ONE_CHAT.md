# The one chat of two persons

Model: `one_chat.py`, checked by `check_one_chat.py`. Proof: `proofs/TwoRoom.lean` (`chat`, `chat_some`, `chat_none`, `chat_same`,
`chat_moves`, `chat_rises`, `one_room`, `noted`, `noted_one`). Crate: `one_chat`.

Two persons can hold several rooms of two (start over, a second invitation, two devices that each opened one). A client shows the
messages of all of them. This page says which one is "the chat": the room it writes into.

## 1. The rule

Among the rooms of two both PERSONS are seated in now, the chat is the one whose founding row is dated last, then the one with the
greatest room id. No invitation, no clock, no arrival order and no mark is an input. Nothing is read of a person but whether a key of
theirs is on the room's roster.

1. **A room of two is a fact of its founding row**: its FIRST version states `cohort_subkind: pair` (CC 3.2, "Canonical `cohort_subkind: pair`"; a later version changes
   nothing). A founding row that states another value is not one, whatever the host says. A room founded before that member existed states none: for those the crate asks the
   host's bridge, `OneChatRow::pair_before` (required, no default), only where the founding row states no `cohort_subkind` at all. That is the host's own record, not the
   Constitution's reading. A room that shrank to two is not one.
2. **The date is the founding row's own stated one** (`asserted_at`), never the time a reader admitted or received it: a date capped at each
   store's own admission time is a different fact on each device (`TwoRoom.noted`).
3. **Seated now** (`TwoRoom`'s `Seated` is this reading). A person is seated in a room only with at least one LIVE key in it (not revoked, not evicted: the kernel's own reading, no instant; a person with two devices, one revoked, is still seated), a key on the room's live roster at the rows held: every leaving, removal and
   seating again is read (`seat::live_roster`), a key by the person it is on the roster of (a device is the person). In a PRIVATE room the
   person behind a room key is no row, so the host gives it: `voices`, the voice of each person in the room (as `refused_peer`). Where it is
   not given the room is unread, never "not in it".
4. **Equal dates:** the greater room id. The date first, then the id: an earlier founding never wins on its id.
5. **No third person seated now** (`TwoRoom`'s `Full`): a room of two in which a third person is seated is no candidate, because what is written to the one must never be
   read by another. It stays in `rooms` and `third` names it with the keys; when the third leaves it is a candidate again. A key whose person cannot be told (on no
   roster, on the pair's and another's, or in a private room a key whose voice the host did not state as the pair's) counts as possibly a third: the room is unread
   (`person`), in `open`, never the chat.
6. **The same rows give the same chat in every order** (`chat_same`), and the choice moves only if the chosen room stopped being full or a
   later room became full (`chat_moves`).

## 2. What the answer holds

| field | what |
|---|---|
| `chat` | the choice, or none |
| `rooms` | every room of two both persons are or were seated in (a client shows the messages of all of them); a device since revoked or taken off its person's roster still counts here, so its end hides no room |
| `third` | the rooms of two both are in in which a third person is seated now, with the keys: no candidate, still in `rooms` |
| `half` | rooms of two only one of them is in now, lowest id first, for writing before there is a chat |
| `open` | held rooms of two that could still displace the choice: founded later than the chat (any, where there is none) and not readable yet |
| `unread` | for each such room (the earlier ones too), what is missing: the founding row (not concluded), a voice (room, person), the date, or two founding rows for the one room |

The room id is always its founding row's id, so a room has one founding row. Two founding rows that claim one GROUP id (`group_id`) are two rows and no candidate: the group is contested, named in `open` and `unread` with both ids, never the chat. An invitation is no input, not even as a wait. Order: date, then room id.
A room with no stated date cannot be ordered: unread (date), open. **While a room is in `open`, a host founds no new room for the pair and accepts no invitation into one.** A new room is founded last and would be the chat for good, so a
proof that is only slow would leave a lasting duplicate. It may write to `chat` meanwhile if there is one. Ties of the date go to the HIGHER founding row id.

## 3. Readings that differ from the proof's facts

`TwoRoom.lean` takes seatings as independent facts `seat r p n` and `over r p n`. The seat model has one stay per key and a resignation
ends it: a second seating that leaves while the first still stands is one stay that ended, not two seatings of which one remains. The
check leaves those subsets out of its exhaustive world (a leaving that follows its seating is read the same by both).
