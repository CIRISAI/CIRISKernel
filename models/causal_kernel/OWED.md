# What a person owes, and which key is owed which epoch

The rules page for `epoch::grants_owed` (B53) and `owed::owed` (E52) (model `owed.py`, check `check_owed.py`, fixture
`owed.json`). Lines E52 and B53 of `EDGE_PATH.md`, group G9. Text read at `origin/rc26`: CC 4.4.3.16, CC 3.3.2, CC 4.4.3.22,
CC 3.2 (`archive_mode`), CC 5.4.6 ("An occurrence follows its bindings"), CC 3.3.6.4, CC 3.1.3.2; the constants table
(`constants.tsv`). Every quotation below was checked to occur once at `rc26`.

Two questions, one function each.

1. **Which epochs is a live key owed** (`epoch::grants_owed`): asked a minter's mint rows, the voices seated in the room with
   their live keys, and the keys asked about, it answers for each key the epochs it is owed, or why it is owed none.
2. **What does a person owe** (`owed::owed`): ONE answer with named parts, each part asking the function that answers it.

## 1. Which epochs a key is owed (B53)

The rows: the grant rows `key_grant:epoch:v1` of one room that a host holds, each with its minter, epoch, `recipient_key`, its
signer, whether it concluded (`key_grant::concludes`), whether it waits on a row not held, and the instant it states. The roster:
the voices seated in the room, each with its live keys, read through the one reading of a person's keys and voices
(`seat::person_keys`).

1. **What a mint is, which epoch is current, when a rotation is due** are `epoch::mints`, `epoch::current` and
   `epoch::rotation_due` (0.5.2 to 0.16.2). Not read again here. "A minter's current epoch key is that of its greatest epoch of
   which the minter, or an entitled key, signed a row." A key is entitled where it is a live key of a seated voice.
