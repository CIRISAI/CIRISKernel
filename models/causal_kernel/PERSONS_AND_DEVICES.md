# Persons and devices: what should happen

The expected answers, written from the rules (CC 2.6.1.7, 3.1.3.2, 3.3.6.4, 4.5.4, 5.1) before any code is run. The
model is checked against this page, and the crate against the model. Where the code and this page differ, the code is
wrong or this page is corrected by a ruling; a fixture is never the reason.

Section 8 lists what is left for a later release. Nothing is built from a point listed there.

## 1. Who is who

1. A **person** is named by their first key. The name outlives that key: losing, removing or revoking the first device
   changes nothing about who the person is.
2. A **device** has its own key. The person's device list says which keys are theirs. There is one list per person, never a
   copy per room. Whoever holds a row a device signed as its person is owed the rows of the list behind that device, and every
   later change. They use them only to read that person's devices, and pass them to nobody.
3. A **room** lists persons. A **private room** lists voices; a voice has one room key per device, and the same rules hold
   with "voice" for "person" and "room key" for "device", with two differences: a room key can leave its voice by its own
   withdrawal, and a room key that has left is never seated again (a fresh key is needed).
4. An **agent** is nobody's device and never signs as its owner. An agent its owner made a deputy acts under the owner's
   seat; otherwise it acts under its own.

## 2. Acting in a room

**R1. Any live device acts for its person.** Nothing is reserved to the first device. This covers: accepting or declining
an invitation, leaving, laying down a duty, moderating, reviewing, voting, opening and concluding a window, receipting,
countersigning, standing in and voting in an election, issuing or accepting a grant, withdrawing one's own rows, and the
owner's acts for an agent or node. One thing stays with one key: the waiting row of a window and its landing are signed by the
same key. Another device doesn't finish that wait; it runs its own.

**R2. A key that isn't a live device of the person has no authority.** That is a removed device, a revoked one, an agent's
key, or a stranger's. It holds for the first key as for any other. This is about authority only: a post keeps the person as
its author, marked as signed by a removed device, and any live device withdraws it. Two things a removed key can still do:
its revocation of a consent still blocks, until a live device of the person lifts it with the revocation in that row's past, and
its own answer to its removal is read in that window. A statement names its
person, so a key on two persons' lists speaks for the one its statement names, where that person's list has the key, and for
nobody where it names neither. A device on one person's list that signs under its own name is read as that person's. A request to
add a key puts it on no list until it goes
through.

**R3. Which moment counts.** *The link* from device to person is read from whatever rows the reader holds. With none held
the act waits; it is neither the person's nor nobody's. *The end*: an act stands where the removal reaches it, which means
it is in the past of the removal's request, or the request names it as the last one trusted, with what is in its past. The
waiting row and the landing add nothing to that. An act the removal doesn't reach has no authority. Each removal is read by
itself: it is also answered where the act names a place on
the list given after that removal. One exception: a reader that
acknowledged the act while the key still had its authority keeps it.

**R3a. What a removal never takes.** A seat or a duty a room gave ends only by what ends a seat: the person leaves or lays it
down, or the room removes them. The end of the key that accepted it, or that signed the founding record, ends neither the seat
nor changes the base of any count. Taking a seat is the person's own consent to what others gave. Every act that spends the
person's authority by itself follows R3: a grant, a consent, a delegation, a setting, a contact, a withdrawal, the binding of an agent or a
node. The device that removes
another signs again, in the same step, each of these that the person keeps: all of them for a lost device, and for a stolen one those
the person picks from the list.
Replacing a key by a new one takes no seat either. And a decision that is settled keeps the seats it was counted over: the key's own
revocation, stated for an earlier moment, doesn't reach into it. A revocation with no moment stated still voids what its own past lacks.
So the removal need not name an acceptance, and an acceptance beside it reads the same, since no row tells which came first; one that
has the removal in its past takes nothing.
The cost: a seat a thief accepted in the person's name stands, and counts in that room, until the person leaves it.
Whose a seat is, is read at the row that gives it: one that names a device stays the person's after that device is removed. The person votes and leaves for it under any
live device, and the removed one does neither (`KEY_IN_ROOM.md` 4). And a list removes only a key it has had: a removal by any other list ends nothing (CC 2.4.1.1).

**R3c. What a removal names and a reader can't hold.** A removal may name good rows of many rooms. For a change of a device list, a
row named as trusted, and one a waiting row cites, are not waited for. An act named directly stands. An act in the past of a
trusted row has no authority until the reader holds that row, and only gains when it arrives. The producer names, in this order and
up to 64: the removed device's own key record (it should, so that its old signatures can always be checked; a removal without it is
valid), the bindings of agents and nodes the person keeps, the newest good row of each room where the person decides alone, then of
the other rooms, newest first. It tells the person what didn't fit. The rows of the list itself are still waited for, and travel with it (D17).

