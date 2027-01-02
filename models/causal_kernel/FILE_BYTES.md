# File bytes: what a file row carries, the receipt a node signs, the pulls it owes (rules page)

Status: the model is in `blob.py` (the functions named below), its check is `check_file_bytes.py`, the scene file is `crates/ciris-kernel/tests/fixtures/file_bytes.json`, and the crate functions are in `crates/ciris-kernel/src/blob.rs`.

A quotation is word for word from the Constitution's branch `rc26`, directory `constitution/`, with its CC number. Only the bold and italic marks of the source are left out. Where the text does not settle a point, no rule is invented: the answer is one that concludes nothing or waits, it is marked "as built, the text does not say", and the point is written as a question in section 6.

Hosts (Persist the store, Edge the transport) ask; the kernel answers from the rows and the facts a host states. It has no clock, no store, no network and no key, so it signs nothing: the host signs what section 3 says is due.

## 1. Does a file row carry its bytes rightly (E10)

**F1. A small file carries its bytes and a larger one does not.**
- "A file whose whole size, `size`, is at most 16,384 bytes MUST carry `bytes`, and a larger one MUST NOT." (CC 3.1.3.4)
- "A file of at most 16,384 bytes carries its bytes in the row." (CC 3.1.3.4, registry row)
- The number is the text's and the kernel names it once, `blob::SMALL_FILE_MAX_BYTES`. `constants.tsv` at `rc26` gives it only as `shaped_file_max_bytes` (CC 5.4.3, the bound of a file on a shaped link); the two are the same number and are two rules. The gate that answers `bytes_in_row` reads the same function (`is_small`).
- Model: `carries_bytes_rule`, `is_small`. Breaks: `rule_small_exclusive`, `rule_large_may_carry`, `rule_small_may_omit`.

**F2. What the bytes are.** The bytes are those the digest names and are as long as the size says. The match of the bytes with the digest is a fact the host states (it holds the SHA-256); the length is read from the size.
- "Every node checks, with no key, that the SHA-256 of `bytes` equals `digest` and that its length equals `size`." (CC 3.1.3.4)
- "`bytes` holds the bytes `digest` names, as stored and forwarded: ciphertext in a private room and at `self`, plaintext at a public scope." (CC 3.1.3.4)
- Model: `carries_bytes_rule`. Breaks: `rule_length_unread`, `rule_digest_unread`.

**F3. The refusal.**
- "A row that fails either check, carries `bytes` with `size` above the bound, or omits it at or below the bound is refused, `edition2_payload_invalid`." (CC 3.1.3.4)
- The token is in `manifests/refusal_tokens.tsv` at `rc26` (kind `refusal`, section 2.6.1.4). The answer is `BytesRule::Refused(BytesRefusal::Edition2PayloadInvalid)` and `as_str` gives that token.

Asked: `carries_bytes_rule(size, bytes)`, with `bytes` nothing (the row has no `bytes` member) or the length of the member and whether its SHA-256 equals the digest.

## 2. What a file row waits on, and what ends it

**W1. A row not held is a wait.**
- "On either side, a file row that waits on a row not held answers `wait_row`." (CC 3.1.3.3)

**W2. Only a standing row counts.**
- "A node receives a blob only where it holds a standing file row naming the digest and is in that row's audience, or the blob is refused, `unsolicited_blob`." (CC 3.1.3.3)
- "A row that has not concluded, or that is withdrawn, taken down or lapsed, is no row the bytes are held under." (CC 3.1.3.3)
- The kernel asks `copy::route` for `Party::Me` (it reads withdrawal, takedown, lapse, a row not held, placement and audience) and does not work these out again.

