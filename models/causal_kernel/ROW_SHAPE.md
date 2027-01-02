# One row's shape, by family

The rules page for `signers::location_door`, `signers::score_door` and `signers::ownership_door` (model `row_shape.py`,
check `check_row_shape.py`, fixture `row_shape.json`). Lines E11, E12 and E13 of `EDGE_PATH.md`, group G10. Text read at
`origin/rc26`.

Each door reads one row alone: no other row, no clock. It answers `ok` or a named refusal. Where the text names a token
the refusal serves it (`text_token`); every other name is **the crate's own** and is listed at the end, for the text to
name.

## 1. A location proof (E11)

1. **The cell (CC 3.3.3, "The row (normative)").** "`cell_id` is 15 lower-case hexadecimal characters, and
   `cell_resolution` equals the resolution decoded from `cell_id`." And: "substrate verifies the redundancy on admission
   via the H3 library; mismatched pairs MUST be rejected as malformed". The kernel decodes the index itself
   (`location::h3::resolution`), so no decoded value is a host fact.
2. **The bound (CC 2.6.6.1).** "A `location_proof` ... MUST carry `cell_resolution <= 7`." Rejected with
   `hard_case:location_proof_resolution_violation` (CC 3.4.2), the one token the text names for this row. The bound is
   read on the stated `cell_resolution`, before the pair is compared.
3. **The subject's own (CC 3.3.3, "The row (normative)"; CC 4.5.9).** "A `location_proof:v1` row is authored by its subject,
   and its `sub` is the subject"; the payload's comment: "author, iss and sub are the subject". The attester, the author
   and the subject are one name. A row that names none of them is refused. The signing key of the row is the family's
   `self` signer rule, asked of `signers::may_sign` as before; this door compares the three names only.

The order of answers: a `cell_id` that is not 15 lower-case hexadecimal characters; a missing `cell_resolution`; a
`cell_resolution` above 7; a `cell_id` that is no H3 cell; the pair that disagrees; the three names.

## 2. A capacity score (E12)

CC 3.4.5, the row for `capacity:*`: "**Anti-self** - `attesting_key_id` MUST NOT equal `attested_key_id` - **and
consent-before-scoring**. ... A `capacity:*` row MUST name that grant in `refs`, under the also role `cites`. A row naming
no grant is malformed and is refused at the door." So two refusals, in that order: the signer is one of the subjects; the
row names no grant. The door does not read whether the grant named is held, live or the subject's own: that needs other
rows, and a different answer (`consent_state`). It applies to a score row of a family whose pattern (`audience::family_of`)
begins `capacity:`, and to no other: `capacity_assurance:*` is another family with its own signer rule, and a row that is
no score (a withdrawal of a score) carries no grant to name.

## 3. The ownership family (E13)

1. **A row type the verbs allow (CC 2.4.1.2, the table "The family a `delegates_to` row names"; the family model's
   `verbs` cell).** The ownership family `ownership:{relation}:{target_kind}:{version}` takes `authorize`, `replace` and
   `withdraw`, which are the row types `delegates_to`, `supersedes` and `withdraws` (CC 2.4: the five row types are the
   verbs). The check reads the vendored family model's cell against the three names in the door; a change of the cell
   fails it.
2. **The purpose (CC 2.4.1.2, "Owner-binding is the single-valued purpose"; CC 2.6.1.4, the owner-binding's payload).**
   "A `delegates_to(user -> node/agent)` carrying `delegation_purpose: owner_binding` is the owner-binding", and the
   family an owner-binding names is the ownership family: so the purpose `owner_binding` under another family is
   refused. The payload's cell reads: "`delegation_purpose` ... `owner_binding` ... always ... The one single-valued
   purpose; a row of this family with another purpose is refused": so a `delegates_to` row of the ownership family with
   another purpose, or none, is refused too.
3. **A root's grant is placed (CC 2.6.1.4, the grant's payload).** "`cohort_scope` ... `"federation"` ... always ... Where
   the row is placed: a root's grant is placed at federation." A grant is a row of dimension `trust:confers:v1`. With no
   `cohort_scope` it is refused; with any other scope it is refused too. (The host's door today reads only the absence;
   the text's type column is the one literal `federation`.)

The order: the row type, the purpose (outside, then inside), the grant's scope.

## The names the text owes

The text names one token for these doors, `hard_case:location_proof_resolution_violation`. Every other refusal is
served under a name of this crate, which `as_str` marks as the crate's own (the list is for the lane that keeps the text's
token list):

`location_cell_malformed`, `location_resolution_absent`, `location_resolution_mismatch`, `location_not_subjects_own`,
`score_self`, `score_no_grant_named`, `ownership_row_type_not_allowed`, `owner_binding_outside_family`,
`ownership_purpose_not_owner_binding`, `grant_unplaced`, `grant_not_federation`.

Hosts serve today `edition2_payload_invalid` for all of them, a token the text names for a malformed payload; whether the
text wants a finer name is the text's to say.

## Checks

`check_row_shape.py`: 42 named cases over the three doors, the ownership row types against the family model's `verbs`
cell, and 19 planted breaks, each of which must change a named case.