**R3b. Votes.** The voices of a counted row sign one payload, so a voice has no past of its own. The end of its key is read at
the row's past and nowhere else: a removal the row doesn't have in its past takes no vote from it, so it never undoes a decision
made without it. The exception is a row where the removed device's voice is the only one counted (a lone founder, a lone moderator, a
proposal that landed after a wait with no other yes). That row is a single act and follows R3. For this test only, the signature of
the one being seated is no voice. The link is read from what the reader holds, as for any act: a device added this morning can sign yesterday's
proposal, and a count can gain a voice when the link arrives and never loses one by it. Nobody can tell whether a voice was
added to a row after the removal that has the row in its past. So a producer names in the row the new place of each device that
was removed and added back, and starts unfinished rows again after a removal.
Two removals at one head that each meet their count as signed both stand, by the same rule.
A change of a device list whose count was met at once is not such a single act, also where one key met it alone (a list of one
device): what that device put on the list stands when the device goes, or every device the first one added would fall with it. A
device the person didn't add is removed like any other: first the device that added it, then the one it added. A change one key
landed by the one-day path is a single act.
A lone founder who loses a phone names that room's newest row in the removal, or
signs those rows again.

**R3d. A count one key alone met (issue #226).** CC 2.6.1.7, "An eviction ends authority and not authorship": "One count is read as a single act and needs
the eviction to reach it. It is the count in which no voice but the ended key's is counted, whether it was met at once or landed after a window." An
eviction reaches a row that is in the past of its own row, and a row it names in `trusted_through` with that row's past (R3). So where a person's key
came off their list, and that key alone met a count, and the removal neither has the count's row in its past nor names it, the row has no authority.
The Constitution session's answers of 2027-01-01 on issue #226 (each stands as derived from the text; `rc26` carries some in words and not all, see below):

0. A founding record is no such count: "A founding record is no such count, since none is taken at founding" (CC 4.5.4). The end of the key that signed it ends
   nothing (R3a).
1. A count is a single act where one person's key alone met it. Two keys of one person are one voice there: "the count stands where the signature of either
   keeps its authority". So the row stands where one of that person's signatures on it keeps its authority, and a second live key of theirs on the row holds it. The
   signature of whoever is admitted or given a duty is no voice for this test.
2. What is built on such a count counts while it does: "a live key of the person MAY sign the same row again, and then the row and all that is built on it count".
   A new row does not do that: it counts by itself, and what was built on the old row stays without authority.
3. A reader that had acknowledged the row before it held the removal keeps it: "An act a reader acknowledged while the key had its authority stays as that reader
   kept it" (CC 2.7.8). The reader's own row that is the row or has it in its past, and has not the removal in its past. Every other reader reads the removal.
4. The same holds for every such count: a change of a room's policy, the end of a room by somebody alone in it, the one officer of an affiliation's act, a lone
   duty holder's conferral, a counted removal by one voice, and a family's admission that landed after its window with no other yes (the proposer's voice is the
   only one). On a person's own list nothing changes: each key is a voice there (R3b). Only a change that landed after the day is read so.

*How the model reads it.* One function asks whether the count is met by one person's key alone and whether an end of that key that does not reach the row
stands: `single_acts_void` in `seat.py`, read where the seats are read (`Seats.single`, in `Seats.stale` with the rows built on it). It asks the reading that
exists, `author_person_at` (so `unreached_ends`), for who the key is and what a removal reaches; it keeps no second copy of either. `check_single_act.py` holds
the scenes. P founds a room alone, lets Q in alone, P and Q let R in, then P's first phone comes off P's list:

| The removal | Who is seated |
|---|---|
| names nothing | P |
| names the admission, or a later row, in `trusted_through`, or has it in its past | P, Q, R |
| names nothing, and another phone of P signed the same admission row | P, Q, R |
| names nothing, and the reader had acknowledged the admission | P, Q, R |
| names the admission, while the removed phone let T in beside it | P, Q, R, never T |
| (two founders) names nothing, and the two let R in together | P, Q, R |
| (two founders) names nothing, and R came in after the window with no other yes | P, Q |

A row that a reader reads as without authority is in `Seats.stale` for that reader; a row signed again by a live key of the person is another reading and counts.

*Asked* (not decided by the text; built as stated):

- Does the reading of answer 3 stand for a later row of the reader that is not an acknowledgement, a vote on a row built on the admission? Built: any row of the reader's own that has the admission in its past.
- Where two founders of a family counted by one voice (founder_only), is the removal of a member by the one founder, a single act as an admission is? Built: yes, as "a counted removal by one voice".
- Does `rc26` state the list of answer 4? Not in words: it says "One count is read as a single act", and the list is derived from that sentence.

**R3d (where it is read).** The single reading is read by the entry points alone: the reading a host asks (`Seats(S)`, `Seats(S, own=reader)`; in the crate `Seats::new` and `Seats::for_reader`). A reading built inside another reading (`roster=False`: the members at a head, a line of a larger set, a lone landing's own past) reads none. It loses nothing: what an inner reading is asked is who stood at a head, and the entry reading that asked it voids the row afterwards, so no answer of an entry reading differs. `check_single_act.py` checks that every case answers alike with the single reading read in every `Seats` (`seat.SINGLE_GATE`), and so do `check_election.py`, `check_acts_by_person.py` and `check_key_in_room.py` (`check_rosters.py` too, but for a row of `roster_expected.tsv` that is not this rule's); `check_worlds.py` run both ways answers alike: with the gate on and with it off, 5072 worlds, 76080 readings, 14 of 14 planted breaks caught, the same report line by line (only the seconds differ). So the gate stays at the entry points. The #181 checks that read `audience.py` pass too: `check_public_rooms` (195 cases, 52 of 52 planted breaks), `check_public_door` (38, 13 of 13), `check_root_placement` (40, 13 of 13), `check_blind` (14, 4 of 4), `check_blob` (103, 73 of 73), `check_erasure` (73, 19 of 19). Done: `check_key_person.py` (467 cases, 114 of 114 planted breaks) and `check_one_reading.py`. The reason is the crate's: a reading inside a reading that reads the single act builds the persons of every smaller set again, and the cost multiplies with the length of a chain of counted rows.
**R4. One person is one voice.** Two devices never count twice. One exception: where a room gave one person two seats, and nothing in a
counted row's own past links them, both count on that row, since a link that arrives later takes no voice (R3b). Wherever a rule sets someone apart from their own act, it
sets the person apart, not the key: the author of a post never reviews its takedown; who took an act never reviews it; the
opener of a window is out of the count of the others; the holder concerned is out of the vote on their own duty.

**R5. Two devices that disagree.** On an invitation or in a vote, a yes on one and a no on the other is the person saying two
things, and reads exactly as one key saying both: no voice, until one of the two is withdrawn. That holds when the second was
signed after seeing the first. On a device list each device answers for itself, and D8 is the rule.

**R6. Withdrawing.** Any live device of the same person withdraws that person's rows. That holds whichever of the person's
devices signed the row, one removed since included: a row is its person's by its own past. A removed key's own withdrawal
stands only where the removal's request has it in its past or names it as trusted, for a row it signed before the removal as
for one signed after. A key on two persons' lists, on a row that names neither, speaks for neither, and still takes back a row it signed itself (CC 2.4.1.1
rule 1 names the key), though nothing another device signed. On a device list, a request and an
objection are withdrawn only by the key that signed them, and a yes by nobody. A receipt, a key grant, a cosignature already
sent, a waiting row, a landing, a key's revocation and a removal that went through are never withdrawn by anyone. A founder's
own signature is the exception among cosignatures (F2). A vouch for a leaf key is withdrawn only by the key that signed it.

