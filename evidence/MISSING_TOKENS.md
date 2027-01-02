# The refusal tokens no kernel function served (table `missing_tokens.tsv`)

One row for each of the 156 `missing` and 11 `untyped` tokens of `evidence/refusal_tokens.tsv` at the start of lane `lane-tokens-2` (167 rows). Each `sentence` is a quotation of the text at `rc26`, found there word for word. Sorted by class, then module.

## Counts by class

- `decided`: 38
- `partly`: 20
- `to_build`: 64
- `not_kernel`: 38
- `text_unclear`: 7

Total 167. The 38 `not_kernel` tokens moved to another layer in `refusal_judgments.tsv` (storage: the store's or the blob reader's; transport: Verify's wire and signature door; app: a person's surface). The count of the kernel's tokens fell from 264 to 226.

## Counts by module

- `decided`: seat 14, mls 4, root 4, audience 3, public_rooms 2, session 2, accord_halt 1, age 1, conferral 1, erasure 1, key_end 1, mailbox 1, moderation 1, signers 1, trust_rows 1
- `partly`: root 4, seat 4, signers 4, amendment 2, accord_halt 1, audience 1, blob 1, key_end 1, route 1, trust_rows 1
- `to_build`: census 14, admission 11, roomkey 7, review 5, root 5, row 5, new 4, erasure 3, mls 3, occurrence 2, onion 2, signers 2, stream 1
- `not_kernel`: storage 26, verify 9, app 3
- `text_unclear`: census 3, - 2, review 1, seat 1

## Served by this lane (part 2)

- `admission_halted`: `accord_halt::HaltState::admission_why`; `pauses` is one line of it.
- `key_record_out_of_window`: `key_end::well_formed_why`; `well_formed` is one line of it. Two crate words beside it: `end_not_after_start`, `signature_missing`.

Model: `models/causal_kernel/check_token_reasons.py`, scene `token_reasons.json`, test `tests/token_reasons.rs` (a mod of `tests/base.rs`), seven planted breaks in `tools/kernel_crate_plants.sh`.

The other `decided` rows outside `seat.rs`, `mls.rs` and `moderation.rs` are renames (the crate serves the refusal under its own word, which cannot change without changing an existing answer) or need a public typed answer that does not exist yet (`session::Nothing` is private to the fold: serving `session_claim_out_of_window` and `session_renewal_mismatch` needs a public per-claim function, a design left in `needs`). Those in the three files are designs in `needs`.

## The ten largest groups of `to_build`

Modules marked new have no EDGE_PATH line. Tokens are those of the table.

1. **Census and ballot shares and tallies** (14; `census`, new): one function `census::door`, asked a share, partial, composite or tally with the seats in force, answering the first refusal in the text's order.
2. **Admission of an action** (11; `admission`, new, CC 2.7.11): one function `admission::answer` over the capability, the count, the issuer's reach, the lease window and the owner row.
3. **Private-room row door** (8; `roomkey`, new; the model `roomkey.py node_row_check` exists): `roomkey::row_door`, the room key, its occurrence and binding, and the voice head of one room row.
4. **Root: genesis, recovery and the trust-root head** (8; `root`, EDGE_PATH A58): `root::attach_door` over a genesis bundle's rows and a lineage head.
5. **Row shape by family** (7; `signers`, G10): `signers::shape_door`, the bounds of one row by family (acks, shares, polarity, run kind, trusted-through count, key-record evidence).
6. **Action review** (5; `review`, new, CC 2.7.11): `review::standing`, asked an action and the review rows: approval, objection, discharge.
7. **Purge dwell** (3; `erasure`, G6): `erasure::purge_door`, beside `erasure::offered_again`.
8. **Leaf vouch** (3; `mls`, G2, A67): `mls::vouch_door` (in a file other lanes change).
9. **Key separation and occurrence** (4; `occurrence`, E19; `onion`): one function for 'this key is used for one purpose only' over a room binding, a hop key and an occurrence.
10. **Evidence reference and stream head** (2; new): `evidence::resolves` and `stream::head_is_producers`.

## Questions for the Constitution, word for word

- `purge_retraction_inadmissible`: CC 4.5.3 (The purge dwell) says 'A retraction the door cannot admit aborts the purge (`purge_retraction_inadmissible`).' What is a retraction here: a withdrawal of the purged row, a counted reversal of the steward purge notice, or another row? Which door refuses it and on what ground, does the abort hold at every node or only the node that refused it, and is the retraction round the 72-hour window in which it may be filed?
- `statement_no_role`: CC 2.6.1.11, step 1 lists a statement's `role` among what is read alone and names `statement_no_role`, but no sentence of the part says what the role of a statement of a genesis bundle is, where it is carried, or which roles it may state. Question for the Constitution, word for word: "CC 2.6.1.11 says each statement of a genesis bundle is read alone for its signature, its `typ`, its `kid`, its role and its `iat`, and names `statement_no_role`. What is the role of such a statement, in which header or payload member is it carried, which values may it take, and what makes a statement have none?"
- `ballot_partial_period_closed`: CC 3.1.3 `census:member:partial` says `ballot_partial_period_closed` "after the period's tally". The kernel reads no arrival order and no clock, so a partial held before the tally and one held after must get one answer. Is the partial not counted when the held `ballot:tally` row of that period does not name it (whichever was held first), or when the tally row is held at all, or when the period's end has passed? A period may hold more than one poll tally (one per `poll_id`): which tally closes the partial?
- `ballot_tally_duplicate_period`: CC 3.1.3 `ballot:tally:{poll_id}` concludes nothing under `ballot_tally_duplicate_period`. For a composite the text says "one per class and period". For a tally, which key is one per: (`poll_id`, period), or (room, `poll_id`, period), and are two tallies of different `poll_id` in one period allowed? Is the duplicate contested as a composite is (neither counts while they differ)?
- `census_partial_period_closed`: CC 3.1.3 `census:partial:{class}` is "not counted once the period's composite is held". The kernel reads no arrival order, so a partial held before the composite and one held after must get one answer. Does it mean: a partial that the held composite does not name as `partial_a` or `partial_b` is not counted, whichever row was held first? If not, what fact other than the order of arrival fixes it?
- `effect_untrusted_unacknowledged`: Which facts does a host hand in for 'an undeclared derivation' (does the host tell the kernel which arguments derive from untrusted input, or is that read from the row), and is the token one refusal with three details or three refusals?
- `membership_binding_ack_unresolved`: "CC 4.5.5 says a widening in a private room that seats a duty holder who holds every binding and no content key names that duty holder's act:ack receipt and waits for it. Which row says that a room seats such a duty holder: a duty named in the founding record, a seat of a duty that holds no key grant, or something else, and which duty does it hold?" The wait itself (a cited receipt not held) is a row wait like membership_acceptance_unresolved.

Also asked in `EDGE_PATH.md` section 5 (not repeated). Where the text gives no order between two refusals that hold at once, the row says so in `note`.