**W3. A file row that is not in its room's content is no row the bytes are held under.** (CIRISConstitution#348, asked by Persist; derived by the Constitution's session, 2027-01-02; the steward may overturn it, #328.)
- rc26: "A row that has not concluded, or that is withdrawn, taken down or lapsed, is no row the bytes are held under." (CC 3.1.3.3) and "A row that names a head at which the member did not sit belongs to no seat and is never in the room's content." (CC 3.1.3.2)
- New in rc27 (CC 3.1.3.3): "Neither is a file row that is not in its room's content." Such a row "is no row the bytes are held under, so the node signs no `here` for it and offers nothing under it. The row itself still goes to whoever may receive it." "The node asks again when a row that seats the signer arrives." "Bytes the node holds under another row, of the same person where that person is seated, are kept and offered under that row. And a node MAY drop bytes it holds under no row."
- Before: `standing` (the route of the row for this node) took "concluded" from the host and never asked whether the file row is in its room's content, so a file row whose signer had no seat at the head it names was a row the bytes were held under: `here` was due and an offer was made under it. Now: the route of the blob gates (`blob._route`, the crate's `route_held`) reads `W["not_in_content"]` (the crate: `Readings::in_content`, which a host fills with `content::in_content` over `content::answers`, the one reading of the seat at the head: `Rule::NoSeat`, and a retraction or a key removal). A row the route would hold, serve or offer WAITS (`wait_row`) on the row itself, or on the row its content answer waits on (`Answer::Undecided`); the node asks again when a row that seats the signer arrives. A row that is withdrawn, taken down or lapsed keeps its own word.
- What it asks of: the receipt (`receipt_due`: a wait, no `here`), the pull (`pull_owed`: a wait), the offer and the receive gates (`may_offer`, `may_receive`: a wait). Not the route of the ROW: `copy::route` is unchanged, so the row itself still goes to whoever may receive it.
- The same bytes under another file row that is in the content, of the same person seated, are read under that row (`custody_for` reads each row alone): `here` and the offer stand under it.
- Model: `_route`. Break: `content_unread` (`check_file_bytes.py`, `check_blob.py`). Crate breaks: `content_unread`, `content_wait_unread`, `content_before_gone`, `in_content_counted`.
- Asked: "A node MAY drop bytes it holds under no row." Is a blob kept when the only rows that name its digest are not in their rooms' content? Built as before: `kept_by_other_row` reads the placement of the keeping row, not its content, so the bytes are kept (nothing is destroyed on a guess, for the row may come into the content). The text says MAY, so it is not a duty to drop.

## 3. Which receipt this node signs for a held file row (A40)

**R1. `here` once the bytes verify.**
- "After the bytes verify against the digest ([CC 5.3.2.11]), the receiving node signs its own `here`, and that report is what lets it offer the blob in turn." (CC 3.1.3.3)
- Before they verify there is nothing to sign: the answer is a wait, `bytes_unverified` (as built, the text does not say the word; it says only when the `here` is signed).

**R2. `none` when it cuts the bytes or holds no copy.**
- "It signs `none` when it cuts the bytes." (CC 3.1.3.3)
- "No copy here is a receipt (node responsive, no copy)" (CC 3.1.3.3, rule 3 of the opening)
- "a device's signed `none` is a custody fact in its own right, the counterpart of a [CC 5.3.3.11] delivery receipt." (CC 3.1.3.3, rule 3 of the opening)
- "A device that drops a blob re-acknowledges `none`." (CC 3.1.3.3)
- A `none` is due whether or not the bytes verify. It is due for a row that is withdrawn, taken down or lapsed (the node drops the bytes and says so); it is not due for a row whose audience does not hold the node, nor for one not placed (as built, the text does not say; question 3).

**R3. `here` only under a row whose audience holds the row's.**
- "A node signs `here` for a row, and offers the bytes under it, only where it received them under a row whose audience contains that row's audience." (CC 3.1.3.3)
- "Otherwise the node offers nothing for that row, `custody_not_for_audience`: a wait, and the row stands without its bytes at that node." (CC 3.1.3.3)
- The kernel asks `blob::custody_for`, unchanged. Its words stay: `custody_not_for_audience`, a wait on a row (`wait_row`), `needs_consent`.

**R4. A row that waits concludes nothing.**
- "A report waits for the content it names, and where that content's scope is not the report's, the report concludes nothing." (CC 3.1.3.3)
- A file row waiting on a row not held: `wait_row`, nothing is signed.

**R5. In a private room the receipt is signed under the room key, and the host signs it.**
- "At a clear scope it is the device's own report, and in a private room it is the report under the room key the node keeps for that room." (CC 3.1.3.3)
- "For content of a private room ([CC 3.1.3.2]) a holding claim is signed under the room key the holding node keeps for that room, and never under its node key." (CC 3.1.3.3)
- The kernel says under which key the host signs: the node's own (`node_key`) or the room's (`room_key`, with the room). Whether the room is private is a fact the host states as it already does for `public_rooms::seating_of`.

Asked: `receipt_due(row, files, held_under, copy, seating, digest, rd)`. The host states `copy`: no copy held, bytes held and not yet verified, bytes verified, bytes cut.

## 4. Which held file rows this node still owes a pull for (A44, E41)

