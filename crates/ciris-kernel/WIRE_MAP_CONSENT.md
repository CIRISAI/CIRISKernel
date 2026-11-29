# The wire map: `consent::ConsentRow`, in `ceg-row/2` terms

This is the `consent::ConsentRow` entry of [`WIRE_MAP.md`](WIRE_MAP.md) (section 7), in the same form: each field the
crate's consent view reads, and the signed wire statement it comes from. Markers are `WIRE_MAP.md`'s (**D** derived
by the store, **L** store-local); **WAITS ON CC** marks a member the wire does not yet carry, with the question that
settles it ([below](#what-waits-on-the-cc)).

Sources read:

- The Constitution at `origin/rc23-next`: `manifests/signed_object_v2.cddl` (the `attestation-envelope`, the CWT
  claims, the row id), `manifests/family_payloads_v2.cddl`, the generated tables of CC 2.6.1 (part 2, "BEGIN/END
  GENERATED: signed_object_v2"), and the text of CC 3.3.7 (the grant), CC 2.4.1.1 (withdrawal), CC 3.5.1 (the fold),
  CC 5.4.6 (what announcing is), CC 6.1.5.3 (the allow list), CC 2.7.9 (a reading at a node's own present).
- `data/family_model.json` at the tag (`kernel-v0.5.0`, main `3de0274`): the row `consent:replication:{version}`.
- The crate at the tag: `src/consent.rs`, `tests/consent.rs`, `models/causal_kernel/consent.py`.

**What the wire has and lacks.** The generated CC 2.6.1 tables carry a payload table per family; there is none for
`consent:replication:{version}`, and `family_payloads_v2.cddl` names no consent family. So the grant's own members
(the peer, the classes, the cohorts) have no `ceg-row/2` source yet: CC 3.3.7 states them only in the earlier form
(`attesting_key_id`, `subject_key_ids`, `witness_relation`, `cohort_scope`, `subject_kind`, `grants`,
`attestation_prefixes`, `cohorts`). Everything the grant shares with every row (its signer, its instant, its end, what
it names, a withdrawal of it) maps by the general rules of `WIRE_MAP.md` sections 1 to 5.

## 1. The rows the consent view reads

| Wire row | `consent::Kind` | Notes |
|---|---|---|
| row type `scores` (label -70001), family id `consent:replication:.version` (label -70002), payload `dimension` `consent:replication:v1` | `Grant` | authored (`author` present; `family_model.json` `signer_rule`: `self` or `owner_of_subject(for_key_id)`, no cosign) |
| row type `withdraws` or `recants`, the grant's family id and `sub`, no `dimension`, naming the grant under `refs.target` | `Withdrawal` | one statement; who may withdraw is derived (`consent::may_withdraw`, section 4), not read from the row |
| an owner-binding `ownership:{relation}:{target_kind}:{version}` (row type `delegates_to`) carried at payload `cohort_scope` `federation`, its CWT `sub` the node | `Announcement` **D** | CC 5.4.6: a node "**announces**, which in this section means one thing: its owner-binding is carried at `cohort_scope: federation`, owner-signed at that audience". No family of its own. Present it with `Row::signer` the node (`sub`): the bound node's own statement over the binding's payload (`second_signers`), so the key view reads the node's signature. A binding at any other scope is no announcement. |
| a key's record, rotation or revocation (`key:record`, `key:revocation:v1`), a seat row, a self-roster row, any other row | `Other` | read by the caller's readings (section 3), never by the consent view itself; a node's own row is read only as a place in the causal order |

A key's revocation (`key:revocation:v1` by the key itself, presented to the key lane as `KeyEndRow::revocation` and to
the seat lane as an `Unseat` of the key's `registered` seat, `WIRE_MAP.md` section 6.1) is no consent row: the key
view reads it, the two lanes through one set of ends (`key_end::key_ends`, `WIRE_MAP.md` section 7.5).

## 2. `consent::ConsentRow`, field by field

| Accessor | Wire source | Notes |
|---|---|---|
| `Row::id` | the row id (`WIRE_MAP.md` section 1) | |
| `Row::names` | every `row-ref` in payload `refs`, flattened | a withdrawal's `refs.target` among them |
| `Row::signer` | `kid` (label 4), as an identity reference [G1] | the granting key G: the node, or its owner's person key; on an `Announcement`, the bound node (section 1) |
| `kind` | section 1 | **D** |
| `peer` | **WAITS ON CC** (Q1). CC 3.3.7 (earlier form): the one entry of `subject_key_ids`; the family model's `fold` cell (`key=attesting_key_id,attested_key_id`) reads it as the CWT `sub` | `None` where the row names no peer or several: the grant concludes nothing (CC 3.3.7, "the **single** recipient peer") |
| `classes` | **WAITS ON CC** (Q2). CC 3.3.7 (earlier form): `attestation_prefixes` | as signed; `conclude_rule` refuses a list that is not sorted ascending and deduplicated. An entry ending in `:` is a namespace prefix, any other a corpus `subject_kind` class name (`consent::covers`) |
| `at` | payload `asserted_at` (ms) | the fold's instant, compared only among one signer's mutually concurrent grants to one peer |
| `until` | payload `valid_until` (ms; CWT `exp` is derived from it) | the term, read at the caller's `now` (section 5) |
| `federation` | payload `cohort_scope` is `federation` | **WAITS ON CC** (Q2) for this family's payload table; the member and its values are CC 2.6.1's (`self` .. `federation`) |
| `withdraws` | the withdrawal's `refs.target` | the grant it retracts, whole |

Not read by the consent view: `score` (magnitude is not load-bearing, CC 3.3.7), `witness_relation`, `grants`
(the constant `replication`), `subject_kind`, `topical_relation` (bilateral pairing is the consumer's), and
`cohorts` (section 6).

## 3. What the caller reads for it (`consent::Reading`, REQUIRED)

| Reading | The crate function a store calls | Over |
|---|---|---|
| `counts(row, key)` | `key_end::KeyReading` (its `KeyView::counts`) | one causal order of the key lane, the seat rows and the consent rows, for the reading node |
| `person(key, row, inclusive)` | `seat::Persons::over(rows, law, spec, None, kv).voice(key)`, the key view `kv` passed (required) | the concluded rows in `row`'s past, with `row` where `inclusive` |
| `owner(node, row, inclusive)` | `seat::Seats::owner(node)` | the concluded rows in `row`'s past (with `row` where `inclusive`); every held row for `row` `None` |

Conclude every lane once, as `tests/consent.rs` `end_to_end` does: the key lane by `key_end::conclude_rule`, the
consent rows by `consent::conclude_rule`, every other row by the seat rule.

## 4. Who may withdraw (derived, no wire member)

`consent::may_withdraw(w, g)`, one rule: `w`'s signer is `g`'s signer as a person (the same key, or a live key of the
same person, by the person map); or a named party (the peer; or a node the grant is for, one whose owner is `g`'s
signer's person); or `g`'s signer's owner. An arm that stands on an ownership or on a key being the person's is cut by
that standing's end concurrent with `w`. **Note for Q3:** the family model's `subject_rule` gives this family a
`for_key_id` member, "the node granted for". The crate does not read one: it takes "a node the grant is for" as any
node the grant's signer owns.

## 5. The clock (A26)

| Reading | Causal or clock |
|---|---|
| the past of `at`, the fold (causal first; the signer's own `asserted_at` only among its mutually concurrent grants, CC 3.5.1 rules 2, 3), withdrawals (a cut by ancestry), the ends of an ownership and of a key as a person's, placement, the owner | causal |
| the key view's limb (a) | causal, and one key's own instants (a row's `asserted_at` against the key's `revoked_after`); never a clock |
| the term (`consent::in_term`: `valid_until` against `now`, half-open) | the ONE clock read; with no `now`, a grant with a term is not in force |

So `in_force`, `peer_set`, `may_send` and `replication_set` read the caller's clock for the term alone. A node may
ACT on `may_send` at its own present (replication is the sender's discipline, a grant permits and never obliges, and
a reading at a node's own present binds only that node, CC 2.7.9). A VERDICT on another node's send (CC 3.3.7: "a
consumer MUST treat rows replicated ... under a withdrawn grant as non-conformant") takes `now` from a row: the
stated instant of the row sent, or of the reading row (`Dated::asserted_at`), so two holders of the same rows agree.

## 6. The `cohorts` allow list (B20)

On an owner's grant for one of its own nodes, `cohorts` is that node's allow list (CC 3.3.7, CC 6.1.5.3): with the
member present, `self` and `family` content reaches the node only where listed. The consent view does not read it, and
`may_send` is then a necessary condition, not a sufficient one, for such a node: a store that sends on `may_send`
alone can send an owner's node content of a cohort the owner left out. Two parts:

- **door checks on the one row** (the store's): the entries sorted and deduplicated, `scope` one of `self`,
  `family`, `community`, `affiliations`, `target` present unless `scope` is `self`, and the member refused on any
  grant that is not an owner's for its own node;
- **the allow list itself** (the store's and Edge's, at the sender and at the receiver's hold, with the content-key
  wrap): a send/hold rule over the owner's grant for the node and the row's cohort, never one row alone.

## 7. What waits on the CC

| # | Question |
|---|---|
| Q1 | The `ceg-row/2` payload table for `consent:replication:{version}`: is the peer P the CWT `sub` (the logical `attested_key_id`) or a payload `subject_key_ids` member? The family model's `fold` cell keys this family's grants on `attesting_key_id, attested_key_id` (a pair), which reads P as the `sub`; CC 3.3.7's earlier form puts P in `subject_key_ids`. If P is the `sub`, is `subject_key_ids` still carried, and with what? |
| Q2 | Which of `attestation_prefixes`, `cohorts`, `subject_kind`, `grants`, `witness_relation` and `cohort_scope` are payload members of this family in `ceg-row/2`, under which names, and does `score` stay required? |
| Q3 | The family model's `subject_rule` names `for_key_id`, "the node granted for". Is it the wire member naming the one node an owner's grant is for, and does such a grant then move only that node's rows (and only that node, of the owner's nodes, withdraw it as a named party)? |
| Q4 | Is a grant signed by an owner's PERSON key "a grant that an unannounced node signs" (CC 3.3.7)? Only nodes announce (CC 5.4.6); the crate as built places such a grant at federation only where the person key has an announcement, which it never has. |
| Q5 | Un-announcing is withdrawing the federation-scope binding (CC 5.4.6). Does a withdrawn binding in a grant's past leave the grant unplaced? The crate reads the binding's presence in the grant's past, not its withdrawal. |

## 8. Vectors to mint (proposed, for `tools/kernel_vectors.py`)

Each is a case of `models/causal_kernel/check_consent.py`'s `CASES`, by name; its rows and answers are in
`tests/fixtures/consent.json`. To mint once Q1 and Q2 settle the grant's payload.

| Answer | Cases |
|---|---|
| `may_send`: classes and prefixes | "a node's own grant moves the classes it names, by namespace prefix, and nothing else"; "the trailing colon is significant: 'trace:' does not cover trace_summary, and a corpus class covers itself only" |
| `peer_set`, directed grants | "a grant to P moves nothing to Q, and the reverse direction is a grant of its own"; "grants to two peers are two chains: neither replaces the other" |
| `replication_set` | from "grants to two peers are two chains", with an operator-addressed set naming P, Q and one peer no grant names (the crate's `classes_and_fan_out` shape) |
| the fold | "causality beats the instant: a narrowing that names the grant replaces it though it states an earlier instant"; "r97 CF1: a fork, the winner withdrawn, and a regrant naming the withdrawal: the beaten branch is not revived" |
| a withdrawal as a cut | "a withdrawal concurrent with the reading row ends the grant there too (the end is a cut, rule 4)"; "the peer's withdrawal ends the grant: stop sending to me (CC 2.4.1.1 rule 2)" |
| `may_withdraw` by a second device | "A3: O's key stolen and revoked; N took up the thief's grant; O's other live device withdraws it, and it ends" |
| a withdrawal cut by the device's end | "r103 PE1: an evicted device withdraws the person's grant from a past without its eviction: cut, it stands"; "r103 PR1: a device's key revoked; its withdrawal concurrent with the revocation is cut by the key view"; control: "an honest device's withdrawal made before its eviction (the eviction names it) ends the grant" |
| an ownership's end | "r97 F1: a former owner withdraws N's grant from a past without its own end: the end cuts it, nothing ends" |
| a grant held between the two | "at federation scope, naming an unannounced peer: the grant concludes nothing; held between the two, it does" |
| placement at federation | "at federation scope, both parties announced in the grant's past: the grant concludes" (minted with each announcement as the node's federation-scope owner-binding, section 1) |
| the term | "a term: in force before valid_until, ended at it (half-open), and not read without an instant" |