2. **Only the minter grants its own epochs.** "Only the minter grants its own epochs." The answer is the minter's. A holder's
   forward is a permission: "A voice that holds a concluded grant of a key MAY wrap that key to another key of its own voice." It is
   no duty, so it is not built ([Differences](#differences-from-the-hosts)). A forward that concluded is a row of the mint and
   reaches the key it names.
3. **A key that holds an epoch is not granted it again.** "No epoch is wrapped again to a key that already holds it." A key holds an
   epoch where a concluding row of the mint names it in `recipient_key` ("A mint reached a key exactly when a row of the mint names
   that key in `recipient_key`"). A row that concluded nothing reaches nothing: "A grant whose signer is not its sealer is admitted and
   concludes nothing, `key_grant_signer_not_sealer`." So a member's grant that concluded nothing reaches nothing and hides nothing.
   A row that waits is no conclusion yet ("A reader that has not finished a chain waits and reads on, and it never refuses a chain for
   its length"): the key is not owed that epoch again while its row waits, and the row is named.
4. **A member's new device is owed every epoch its voice holds.** "A member's new device at those scopes is granted every epoch that
   member's other devices already hold, by the minter's receive doors and sweep." A voice holds an epoch through another of its live
   keys that holds it, or through the minter's own key where the minter is a key of that voice (or is the voice's name).
5. **A new member is owed the current epoch, and no earlier one.** "A new member at those scopes is granted the current epoch's key
   when a minter's roster gains them, with no content write, and no earlier epoch's." The current epoch is owed to every live
   key that lacks it, whatever else its voice holds (O2, answered as built).
6. **A rotation first.** "Where a rotation is due, the minter rotates at that instant and wraps the new epoch to every current
   member." While a rotation of the current epoch is due ("A rotation is due at a minter when its current epoch key was wrapped to a
   device that is not entitled at the minter's head"), a key that holds none of it is owed none of it: the answer says `rotate`, and
   the minter mints the next epoch (`epoch::next_epoch`) to every live key. A key whose voice already holds the epoch is still owed it.
7. **How far back.** "`rotate-forward` (default; 30-day window): honest holders MUST delete past-epoch content keys, the epoch DEKs and
   `K_record_id` / `K_symbol`, after the window." The constants table has the window: `epoch_key_retention_secs`, 30 days. A minter
   holds no key for an epoch past the window, so none is owed. The minter's current epoch is not a past epoch: it is kept whatever its
   age. Under `retain` every epoch is kept. The window is counted from the first row of the mint of the epoch that follows, which is when the key became a past epoch's (O1, derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it (#328)). The epoch that follows is the next greater epoch of the minter's mints of the room; an epoch with none is the newest and is kept. Counted from its own mint, a key of an epoch that ran longer than the window would be deleted at the instant of the rotation, and a member who was away could not read what was written just before it. Before this the window was counted from the key's own mint. It is "after the window": a key exactly thirty days past is kept. Cases whose answer changed: the three window cases (the second epoch now carries the age), and "the window counts from the first row of the mint" (now of the mint that follows).
8. **A key that is not a live key of its voice, or a voice that is not seated, is owed nothing.** "A row whose `recipient_key` is not
   a live key of that voice in the row's causal past concludes nothing, `key_grant_key_not_of_voice`." "A row whose `sub` is not a
   seated voice of the room it is placed at concludes nothing, `key_grant_recipient_not_seat`." A grant to either would conclude
   nothing, so none is owed and the answer names the token.
9. **The minter's own key** is owed nothing (it minted the epochs). A minter that holds no epoch key grants nothing.
10. **Order.** The answers come in (voice, key) order, each pair once; the epochs of an answer ascend. No order of arrival is read.

The answer for each key: `Owed(epochs)`, or `Nothing(why)` where `why` is `key_grant_recipient_not_seat`,
`key_grant_key_not_of_voice`, `minter`, `no_mint`, `holds`, `waits`, `rotation_first` or `no_earlier`. With it: `rotate` (a rotation of
the current mint is due), `current` (the current epoch) and `waits` (the ids of waiting rows).

### The bound on a pass

Edge grants at most 256 keys a pass. **That is the host's pacing.** `constants.tsv` has no row for a bound on grants (its only epoch
row is `epoch_key_retention_secs`). The kernel answers every key owed; the host takes as many as it likes and asks again.

## 2. What a person owes (E52)

What Persist's `owed_by` lists, sorted by the text:

| part | what it is | whose |
|---|---|---|
| `device_list` | the rows of the person's device list a peer is owed (CC 3.3.6.4 "Who is owed a change of the roster") | the kernel's: `seat::device_list_owed`. The answer carries it as the host asked it (that function reads the whole concluded set, so it is asked once) |
| `occurrences` | a row to sign for each contact and device not held | the kernel's: CC 5.4.6 |
| `epoch_grants` | the epoch grants | the kernel's: `epoch::grants_owed`, asked for each minter and each room |
| `bindings` | a binding of each of the person's nodes addressed to each accepted contact, unless held (O5) | the kernel's: `owed::bindings_owed`, from the person's live nodes, the accepted contacts and the bindings held |
| invitation seals | an invitation sealed to each live device of the invitee | **the host's; not built.** "An invitation is sealed to a key the inviter already holds" (one key, not each device); "The envelope is no family and adds no member to any row: it holds rows that exist", so no row says whether it was sent |
| room seats | a voice has fewer live room keys than the person has devices | **the host's; not built.** "The choice for each device there is whether the device makes a room key." A device that makes none owes nothing |

### Occurrences (CC 5.4.6)

"The owner's nodes sign one occurrence row of each device at each cohort where a binding of any node the owner owns is placed, and one
at `self` always." "That is each group the owner re-signed a binding at and each contact a binding was addressed to, so each of a
person's devices is held wherever one of them is placed." "Where a binding is addressed to a contact, the occurrence it yields is
addressed to that contact."

1. For each place a live binding is addressed to (a contact, or a group the owner re-signed a binding at) and each live device, one
   occurrence is owed at that place, unless one is held. The place and the device are both in the key.
   A device that came after the contact is owed to it as an earlier one is (O5, derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it (#328)): "each device" has no date in it. The function reads every live device at every place, so a later device is owed to each earlier contact (the case "a device that came after the contact is owed to it as an earlier one is").
2. The one at `self` is the device's seat on the list; it is the seat lane's, not a duty here.

### Bindings (O5)

Each of the person's live nodes owes each accepted contact a binding of it addressed to that contact, unless one is held (`owed::bindings_owed`; derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it (#328)). A node that came after the contact owes it as an earlier one does: "each device" has no date in it, and a contact's node shows its address "only to a node of a person its own person has said yes to", so it must learn that the new node is that person's. The answer is by contact then node and does not depend on the order the facts are handed in. Before this the part was the host's (not built). The host states the person's live nodes (`seat::nodes_of`), the accepted contacts and the bindings held; a binding held but not whole is not told apart here.
3. **A half-voiced row** is waited on: an occurrence is the person's row and "A row that lacks it waits for it" (the device's own
   statement), so a row held but not whole is named and not owed twice.
4. The row cites the person's least binding to the place (one row each; "the least" only so the answer does not depend on arrival).
5. It needs the device's own voice, except the first key's (the person signs alone).
6. **The first key** (the roster's genesis key) carries a row only where it has its own pair row. As built, the text does not say.
7. Ended contacts: a place is stated from live bindings only (`seat::live_owner`, with `contact_end` for the end); an ended contact has
   none, so nothing is owed for it.

## Facts a host states

The grant rows and what each says (`concluded`, `waits`, instant); the roster of voices and live keys; the keys asked; the archive
mode (`rotate-forward` or `retain`) and `now`; the devices and the places; the occurrences held (whole or half); the ids
`seat::device_list_owed` gave.

## What the kernel does not decide

- Who signs a grant, and the bytes: the wrap, the KEM key, `wrap_algorithm`.
- How many grants a pass makes (256 at Edge) and when it runs.
- What the host already sent and has not yet read (Edge's pending grants; the invitation envelopes): they are no row.
- The scheduled rotation ("or when a scheduled rotation has fallen due"): the text states no schedule.
- A room the kernel cannot judge (rivals): the host's failure report.
- The acceptances owed for duty seats (an adult's acceptance of a conferred seat): **another lane's.** The named place is `owed::Owed`:
  its doc says that a part `acceptances` is added there by that lane. Nothing of it is built here.
- Whether a key grant concludes for a person seated in a private room by a device that is not their first key: another lane looks at
  it. `key_grant::concludes` is not changed. The cases here that meet that world: "a private room: a voice's further key is owed the
  epoch its first key holds" and "a minter named under its voice" (both take `concluded` as the host states it).

## The hosts' cases, one by one

**Persist, `owed_by`** (`tests/ask_addressed_occurrence.rs`, and three others that call it). Case = a case of `check_owed.py` with the
same answer; host = stays Persist's (the part is not the text's, or not a function of rows); difference = a sentence of the text decides
otherwise.

| Persist test | here |
|---|---|
| `a_later_device_owes_its_occurrence_to_each_earlier_contact` | case: "a later device owes its occurrence to each earlier contact", "once held, nothing is owed", "no contact, nothing is owed" |
| `the_first_keys_pair_row_is_owed_to_each_contact` | case: "the first key with its pair row is owed it ...", "the first key with no pair row is owed none" |
| `a_later_member_or_device_is_owed_the_epoch_grant` | case: "a new member is owed the current epoch", "a member's new device ...", "a holder's forward that concluded reaches the key it names", "another minter's mint is no mint of this one" (a member that holds the mint owes no other member: the minter alone grants). The holder's forward duty it also tests: difference 4 |
| `the_holder_duty_follows_the_one_switch` | difference 4 (the text says MAY) |
| `a_new_member_is_owed_only_the_current_epoch` | case: "a new member is owed the current epoch only; a member's new device every epoch its other key holds" |
| `a_removal_closes_the_newest_epoch` | case: "a removal closes the newest epoch ...", "a removal elsewhere: a member's new device is still owed what its other key holds" |
| `two_let_in_at_once` | case (the rows it makes conclude nothing are rows with `concluded` false): "the minter's own row that concluded nothing reaches nobody". The heads are the concluding reading's (`key_grant::concludes`), not changed here |
| `a_waiting_grant_is_not_owed_again` | case: "a grant row that waits is not owed again" |
| `a_members_grant_of_the_mint_reaches_nothing_and_hides_nothing` | case: "a member's grant of the mint that concluded nothing reaches nothing and hides nothing" |
| `a_private_voices_further_key_is_owed_the_epoch_grant` | case: "a private room: a voice's further key is owed the epoch its first key holds". Its forward by the voice: difference 4. Meets the lane that reads whether a grant concludes for a person seated by a device that is not their first key |
| `a_later_invitee_device_is_owed_the_seal`, `an_invitee_with_only_its_first_key_is_owed_the_seal`, `the_first_key_removed_gives_no_room_key` | host: invitation seals |
| `a_founder_voice_owes_a_room_seat`, `a_voice_with_fewer_room_keys_than_devices_owes_a_seat` | host: room seats |
| `a_node_owes_its_binding_to_each_accepted_contact` | case: "a node of a person owes a binding to each contact, whichever came first" (O5) |
| `a_second_devices_binding_is_waited_on_not_owed_again` (and `contact_removal.rs`) | host: a binding held but not whole is the host's wait; the kernel says only that a binding held is not owed again |
| `a_waiting_voice_roster_does_not_fail_the_read`, `a_room_with_rivals_does_not_fail_the_read`, `voice_of_issuer.rs`, `ask_trusted_unheld.rs` | host: what a read waits on or cannot judge. The kernel is handed the roster and the rows |
| `owed_by_costs_linearly_in_the_grants` | host: the cost of Persist's directory reads |

**Edge, `voice_room` and `grant_key`.**

| Edge branch | here |
|---|---|
| this device minted nothing (`OwnSummary::of` is `None`) | case: "a minter that holds no epoch key grants nothing" |
| the room read or the reach read waits; the signer's roster is not held; a key has no X-Wing key or no roster head held; the wrap fails | host: each is a read or bytes, and is read again later |
| a key is settled until the device mints again (`settle`) | host: a cache of answers; the kernel answers from the rows each time |
| the voice's other keys hold it, and for its own voice every epoch of this device | cases: "the minter's own voice: a new key is owed every epoch, its first key none", "a minter named under its voice ...", "a member's new device ..." |
| this device's current epoch goes to every key that gains it, whatever its voice holds | case: "the current epoch is owed to a key whose voice holds only earlier epochs"; but not while a rotation is due (difference 1) |
| a key held only by earlier-shape grants is granted again | difference 3 |
| the epoch is not the voice's (`EPOCH_NOT_THE_VOICES`) | the answer: the epoch is not in the key's list |
| not live: past the archive window (`EPOCH_PAST_WINDOW`) | cases: the window cases (O1: counted from the mint that follows), "retain keeps every epoch", "the newest epoch is kept whatever its age" |
| the key already holds it (`EPOCH_HELD`) | case: "the mint reached everyone: nothing is owed" (`holds`) |
| granted and its row not read yet (pending); at most 256 a pass; the pending table is full | host: the host's own record of what it sent, and its pacing (no row of the constants table) |

## Differences from the hosts

The text wins. For each, the sentence.

1. **Edge grants the minter's current epoch when a rotation is due (no check); Persist does not.** The kernel follows Persist:
   "Where a rotation is due, the minter rotates at that instant and wraps the new epoch to every current member."
2. **Persist has no archive window; Edge does.** The kernel follows Edge: "honest holders MUST delete past-epoch content keys ... after
   the window."
3. **Edge grants an epoch the key held in the earlier shape (no `recipient_key`), even when neither rule gives it.** The text: "A row
   with no `recipient_key` is refused, `edition2_payload_invalid`." A row of that shape reaches nobody, so the key is owed by the
   rules above and by no other. Not built; Edge's compatibility.
4. **Persist lists the holder's forward as a duty of the holder's voice.** The text says "MAY". The kernel names no forward. The minter
   owes the key in any case (rule 4).
5. **Persist's occurrence duty covers contacts only.** The text adds each group the owner re-signed a binding at. The kernel's place is
   either.
6. **Persist's room seat** is a duty with no sentence (the device chooses). Not built.
7. **Persist's addressed bindings and invitation seals** are read as duties; the text does not say so. Not built.

## Asked of the Constitution

Word for word. Answered on 2027-01-02 (CIRISConstitution#338; the steward may overturn any, #328). The mark of a derived answer is in rules 7 and the bindings section above, once each.

1. "CC 3.2 says honest holders delete past-epoch content keys after the window. Is the window counted from the instant the epoch was
   minted, or from the instant the next epoch began?" Answered (O1): from the first row of the mint of the epoch that follows; see rule 7.
2. "CC 4.4.3.16 says a new member is granted the current epoch's key and no earlier epoch's. Is the current epoch also owed to a live key
   whose voice already holds an earlier epoch of the minter but not the current one?" Answered as built, 2027-01-02 (CIRISConstitution#338; the steward may overturn it, #328) (O2): yes, as built.
3. "CC 4.4.3.16 says a rotation is due when 'a scheduled rotation has fallen due'. Which row states the schedule?" Answered as built, 2027-01-02 (CIRISConstitution#338; the steward may overturn it, #328) (O3): as built; no schedule is read.
4. "CC 5.4.6 says the owner's nodes sign one occurrence row of each device at each contact a binding was addressed to. Does the person's
   first key, which is the roster's genesis key, carry one when it has no pair row?" Answered as built, 2027-01-02 (CIRISConstitution#338; the steward may overturn it, #328) (O4): as built, it does not.
5. "CC 5.4.6 says each contact a binding was addressed to is owed the occurrences. Does each of a person's nodes owe its own binding
   addressed to each contact the person accepted, when the node came after the contact?" Answered (O5): yes, both the later device's occurrence and the later node's binding; see the occurrences rule 1 and the bindings section.
6. "CC 3.1.3.2 says an invitation to a private room is sealed and nobody signs it. Is it sealed to each live device of the invitee, or to
   one key?" Answered as built, 2027-01-02 (CIRISConstitution#338; the steward may overturn it, #328) (O6): as built; the seal stays the host's (the envelope is no row).

## Checks

`check_owed.py`: 57 cases (grants, occurrences and the whole answer), each read with the rows and the keys asked in
both orders, and 34 planted breaks, each of which must change a named case.