**P1. A small file has no blob.**
- "A file of at most 16,384 bytes is carried in its row ([CC 3.1.3.4]). A request for its bytes as a blob is answered `bytes_in_row`, and neither gate is asked." (CC 3.1.3.3)
- Not owed, `bytes_in_row`.

**P2. The row stands, or it waits.** As W1 and W2: a row that waits is a wait (`wait_row`); a row withdrawn, taken down or lapsed, or one the node is not in the audience of, is not owed (the route's word: `withdrawn`, `taken_down`, `lapsed`, `not_audience`, `unplaced`).

**P3. A node outside a cohort's allow list pulls nothing for it.**
- "A node a cohort is denied on is not in that cohort's audience ([CC 2.7.5]): it is not counted toward the target, is not a deficit, receives no keys for the cohort and pulls nothing for it." (CC 6.1.5.3)
- "A node outside a cohort's allow list simply holds no grant for that cohort's rows ([CC 2.7.5])." (CC 6.1.5.3)
- The allow list is the owner's (`consent:replication`, `cohorts`); whether a cohort is on it is a fact the host states. Not owed, `not_in_allow_list`.

**P4. Bytes whole.** A node that holds the bytes whole and verified has nothing to pull. Not owed, `bytes_whole`.

**P5. The node's own `none` after a `here` is a drop on purpose.**
- "It signs `none` when it cuts the bytes." (CC 3.1.3.3)
- "A device ends its own report by re-acknowledging `none` or by `withdraws`; nobody withdraws another device's report" (CC 3.1.3.3, rule 4)
- A `none` that ends the node's own earlier `here` (same holder key, digest, scope and room, none withdrawn, no later `here`) is a drop: not owed, `dropped_by_none`. A `none` with no `here` before it is "node responsive, no copy" (R2), the state of a node that is owed the pull, and drops nothing. As built, the text does not say how the two are told apart (question 1). Function: `blob::held_none`, beside `held_here`, with the same conditions.

**P6. In a small audience every audience node holds the item, within its own budget.**
- "Where the audience is smaller than the owner's target, the target is the audience: every audience node holds the item, within its own budget ([CC 6.1.5.2]), and the replication factor is the audience size ([CC 2.7.5])." (CC 6.1.5.3)
- "Every row and every blob of a cohort a node serves reaches it by pull anti-entropy on the one replication carrier — never by push, and never waiting on a user's action." (CC 6.1.5.3)
- Owed. The budget (a byte or count limit, a battery) is a resource of the host and stays its fact: a row over it is a wait, `over_budget`, never a no: the budget can grow. The kernel does not order the rows that share a budget; the host does.

Asked: `pull_owed(row, ...)` for one row, and `pulls_owed(rows, ...)`, which asks it for each and lists the ids owed, ascending. A wait and a final no are two answers: `wait_row` and `over_budget` are waits; every other word is a no.

## 5. What the kernel does not decide, and who does

- Whether the bytes verify (the host hashes): a fact. Which cohorts a node serves (its class and the owner's list, CC 6.1.5.3): the host's fact. The budget: the host's.
- Which rows share a budget, in what order the bytes are fetched, the rarest chunk first and the repair of a large audience (CC 6.1.5.3): placement, the host's.
- The signature, the instant of a report, the freshness of 72 hours (a display, never a gate; `custody_report_ttl_secs`).
- The bytes of a chunked file row (it names a stream, carries no digest, CC 5.3.3.8): not asked here (question 2).

## 6. Questions for the Constitution

Answered as built, 2027-01-02 (CIRISConstitution#338; derived from the text of `v1.0-rc26`, the steward may overturn any, #328): all 5 questions below (F1 to F5). No code changed for them.

1. "Does a node's `none` for a blob it has never held end its duty to pull the bytes, or only a `none` that follows its own `here`?"
2. "A file row that names a stream in `stream_id` carries no `digest` and never carries `bytes`; where its whole size is at most 16,384 bytes, does it carry `bytes` (CC 3.1.3.4 says a file of that size MUST) or not (CC 3.1.3.4 says the row of a chunked file never does)?"
3. "Does a node sign `none` for a file row that is withdrawn, taken down or lapsed, and for a file row whose audience does not hold the node?"
4. "In an audience larger than the owner's target, does every audience node owe the pull of every file's bytes, or only as many nodes as the target?"
5. "Does the text rule which held file rows a node must fetch the bytes of, or only which it may?"