## 3. The founding record of a room

**F1.** It seats the people it lists who signed it. A signature by anyone it doesn't list gives no seat and no power, and takes
none: a lone founder stays the lone founder whoever else signed. No row shows that a listed person signed late, so a signature
that is held seats, and it can undo a decision counted without it. A producer places the record only once everyone has signed.
Someone who was removed and signs again is not seated.
**F2.** The own withdrawal of someone it lists (authored, or a resignation) ends that person's own seat, and nobody else's. One that names a duty ends that duty
alone and leaves the membership. When every member has left, the room is
empty. Closing the room takes the room's count.
**F3.** A withdrawal by anyone else does nothing. Who is presented as the record's signer makes no difference.
**F4. A counted row.** The count gives the seat, so a signer who withdraws the row ends nothing, whether or not their vote was
counted. The person seated can still leave, and the count can still remove them.

## 4. A person's device list

**D1. One device is one vote,** by key. A change needs more than half of the list at the head it names.
**D2. One device alone** can ask, and wait a day. It goes through unless more than half of the other devices object. For a
removal, the device being removed isn't one of those others, and any sign of life from it stops the day. So with two devices
one objection stops an addition, and with three it takes both others.
**D3. Silence.** A sign of life is a row of the target signed later, by its own time, than the newest one the asker's waiting row
cites, or any row that has the request in its past. When it arrives doesn't matter. A row in the request's own past never is
one. Where the waiting row cites none, every other row of the target is one. Where a late row turns up, the request stays: the
asker
signs a new waiting row that cites it, and the day runs again. A phone that holds a request to remove it signs nothing by itself
until its person
unlocks it, so a lost phone that is still switched on does come off.
One row is allowed: the Welcome for a Commit it placed before it held the request, which nobody else can write. It is a sign of life like
any other, so the day runs again once.
**D3b. Whose day.** The day is the asker's own word: no reader compares clocks. A reader who first sees the request, the waiting
row and the landing together reads the change as made. An answer that names the landing came after it and changes nothing. Any
other answer, and any sign of life, is counted with the landing whenever it arrives. So a device that comes back after a week
and objects without naming the landing undoes its removal.
**D4. The target's own yes counts; its no doesn't.** Its no still refuses the one-day path.
**D5. Withdrawn.** An approval given after the asker withdrew approves nothing. A majority already met stands.
**D6. A landing is counted again** with the rows beside it. It stands by its count, or by a full day that D2 doesn't
stop. A landing made early by a count that no longer holds doesn't stand.
**D7. Being behind.** Once a reader has acknowledged a change that is in force, a change at the older head, or beside it, is void for that
reader and is signed again at the newer one, unless D7b lets it in. A change is in force when its count is met or a landing
of it stands. A request that has neither puts nothing behind it, whoever signed, answered or marked it. A change is built on the heads it names, not on every row it has
seen: a request that isn't in force, or a row that changes nothing, doesn't stand in the way of a change that has it in its past.
**D7b. Beside an acknowledged change.** A change whose count two or more keys met stands beside an acknowledged change at the SAME head:
two additions, two removals, an addition beside a removal, a phone swapped for another all read alike for everyone, whichever arrived
first. Beside an acknowledged change at a later head it is void, unless a later change has both in its past and is in force over the list
read without every change that is void beside the acknowledged one and without what is built on one. So a producer names every change in force it holds that its head doesn't have in its past (as a further head). A change one key alone
carried is void beside an acknowledged one, and so is a one-day change: that keeps a lost first phone from adding a device at the list's
first head. The app shows every device the person did not expect, and the person's own nodes keep and show such a row even where it is
void for them.
**D7c. Its own past.** A counted change whose own past holds a later change of the list, one built on a head it names and in force
there by its count, is void for everyone. A change at an older head, beside the one it names, doesn't do that, though a producer names it.
A one-day landing in its past never stands in a counted change's way; a landed one-day change does stop a later one-day request at the older head, which is asked again.
**D7d. A key that ended itself.** A change that has a key's own revocation in its past is counted over the list less that key: it is not
counted over, and it is no voice. So of two devices, one wiped and ended, the other decides alone. A change that doesn't have the revocation in
its past counts the key, for every reader alike. A removal that would leave only keys that ended themselves leaves nobody, and does nothing.
**D8. Finality.** A removal approved by more than half of the list, the removed device's yes counting if it gives one, is final,
unless a device of that majority also said no in a row that doesn't name its yes: that device then has no say. Short of that the
removed device can undo it. That holds also where the removal is signed again on top of its own landing, over the list the landing
left: it falls with the landing. With two devices a removal by one of them is never final.
**D9. Adding back.** A device added again has authority for the acts that have its new place on the list in their past. What it
signed while it was off the list keeps none. It should come back with a new key, which avoids the question.
The first key is never added back once it was removed; that device comes back with a new key.
CC 3.3.6.4 (A device added back, normative): "It SHOULD come with a new key, and the old key stays ended. Where it keeps its key, each
row it signs after MUST have its new occurrence in its past, by naming under `voice` a head of the roster that seats it again." Read
for a row a device key signs (a vouch, a KeyPackage):
- The eviction ends every leaf and every vouch from before the return. Old vouches stay ended (M10.5).
- A row of the key stands for the person only where EVERY landed eviction of the key that the reader holds is behind a standing
  return in THAT ROW'S OWN PAST. A return stands for this only where it has the eviction in its own past: a return beside the
  eviction, or before it, seats nothing again.
