# One member admits a person after a window, when every key of that person's seat is lost

Model: `seat.py` (`family_lone_reason`, `family_lone_landings`, `family_lone_state`, `lone_admit_secs`, `shape_word`) and `window.py`
(`FAMILY_WINDOWS["family_lone_admit"]`, `lone_admit_spec`, `lone_concluder`), checked by `check_family_lone_admit.py`. The rulings below are the
Constitution's of 2026-12-25 and replace the first draft of this page wherever they differ.

Text: CIRISConstitution `ee66f836`: CC 3.3.4 "A member whose keys are lost", CC 3.1.3.2 (proposal, acceptance, decline, withdrawal,
expiry, "Admission"), CC 3.3.6.4 (the window rows, "Who concludes", "The landing", "Recount", "The outcome"), CC 4.5.13 ("The clock of a
window", the policy row `family_lone_admit`), CC 3.1.3 (`window:{state}`, `objection:{state}`). Causal past, and each signer's own two
instants for the window. No node's clock is read. A line quoted in "" is the text's.

## 1. The rows, who signs, the sentence each rests on

| Row | Signed by | Rests on |
|---|---|---|
| Proposal `membership:proposal` for the family: one subject K, `expires_at` required, at most 30 days after `asserted_at`, the member role | a member (a person's live device) seated at the head it names; under `founder_only` a founder | "A member proposes the person" (3.3.4); "Under `founder_only` only a member that protocol counts opens it" (3.3.4) |
| Acceptance `membership:acceptance`, names the proposal in `refs.answers`, restates the role | K, or K's live device | "the person accepts by their own row" (3.3.4); "no quorum ... stands in for" the joiner's consent (3.1.3.2) |
| Held row `window:held`, names the proposal in `refs.target`, names no head, no `prev` | **the proposer alone**, by any live device of theirs | "The proposer holds the proposal by a `window:{state}` row" (3.3.4); the ruling of 2026-12-25 |
| Objection `objection:raised`, names the proposal in `refs.answers` | any other member, from any live device | "One objection by any other member, from any live device of theirs and before the landing, stops it" (3.3.4) |
| Landing `window:landed` or `window:refused`, `refs.target` the proposal, `refs.prev` its signer's own held row, `refs.also.cites` every row it counted | the proposer alone, by the same key that signed the held row | "The same key signs a ... landing" (3.3.6.4); "a landing seats the person" (3.3.4) |

A proposal's `expires_at` and the decline, withdrawal and expiry rules are the invitation's own (3.1.3.2). The text asks no proof that a
key is lost. A held row or a landing signed by another member than the proposer's person concludes nothing; so does a landing whose
signer is not the key that signed its held row, though both are the proposer's (two devices of one person are two keys).

## 2. When the landing seats the person: conditions in a fixed order

Answers: **Seats**, **Refused**, **Contested**, **Pending**, **Nothing(reason)** (the row concludes nothing, for every reader and every arrival order),
**Waits(row)**. The first line that holds is the answer. A landing is read over its own causal past, plus rows concurrent with it for line 8.

0. **A row named is not held** (the proposal, a head it names, the held row, the acceptance, the family's founding record, the one that tells the protocol): **Waits(that row)**.
1. **Not a lone admission of a person.** The proposal is not a `membership:proposal` of a family, names not exactly one subject, the subject is an agent or a node
   key, the role is not the member role (a proposal stating `founder` lands nothing by the window), or `expires_at` is missing, not after `asserted_at`, or more
   than 30 days later: **Nothing(not_a_proposal | invalid_expiry)**.
2. **Not opened by a member that counts.** The proposer is not a member seated at the head the proposal names, or the protocol is `founder_only` and
   the proposer is not a founder: **Nothing(not_a_proposal)**.
3. **K already a member** in the landing's past: **Nothing(already_member)**. ("A widening seats a key K not active in the group", 3.1.3.2.)
4. **The proposal fell.** The proposer withdrew it (in the landing's past): **Nothing(membership_proposal_expired)**.
   The proposer's seat ended by a counted removal or a resignation that is in the landing's past: **Nothing(proposer_gone)**
   ("A proposal whose proposer's seat ends before the landing falls", 3.3.4). The seat is the person's: one device out of the person's key roster ends nothing.
   A counted removal of the proposer CONCURRENT with the landing: the landing counts at its own head, and the person is not seated from the removal's head on
   (3.3.4: a row of the removed key concurrent with the removal "counts at its own head and is not in force from the removal's head on"): seated at a
   reader that does not hold the removal, **Nothing(proposer_gone)** at one that holds it.
5. **K's consent.** In the landing's past: no live acceptance of this proposal by K: **Nothing(no_acceptance)**; its role differs
   from the proposal's: **Nothing(membership_acceptance_mismatch)**; a live decline and no acceptance: **Nothing(membership_declined)**; a live acceptance and a
   live decline: **Nothing(membership_reply_conflict)**; the acceptance withdrawn by K: **Nothing(membership_acceptance_withdrawn)** (3.1.3.2 "Refusals").
6. **Expired.** The landing's `asserted_at` is not before the proposal's `expires_at`: **Nothing(membership_proposal_expired)**.
7. **Not the concluder.** The landing's signer is not the proposer's person, or is not seated at the head, or its `refs.prev` is not a `window:held` of this
   proposal by that same key: **Nothing(not_concluder)**.
8. **An objection stands.** One objection by a member other than the proposer's person, from any live device of that member, that does not have the landing in
   its past: **Refused** at once, with no window ("One objection by any other member"). A withdrawn objection still stops that proposal. A landing stating `refused`
   stands. A landing stating `landed` with an objection in its past concludes nothing; with one concurrent to it, it is counted again with it, so the landing does
   not stand and the proposal is **Contested**. K is not seated either way. A row of another member that is no objection stops nothing. An objection names one
   proposal and stops that one.
9. **The window has not run.** The landing's `asserted_at` less its held row's `asserted_at` is under the window's length (section 6), or either is missing:
   **Pending**; a landing that states `landed` concludes nothing.
10. Otherwise **Seats**: K holds the member seat the landing gives.

Where line 5 and line 8 both hold the first wins. A refusal by objection beats a wait for the window; a missing acceptance beats an objection.

## 3. What the landing is afterwards

- A seated K is a member for every row that has the landing in its past. The lone admission "ends no seat" (3.3.4): the lost key's seat stays until a count removes it.
- **The landing is a roster head** (ruling 1): a counted row that names it counts the person; one that names the earlier head does not, and the two are tips,
  the roster at several heads being the fold of the tips.
- **A later ordinary count** reads the members at the head it names. A removal that names the landing counts K in the base and as a voice; one that names the earlier
  head does not. The floor of two voices and the target's own signature as no voice are unchanged. So in a family of A and a lost X, after the landing K and A
  together remove X (naming the landing); A alone removes nobody.
- Several proposals for one person are allowed; the person is seated once (the member seat is a set), whichever landing, and a landing that has the first in its past
  concludes nothing (`already_member`).

## 4. Rows concurrent with the landing

| Row | What the text states | Reading |
|---|---|---|
| An objection | "An answer concurrent with a landing is counted again with it, and an answer that has the landing in its past counts for nothing" (4.5.13) | concurrent objection counts again, landing does not stand, K not seated, shown contested; a later one that names the landing changes nothing |
| An objection withdrawn by its signer | ruling 2 | still stops that proposal |
| A counted removal of the proposer | ruling 3 | in the landing's past: the proposal falls; concurrent: not seated for a reader that holds the removal |
| A resignation of the proposer | ruling 3 (CC, 2026-12-25) | in the landing's past: the proposal falls (case 17); concurrent: "A resignation of the proposer concurrent with the landing changes nothing": the landing stands and the person is seated (case 58) |
| K's decline, or K's withdrawal of the acceptance | "A widening is judged over its own causal past" | a concurrent reply is not in the landing's past, so it seats |
| A second lone admission, same K | ruling 5 | K seated once; an objection to one proposal stops that proposal only |
| A counted family admission of K at the same head | "Admission to a family ... is two consents" | both stand; K is one seat |
| A counted removal at the same head, not of the proposer | "A removal ... binds by causal past" | stands; K seated beside it; the two are tips |

## 5. The policy word

The acts row is `admit member family  cosigned_act|family_lone_admit  row` (the pinned table still reads `cosigned_act fixed`; seat.py `RULED_CELLS` holds the
ruled row until the policy re-pin). A choice row takes the word the row states, or where it states none its shape's.
- A counted family admission of a member that states **no word** is read as `cosigned_act`, as `shape_word` already reads a community's: counted under the family's
  protocol. A stated `cosigned_act` is read the same. Any other stated word (`community_invite`, `moderation_action`) concludes nothing.
- A counted row that **states `family_lone_admit`** seats nobody by its signatures, whatever it carries: the word is the window's. The window lands through the
  landing of section 2, which is no counted row.
- The word of a landing is never stated by a row: a landing is read by its shape (`window:landed` of a family's proposal).

## 6. What the caller supplies

- Nothing about the window. Each row's own `asserted_at` (the held row's, the landing's, the proposal's `expires_at`) is read from the rows.
- The window's length is the policy member `lone_admit_window_secs` of the family's roster version in force at the head the proposal names (the founding record,
  or the newest record change in that head's past; the rows state it). Absent, not a number, or under 259 200 (72 h): 259 200. A longer figure is kept. Where several versions of the record stand together at the head (a fork of it) and differ, the LONGEST window any states is the length: a fork never gives a shorter window than either branch (an unstated one is the floor).
- The family's protocol and founders come from its founding record and later records at the proposal's head. Not held: Waits.
- A client's `now` is read by no landing.
- Nothing unstated gives Seats. Missing instants give Pending, a missing row Waits, an unreadable role Nothing.

## 7. Cases (hand-derived). Family A, B, C, X; K is the person; W = 259 200 s; heads are the proposal's unless said

Cases marked * differ from the first draft of this page, or are new.

| # | World | Answer | Rests on |
|---|---|---|---|
| 1 | Members A, X; A proposes K; K accepts; A holds at 0 and lands at 4 days; none object | Seats | 3.3.4 |
| 2 | Same, landing at W-1 | Pending | "at least the window's length" |
| 3 | Same, landing at exactly W | Seats | "at least" |
| 4 | Held row states no instant | Pending | "With either instant missing it has not elapsed" |
| 5 | Landing states no instant | Pending | same |
| 6 | No acceptance by K | Nothing(no_acceptance) | "two consents, never one" |
| 7 | Acceptance restates another role | Nothing(membership_acceptance_mismatch) | Admission (1) |
| 8 | Members A, X; X objects before landing | Refused | "One objection by any other member" |
| 9 | Members A, B, C, X; B alone objects (one of three others) | Refused | "stops it", not a majority |
| 10 | A's other device objects | Seats | the proposer's person is no other |
| 11 | B signs a held row of its own, an assent and a chat message, no objection | Seats | "A row of another member that is no objection does not stop it" |
| 12 | An outsider, or K itself, objects | Seats | "any other member" |
| 13 | B's objection names the landing | Seats | "an answer that has the landing in its past counts for nothing" |
| 14 | B's objection concurrent with the landing | Contested, K not seated | 4.5.13; "Recount" |
| 15* | B objects, then withdraws it before the landing | Refused | ruling 2 (stated: a withdrawn objection still stops it) |
| 16 | B and C remove A (counted, two voices); landing has the removal in its past | Nothing(proposer_gone) | "falls" |
| 17 | A resigns, resignation in the landing's past | Nothing(proposer_gone) | "A resignation is an end that names the head it acts from" |
| 18a* | A's removal is concurrent with the landing; the reader does not hold the removal | Seats | ruling 3 |
| 18b* | The same; the reader holds the removal | Nothing(proposer_gone); K not a member | ruling 3 |
| 19 | The proposal signed by a device of A that is then revoked; A lands | Seats | the seat is the person's |
| 20 | `founder_only`; proposer is not a founder | Nothing(not_a_proposal) | "only a member that protocol counts opens it" |
| 21 | `founder_only`; founder A proposes, nobody objects | Seats | same |
| 22 | `founder_only`; founder proposes, plain member B objects | Refused | "any other member" |
| 23 | K's decline in the landing's past, no acceptance | Nothing(membership_declined) | "terminal `membership_declined`" |
| 24 | K accepted and declined, neither withdrawn | Nothing(membership_reply_conflict) | same |
| 25 | K accepted, then withdrew the acceptance, no decline | Nothing(membership_acceptance_withdrawn) | same list |
| 26 | K's decline concurrent with the landing | Seats | "judged over its own causal past" |
| 27 | A withdraws the proposal before the landing | Nothing(membership_proposal_expired) | "a withdrawn proposal counts as expired" |
| 28 | Landing signed at or after `expires_at` | Nothing(membership_proposal_expired) | Admission (4) |
| 29 | Proposal states no `expires_at` | Nothing(invalid_expiry) | "REQUIRED on a proposal" |
| 30 | K is already a member at the head | Nothing(already_member) | "not active in the group" |
| 31* | B proposed K again (P2) and landed it with L1 (A's) in its past | Nothing(already_member); K seated by L1 | same |
| 32* | L1 (A's proposal) and L2 (B's proposal) concurrent, same K, no objection | Seats, one seat | ruling 5 |
| 33 | A signs the held row, B signs the landing | Nothing(not_concluder) | 3.3.6.4 "by the landing's own signer" |
| 34* | The landing's signer B was removed at the proposal's head; B signs held row and landing of A's proposal | Nothing(not_concluder) | ruling 4 |
| 35 | Counted admission of K signed by A and B, no word, K accepted | Seats by count | 5: `cosigned_act` |
| 36 | Counted admission of K states `family_lone_admit`, signed by every member | Nothing | 5: the word is the window's |
| 37 | Counted admission states `community_invite` | Nothing | 5 |
| 38 | A, X, K after landing; A alone removes X | Nothing (floor of two) | 4.5.13 |
| 39 | Same; A and K remove X, naming the landing | X removed | the landing is the head |
| 40 | Same; A and K remove X, naming only the earlier head | Nothing | K is no member at that head |
| 41 | Subject K is an agent key | Nothing(not_a_proposal) | the agent seat is `cosigned_act`, fixed (4.5.4) |
| 42* | Proposal's role is `founder` | Nothing(not_a_proposal) | ruling 6 |
| 43* | Family record states 10 days; landing at 5 days; and at 10 days | Pending; Seats | the family's own member |
| 44* | Family record states 24 h; landing at 24 h; and at 72 h | Pending; Seats | "never shorter" |
| 45* | Family states 31 days; proposal `expires_at` 30 days after: landing at 30 days and at 31 days | Nothing(membership_proposal_expired) both | ruling 7: line 6 before 9 |
| 46 | Landing names a proposal not held | Waits(proposal) | "A RETRYABLE reason waits for the row it names" |
| 47 | Founding record not held, protocol unread | Waits(founding record) | the protocol is read from the record |
| 48* | A's second device signs the held row and the landing | Seats | ruling 4: any live device |
| 49* | The held row by A's second device, the landing by A | Nothing(not_concluder) | ruling 4: the same key |
| 50* | B signs a held row and a landing of A's proposal | Nothing(not_concluder) | ruling 4: the proposer alone |
| 51* | B signs the held row, A the landing naming it | Nothing(not_concluder) | same |
| 52* | The record states a non-number; and a number under 72 h | Pending at 5 days; Pending at the stated number; Seats at 72 h | ruling 8 |
| 53* | A record change states 10 days; one proposal names the change's head, one the earlier head | 10 days; 72 h | ruling 8: the version at the head |
| 54* | Two proposals for K by A; X objects to the first only; A lands both | first Refused, second Seats; K one seat | ruling 5 |
| 54b* | The same, only the second landed and the reader holds it | first Nothing(already_member) (line 3 before line 8), second Seats | ruling 5; the order of the lines |

Cases added with the review of 2026-12-25 (the others of the person):
- 59 the proposal signed by A's second device, an objection from A's member key: the proposer's person is no other member: Seats; 60 the same proposal, an objection from B: Refused.
- 61, 62 two versions of the record at the head, 10 days and 20 days: the landing at 12 days is Pending, at 20 days Seats (the longest).
- 63 a landing contested by a concurrent objection is no roster head: a removal of X by A and C naming the earlier head, with the landing in its past, counts. 68 a second landing of an
  already seated person (a line of the page against it) is no head either: a removal naming the first landing counts.
- 64 K resigns after the landing: no longer a member (the resignation of a person the landing seated concludes: the landing is the seat it ends); 65 K is removed by two voices with the
  landing in the past: out; 66 K resigns and is admitted again by an ordinary count: a member; 67 K withdraws the acceptance after the landing: the landing stands and K stays ("A growth
  already admitted is never re-judged"; a widening is judged over its own causal past, 3.1.3.2).

Further cases the check carries: 8b (an objection and no landing: Refused), 8c (an objection beats the window: Refused with the landing at 0), 9b (a landing stating
`landed` over an objection concludes nothing: Refused), 40b (a removal naming the earlier head with the landing in its past still counts K at the earlier head's
roster: Nothing), 55 (the landing signed by A's second device, a removal of A beside it: not seated), 56 (a removal of A after the landing, with the landing in its past:
K stays), 57 (a removal of another member beside the landing: both stand), 58 (the proposer's resignation beside the landing: changes nothing, Seats).

## 8. Planted breaks the check catches

Each is a switch (`MUT`) in the model and changes at least one case. The first 23 are the draft's; the last are one for each ruling.

1. one objection of several is not enough (a majority is asked) `objection_majority`;  2. no window (a landing at once seats) `window_default_short`;  3. no acceptance needed `acceptance_unread`;
4. the proposer's seat ended before the landing and it still seats `proposer_end_unread`;  5. any member opens it under `founder_only` `any_member_opens`;
6. the lone admission ends an old seat `lone_ends_old_seat`;  7. an objection that has the landing in its past still stops it `lone_late_objection_counts`;
8. an objection concurrent with the landing is not counted again `lone_concurrent_unread`;  9. the proposer's other device counts as an objection `proposer_objects`;
10. an assent of another member stops it `assent_objects`;  11. the window shorter than 72 h is kept `window_floor_unread`;  12. a missing instant reads as passed `lone_missing_instant_passed`;
13. the landing signer differs from the held row's signer and still seats `lone_landing_signer_free`;  14. a counted row stating `family_lone_admit` seats by its signatures `lone_word_counts`;
15. a counted family admission with no word concludes nothing `family_word_required`;  16. a decline in the landing's past is ignored `decline_unread`;
17. the acceptance restating another role is accepted `acceptance_role_unread`;  18. a landing at or after `expires_at` seats `expiry_unread`;
19. a second landing of an already seated K seats again `second_landing_seats`;  20. K counted in a removal that names the earlier head `lone_landing_all_heads`;
21. a removal of the lost seat on one voice after the landing `family_floor_unread`;  22. a missing row reads as no row (not Waits) `lone_waits_unread`;  23. an agent subject seats `agent_subject_seats`.
Rulings: 1 the landing is no head `landing_head_unread`;  2 a withdrawn objection no longer stops `lone_objection_withdrawal_read`;
3 a removal of the proposer concurrent with the landing changes nothing `lone_beside_removal_unread`, the landing's signer read by key `lone_signer_by_key`, and a concurrent resignation read like a concurrent removal `lone_beside_resignation`, the others left out by the signing key alone `lone_exclusion_by_key` (the proposer's person is no other member, whichever key signed);
4 any member holds and lands `any_member_concludes`, and the proposer's seat read by key `lone_proposer_by_key`;
5 an objection stops every proposal for the person `lone_objection_any_proposal`;  6 the founder role seats `role_unread`;
7 a window longer than the proposal's end lands past `expiry_unread` (case 45);
8 the window read from the founding record alone `window_founding_record_only`, the newest version whatever the head `window_version_unheaded`, versions that differ read as the floor `window_versions_floor`;
and: a landing in force by the window's outcome alone `lone_force_outcome_only` (read with `landed_removal_bars`, case 63, 68), the person's own resignation after the landing ending nothing `lone_resignation_unread` (case 64).

## 9. The Constitution's answers (CC, 2026-12-25)

The questions the first draft left open, answered:

1. **The head of a family's landing.** The landing that seats the person is a roster head. A counted row that names it counts the person; one naming the earlier head
   does not, and the two are tips.
2. **A withdrawn objection.** A withdrawn objection still stops that proposal.
3. **The proposer's end and the landing.** The proposer's seat ended (a counted removal or a resignation) in the landing's past: the proposal falls. A counted removal of the
   proposer concurrent with the landing: the person is not seated from that removal's head on (a row of the removed key concurrent with the removal "counts at its own head
   and is not in force from the removal's head on", CC 3.3.4). A resignation of the proposer concurrent with the landing changes nothing: the landing stands and the person is seated (CC 3.3.4: "A resignation of the proposer concurrent with the landing changes nothing"); one in the landing's past still makes the proposal fall.
4. **Who holds and lands.** The proposer alone, by any live device of theirs, signs the held row and the landing. A held row or a landing by another member concludes nothing.
   The landing's signer and its held row's signer are the same key (CC 3.3.6.4).
5. **Several proposals for one person.** Allowed. An objection stops only the proposal it names. The person is seated once.
6. **The role.** The member seat only; a proposal stating role `founder` lands nothing by the window.
7. **The window and the proposal's end.** Both limits hold: the window, and the landing before the proposal's `expires_at`.
8. **Where the family states its window.** The policy member `lone_admit_window_secs` of the family's roster version in force at the head the proposal names. Absent,
   not a number, or under 259 200 it reads as 259 200. The rows state it; the caller supplies nothing.