- So after evict, return, evict again, a row that names only the first return is ended. A row beside an eviction, with no return in
  its past, is ended. A row without the seating head in its past speaks for nobody: it is not served and never becomes a leaf.
- A KeyPackage is read in its own past, one row at a time, not once over the whole key (`seat.key_evicted_at`, the per-row reading;
  `seat.key_evictions` stays the whole-key answer that rule 4 of the person map reads). A Commit reads the evictions in its own past
  and the return in the past of the vouch or KeyPackage it relies on.
- A new key for the returned device needs none of this.
A second row that adds a device already on the list changes nothing: the list stays as it is, whatever head the row names.
**D9b. The list is never empty.** Removals at one head that together would leave no key on the list conclude nothing. The last
device ends by revoking its own key (D12).
**D10. Who is told.** The device named, and every node the person has ever bound, except one since bound to someone else. They
get the request, the waiting row, the landing, the answers and the withdrawals of answers, whoever signed them.
**D10b. A withdrawal goes where its target went (issue #181).** CC 2.4.1.1, as it stands on `rc26`: "The withdrawal reaches the row's audience, the named party among them, so the party knows the row was withdrawn." The sentence of the issue, "A withdrawal may name what its target names, and goes where its target goes", is not in those words on `rc26`; the rule below is drawn from the one that is. In a private room, a request to take a key off a voice's list names that key and is placed while it is a member at the request's head. Then:
1. A withdrawal of a row may name the keys its target names, as the target was placed: the target's own `named`, read from the target's own placement and never from the list as it stands later. So the withdrawal of the request is placed whether the key left the list by another request before or after the withdrawal, and whoever fetches the history later finds it placed too. A key the target does not name stays held to the withdrawal's own head, and a row that is no withdrawal is given nothing.
2. Only a target that is placed gives this. A withdrawal of a target that was refused, or that is not held, names nothing of it, and nothing is owed.
3. The withdrawal of the request itself is owed to everyone the request is owed to, the key it names and its nodes among them, whoever signed it. The withdrawal of an answer over the request is, as in D10.
It is for delivery only: no count, seat or ownership answer reads it. `check_removal_audience.py` (10 cases, each in every arrival order, 5 planted breaks) and `audience.withdrawn_names`, `audience.removal_owed`; the crate's `audience::audiences_owing`. The same reading of "where the row is placed" as #204: a row about another row goes where the named row was placed.
**D11. Two changes at one head.** Two additions, each approved by more than half of the list there: both are in, whoever signed
which, and at a list of one device too. A removal beside them takes no vote from them (R3b). Only one-day additions give way: one that stands beside another addition at the same head
isn't in
until it is signed again on top of the other. An addition alone never takes a device off a list.
**D11b. On a change that was undone.** A change built on a one-day change that was undone is counted over the list as that head reads now, at
the reader, without the undone change. So what a lost device added alone on its own one-day removal falls when the removed device objects. A
one-day change built on it stands by itself: the device that comes back has to object to each change that landed while it was away, and the
app offers that for every one of them.
**D12. A device that revokes its own key.** Under a moment it states, its acts stand where the revocation has them in its past and they are dated before
that moment, or where the reader held them first; a node it bound for its person among them. A date alone holds nothing up; its
voice on someone else's counted row stands only where the revocation has that row in its past, or a settled act was counted over
it, since a row's instant is its proposer's. With no moment stated, all its own acts are
void. What it put on the list stands either way. It stays on the list until the list removes it, but it is out of the count of
every change that has the revocation in its past, so the last device left acts alone by naming it.
**D12c. No device leaves the list by itself.** Withdrawing the row that added it ends nothing, also for the first device and the
list's founding row. Its own revocation is the way out.
**D12b. Both ask to remove each other.** At most one goes through. A request that the other has in its past is no sign of life;
one that stands beside it, signed later than the row the other cites, is. A waiting row and a landing are acts: the ones a device
signs after its own removal
have no authority (R3), so the list never ends up empty this way. The test is one: a landing counts only where its signer is on the
list as the landing's own past reads it. So a removal that was undone there, or after which the device was added back, bars nothing.
And a landing is a change of the list for a later row only where it is in force over that row's own past. A device that objected names
its objection in its own waiting row. A request in flight when the list changes is signed again on
the new list.
**D14. A yes is never withdrawn.** A majority already met stands. A no that names the key's own yes came after it and changes
nothing. A yes and a no that don't name each other: that key says nothing. Each signature on a proposal's own row is a yes, and no
one of several signers withdraws it. A lone signer of the proposal can, unless the count is already met.
The signature of the key being added isn't one of them: it is no key of the list yet. So one who asks alone for an addition can
withdraw it until the count is met. An approval that has the withdrawal in its past approves nothing; one beside it counts.
**D14b. Naming the answers.** A change is read over the list as its own past has it. So every change of a list, and every waiting row
for one, names the newest places and each answer through which a change behind them landed. Without those the earlier change is not in
force in its past, and it isn't counted.
A removal names no change that the key it removes landed alone, and none built on one: named as a head it would put the removed key's own
additions into the count against it.
**D15. Acknowledging a change of the list.** It is the reader's own mark on that change, which a node sets by itself once the
change is in force for it. Citing a row that has the change in its past is no such mark. Where one reader marked two changes at
one head, both stay in: nothing in the past of what a reader marked is void behind another such change.
**D17. What travels with the list** (section 1). The rows that added and removed devices. For a change that landed by a day, or
was approved by separate answers, also its request, waiting rows, landings and answers, and any later answer and withdrawal of one, an objection above
all. A sign of life in a private room doesn't travel, so a device that finds itself taken off while its person still has it objects in a
row of its own, once the person has unlocked it. Nothing of a request that is still open.
**D16. Signing something newer.** On a device list no row gives way because its signer signed something newer elsewhere.
**D13. One list at a time.** Taking a device off the person's list takes it off no private room's. Each has its own removal.

**D18. One key, two records** (the Constitution session's reading of 2026-12-18). Every founding record of one key is the SAME
head: the genesis head, first record or a renewal of the same key that supersedes its own earlier record. It is a reading of the
roster, not a merge of rows: each key record is admitted alone, by possession, and concludes as its own row, so two concurrent first
records of one key both conclude and none is picked; both row ids stay distinct and citable. The roster readers (the seats at a set of
heads, the person a key speaks for, a person's keys, the reader's line at the genesis head) read every record of one key as the one
head. CC 2.4.1.1 "Which record begins a self": "A key's record is the genesis record of a self only where it is
typed `user`, carries no `room`, and its `author` is its `sub`." CC 2.4.1.1: "Renewals that do not name each other all count, and
the key lives to the greatest end they state." A self is named by its key (CC 2.6.1.1, CC 2.6.1.7), so a row that names a second
record as its head is read exactly as the same row naming the first, and a second record opens no second roster and no second
line. The roster's object is the identity key (`person_at` answers it). CC 3.3.6.4: "The roster at a set of heads is the genesis
key, plus every landed bind, less every landed eviction reachable from any head named"; "The first bind of a new identity names the
genesis key's own record"; a row naming a head of which the reader has acknowledged a successor in force is a sibling, void for that
reader, and never lands a change by a count over that head. CC 2.7.8 "The residual" and CC 2.7.9 say the rest.
- Binds that name different records are ordinary siblings or successors AT THE ONE head, by the rules already there. There is no fold
  of two records as two heads, no count per record and no eviction pass beyond what one head gives.
- Which record has the lesser id never matters (0.16.4). A removal that names any record of the key has the head in its past. So a first key
  that a removal took off its list for good (D8) stays off it when the key signs another first record, and of a key's first records the first
  one held founds the list: a later one changes nothing (`seat.roster_change`). Such a record is still a ROW of the key. Beside a removal that
  landed after a day it is a sign of life like any other (D3), and that removal is never final.
- No instant is read. `asserted_at` and `attestation_evidence` may differ between the records with no effect; a record has no past
  of its own to read (a genesis head has none).
- A reader that holds only one of the records answers from that record, as it would for the first.
- A record with a `room` is a room key's record and stays apart. A record whose `author` is not its `sub` founds nothing; a single
  record typed `user` or `accord_holder` together with `node` or `agent` is refused at the door and never held (CC 2.6.1.7), as before.
- One type rule: everywhere a key's type is read, it is what ANY held record of the key says, toward `node` or `agent`, in any order
  (a voice is an agent's where any held founding record of it says `agent`).
- "Never picks" stays for one key on two DIFFERENT persons' rosters (CC 4.4.3.30): that is two heads, not two records of one key.
- THE DECIDING TEST (`check_key_person.py`, `deciding_problems`): for every reader and every arrival order, the answer for a row
  naming the second record equals the answer for the same row naming the first with the second absent. It is a property over every
  case with two records of one key.
- Self and voice are read apart: one key may be a person's genesis key (records with no room) and a voice in a room (its record naming
  that room), each read apart, neither skipping the other. Self foundings are counted per key, voice foundings per room.
- A change that lands over the genesis head by a key a landed eviction already removed depends on the reader (CC 2.6.1.7: "A vote is
  read in the past of the row it is on. It counts unless that row has the eviction in its past"; CC 3.3.6.4): a reader with no
  acknowledgement of its own reads it as any other change; a reader that holds the landed eviction in force and has acknowledged it
  reads it as a sibling at the genesis head, void for it, unless two or more keys met it at the same head or the acknowledged change
  has it in its past; a count whose own row has the eviction in its past counts for no one.
- Voices, per room (CC 3.1.3.2: "The record names the key's one room in `room`, and the key has standing in that room only"). A
  room key's founding records are counted PER ROOM: records naming one room are one head and one voice; records naming different
  rooms are a voice in each room, each read by its own record. Within one room "never picks" stays: a room key that two DIFFERENT
  voices' rosters seat speaks for neither, and a voice whose removal of the key is in the row's own past does not hold it for that row.
This replaces the reading of 0.7.16 and before (a second founding of one identity was a rival: it concluded nothing, or a reader
holding both waited and read neither). That reading stays as the plant `two_records_two_rosters`; `ONE_HEAD_NOW` in
`check_key_person.py` lists the cases whose answer it changed, each now the answer of its one-record twin.

## 5. Encrypted groups

**E1.** An invitation names the person. Any live device can answer it, and the KeyPackage its answer names is the one used. A
further device needs no change of the room's roster. In a private room the invitation names one room key, and that key answers.
**E2.** Only the device whose KeyPackage was used starts from that invitation.
**E3.** A removed device's leaf goes, and its KeyPackages stop serving.

## 6. Not holding everything

**H1.** A row by a key with no possible standing in this room or on this list never changes the answer and never delays it.
An act of a key nobody can link to anyone waits by itself; what the room decided doesn't wait for it, unless a row of
somebody with standing names that key.
**H2.** Where a row that could matter is missing, the answer waits and names that row. A missing row that only rows of no
standing name is not one that could matter.
**H3.** Two readers with the same rows and the same acknowledgements get the same answer, in whatever order the rows came.

## 7. The table to run

Each act of R1, at each of these. `A` is the first device, `B` the second. Every arrival order gives the same answer. The act's
own reader has acknowledged nothing unless the row says so.

| # | The person's list | Who signs | The act |
|---|---|---|---|
| 1 | A | A | is the person's |
| 2 | A, B | A | is the person's |
| 3 | A, B | B | is the person's |
| 4 | A, B; B removed before the act, and the removal still stands | B | no authority |
| 5 | A, B; A removed before the act, and the removal still stands | A | no authority |
| 6 | A, B; A removed before the act | B | is the person's |
| 7 | A, B; A revoked itself before the act | B | is the person's |
| 8 | A, B; B removed after the act, with the act in the removal's past | B | stands |
| 8a | A, B; B removed beside the act, and the removal names the act as trusted | B | stands |
| 8b | A, B; B removed beside the act, the removal doesn't name it and still stands | B | no authority. A vote counts, unless it met the count alone (R3b). A seat it accepted stands (R3a) |
| 8c | row 8b, read by someone who acknowledged the act before the removal | B | stands for that reader |
| 9 | A, B; B removed, then added back, and the act names the new place | B | is the person's |
| 9a | the same, and the act doesn't name it | B | no authority for an act (a leaving, a moderation act): "A statement signed as the identity keeps its authority where every other held, concluded eviction of its key reaches it, or is followed by a place on the roster that the statement has in its past" (CC 2.6.1.7). A vote is read as in 4 if the row has the removal in its past, and as in 8b if not. A seat it accepted is read so too: it stands if the removal is not in the acceptance's past (R3a, as 8b), and takes no seat if it is, "unless it has a later place of that key on the roster in its past too" (CC 2.6.1.7) |
| 9b | row 9, and then B is removed again by a removal that has the act in its past | B | stands: each removal is read apart |
| 9c | row 9, and then B is removed again beside the act | B | no authority. A vote: as in 8b |
| 10 | A, B; B removed by a removal that still stands, the act, then B added back | B | no authority |
| 11 | B is on two persons' lists, and the act names one of them | B | is that person's |
| 11a | the same, and the act names only the key itself | B | nobody's |
| 11b | B had an identity of its own before it was added, and signs under that name | B | that name's own, and nobody's in anything the person has a seat in |
| 11c | B is on one person's list, had no identity of its own, and signs under its own name | B | is that person's |
| 12 | A, B | an agent the person owns, not made a deputy | the agent's own, never the person's |
| 12a | A, B | an agent the person made a deputy, within what it was given | counts under the person's seat, signed as the agent |
| 13 | A, B | A, and B the same act again | once, not twice |
| 14 | A, B | A says yes, B says no, neither after the other | as one key saying both |
| 14a | A, B | A says yes, B has seen it and says no | the same |
| 15 | A, B; B removed by a one-day request that still stands | B | no authority |
| 16 | A, B; B removed by a one-day request that no longer stands | B | is the person's |
| 17 | A, B; B revoked its own key and stated a moment after the act | B | stands |
| 17a | A, B; A revoked its own key and stated no moment | B | is the person's; A's own acts are void |
| 18 | the reader holds nothing that links B to anyone | B | waits |
| 18a | the same, beside a vote of the room | B | the act waits; the vote has its answer |

**Row 9a, where the model answers otherwise.** `check_acts_by_person.py` pins the model's answers (`TEXT_DIFFERS`) beside the text's. The model reads the list from every row the reader
holds, so a device that was added back by a row the act does not have in its past is the person's for the act. The text reads an eviction by what reaches the act and a place the act has in
its own past. So, over the world of row 9a, the model answers "stands" where the text says "no authority" for a leaving and for a moderation act, whether the act has the removal in its
past (`r9past`) or not (`r9old`), and for a vote and an acceptance that have the removal in their past (`r9past`). It answers as the text does for a vote and an acceptance beside the removal
(`r9old`), and for every act that names the new place (`r9`). Not adjusted here; reported.

And these whole stories, with two devices and no others:

| Story | What should happen |
|---|---|
| The first device is lost and silent | B asks, a day passes, A is off the person's list. B does everything in R1. The person keeps their name, rooms and duties. Each private room's list needs its own removal of A's room key. A private room that only A had joined is lost to B: the person is invited again |
| The second device is lost and silent | the same, the other way round |
| The lost device is in use by a thief | the one-day request doesn't go through, and the reader can say why |
| The lost device is switched on and nobody uses it | once it holds the request it falls silent; the waiting row cites its newest post, a day passes, and it comes off. One that keeps signing stays on, and the app says so |
| The thief asks for a device of their own | B objects, before or after the day, without naming the landing, and it doesn't go through |
| Only the lost device had a key in a private room | no other device of the person can remove it or join by it. The room removes the old seat by its own count, and then the person comes back by a new invitation, under a new room key. In a room of two nobody can do that, so it is a new room |
| The thief holds A and adds a device at the first head, beside B | B's own node, and everyone who acknowledged B, holds it void |
| The thief's side holds more than half | nothing gives the identity back; the person starts a new one |
| The owner's other device is away for the day, and the thief removes it | it is off the list until it comes back; it objects without naming the landing, and it is on the list again |
| Each device asks to remove the other | at most one goes through, and somebody is always left (D12b) |
| P and Q founded a room, P on a first phone. Q alone proposes Z, which takes both. P's other devices remove the lost phone, and the removal doesn't name the record | P and Q are the members and P keeps the duties; Z is not in |
| The lost phone had bound a node or an agent, and the removal doesn't reach the binding | it is nobody's until a live device binds it again |
| The first phone holds two keys of the list, the person's first key and one of its own; the second phone holds one | the list counts keys, so the first phone has two votes of three. Lost: the second phone takes off one, then the other, a day each, the second request on top of the first landing. Both asked at one head: neither goes. So an app puts one key on the list for each device; where the first key is on the phone, it is the phone's key |
| The first key is kept somewhere else, and the phone holds only its own | it and the other device take the lost phone's key off at once |
| A removal is undone | the device acts for the person again, and receives again once its node is bound; what was built on the removal is counted over the list as it now reads (D11b) |

## 8. Not settled

A waiting row states no time for the row it cites: a reader without that row goes by objections, and by rows that have the request in
their past, and an app signs an objection as soon as the person uses a phone that holds a
request to remove it.

After this release: a contact's private mark that puts them past a change.

A reader who acknowledged a change to a ROOM reads changes beside it as two versions that wait. That differs from D7 on purpose.

## 9. Where each part is modelled

| Part | Formal model | State |
|---|---|---|
| D1, D2, D4 (its no), D5, D6, D8, H3 for one request | `formal/two_path/TwoPathRows.tla` (Constitution), TLC | closes; has no cited row (D3), no yes of the target (D4) |
| D1, D2, D5, D7 and a thief, over many requests | `formal/self_roster/SelfRoster.tla` (Constitution), TLC | closes; takes one lone landing as settled, has no adding back |
| D1, D7 (with requests not in force), D11 by count, and a thief with the first key | `models/tla/DeviceList.tla`, TLC | closes: three devices and two new changes, 14,871 states; two devices and three, 269,656. Its plants are caught |
| D2 (not its day), D3, D4, D9, D11 by the one-day path, D11b, and rows 1 to 9c, 11 and 15 to 18 | the Constitution's `persons_devices.py` | agrees with an earlier text of this page. Rows 10, 11a, 11b, 12 to 14a and 18a aren't in it |
| R1 to R5, D9, F1 to F4, for rows already known to be in force | `proofs/Persons.lean` | 18 theorems, none left open, most of them close to the definitions. R6, R3b, D12, and rows 8c and 11a to 12a aren't there |
| R1 to R6 for every act in a room, E1 to E3 | `check_acts_by_person.py`, and the crate's `tests/acts_person.rs` over the same rows | agree |
| R3a, R3b, R3c, D7b, D7c, D9b, D10, D11 to D12c, D17 | `check_key_view.py`, `check_key_person.py`, `check_named_rows.py`, `check_removal_audience.py`, `check_device_list.py`, and the crate over the same rows | agree |
| agents and deputies, D13 | none of its own; the crate's older tables for agents still agree | to write, as cases in the kernel's model |
| H1, H2 | `proofs/Held.lean` in part | H1 to write |
