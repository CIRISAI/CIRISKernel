# Adopting `ciris-kernel` in persist

This note is for the persist refactor onto the kernel. It was written from a read of persist's worktree
`CIRISPersist-wkernel` at `8c011511` (version 61.3.0, branch `fsd/kernel-seams`). Persist anchors below are
`file:line` in that tree under `src/`. Nothing in persist was changed or run. Persist's own design for the seam
is `FSD/KERNEL_SEAMS.md` (§5); this crate is meant to sit under that interface, not to replace it.

The field-by-field map from a signed `ceg-row/2` statement to each row view is [`WIRE_MAP.md`](WIRE_MAP.md).

## What persist implements

One trait, [`Row`](src/lib.rs), and for each answer persist asks, the spec trait of that answer.

| Trait | What persist supplies | From |
|---|---|---|
| `Row` | `Id` = `persist_row_hash` (or the `RowId([u8; 32])` of KERNEL_SEAMS §5.2); `Key` = key id; `names()` = every digest the row's signed bytes name; `signer()` = `attesting_key_id` | `Attestation` (`federation/types.rs:1632`): `persist_row_hash` `:1669`, `attesting_key_id` `:1636`; the named digests are `references_attestation_id` (`federation/precedence.rs:71`), `prev_head_digest` and `charter_digest` on a group version (`federation/types.rs:3191`, `:3200`) |
| `seat::SeatRow` | the kind (offer, accept, withdraw, unseat, cosign, ballot, decline, ack), `to`, `scope`, `obj`, `conf`, `under`, `cosigners`, `subjects`, `head`, `policy` | `attestation_type` `:1642`; `subject_key_ids` `:1684`; `additional_scrubs` (verified cosignatures) `:1768`; the body members the family's grammar names |
| `cut::CutSpec` | the slots a row is on and cuts, and what it says | `seat::SeatCut` (0.5.1) for seat and window rows: the signer's key slot; an offer (a merge included) on `(seat, key, scope, object)` of each key it seats, an acceptance stating its scope and object on its own; an unseat cuts each seat it ends and says it is out; a plain window opener on its own window slot, an answer on its opener's, a landing cuts it and says its word; `need` the row's, one where it states none; a cosign is a voice of the cut whose `content` its `of` names. Wrap it to supply `key_view` and `trust_root` (the store's readings) |
| `window::WindowRow` | the opener's window name, an answer's word, a landing's receipt and its signer's own instant | the window families; the instant is the signed `asserted_at` of one signer, compared only with that signer's own (`:1647`) |
| `key_end::KeyEndRow` | a key record's `valid_from`, `valid_until`, the old key of a rotation and the signatures it carries | `KeyRecord` (`federation/types.rs:1343`): `valid_from` `:1362`, `valid_until` `:1365`, `identity_type` `:1358` (persist maps it to `EndRule`) |
| `head::Entry` | the header a rule reads: kind, head, act, members and count of a roster version, a cut's signatures, a window's length and first-held instant, the duties that pin bytes | the same rows, plus `first_held_instant` (`federation/attestation_admit.rs:98`) for an opener |

`names()` returns a slice, so persist builds a small view per row that owns its named digests. The view is
the "one typed view of a verified, well-formed row" of KERNEL_SEAMS §5.2, with `refs` as `names`.

The tables are data persist passes in: [`SeatLaw`](src/seat.rs) (what a seat holds and may confer, the duties,
the policy counts, the depth) and [`WindowSpec`](src/window.rs) (the clauses, the default, the length). They
come from `governance_policy.json` and the family tables that persist already vendors.

## Which persist decisions map onto which kernel functions

| Persist today | Kernel | What changes |
|---|---|---|
| the door: `plan_put_attestation` (`federation/attestation_admit.rs:654`) and its gates | `layers::kept`, then `layers::conclude` with the family's rule | a row that names an unheld row waits; a check that reads another row becomes a conclusion, never a drop (KERNEL_SEAMS §0) |
| `owner_of` (`federation/admission.rs:12694`, fails closed on two owners) | `seat::live_owner(c, law, spec, key)`, the one owner reading with the revocation check (`Seats::owner` is the raw reading under it, `Seats::one` of scope `owner` with the re-binding rule); `reexpress.owner_of` is the same rule over `ops` | the same answer, read from the held set: two live owners give none |
| `consensus::evaluate`, `eligible`, `counted` (`federation/consensus.rs:213`, `:161`, `:180`) | `seat::members_at` (the members at the head the row names), `seat::voices`, `seat::met`, `ranked::ranked` | the count is over the head the row names, never the roster at receipt |
| a count answered from a roster persist has already resolved (a ballot, no rows presented) | `seat::group_count`, and on a removal `seat::removal_floor_met` | **Caller duty:** `group_count` is the count alone; it does not read the floor of two. A caller answering a community's removal from a resolved roster asks `removal_floor_met(&count, floor)` too, and the removal concludes only if both say yes. `floor` is `seat::COMMUNITY_FLOOR` (2), or the law's `removal_floor` where that is larger; a family's counted removal of a member has the same floor of two, `seat::FAMILY_REMOVAL_FLOOR`, under every protocol but `founder_only` (pass 0 there and for a demotion). Without it, one member alone removes the other from a room of two under `majority` (CC 3.1.3.2: "one signature never removes"). The seat rule over rows reads both itself |
| `trust_root_valid` (`federation/trust_root.rs:1407`) and `check_federation` (`federation/replication/admission.rs:133`) | `trust_rows::read_licence` (edges, charter and issuer standing from rows; persist supplies no edges), `charter::declared`; `derived::reach` and `means` for a reader | the reader's view filters held rows; nothing is dropped at replication for trust |
| `check_delegation_cycle_admission` (`federation/admission.rs:18517`) | `trust::reaches` (a cycle is visited once) and the seat walk's depth | no edge is refused for closing a cycle |
| `is_roster_key_at` and `check_roster_act_fresh` (`federation/self_roster.rs:321`, `:553`) | `seat::members_at` at the head the act names; `window::rule` and `window::outcome` | standing is read at the named head, not at receipt; the lone eviction lands only under recount |
| `self_roster::execute_due` and `cosign::execute_due` (`federation/self_roster.rs:1408`, `federation/cosign.rs:1199`); `cosign::hold` (`federation/cosign.rs:853`) | `window::outcome` on this node's clock; `seat::voices` for the cosignatures | a lapse is an answer read at `now`, not a sweep that deletes pending rows |
| `held_head_verdict` (`federation/group_supersede_admit.rs:77`), which refuses a fork | `seat::Seats::tips`, `tips_common`; `line::settle`, `line::void` for a reader's own line | two versions of one head are both held and wait as tips |
| `stamp_entitles` and the `withdraws_admission_rule` stamp (`federation/precedence.rs:269`; `federation/types.rs:1702`) | `seat::seat_rule` on a withdrawal, read at every evaluation | the stamp goes |
| `purge_finalize` (`engine.rs:9415`, `federation/steward_purge.rs:2423`) | `head::purge` says which rows may become stubs; `head::View` answers over the stubs | persist keeps the bytes, the deletion and the duties' enforcement; the kernel says what a stub must keep |
| key liveness against `valid_until` (`KeyRecord`, `federation/types.rs:1365`) | `key_end::well_formed`, `conclude_rule`, `live`, `ended`, `counts`, `retained` | every count reads an ended key's row by the end rule, `key_end::counts` (in the past of each of the key's own ends: a self-revocation, before its `revoked_after`, and a rotation; a cited row counts nothing more). `retained` is for storage only and names the rows whose STUB persist keeps for good (every row a count reads); `bytes_retained` the rows whose bytes it keeps (what a live row names, rows of keys not ended, revocations and rotations); the bytes of a counted, settled row of an ended key may drop to its stub, as the purge's. Nothing counts by either |
| every seat count's voices (the key lane against the seat lane) | `cut::CutSpec::key_view`, returning a `key_end::KeyReading` over one `Concluded` of persist's key records, rotations and revocations and the seat rows, in the store's one causal order (`key_end::conclude_rule_with_seat` for the key lane's rows when the seat rows conclude in the same state; each seat row's `KeyEndRow::instant` its signed instant); `seat::voices_with` reads each voice by `key_end::counts_by`, as do a window's answers (`window`, the table's voices) and an election's ballots (`seat::election`): every lane that counts a voter reads it through the one key view, a lift's objections, a lone removal's single-key receipts and a lone act (a moderator's lone removal) included. Override `KeyEndRow::instant` to give each seat row its signed instant: the default reads a statement's only, and a row stating no instant is judged by its past alone (a revocation's `revoked_after` reaches only rows that state one). When the key-person map (`persons_of`) is merged at the voices step too, the ORDER is the key view first (drop dead keys), then persons (map the living keys to their persons) | **a store with key records MUST supply the key view**, one per reader (`KeyReading { reader, final_ }`: the reader's own line, and the counts final by acknowledgement, `seat::final_by_ack` over the rows as they conclude with no key view), passed in the spec given to `seat::for_reader` and `Seats::for_reader`. A key end is a cut: a row of the key stands for a reader if it is in the end's past, or part of a count final by acknowledgement, or (0.11.1) by what the reader held before the end: under the key's own revocation a VOICE stands only as part of a counted act the reader acknowledged (a row it signed over the act's object has the act in its past, the revocation not there); under a rotation a voice the reader took up stands; a row the key signed alone (a key grant, a consent, an attestation) stands where the reader held it first (its own line, or `SeatRow::held_first`) and it is dated before the moment the revocation states. A revocation by a key of which any concluded rotation is held is no end, in either form (a key-lane revocation, a registered self-unseat: r110 RK2); a rotation with the key's own revocation, in either form, in its past concludes nothing (it is no row of the key's: r114 TR2), so only a rotation concurrent with the revocation retires the key, the stated residual below; two rotations of one key are a fork (both ends, no successor); an eviction from the person's self roster ends the key AS A KEY OF THAT PERSON, never its liveness (G33): the person map reads it at each count's voices, and a row the key signs as itself is read as any unowned key's. The self roster's count settles a rotation: its counted removal of the rotated-to key citing the rotation VOIDS it (no end; its successor does not stand; the rotated-to key's rows fall by the cut rule), and the old key is no voice of that count; `seat::self_roster_ends` gives the roster's concluded acts for `KeyReading::roster`. **Caller duty (r116):** `KeyReading::roster` (and the `roster` argument of `key_end::ends`, `key_ends`, `successor` and `voided`) MUST be exactly `seat::self_roster_ends` over the store's concluded rows: the kernel checks a void only by the shape of the row an id names (its key and the rotation it cites), so a caller-chosen id of a row that is no counted act of the self roster would void a rotation. Read from `self_roster_ends`, a row shaped like the roster's eviction by a key that is no key of that roster voids nothing (a case in `key_view.json`'s successor section). **The order of a rotation and a revocation** (ruled on r114 and r118): a rotation with the key's revocation in its past concludes nothing (`key_end::conclude_rule_with_seat`); a revocation is no end while a rotation of the key stands, so the key's history counts; the self roster's void of the rotation is the remedy, and once it has voided one, the void and the revocation are the key's end against every later rotation without the void in its past (`key_end::closing_voids`). **Client note:** "this device was stolen" is ONE step for the person: the self roster evicts the stolen key and voids the thief's rotation, two counted acts of one target each, signed together (or in either order); the stolen key then speaks for no one, and no later rotation of it yields the person's key. A person of one key has no roster to void with: it denies a second holder of that key only by ending the identity (its own concurrent rotation forks the key, no successor stands), and founds a new one. Caller duty: present the person's self-roster rows, and each key's rotation record among them (`SeatRow::rotates`). Finality (`seat::final_by_ack(c, law, spec, i, Some((key lane, roster)))`) counts only clean receipts, and a final count protects only voices valid when cast; a `declared` need is never final by acknowledgement. Residual: a person with one key, whose key is stolen, cannot be told from the thief. Caller duty: an honest rotation or revocation names the key's last rows. The cost: a thief's vote in an act a reader acknowledged before holding the end stands for that reader, and one in a final count stands for everyone; the remedy is the members' later count. A newcomer reads the plain cut and the final counts: with none (the default) every voice counts, which is only for a caller with no key lane. `key_end_counts.json` carries the per-(row, key) answers to replay either way |
| who may read a row: the placement a family takes, its audience, the copy rule | `audience::place`, `audience::audiences` over `audience::FAMILIES` (the family model's placement cells, pinned in `data/family_placement.json`), with the room's roster from `seat::live_roster` (`Seats::roster` less the self-revoked keys) and the room's joins (`audience::Joins`: which row admitted each member, the record's `history_on_join`, the past, and the members at each row's own head from `seat::members_at`) | the audience is KEYS: the room's roster, the signer's own keys, the keys a row names. Mapping a key to the nodes it claims stays persist's. A family whose placement cell is not table data answers `Placed::Undecided` naming it (none at this pin; the path is tested over a synthetic table), never a default |
| key liveness against `valid_until` (`KeyRecord`, `federation/types.rs:1365`) | `key_end::well_formed`, `conclude_rule`, `live`, `ended`, `retained` | a row of an ended key lapses only when no live row has it in its past |

## What persist would delete, and what it keeps

Delete, once each family's rule runs through the crate: the gates that refuse for what another row says (the
21 breakers of KERNEL_SEAMS §2.2); the `withdraws` stamp; the fork refusal in `held_head_verdict`; the
sweeps that delete pending cosign and self-roster rows; and the hand-rolled roster-at-receipt reads.

Keep, as KERNEL_SEAMS §8 already says: bytes at rest, the codec and `RowId`, hybrid verification and KEM,
replication and quotas, first-held stamping, the effect executor, SQL indexes and paging, schema and
migrations, and the local operational store.

**Caller duties for content and audience.** A key removal (`content::Kind::KeyEnd`) cuts only where the reader
holds it, so place it at commons, or in every room the key sits in; give `ContentRow::concludes` from the
self-roster count of the person's own key roster. A key's own revocation keeps the end rule, with no instant bound: an honest revocation names the
key's last trusted rows (`ContentRow::tips` on a key removal), and what it names stands, with every row behind it
along predecessors in its room. Two residuals follow, and the duty covers both. Name the last trusted rows whose
prev chains hold no foreign row: a forgery the honest device had already chained onto stands. Never name, or build
on, the thief's revocation: a removal that has another removal in its past inherits what that one names. The residual, stated: a thief holding a key can revoke it naming
nothing and take its unnamed rows out for every reader that had not taken them up; rows the reader acknowledged
stand for it, and nothing else anchors a row: another key's reply or cite cannot be told from one signed after the
revocation that leaves it unnamed (review r83), so it keeps nothing.
A row of a `follows` family (custody, duty, stream:head) names the row it follows by its
family's reference (the ruling G34, `audience::FOLLOWS_REF`): a custody report by `evidence_refs`
(`AudienceRow::evidence`, the content row its blob address resolves to), a stream head by its `sub`
(`AudienceRow::stream`), a duty by `refs.also.cites` (`AudienceRow::cites`): the one cited row of the right family
(a permission), whose family the crate reads from the rows given; give the cited rows too. An owner binding (an
ownership row, `seat::owner_binding`) follows nothing: it is placed by its own scope (0.5.1).
Resolving an address or a stream id to a row is the caller's; the row is placed at that row's scope.
**0.6.9 (persist K16/K17).** A follows-`Same` row (a `custody:ack` receipt, a stream head) takes its followed row's
placement AND audience: its own placement must equal the followed row's (`follows_mismatch`), its own audience (its
signer, the keys it names) lie within the followed row's by persons (`follows_wider`), and its ANSWER is the followed
row's placement and audience, so a receipt reaches whoever its file row reaches, carriage included (`audiences` keeps
it tracking the followed row's final audience through the fixed point). `Narrower` is unchanged. A row of a `follows`
family is placed ONLY by `follow` over its followed row's answer as `audiences` gives it: `place` alone is its OWN
scope and is never its answer, so persist's per-row read must not serve a receipt from `place`. For one row use
`audience::place_following(r, place(r..), by, followed_answer, person)`: `by` the held rows by id (it resolves the
family's rule and `followed_of`, and reads the followed row as held only if it concludes), `followed_answer` the
answer `audiences` gives the row `followed_of` names (carriage included).
A key row states no `cohort_scope` (0.5.3, CC 3.1.3): present `AudienceRow::key_room` on every `key:record` and
`key:revocation` and the crate places it by that, not by `scope`. On a record: `KeyRoom::Room(room)` where its
payload carries `room` (a room key's record, placed in that room as a targeted row and served to the room's
audience), else `KeyRoom::Absent` (the commons). A record names only its own key, its producer (`sub` is the key
itself, its signer), which the named-party check does not reach (CC 2.1, ruled 2026-11-30): a room key's record is
placed in its room whether or not the key is a member yet at the record's head. On a revocation: give
`audience::key_room_of_records` the `room` of every held record of the key its `sub` revokes (finding them by key is
the store's) and present its answer. The narrower placement wins (ruled 2026-11-30): where ANY held record carries
`room`, `Room(that room)`; where records name two different rooms, `TwoRooms`, refused `follows_ambiguous` (a room
key MUST NOT be used in a second room); where none carries one, `Absent`; where no record of the key is held,
`RecordNotHeld`, refused `follows_not_held` and placed once a record arrives, so fetch it. A store that presents no `key_room` (the default `None`) gets the answers of 0.5.2: a key row is placed by the `scope` it
presents, and refused `scope_unknown` where it presents none.
A genesis bundle and what it cites are served to anyone (0.5.3, CC 5.4.6). A bundle is no row: place it by
`audience::bundle_placed` (the commons) and never present it as an `AudienceRow`. Mark each row in the
`refs.also.cites` of EVERY held bundle of the lineage, the one in force and every superseded one (the holders' and
seats' key records, the named transparency services' key records, the seats' bindings) with
`AudienceRow::cited_by_bundle`: `place` answers it the commons, ahead of its family's cell, scope and `key_room`. A
verifier follows `prev` back to the first bundle and needs each predecessor and the records it cites, so a row
cited by a superseded bundle stays public (ruled 2026-11-30). Which bundles are held and of the lineage is the
store's reading (`root`); the audience lane never reads the trust root.
An addressed row (0.6.12, CC 5.1, CC 6.1.9: "There is no `addressed` value of `cohort_scope`, so an addressed row is, on the
wire, a row that states `self` and names one recipient"): present `AudienceRow::recipient` (default none) on a row that
states `self`: its `for_key_id` where it carries one, else its `sub` (the Welcome's joiner); none where it names none or more
than one. For a family whose cell allows `addressed` and not `self` (`mls:welcome`, `census:member:share`,
`census:share:{class}`) `place` answers `Placement::Addressed` with the signer's self (its person's keys) and the recipient
alone; with no recipient it still refuses `PlacementNotAllowed`. A family that allows `self` keeps `SelfCollective`. The
`addressed` word in `SCOPES` is kept for rows that state it.

A row that states no `cohort_scope` (0.6.11, CC 2.6.1.11). Present absence with `AudienceRow::stated_scope` (default
`Some(scope())`: a store that never presents it keeps every answer) and what the reader holds of the genesis bundles that
name the row with `AudienceRow::genesis` (`Genesis::Valid`: a bundle Valid under the reader's anchor names it;
`Held`: held, none Valid, which places nothing; `Absent`). `audience::placement_of(row, genesis)` reads it, in this
order: an accord invocation (`accord:invoke:*`) or accord lifecycle row (`accord:lifecycle`, `accord:lifecycle:*`) at
`federation`, whatever it carries, FIRST (a halt never waits on a bundle and is never refused for its placement); a row
that states a scope at that scope, whatever its value (a placement value is no door refusal: the one door rule is
`cohort_scope` present and paired with its group id, CC 2.1, and is the door's); a key record or seat binding
(`BUNDLE_NAMED_FAMILIES`: `key:record`, `identity:occurrence`) stating none at `federation` where `Genesis::Valid`, else
`Reading::Wait(Needs::GenesisBundle)`; any other family stating none `Reading::Invalid`. `place` calls it for a row
whose `stated_scope` is `None`: `Placed::WaitBundle` (no end, no refusal, no row to name: ask again when a bundle Valid
under the anchor naming the row is held; `copy::route` parks the row on its own id) or `Refusal::PayloadInvalid("cohort_scope")`
(`edition2_payload_invalid`, detail `cohort_scope`). Which bundle is Valid under which anchor, that it is the FIRST of its lineage or names the row
again (a row a LATER bundle names for the first time states a scope or its bundle concludes nothing), and that a record
a later record supersedes still serves the bundle that names it, are the trust root's (`genesis`'s input): this lane
reads the answer, never the bundle. `cited_by_bundle` (serving, above) is a different mark and unchanged.
An `identity:occurrence` is placed by `place` at the `cohort_scope` it states, like every row (CC ruling 2026-12-02); where it states none and a bundle names it, it is a seat's binding (above). CC 5.4.6's sentence that it is placed at the cohorts its owner's bindings are placed at is the PRODUCER's duty: the producer states the scope. `audience::place_occurrence`, `place_occurrence_in`, `OccurrenceOwner` and `OccurrencePlaced` (0.5.4) were deprecated in 0.6.12 and are removed: use `place`. For every other row at `self` the author is the signer, and
the nodes are `audience::receives` (below), not a composition of your own: call it with `seat::live_owner` as the owner.
Give `audience` its persons as `audience::PersonsOf` over the seat model's one persons function: `voice` is
`seat::Persons::voice` and `keys` is `seat::person_keys`. A key of two persons, an agent's key, a key that revoked
itself or an evicted genesis key counts as no person: its rows carry none of a person's self or addressed rows. Decode `history_on_join` with `audience::History::from_word`: a
word it does not know is absent. Served is not readable: the audience is who may be served a row, not who holds its key. A later
joiner is served the room's older rows, and through the copy rule (`audience::carried`) a joiner may hold the
room's whole named reply chain as ciphertext it cannot read; the tier gives it the current epoch's key only, and
`history_on_join: full` acts only on a kept stream, through the producer's own key grants within the catch-up bound
(`audience::history_of` reads the word; the bound is the caller's).

## What a store may drop beneath its own checkpoint (K29, 0.6.11)

`head::purge` already says what a checkpoint may reduce to a stub, over the whole store; K29 adds the gate and the
per-row answer. `head::drops(store, own, now, reading, &checkpoint)` answers for every held row, and
`head::may_drop(.., &checkpoint, &row)` for one (it reads the whole store each call), with `Retain::Keep` or
`Retain::Stub(entry)`. As CC 2.7.10 says: "It MAY then drop the bytes of rows beneath a checkpoint, as this section
allows." A checkpoint is "a row under its own key that names the held rows no held row names", so the licence is its
past, and only the node's own: "A checkpoint binds nobody". A checkpoint whose `signer` is not `own` licenses nothing;
a row above or concurrent with the checkpoint is kept. Beneath it the answer is `purge`'s: the stub keeps "the row's
digest, the digests it names, the fields a rule reads, and its conclusion"; "Any other act is kept whole, with its
receipts and every cut of it" (an act not final at the node's own head); an open window, and a row `Entry::duty`
names (the never-purge list; a deletion duty outranks it) are kept. Caller duties: pass `checkpoint` as your own
row (`id`, `signer`, `names`; it need not be in `store`); set `Entry::duty` and `delete` from the sections that keep
bytes (the crate cannot see them; `key_end::bytes_retained` and `withdraws::kept` say two of them). No clock beyond
`now`, which purge reads for windows. Model: `purge.may_drop`, `check_retain.py` (mutations
`others_checkpoint_drops`, `concurrent_drops`, `unfinal_dropped`, `stub_drops_names`, `kept_set_unread`).

## What the crate does not cover

- **Signature verification.** A row reaches the kernel verified (`verify_federation_tier_ingest`,
  `federation/attestation_admit.rs:1015`). `cosigners()` must list verified signatures only.
- **CBOR and COSE decoding, canonical bytes and hashing.** The kernel takes the digest persist computed
  (`compute_persist_row_hash`, `federation/types.rs:5138`). A checkpoint's digest of folded state is
  persist's to compute and sign; `head::purge` returns only what the checkpoint names.
- **Storage and incremental evaluation.** There is no `HeldSource`, no read set and no answer cache here
  (KERNEL_SEAMS §5.4). Persist calls the crate over the rows an answer reads. `graph::Graph` is quadratic in
  the rows it is built over, so a call over the whole store is the wrong shape.
- **Transport and routing.** `route` (hold, offer, serve, relay, park, discard) is not stated; KERNEL.md 9
  lists placement as table data not yet written.
  The `route` module (0.5.2) is not that: it answers which of a node key's signed `transport_destination` bindings
  is in force, and moves no row (below, "The route row in force for a node key").
- **The fold default** (CC 3.5.1), which `precedence_winner` (`federation/precedence.rs:145`) implements for
  one signer's chain. It stays persist's until the expression language is carried.
- **The key plane** (`community_dek.rs:545`, epoch identity) and **private-room bindings**. (0.5.2: the epoch rules
  over rows, a minter's next epoch and the writer's own key that covers the removals held, are `epoch`; the keys
  and wraps stay persist's.)
- **Effects and drafts** (KERNEL_SEAMS §5.6, §5.7). The crate returns answers, not effects.
- **Classification of a raw row into a family**, and the table loader. The crate takes the tables as values.
- **An agent's owner on its duty seat.** The kernel does not read the owner's statement on an agent's duty seat
  yet (CC 4.5.4, `founding_duty_holder_agent_owner_unsigned`). Until it does, a caller must not present an
  agent's duty seat without the owner's statement having been checked at the door.
- **A proposal's stated end** (`expires_at`). The kernel reads it as the text states it: required, after the
  proposal's `asserted_at` and at most 30 days later (`seat::proposal_expiry_valid`, `seat::PROPOSAL_MAX_DAYS`). See
  "Invitations expire" under Lane C.
- **A poll** (CC 4.5.13, CC 6.1.9). A poll is a tally signed by the period's tally member: its rule and its close
  are stated by its own opening row. It is not a window here.

**The act-to-policy binding** (unreleased).
- `SeatLaw::acts` is the Constitution's `governance_policy_acts.tsv` as `ActRule`s, and `SeatLaw::kinds` maps a
  founding row's scope to its object's kind. A law with `acts: None` binds no act to a policy; the binding is
  then the caller's, as before.
- `seat::act_of(law, get, row)` is the act a counted row is, and `seat::policy_for(law, act, scope, kind)` the
  policy rows it may take: ask these rather than keeping a list of your own.
- With `acts: Some(..)`, the seat rule refuses a counted row whose stated policy its act may not take
  (`act_of`, `policy_for`). A fixed act refuses a different stated policy and accepts its own or none; a row's
  choice (`row`) is one of those listed, stated. A protocol row (`cosigned_act`, `community_remove`,
  `wa_adjudication`: `Policy::Protocol`) is counted under the room's protocol in force, over the protocol's body
  (the members; an infrastructure community's founders): a row counting another body concludes nothing.
- You MUST implement `SeatRow::consensus_protocol()` on a community's records. It defaults to `None`, and with
  `None` no room has a protocol: no removal and no admission under the room's protocol concludes in any room.
  Present the founding record with its protocol, a word of the closed set (`seat::RoomProtocol::parse`:
  `unanimous`, `majority`, `quorum:{m}/{n}`, `weighted:{rubric}` for a community), and its
  `cohort_subkind()` (`infrastructure` for an infrastructure community). A quorum's `m` is the word's; a weighted
  protocol's weights and threshold are the declaring record's `weights()` and `need()`. A counted row's `need()`
  is never read under the protocol. Read the protocol with `seat::protocol_of(p, obj)` or `seat::protocol_record`
  (the row's past) rather than from any other row: it gives the newest change of the record there (a counted
  `record` offer carrying `consensus_protocol`, ordered over the concluded rows), or the founding record's. Emit
  the notice `hard_case:community_consensus_protocol_change` for a change.
- An infrastructure community counts M founder voices, the record's M (absolute, at least 2, never lowered), over the
  `founder` seats at the row's heads (`counted()` `founder`; nodes in no base); it is live while its active founders
  number at least M + 1, and stalled its founders admit and remove nothing. Found it in scope `founder`, entrenched,
  its word stating N = the founders it seats and M their strict majority. Add a founder only by a founders' amendment:
  a change of the record naming the key in `to()` with `role()` `founder`, signed by it, restating `quorum:{M}/{N}`
  for the founders after it, counted at the present M. Refuse any other word at your door
  (`federation_community_consensus_protocol_violation`). A stalled room's recovery widening (`SeatRow::bundle()`) is
  undecided with no trust root read: give the seat rule one (`CutSpec::trust_root`, returning a
  `root::RootReading` over a `root::Root` of the bundles, revocations and the root's lane rows you hold, this node as
  its `Reader`, and each key's identity type from its key record), and `seat::recovery_verdict` judges it.
- The trust root (`root`): present each bundle as a `RootBundle`, its statements' signatures checked; present root
  grants and acceptance edges as rows of the root's lane (`RootGrant`, naming the rows in their own past). When a
  holder's own node signs a bundle, have it also write an acceptance edge to that bundle, so the bundle is in the
  past of whatever the holder signs next: that closes, for an honest holder and at no cost, the residual the kernel
  states: "a holder's statement over a sibling bundle is not ordered against its grant, so it is not read; a grant on one tip is judged by the rows in its own past". It can matter only where that holder's voice is the deciding one of an exact majority, and the
  statement over the sibling and the grant on the one tip are held evidence the other holders can cite when they name
  both tips.
- A holder's halt is a row of the root's lane with `RootGrant::halts()` true, its signer the holder; `Root::halt_in_force`
  says whether it halts for a reader (0.16.0: a holder of ANY bundle in force there, not only one common to them; its life is `accord_halt`). A halt counts nobody, so it halts wherever its signer is a holder in force,
  a rule-6 double signer included. In every count at a head (a grant resolving there, a rule-3 bundle settling
  it) a double signer at that head has no say, under either key, and at a later head it counts as any holder. The
  residual: "a reader stalled at b0 leaves it by acknowledging a bundle that counts over its own past without the
  double signers, or by re-rooting. So a strict majority that double-signs can stall a reader that saw the bad
  side first, and cannot capture it."
- The root fold is over holders by identity (0.5.2, CIRISKernel#63): a signed routine rotation of a holder's key
  (`RootBundle::rotates`, the old key signing the bundle) is no removal of that holder. Beside an open sibling bundle
  that keeps the old key, the two are no cut (rules 5 and 6 do not read it), a reader holding both is at both tips,
  and the holder is in force under BOTH keys: a halt under either takes hold there, and after a bundle names both
  tips only the new key does. `Root::in_force` gives keys, so at unjoined tips it can list two keys of one holder:
  count holders with `Root::holder_at`, as `grant_in_force` does. Present `rotates` exactly where the bundle cites a
  new key record for an unchanged `holders` identity reference outside a recovery (WIRE_MAP G43); the kernel sees
  keys, not identity references, and reads a declared rotation only where the old key signs and the new key is new
  to every predecessor (a "rotation" onto a key a predecessor seats is a removal). A real removal of the holder on
  another tip takes the rotated key out of the fold too. A holder that one tip RECOVERED is common to tips whose
  charters differ too, in force under the recovered key alone (the key the recovery retired is out); nothing new is
  passed for it, `Root::in_force` answers it (CC 3.2 T6; the holder then counts in `holder_at`). A statement under a key
  its own holder revoked with no bound counts in no later bundle, so it makes that holder no double signer: pass every
  revocation row, as before, now with `Revocation::past`: the bundles the revocation row has in its own causal past (a
  key's statement over one of them stands against the revocation, bounded or not, CC 2.4.1.1). `Revocation` gained the
  fields `past` and `acknowledged_first` (a struct literal adds them; `Revocation::own` gives none, and then nothing is spared, as before).
  `acknowledged_first`: the bundles whose act this node acknowledged by a row of its own that has no such revocation in its own past
  (CC 2.4.1.1, "An act a reader acknowledged keeps all three for that reader"). **A bundle this node merely held first is NOT among
  them**: "Holding a counted row first spares no voice on it." Do not pass what was only held before the revocation arrived. A spared
  voice counts in its row's count and its holder is among those that count is taken over, bounded or not ("A voice that stands counts
  in that row's count, and its holder is among those the count is taken over"); the holder is out of every count that is not spared. A settled act counted over the bundle
  spares it too, for every reader (CC 2.4.1.1, CC 2.7.5): pass the lane's receipts and t as rows of the root's lane, by two defaulted methods of
  `RootGrant`. `acknowledges()`: the acts (bundle or grant ids) a receipt row acknowledges, its `Row::signer` the member that gives it;
  state only receipts whose past and placement you hold. `cut_threshold()`: on a row that states, for one act, the number t of voices that can cut it
  (no text gives t for a root's act: you state it). An act with no t is settled by nothing, and a root passed no such rows reads as before.
  Settled: receipts from n - t + 1 of the n members the act's head seats that are not revoked with no bound, counted by holder, none by a signer of
  the act. It spares in rule 6's double signers and in the counts read for a reader's lineage, not in the bundle's own count (the act already
  presupposes that count). A recovery and a signed rotation of one holder on two tips both count (CC 3.2 T6):
  count holders with `Root::holder_at`, which reads the two new keys as one voice. **Caller duty:** that the new key's record is of the same
  identity as the old (its `iss` the holder's identity reference) is the store's to check; the kernel cannot (WIRE_MAP
  G43).
- The old key's halt beside an unjoined rotation takes hold (the sibling still seats the holder at it). The holder's
  remedy, if the old key is at risk, is to revoke it with no bound: where the rotation is held the holder goes on under
  the new key; at a reader holding only the sibling the holder leaves the live holders until the join (Stalled, never
  lost).
- A reader holding only the sibling answers a halt under the new key `halt_signer_not_in_force`. Keep the row, do not
  latch it, read it again when a bundle of that lineage lands, and do not carry it onward meanwhile. So a holder who
  has rotated and must halt before a join signs the halt under both keys; and a holder joins before it rotates where
  it can.
- A holder's two rotations of its own key on sibling bundles are no cut, but the holder signed both: it is a rule-6
  double signer at that head (by holder, under any of its keys), with no say in any count there (the siblings' own
  majorities, grants) until a bundle names both tips; its own statement on each rotation stays its consent to its own
  seat. Its halt halts under any of its three keys (the old one and both new ones). The join seats one key, and only
  that key halts after it. The edge: with three holders and one rotated twice, every count needs both of the other
  two until the join.
- A settler of a contested head is a bundle at that head naming the contested siblings, with `RootBundle::settles`
  the one that stands, and carrying that sibling's holders, seats, charter and recovery commitments unchanged (it
  states nothing of its own); it is counted over the holders with a say there. Holders a later line removed can halt
  a reader that has not yet settled onto that line.
- Once the node holds a settler that decides a head for its reader, it re-acknowledges the reader's newest held
  line on the sibling that stands (b2 and b3 in the stall world) as its own mechanical act, with no step for the
  person: an acknowledgement settles only over its own past, so the earlier ones made before the settler do not.
  A holder that signs two settlers at one head naming different siblings has no say in settling that head.
- The fork-point residual: "At a fork point the honest line's removals are not yet in force, so the holders it
  removed keep a say there. With one turncoat (a double signer of the bare-majority step), they can force a split
  among those with a say, and hold a reader whose devices saw both sides at the fork point, where it reads them as
  holders and they can halt it. The exit is re-rooting, or one of them signing the honest settler."
- The per-device cost: "The settler's protection is per device, not per person: if one of a person's devices settled
  past a contest while another concurrently acknowledged the other side, the person is stalled at the fork point,
  and a say-majority there (which can include holders the honest line removed, plus one of its own signers turning)
  can decide it the other way, overturning the settled device."
- A community's protocol is a word of the set under which no one voice decides (`seat::community_protocol`): not
  `quorum:1/{n}`, not `founder_only` (a family's: `seat::CommunityKind::Family`, `seat::kind_of`), not a weighted record one of whose
  weights reaches its threshold. A change of its record states no policy and meets both the protocol in force and
  `default_standing`.
- There is no open admission (Eric cut `open:self_admit` for 1.0): a public room is an ordinary invitation-only
  community anyone may read, and membership comes only by `community_invite`. A record still declaring
  `open:self_admit` names no protocol. A key's own signature on the row that seats it is its acceptance, never a
  voice of the count (CC 2.7.5).
- A family: present its founding record with `group_kind()` `family`, its founders as the `duty_holders` entry
  `founder` (no other entry: a duty map refuses the family), and its `consensus_protocol` (any of the set). The
  WIRE carries no `duty_holders` on a family (CC 2.6.1.4: the map is on a community's founding record only; CC
  3.3.4): its founders are the `members[]` entries whose `role` is `founder` (every other member's role is `member`;
  a roster member's role is `founder` or `member`, absent never null). The caller DERIVES `SeatRow::duty_holders()` =
  `[("founder", the members whose role is founder)]` from `members[].role`, and presents it so. Nothing
  signs as the family. Under `founder_only` state `counted()` `founder`; a promotion is an offer of scope `founder`
  the member accepts, a demotion an unseat of `founder`; a one-row admission with the role is an offer of `member`
  carrying `role()` `founder`. Present `protocol_entrenched()` and `dissolves()` where the
  record carries them, and ask `Seats::dissolved` whether a group is gone. No last-founder rule is the kernel's.
- A demotion and a removal are both counted as a removal, and differ in what they end. In a family, an unseat of
  scope `founder` is a DEMOTION: the founder role ends and the member seat stays. An unseat of the member seat is a
  REMOVAL: it ends every seat the key holds in the room, member and founder alike (one end ends every seat in its
  class). In an infrastructure community the founder seat is the founding seat itself (founded in scope
  `founder`), so an unseat of `founder` there is the removal, and the key holds no seat after.
- State `counted()` as the act's own body or not at all: the members for an admission, a removal, the recall, the
  lift, the election and a change of the record; `duty` for the duty holders' acts; `founder` in an infrastructure
  community; the accord's holders; a self roster's own seat. Any other `counted()`, or an `over()` naming another
  object, concludes nothing.
- The row that ends one duty seat by a count, `duty_seat:end` (CC 3.1.3; CC 4.5.13 "Recall"; CC 4.5.4), is presented as
  a `SeatRow` of kind `SeatKind::Unseat`: `obj()` the room, `to()` the one holder (the one key the wire row's `holder`
  names), `scope()` the one duty (the wire row's `duty`), `head()` the newest counted roster heads the row names in
  `refs.head`, and the policy the table gives the recall (`moderator_recall`) or none. The wire row has no target and
  names no row that seated the holder, and none is to be derived from it: do not look up a conferral or a founding row
  to name. The kernel ends the holder's seat for that duty however, and however many times, it was seated, the founding
  record included, and ends nothing else (not the holder's member seat, not another duty, not the room). It judges the
  row on both counts, the members' recall and the duty holders' withdrawal, and the end stands where either is met;
  `counted()` is not read for it. A row naming two holders, or a duty not in force in the room, concludes nothing. Ends
  concurrent at one head all stand and none forks the roster.
- A weighted record's `weights()` name each key once.
- The edge: two concurrent changes of a room's protocol that disagree leave no protocol in force, so removals wait
  until a change names both tips under the protocol the common members had (CC 2.7.8's wait, from the protocol
  side; an old past is the weak-subjectivity edge).
- A counted row's `regime()`, where you state one, must be the protocol in force in its past, or it concludes
  nothing; the kernel derives the regime it waits on at tips.
- A node's seat (`seat::NODE`) over an infrastructure community is on the roster, no voice and in no base. A
  counted seat of scope `node` there stands on the founders' count alone (no acceptance asked); every other seat
  needs the seated key's own consent. `SeatRow::consent_one` is gone: no flag on a row waives an acceptance.
- `seat::kind_of` gives every founding row a kind: a scope `SeatLaw::kinds` does not name founds a community.
- The store's query: `seat::policy_for(law, act, scope, kind)` gives the policy rows an act may take and whether
  the row chooses. `seat::act_of(law, get, row)` gives a row's act; `seat::kind_of` gives an object's kind.
- The windows' specs (`window::WindowSpec`, chosen by a row's `window()` name) stay the caller's: no act binding
  reads them in this tag.
- The election's seating is the one act read from the policy the row states (`Policy::Ranked`), and of
  `moderate` only.

**The countersign of a one-seat affiliation** (CC 4.4.3.12; the Constitution's formal/affiliation/Affiliation.lean).
Present:
- the affiliation's record (its founding row, and each counted change of scope `record`) with `SeatRow::official`, the
  designated official's key, and `SeatRow::overseen_by`, the record member `overseen_by` (optional, one group id: the
  body that conferred or oversees it), whose `review` holders may countersign. Each version is a whole record: one
  stating no official names none;
- a countersign as the outside key's own voice on the act's row (the Constitution's G15): a cosigner of the act
  (`SeatRow::cosigners`), not a separate row. The act names, for an overseer's voice, the overseeing body's rows its
  `review` seat stands on (its basis);
- a removal of a member of an affiliation as a counted Unseat of scope `member` under `affiliation_member_action` or
  `cosigned_act`, `counted` `officer`. The deciding seats are the officers: a member whose seat carries `role:
  officer` (`seat::OFFICER`; the founding record lists the first officers in a `duty_holders` entry `officer`, and an
  appointment carrying the role, with the appointee's acceptance, seats one later). Every counted act of an
  affiliation is counted over its officers (`counted` `officer`); with no officer it is dissolved. With one officer
  the removal on the officer's voice alone concludes as a proposal (held) and is in force only with an eligible
  outside voice on its own row (the designated official, or a review holder of `overseen_by`, read in the act's own
  past); an ineligible outside voice refuses it; with two or more officers it decides on two voices at least, the
  member removed apart.
- with one officer, every other counted act of the affiliation but an admission of a member (no role) is a proposal
  the same way: a lone act, an appointment carrying the officer role, any unseat, a change of the record, a
  dissolution, a license seat. Its countersign is a voice on that act's own row; a change of the official is
  countersigned by the official it replaces or an overseer. An onward trust edge on behalf of the affiliation, and its
  own licence, are such acts: present `SeatRow::edge_body()` (the group a `delegates_to` row speaks for, or a
  licence's authority); `trust_rows` walks or honours it only where `seat::countersigned` holds.
- officers are counted by person (`seat::Persons`): another live key of an officer's person on its act is the officer
  itself, never its countersign. The person relation is read in the act's OWN past, as every count reads it: a
  verdict for a presented row is fixed by its past, so a binding of the official as the officer's own device written
  concurrently with the act, or after it, leaves the countersign standing (the unlinked-keys residual).

**A duty holder's lone acts** (CC 4.5.5, CC 3.1.9.2; CHANGELOG). Present each by its family, its parameter as
`family_param()`: a quarantine marker (`quarantine:{state}`) as `SeatKind::Quarantine` (`target_key()` the key, the
state `withhold` or `release`, a release's `target()` the withhold it supersedes, signed by the holder that withheld it), a slashing verdict (`slashing:{outcome}`) as
`SeatKind::Slashing` (`target_key()`, the outcome `proven_rogue` or `not_proven`), a takedown notice
(`takedown_notice:{basis}`, the basis opaque) as `SeatKind::TakedownNotice` (`of()` the content row), each with `obj()` the room, `head()` the newest
counted changes in its past, and the members' `moderation_overturn` window named (its `window()`, and its
`WinKind::Open`); a reconsideration (`reconsideration:{grounds}`) as `SeatKind::Reconsideration` (`cites()` the takedown, `outcome()`
`reversed`, `partial` or `upheld`); the members'
lift of any of them as an Offer of scope `act`, `cites()` the act, under `moderation_overturn`, naming the
objections. Ask `seat::act_in_force` whether one is in force for a reader.

**A seat from a root grant.** Present it as an Offer of `Conf::Root`: the OWNER's acceptance of the grant (CC 3.1.2.1; CC
2.6.1.9: "On a reply to a root's grant (trust:confers), the author is the owner of the key the grant names and the sub is the
grantee"). `bundle()` the grant's id, `scope()` the grant's duty, `obj()` the room the grant names, `to()` the key the grant
names (the grantee, a node or an agent), `signer()` the owner of that key (the acceptance's author), and `cites()` the one
owner-binding of the grantee's key it is made under (`refs.also.cites`; present that binding among the rows as an Offer of
scope `owner` over the key, `to()` the owner). Give the seat rule the trust root this node reads (`CutSpec::trust_root`, a
`root::RootReading` whose `identity` is each key's identity type from its key record). The seat lane reads a root grant's
acceptance through the standing reading (`standing::owner_of`, via `seat::root_reading`), so a root seat stands only on an
acceptance that reading accepts. Each refusal is a registered outcome and concludes nothing: `acceptance_by_grantee` (the
acceptance is signed by the grantee's own key; named first), `grantee_has_no_owner` (the grant names a person's key, which no
owner-binding binds: `Identity { user: true, node: false }`; "A pipeline with no owner has no acceptance, and its grant
confers nothing"), `acceptance_other_binding` (it cites no owner-binding, or two, or a row that is no binding, or one that is ended),
`owner_binding_other_key` (the binding names no key, or another key than the grantee's) and `acceptance_not_by_owner` (the
acceptance's signer is not the owner the binding names; both were `acceptance_other_binding` before 0.9.0). A cited binding not held seats nothing yet (`cited_binding_not_held`): name it among the row's `names()` so the row waits on it. The grantee, not the owner, holds
the seat: onward hops under it are ordinary `Conf::Seat` offers signed by the grantee; whether they pass is the charter's
(`RootView::sub_delegation`), never the row's `sub` mark. The grantee does not accept the seat itself: the owner's acceptance
is the consent (`seat::root_reading` is public, for the reason of a refusal).

**The moderator election and the lock** (CC 4.5.13 and CC 4.5.4 at `c44b7c16`, 0.13.0; `models/causal_kernel/ELECTION.md` holds each rule with its sentence and a case for it). Nothing signed opens an election, and nothing closes one. A community with no duty holder is LOCKED, from its founding where the founding seats nobody. Its election is named by what every node holds: the room and the latest seating rows that count, read in the causal past of the row that names it (`seat::ElectionId`: the host hashes it, the kernel never does). **Read this first: an adopter with its own `CutSpec` that does not answer `election_counts`, `election_stands` and `room_locked` gets rooms that can never elect, with no word** (the defaults fail closed: no acceptance concludes or stands, every room is locked). Run `seat::election_wiring(c, law, &your_spec, acceptance, &locked_room, &open_room)` once over a small world of your own rows (an acceptance that concludes and stands over a room locked in its past, and a room with a duty holder), the world concluded under your own spec: it returns the names of the answers your spec does not give like the kernel's, empty when wired (`tests/vote_wiring.rs`). Every wrapper in the crate (`WithOrder`, `WithRosters`) forwards all three. `SeatCut` cannot answer them (its rows are not `KeyEndRow`): wrap it, or implement the three over your row type.

Present:
- each ballot as `SeatKind::Ballot` (its `ranking()` best first, up to three; more is a void ballot), each decline as `SeatKind::Decline`, and both with `election_id()` the id they name; a withdrawal of a ballot or a decline as `SeatKind::Withdraw` with `target()`;
- the acceptance as an Offer of `moderate`, `Conf::Group`, policy `moderator_election`, signed by the winner, `to()` the winner, `election_id()` the id, `head()` the heads whose roster elects, `set()` the ids of exactly the ballots, withdrawals, declines, resignations and the revocations and evictions that show a person has no key that stands, which it counted over. A set that is not exactly the rows of the election in its causal past concludes nothing;
- the windows as `SeatKind::WindowHeld` (`window_cand()` the candidate whose grace it holds, none for the ballot window) and `SeatKind::WindowLanded` (`window_held()` the held row), both signed by one roster member, each at the signer's own instant (`asserted()`): the ballot window is 86 400 seconds, a candidate's grace the record's `election_grace_secs` (`SeatRow::election_grace_secs`) or 86 400. No node's clock is read. Where `law.early_close` is `On` (the default) an acceptance counted over one ballot of every person of the electorate needs no landing;
- **no age row, no guardian's binding and no clock is read** (CC 4.5.13, ruled at pin rc24 53f85465): the count and the lock read neither a minor band nor an accountable root, and a duty seat's stated end does nothing until a landing closes it (no part of 0.13.0; the landing is read since 0.20, `models/causal_kernel/SEAT_END.md`: see the bullet on a seat's end). A member in a minor band is barred at their own node: **your client must offer no acceptance of the election to a person whose own band is minor** (they may decline; the members may recall);
- three answers the seat rule cannot give from `R: SeatRow` alone, which the adopter gives through the kernel (as it gives `landing_stands`): `CutSpec::election_counts` by `seat::election_counts` (does the acceptance conclude over its own causal past), `CutSpec::election_stands` by `seat::election_stands` (which acceptances stand: the larger set; two different sets of equal size stand for nobody; the early close and the landing as the rows held show them; a candidate's grace passed over), `CutSpec::room_locked` by `seat::room_locked_in` (is the room locked in a row's past). **The defaults fail closed**: no election concludes or stands, and a room is locked, until the adopter answers;
- `law.lock` (`seat::LockLaw`, `AsText` the default: locked from the founding where the founding seats nobody; only `NotRead` unlocks) and `law.early_close`. **State both in a hand-built law.** What the lock stops is `seat::LOCK_CLASSES`, held to `data/lock_table.tsv` (`tests/lock_table.rs`): a counted act over a locked room, a proposal of an admission and every acceptance of one are stopped with the reason `community_locked`; a ballot, a decline, an acceptance, a window row, a resignation, a person's withdrawal of their own row, and a report, objection or vote on a moderation action are not. A post is the node's own door's matter, not the reading's;
- **A deputy's act** (CC 4.5.4, CC 4.5.5; `models/causal_kernel/DEPUTY_ACT.md`). The new host fact is `SeatRow::under_edge()`: on a lone act of a duty (a quarantine marker, a slashing verdict, a takedown notice, a content withhold, a lone removal of an agent's key), the deputy's edge the act acts under. Default `None`: a host that fills nothing reads as before, no act is a deputy's. **Fill it from `refs.also.under` of the act, a set of exactly one** (answer 6 of the Constitution session's answers of 2027-01-01 on CIRISConstitution#338), and name the edge among the rows the act names, so that the act waits for it. An edge's own stated end (`expires()` on it) closes as a seat's stated end does, by a held row naming the edge and its landing (answer 7). The edge is a duty-scoped offer (`Conf::Own` or `Conf::Seat`) whose `under()` names the delegator's seat row or another edge of the room; the deputy accepts it (an `Accept` of it, or a cosignature of its `to`); `sub()` is true on an edge that lets its delegate appoint a further deputy. The edge still seats nobody, but **it now concludes** where the row it hangs from is held (it concluded nothing before 0.20); it is no seating row of an election and no counted change of the room's heads. The act counts where its signer is the edge's delegate, every edge of the chain (at most `law.depth`) covers the duty and is accepted, each hop is within the scope of the edge above it and that edge grants `sub()`, no edge of the chain is withdrawn by its delegator or its delegate with the withdrawal in the act's past, and the delegator of the top edge holds the duty at the heads the act names. An act that fails any of these concludes nothing. `seat::change` and `seat::own_conferral` read a row lookup now (a hop under a root grant's seat is still a change).
- **A duty seat's stated end** (CC 4.5.13; `models/causal_kernel/SEAT_END.md`). The seating row (an offer, a founding record) states its end in `expires()`. The end closes by two rows: a held row presented as `SeatKind::WindowHeld` that names no election and names the seating row in the new `SeatRow::window_seat()` (default `None`: a host that fills nothing reads as before, the stated end closes nothing), at the signer's own instant `asserted()`; and a `SeatKind::WindowLanded` whose `window_held()` is that row, signed by the same key. The signer is a member of the room at the newest counted changes of the held row's past. The end has run where `asserted()` is not before `expires()`; no clock is read. A landing in a row's past ends the seating row's duty seats for that row (a member seat stays); a row without it reads them standing. The lock, `election_now` (`cites`) and `lock_since` read the end as they read a withdrawal. These two window rows are "any other window of the room" to the lock: stopped once the room is locked.
- **The lock reads a window's two rows** (CC 4.5.13; `models/causal_kernel/LOCK_WINDOWS.md`; the Constitution session's answers of 2027-01-01 on CIRISConstitution#338, 4 and 5). Exactly four windows are stopped in a locked room: a receipt or a landing whose opener's `window()` (before any `@`) is `default_content`, `default_standing`, `default_irreversible` or `community_invite` (or, where the law binds acts, whose acts-table policy row is one of them) and that has the lock in its causal past concludes nothing. Every other window goes on: the election's ballot window and a candidate's grace, the members' fallback on a report, the members' check on a holder's act (`moderation_overturn`) and the end a seat's row states ([`SeatKind::WindowHeld`] and [`SeatKind::WindowLanded`] naming an election or a seat). A host passes nothing new. `LOCK_CLASSES` has `window_row` (an election's window), `fallback_window`, `check_window`, `seat_end_window` (each exempt) and `other_window` (the four, stopped); the cell of `window:{state}` in `data/lock_table.tsv` says so, phrase by phrase, and `tests/lock_table.rs` holds each class to it.
- **A list that removed a key it never had (CIRISKernel#222; `models/causal_kernel/KEY_IN_ROOM.md` 2e).** A removal of a key the list did not have when the removal came ends nothing of it, and the addition after it stands. One reading asks it, `had_over` / `removal_had`, over the rows the reader holds and the spec. **Three public functions take the spec now (a signature change):** `seat::place_reading(law, spec, own, r, k)`, `seat::kinds_at(c, law, spec, row, k)` and `seat::kinds_at_in(law, spec, rows, row, k)`: pass the spec you pass to `Seats::new`. Where your store supplies a `KeyView`, it must answer from facts fixed before the read and must not call the kernel again over rows that hold the removal being asked of: the crate's nested reads are over strictly fewer rows and need no guard, a view that reads back would not be.
- **A person's acceptance of a duty seat states `adult`** (CC 4.5.4, "The holder's own statement"; `models/causal_kernel/DUTY_ADULT.md`; `seat::AdultLaw`, `law.duty_adult`). **This release does not read the rule** (`NotRead` is the default, in `SeatLaw::default()` and so in `tables::seat_law_text()`): the kernel is pinned to `rc25`, which has no such rule, and any acceptance takes a duty seat as before. **It is read from the re-pin release on.** Until then a host that wants to show a person which acceptances WILL be owed sets `law.duty_adult = AdultLaw::Asked` and asks the room answer. A host passes ONE new fact on an acceptance row: `SeatRow::states_adult()` (default `false`: not stated), true where the row states `adult`, the person's own word that they are an adult and no band. Under `Asked` it is read on the acceptance row that answers a conferral, and on the election acceptance (the offer the winner signs). A person's second signature on a conferral takes no duty seat; the conferral stands meanwhile, and a later acceptance row of the SAME conferral that states `adult` seats them. Not asked: a founding record, a deputy's edge, a member seat or any other acceptance, and a key that is an agent's or a node's place (its acceptance is its owner's, kept as decided). The refusal is named `duty_acceptance_adult_unstated`: the seat is not taken, nothing is withdrawn. A room whose only duty holders have not accepted again has no holder (it is locked, read-only; its election is as for any locked room). A scene file states `duty_adult` only where it is `asked`; a file that does not reads as not read.
- **The acceptances owed** (`RoomAnswer::owed`, the same answer as the lock and the election id; `Seats::acceptances_owed(room)`): for each conferral or election outcome that stands and whose person holder took no duty seat because an acceptance of theirs exists and states no `adult`, an `Owed` (the conferral or election row, the duty, the person who must sign, and the reason `OwedWhy::AdultUnstated`, whose `as_str` is the text's token `duty_acceptance_adult_unstated`). Empty when nothing is owed and always empty under `NotRead`; a holder who accepted again is not on it, and neither are a withdrawn conferral or a holder who left. **A conferral that no row of the holder's accepts, in any form, is not on it** (the list is for an acceptance that exists and states nothing; an unaccepted conferral is already an offer to sign). It is read over every concluded row, not per head: asked with heads, only the offers in those heads' past are kept, and acceptances are not re-read at the heads (an approximation, kept as decided). The Server asks it, one answer per room, to raise the request to the person to sign (CIRISServer#1184).
- `seat::room_answer(c, law, spec, room, heads)` answers a host's question for one room: whether it is locked there, where the lock comes from (`LockSince`: the founding, or the latest rows that end a seat: the rows to look at, not each a proof of the last holder's), and the id its election has there. A head not held or not concluded, or no head at all, is a `RoomWait`, never an answer over fewer rows.

- **`seat::election_now(c, law, spec, room)` (0.16.2) is the question of a member's node: who has voted, who has won so far, and what the winner's acceptance must name.** Do not work any of it out yourself. It reads
  every concluded row you pass, not the heads alone (a ballot is in no head's past). Offer the acceptance to `winner` only, signed by them, with `head`, `set` as `set()`, `cites` beside it, and ONE of `landings`, named
  directly, unless `early`. `winner` is provisional until there is a landing or `early`. `windows` are the held rows of the election with what closes each; an open one is a member's to land;
- **what each row of an election must have in its own past**, since the id and the lock are read there and a row that misses one seats nobody, with no word (`check_election_now.py`; `cites` above holds what the
  acceptance needs):
  - a ballot, a decline and an acceptance name the seating rows their id is the digest of; with a conferral the holder did not sign itself, also the holder's ACCEPTANCE of it, without which the conferral is no seating row;
  - for a room never seated they name the founding record. `ElectionId::tips` is empty there; where the founding record seats a duty holder (a record one person signs with no map of holders does) `tips` is that record;
  - the acceptance names the end of the last duty seat where that is the holder's own laying down. It is not in `set()`;
  - `set()` is exact both ways: every ballot, decline, withdrawal of either and withdrawal of such a withdrawal, resignation, and row that leaves a person with NO key that stands; and nothing else. A device revoked
    while another of its person stands is not in it;

Who holds a duty is read by key. A key is no holder when its person has no key that stands (`Ctx::holder_stands`): a revoked key, a key whose revocation stands with no rotation of it, a rotated key whose successor is revoked; a revoked DEVICE key that held a duty is still a holder where the person whose own roster names it has another key that stands (CC 4.5.4). A registered agent holds no duty as a person.

## Re-asking

Every answer persist asks tells a row that waits from one that concludes nothing, and a wait names the row it
waits on. Hold the row, index it under that id, and ask again when a row of that id is held; ask nothing again on
any other arrival.

- **A row offered whose names are not all held** waits in `held::Held` (`Held::waits`); `Held::lacks(id)` gives
  the ids it still lacks, ascending. It is kept and concluded on the admission that keeps the last of them, and
  `Admitted::kept` lists it then. A row kept on another row's arrival (released by it) is held by that arrival,
  so index a wait under every id it lacks and re-ask on each id in `kept`, not only on the row offered.
- **The seat and window rules** over a kept row: `seat::seat_rule_why` and `window::rule_why` give `Ok(true)`,
  `Ok(false)`, or `Err(Wait(x))`. A kept row reads only its concluded ancestors, which no arrival changes (a
  later row is no row's ancestor), so `Ok(false)` is final: do not re-ask it. The one read outside the fold is
  the trust root's, for a stalled infrastructure room's recovery widening: with no trust root read it waits on
  the grant it names (`seat::stalled_recovery_waits`); with one, on the row the `RootReading` does not hold
  (`RootView::waits_on`, `Root::grant_waits`): the grant, the reader's anchor, or a bundle the grant names.
  `seat::seat_rule` and `window::rule` are those answers with a wait read as `false`.
- **The conferral answers** (`conferral::answers`, `standing::answers`, `content::answers`) already give
  `Answer::Undecided(x)`, the same notion.
- **A recovery widening's conclusion is not final while it waits.** A `Held` concludes a row once, when it is
  kept; a recovery widening concluded before its grant arrived concluded nothing there. When the row a
  `seat_rule_why` wait names arrives, conclude that row and its descendants again (a `Held` built afresh over
  the kept rows, or `seat::conclude`), not only the row.
- **A late voice re-presents the row.** A counted row's later voices arrive as further statements on the SAME
  row id, and the store presents that one row again with a longer `cosigners()` (WIRE_MAP's id trap). "`Ok(false)`
  is final" holds for a row as presented: on a new voice, drop the row's cached answer, present it again, and
  conclude it and its descendants again, as for a recovery wait (`check_acts.py`: "a late voice", a count short by
  one of M that concludes once the last voice is presented).
- **A group referenced by id alone** (an acceptance edge to a community, a licence's authority, `overseen_by`, a
  root grant's room token, a listing's group) never picks between two founding rows held under that id (the
  Constitution's ruling). Present a founding record's declared id as `SeatRow::group_id`, and resolve every such
  reference with `seat::group_of(rows, id)` before reading through it: one founding row, its `Obj::Row`; two or
  more, `Rivals` naming them, and the reference concludes nothing (it is no `Wait`: every rival is held, and no
  arrival settles it). A reference that names a row of one chain resolves to that chain (`seat::group_at`). The
  crate resolves no reference by id itself (`trust` walks keys; a root grant's scope is compared as a row
  digest), so this is the caller's duty wherever its wire carries an id instead of a digest.
- **The first key of a rotation chain** (`key_end::first_key(c, k, ret, roster)`, the same inputs as `successor`): the key `k` descends from by concluded rotations, which names a stored secret ("the first key of the peer's occurrence"); a key no rotation enters is its own. It is `None` where the rows do not show one descent (two predecessors, a rotation held but not its predecessor's successor: voided, a fork, the closing-void rule; a cycle): **a reader MAY refuse a session where it is `None`** (or where no route is in force for the signing key). `roster` is `seat::self_roster_ends`, as for `successor`.
- **A key that becomes the person's (ruled).** A device's statement on its own `identity:occurrence` is read by its ROLE, the occurrence key ("its own statement over the payload is the second voice"): it needs possession and coverage only (a held, self-signed record of that key covering the instant), not proof that the key is the person's. Order for a store: (1) the door admits the occurrence with both statements, the device's by role; the device's own `key:record` stays held and unpresented; (2) the store presents the add and the crate concludes it; (3) on that conclusion the device is a key of the person, and the held record and the device's later statements under the person's identity are re-asked and admitted. The device's key must never count as a voice of the person before the roster counted its add. The same for a successor key on its rotation record and a further room key on the occurrence that seats it in a voice (ruled 2026-11-30: the occurrence cites the held record under `refs.also.cites`; present the occurrence WITHOUT that record among its `names()`, and admit the record only once the add concluded; WIRE_MAP.md 6.4, G36).
- **Room keys at scope `key`: limits of private rooms in 0.5.2 (L-RK1 and L-RK4 since read as the text has them)** (WIRE_MAP.md 6.4; the Constitution's reasons). A store writes no rule for any of them: it presents the rows as the map states, and the crate's answer stands. (L-RK1, G42) A room key whose seat in its voice ended (by the voice's count, an eviction, a resignation, or its own withdrawal: L-RK4) is not seated again: a re-add of it by a row that has the end in its past concludes nothing (`membership_room_key_ended`), as the text has it ("every end of the seat, a resignation included"); a row beside the end still concludes. A person's self roster (scope `self`) is not touched. (L-RK2, G40) An add under an agent's one-key voice concludes; whoever holds that key already is the voice, so a second key gains persistence, not reach. (L-RK4, G41) A room key, first or further, leaves its voice by its own withdrawal of the `identity:occurrence` that seats it or of its own `key:record` (a `registered` Offer it signed over itself); the seat ends for every row that has the withdrawal in its past, and no row beside it. Your list of the key endings a room's group owes (built from `seat::key_evicted_at`) names the key from the withdrawal on, as for an eviction, so take its leaf out of the group; a seating of the key after the withdrawal concludes nothing (the text: "every end of the seat"). A key of a person's list that withdraws its own record keeps its seat. The text does not say which row the key withdraws, so the crate reads both (`KEY_IN_ROOM.md` 12d). Presentation, no limit (L-RK3, G40): a node's room key record is a `registered` Offer naming `node`, never a founding; an agent's first room key record is its one-key voice's founding.
- **Liveness.** `seat::infra_live(c, law, spec, obj, at)` gives an infrastructure room's `Liveness` at held row
  `at`: `Live`, or `Stalled { active, m }` (fewer than M + 1 active founders, the count the seat rule reads).

`root.json`'s `waits` replays the model's cases (`check_root.py`, WAITS) in several arrival orders each: a row
that waits on X, X arrives and it concludes; and rows that conclude nothing with every row held.
## A window's table from its policy row

`window::spec_from_policy(row, table, active, seat, ticks_per_second)` builds a `WindowSpec` from one row of the Constitution's
`manifests/governance_policy.json` (`families`; policy pin 48f8195b), so a store never writes a window's table itself.
The caller decodes the row into `window::PolicyRow` unchanged (the crate reads no JSON; `tests/policy_spec.rs` shows
the decoding), and the table's `min_count` and `window_classes` into `PolicyTable`. `active` is the base `active`
where the row states no census: `Active::WithinK` (at most `base_law.k` members) or `Active::Census(n)`. `seat` is the
seat the object counts where the count set names several (`self+key`: `self` for a person's keys, `key` for a voice's).
Where a cell stops the row, the answer is every `PolicyRefusal { cell, why }`, once each, in one order: by the cell,
then the reason's word (`Why::word`), then the cell it names (`Why::other`), the order `window.py` gives (the manifest
names its cells and does not order them). A fraction with a number missing or a zero denominator, and a floor of
voices with no count, are refused as `Unknown` on the rule (both languages); nothing is defaulted but what the text states. A `two_path` or `mirror` row gives
a table. `window.py`'s `spec_from_policy` is the same reading; `models/causal_kernel/check_policy_spec.py` compares
it with the reference's own tables.

| Cell | What it gives |
|---|---|
| `kind` | `two_path`, `mirror`: a table. `cosigned`, `ranked`, `tally`: refused, `NotAWindow` |
| `counted.count_set` | `counted` (the seat, of several); `-proposer`: the clauses over `Base::Others`; another exclusion is refused. An exclusion must match a `less` in `standing_set`, and the reverse |
| `concluder` | a scope word of the count set: `concluder` is the counted scope (`-proposer`, with the count set's, puts the opener's signer apart by `author_apart`); `local`: refused, `Local` (each node's own close, no landing) |
| `opener` | `opener`: `None` where it is a scope of the count set, else the scope (a duty holder's act: `moderate`) |
| `opener_says` | `approve`: the yes answer word; `nothing`: `None` |
| `answer_words`, `counted.voices` | objection `assent`/`raised`, or a ballot's `for`/`against`: the clauses' values |
| `outcome_words`, `default_at_close` | the leaves `landed`, `refused` (CC 3.1.3 `window:{state}`) of every clause; `default` the leaf at the close |
| `comparison` | `more_than`: `MoreAtLeast(num, den, least)` (`Strict` for 1/2 with at most one voice); `at_least`: `AtLeast(num, den, least)` |
| `enact_rule` | two_path: the yes word over the base, `landed`, at once (at the close where `irreversible`), least `min_count`; mirror: a strict majority of the one answer word, least the floor's voices, at once; `role_at` (ruled 2026-11-28): the role holder's ballot, `for` `landed` and `against` `refused`, `One` over `Base::Scope(role)`, at once; two holders' that disagree resolve nothing (`window::rule` reads such a pair as met by neither) |
| `cancel_rule`, `cancel_over` | the no word, `refused`: a fraction over `base` at the close; `strict_majority_of_others` over `others`, at once (CC 3.3.6.4) |
| `floor_rule`, `reverse_path` | two_path with `reverse_path`: the yes word at the close, `landed`, left out where `default_at_close` is `landed`; mirror `voted_majority`: a ballot's `for` over those who voted (`MoreOfVoted`) |
| `enact`, `cancel`, `floor` | checked against their `_rule`: `null` only with `none`, a fraction only with the same fraction |
| `counted.target_silent` | `yes` (with `changes_set` `removes`): `silent` `refused` |
| `counted.target_voice` | `yes` (with `changes_set` `adds`): `target_votes` |
| `counted.voice`, `counted.counted_at` | `person`, or `key` on a `self` corridor; `named` or `act` |
| any cell `unstated` | refused, `Unstated` |
| `base`, `stated_census` | a census: `Base::Stated(n)`; `standing`: `Base::All`; `active`: `Base::All` under `WithinK`, `Base::Stated(n)` under `Census(n)` |
| `corridor` | the `min_count` key; `self` adds `withdraw`, `One` over `Base::Opener`, `refused`, at once (CC 3.3.6.4) |
| `window_secs`, `window_class` | `secs`, in the caller's instant units: `window_secs` (seconds) times `ticks_per_second` (`1000` for the wire's millisecond `asserted_at`; overflow refused `Unknown`); the class must give the same length; `0` is refused, `NoWindow`. A length the caller's instant type `T` cannot hold is refused (`window_secs`, `Unknown`): a refusal of the crate alone, as `window.py` has no instant type |
| `at_window`, `landed_means`, `refused_means`, `family`, `cc_ref`, `model`, `status`, `note` | carried; no spec cell (`at_window` is the text's description; the two `_means` say what a leaf means for the row) |

At policy pin 48f8195b (CIRISConstitution rc24 `c44b7c16`) eight rows give a table: `default_content`, `default_standing`,
`default_irreversible`, `community_invite`, `self_roster_add`, `self_roster_evict`, `moderation_action` and
`moderation_overturn`. `accord_halt` is refused on its `local` concluder, and `family_lone_admit` on its `cancel_rule`: the kernel
builds that window itself, with the family's own length.

Ruled 2026-11-28: `accord_halt`'s concluder is `local` (each node's own fuse, no landing; `window::rule` concludes
no receipt and no landing of a table whose concluder is `local`), its opener_says `fires` (the halt is no confirming
voice; the confirmation is a cosigned row of a strict majority of the standing holders), and a counted row at the
window stays open (`at_window` is read for nothing).

The crate embeds no table and parses none; the caller decodes. `tables::law_from_tables(acts, families, protocols)`
gives the `SeatLaw` cells the tables state, from the acts table's rows (`ActsRow`, its six columns), the policy rows
and the policy table's `protocols.kinds` (`ProtocolRow`): `policy` (each family's count from its `enact_rule`, the
text's count for `duty_confer`, `duty_withdraw`, `moderation_overturn` and `moderator_recall`, and `P:{kind}` per
protocol), `acts` (every word read by its `from_word`; an unknown word, a second row for one act, scope and kind, or
a policy with no row is refused) and `removal_floor` (`community_remove`'s floor voices), over the rest of
`SeatLaw` (duties, holds, confers, ends, final scopes, roster seats, depth, kinds), which the text states and no table
carries: `tables::seat_law_text()` (0.5.1), the values every fixture's law carries. A caller authors no cell of the law.
**Build the seat law with `tables::law_from_tables` (all eleven cells) and pass `seat::SeatCut` as the cut spec for
seat and window rows; `trust_root()` and `key_view()` stay yours** (wrap `SeatCut` to supply them: they are your
store's readings). The
acts table names the window acts (`moderation_fallback`, `halt_confirm`, `poll`), but in this tag nothing reads that
binding for a window unless the caller asks: `window::rule` and `window::outcome` take the opener's `window()` name
through the caller's lookup, as before. `window::rule_bound` and `window::outcome_bound` (and `window::rule_bound_why`, which tells a row that waits from
one that concludes nothing, as `window::rule_why` does) take the table through the binding where the law carries one (`law.acts`): the act the opener proposes (`WindowRow::proposes`, an act and its
scope class) over its object's kind gives the policy row (`window::bound_family`; a `fixed` row its one family, and
an opener stating another concludes nothing; a `row` row the policy the opener states), and the caller's
`Families` closure gives that family's table (built with `spec_from_policy`, `active` per room; its third argument
is the scope the object's founding row seats, for `spec_from_policy`'s `seat`). An opener bound to
no family, or to one that gives no table, concludes nothing. The window name is then not read.

## A roster change's kind, and a room's epochs (0.5.2)

A removal mints, an admission wraps: the store keys its epoch work on the kind of each concluded roster change and
computes no rule over rows itself.

**The kind of a roster change.** `seat::roster_change(&seats, &room, &row)` gives, for a concluded row, a
`seat::RosterChange`: `Admission(keys)`, `Removal(keys)`, `Resignation(key)`, `Both { admitted, removed }` (a roster
version stating its roster outright: a merge) or `Other`; `None` where the row is not held or did not conclude. Build
`seats` as for the roster the store reads (`Seats::for_reader` over `seat::for_reader`'s rows for this node, or
`Seats::new`), over the room's rows (WIRE_MAP section 8). `roster_changes` gives every changing row in order and
`roster_removals` the rows that unseat (`RosterChange::unseats`). What the caller can rely on:
- the change is the row whose arrival completes it: the acceptance completing a two-consent seat (the offer before it
  is `Other`), a widening naming its joiner's standing acceptance, a lone-path window's `landed` landing (not its
  opener), the answer that completes the count of a list's change (0.16.1), the founding row for its signing founders;
  where approvals of a list's change stand beside each other and none completes its count alone, no row is the change:
  read the list itself (`seat::person_keys`), and for a mint who got its key, `epoch::seal_under_entitled`;
- a removal the reading does not take is `Other`: void behind the reader's line, built on a void act, contested
  (CC 2.7.7 rule 5, and two landed evictions of each other), a moderator's lone removal out of force;
- a key re-admitted later is still reported as unseated by the removal; two concurrent rows that each complete one
  key's stay (one on each tip) are each an admission of it;
- the roster is `Seats::roster` (members, agents and nodes) over a community; a self roster's or a voice's roster's own
  scope; `key` over a key object. A node's or an agent's seat is a roster seat: its removal unseats;
- a `Resignation` is a withdrawal whose one unseated key is its signer (WIRE_MAP G9; **0.6.0 changes how a resignation is presented, see "Lane C" at the end: it names no target, and the store writes and derives none**); a conferrer's withdrawal of an
  offer that seats another is a `Removal`.
Cost: two seat walks over the row's past for each row asked of a seat kind.

**A room's epochs** (`epoch`; no MLS). The store presents each held `key_grant:epoch:v1` row as an `epoch::EpochGrant`
(WIRE_MAP 7.15) and gives a `conferral::Past` oracle over the grant rows and the removals (as for `content::answers`).
The minter is a DEVICE (CC 3.3.2: "the sealer is the minter, which MUST be an active member occurrence at
asserted_at"): the minting occurrence's key, in a private room the room key. The key is named (community, minter,
epoch); one device mints one key per epoch, so no two keys share the three.
- the next epoch to mint: `epoch::next_epoch(&grants, &room, &minter)` over the grant rows in the past the mint is made
  from: the count of the minter's own mints plus one (CC 2.7.8: "The epoch is the count of the writer's mint rows").
  `NextEpoch::regular` is `false` where the minter's epochs held are not exactly 1 to that count (a gap, or a number
  past it): the answer still follows the count, which may then name an epoch already held, and the store reports it;
- the writer's duty before a sealed write (0.16.1): `epoch::seal_under_entitled(&grants, &room, &minter, &entitled)`. `Some(mint)`:
  seal under it, the writer's own current key (`epoch::current`: its mint with the greatest epoch). `None`: mint first. A writer never
  seals under another minter's key, nor goes back to an older epoch. It reads WHO GOT THE KEY (CC 4.4.3.10: "A rotation is due at a minter
  when its current epoch key was wrapped to a device that is not entitled at the minter's head"):
  - `EpochGrant::recipient` is the row's `recipient_key`. Left out, every write mints;
  - `entitled(key)`: whether you would wrap a new epoch to that key now, so your wrap set. For each key on `Seats::roster(room)` those are
    the keys `seat::person_keys` gives for it (in a private room the voice's live room keys), over ALL the rows you hold: a device off
    the list is not among them however it went off, nor is one that revoked itself. Never answer `true` for a key you cannot place;
  - **present every held row that names the room and the minter, whoever signed it, concluded or not** (corrected in 0.16.2: 0.16.1 asked for the
    minter's own rows alone, and that misses a key a holder passed on to another device of its own, CC 3.3.2). `EpochGrant::signer` is the key that
    signed the row, `EpochGrant::concluded` what `key_grant::concludes` says of it, and the kernel picks: the minter's own rows, and the concluded
    ones by a key that is entitled. Left out, a row is read as the minter's own, which can only ask for one mint more;
  - the minter itself is asked of `entitled` too (0.16.2), so your own device is in your wrap set. **Never mint again under the name of a key that
    is off its list**: such a mint is due at once, and every write would mint;
  - `epoch::seal_under` with `seat::room_removals` (0.5.2) asks instead that every removal be in the mint's past. Do not use it for
    this any more: a key can go off a list with no row that is a removal, and whether a new key is due is read from who got the last one, never from other keys' rows;
- who may be the minter (0.16.2; CC 3.3.2, "an active member occurrence"): the key the roster holds, and any live device of a person, or room key of a
  voice, that the roster holds under another key. A device that mints under its own key signs its grants itself; under the voice's own name any
  key of the voice signs. A reader before 0.16.2 takes a mint under a device's own key as concluding nothing;
- a key just minted has no grant row yet, and a mint with no rows is due for rotation: no writer seals under a key nobody was
  given. Its FIRST grants need no such answer: until they are made nobody else holds the key. They go to the wrap set. Store each grant row before sending it; where it is not certain that no grant went out (a restored store),
  drop the key and mint again; and never keep two keys that have no grant row, since both would take the same epoch number;
- `seat::room_removals` is the room's roster removals (a resignation among them) and, for each key on the room's
  roster, the concluded removals of the self or voice roster it holds a seat of: an occurrence evicted from its
  person's self roster, or a room key evicted from its voice (CC 4.4.3.22: "A device revoked from a member who stays
  is a removal for this purpose"). A member's list is found also where the key it is seated under is off it (0.16.1).
  It says what changed, for a log or a notice; it is no test of whether a new key is due (above). Present each member's self or voice roster rows among the rows; a member whose
  roster rows are not presented has its device evictions missed, and **a revoked device of a staying member keeps
  reading until the member is removed or a writer rotates for another reason**;
- an admission wraps the current epoch's key to the joiner's occurrences, and never rotates (CC 4.4.3.10).
What stays the producer's: the coalescing of removals within T (2 s by default, CC 5.1), which is timing and no rule
over rows; the wrap set (the roster's current occurrences); and the bytes. A store that holds only a later row of a
mint (a joiner's own wrap of an old epoch) does not know whom its first rows reached: present every held row of each mint. Two mints under one epoch number by one device are not detected (they read
as one mint's rows).

**The object of a list's change comes from its head.** `SeatRow::obj` of a change to a person's or a voice's list is the founding row its
`refs.head` leads back to, never a member the row merely states (`identity_key_id`): that is text the signer typed, and a row over
somebody's own list may name anybody.

## Points to settle before adoption

- **Persons and voices.** The crate maps keys to persons itself (CIRISConstitution#224: "one voice however many
  live keys sign"). Present each row with its signing key as signer (`kid`, [WIRE_MAP.md](WIRE_MAP.md) G1) and the
  self-roster rows (a person's `identity:occurrence` rows and their evictions; a voice's room keys) among the rows a
  count reads: `seat::Persons` and `seat::persons_of` give one voice and one member per person, and `seat::person_at`
  the person a key is at a row. `seat::person_keys` (key-person lane) gives a person's live keys. An agent's key is
  itself, never its owner's voice. Do not collapse keys in the adapter.
- **Objects that are rows and objects that are keys.** `seat::Obj::from_reference` types an object from the
  form of its reference in the signed object: a `[-16, digest]` row id is a row, an identity reference
  `urn:ietf:params:oauth:ckt:sha-256:…` is a key. Persist's adapter passes the reference as written. Today's
  `attested_key_id` and `references_attestation_id` are bare strings, so this holds from the rc20 wire on.
- **Instants.** `window::WindowRow::T` and `key_end::KeyEndRow::T` are any ordered type with subtraction.
  Persist's `Micros` (`i64`) fits. The crate never compares two signers' instants.

## Side by side with persist's own tests

[`DIFFERENCES.md`](DIFFERENCES.md) settles every class of difference found running the crate beside persist's
own lib suite. Each class ends as a named persist change backed by a cited CC sentence, or as zero. The
final run gives:

| Function | Agree | Persist departs |
|---|---|---|
| `consensus::evaluate` | 394 of 429 | 22 (`custom:`, `reverse_quorum`) |
| `owner_of` | 1,723 of 1,924, of which 3 name the same owner | 199 (a binding the node's key never cosigned) |
| `trust_root_valid`, edge leg | 199 of 199 | 0 |
| `held_head_verdict` | 2 of 8 | 5 (persist refuses a fork; CC 2.7.8 holds it as a tip) |

## How persist would depend on it

Recommended: a git dependency on the kernel repository at a tag, the way persist already takes
`ciris-verify-core` (`Cargo.toml:581`):

```toml
ciris-kernel = { git = "https://github.com/CIRISAI/CIRISKernel", tag = "kernel-v0.5.0", version = "0.5" }
```

`deny.toml` has `[sources] allow-git = []` with `unknown-git = "warn"`, so the repository would be added to
`allow-git`. A path dependency through `[patch]` serves local work across the two trees. crates.io can wait
until the API settles; the crate is `publish = false`.

The crate declares `rust-version = "1.89"`, and CI builds and tests it on that toolchain. Persist pins
1.97.0 (`rust-toolchain.toml`), which is newer. The kernel repository's `deny.toml` holds persist's licence
allow-list, and `cargo deny check` passes under it.

## Presenting rows: what the functions assume

**The person map takes the key view, REQUIRED** (r108). `seat::Persons::over(rows, law, spec, obj, kv)` reads a key's
own revocation in either lane: the seat lane's registered self-unseat from the rows, and the key lane's through `kv`
(`KeyView::revoked`, `key_end::revoked_in` for a `key_end::KeyReading`). Pass the store's `KeyReading`. An adopter
with no key lane passes `key_end::none()` (`key_end::NoKeyLane`), and so GIVES UP key-lane revocations: a key's own
revocation in a key lane ends nothing the person map reads. The seat counts pass their cut's key view
(`CutSpec::key_view`), `key_end::none()` where the cut carries none.

The crate takes rows through traits and judges what it is given. It cannot tell a mis-presented row from a
real one, so an adapter that presents rows the wrong way gets a wrong answer and no error. Each rule below was
found by running a caller's first encoding against the crate on 2026-11-23. Reproduce the cases named before
trusting an adapter.

**A roster lineage, for `seat::members_at` and `seat::Seats`.**
- The founding row: an Offer, `Conf::Own`, whose object is its own id, `to` the members, each a cosigner. A
  synthetic signer is fine if it is not in `to`. **Any signer of a several-founder founding row of a room or a family may
  present it** (0.14.0): the signers sign one statement, and who is named the row's `signer` and who its cosigners changes no
  answer (`models/causal_kernel/check_presenter.py`). It is never so for a person's or a voice's key list, whose genesis key is
  the row's own signer.
- Every later node (a restating version, a widening, a self-admission, a removal): `Conf::Group`. A later node
  given as `Conf::Own` under a signer with no founding seat seats nobody and is not a tip, with no error.
- A restating version is Offers for the keys it adds and Unseats for the keys it drops. Do not offer again a
  member who carries over: an Unseat ends the offers in its past, so a re-offer after it seats the removed key.
- Each node names the heads it extends in `names` and in `head`. **How a store presents a count (the heads ruling
  of 2026-11-26):** by its real rows, the founding record and the counted changes over the room. A counted
  row's `head` is exactly the newest counted changes over its own object in its own past (or the founding row
  where there are none), and it names them. A counted change is a `Conf::Group` offer or unseat on the object
  that names a head; a self-admission is none. A row of no object (a synthesised version row), a note, an
  acceptance, a withdrawal or a cosignature naming itself is no head, and a count naming one concludes nothing.
  `over` is not read for a count: a counted row stating another object concludes nothing. A moderator's lone
  removal, a self-admission, a resignation (a withdrawal of a seat over a room) and a lift name the newest
  counted changes too. A reader's line is drawn from every row the reader signed or cosigned over the room, so
  pass `own` for a member reading its own roster. A reader with no row over the room is the stated
  weak-subjectivity edge, and the text already says where such a reader's first acknowledgement comes from (CC
  3.3.4): "A node does not rebuild a group's past from old signatures. The state of a roster is known when a node is
  admitted to it. A node new to the group, or one with no acknowledged head of its own, takes the group's past from
  a current member, who vouches for it under their own signature. That member is one the node already knows, the
  member whose proposal a newcomer accepted or, for a person's further device, a device of theirs already in the
  group." A store serving such a reader passes that member's acknowledged head as the reader's first.
  **A reader's roster** (the ruling of 2026-11-27): build it over the rows as they conclude for that reader:
  `let (rows, void) = seat::for_reader(&c, law, spec, Some(&own)); Seats::for_reader(&rows, law, spec, &own, &void)`;
  for a reader with no row of its own, `let (rows, _) = seat::for_reader(&c, law, spec, None); Seats::new(&rows, law,
  spec, None)` (every reader holds the concurrent founders' amendments it is given: C2). A reader's own rows are
  `seat::own_row`, the one definition `key_end`'s limb (b) reads too; it takes the reader key's ends as the
  caller's reading (`key_end` passes them from its key lane; `seat::for_reader` and `seat::takes_up` read them from
  the key view the spec carries, `CutSpec::key_view`). Pass the reader key's ends through the key view: with none, a
  thief holding the reader's stolen key can seed its roster line. A
  count can stand for its reader and not for a reader with no row (the changes void for the reader leave the
  count's fold): CC 2.7.9, "A reader's own acknowledged head closes older heads for that reader only". Show such a
  count as in force for that reader, and say that a reader with no acknowledgement of its own reads it otherwise.
  The line is sibling-safe: a row at the head of the reader's acknowledged change is no row behind it. The members
  at several heads are the fold of their lines, and a counted change self-forked by all its voices is void for a
  count that has it in its past (S'') where T at its fork point says so: of the members seated at its heads, those
  who signed only the other side outnumber those who signed only its side (a key's own acceptance, or its yes on an
  offer seating it, counts it for neither; a tie, none on either side included, voids neither, so depth decides
  nothing). That is the only automatic effect of a key signing two things outside an election, and it voids a
  change, never a key. A lone holder's window is closed for a reader by any later counted change that reader has
  acknowledged, and for every reader once the lone holder itself signs a later change.
  **Acknowledging never un-voids** (CC 2.7.9: an acknowledgement closes older heads, and nothing reopens them): a
  row the reader signs acknowledges only the changes in its past not already void for its line, so naming a change
  as a head adopts nothing. A client does not build on a change that is void for it: its next row names only the
  honest newest heads and is simply concurrent with the void change. That breaks no rule (it is no self-fork, the
  void change not being the client's row, and H1 does not ask for a change that is not in its past).
  **Founders' lines:** when a reader that held one founders' line later holds the other (two concurrent records'
  versions), what it had read as concluded on the first line is then waiting, like any tip that turns out to have a
  sibling (the regime wait). A store should not treat a founders' act over an infrastructure room as final on the
  strength of one line.
  A reader's roster (`Seats::new`, `Seats::for_reader`) reads S'' over the rows it holds: a change self-forked
  there neither adds nor removes members. The readings of one line inside the kernel do not.
  **The residual, stated:** one residual, in three shapes, each only for a reader with no row of its own: (1) no member
  seated at the fork point signed exactly one chain (a room founded by one key; every founder colluding); (2) a silent
  colluder's packing chain under the same protocol; (3) a newcomer admitted on the fork, which takes its past from its
  admitter (CC 3.3.4). A store serving such a reader gives it the past of the member that admitted it.
  A seat is two consents: an admission the joiner does not sign
  seats it where its own acceptance (a `SeatKind::Accept` by the joiner, `of` the admission) is in the counted
  row's past, even when the acceptance is in no head's past. Present the acceptance as the joiner's own row; a
  cosignature is no acceptance. A counted change is any roster-changing row that concludes under the policy the
  room's record binds to its act: a lone duty holder's conferral (counted, or its own offer) and an election's
  seating are heads too, and a seating names the newest counted changes as its heads like any roster change. A lone
  duty holder with an offer of a duty seat standing confers no other alone until that offer is accepted or
  withdrawn: to seat two new holders at once, present one row naming both.
- Each counted node carries its real voices (signer, cosigners, cosign rows it names), its policy word and its
  threshold. `members_at` does not read them; `Seats::tips_fold` does, for every addition not common to the
  tips, and an addition with no member's voice waits.
- A resignation is a `SeatKind::Withdraw` by the member (0.6.0: it names NO target and the crate derives what it ends, see "Lane C" at the end; the 0.5.x presentation targeted the offer that seats it or its own
  acceptance), and naming the newest counted changes. It is no tip and no head. A counted row with it in its own
  past reads it with the heads it names; a row that does not have it in its past does not.
  A resignation composed after another member's own end names the newest counted change (naming both is the
  safe form): the other end is no head, so naming it alone leaves the newest counted change unnamed, and the
  resignation concludes nothing.
- A founder is whatever scope the caller seats it in. `members_at(.., scope)` answers for the scope asked.
- `SeatRow::regime`: the protocol and policy in force at each counted act, on every counted act.

**A community's founding and its duty seats**, for `seat::Seats` (unreleased; see the CHANGELOG). This is a
community's record: a family's wire carries no `duty_holders` (its founders are the `members[]` entries with `role`
`founder`, presented as the one `founder` entry, above).
- The founding record (CC 4.5.4): one Offer, `Conf::Own`, scope `member`, whose object is its own id, `to` the
  listed members, each a cosigner (the signer one of them), and `SeatRow::duty_holders` the record's
  `duty_holders` map: per duty, the members who hold it. It seats each listed member who signed it in
  `member` and each holder an entry names in that duty, with no count, so one, two or twelve founders are
  presented alike. Do not present the founding as chained counted rows.
- A founding row seats by the signatures on it, with a map or without. A listed member who did not sign it is
  seated in nothing, and a later acceptance does not seat it: the text's terminal reason is
  `membership_founding_member_unsigned` (CC 3.1.3.2), and the key joins by an ordinary admission. A record
  whose map names a duty holder who did not sign it is refused whole (`founding_duty_holder_not_signer`, CC 4.5.4):
  see "A founding record refused whole" below. A listed member who did not sign is seated in nothing.
- A founder lays down one duty by a `SeatKind::Withdraw` of the founding row whose `scope()` is that duty: its
  member seat and its other duties stand. A withdrawal of the founding row with no scope ends every seat the
  row gives the founder (an end of its stay), and so every duty seat conferred on it before.
- **A founding record refused whole** (CC 4.5.4 "What the five lines give"). A community's own founding record (an
  Offer, `Conf::Own`, any scope but `duty`) concludes nothing and seats nobody when: an entry names a key that did not
  sign it (`founding_duty_holder_not_signer`; a signer that is no listed member holds nothing); several listed persons
  sign it and it names no holder (`founding_duty_holders_unnamed`; an entry naming nobody names none); or a declared duty
  (`moderate` always, the record's `duties()`) has no holder once the entries that conclude nothing are dropped
  (`founding_duty_unheld`; a lone signer who names some duties but not all is refused: "may name none" is the whole of
  the exemption). A later version of a community's record (an Offer of scope `record`) that carries `duty_holders`, even
  empty, is refused (`duty_holders_after_founding`). One entry concludes nothing on its own, the record standing: a key that
  is a node's at the record (`founding_duty_holder_node`), an agent's key whose owner binding names no owner that
  signed (`founding_duty_holder_agent_owner_unsigned`). Since 0.18.0 a key is a node's or an agent's at the record where the
  record's own past holds the key's word (`KEY_KIND.md` 5f), and the owner bindings are read there too: pass `past_rows` as
  the record's own concluded past and nothing beside it. `seat::founding_reading(&law, &spec, past_rows,
  &record)` gives the answer a store explains a room with: `Stands`, `StandsNoModerator` (the record carries no
  `duty_holders` member and is no lone founder's: its listed signers are members and nobody holds `moderate` through it)
  or `Refused(why)` with `why.token()`; `seat::founding_entries` gives the held map and the dropped entries with their
  reasons. **New row fact: `SeatRow::duty_holders_carried()`, whether the row carries a `duty_holders` member at all
  (even an empty one).** It is
  required and has no default. Say `true` where the member is in the payload and `false` where it is not, for every seat row:
  `true` said for a version of a community's record that carries no member refuses that version
  (`duty_holders_after_founding`), and `false` said for a founding record that carries an empty one lets it stand. A record
  that carries no member stands on purpose, since rows stored before the map have none; on the wire it cannot be told from a
  new record that leaves the member out, so show `StandsNoModerator` where it is the answer.
- A founding row of scope `duty` with no map is read as before: every key it seats is a duty holder, and with
  `SeatLaw::holds["duty"]` containing `member` that seat is its membership, so its withdrawal ends both.
- A duty conferred after the founding is a counted row: an Offer, `Conf::Group`, policy `duty_confer`, counted
  `duty`, over the head it extends. Its holder lays it down by withdrawing that offer.
- **Breaking (0.5.0):** implement `SeatRow::word(s: &'static str) -> Self::Word`, the crate's way to name the one
  scope it seats itself (`moderate`, for a lone founder). For a `String` word `fn word(s: &'static str) -> String
  { s.into() }`; for a `&'a str` word `fn word(s: &'static str) -> &'a str { s }`.
- A founding record one key signs with no `duty_holders` map seats that key in `member`, `moderate`, and each duty
  its `duties()` declares. Where the record has a map, the map decides. A record's `duties()` never name a roster
  scope: an entry `member` or `agent` is ignored.
- A duty is placed by the founding record, by the duty holders' count, or by an election's acceptance
  (`Policy::Ranked`). The duty holders' count is a counted Offer with `counted()` exactly `duty` (all the duty
  holders, not one duty's), `policy()` `duty_confer`, and `over()` absent or the room it confers in. Any other
  counted offer of a duty scope concludes nothing (CIRISConstitution#241): a members' admission count
  (`community_invite`, `counted()` `member`), a count under another policy, a count over another room. A
  counted unseat of a duty scope is likewise counted over the room (`over()` is read for no count). Where no
  holder is left, the room is locked, and its election is the members' ballots and an acceptance (the section on the moderator election).
- Every head a counted row names is a counted change over its own object, or its founding row (see "How a
  store presents a count" above). A count naming another room's row, or any other row, as a head concludes
  nothing.
- A community, for every rule that asks (the duty gate, the duty room, the one-founder room, a lone removal): an
  object that names a held offer whose object is itself. A lone removal of an agent's key is read only over a
  community or a family (CC 4.5.13); elsewhere present the removal as the room's counted unseat.
- A single key's own offer of a duty (`Conf::Own`, stating no `under()`) concludes only where its
  signer is then the lone person duty holder over the room (an agent holding a duty is not counted), with the new
  holder's acceptance, in every community. Where there are two holders or more, present the holders' count. **A deputy's
  edge seats nobody** (0.14.0, CC 4.5.5: "A conferral of a seat names no row there, so a duty-scoped `delegates_to` that names one
  seats nobody"): an offer over a community (not its founding row) whose scope is a duty there and that states `under()`
  concludes nothing, `Conf::Own` or `Conf::Seat`, whoever signs it, accepted or not, the lone holder included. Present the lone
  holder's conferral as `Conf::Own` where the signer is a listed founder of the room, with no `under()`. A hop that hangs from a
  root grant's seat is not this edge (the root grant, above): the charter decides it. **`under()` is only what the wire states**: a host never fills it in, from a
  holder's seat or from anywhere else, since a row that states one is another row.
- A duty seat is live only on a member, in every room, whatever its founding row seats (a room founded with
  members only included). Present the widening that admits a key before, or with, the conferral
  on it: a conferral on a key that is not yet a member seats nobody, with no error, and is live once the
  widening is held.
- A member's resignation (a Withdraw by the member of its member offer or of its own acceptance of it) and a
  counted removal (an Unseat of scope `member`) end its duty seats whose offers are in that row's past. Present
  them as that one row; do not also unseat each duty. After a re-admission present fresh conferrals: the old
  offers stay ended.
- A founder's withdrawal of the founding row naming no seat ends the duty seats conferred on it in that
  withdrawal's past too.
- Cases: `models/causal_kernel/check_duty_seats.py`, all in the `seat` fixture.

**An AI agent's key**, for `seat::Seats` and the counts (unreleased; see the CHANGELOG).
- Seat an agent's key over the room in scope `agent` (`seat::AGENT`): an Offer, `Conf::Group`, by the room's
  count, the agent cosigning its own acceptance. A counted admission is counted under the room's protocol
  (`cosigned_act`, the ruling of 2026-11-30: the word is the row's shape's); `policy()` may state `cosigned_act`
  or nothing. Its signature on
  that row is its consent and no voice. Do not seat it in `member`: a key in `member` is a person, counted.
- `Seats::roster(o)` is the whole roster, members and agents. Wrap keys to it, serve content to it and read an
  audience from it. Every count reads the members (or the scope it names) less the agents: `count_members`,
  `Policy::Lift`'s members, and a window's `Base::All`, `Base::Others` and `Base::Scope` in a counted clause (a
  clause one holder's act resolves, `How::One`, reads an agent holder's act). `Seats::holders("member",
  o)` can hold an agent that holds a duty whose scope holds `member`; for persons apply `seat::persons` with the
  holders of `agent`.
- The kernel does not read the owner's statement on an agent's duty seat yet (CC 4.5.4,
  `founding_duty_holder_agent_owner_unsigned`): the seat rows carry no owner of an agent's key. Until it does, a
  caller must not present an agent's duty seat without the owner's statement having been checked at the door.
- A duty conferred on an agent is a duty seat of its own (a counted `duty_confer` row), live while its `agent`
  seat is, and only by its own statement and its owner's signature: the agent's key cosigns the conferral (or
  accepts it by its own row), and the one live owner of the agent's key cosigns the conferral or that acceptance,
  the row it signs naming that owner-binding (the owner's `owner` seat over
  the agent's own roster: an Offer of scope `owner` over the key, the key's and the owner's signatures). The seat
  stops when that binding ends (the owner's revocation), and with two owners there is none. It acts alone within that duty. It is still no voice in any count, the duty holders' own included.
- A lone removal of an agent's key is an Unseat of its `agent` seat, `Conf::Group`, signed by one holder of the
  removing standing alone, at the head it names: a moderator in a community, a member in a family (a family has no
  duty holder; `seat::removing_standing` names the standing for a room). The signer is read as a person, from any
  live device of it; an agent's key is no member and removes nothing. There is no mark to set: the seat's scope says
  whose key it is. An
  Unseat of a `member` seat so signed is counted as any removal is, and fails where it failed. The re-seating
  row of the lift is an Offer of scope `agent`, citing the removal (`content`) and naming the newest counted
  changes in its own past as its heads (H4, no exemption). It is counted over the persons seated at both the
  removal's head and its own heads, the removal's author apart: a member admitted after the removal is no voice
  of it, one removed or gone since is out of it. In a family the lift is the same row, counted the same way; the
  family's own protocol counts the admission and the removal of an agent's key when they are not lone (the acts
  table's `agent` rows over a family: `admit`, `remove`, `lift`), and the members' check opens its window from a
  member's seat. The members' check is more than half of the base, never fewer than two voices: one definition,
  `seat::overturn_needed(base)` (the same number the lift's count, the count's receipt, the window's clause
  `window::overturn_how()` and `moderation::voices_needed` read).
- The author may take the removal back. A concluded withdrawal (`SeatKind::Withdraw`, `target()` the removal) signed
  by the author's person from any live device, with the removal in its past, puts the removal out of force and
  restores the seat: it admits nothing, the key's seat is read as it was before the removal, and the removal ends
  nothing and is no voice. A withdrawal by anyone else, or one made without the removal in its past, changes nothing.
- What no lift reaches (CC 4.5.13, CC 4.5.3). A lift reaches a takedown notice only on a legal basis that withholds first,
  by its wire word (`seat::WITHHOLD_BASES`: `dmca512`, `dsa_article16`, `community_standards`, `osa_illegal_content`;
  the family parameter of the notice, `SeatRow::family_param`). An immediate-removal basis (`seat::IMMEDIATE_BASES`:
  `tvec_terrorist`, `ncmec_csam`, `gifct_cip`, `perceptual_hash_csam`, `court_order`) is not objectable, and a word of
  neither list, or no basis, is read as not liftable: a lift of such a notice concludes nothing and the notice stands.
  `seat::liftable_basis` is the one reading. The review holder's reconsideration is not a lift and is untouched.
- No second bite (CC 4.5.13). The moderator whose act was lifted may not take the same act on the same item again: a
  takedown notice on a content row (any basis), a quarantine marker or a slashing verdict on a key (each state or outcome
  its own act), a content withhold on an item (each class, `family_param`, its own act), a lone removal of an agent's
  key. The moderator is a person, from any device. The second act concludes nothing where it rests on the lone path; a lone
  removal that also carries the voices of the room's ordinary count concludes as the count's act. Another holder may act.
  A lift is a concluded one in the act's own past; an act its author withdrew was not lifted. For a content withhold
  present the class as `family_param()`.
- **One key, several owner bindings: a person's and a room key's** (CC 3.2; the Constitution's answer of 2026-12-24: "A person's
  binding gives the owner outside rooms; in a room the owner is the room key bound there; two owners of one kind are none").
  A node's public key may be bound twice: by the person's key, and in each private room by the owner's room key there. Hand over ALL
  the bindings of the key, and the roster rows of the voices (the rooms of room keys) that own: before 0.12 a store had to leave
  the room keys' bindings out, because read together they were two owners and no owner. The crate now reads them apart. A room key
  speaks in its room only. The general owner (`live_owner`, `live_binding`, `live_binding_at`, `owner_at_rows`, `nodes_of`,
  `Seats::owner`, and every caller that asks "who owns n" with no room; not `standing::answers`, see "Two bindings of one node") is read over the bindings whose owner is a person; where no
  person's binding was ever held, over the room-key bindings if they are all of one room (a key that lives in one room only), and
  never for a key bound in two rooms. A person's binding withdrawn does not let a room key answer in its place. The owner in one room
  (`live_owner_in`, `live_binding_in`, `owner_at_rows_in`, `Seats::owner_in`) is read over the bindings whose owner is a room key of a
  voice of that room: other rooms' and persons' bindings are not read, and two voices of one room are none. A re-binding replaces
  within its own class only. The room of a voice is its founding record's `room` (`SeatRow::room`); a voice that states none is one
  class of its own (`live_owner_in_unstated`), and two such voices are rivals. Ask an agent's grant placed at a private room for the
  owners in that room, and any other for the general ones.
- A lone removal in force binds a later admission of the same key. An admission (an Offer of scope `agent`,
  `Conf::Group`) with such a removal in its past, whose author still holds a member's seat over the room at the
  heads the admission names, counts every such author as no voice and not in the base, by person, and needs two
  voices or more. The authors are all of them, whatever order the rows arrived in. Where the author holds no
  seat, or the removal is withdrawn, lifted or out of force, the admission is counted as usual. A lift is no such
  admission. The same reading serves the seat rule's count and the fold over several tips.
- That removal is in force only while the remover's standing (`moderate` in a community, a member's seat in a family) is, by the end rule: once an end of
  the standing is held (its own withdrawal, a counted removal of it, the holders' counted withdrawal of its
  duty), the removal ends nothing for that reader unless a receipt of it is held, and nothing puts it back: a
  moderator seated again (the same offer accepted again, or a new conferral) signs the removal again. Present a duty holder's
  receipt as a `SeatKind::Ack` row with `of()` the removal and no `room()`, signed by a person duty holder other
  than the moderator (in a family, a member other than the remover); an agent's receipt keeps nothing. A reader's acknowledgement of a head keeps `room()` and `head()` as before. The room's count's
  receipt is the same row with `conf()` `Conf::Group`, `obj()` the removal's room, `head()` (each the removal's
  head or later), and the counting persons as signer and cosigners; it keeps the removal where more than half of
  the room's persons less the remover sign it, never fewer than two (the remover is no voice of it and not
  counted over). That rule is fixed: the row's `policy()` and `need()` are not read. Any other room, an older
  head, or a `counted()` scope other than the persons, and it keeps nothing. A duty holder's receipt
  is void where a counted unseat of a seat that holder holds does not have the receipt in its past. An end of
  the moderator's standing that lifts receipts states `SeatRow::lifts()`: a counted end (a conferrer's
  withdrawal of a duty seat ends nothing, so it lifts nothing); then only the count's receipt keeps. The holder's own end never lifts
  (`lifts_on_own_end`): refuse such a row at the door; handed one, the kernel reads no lift.
- `content::answers` reads no seat row: the caller marks each roster version (`ContentRow::seat`, `SeatAt`)
  for the author. For an agent's rows mark it by its `agent` seat (in `Seats::roster`), as a member's by its
  member seat; its stay begins at the version that admits it in `agent` and ends at its removal or
  resignation. The audience of a room is `Seats::roster`.

**An agent's key** is recognised by its agent seat over any room or by its agent registration (present a
`registered` offer of the key with `SeatRow::agent_registration`), whatever scope it was admitted under: it is no
voice of any person and in no count's base. An agent's voice in a private room (a founding row of scope `key`
answering `SeatRow::agent_registration`) is recognised the same way (0.5.5): its room key is seated and speaks, and is
in no count's base or voices. An agent's voice seats no further key and evicts none by its count: its key ends by its
own revocation or record end, and the voice leaves a room by the room's removal (the members' count, the agent not
counted) or its own resignation. A founding record that no person signs (every signer a key any held key record of which
has an identity type that includes `node` or `agent`, or an agent's voice) concludes nothing and seats nobody, in any room
kind (CC 3.1.3.2 "A node gives no acceptance"; CC 3.2 "Infrastructure does not vote"); its one reason is
`no_person_founder`, which replaces `agents_only_founding`. The type is read from the key records held, never from the
founding's own past, and a key with none such held is a person. In a room that is not `infrastructure` a node's key is
never seated, as founder or as member, and the founding rule (every listed member signed) counts only the persons it
lists; in an `infrastructure` community the founding seats its listed nodes by the persons' signatures, a node never
signs it, and it stands only where every listed person signed. What an adopter supplies (0.7.16): `SeatRow::node_registration`
on a `registered` offer whose identity type includes `node` (beside `agent_registration`; the default `false` reads a node's
key as a person's, so an adopter that holds node keys MUST implement it). The
answers are the same calls as before: `seat::seat_rule` concludes the founding (or not), `Seats::holders` reads the seats.
(`CutSpec::held_records` is gone in 0.19.0; nothing read it since 0.18.0, `KEY_KIND.md` 6.) A key is a node's or an agent's in a place
where the row that gives it that place is the key's own word or has it in its past, so a record that is held and that the placing row
does not have in its past changes nothing there. What a PRODUCER owes instead: a row that seats or lists a machine names the machine's
word (its `node` or `agent` record, or the owner-binding it cosigned). A founding record of an `infrastructure` community that lists a
node without the node's word in its past reads the key as a listed person who did not sign, and concludes nothing; an admission or a
list change that names no word seats a person's key, which the room or the list ends by its count.
Admitting a node to an `infrastructure` community still asks for the node's cosignature, where CC 3.1.3.2 says a node member is
"seated by the founders' quorum on the widening alone": a ruled divergence, not changed in 0.7.16. Beside any person signing, an agent is a founding member; the owner requirement is
on the duty (CC 4.5.4), so the agent holds a duty only where its owner signed. In a private room an agent holds NO duty
by the founding record (no owner's room key is recognisable at founding: the in-room owner-binding is a row of the room
and comes after, by design); it takes one later by a conferral once that binding stands. A room whose only remaining
duty holder is an agent's key is locked.

**A voice's room keys (0.5.2, ruled 2026-11-30).** A voice's evicted room key is not seated again: an add of it with the
eviction in its past concludes nothing (a person's self roster re-adds as before). A voice whose founding row
(scope `key`) answers `SeatRow::agent_registration` is an agent's: it is its one room key, and any add under it
concludes nothing.

**A key's person**, for `seat::person_at`. Present each person's own key roster as a group whose founding row is
signed by its first key in its own scope (`self` for a person, `key` for a voice), its further keys as counted
admissions and evictions of that scope over it (`self_roster_add`, `self_roster_evict`), and a key's own
revocation as an unseat of its `registered` seat by the key. `SeatLaw::kinds` must map those founding scopes to
`self`, or no person is found. Counts read persons: seat a room's member as its person's genesis key (the key that
signed its self roster's founding record), and a device key of that person signs for it. A person is its
identity key: `person_at` answers `Obj::Key` of the genesis key, never one roster row or one key record, so a
genesis key with several key records, or several rosters, is one person. Only key-life rules read a key itself
(its own revocation, its records); who-signed rules read its person. A genesis key its roster evicted is no voice of the person
the room seats under that identity: only the roster's live keys speak for it. An adopter must never treat kid == the identity's
thumbprint as proof that the key speaks for the person; only a live key of the person's self roster does. The key a
self roster evicts is no voice of its eviction, so a roster whose only live key is its genesis key cannot evict it. One
self roster per identity (ruled): a second founding of a self roster by an identity whose roster the row's past holds
concludes nothing. Of an identity's foundings a reader holds, the reader's roster is the founding its LINE takes up, in
the line's order (`seat::takes_up`): of every row the reader signed or cosigned (concluded for everyone or not, each
counting only where the reader's key stands) that is a founding of the identity or has one in its past, the earliest
(none of the others in its past) fix the roster, and a later row over a rival takes up nothing (acknowledging never
un-voids); first rows reaching two foundings are a wait; a rival founding concludes nothing for that reader, and neither does everything built
on it; neither or both taken up is a wait (a fresh reader holding two waits). A thief cannot put its rival on an
honest reader's line. The genesis key keeps its voice on the roster the reader takes up, as any key of that roster
does, until that roster evicts it: no special rule for the first key either way. The restore case (a one-key identity
restores its genesis key onto a fresh install and founds before fetching its roster): the re-founding concludes
nothing for readers on the first roster; the genesis key's voice there is unchanged; a fresh reader holding both
waits. ADOPTER DUTY: a client holding a genesis key and no roster rows FETCHES the identity's roster before it signs
anything, and never founds where one may exist. A reader's line reads the reader's voices exactly as the counts do: the rows it
signed itself (its cosign rows among them) and the seat rows it is a cosigner of that concluded; a claimed cosigner
on a note or any other row the counts do not read, or on a seat row that concluded nothing, is never read. A reader's
client names its own previous row in every row it signs, or two concurrent rows of its own can make it wait (P2).
CALLER DUTY (for every count): `SeatRow::cosigners` lists only verified voices, keys whose own statement over the
row's payload the store has verified (each voice is a further signed statement, the wire map's rule). Read for a reader through `seat::for_reader`. No key re-founds itself, or adds a device, by founding. The only way onto a self
roster is that roster's own add (its count, or its lone path); an evicted genesis key is restored only by the
roster's counted re-admission. **Presenting the votes of a self roster's quorum path (0.6.12; CC 3.3.6.4, the ruling of 2026-12-02).** An addition is the proposer's `identity:occurrence` at `self`: one live roster key authors it and the new key cosigns it, and no other roster key signs that row (present `cosigners()` as the new key alone). An eviction is the proposer's `identity:occurrence_revocation`. Every OTHER roster key votes by an `objection:assent:v1` or `objection:raised:v1` row (`cohort` `self`, `cohort_key_id` the identity key, `cohort_scope` `self`, the voter its author) naming the proposal in `refs.answers`. Present that row with `seat_kind()` = `SeatKind::Answer`, `signer()` the voting key, `answers()` the proposal's id (the id is also in `names()`), `says()` `"assent"` or `"raised"`, and `obj()` `Obj::Key` of the identity key (the answer's `cohort_key_id`; an answer whose object is not the proposal's roster is not read). `says()` is now a method of `SeatRow` (it moved up from `WindowRow`; a row type implements it once, and a window row inherits it). The count: a strict majority of the roster at the head the proposal names approving, the proposer counted, lands the change at once; a strict majority of the OTHERS raising refuses it at once; neither needs a clock, a concluder or a landing row. `seat::voices` and `seat::voices_with` read each held `Answer` that answers the proposal and says `assent` as a voice of it (through the key view, as every voice); `seat::answer_keys` gives (assenting, raising) keys. A key counts once however it speaks (a statement on a counted revocation row, an assent), and a key that answered both ways says nothing. The count is read over the rows of the past it is given: at a row `at`, the answers in `at`'s past; at the current reading, every answer held. More held answers only add voices, so a change lands or is refused once; the text's one non-monotone clause is the key that answers both ways. A row naming a landed change as its head holds the answers that landed it. An occurrence of a key already seated at the head it names is no roster change: no count, no window, it seats nothing new. Present only the `self`-scoped occurrence as the proposal. The lone path (the `self_roster_add` and `self_roster_evict` windows and their landings) is unchanged. **As shipped in 0.6.12:** the crate carries the reading: `seat::quorum_standing(c, law, spec, at, q)` returns `Quorum::Landed`, `Refused`, `Open` or `NoChange` (`at`: `None` the current reading, `Some(a)` the past of row `a`); `seat::stands(c, law, spec, i)` is "concluded, and landed where a self-roster change". A counted self-roster change concludes as a proposal and seats nothing until it lands; a row that names it as a head must hold the answers that landed it (`members_at` reads them with the change, and since 0.7.14 `members_in` does too: before it, a window opened at such a head read its counts over the list without that change), and a row built on a change that has not landed is void with it. `person_at`, `person_keys`, `rosters_by_key` and every count over persons read it through `Seats`. The causal bound (CC 3.3.6.4): an answer whose own past already holds the met count (or the cancel count) is disregarded, so a late raise does not withdraw an assent that landed the change, and an assent and a raise by one key before the count is met, or concurrent, say nothing. Known gaps (also in the model): the tips fold of a forked roster and `contested_out` re-count an addition or eviction without its answers.

**The one presentation of a self roster's proposal (counted path and lone path in one row).** An eviction proposal is a seat row of kind `Unseat`, and an addition proposal a seat row of kind `Offer`, each under its policy (`self_roster_evict`, `self_roster_add`; `conf()` `Group`, the roster in `obj()`, the head it names in `head()`) AND the same row opens its window: `win_kind()` is `Open`, `window()` the policy name, and `evicts()` (the one key an eviction removes) or `adds()` (the keys an addition seats) are given. The held row (`window:held`, `WinKind::Receipt`) and the landing (`window:landed` or `window:refused`, `landing()`) name the proposal (`of()`). Answers are one row kind for both paths: `seat_kind()` `Answer`, `signer()` the voting key, `of()` and `answers()` the proposal's id, `says()` `assent` (or `approve`), `raised` (or `object`) or `withdraw`, and `obj()` the identity key of the roster's person (`Obj::Key`), as for the counted path. The two vocabularies are read as one before anything is counted (`window::canon`): a key that says both says one thing. Both paths read the same rows. (1) The proposal is open and ends nothing until it lands. (2) A majority of the roster at its head approving by answer rows (the proposer counted, `cosigners()` among them), with no landing, lands it at once through `quorum_standing`; its end or seat is at the proposal. (3) A landing that STANDS (`CutSpec::landing_stands`; the recount of the rows concurrent with it, CC 3.3.6.4 "Recount") lands it alone; its end or seat is at the landing. (4) A contested landing with no majority leaves the proposal open: the target stays seated and the key of an addition is not seated. (5) With both met, the key is ended or seated once. A proposal that did not land by its count is void for what is built on it, EXCEPT its own window rows (the held row, the answers, the landing, a withdrawal of those) and what has a standing landing of it in its past; a proposal its count refused comes back through no landing. A store that presents the proposal as a plain `Open` row (kind not `Unseat` or `Offer`) still gets the lone path's answers: a majority of answers with no landing lands nothing there (a stated limit; present the one row above).

A lone addition is weaker than a lone eviction, as the text has it (CC 3.3.6.4: "One
objection of two others does not stop a lone addition... only a strict majority of the others refuses it"): a live
genesis key in a three-key roster adds a key over one objection, a stated cost. The residual, in the
Constitution's words (0.5.0; to the steward after the tag): "a holder of one key of three that adds a key while one other is silent holds half the roster, and no count or lone path removes it". A self roster's lone-path window that lands (its `landed` landing concluded) is the
counted change it proposes, read through the same ends reading: a landed eviction ends the target's seat, a landed
addition seats each proposed key that signed its opener, and the landing is a head a later count over the roster
names. Present a landing's opener and outcome as `SeatRow::landing`, an eviction opener's target as
`SeatRow::evicts`, an addition opener's keys as `SeatRow::adds` (its `to`, one shape: a `target` alone seats nothing). (The community lone paths change seats by their
own rows: a lone removal is the act, and the overturn's re-seating is a counted offer.) In a two-key roster the count cannot evict (the key evicted is no voice of
it), but the lone path can (CC 4.5.13, the `self_roster_evict` window): one key proposes the other's eviction, and after the
window it lands unless the other key, the whole of the other members and a voice there, objects within it; so a
lost or dead device is put out. The residual: an active stolen key that objects blocks its own eviction, and two
live keys can stalemate each other; with three or more keys the majority path breaks it. Where the owner still holds
a copy of the stolen key, that key can also end by its own revocation (an unseat of its `registered` seat signed by
it), at the key-end rule's cost. Ask at a row of the concluded set: the answer reads that row's own past, an eviction
concurrent with the row by rule 4, and no instant.

**The keys a row reaches** (persist). Over the concluded set, with no instant: `seat::person_keys(c, law, spec,
person)` gives a person's live keys (named by its genesis key; the inverse of `persons_of`: a key of two persons,
an agent's key and a key that revoked itself are none of its keys; a person whose genesis key revoked itself
keeps its other live keys), and `seat::nodes_of(c, law, spec, owner)` gives the node keys whose owner is `owner`, the inverse of
the one owner reading `seat::live_owner` over `Seats::owner` (the `owner` seat over the node's key, held by the owner's own signature or
acceptance; a withdrawn or revoked binding, two live owners, or the node's own revocation, and it is none; a
re-binding ends the binding before it). Which keys are nodes is the key
records': filter by `identity_type` `node`.

**Which nodes receive a row** (persist, 0.5.7; 0.6.0 adds the room-key and Reads readings in the sections at the end): call `audience::receives(audience, node, person, owner)` for each
peer node, with `audience` from `audience::audiences`, `person` the `PersonsOf` over the concluded set
(`seat::Persons::voice`, `seat::person_keys`) and `owner` = `seat::live_owner(c, law, spec, node)`. Do not compose
`owner_self`, `person_keys` and `nodes_of` by hand, and do not pass `Seats::owner` as the owner: it reads no
revocation. `receives` is that composition (a node receives for `Keys(ks)` exactly when some `k` in `ks` has the node
in `owner_self(k, person, nodes_of)`), read from the node: the node, its person's live keys, its live owner and that
owner's person's live keys. A node that is itself a person's device receives for the person; a node a device owns
receives for the device's person; a node whose owner (or which itself) revoked itself, or that has two live owners,
receives through no owner. `Everyone` reaches every node.

**A voice and its room keys** (the Constitution's reading for 0.5.0). Private rooms: a voice is named by the
identity reference of its first room key. For each statement of a counted row, the caller checks that the statement's
room key is a live key of that voice's key roster, the first key included and the key-end cut applied, and presents
only those statements, each as its voice. The proposing voice's key is read at the voice head the row names. A
further voice names no head of its own, so an eviction concurrent with its statement is settled by the cut rule. The
crate does not map a room key to its voice in 0.5.0.

**A private room.** The signer of every row is the voice, not the room key that signed. `to`, cosigners,
members and voices are in one key space, and the crate does not collapse keys. Before presenting a row as its
voice's, check that the room key is a live `key` seat of the voice at the head of the voice's roster the row
names (`models/causal_kernel/roomkey.py`, `rule`).
- Give the founding row's `membership` as `SeatRow::private_room` (true for `private`; default false, read
  public). Over a private room the room key's seat is final once its end stands (unreleased; see the CHANGELOG):
  a re-admission of a removed or resigned room key, or its acceptance of the same offer again, concludes nothing:
  the text's refusal is `membership_room_key_ended` (a seating of a room key whose stay in that room has ended),
  the door's to name. Keep `SeatLaw::final_scopes` as the table gives it (`registered`, `member`, `agent`): a store
  whose table lacks `member` and `agent` gets no room-key finality, silently; a store that listed `member` before
  (as an unseat that is final in every room) now gets it in private rooms only. In a private room an ended stay in
  any roster seat (`member`, `agent`, or a scope holding `member`, `founder` included) bars every roster seat of that
  key there: a room key is one presence in one room. A room
  is private or public by its founding row, and no record change moves it (people found a new room): give
  `private_room` from the founding row only.
- An end is the key's end of its stay in a scope, not of a row: one resignation or one counted removal ends every
  seating of the key in that scope in the end's past. A second seat row of a key already seated is a second basis
  for the same seat: one key, one voice.
- In every room, a key's own signature on an offer of a roster seat, or its acceptance of one, that does not have
  its own end of its stay there in its past (concurrent with it, or before it: a standing acceptance given earlier)
  is no voice (`Seats`): present the rows as they are; nothing to mark. Seats are compared by what they hold: the
  founding `duty` seat, `founder` and `member` are one presence. A withdrawal of an offer the key never consented to
  (declining an invitation, an unsigned listed founder withdrawing the founding record) is no end of a stay.
- Over a group (an object that is its own founding row) a member or agent seat is placed or removed only by a
  counted row, the founding record, the key's own end, or (an agent's key) a moderator's lone removal: a
  `Conf::Own` or `Conf::Seat` row of such a seat concludes nothing, offer and unseat alike. A roster seat needs the
  key's own consent: `SeatRow::consent_one` places one only for a node's seat (scope `node`, in `roster_seats`) over
  an infrastructure community (the founding record's `cohort_subkind`; until the binding's batch gives `kind_of`
  that field, the crate takes a group that is no community by its kind), never a founder's seat.
  Present a lone founder's later admissions as counted rows (a room of one grows by its member's proposal and the
  newcomer's acceptance).
- The kernel counts voices by person: a voice's room keys are one person through its key roster (the voice's self
  roster, `seat::Persons`), so two admissions of one person under two room keys are one member. The binding's
  checks (that a room key is the voice's, CC 3.1.3.2) stay the door's.

**A delegation chain**, for `Seats::stands`.
- The counted grant: an Offer, `Conf::Group`, counted over the holders, `sub()` true where it carries
  sub-delegation.
- Each onward grant: an Offer, `Conf::Seat` (not `Conf::Own`), `under()` the offer that seats the delegator,
  the same object, a scope the delegator's covers, the delegate's own acceptance, `sub()` where it may be
  passed on again.
- The depth cap is `SeatLaw::depth`. A term is the caller's to check at the door; `stands_at` reads only the
  seating offer's own instants. **`Seats::stands_at` and `holders_at` read the seating offer's stated end and are not the
  reading for a duty seat** (0.14.0): a duty seat's own stated end closes by a landing, never by an instant (CC 4.4.3.19,
  CC 4.5.13: "no node's clock is read"), so ask `stands` and `holders` of a duty seat.

Present one standing per call: its own room's rows, and only the Removals counted under that room's roster. The crate does not scope a Removal by room: it cuts by the key alone over the rows presented (conferral.rs, key_cut), so a Removal from another room in the same call would cut that key's rows here.

**Receipts**, for `conferral::answers`. One wire receipt naming several acts is one row per act named, each
with `of` that act, all under the wire row's own id (`tests/conferral_end.rs`,
`one_receipt_naming_several_acts`).

**Two bindings of one node**, for `standing::answers` and `manifest::stands_held`: present every binding of the node you hold
EXCEPT those whose owner is a room key, a re-binding with `on()` the binding it ends. A room key's binding is a row of its room
and is read there alone (CC 3.2, "The owner of a room key"); a root's grant is outside every room. This reading does not tell the
two kinds apart, so a room key's binding handed over is a second owner, and the node reads as having none. Two bindings to different owners that do not name each other leave the node with
no owner (`Nobody::TwoOwners`) until a re-binding of one is in the act's past, also where one is in the other's
past without re-binding it. `Nobody::TwoOwners` is a new variant: an exhaustive `match` adds the arm.

**Withdrawals and live seats.** A withdrawal's `SeatRow::scope()` names the one seat of its target it ends (a
founder laying down a duty); `None` ends every seat the target gives its signer. A scope naming a roster seat
ends the stay only where the target gives the signer that seat. `Live::scope` is the seat's own scope: one
founding record gives one `Live` per seat, with the same `offer`.

**A deputy under two standings**, for `standing::answers`: present the node's edge as its own act with `on()` the
owner's acceptance, and a deputy's act with `via()` its edge and no `on()`; `sub_delegation()` on an edge that
may be passed on. For the deputy's act to stay in force after a re-binding, the old owner receipts the act and
its edge. An act on the acceptance itself (no `via`) must be the grantee's: a deputy's act presented so stands on
nothing (`Nobody::NotTheGrantee`).

**A deputy edge**, for `conferral::answers`. This is the deputy of an exercised standing, not the delegation
chain of `Seats::stands` above.
- The edge is a `Kind::Act` signed by whoever deputizes, naming the head it is at. Nothing marks it: a row is
  an edge exactly when another act's `via` names it. `sub_delegation()` is true on it where the deputy may
  deputize onward.
- The grantee's own edge has no `via`. An onward edge, signed by a deputy, has `via` the edge that deputy is
  under. A deputy's act has `via` its edge.
- The gates are read from `via` alone. An act whose edge has a `via` itself counts only if the row above
  that edge has `sub_delegation()`, however the onward row is presented
  (`conferral_end.json`, `deputy_chain_no_sub`).
- The onward row itself is judged as its signer's own act, one hop higher, and counts there. Do not read its
  `counted` as "this deputation stands": ask about an act under it.
- What the crate cannot check is the `via` itself. An act presented with a `via` nearer the seat than the
  edge it was made under passes: derive `via` from the signed row, never from the caller's own reckoning.
- `Standing::deputy_depth` is the cap, `conferral::DEPUTY_DEPTH` (5) by the text. The depth is the `via` hops
  from a row up to the grantee's own edge. Every edge of the chain must be among the rows; one that is not
  is the row an `Undecided` names.
- In the fixture an edge that may be passed on is `sub_delegation: true`.

**A grant chain**, for `standing::answers`: the rows of one node under one root grant.
- Each bundle version: `Kind::Bundle`. The causal past must have an earlier version in a later one's past.
- **Which rows are owner bindings** (0.5.1): exactly the rows `seat::owner_binding(family)` accepts, by the header
  family alone (`ownership:{relation}:{target_kind}:{version}`; the purpose the payload table requires is the
  door's check, not the crate's). One row, two statements: present the owned key's statement (its `iss` the `sub`)
  as the signer and the owner's as a cosigner, as an Offer of scope `owner` over `Obj::Key(sub)`, `Conf::Own`, `to`
  the owner's statement's key. A `self:delegates_to` row, whatever its purpose, is no binding; present no mirror row.
- Each owner binding: `Kind::Binding`, `owner()` the owner. A re-binding has `on()` the binding it ends. Two
  re-bindings of one binding are refused (`Refused::SeveralEnds`).
- Each owner's acceptance of the grant: `Kind::Acceptance`, signed by that owner, `on()` the owner binding it is
  made under, from its `refs.also.cites` (N7, CC Part 3 "The owner's acceptance"); present every cited row as
  `cites()` where there may be several, and a binding's node as `node()`, filled from the owner binding's CWT
  `sub` (the key owned). A cited binding MUST carry `node()`: one without it is refused (`owner_binding_other_key`; `acceptance_other_binding` before 0.9.0),
  never passed. `owner_of`
  checks it: exactly one cited row (two is refused), an owner binding its signer owns, of the grantee's key, live at
  the acceptance (no re-binding of it in its past). A cited binding not held waits, naming it. A re-binding of the
  cited binding later ends the acceptance's standing: it does not follow the owner's newer binding; the owner
  accepts again citing a live one. `owner_of` reads the bindings among the rows it is given: pass the rows of the
  grant's own subject node only (or present each binding's `node()`).
- Each act: `Kind::Act`, `head()` the bundle version it names, `on()` the acceptance it stands on. An act
  with `on()` a binding, or none, counts for nobody.
- The grant's end: `Kind::GrantEnd`, `head()` its bundle version. A receipt: `Kind::Receipt`, `on()` the act.
  The grant's `Standing::role` says who receipts under the grant; under a binding only its owner does.
- Give the real past. An act that reaches a re-binding through any row it names has that end in its past and
  does not count under the binding it ended (`conferral_two.json`,
  `backdated_after_an_act_under_the_new_owner`).
- Not checked here: that the act's signer is the node the binding binds. Present one node's acts.

**What `names()` of a content row leaves out** (0.14.0; CC 3.1.3.2: "A content row does not wait for a row it names this way"). Do not
name a content row's `refs.prev` or `refs.further_prev` in `names()`, nor the `refs.trusted_through` of a removal, a resignation, a `keeps`
row or a key's end: no row waits for them, and no rule reads them from the graph. `content::answers` reads them through
`ContentRow::prev` and `ContentRow::tips`. The `prev` of an MLS Commit, a window row or a bundle stays a name.

`refs.answers` of a content row is left out of `names()` too. For the READER's own rows, given as `Kind::Ack` (its reply, naming the message it answers), the past oracle still answers yes for the message they answer: CC 2.4.1.1 at v1.0-rc24, "A reader's own row shows that the reader held the message it answers and every row in its past". So after a key removal that the reply does not have in its past the message stands for that reader, the author's earlier message behind it by `prev` does not (unless the reply names it), and a reply with the removal in its past cuts the message.

**A removal in a room's content**, for `content::answers`. Give a member's removal once, as `Kind::End`. A
content row that names it as its head is read as naming a head at which the member is out.

**A party a content row names retracts it** (CC 2.4.1.1 rule 2: between peers the person named retracts; the
Constitution's rulings for 0.5.2), for `content::answers_named` and `changed_named` (`content::answers` reads no
such retraction).
- Give `ContentRow::subjects` on each content row: its `subject_key_ids`. The default is empty, and then nothing
  changes.
- Among the rows for the author, give each retraction of the author's rows signed by a key of a party those rows
  name, as `Kind::Content` with `retracts()`, and the key removals (`Kind::KeyEnd`) of those parties' keys, as for
  the member: a retraction a key removal of its party cuts is not read, so an evicted key does not retract.
- By person, as the author's: `subject_key_ids` names a key, the party is that key's person (or agent), and any
  live key of the party retracts. `withdraws::Parties::same_person`: two keys are one party's, from the key-person reading
  (`seat::person_keys`); a removal of a key signed by another key of the party is read only where it
  `concludes`, as the member's.
- `Parties::not_affiliation`: the key is not an affiliation's (an affiliation withdraws no statement about itself)
  and not the room's count. It is no personhood test: a keyed agent's key passes, and an agent named in peer
  speech retracts it.
- Give as `Kind::Content` only peer speech (`chat:*`, `file:*`) that you have admitted: never a row on the kept
  list of CC 2.4.1.1 (`capacity:*`, `detection:*`, `licensure:*`, `revocation:*`, a duty-holder's record, an act
  under a declared class), never a cosigned or counted row (rule 0), never a row you have not admitted (one
  naming a key outside its audience concludes nothing). The kernel cannot tell them from content.
- Rules 3 and 4 are yours: a proxy's retraction for a party named by canonical hash (rule 3) and a delegate's
  (rule 4; an owner retracting for its agent is one) are not read here, and the kernel gives no answer for them.
- The retraction is read in the target's room, whenever it is signed, whether or not it counts or is kept, and
  whatever the named party's own seat (one that left the room still retracts); it has the author's retraction's
  effect (`W.retracted`). What the signer and the named party may keep at `self` scope (CC 2.4.1.1) is the
  store's, not this answer's.

**The consent peer set**, for `consent::may_send`, `peer_set` and `replication_set` (Edge's attestation-plane
replication; CC 3.3.7). Edge's replication set is the operator-addressed peers that are in `consent::peer_set` of a
principal of the local node (`consent::replication_set`), and `consent::may_send` gates each row: it moves only under
a `consent:replication:v1` grant in force from the node or its one owner to that peer whose classes cover the row's
class. A grant permits and never obliges: a node may always send less, with no row.
- Present each grant as `Kind::Grant` (`attesting_key_id` the signer, `peer()` the one `subject_key_ids` entry,
  `classes()` the `attestation_prefixes` as signed, `at()` its `asserted_at`, `until()` its `valid_until`,
  `federation()` its `cohort_scope`), each `withdraws` or `recants` of one as `Kind::Withdrawal` naming it, each
  node's announcement as `Kind::Announcement` (the node's OWNER-binding placed at `cohort_scope: federation`: signed by
  the owner, `announces()` the node), and every other row (the node's own rows a reading is at among them)
  as `Kind::Other`; conclude them with `consent::conclude_rule` beside the families' own rules.
- Pass a `consent::Reading` (REQUIRED; no default counts every voice), over the key lane, the seat rows and these
  rows in one causal order, for the reading node: `counts` is `key_end::KeyReading` (its reader, final counts and
  self roster), `person` is `seat::Persons::voice` over the concluded rows in the row's past, and `owner` is
  `seat::Seats::owner` over the concluded rows in the row's past (NOT `live_binding_at`: a key's revocation is read once, by `counts`, so an honest revocation keeps the voice of the owner's rows in its past; reading it again by instant silences them) (with the row where asked; every held row for
  none). Conclude every lane ONCE, in one causal order: the key lane by `key_end::conclude_rule`, the consent rows by
  `consent::conclude_rule`, the rest by the seat rule; build the `KeyReading`, the `Persons` and the `Seats` over
  that one conclusion, and give `Persons` a cut that carries the key view (a key's key-lane revocation is read
  through `KeyView::revoked`). `tests/consent.rs` (`end_to_end`) is a worked reading.
- Who withdraws is one rule: the grant's signer as a person (another live device of the granting person), a named
  party (the peer, or a node the grant is for), or the owner of the grant's signer; an ownership's end, and the end
  of a device key as the person's (an eviction, a revocation; its key ends through the key view), cuts a withdrawal
  that stands on it. `person` is asked over a row's past with and without the row (`inclusive`). A thief's grant concurrent with the key's revocation or rotation moves nothing
  whatever instant it states; one a reader took up stands for it until a withdrawer ends it. The signer's own
  concurrent regrants that name neither settle nothing (no grant in force); the next regrant naming both does.
- A grant held between the two (`federation()` false) reads no announcement: holding it between the two nodes and
  serving it to no other is Edge's duty. One at federation scope (CC 3.3.7 as ruled) presents `cites()`, its
  `refs.also.cites`, naming each of its two nodes' federation owner-bindings (their announcements). Each cited
  announcement must be held, count by the key view (its signer, the owner) and be live: a `withdraws` of it
  (`Kind::Withdrawal` naming it; concluded like a grant's) un-announces the node, the self binding standing. A cited
  row not held: the grant WAITS (`consent::federation_of` gives `Federation::Waits(id)`; `consent::waits(at)` lists the
  rows to fetch), in force nowhere until it is held. A grant that cites no live announcement for a node, or cites a
  binding that is ended or is not at federation (no `Kind::Announcement`), is `Federation::Unplaced`: it counts as no
  federation grant. `consent::placed` takes the reading row's index (`at`) since the announcement's end is read there.
- **0.6.9 (CC 3.4.7.3, CC 4.4.3.19, ruled 2026-12-01).** `Reading::delegator` is REMOVED: the steward arm is the node
  key's own person (`Reading::person`: the person consenting in their own voice for their own device), never custody;
  custody of a machine comes only from its owner (a principal), and an unmarked `delegates_to` confers a job, not
  custody. An agent's key is its own person (`seat::Persons::voice`), so it has no steward. An owner's grant names
  the node it moves in `for_key`; one that names none is malformed and moves nothing (the node's own grant carries
  none and moves the node's own rows). Set `ConsentRow::announces` on an announcement and `ConsentRow::cites` on a
  federation grant.
- Read at the row being sent, or the node's own latest row, never at a clock; `now` is the caller's instant for the
  term only, so nodes agree on a term's answer only at the same `now`.
- Not read here: the `cohorts` allow list of an owner's grant for its own node (CC 6.1.5.3), and whether the class
  itself is a grammar the namespace admits (persist's `consent_grammar::covers` also asks the matcher).

**Windows.** A `WindowSpec` literal states `opener` (`None` unless the opener's signer holds another scope than
the counted one). `window::outcome` answers a met at-once count with no landing row. A ballot (an answer a
`How::MoreOfVoted` clause reads; the fallback's `ballot:moderation_action`, `for` or `against`) withdrawn by its
own signer is a seat withdrawal naming it (`SeatKind::Withdraw`, `target()`): `window::unwithdrawn` reads it.
Every window's receipt is a `window:held` row and its landing a `window:landed` row stating the outcome
(CIRISConstitution#221). Those names are entries of the caller's table: the crate reads a row's `WinKind` and
never its family, and checks no family. Where every counted clause is over `Base::Others` (the members' check), the opener's
signer is no concluder (`window::author_apart`). A table for the accord's halt is the holders' confirmation of a
halt, a count (CC 4.2.1.1); the halted node's own fuse, on its own clock with no landing, is the node's and is not
read through `window::outcome`. A clause over
`Base::Stated(n)` (the base `active` above the base law's `k`) takes `n` from the caller: it is the census's
figure (CC 6.1.9), and the kernel does not check it (a stated `n` below the members at the head counts as those members).
`Base::Stated` is a new variant of a public enum: a caller's exhaustive `match` on `window::Base` breaks and needs
an arm for it. `window::author_apart` takes the opener's signer out of the concluders of a table every counted
clause of which is over `others`: such a table is a judgment of its opener's signer (the members' check, where the
act opens its own window). Present an opener whose signer is a proposer, and not the subject, under a table that
counts some clause over another base.

**Charters, acceptance edges and licences**, for `charter::declared` and `trust_rows::read_licence`. Present rows
only: the crate reads the edges, the charter and the issuer's standing from them, and takes no edge list.
- A community's charter is its record's `licence_classes` (`SeatRow::licence_classes`: (class, legal_weight)
  pairs), on the founding record and on each change of the record (scope `record`). A version is the whole
  record: a change that states none declares none. An affiliation is a community record whose `declared_cohort`
  is `affiliations` (`SeatRow::declared_cohort`).
- An acceptance edge: a `delegates_to` row (`TrustRow::is_delegates_to`) bearing `trust:accepts:v1`, its
  authority `accepts_dst`, `trust_classes` (`None` where absent; a present list is passed as stated, the crate
  refuses an empty, unsorted or repeating one), `trust_depth` (`None` where absent; the crate refuses one outside
  0 to 5), and `on_behalf` where it speaks for a community. A community's edge carries its duty holders'
  signatures as cosigners and names the community's newest counted changes.
- A licence: `licence_authority` and `licence_class`, naming the rows its standing rests on (the license seat's
  offer and acceptance, or the community's record). Its `asserted_at` (`Dated`) is the instant its seat's term is
  read at.
- A license seat: an Offer of scope `license` over the authority; over a key, by that key (`Conf::Own`), and onward
  under it (`Conf::Seat`, `sub` for a chain); over a community, `Conf::Group` counted by its duty holders
  (`counted` `duty`); over an affiliation, by its body under its protocol. Its term is its own `asserted_at` and
  `valid_until` (`Dated`, persist: `expires_at`).
- **The door's checks, a single row's own fields, which the crate does not make:** refuse a license-seat offer
  that states no term (`valid_until`), or a term longer than 365 days from its `asserted_at` (or than the charter's
  `role_term` where it states a shorter one). The crate reads a seat with no term as unbounded, and the cap needs
  instant arithmetic the crate's `Dated::Instant` does not have.
- An acceptance edge's term is its own `asserted_at` and `valid_until`, read at the caller's `now` only. **Caller
  duty: pass `now`** to `read_licence`; with none, no edge is walked. Every edge carries a term (CC 4.4.3.12): the
  door should refuse an edge stating none, and the crate does not walk one. A licence under a term-bearing seat must
  state its `asserted_at`, or it meets no term.
- Body growth: an authority act concurrent with a change of its body the reader holds is counted over the grown
  body, and one behind the reader's own acknowledged line concludes nothing for it. Present every row the reader
  holds: a reader holding none of the body's newer changes is the residual (it cannot know). The same re-count
  (`seat::recount_on_growth`, one function for the seat walk and the trust walk) covers every conferral of an
  authority seat:
  - a lone conferral is gated again against the grown body;
  - a counted conferral is counted at the body's newest counted changes over the grown rows, with the ends the reader
    holds read in.
  Growth is seating only: offers and their acceptances. These are no growth against the act:
  - an end;
  - a change of the record;
  - an acceptance of an offer already in the act's own past.
- **Named residual (one batch at one head).** Duty conferrals by the same deciding voices at the same heads are one
  batch, and none is re-counted against another: a majority at a head could seat them all in one row there. A late row
  of that batch at the old head concludes nothing for a reader whose line has passed that head. It is void as a
  self-fork for a reader that holds a later row by the same signers: any row they signed that names a newer head, a
  withdrawal that ends no seat included (0.7.13). The residual is only a fresh reader that holds
  no later row by them. That reader reads the late row as part of the batch, which is the stated cost of the head
  rule. The same voices at a later head, or other voices, are re-counted.
  The same batch holds for counted changes of one body's roster itself (CC ruling 2026-12-01, CC 2.7.7 and 2.7.8): its
  concurrent counted changes signed by the same deciding voices (their signers less the seated keys' own yes) at the
  same head set are one batch, each read at the head it names. A person's n concurrent device adds to its own self roster
  all stand, with no re-count against one another. A different voice set at one head, or the same voices at a different
  head, are re-counted as above.
- **Named residual (the term).** Within its term a licence's instant is its holder's word, bounded below by the latest
  instant in its own past (`licensure_instant_before_its_past`). So a holder whose term has run can sign a licence
  dated inside the term, as long as nothing later-dated is in its past; the crate cannot tell it from one signed in
  time.
- **Caller duty (the term).** A node honours a licence under a term that has ended by its own clock only where the
  licence is in the past of a row the node already held when the term ended, or of a row by a key in its trust set
  that it held then. A licence first seen after the term's end with no such anchor is not honoured. The node's own
  receipt record decides this; the crate holds no clock and no receipts, so the caller checks it before presenting the
  licence as honoured.
- Every reason `read_licence` gives is a reading: the licence row stays admitted, and its reason
  (`licence_class_not_trusted`, `licensure_delegator_not_authority`, `licensure_authority_locked`,
  `licensure_link_withdrawn`, `licensure_instant_before_its_past`, `lapsed`, `authority_not_reached`) is no refusal at
  the door.
- Cases: `models/causal_kernel/check_charter.py` and `check_trust_rows.py`, in the `charter` and `trust_rows`
  fixtures.

## Which bundles are in force for a reader (`Root::heads`, 0.8.0)

CC 3.2 T6 "What moves the head": "A later bundle moves it, and nothing else does"; CC 2.7.9: "A reader's own acknowledged
head closes older heads for that reader only"; CC 3.3.4: "A sibling of the acknowledged head is behind no line, and the
two wait as tips"; CC 3.3.6.4. The reader's line starts at the bundle it acknowledged (read by its line), else at its
anchor. A held, counted bundle that descends from the line through counted bundles is in force with no acknowledgement
of its own; two counted successors of one bundle are both tips (folded where their regimes are equal, common holders and
seats where they differ); a sibling of the acknowledged head, counted on the same predecessor, is a tip too. A bundle
strictly behind the line (a fork off a head older than the acknowledged head's predecessor, or any bundle in the
acknowledged head's past) moves nothing. A bundle with too few statements does not count, and one whose predecessor is
not held is not placed, as before. **Caller duty:** pass acknowledgement rows in `Reader::acks` only as rows that close
what is behind them; the kernel no longer needs one per bundle, and an acknowledgement admits nothing ahead of it. Answers
that change from 0.7.x are listed in the changelog.

## Blobs of families that declare no size (0.9.0): what Edge and Persist do

CC 2.6.1.4: a row's `evidence_refs` names the blobs it cites; their bytes are served under the row's own family and audience,
`custody:{kind}` excepted. A size is declared only by `file:{version}`, the build manifest and the tree manifest; every other
family that cites a blob (holon, study, takedown, an MLS Commit's tree, a `scores` row with `evidence_refs`) declares none.
**Nothing you already do changes**: `LinkFacts` and `may_offer` / `may_receive` keep their signatures, and for the four families of
0.8.4 every answer is the same. **Persist** presents, as a `FileRow`, every row that names the digest in its `evidence_refs`
(`names_digest`), whatever its family; the gates serve it under its own family and audience and ignore a `custody:{kind}` row you
present beside it. Override `AudienceRow::cites_blob` to true for such a family if you call `copy::route` with `Want::Bytes`
directly; the gates do not read it. **Edge** keeps filling `LinkFacts::whole_size` with the declared whole size where a row
declares one and anything (0 is fine) where none does: it is not read for an undeclared size. An undeclared fetch is attempted on the
row plane; when the bytes have arrived call `blob::arrived(link.shaping, length, digest_matched, ceiling)`, with `ceiling = None` where a row
declares the size and otherwise your own LOCAL finite ceiling on the octets you buffer (CC 5.3.2.11: a blob cited only by a bare
`evidence_refs[]` string has no declared size, and a consumer fetching it enforces the cap of CC 2.6.1.6; never below 1 MiB, which the
crate reads a lower value as; SHOULD be published; never invent a size field): `Err(FetchFailure::TooLarge)` (more than 16 KiB on a
shaped-only link, which comes first; served as "This file is too large to access over shaped links"; a retry on an unshaped link is
allowed), `Err(FetchFailure::OverCeiling)` or `Err(FetchFailure::DigestMismatch)` is a FAILED FETCH, never a refusal of the row: the row stays held. The digest is the
receiver's to compute; the crate hashes nothing. An approval is declared where the held tree row naming the same digest is among the
rows presented; where it is not held the fetch goes as undeclared (rows never wait for blobs).

## Custody of a blob (0.9.0): what Persist supplies

CC 3.1.3.3: a node signs a `here` for a row B, and offers B's blob, only where it holds the bytes under some
row whose audience contains B's audience, or under rows authored by B's signer. **Persist** supplies, per digest, exactly one fact:
`HeldUnder::Recorded(&entries)`, the rows the bytes were received under (one entry for each (digest, row) at every door where bytes
land: the fetch that finishes, a row that carries its bytes, a re-receipt), or `HeldUnder::PreRecord`, for a blob held before the
record began (the mark; every held row naming the digest is then read). A blob held before the record and received again since is
presented by its entries, as `Recorded`. Call `blob::may_offer_under(.., held_under)`; `blob::may_offer` is the same call with
`PreRecord`. A new wait, `Pending::CustodyNotForAudience` (`custody_not_for_audience`), is re-asked when the bytes are received under
a row that has the audience; `Pending` is `#[non_exhaustive]`, so a match on it needs a wildcard. Sign no `here` for a row where
`blob::custody_for(row, held_under, files, digest, rd)` is not `Allowed`; a `here` already signed for such a row is still read by
`held_here` as a fact about where the bytes are, and never makes the offer. Where a row is withdrawn, pass
`blob::kept_by_other_row(id, files, digest, held_under, rd).is_kept()` as the `kept_elsewhere` fact of `erasure::may_erase` (see "The kind of a row's digest" below). What B's signer
itself holds is the producer's duty: no door check. The audience of an entry row is read with the same `Readings` as the gates, and
`audience::contains(a, b, person)` is public for a caller that asks the question alone.

### The kind of a row's digest (0.12): custody, keeping, and what a store passes

Every row that names a digest states, for that digest, one kind: `FileRow::digest_kind(&digest) -> Option<DigestKind>`, **required, no default**. It is your fact, per (row, digest); the kernel does not derive it from a family.
- `DigestKind::File`: the row names the blob as a file or as evidence (`evidence_refs`): a `file:{version}` row, a manifest (build, file tree, installer, approval), a `holon:claim` naming blobs. A row serves each blob it names to its audience.
- `DigestKind::Own`: the digest is of the row's own content that travels apart from it: the words of a message, the disclosure of a row. It is served under that same row, by the rule of its family alone.
- `DigestKind::Consent`: own content that goes to a peer only under a consent naming the peer: a trace's body.
- `None`: the row states no kind. It gives nothing and takes nothing.

Pass **every held row naming the digest** in `files`, trace, message and disclosure rows included, each stating its kind; the entries of `HeldUnder::Recorded` state theirs too.

**Custody** (`custody_for`, and so `may_offer`): for a `File` row, only `File` entries count (by audience or by author). Before the record, every live held row naming the digest must be a `File` row that qualifies, so a row of another kind, or one that states none, means no custody. For an `Own` row, custody is for that same row alone, under its own audience: recorded, the row is among the entries; before the record, it is the only live row naming the digest. For a `Consent` row the answer is `Custody::NeedsConsent`, whatever the audience and the entries: ask the consent (`consent::may_send`), not the audience. A row that states no kind has no custody. In `may_offer` the pending answer is `Pending::NeedsConsent` (`needs_consent`) where every row that serves is a `Consent` row; otherwise `CustodyNotForAudience` as before. `Custody`, `Pending` and `DigestKind` are `#[non_exhaustive]`/new: match with a wildcard.

**Keeping** is a separate question from offering: a row's own bytes are not destroyed on another row's word. `kept_by_other_row` answers `Kept::{Goes, ByRow(id), Unstated(id)}` (`is_kept()` for the flag). A live other row (not withdrawn, taken down or lapsed) keeps the blob when it states `Own` or `Consent` and is placed or its placement waits (recorded: and is among the entries; before the record: always); when it states a `File` kind and, before the record, is placed (whatever other rows name the digest: what the bytes came under cannot be told, and destroying cannot be undone; offering stays closed by `custody_for`), or, recorded, its custody over the entries that have lost the withdrawn row is allowed or waits; or, where it states no kind, `Unstated(id)` (recorded: and is among the entries). A row that keeps by a stated kind wins over one that did not state it, so a store can count the bytes it kept only for want of a statement. The cost, before the record only: a row of another member that names a file's digest can keep the bytes on a node after a row of yours is withdrawn; with a record, only a row the bytes also came under keeps them. Where the withdrawn row is not a `File` row and the form is `PreRecord`, no `File` row keeps the bytes: they were held under the withdrawn row as no file.

## The study record read (`study`, 0.9.0): what Persist supplies

CC 3.1.12. Present each held row of `study:statement`, `study:comparison`, `study:link` and `study:use` as a `study::StudyRow`
(`dimension`, `record`, `act`: plain, supersedes, recants or withdraws; the facts of the door: `wire_ok`, `score`, `record_len`,
`evidence_count`; and `findings` where your own check of a blob you hold found something). Call `study::door(&row)` before holding a
row: `Some(Door)` is the refusal of the ROW, from those facts alone. It never reads a blob or a finding. Your decoder keeps that every
digest is a `hash-digest` of bytes and never hex, that the first digest of `evidence_refs` is the record's own, that one signature
carries the row and that it names no head. Then `study::read(&concluded)` answers, for each (signer, dimension, record), `Answer::One`
(the signer's record), `Answer::Ended` (the one head is a recants or a withdraws) or `Answer::NoAnswer` (two heads or more, until a row
names both), with the findings of the head rows beside it. A row waits for the rows it cites (the `Concluded` set already holds that)
and never for a blob: serve and fetch a study row's blob through `blob::may_offer` and `blob::may_receive`, which read it as a blob of a
family that declares no size. A finding is your own report; the answer does not change with it. Two signers that disagree are two
records and the reader's trust set decides between them (CC 3.2); that choice is not made here.

## Does a key grant conclude (`key_grant`, 0.9.0): what Persist supplies

CC 3.3.2. Replace the composition of `members_at_row`, `person_at`, `author_person_at` and the key lane's end rule with one call:
`key_grant::concludes(&concluded, &law, &spec, &grant_id, &placed, complete, None, reader)`. Present each key grant as a
`key_grant::KeyGrantRow` (a `SeatRow` and a `KeyEndRow`; `grant()` gives its facts, `None` for a row that is no key grant, and
`seals()` the `at_rest_sha256` a row sealed). `placed` is YOUR `audience::place` answer for a sealing row (`Sealed::Placed(family)`,
`Waits(row)` or `Refused`); `complete` says you presented every grant a forward can cite. The answer is never a refusal: a grant whose
signer is not its sealer is admitted and fills no slot (`ConcludesNothing`, with the token of the leg). A forward stands where some
cited chain stands; there is no depth bound, and an incomplete presentation waits. For an act standing on a grant at row `A`, ask
`key_grant::in_force_at(&concluded, &grant_id, &A, &removals)` with `removals` the rows that evict the grant's signing key (from
`seat::room_removals`, filtered to that key): a grant concurrent with such an eviction that is in `A`'s past is out of force at `A`; the
epoch seal already reads this through `epoch::mint_covers`. A reader's own line and final counts go in `reader` (`counts_for`). A grant is a row its
sealer signs alone (0.11.1): beside the signing key's revocation it stands where you held it first and it is dated before the moment
stated, beside a rotation where you held it first. Answer `SeatRow::held_first(end)` on the grant for both ends, and give the grant its
`KeyEndRow::instant`: a grant that states none stands only in the past of a revocation.

**Which name a grant to a seated device states (0.20.0).** `sub` (the voice) is the PERSON, by the first key of their list, in a public room and in a
private one (CC 4.4.3.16: "Each row is addressed to the voice and names its key in `recipient_key`"), and `recipient_key` is the device's key. It is so
whichever key the room's seat names. A producer names the first key in a seat ("a producer MUST name them so", CC 4.5.4), but a seat that names a
further key of the person's list is read as the person's seat, so the voice is seated there too (`ConcludesNothing(key_grant_recipient_not_seat)` before
0.20.0). Naming the device as the voice concludes nothing (`key_grant_key_not_of_voice`): the device is a key of the voice and never the voice.
A device the person took off their list before the grant, or a seat given after that removal, is no key of the voice's, as before.
The same holds for a minter (epoch): a key the roster holds for a person's seat mints while it is on that person's list, and the person's other keys mint for
themselves, though the room's seat names only one device. A device its person took off the list, in the grant's own past, mints nothing (`key_grant_signer_not_sealer`), and a
grant of it with the removal beside it stands. Nothing to pass: the seat and list rows of the past are all it reads.

## An owner binding that names a group (`standing`, `seat`, 0.9.0): what Persist supplies

CC 3.4 "A key held for an organisation": a binding whose `on_behalf_of` names a group. **Nothing changes for a binding that names none.**
For one that does, present it with `StandingRow::on_behalf()` (and `SeatRow::on_behalf_of()` to the seat lane): the named group and the
kernel's OWN kind answer for it, never your own judgment: `seat::kind_of(&law, &get, &Obj::Row(group))` over the rows you hold gives
`Some(CommunityKind::Affiliation)` (`OnBehalf::Affiliation`), `Some(any other kind)` (`OnBehalf::NotAffiliation`) or `None`, the founding
record not held (`OnBehalf::NotHeld(group)`). An affiliation binding binds the steward, who answers for who owns the key; the
affiliation answers alongside once its count is met and that count is never a reason to wait. A binding naming a group that is no
affiliation is admitted and concludes nothing: an acceptance that cites it is `acceptance_other_binding` (read
`standing::detail(act, &index)` for `owner_binding_not_an_affiliation` as the reason detail), and it is never a live owner or a rival and
re-binds nothing. A group not held waits on its founding record. A binding that the key itself has not cosigned is presented with
`StandingRow::cosigned_by_key()` false: it is held and no binding in force, the acceptance that cites it is `acceptance_other_binding`, and nothing waits on it.
The seat lane reads `SeatRow::on_behalf_of()` itself for `Seats::owner` and its kin, from the founding records among the rows it holds; the standing lane
takes `seat::kind_of`'s answer through `OnBehalf`, and the host never passes its own judgment.

## Blobs: asked again at arrival, kept by a row, and the `none` at the cut (`blob`, 0.9.0): what Edge and Persist do

- **Arrival is asked again.** Permission at request time gives no right to keep the bytes. When the bytes have arrived, call
  `blob::arrived_for(files, custody, from_holding, digest, link, rd, length, digest_matched, ceiling)` (it asks `may_receive` again over
  the rows and readings you hold now, then `arrived`): where the row is by then withdrawn, taken down, lapsed, or no longer for this node, or the
  sender's receipt has ended, the answer is `Err(FetchFailure::NoLongerAdmitted)`, a failed fetch: the bytes are not kept and are fetched
  again once the row reads. It takes no verdict from you, so none can be presented wrong. `blob::arrived` is unchanged.
- **A row that has not concluded keeps nothing.** One rule for every family: a row whose own reading waits, or that is not placed, has no
  custody; `blob::kept_by_other_row` is false for it, the blob descends under the other row's withdrawal and is fetched again once the row reads.
- **A `none` is owed at the cut** (CC 3.1.3.3 rule 4: a device ends its own report by re-acknowledging `none`). When a node cuts a blob's
  bytes under a withdrawal it signs `none` for the same holder, digest, scope and room. No kernel reading changes: a reader that holds the
  withdrawal answers `withdrawn` before it reads custody; one that lacks it reads the stale `here` until the `none` arrives, and then the
  holder has no receipt (`sender_no_receipt`).
- **A node with no binding in force has no standing of its own** (CC 3.2, CC 5.2). A binding the node has not cosigned (the owner's voice
  alone, or the node's alone) is held and in force for nobody: the owner reads answer none, the node is on no roster and is no person, a
  row that reaches it only through its owner is not for it (`copy::route` answers `not_audience`, `may_receive` likewise), and nothing is
  parked. Only an explicit signed act gives such a node standing: a `member` seat in a room that the node itself accepted (or an agent seat there,
  or a node seat in an infrastructure community), and an `addressed` row that names it. "No owner" implies none of these.

## A moderator's content withhold (`moderation::item_state`, `seat::content_withhold`, 0.9.0): what Server and Persist do

CC 4.5.13, "A moderator's withhold". Present each `content_class:{class}` row as a `seat::SeatRow` with `content_flag()` true (its object the room,
its `head` the roster head it names) and a `moderation::ModerationRow` (`flag_class`, `flag_item`; a `withdraws` of a flag gives `flag_withdraws`),
then call `moderation::item_state(&concluded, &law, &spec, &item, &item_room, own, &reports, &window, now, cannot_say, "reported")` (0.15.0: read the next section first). Answer: `Item::Held`
(a withhold stands), `Item::Gated` (after a lift of a withhold, or where the members' vote went against), `Item::Shown`, `Item::Removed`, `Item::TakenDown`, with every withhold that stands (`flags`: row
id, signer, class, ascending by id; "the flag" of a single display is the first) and the classes a reader's consent must answer (`needs`).
- **The item's room (0.20.0, `REPORTS.md` R15).** Every reading that takes an item also takes `item_room`, the row id of the room the item is placed in: you hand it in, and
  the kernel does not default it to the flag's room. A withhold and an approve-to-keep count for the item only where they are placed in that room; one placed in another
  room is as if not held, whoever signed it.
- **A report counts only where its opener counts (`REPORTS.md` R16).** `item_state` and `item_answer` leave out a report whose row is not held or did not conclude
  (`moderation::report_counts`): only a member seated at the head the report names opens its window. Hand in every report row you hold; the answer lists only those
  that count, so look a report up by its id, not by its place in your list.
- A WITHHOLD is a flag against the item whose signer holds `moderate` at the head the flag names. A flag that names no head, or whose signer
  holds no `moderate` there (even if they gain it later), is the member's proposal that opens the window, or nothing. Where
  you want one answer for the item, read `item_state`.
- It is a lone act of a `moderate` holder and reads through the end rule (E1 to E8) as slash, takedown and quarantine do, with no carve-out: after any end
  of its signer's `moderate` seat a withhold with no clean receipt by ANOTHER holder is out of force from the end's head.
- It ends by its signer's withdrawal, or by the members' lift (`moderation_overturn`: a strict majority of the members at the head the act names, the
  flagging moderator apart, floor of two, within 48 hours; the window enters as before, by your `first_held` facts: the kernel reads no clock). Another
  moderator's act does not end it (a second flag is a second withhold); a reconsideration row alone ends nothing. What the item is after each
  end is the next section's.
- Each class is its own withhold: the item is held while any withhold stands; after a lift it stays consent-gated, never plain. A withhold signed
  after a lift is a further act and holds again. A reader's own standing `view_consent:{class}` naming the item serves that reader alone
  (`item_held_for`): the item is shown to them only where their consents answer the class of EVERY entry of `needs`.
`seat::act_in_force` is unchanged; `seat::lone_act_in_force(.., duty)` reads any lone act under a duty.

**Whether a duty holder's act is in force, the members' lift included (0.20.0, `TAKEDOWN.md` T7, T8, #208).** Ask ONE function: `moderation::in_force(&concluded, &law, &spec, &act, own, &lifts)`.
It is `seat::act_in_force` (the end rule, a counted lift row, a takedown not reversed) and not lifted by the members' objections, which are no row: `lifts(act)` gives `Some(LiftFacts {
members, author, objections, act_held, window, now, closes })` (the arguments of `lift_standing`) for an act you hold objections to, `None` for any other. A lift that the text does not
reach (a takedown on an immediate-removal basis, or on a basis outside the closed set: `moderation::lift_reaches`) reads nothing. `withdraws::takedowns` and `withdraws::taken_down` take the
same `lifts` and read this answer. Do not compose `act_in_force` and `lift_standing` yourself.

**Takedowns: what they reach and what the basis requires (0.20.0, `TAKEDOWN.md`, #190).** `withdraws::takedowns(&concluded, &law, &spec, &row, own, &lifts)` answers, for a row, the notices in
force that reach it: the one that names it, and a notice placed in the row's room whose content row commits to a digest the row commits to, later rows included. Each is a `TakenDown {
id, requires, cut }`: `requires` is `seat::Requires::DestroyOnReceipt` (an immediate-removal basis: destroy the bytes on receipt), `WithholdThenDelete { secs }` (stop serving them, keep
them withheld `secs` on your own clock from the instant you execute the tombstone, then delete), or `Unknown` (a basis outside the closed set: keep them withheld, destroy nothing), and
`cut` the digests to cut. **State each row's digests: `SeatRow::commits_to()`** (the blob, the in-row bytes and the disclosures the row commits to, as your store names them; the kernel
compares them for equality only); a row that states none is reached only by the notice that names it. `withdraws::taken_down` is the ids. The table is `seat::BASES`.
**State which rows are a node's claim of a match: `SeatRow::detection()`** (a `detection:*` row; default `false`). A notice on the basis `perceptual_hash_csam` that names exactly one such
row counts where its signer owns the node that signed the detection, with no duty seat needed, and no end of a seat ends it (CC 4.5.3, CC 4.5.7; #193). With the fact left at its
default the owner's notice counts only where the owner holds the duty.

**What a report is after a withhold (0.15.0; `models/causal_kernel/REPORTS.md`).** One reading, `moderation::report_word(&concluded, &law, &spec, &item, &item_room, Some(&report), own,
cannot_say) -> ReportWord`, that `report_state` and `item_state` both read; set `Readings::word` from it (`Readings::new(opened, vote)` is the constructor; the struct is
non-exhaustive). Present every report of the item as an `ItemReport` (`id`, `readings`, and `landings` / `keep_rows` (lists, 0.20.0) where you hold the rows where its ballots landed or the
moderator's keep). Present the row where a report's ballots landed with `ModerationRow::landing_of` (the report it landed) and a withdrawal of a withhold with `flag_withdraws`.
- A withhold counts at the reader unless the end of its signer's seat is in its past, or an end is held that it is not in the past of and no row the READER (any device of
  their person) signed has it in its past and not the end; then it is as if not held. A withdrawal by the signer (any device) ends it and is a keep only on the same terms.
- It answers every report of its item except one that has what ended it in its past, or whose window's landing is in the withhold's past. **The producer's duty:** a new report
  after a release names the release it holds (in its past); one that does not is answered.
- **What EACH report makes of the item, and the members' lift by objections: `moderation::item_answer` (0.16.2).** It is `item_state` with one argument more, and returns that read and a `ReportRead` for each report,
  in your order. Delete in the name of a report that reads `Removed`, and only where the item is `Removed` as well. `lifted(flag)`: `Some(ids)` where `lift_standing` says `Lifted` of that withhold, with the
  objections it was counted over; `None` where not. `item_state` cannot see such a lift, since it is a count over your `first_held` instants and no row: it would hold the item, or show it plain once the moderator
  withdrew. A withhold that counts and was lifted stays lifted, whatever came first. A report that names EVERY one of those objections is a new matter, so a client that reports an item again after a lift names them all;
- A decision on one report (a keep, a count of ballots) answers the item's other reports that do not have it in their past; ballots of a window a withhold answered were set aside.
  A report is undefended, and the item removed, only where no decision answers that report and no ballot was counted on it. A withhold holds the item while it stands and
  gates it once lifted, also where it answers no report (their votes had landed before it). After a withhold fell with its signer's seat, another moderator's keep or the
  counts of all the item's reports together decide, and nothing is removed.
- **`Readings::keep`: fill it from `moderation::keep_counts(&concluded, &law, &spec, &keep_row, &item_room, own)`, not from `seat::act_in_force`.** A keep signed before its signer's
  seat ended goes on counting, receipt or none; read as an act in force it fell when that moderator left, and an item they had kept could be removed. Give the row as
  `ItemReport::keep_rows`. A report can have several keeps (two moderators) and several landings (several members sign one count): state every one you hold. A later report that has ANY landing of a count in its past is a new matter as to that count; a keep answers it unless THAT keep row is in its past. A fact you cannot give: `cannot_say` (gated, never removed).

## Manifest standing (`manifest`, 0.9.0): what a host implements, and the one call

Does a build manifest, a file-tree manifest or an approval stand: CC 3.1.2.1, CC 4.2.1, CC 4.5.5, CC 2.4.1.1. The rules are
`models/causal_kernel/MANIFEST_STANDING.md`; the answer is `manifest::stands_held(m, &held) -> Answer`: `Stands`, `Refused {
row, token, other }` or `Waits(list)`, with `blob_checked`, `signer_granted`, `grant`, `acceptance` and `supersedes`. A host
presents rows and facts that need bytes or a store; it works out no fact of the answer by its own rules.

**What the host implements.** One row type `R: manifest::HeldRow`, which is `ManifestRow + StandingRow + WithdrawRow` with the
same `Id` and `Key` (a withdrawal is judged by `withdraws::admits`, which takes the withdrawal and its target as one row type,
and the target is a manifest row, an acceptance or a decline), plus five facts (`is_manifest`, `withdraws`, `is_decline`,
`sub`, `answers`; `voices` for a withdrawal of a grant that several holders signed). The three traits ask some facts under
the same name (`id`, `signer`, `head`, `kind`); the adapter reads each by its trait's path. Present a manifest row to
`standing` as `Kind::Act` (`head` its `refs.head`, `on` the acceptance it stands on), an acceptance as `Kind::Acceptance`
(`cites` the owner-binding it is made under), a binding or re-binding as `Kind::Binding` (`node`, `owner`, `on` the binding it
re-binds), a receipt as `Kind::Receipt` (`on` the row), a withdrawal of the grant as `Kind::GrantEnd` (`head` the head it acts
from), and the grant's bundles as `Kind::Bundle` rows naming the ones they extend.

**What the host supplies, in `Held::new`.** `rows` (every held row of the chain: the manifest rows and the rows they cite,
the acceptances, declines, bindings, receipts and withdrawals of the signer's grants), the `Root` and the reader's `Reader`
(`Root::grant_in_force`, `descends`, `withdrawal_counts` read them), `identity` (a key's identity type: a person's key has no
owner), `past` (the causal past by what rows name; `Err(id)` the row to hold to tell), `parties` (the readings
`withdraws::admits` takes), `conferrer` (a key on the conferring side of the grant: whose receipt keeps a row under it),
`misplaced` (an acceptance not placed at `federation`: audience's reading), `blobs` (the facts of each manifest row's blob:
`Blob::NotHeld`, `Blob::Unread`, or `Blob::Held { len, digest, codec, project, version, target }`, raw, never a verdict; the
crate compares them with the row's `manifest_size()`, `manifest_hash()` or `evidence_refs()` and its project, version and
target, in the text's order, and passes the codec's token through), and `complete` (which of the six parts the host presents
whole: a part it bounds makes the answer wait on it and never turns into Stands or Refused).

**What the crate reads, and from where.** The grant's count: `Root::grant_in_force` (`manifest::count_of`). Descent of the row's
head from a bundle the grant names: `Root::descends`. A counted withdrawal of the grant: `Root::withdrawal_counts`
(`manifest::grant_end`). The owner of the grantee's key and the faults of an acceptance: `standing::owner_of` and
`standing::answers` (`owner_of_from`, `owner_of_identity`). Lines 8 and 16, whether a counted end of the grant or a re-binding
of the binding ends the row, with clean receipts as CC 2.4.1.1 reads them: `standing::answers` (`ends`; E1 to E8). Whether a
withdrawal of a row stands: `withdraws::admits` (`withdrawal_of`). The replies and the owner's decline: `replies`. The rows a
standing answer waits on are `WaitPart::Past`.

Not covered: two counted ends of one grant in one chain (`conferral::Refused::SeveralEnds`: nothing is said of the ends),
lapse (P3:112), and `attestation:*` rows. `View` is the lower level (the same answer over facts a host has already worked
out, `manifest::stands`), which the cases of `tests/manifest.rs` use; a host should use `Held`.

## What a quarantine withholds (`quarantine`, 0.11.0): what Persist presents, and what it stops reading itself

CC 3.1.9.2 `quarantine:{state}`; the rules page is `models/causal_kernel/QUARANTINE_WITHHELD.md`. **Replaces** Persist's serve-time refusal `BlobError::QuarantineWithheld { key_id }`
(CIRISPersist `1c4f0e65`, `src/federation/blobs.rs`: "a local holder of these bytes is quarantined ... withheld from serving by a live slash-borne marker", which names the
holder and reads the marker by `ask::moderation::lone_act_in_force`), and any per-row "is this key quarantined" read of the serve path. The refusal there is per local holder; the kernel's is per ROW and
per GROUP, by issuer (the module its doc links, `federation::quarantine`, is not in that commit, so what it read is not described here).

**Build once, ask once per row.** `quarantine::Reader::new(&concluded, &law, &spec, own)` over the held set, then `reader.withheld(&row_id, &placed)` for each row served:
`Withheld::Free`, `Withheld::Withheld(marker)` or `Withheld::Waits(row)`. **Rebuild the reader whenever the held set changes.** With no withhold marker held, or none of the row's issuer, a call is one
lookup and `placed` is never called.

**What Persist presents.** `quarantine::QuarantineRow` (a `SeatRow` and a `KeyEndRow`): a marker's `seat_kind` `Quarantine`, `family_param` `withhold`, `target_key` (its subject), `obj` (the group
for the duty), `head`; a key record's `record()`; a roster row's `obj`; and **`issuer()`, required, no default**: the row's `iss`, the identity it states and the door proved (a person's device states the person,
a node itself). It is never derived from a roster, and an absent issuer is a fault of the adapter, never "someone else". **`placed(id)`** is YOURS: the row's group as you place it with `audience::place`,
turned into a `quarantine::Group` by `group_of_placed(&placed, row.room(), &id)` (`In(group)` for a targeted placement, `Nowhere` for the commons or self scope, `Waits(x)` where the members at the head
the row names are not held, or the placement is undecided). It needs the roster, the persons and the members at the row's head; the kernel does not walk them. A marker's group is read the same
way (`placed(marker)`), so a marker that states its cohort scope at the commons or `self` withholds nothing.

**The blob.** `blob::may_offer_unwithheld(files, custody, peer, holding, digest, link, bytes_held, readings, held_under, &|id| reader.withheld(id, &placed))` beside `may_offer_under`: `Offer::Withheld(marker)`
where every row that names the digest is withheld; otherwise `Offer::Gates(verdict)`, the gates run over ALL the held rows with only the free rows serving: a withheld row (and one whose placement waits) is still
read by custody under `HeldUnder::PreRecord` and `Recorded`, never a route to the bytes, so a quarantine never makes a file travel wider. The bytes are kept: withholding never deletes, and a release restores serving.

**Membership rows (0.12).** A row of family `membership:*` (a resignation, an acceptance, a widening, a removal) that the subject issued is never withheld: they are its roster rows of the room (CC 3.1.9.2, ruled 2026-12-24). Present the family with `QuarantineRow::family_name()`. Its default is `None`, and a row that states no family stays withheld, so an adapter that has not added it keeps those rows withheld as before.

**What it does not do.** It changes no count and hides nothing a node does not serve; a withheld row still concludes and is read. A marker's own standing (the end rule E1 to E8, a release, the members' lift) is
`seat::act_in_force`, unchanged.

## A node's refusal of a peer (`refused_peer`, 0.10.0): what Persist presents, and what it stops reading itself

CC 3.4 "A node's refusal of a peer"; the rules page is `models/causal_kernel/REFUSED_PEER.md`. What the kernel answer replaces in Persist (CIRISPersist
`1c4f0e65`):

- `ask::claims::refused_at(dir, node, signer)` -> `RefusedAt::{No, Refused, Waiting}` answers the PEER-level question (does a refusal name the signer, a person it
  is a device of, or the owner of the node it is) and leaves "which of a refused signer's rows the door still takes" to the door. `Reader::take` answers it per row:
  the same signer reading (devices read over every row held, a node by its owner in the row's past or over all rows, a room key by the host's binding) and then the five
  lines of 1.3, so the door's own per-row logic and `refused_at` go.
- `ask::claims::refused_list` / `legacy_refused` (the `config:refused_peer` rows in force and the legacy `refused_peers` set): `Reader::refusals()`; the admission leaf is
  read by `config::config_value`, and a contested leaf holds no refusal, as `legacy_refused` does.
- `ask::reads::may_show_address`'s refusal arm (`address_refused`: `No` where `me` refuses `peer`, `Waiting` where that cannot be told): `Reader::yes(&person)` for the
  yes, and `Take::Waits` for the wait; the grounds read after it stay Persist's.

**Build once, ask once per row.** `refused_peer::Reader::new(&concluded, &law, &spec, &node_key, &facts)` over the held set, then
`reader.take(&row_id)` for each incoming row: `Take::Taken`, `Take::NotTaken(refusal_row)` or `Take::Waits(WaitOn)`. With no refusal in force a call is
one lookup of the row. **Rebuild the reader whenever the held set changes** (a row admitted, a row concluded): it borrows the set, so a stale one cannot
outlive it. Keep one per admission batch, not one per row. What it builds: the refusals in force (`reader.refusals()`) and the keys of the node's person;
the rest is filled lazily and kept while the set stands.

**What Persist presents.** `refused_peer::RefusedPeerRow` (a `ContactRow`, so a `SeatRow` and a `KeyEndRow`): `family()` (required: the wire family name,
`config:refused_peer`, `config:admission`, `erasure`, `takedown_notice`, anything else), `peers()` (a refusal's `refused_peer`, exactly one; an admission's
`refused_peers`), `commits()` (the `at_rest_sha256` digests a row binds), `for_key()` (an owner-binding's `for_key_id`), `row_room()` (default: `room()`,
and the group a `membership:proposal` invites into) and, from the seat reads already presented, `subjects()` (a refusal's subject, the node), `head()`,
`target()`, `to()`, `key_revocation()`. A refusal row whose `peers()` is not exactly one names nobody and refuses nobody.

**The host's facts (`Facts`).** `room_keys`: the `(room key -> person)` binding Persist holds from a binding row or an opened sealed invitation;
`Some(map)` means a key not in it is nobody's (the page's own default); **`None` means not supplied, and a key the rows cannot place waits**
(`WaitOn::RoomKeys`); a binding the host holds and cannot read is `RoomKey::Unread` (the row waits). `voices`: the node's own binding of its person to a
voice in each private room (never a row). Where it is missing, a proposal into a private room naming a key no held row places waits (`WaitOn::Voice`,
`WaitOn::VoiceKey`), never "no request". A proposal into a room whose founding row you do not hold waits (0.11.2). It
names its room by the declared group id, which only the held founding row ties to a row (`SeatRow::group_id`, `seat::group_of`): until you hold that row present `obj()` as `None`,
and the answer is `WaitOn::Row(proposal)`. When a founding row lands, resolve `obj()` again from the held rows and ask again. (An adapter that does know the row's id presents
`Obj::Row(room)`, and the answer is `WaitOn::Row(room)`.)

**Also asked of the reader.** `reader.bytes(&digest)`: `Bytes::Refused` only where every row that commits to the bytes is not taken; no committing row
held waits. `reader.room_key(&Claim)`: no room key is returned to a sealed invitation that claims a refused peer (`Claim::Unread` waits).
`reader.yes(&person)`: a yes to be shown an address ends while the node refuses `person` (the yes itself is a fact on Persist's devices, no row; the
refusal inside `may_show_address` is this answer).

**What it does not do.** It changes no count and hides nothing (hiding a peer's posts in a room is the client's). A refusal is lifted by its withdrawal
and by nothing else; the owner may withdraw a refusal its node signed (a local arm: `withdraws::admits` has no arm for it). A `config:admission`
set is read through `config::config_value` (the node's and the owner's rows, rule 5), a contested leaf holds no refusal.

**Three answers that changed (0.14; rules page 1.6, 1.7 and the gather page's fourth round).**

- **`subjects()` on a refusal row is the wire's `sub`.** A `config:refused_peer` or `config:admission` row names the node it is about there. Present it as
  `subjects()`, one entry. A host that leaves it empty used to have every refusal ignored and every row taken, silently: the unset fact gave the permissive
  answer. Now a held row of those two families with an empty `subjects()` that the node or a key of its live owner signed (a row of anybody else is ignored) makes `Reader::take` and `Reader::bytes` answer `Take::Waits(WaitOn::Row(that row))`
  (the least id where several are held), for every row; the gather answers the same, so the store must give such a row beside every `Refusals(node)` answer
  (the index by subject cannot find it); the arriving row is not held and never waits on itself. A refusal that states a subject, another node's, stays ignored and never makes this node
  wait. `touched_by(Refusals(node), row)` says yes for a row of those families whose subjects name the node or are empty.
- **`concluded` of the arriving row.** `step(.., concluded, ..)` and `Reader::take` no longer answer `Waits` on the row itself for a row that has not concluded.
  With no refusal in force, or a row from nobody refused, the answer is `Taken` whatever the flag: the flag is the door's own business there. For a row from a
  refused peer the flag is read by line 2 only: a withdrawal, unseat, revocation, erasure or takedown that has not concluded ends nothing, so line 2 does not
  take it. Lines 1, 3, 4 and 5 read the row's fields and past and never the flag, so a counted row that lacks further voices is still stored where one of them
  takes it. A row that is not held at all still waits on itself (`Take::Waits(WaitOn::Row(id))`).
- **A wait on a row the sender does not have** (a `Waits` on a row not held, a head not held, a voice or a roster the host has not stated) **is bounded by the
  host's own schedule**: the kernel names what it waits on and keeps no clock. **"Not taken" is an answer for now and never a stored verdict**: ask again when
  a row lands (`touched_by`), and do not write `NotTaken` or `Waits` into the row. A `Taken` stays what the rows held then said.
- **A gap behind `prev` (CC 3.1.3.2 "The series").** `RefusedPeerRow::is_content()` (default `false`) says the row is a message or a post, not a change of a
  roster, a vote, an end, a key row, a binding, a refusal or an admission; `RefusedPeerRow::prev_names()` (default empty) gives the ids the row names as
  `refs.prev` and `refs.further_prev` and in no other role. What the host does: for the ARRIVING row, `in_past` answers `Waits(x)` with `x` the least row not held
  that the row names in a role other than prev or further_prev; only where every row it names that is not held is named that way does it answer `Waits` on one of
  those, or it answers `Yes` or `No` over the rows held as if they were not named (either is read the same). The step ignores a `Waits(x)` of an arriving content row
  where `prev_names()` holds `x`; any other row waits on any gap as before. The rows behind such a gap are not held, so the answer lacks what they would add to the
  row's own past: the removals and re-adds of the signer's devices and the owner-bindings of its node. The removal of a device, an end, a withdrawal or a key
  record behind the gap can only make the answer the same or stricter. A seat or a binding behind it (a row that seats the signer on the peer's roster, makes the
  peer own its node, or re-adds a device after a removal the row names) can make it more permissive, as such a row not yet held does for any row: the answer is
  for now, and a `Taken` is stored. An adapter that implements neither method keeps the old contract (every gap waits). A content row with a gap only behind prev gets the answer the same row gets with that predecessor left out, so naming a missing row gains its signer nothing (a seat or a binding behind the gap can still make a stored `Taken` more permissive than the full past would give, as any row not yet held can).
- **`Prepared` holds `unstated`** (the sorted ids of those subject-less refusal rows, read once by `prepare` so an ordinary message costs no reading of its own; keep it with `refusals` and drop it by the same `rests_on` questions). `Prepared` is `#[non_exhaustive]`: a host takes it from `prepare` and never builds it as a literal.
- **`RoomKeyAnswer::Waits(id)` and `Yes::Waits(id)` are new** (`#[non_exhaustive]`; match them): `reader.room_key` and `reader.yes`, and `claim` and `yes` of the gather, wait on a held refusal row signed by the node or its owner that states no subject, or several with this node among them (on the wire there is exactly one; several without this node are ignored). Hand over an arriving owner-binding only when both statements are on it: the owner reading takes a binding's own statement as it stands.

## Has a contact ended (`contact_end`, 0.10.0): what Persist presents, and what it stops reading itself

CC 2.6.8 "A contact kept from a code", CC 2.4.1.1 "Who may revoke a key". **Replaces** `ask::person::contact_ends(dir, identity)` -> `ContactEnds { ends, waiting, failed }`
(CIRISPersist `1c4f0e65`), which lists each ended binding with the ending row and the INSTANT it states (`asserted_at`) and compares instants (`ContactEnds::latest`)
to tell an end from a fresh acceptance. Its own doc says it reads instants "until the Kernel carries that reading itself": this is that reading, by the rows' past: an
end ends the binding and every binding of A to C in its past, a binding with the end in its own past is a fresh contact, one concurrent with it stands, no instant is
read. `ContactEnds::waiting` is `Contact::Waits`.
`contact_end::contact(&concluded, &law, &spec, &person_a, &contact_c, &delegations)` answers `Contact::Live(bindings)`, `Contact::Ended(end_rows)`,
`Contact::None` or `Contact::Waits(row)`. A contact is a live owner-binding by A (its author) addressed to C (`ContactRow::for_key`) that both the node and
the owner stated. An end is a withdrawal `withdraws::admits` admits, or the owner's `key:revocation` of the node naming the binding in `refs.head`; it
ends the binding and every binding of A to C in its causal past; a binding with the end in its own past is a fresh contact; a binding concurrent with it
stands. A binding is also voided where either statement key (the node's, the owner's) has revoked itself and the ONE act rule does not hold it up
(`seat::voiding_revocations`, the rule `live_owner` reads the owner's statement key by since 0.9.1): under a bounded revocation it stands where the revocation has it
in its past and it is dated before the moment, or where the reader held it first (`SeatRow::held_first`, your own fact) and it is dated before the moment too; under one with no moment it never stands. A
rotation of the key is a further end (the binding must be in its past, or held first: `SeatRow::held_first(rotation)` is asked for it since 0.11.0). A revocation signed by another device ends nothing.
`Delegations` (default empty) carries a delegate withdrawal's facts; an unplaced delegation row makes the answer wait, never a quiet live.
**Where it differs from the owner reading**: `seat::live_owner` reads the NODE key by `key_end::revoked_at` before any binding, so a node whose key has any revocation owns
nothing; `contact` reads the node key by the act rule too (as ruled), so a binding a bounded revocation of the node key spares (in its past, dated before the moment, or
held first) stands here and not to `live_owner`. For the owner's statement key the two agree (`tests/contact_end.rs`).

## A family's lone admission of a member whose keys are lost (`window::lone_admission`, 0.13.0): what a store presents and supplies

CC 3.3.4 "A member whose keys are lost", CC 3.3.6.4, CC 4.5.13 (the policy row `family_lone_admit`); the rules page is `models/causal_kernel/FAMILY_LONE_ADMIT.md`.
One member of a family proposes a person whose seat's keys are all lost, the person accepts, and after the family's window a landing seats them as a member, unless
another member objected. The kernel builds the whole table and reads the whole window; **the caller supplies no table, no window name and no length**.

**Rows to present** (every one is a row you already present):

- the proposal: `SeatKind::Proposal` over the family (its `obj` a founding record whose `group_kind` is `family`), `to` the one person, `expires` and `asserted` stated, the
  roster head it read in `head`. `win_kind()` stays `None` on it: nothing about it changes for an adapter;
- the person's acceptance: `SeatKind::Accept`, `answers` the proposal;
- the held row (`window:held`): `win_kind() == Some(WinKind::Receipt)`, `of` the proposal, signed by the PROPOSER, from any live device of theirs. It names no head;
- the landing (`window:landed` or `window:refused`): `win_kind() == Some(WinKind::Landing)` and `landing()` (its `of` the proposal and `says` `landed` or
  `refused`), `receipt()` its signer's own held row, signed by the SAME KEY that signed that held row, naming every row it counted (answers, the acceptance);
- an objection (`objection:raised`): `win_kind() == Some(WinKind::Answer)`, `of` the proposal, `says` `raised`. A withdrawn objection still counts.

A held row or a landing by another member concludes nothing, and so does a landing signed by another key than its held row's, though both are the proposer's.

**What a store supplies**:

- `SeatRow::asserted()` on the held row and the landing: the window is read by their own instants, in `SeatLaw::ticks_per_second` units. `WindowRow::at()` is not read for
  this window. A missing instant never elapses;
- `SeatRow::lone_admit_window()` on the family's founding record and on each change of the record: `LoneWindow::Secs(n)` where the record states the policy member
  `lone_admit_window_secs` as a number, `LoneWindow::Unstated` where it is absent or is not a number. **The default is `LoneWindow::Unread`, and while it stands no lone
  admission ever lands**: an unset fact never gives a shorter window. The length is the member of the record version in force at the head the proposal names, never
  under 259 200 seconds (`LONE_ADMIT_FLOOR_SECS`); the landing must also come before the proposal's `expires_at`;
- `CutSpec::family_lone_stands`: a spec that wraps `SeatCut` forwards it, as it forwards `landing_stands`; its default is `false`, and a spec that does not answer it
  seats nobody by a lone admission;
- the acts table: where `SeatLaw::acts` is bound, the row (admit, member, family) must list `family_lone_admit` or there is no such window (`data/governance_policy_acts.tsv` lists it from
  this release; the Constitution's table from 44b18b82). With no acts bound the window is read.

**Reading it**: `window::lone_admission(&concluded, &law, &spec, &proposal_id, &waiting)` answers `Seats(landing)`, `Refused`, `Contested`, `Pending`,
`Nothing(reason)` or `Waits(row)`. `waiting` is what you cannot hold: each row offered and not held with the ids it lacks (what `Held::lacks` says); a waiting
row of that proposal answers `Waits` with the least id it lacks. A seated person is a member through `Seats` and the proposal's state is `ProposalState::Joined(landing)`.
The landing is a roster head: a counted row that names it counts the person, one naming the earlier head does not.

## The suites in force (`suites`, `Root::suites_in_force`, 0.8.0)

CC 2.6.1.13 "Suites in force" and "Adding and retiring", CC 3.2 T6 "Two successors of one bundle". The model is
`models/trust_root/root.py` (`suites_of`, `suites_schema_ok`, `suite_door`, `Root.suites_in_force`), its cases
`check_root_suites.py`, replayed by `tests/root_suites.rs`. The change is additive: a default method, a new module, a new
function.

**What persist presents.** `RootBundle::suites(&self) -> Option<&suites::Suites>`: the charter's `suites` member as three
sets, `signature` (COSE ids, `i64`), `key_exchange` (`wrap_algorithm` names, strings) and `digest` (COSE hash ids,
`i64`); `None` where the member is absent (the default). Present a kind missing from the member as an empty set, and refuse
any other member of it yourself: the crate sees three sets. Present the charter (`RootBundle::charter`) as before.
The default body returns `None`, so an existing implementer compiles unchanged.

**What the kernel answers.** `Root::suites_in_force(&reader, &Suites::default_set())` gives the suites in force for a
reader: one bundle in force, its member (the default set where it has none); several tips, a criss-cross included, the
suites EVERY tip names, an absent member read as the default set. It is never a wait and never one tip chosen. So a suite
one tip adds is not in force until a join names the tips; one a tip retires is out at once; where the tips share no suite
of a kind none of that kind is in force until a join. A contested join is read as `Root::heads` reads it, the tips held
before the joins. A reader with no bundle in force (`genesis_bundle_not_anchored`) has the default set in force (CC 2.1 and
CC 2.6.1.13: "Absent means the suites this document names"); the root's authority (holders, seats, grants) still fails
closed for that reader. Such a reader admits a -70100 signature at the door and refuses -70101 as `not_in_force`.

**Two refusals.** A bundle whose `suites` member leaves a kind with no suite is `genesis_bundle_schema` (checked before the
bundle's predecessors). A recovery that changes `suites` is `recovery_changes_other_seat`, as a recovery that changes
another seat is.

**What persist calls.** Before it uses any signature, any wrap or any digest, ask the door:
`suites::door(Kind::Signature | KeyExchange | Digest, Alg::Cose(id) | Alg::Wrap(name), &in_force, &implemented)`, where
`in_force` is `Root::suites_in_force` and `implemented` is the set of suites the build implements. It is `Ok(())`, or
`Err(SuiteRefused { kind, why })`, the refusal `suite_refused` with `why` `NotInForce` or `NotImplemented`;
`NotInForce` wins where both hold. It is never a wait. Call it for every signature, wrap and digest (the composite
signature rules, CC 2.6.1.7).

**The default set, as wire values** (`suites::DEFAULT_SIGNATURE`, `DEFAULT_KEY_EXCHANGE`, `DEFAULT_DIGEST`):

| Kind | Default | CC |
|---|---|---|
| signature | -70100, the composite ML-DSA-65 with Ed25519 (-70101, the hash-floor suite, is defined and not in the default set) | 2.6.1.7 |
| key_exchange | `x25519_mlkem768_aes256_gcm_hkdf_sha256`, `xwing_hpke_aes256_gcm_hkdf_sha256` (the classical v1 string is named only as refused) | 3.3.2, 2.6.1.11 |
| digest | -16, SHA-256 | 2.6.1.3 |

Until a bundle carries a `suites` member the default set is in force. Not in this release: the retirement rules.

## The route row in force for a node key (0.5.2)

`route::in_force(rows, key, key_state, pinned, past)` answers which of a node key's own `transport_destination`
bindings (CC 3.3.6.2) a node resolves the key to: the row whose destination it dials and whose transit pair and
hop key it seals to. The rule is the Constitution's maintainer's statement of 2026-11-29 (the module's doc quotes it),
with the Constitution's rulings of 2026-11-30 on Q1 to Q8 below. Its reference is `models/causal_kernel/route_row.py`,
checked by `check_route_row.py`. WIRE_MAP section 7.14 maps the wire.

**What the store presents** (per node key asked about):
- every held `identity:occurrence` of the key carrying `transport_destination`, whoever signed it, with
  `voices()` every key whose verified statement is on it (the attesting key and the occurrence key's own
  statement). The lane reads a binding only where the key's own statement is among them, and drops a row the key
  signs binding another key. Do not pre-filter in a way that hides a supersession or a withdrawal;
- every withdrawal naming one of them (`Kind::Withdraws`);
- every eviction of the key's occurrence (`identity:occurrence_revocation`) as the row it is, `Kind::Evicts` with
  `of()` its `occurrence_key_id` (0.5.6): `concludes()` the seat lane's answer that it concluded under the self
  roster's count, or `waits()` the row that answer waits on. The store derives no withdrawal from it; the crate
  reads which bindings it ends. The earlier presentation (a `Kind::Withdraws` of each binding, `concludes()` true)
  still gives the same answer;
- the rows between them that the `Past` oracle walks (any row, as `Kind::Other`; the oracle may also answer from the
  store's own index);
- `expired()` from the binding's `valid_until` against the store's present;
- `key_state` from the key lane at the store's present: `KeyState::Revoked` where the key's own revocation is held,
  else `KeyState::Lapsed` where no record of the key covers the present (`key_end::live` false), else
  `KeyState::Live`;
- `pinned` (caller duty, Q8): where the key holds a seat in the bundle in force (`root::Root::in_force`), the binding
  that bundle names under `refs.also.cites` for the seat (CC 2.6.1.11), **replaced by the newest
  `transport:canonical_rebind` that concluded over that bundle's holders**; `None` where the key holds no seat. The
  crate does not read the re-bind itself yet (on the 0.5.3 list).

**What it does with each answer:**
- `InForce(id)`: resolve the key to that row's destination; seal to its transit pair and hop key (after the
  in-row and cross-row separation checks of CC 3.3.6.2, which are the store's).
- `Pinned(id)`: as `InForce`, with the seat's binding in force, whatever later bindings the seat has signed. A seat's
  own rotation is not honoured until a counted re-bind lands (`serve_transit_pair_rotation_before_rebind`).
- `Contested(ids)`: no route is in force. Do not dial or seal to any of them on the strength of this answer; a
  later binding of the key that names them all settles it. The store's own node, if it is the key, signs one.
  Surfacing the contest to an operator is the store's choice.
- `None`: no authenticated route. An announce alone is advisory only (CC 3.3.6.2); fall back as CC 5.3.3.10 E1
  says (the pre-seal route fetch, then the pairing pin).
- `Undecided(id)`: hold the row and ask again when a row of that id is held (Re-asking, above). For a pinned seat
  it is the seat's cited row: the bundle waits on it too.

**The rulings** (the Constitution, 2026-11-30; none of these is open now):
- **Q1, what "a row names both" is. Ruled 2026-11-30, as built:** a binding of the key that has both contested rows in
  its past (names them, directly or through other rows), a supersession of one that names the other included. It
  replaces both.
- **Q2, a binding in the past of another, with no `supersedes`. Ruled 2026-11-30, as built:** replaced by the later
  one, by causal past, and no instant decides (CC 3.1.11: "a row replaces every row of the group that it has in its
  causal past, and no instant decides"). Reading only a supersession's target as replaced is a planted break
  (`past_unread`), not a reading.
- **Q3, who may withdraw. Ruled 2026-11-30, as built:** a voice of the binding (its signer, CC 2.4.1.1 rule 1; the
  node key, its subject, rule 2), or a row the caller says concludes (an eviction landed under the self roster,
  CC 3.3.6 "Revocation"; a delegate, rule 4). A row replaces another only as a binding of the key.
- **Q4, a binding signed by another occurrence of the same identity. Ruled 2026-11-30, sharpened:** a binding of node
  key K is read only where K's own statement is on it (CC 3.2: "a remote party cannot sign a binding onto an
  unclaimed node's `key_id`"; the occurrence's second voice is the occurrence key's own statement). One signed alone
  by another occurrence binds nothing for K; one that carries K's statement beside it is K's binding.
- **Q5, a binding withdrawn or past its end that superseded another. Ruled 2026-11-30, as built:** its target stays
  replaced (a withdrawal reaches forward only, CC 2.4.1.1): the answer is `None`, never the older row back.
- **Q6, a binding past its own `valid_until`. Ruled 2026-11-30, as built:** not in force and contests nothing
  (CC 3.3.6.2 (3)).
- **Q7, the node key ended. Ruled 2026-11-30, sharpened by how it ended:** ended by its own revocation, `None`, pinned
  or not (only a key's own revocation makes its end final, CC 2.4.1.1); ended only by its records' `valid_until`
  lapsing, `None`, except a pinned seat (the bundle names the row, so it does not lapse).
- **Q8, a counted `transport:canonical_rebind`. Ruled 2026-11-30, as built:** the caller's duty, stated above under
  `pinned`; the crate reading the re-bind itself is on the 0.5.3 list.

**An eviction ends the evicted occurrence's bindings (0.5.6).** The Constitution's ruling of 2026-11-30: "an eviction
is a `withdraws` against the `identity_occurrence` row" (CC 3.3.6, rc23 `part_3_the_namespace.md:1959`), and "a key
binds only through an occurrence not evicted. An occurrence is evicted only by an eviction that has concluded"
(CC 2.6.1.7, `part_2_the_grammar.md:1326`). Before 0.5.6 a store that presented the wire eviction as `Other` left an
evicted key's route in force (its `KeyState` stays `Live`: the key stays live as a bare key). The crate reads:
- a concluded eviction ends every binding of the key that does not have the eviction in its past;
- a binding **concurrent** with the eviction is ended: it is of the occurrence the eviction ends (CC 2.7.7, rc23
  `part_2_the_grammar.md:1904`: a removed key's row concurrent with the removal "is not in force from the removal's
  head on"; the self roster's model, `part_3_the_namespace.md:2173`: "a merge of a tip that evicted a key and one that
  did not: the key stays evicted"; the content and seat lanes cut a removed key's row not in the removal's past);
- an eviction whose conclusion **waits**: `Undecided` with the row it waits on, wherever it reaches a binding that
  nothing replaces; ask again when that row is held;
- the key's **own revocation** of its occurrence (an `identity:occurrence_revocation` it signs itself) needs no
  count and ends the bindings it reaches: it "retires its transport self-occurrence and evicts nothing"
  (CC 3.3.6.4, `part_3_the_namespace.md:2101`);
- an eviction of the key under any identity ends every binding of the key (the evicted key binds only through an
  occurrence, and it has none).

Ruled 2026-11-30 (the Constitution, on the two edges):
- **A pinned seat's binding stands against every eviction.** A serve seat is a node key with its own node identity,
  so no person's self-roster eviction reaches it. It moves only by a later bundle or a counted
  `transport:canonical_rebind` (the caller's `pinned`, Q8). It stops serving where its owner-binding is withdrawn
  (`serve_seat_owner_unannounced`), which is another answer than its route. Only the node key's own revocation ends a
  pinned binding (`KeyState::Revoked`, Q7).
- **A device occurrence re-added after its eviction binds again:** a binding with the eviction in its past is not
  reached by it.
- **The genesis pair, never again.** "The genesis key's eviction is an `identity_occurrence` revocation of the pair
  (fedID, fedID)", and "an evicted genesis key is not re-established by a later assertion of the pair, and the fedID
  string keeps naming the self" (CC 3.3.6.4, `part_3_the_namespace.md:2101`). The store marks an eviction whose
  `identity_key_id` equals its `occurrence_key_id` with `RouteRow::genesis_pair()`. Signed by another live roster key
  and concluded under the door, it ends every binding of the key under the evicted genesis identity, those with the
  eviction in their past included. **Caller duty: fill `RouteRow::identity()`** on each binding with its payload
  `identity_key_id`. A binding whose identity is the key, or that does not say (`None`, the default: fail closed), is
  the pair's and stays ended. A binding under another identity X (the same node key added as a device under X) is
  X's roster's to end (ruled 2026-11-30: the bar is of the pair (fedID, fedID)): the eviction reaches it by the
  ordinary rule, so a concluded add under X with the eviction in its past binds. **Limit:** a binding under X
  concurrent with the pair's eviction is ended. That is more than the text, never less (CC 3.3.6.4 has one roster's
  eviction end only the seats under its own identity); X restores the route by a later concluded add. Not over-cut: "the genesis key
  revoking that pair itself retires its transport self-occurrence and evicts nothing", so the key's own revocation of
  its pair ends the bindings it reaches and a later binding counts; and "a revocation of the pair that carries no
  roster-door vote does not evict", so one that has not concluded ends nothing.

## An agent's identity amendments (k057, 0.6.0)

`amendment::profile(rows, agent, seats)` answers which of an agent's `identity_amendment:v1` rows count, why each
other one does not, and the profile chain they derive (CC 3.1.5, CC 2.7.11, CC 4.3, at the Constitution's pin
13e13bf, with its rulings of 2026-12-01). Its reference is `models/causal_kernel/amendment.py`, checked by
`check_amendment.py`. WIRE_MAP section 7.16 maps the wire.

**What the store presents** (per agent):
- every held `identity_amendment:v1` row whose subject is the agent's identity key (`Kind::Amendment`), with its
  `amendment_digest`, `authorized_by` and `refs.prev`. A row missing `amendment_digest` or `authorized_by` is a schema
  fault the door refuses; presented anyway, the crate fails closed;
- every `deferral:response:{outcome}:v1` row they cite (`Kind::Response`), with `approved()`, its subject, its
  `amendment_digest` where it carries one, its `refs.head`, the request's domain (lowercased), and `unlicensed()`
  where the seat ROW the attester answers under names a licensing authority (a domain seat's, or the unscoped seat's
  where its row names one) and the store's licence reading (`trust_rows::read_licence`) finds no live licence from it
  at that head. The crate never reads it for the conferrer, who answers under no seat row;
- `seats`, the seat lane's reading at a response's head: `|h, k, d| seat::deferral_seat_at(&c, &law, &spec, h,
  agent, k, d).ok_or_else(|| h.clone())` over the store's concluded seat rows (the agent's owner-binding, presented
  as an offer of scope `owner` over the agent's key, as for `Seats::owner`; each `resolve_deferral` seat row as an
  offer of that scope, `seat::DEFERRAL_SCOPE`, over the agent's key, conferred under the owner seat, and a domain
  seat's as `resolve_deferral:{domain}`, as the wire states them; their acceptances, sub-delegations and withdrawals).
  `Seats::deferral_seat` is the same reading over a `Seats` the store already built at that head. No second seat
  walk: the reading is the live seats' (`Seats::recs`), the one owner reading and the agent recognition the seat lane
  already has.

**What it does with each answer:**
- `Profile::state` `Anchored`: the profile is the chain, `Profile::chain`, base first. **The store hashes**: the
  expected digest is SHA-256 over the deterministic encoding of `["CEG-profile/2", d0, ..., dn]`
  (`amendment::PROFILE_TAG`, `Profile::digests` in order). The crate does no cryptography and no encoding. The agent
  loads a profile only where the digest of what it loads equals it (`profile_digest_mismatch` otherwise, the store's
  check), and the base link's digest is its shipped template's manifest digest (the store's check at load).
- `Contested`: the chain stops before the fork, and the links at the fork carry `profile_contested`; load the chain
  before them. With two base links the chain is empty: the agent runs its shipped template alone, not an empty
  chain's digest, and the state is not `profile_unanchored` (ruled 2026-12-01).
- `Unanchored`: no amendment counts; the shipped template alone runs (`profile_unanchored`).
- `Undecided(id)`: hold the row and ask again (Re-asking, above). It is the row a waiting amendment waits on (its
  cited response, or the head that response names) where that amendment could join the chain or fork it.
- Per row, `Answer::Refused(why)` is a reason on the held row (`Why::as_str` is the text's token), never a refusal of
  it: the row stays held, and the register shows it. `Answer::Waits(id)` also covers an authorised link whose
  predecessor is not held. `Answer::Detached` is an authorised link whose predecessor is held and not counted, or one
  beyond a fork: not counted, with no reason.
- The response's own admission (`deferral_response_unseated`, `deferral_response_unlicensed`) is a reason on the
  response's own row, the store's to record; this function answers for the amendments only. Two rows, two reasons.

**The Constitution's rulings of 2026-12-01** on the fourteen points this lane raised:
- **The order of checks follows the text, and the first that fails gives the reason:** (1) the cited response held,
  else the amendment waits on it; (2) it is an approved response about this agent; (3) its attester's seat at
  `refs.head`; (4) the digest. So `identity_amendment_unauthorized` comes before `amendment_digest_mismatch`, and a
  head not held is waited on before any digest is compared.
- **At the head, no instant:** the seat is read at `refs.head`; a response naming none is unseated.
- **On the amendment, an unseated or unlicensed response is `identity_amendment_unauthorized`.** The response keeps
  its own `deferral_response_unseated` or `deferral_response_unlicensed`.
- **"Either failure":** a rejection, or a response about another party, is `identity_amendment_unauthorized`; so is a
  citation of a held row that is no approved response about this agent. One naming a row not held waits.
- **The response's subject** is the agent's identity key.
- **"The person holding its unscoped seat"** is a person (no agent registration, no agent seat) seated in the
  unscoped seat by an offer the conferrer itself signed under its owner seat; a person reached by a further link is
  `Handed`, as an agent is; a seat the agent's own key placed seats nobody. **"The conferrer"** is the agent's owner at
  the head; with none there, or two, nobody is. As built.
- **The scope word is `resolve_deferral`**, and `resolve_deferral:{domain}` for a domain seat (CC 4.3, CC 3.4.7), in
  the crate's law (it was `wa`). A fresh mesh: the store does not translate.
- **A licence is read only where a seat row names a licensing authority;** the conferrer answers under no seat row and
  is never unlicensed.
- **Two base links:** `profile_contested`, and the agent runs its shipped template alone.
- **A link off the chain** has no token: one whose predecessor is not held waits on it; one whose predecessor is held
  and not counted is not counted, with no reason.
- **A response with no digest** gives `amendment_digest_mismatch`. An amendment missing its digest or `authorized_by`
  is a schema fault at the door; the crate fails closed.
- **The amendment's own signer** (the agent's occurrence key) is the door's reserved-family rule, not read here.

## What 0.6.0 asks of persist and Edge

Each item names the call and what to present. Readings are marked TEXT, AS SHIPPED, ERIC'S RULING, DERIVED or
FAIL-CLOSED as in the CHANGELOG's 0.6.0 section. A fresh mesh: nothing translates an older shape.

### The owner of a node, and what an owner conferred

**Caller duty when an owner binding's voice arrives.** A host that remembers it declined to pull a row for a node (a have-set, an offer loop) asks again for that node when a voice of the node's owner binding is stored; a host that stores no such answer and recomputes each read meets this by construction. This covers the stored answers that read the node's owner (an acceptance's other-binding answer, a manifest answer standing on it) and the node's routes. A row discarded as not for the node's audience comes again when a peer offers it again. The kernel holds no such answer itself, and a binding the node has not cosigned is held, in force for nobody, and starts no wait.

- **`seat::live_binding(c, law, spec, node) -> Option<(K, BTreeSet<I>)>`** (and `live_binding_at(.., t)`, where the
  row type is `Dated`). Replaces the store's min-row-id pick. Several live rows of one owner (room scope, federation)
  are one owner: name EVERY returned row in a trace's `refs.head`. Distinct owners give `None`; there is no `Several`
  to handle. `live_owner` is the owner alone, with the revocation check.
- **`seat::owner_confers(c, law, spec, node, caller, scope, t) -> Option<Conferral { owner, offers }>`** for the
  secrets server's "the node's owner conferred this scope on this caller". A held scope covers a longer wanted one at
  a `:` boundary (`secrets` covers `secrets:reader`, not the reverse). `offers` is a set of rows. An owner's delegation
  to its own key confers nothing (AS SHIPPED). Pass `t` to read at a row's instant.
- **Which rows carry `user_registration()`** (the owner reading gives an owner only where it is a person, CC 3.2
  "Who may be an owner"; the binding itself concludes regardless). Present `true` on the person's genesis `key:record` as the self-roster FOUNDING (Offer,
  `Conf::Own`, scope `self`, over its own row, `to` the key; there is no `registered` offer for that key), and on a
  later `registered` `key:record` typed `user`. Both must be signed by the owner key itself. The crate reads either.
- **`audience::Joins::at_head`** is `|room, id| seat::members_at_row(&c, &law, &spec, id, room)`: members, agents and,
  in an infrastructure community only, nodes. A `Wait` names the row to fetch.
- **Key records**: `key_end::record_in_force(c, id, now)` replaces "kept" as the test of a record's life;
  `revocation_in_force(c, id)` for a revocation (it never lapses); `greatest_end(c, k)` for a key's latest end (`None`
  for no record or an open one). WHAT_OWN_KEY_END (persist `src/ask/seats.rs`) reads `seat::live_holders`.

### Who may withdraw a row (`withdraws`)

- Call `withdraws::admits(w, target, past, &Parties) -> Result<Admitted, Refusal>`. `content::Named` is gone: build
  `withdraws::Parties` and pass it to `content::answers_named` and `changed_named`.
- What the store reads for `Parties`, each over the withdrawal's past: `same_author(target_signer, signer)` (set it to
  key equality; the seat's member decides rule 1 in `answers_named`; for a withdrawal row you read with `withdraws::admits`
  yourself, answer it from `seat::withdrawal_by_author(&c, &law, &spec, &withdrawal_id)` (0.7.11) and compare no keys:
  it reads a device as its person, a removed key by its removal, and a key two lists hold as CC 2.4.1.1 rule 1 does); `same_person`, `not_affiliation`; `proxy_live(hash,
  signer)` and `delegate_live(from, signer)` (the live `delegates_to` row whose scope includes `consent_revocation`);
  `competing(hash)` (two `identity:canonical_binding` rows for the hash by different keys); `kept(target_id)` (the kept
  list of CC 2.4.1.1); `owner_at_head(head, agent) -> Option<(owner, BTreeSet<binding rows>)>`, `seat::live_binding_at` read at the
  withdrawal's `refs.head` over that head's concluded past (the owner and EVERY live row of it; `None` for none or two
  owners; pass it as it is, pick no row); `owner_recovery(from, signer)` for the owner-binding recovery path
  (scope `owner_binding_recovery` plus a concluded `wa_adjudication_ref`; nothing is admitted until you present it). A
  caller with no proxies or delegates passes `|_, _| None` and `|_| false`. `Parties::inert` runs a call that reads
  nothing. `WithdrawRow::cosigned()` on a target and `quorum()` on a withdrawal feed rule 0 (the caller reads the
  quorum; fail closed).
- The answer: `Admitted { target, rule }`; rule 0 to 4, or `withdraws::OWNER` (5, Eric's ruling Q2: an owner withdraws
  its agent's rows, traces included, as persist v51 shipped; the binding must be in the TARGET's causal past, which is
  `Past::in_past(binding, target)`, never an instant). `Refusal::Wait(row)` names a delegation or binding row not yet
  in the past. A retraction's `content::Judged::admitted` is that rule; a caller building a `Judged` literal adds the
  field.
- **Canonical bindings admit nothing.** Persist's v51 shipped path that admitted by an `identity:canonical_binding`
  is not a rule here (CC 3.3.14, CC 2.3.2.2); the binding only suspends rule 3 by `competing`.
- **A moderator never emits `withdraws` for a member's content**: call `withdraws::taken_down(&concluded, &law, &spec,
  &content_id, own)`, and cut the row's bytes where it is not empty (a takedown is a tombstone). A `withdraws` is
  different: its signer MAY keep its row and the `withdraws` at `cohort_scope` `self`, a named party that held it may
  too. A host's byte cut on a withdrawal MUST NOT reach that self-kept copy; it cuts the audience copies only. A
  deletion duty (a committed deletion window, a decay protocol, a legal duty) does reach it.
- **Consent**: set `ConsentRow::for_key` on a grant naming one machine (an owner's grant MUST name the node it moves;
  0.6.9). The steward arm is `Reading::person` of the node key alone (0.6.9: no delegator), read only where `at` names
  a row. `consent::send_grants` lists every grant that moves a row;
  `may_send` names the first of the node's own grants, else the least id of the stewards' grants.

### What a node does with a row for a party (Edge and persist: `copy`)

**Caller duty when an owner binding's voice arrives.** A host that remembers it declined to pull a row for a node (a have-set, an offer loop) asks again for that node when a voice of the node's owner binding is stored; a host that stores no such answer and recomputes each read meets this by construction. This covers the stored answers that read the node's owner (an acceptance's other-binding answer, a manifest answer standing on it) and the node's routes. A row discarded as not for the node's audience comes again when a peer offers it again. The kernel holds no such answer itself, and a binding the node has not cosigned is held, in force for nobody, and starts no wait.

- Call `copy::route(row, party, link, readings) -> (Route, Reads)` with `Party::Me` or `Party::Peer(k)`. Handle
  `Hold(Keep::Bound | Keep::Evictable)`, `Offer`, `Serve`, `Park(Wait)`, `Discard(Reason)`. `Discard(Withdrawn)` and
  `TakenDown` carry every notice in force, none picked. `Route` is `#[non_exhaustive]`: keep a wildcard arm.
- **Edge's `LinkFacts`, per link and request.** Wire and key facts are Edge's inputs; the crate derives none:
  - `attributed: Option<K>`: the node key the peer proved in the handshake on this link (`None` on a stranger link). A
    link attributed to another key than the peer asked about is a stranger link for that peer.
  - `key_matches_row: bool`: the peer's presented transit key equals the one its route row names (`check_pinned`).
    False makes the link a stranger link whatever it says it is.
  - `announced: bool`: carried for the relay tier; `route` does not read it in 0.6.
  - `shaping: planes::LinkShaping` (`None | Offering | ShapedOnly`; `ShapedOnly` when either end is shaped-only). The
    plane rule is `planes::plane` for `Want::Row` and `planes::plane_bytes` for `Want::Bytes` of a file; its `Err` comes back as
    `Reason::Refused(planes::Refusal)`.
  - `wants: Want` (`Row | Bytes`) and `whole_size: u64`. `Bytes` of a `file:{version}` row is `Serve`, of any other row
    `Offer`. `whole_size` is, for `Want::Row`, the row's encoded length (the row of a large file is small and rides a shaped link);
    for `Want::Bytes`, the file's declared whole size (`size`), not a chunk's.
  - Not inputs in 0.6, deliberately: liveness counts and device state. They belong to the relay tier.
- **Build `copy::Readings` once** over the held concluded set, as closures: `roster` is `seat::live_holders(c, law,
  spec, "member", &room)`; `joins.at_head` is `seat::members_at_row`; `person` is the one `audience::PersonsOf`;
  `owner_of` is `seat::live_owner`; `withdrawn` is `copy::withdrawn_by` (it returns the row to wait on where a
  delegation row is not placed); `taken_down` is `withdraws::taken_down`; `lapsed` is "not in `key_end::retained(c,
  now)`"; `lacks` is `Held::lacks` (or the `Wait` of `members_at_row`); `trusted` and `named_by_trusted` are the trust
  walk; `required` is the consent-free set of CC 5.4.6 and the rows of the cohorts the node belongs to;
  `stranger_public` marks the stranger-set rows the crate cannot name by family (unowned nodes' routes, a sender's
  allegiance rows, the sealed asks and answers by which a consent is reached; `copy::STRANGER_CARRIES` names the rest);
  `sending` is `consent::may_send` over the node's principals for a replication-class row (`Granted(grant row)` or
  `NotGranted`), `NotReplicated` for any other row. Which families are replication-class is Edge's class list.
- **`copy::between(ties, a, b) -> (Standing, Reads)`** for a direct link, a call's media link and `may_show_address`.
  `Ties`: `grant_to` is `consent::may_send` with class `chat:`; `rooms_of`, `members` (`seat::live_holders`),
  `person`, `owner_of`, `seat_of` (a serve seat's binding row from the bundle in force). `Standing::Stranger` is false
  for `SharedRoom`, `Seat` and `Contact`. A consented contact needs a grant covering `chat:` from EACH side (AS
  SHIPPED); one side's grant is a request. Take `Seat` for carriage and a guard of last resort only (D1): do not open a
  call's media link or show an address on it alone.
- **`Reads` in place of "re-ask on any Identity- or Membership-class row"** (K2). `route`, `between` and
  `owner_confers_reads` return `(answer, Reads)`. Register the reads with `Held::register`, keep the `AnswerId` beside
  the cached answer, and re-ask only the answers `Admitted::wake` names (or `Held::wakes_for(row)` before keeping a
  row). A row wakes an answer when it is, or names, an id the answer read, or carries a key it read
  (`HeldSpec::keys` MUST list the keys a row carries: a binding row, node and owner; a grant, principal and peer).
  Two limits: a lapse moves with the clock, so re-ask `Discard(Lapsed)` and the rows near a lapse on the retention
  tick; and a room's roster is woken by the rows that name the room, which seat rows do.

### The plane table (Edge)

`planes::plane(family, whole_size, LinkShaping) -> Result<Plane, Refusal>` is for a ROW (`whole_size` its encoded length,
a file row's included: with its inline bytes when the file is at most 16 KiB, without when larger);
`planes::plane_bytes(size, LinkShaping) -> Result<Plane, Refusal>` is for the FETCH of a file's bytes (`size` the file's
declared whole size, its `size` member, never an encoded length). The row of a large file rides a shaped link as any row
(CC 3.1.3.4, v1.0-rc23-pre10); only the fetch of its bytes is refused. Supply `LinkShaping` per link. `None`:
`Plane::Single`. `Offering`: `Bulk` for `bulk_family` families (`chat:*`, `file:{version}`, `stream:head`,
`delivery_ack:{stream_id}`) or a row over 64 KiB, else `Row`; `plane_bytes` of an offering pair is `Bulk`. `ShapedOnly`: every row
`Row`, a `stream:head` row and a file row included, except `Refusal::ShapedFrameLimit` (a row over the link's own `frame_limit`: Edge's limit, not the text's;
`LinkShaping::ShapedOnly { frame_limit }`, and Edge passes `65_600` for today's answer, `u64::MAX` for none;
`SHAPED_ROW_MAX_BYTES` is removed); `plane_bytes` there is `Refusal::TooLarge` (the text's) over 16 KiB by the declared size,
`Row` at or under it. "No call, no stream" on a shaped-only link is live
media, which Edge refuses before asking. Persist reads `BULK_FAMILIES` and `bulk_family` and deletes its own copy
(`FEED_CLASSES` stays its serving order); Edge retires `mesh::wire::shaper::plane_of`.

### The blind rule (persist: `blind`)

`blind::admits(&row) -> Answer` (`Admitted` or `Refused(Refusal)`), called from your `HeldSpec::well_formed`: a refused row is `held::Refused::NotWellFormed` and changes nothing. Implement `BlindRow` on the row as the door reads it: `family()` is its family name, and `carries(member)` says how the row carries that member, `Carried::Absent`, `Carried::Blind` (minted as a disclosure, its digest standing in `redacted_claim_keys`) or `Carried::Clear`. The crate reads no payload; the door and the store state it. A row is refused (`blind_member_sealed`, CC 2.6.1.10) when a member its family blinds is `Clear`; `Absent` and `Blind` admit. A family no pattern matches is `FamilyUnknown`. The table is `audience::BLIND` (`blind::blinds(family)` is the cell that decides a name); a gap cell (`Blind::Undecided`) is read as `body.note` until the Constitution fills it. The other side of the rule: no fold, verdict or admission of yours reads a member that can be blinded.

### No blob without a receipt (Edge and persist: `blob`, 0.6.6)

`blob::may_offer(files, custody, peer, sender_holding, digest, &link, bytes_held, &readings)` and `blob::may_receive(files, custody, from_holding, digest, &link, &readings)` answer `Verdict::{Go, Wait(Pending), Refuse(Refusal)}`; `word()` gives the token. **Edge** calls `may_offer` before a Have or serve of a blob frame, and `may_receive` before it asks for a pull and again when the bytes arrive. It supplies the `LinkFacts` (proven peer key, shaping, the file's declared `whole_size`, its `size` member, on both gates), the digest and `bytes_held`. A file of at most 16,384 bytes has no blob (its bytes ride in its row): both answer `bytes_in_row` first. That holds where no row names the digest or a row naming it carries its bytes: override `FileRow::carries_bytes()` (default `true`, a `file:v1` row) to answer `false` for a row that cites its blob by digest, such as a file-tree manifest's (CC 3.1.2.1); a small blob named only by such rows is a blob and goes on to the later gates (CC 5.3.2, CC 3.1.3.4). A `Wait` is re-asked when its row lands, or after the node signs its own `here`; it is never counted as a refusal. **Edge builds and signs no row.** After the bytes verify against the digest (the full-SHA check, CC 5.3.2.11, Edge's), the receiver's own `here` report, which lets it offer in turn, is produced by persist (or the host through persist). **Persist** implements `FileRow` (an `AudienceRow` that names its `digest()`) on its file rows and `CustodyRow` on its decoded `custody:ack:v1` rows (`here()` false is `none`; `holder()` is the signing key; `scope()` and `room()` are the report's; `instant()` is the signer's; `withdrawn()` is your reading of a withdrawal of the report, e.g. `withdraws::admits`; `Id`, `Key` and `Digest` are the file rows' types). It passes every file row it holds (those naming the digest are read), every custody row, the `Readings`, and the holding keys: the device's own key at a clear scope, the room key the node keeps for a private room (never its node key there). A receipt is HELD, not live (the owner's ruling, 2026-12-01): `blob::held_here` counts a `here` unless it is withdrawn or a `none` by the same holder at the same scope and room is at or after it; the 72-hour freshness is a display reading, not a gate. No clock is passed.

### A seat's pinned binding, the re-bind and revocations (persist)

- **`route::in_force(rows, key, key_state, Some(pin.as_ref()), &past)`**, with `pinned: Option<Pin<&Id>>`. A caller
  that passed `Some(&id)` passes `Some(Pin::Cited(&id))`. Present each `transport:canonical_rebind` of the seat as a
  `RouteRow` with `kind() == Kind::Rebind` and `of()` the seat key (held is all that is read).
- **`Root::pinned(rd, seat_node_key, cited_binding_id, &[(rebind_id, refs.head, signers)], &renames, &past) ->
  Result<Pin<Id>, Wait<Id>>`**. Note the order: `renames` before `past`. **`renames(bundle_id)` is persist's reading,
  not Edge's and not the crate's: byte equality of decoded public key fields**, the bundle's `transit_xwing_pubkey` and
  `onion_hop_xwing_pubkey` for the seat against those of the route row in force, presented as `RouteRow::genesis_pair()`
  is. `Root::rebind_counts(&head, &signers, &rd)` reasons: `genesis_bundle_not_anchored`, `rebind_bundle_void`,
  `rebind_bundle_not_in_line`, `rebind_count_short`. Q18 and Q19 are DERIVED readings, Eric's to overturn.
- **P11, the `Reader` with an anchor.** With several bundles and no `ReaderAcks`, `Root::heads` returns the reader's
  anchor, so persist builds `Reader { anchor, thumbs, acks: vec![], after: None }` from its trust edge and never
  passes no Reader.
- **Revocations.** Stop feeding `Revocation.bound` from `refs.trusted_through`: the bound is `revoked_after` alone,
  the newest lineage bundle whose payload `iat` is not after it, `None` for revoke-all. Present every revocation of a
  key; the crate reads the minimum, and never unmakes the first bundle. Where the choice is ambiguous across two lines,
  present no bound for that key.
- **`RootBundle::rotates(&self) -> &[(Key, Key)]`**: present one pair per holder the bundle rotates (default empty).
  Persist and Verify present a set.

### The P8 eviction presentation (persist)

Present each `identity:occurrence_revocation` as a `RouteRow` of `Kind::Evicts`: `of()` the occurrence key it evicts;
`concludes()` the seat lane's conclusion of that row, which includes a concluded `landed` landing (a lone-path
window's landing); `waits()` the row that conclusion waits on, if any; `genesis_pair()` true where its
`identity_key_id` equals its `occurrence_key_id`; and `identity()` on each binding, its `identity_key_id` (the final
reach applies to a binding whose identity is the key or is not stated: the store MUST fill it). Derive no
`Kind::Withdraws` from an eviction.

### A person and their devices (0.7.4)

The rules: `models/causal_kernel/PERSONS_AND_DEVICES.md`. The trait methods to present and the new functions: the two lists under
`[0.7.4]` in `CHANGELOG.md`. The order of a reading, where the store holds key rows and device links:

1. The key lane alone, as before.
2. `c0`: the rows concluded with no key view and no links.
3. `seat::self_roster_ends(&c0, ..)`: the ends of device keys.
4. `c1`: concluded again with `CutSpec::links` = `Links::of(&c0)` and no key view; `key_end::final_by_ack` is read over `c1`.
5. The key reading (`key_end`) from the key lane, those ends and those final counts.
6. `c2`: concluded with the key view and NO links.
7. `c3`: concluded with the key view and `Links::of(&c2)`. Every answer is asked of `c3`.

**The middle pass of 0.17.0 is gone: take it out.** No reading asks for a pass between the pass with no links and the pass that reads them. A
key's kind is asked of the row that gives the key its place (`KEY_KIND.md` 4), which every pass reads alike. `seat::needs_middle_pass` and
`seat::Links::ends_only`, which 0.18.0 kept so that a host that wired the pass still compiled, are gone in 0.19.0.

- **A name that a host adds to a row** (a row it presents as named though the signed bytes do not name it): never a row that came later
  than the row itself. A later record of an owner's key put among the names of an earlier binding makes a removal that holds the binding
  good seem to reach the record.

- **Whether a device is a person's** is `seat::person_keys`, never whether one row that names it concluded or was delivered.
- **Before anything that can't be undone** ask `seat::act_in_force` or `seat::author_person_at`: concluded is not in force.
- **Writing a change of a list**: `seat::next_change_names` gives the heads and the cited rows; name all of them. Give it the key
  that writes the row (`own`), above all for a removal.
- **The window tables of a list**: `window::spec_from_policy` needs the `seat` the list counts (`self` over a person's list, `key` over a
  voice's) for `self_roster_evict` and `self_roster_add`, and refuses a row that says `self+key` without one. Keep that error: with no
  table for its window an opener concludes nothing, so no one-day change ever lands.
- **The instants of a one-day change**: a landing or waiting row that states none has not waited, so the landing stands by its count
  alone. `WindowRow::spans_window` left at `None` is read as a day that passed wherever the count was not met before the landing.
- **One key on the list for each device.** The list counts keys. Where a person's first key is on a device, it is that device's key.
- **Objecting to a one-day removal**: the answer names the first request, the one that landed, and does not have the landing in its
  past. A one-day removal stays open to that objection: an app does not call it final.
- **Sending**: `seat::device_list_owed` for a contact, `audience::audiences_owing` for a removal, its window and its answers. Present
  every row of the person with its instant.

### A device added back with its key (0.7.16; CC 3.3.6.4)

"It SHOULD come with a new key, and the old key stays ended. Where it keeps its key, each row it signs after MUST have its new
occurrence in its past, by naming under `voice` a head of the roster that seats it again." The rules: `D9` in
`models/causal_kernel/PERSONS_AND_DEVICES.md`.

- **`seat::key_evicted_at(&c, &law, &spec, &row_id, &key) -> bool`** replaces `seat::key_evicted` wherever a row of the key is asked
  about: the vouch (`src/ask/authority.rs:289`) or the KeyPackage (`src/ask/mls.rs:1123`) by its row id. It is true where some landed
  eviction of the key that `c` holds is not behind a standing return in that row's own past. Pass the row id the store holds; the
  row's past is read from `c`, so `c` must hold the row and the rows it names.
- **`seat::key_evicted` keeps its meaning** (a landed eviction of the key is held, whatever follows it). It is the right call only
  where no row is asked about.
- **`mls::key_package_served`, `mls::members_at` and `mls::members_for_commit`** already read the per-row answer: a device added back
  with its key is a leaf and its KeyPackage is served only for rows whose past names the return. A row without the return in its
  past speaks for nobody and is never a leaf. A device with a new key needs none of this.
- **Writing a row of a returned key**: name under `voice` a head of the roster that seats the key again (as `seat::next_change_names`
  gives it), so the return is in the row's past. `seat::person_keys` lists the key again from the return.

### Rosters, rivals and officers (P12)

- **P12(c)**: window rows are in the seat set. Present the `landed` landing and the rows of an open window with the
  seat rows, so a window's conclusion reaches `concludes()` above.
- **P12(a)**: rivals. Present every rival row; the crate picks none by id.
- **P12(b)**: `seat::OFFICER` is the affiliation community's officer scope; present it by that constant, not a string
  of your own.

### Private rooms (room keys)

A room key maps to its VOICE, never to a person (CC 3.1.3.2: the binding of a voice to a person "is never a row, and
nobody signs it"). Present, for the audience's room keys: each room key's own `key:record` (its founding row if first,
else the `registered` Offer once its add concluded), its seat in the voice's roster (scope `key`), and the in-room
owner-bindings of node room keys, all in the concluded set. `PersonsOf.voice` of a room key is then its voice and
`PersonsOf.keys` of the voice its live room keys. Read nothing from the record's `author` (it is the voice: persist's
`author` stand-in goes), and do not ask the kernel for the person behind a voice. **A device receives only through its
own room key or an in-room owner-binding**: `audience::receives` answers no for a person's device node key that no row
of the room names. Call `receives(audience, node, person, owner)` with `owner` = `seat::live_owner(c, law, spec,
node)`; do not compose `owner_self`, `person_keys` and `nodes_of` by hand, and do not pass `Seats::owner`.

### Vectors (Verify)

The persons vectors are re-timed: Verify re-vendors `persons.json` (its `kernel_persons_*.json`) and re-mints every
persons case (new `asserted_at`, `expires_at`, `founded_at` and `joined_at`), adding `persons.keys_device_revoked_all`.
The answers of the existing 17 cases do not move. A `key:revocation` with no `revoked_after` is revoke-all on the wire;
a by-past one states `revoked_after` equal to its own `asserted_at`.

### Lane C: admission, the owner a person, a resignation, one counted body

This replaces the 0.5.x resignation text above and WIRE_MAP G9's presentation.

**Admission (CC 3.1.3.2 (1) to (5)).**
- Present `membership:proposal:v1` as `SeatKind::Proposal`, not `Other`: `to()` = `subject_key_ids` (exactly one),
  `obj()` the group, `head()` the roster head it names (also among `names()`), `role()`, `expires()` its `expires_at`
  and `asserted()` its `asserted_at`, in one unit. `answers()` on an acceptance and a decline = `refs.answers`.
  Present `membership:decline:v1` as `SeatKind::Decline` with `answers()` (persist: a membership decline is never a
  withdrawal; G8's withdrawal presentation is retired). A
  widening names the acceptance among its `names()` (`refs.also.cites`) and states `asserted()`.
- A private room's acceptance is signed under the room key the joiner joins with (Q10, ruled).
- Ask `seat::widening_enabled(&concluded, &law, &spec, &acceptance_id, &signer)` at the door before a widening is
  signed; `Err(r)` has `r.token()`. `membership_acceptance_unresolved` and `membership_proposal_unresolved` retry (the
  row is not held or not admitted); the rest are terminal. There is no token for "joins by vouch only", and no new
  token. A spent acceptance answers `membership_acceptance_unresolved`. The widening's own instant against the
  proposal's `expires_at` is read by the seat rule, not the door.
- **Invitations expire** (CC 3.1.3.2 "Decline, withdrawal, expiry": "`expires_at` is REQUIRED on a proposal, after its
  `asserted_at` and at most 30 days later"). A proposal that states no `expires_at`, no `asserted_at`, an end not after
  the instant, or an end more than 30 days after it is not a proposal anyone can accept: `widening_enabled` answers
  `Err(Refusal::ProposalExpiryInvalid)` (token `membership_proposal_expiry_invalid`: the text names none; terminal),
  `admission_stands` seats nobody through it, and `proposal_state` answers `ProposalState::Invalid` (terminal: before any
  reply, withdrawal, widening or the clock). Exactly 30 days is valid ("at most"). The 30 days is
  `seat::PROPOSAL_MAX_DAYS`, measured in the unit of your instants: `SeatLaw::ticks_per_second` (unsaid, 0, reads as 1000,
  the wire's millisecond `asserted_at`; `seat_law_text` states 1000). Present `asserted()` on a proposal: a fact not given
  is read as missing, never as a permissive one.
- The proposal's emitter is read active at the head the proposal names (no instant; Q11, FAIL-CLOSED until ruled), a
  device key counting for its person.
- Two concurrent widenings spending one acceptance are contested and seat neither key. Ask `Seats::contested()` to
  tell a contested widening from an absent one; a counted change of the same group that has both in its own past (and
  is neither void nor contested) decides.
- Rows the store used to conclude as an offer awaiting consent (a widening with no admitted acceptance) now conclude
  nothing. Present the proposal and the acceptance first.

**The owner is a person (CC 3.2).**
- `SeatRow::user_registration()`: true on a `registered` offer whose `identity_type` contains `user`, SIGNED BY THE
  OWNER KEY ITSELF. Present `accord_holder` beside `user` as `user` (it qualifies); `accord_holder` alone is false.
- An owner binding concludes on its two statements and names nothing (on the wire it carries no refs). ONE gate,
  `seat::owner_qualifies_in`, inside the owner reading qualifies the owner over the concluded set that reading holds:
  the owner has such a registration anywhere in that set, is not steward-bound (only an admitted withdrawal frees a
  steward-bound key), or is a ROOM KEY with a live `key` seat in a voice roster that is no agent's voice: present the
  room key's `key:record` and its voice roster seat in the concluded set. An agent as owner, an ended room key and a key
  in no voice roster give NO OWNER (the binding still concludes); so a node bound to an agent has no owner and
  receives nothing through it. The agent duty seat's owner passes through the same gate. A reading at a head or an
  instant (rule 5, `live_binding_at`) qualifies over that head's concluded past and fails closed where it lacks the
  registration.
- (persist) The person's self-roster founding must itself be concluded in the set the owner reading holds. An abstract
  `Concluded` built without the key lane's facts may leave it unconcluded, and then there is no owner.
- **Owner readings take a key lane.** `live_owner`, `live_binding`, `live_binding_at`, `live_holders`, `nodes_of`,
  `members_at_row` and `owner_confers` need `R: KeyEndRow` (the `_at` forms and `owner_confers` also `Dated<Instant =
  <R as KeyEndRow>::T>`), and read revocations through the ONE reading `key_end::revoked_at` (a key-lane revocation
  takes effect at its `revoked_after`; a seat-lane unseat of `registered` states no bound). `Seats::owner` is the raw
  reading: do not pass it as the owner.
- `Parties::owner_at_head` returns `(owner, BTreeSet<rows>)`.

**A resignation (P12(d)).** `SeatRow::resigns()`: true on a `membership:resignation:v1` presented as a `Withdraw` with
no `target()` and no scope; give it `obj()` (the group) and `head()` (the roster head it names, also in `names()`).
Write no target. (persist) A resignation carries `obj()` = the group and no scope. The crate ends every `member` or `agent` seat of the signer over `obj()` standing at those heads, and
nothing where none stands. This retires G9's per-acceptance presentation.

**One counted body.** `seat::counted_body(p, law, spec, row)` replaces persist's `counted_word` (and `WHAT_AFFILIATION`:
an affiliation's counted body is `seat::OFFICER`): call it where the store compared a row's counted word.

**Rivals (P12(a)).** The crate answers rivals, never a pick: two concurrent first key records of one genesis key are two
founding rows under one declared id, and a reference by the id alone answers `seat::group_of` = `Err(Rivals([both
ids]))`. A store reads nothing through the reference while it is `Rivals`; a reference naming a row of one chain
(`group_at`) resolves on that chain.

**Rosters, placement and parking (review fixes).**
- `Joins::at_head`: `&|room, id| members_at_row(&c, &law, &spec, id, room)`: it returns `Result<_, Wait<I>>`, so the
  `Err(Wait(x))` is no longer the caller's to swallow. Handle `Placed::Wait(w)` from `place` and `audiences` as every
  other `Wait`: hold the row, re-ask when `w.0` arrives. `copy::route` parks (`Route::Park`) where a head is missing.
- The roster closure of `Readings::roster` and of `place` is the ONE roster reading `seat::live_roster(c, law, spec,
  room)` (`Seats::roster` less the self-revoked keys), not `live_holders(.., "member", room)` (members only).
- `Readings::takedown_settled`: answer `Ok(true)` once the past holds what the text lets reach the takedown (the
  reviewers' reconsiderations, the members' lifts, the signer's standing), `Ok(false)` while it cannot tell,
  `Err(Wait(x))` where a row it needs is not held. Cut bytes only on `Reason::TakenDown`, never on a `Park` naming a
  takedown row. Re-ask `Lapsed` answers on the retention tick.
- `LinkShaping::ShapedOnly { frame_limit }`: Edge supplies its own transport limit (`65_600` for today's answer;
  `u64::MAX` states none).
- `withdraws::WithdrawRow::agent()` is filled by the caller from `seat::agent_keys_of` / `seat::agent_keys`.
- `Live` has a field `roots` (a set); a struct literal outside the crate adds it. A seat under an authored conferral
  stands while any one of its signer's standings does.
- A `Root::pinned` over a partly contested chain answers what stood before the contest (the latest re-bind every
  in-play re-bind has in its past), else `Pin::Cited`; several unordered candidates give `Pin::Cited` (FAIL-CLOSED).

### A proposal's state, and `role: member` (persist, 0.6.8)

- `seat::proposal_state(&concluded, &law, &spec, &proposal_id, now)` answers where an invitation stands, for a
  list of invitations: `ProposalState::{Waits(id), NotAProposal, Invalid, Withdrawn, Contested, Declined, Joined(id),
  Accepted(id), Expired, Pending}`, `as_str()` `waits`, `not_a_proposal`, `invalid`, `withdrawn`, `contested`, `declined`,
  `joined`, `accepted`, `expired`, `pending`. Server's states map one to one (pending, accepted, joined, declined,
  expired, withdrawn; `contested` is shown as the text says: both replies held). Present the rows as for
  `widening_enabled` (above); the answer reads the same replies, withdrawal and vouch.
- `now` is YOUR instant, in the unit of `expires()` (the crate has no clock): `Expired` is `now >= expires`, or a
  proposal that states no end. The answer is a reading AT `now`: the same rows can answer `pending` and later
  `expired`. Precedence: waits and not_a_proposal, invalid, joined, withdrawn, contested, declined, accepted, expired,
  pending: a terminal reply is read before time (declined after its end is declined), a join is final, an
  acceptance is read before time (accepted, then past its end, is accepted).
- A withdrawal of a proposal is the ordinary one: a concluded `SeatKind::Withdraw` with `target()` the proposal,
  signed by the proposal's own signer (what `widening_enabled` reads as `membership_proposal_expired`). The crate
  has no other reading of ending a proposal; a withdrawal by anyone else is none.
- `Joined(id)` names the least concluded widening that cites an acceptance of the proposal, a listing choice. A
  widening of a contested pair seats no one and is not read as a join (`Accepted` then). A proposal whose emitter is
  no active member at the head it names is `NotAProposal`.
- `role: member` on a row of scope `member` is no role: the role equals the scope (Server's invite states it), so
  the seat rule reads it as none on a proposal, an admission, and the acceptance-to-widening comparison alike. Any
  other role is read as stated (`founder` on a community still concludes nothing).

### Config, files and consent (persist, 0.6.8)

- **A config claim's withdrawal by its subject** (`derived::claims_withdrawn`). `derived::claims` reads a signer's own
  rows only, so a withdrawal by another key ended nothing. The family model's `withdraws_by` for `config:{scope}` is
  `{attester, subject}`: call `claims_withdrawn(&c, &rows, key, ends, is_withdrawal, subjects, &parties)`, where
  `subjects(row)` is the keys a claim row is about (its `sub`) and `parties` is the `withdraws::Parties` you already
  build for `withdraws::admits` (persons, affiliations, delegations; the table `withdraws_by` is not data the crate
  reads: it is the caller's to say which families call this). A withdrawal of another signer joins the claim's group
  where `admits` admits it (rule 2 for the subject, by person, no affiliation) and the owner's later claim naming it
  stands. A withdrawal not admitted, or not yet placed, ends nothing. The conclusion rule and node-against-owner
  precedence are unchanged (they wait on the Constitution).
- **A file's revision head** (`content::revision_head(&rows, &chain, &parties)`): `RevisionHead::{Head(id),
  Contested(set), Waits(id)}`, tokens `head`, `contested`, `waits`. A `file:v1` names the revision it replaces in
  `refs.prev` (`ContentRow::prev`; rename, replacement and move all ride it). The heads are the members of the chain no
  held revision succeeds; two concurrent successors are contested, both or neither, and a row naming both in `prev`
  is the one head. A `prev` not held waits on the least such id. Only `prev` names a predecessor here (a content row
  has no `cites` accessor), so a deciding row must name both heads in `prev`. **A file row's `prev` is only the file it
  revises** (0.14.0): present no other row in it (a reply, a parent, a row of another kind), or that row is read as a revision of
  it.
- **Who may extend a chain is a person, not a signing key** (K11): a successor counts only where its signer is a key of
  its predecessor's author, read by `Parties::same_author` (give it the person reading you give `withdraws::admits`,
  `seat::Persons::voice` over the rows). A successor by another person is not a revision of that chain: ignored for
  its head, it begins a chain of its own.
- **The consent steward arm has no delegator (0.6.9).** `consent::Reading::delegator` is removed (CC 3.4.7.3: the
  granter of an unmarked `delegates_to` confers a job, not custody; custody is the owner's, a principal).
- The consent reading's `owner` is `seat::Seats::owner` over the row's past, NOT `live_binding_at`: the key lane's
  `counts` reads a revocation once, by causal past; reading it again by instant silences the owner's grants an
  honest revocation keeps (the kernel's consent test, `end_to_end`, shows the four cases that move).


### A config key, a consent stance, and who may sign (persist, 0.6.9)

- **A config key is a slot** (`config::config_value`, CC 2.7.7 as ruled 2026-12-01: "A config key is a slot: one node,
  one leaf."). One call over the rows you hold (claims and withdrawals; other slots' rows may be in the list):
  `config_value(&c, &rows, &slot, slot_key, ends, is_withdrawal, subjects, &parties, picks, value, can_remove, head, binding)`. It
  answers `ConfigValue::{Value(v), Contested, None}`; persist's `Undecided` is `Contested`. It is `claims_withdrawn`
  (each signer's one claim; the node's withdrawal of its owner's row) then `derived::slot` rules 2 and 3 (concurrent
  claims are both or neither; a row naming both decides; `picks` is a deciding row's choice, `derived::slot_spoken`
  is the frontier it reads). **Rule 5** ("A voice that the other cannot remove settles them") is the one thing you
  supply: `can_remove(a, b)` is true where key `a` can end `b`'s standing on the node, derived from the seat lane's
  owner reading (the owner of a node removes that node; the node cannot remove the owner). The owner's row then settles
  a contest with the node's; two nodes, or two voices that remove each other, stay contested, so no signer is ranked.
  `slot_key(row)` is the (node, config key) a claim or a withdrawal speaks to; give a withdrawal of another's row the
  key too, as `claims_withdrawn` asks. A withdrawal by the node that names its owner's row ends the owner's claim only;
  it is no claim of the node's own, so the node's value row stands beside it. **An owner's row names its head** (0.6.10,
  CC 2.4.1.1 "An act names its head"; CC 3.4.5): `head(row)` is the row's `refs.head`, and `binding(owner, node)` the
  owner's live owner-binding rows of the node (`seat::live_binding`, filtered to the owner; empty where the key is not
  the node's owner). A claim row whose signer is not among its subjects, owns a subject node and names none of those
  binding rows is refused `config::ACT_NAMES_NO_HEAD` (`act_names_no_head`): it concludes nothing, is no claim and
  contests nothing (`config::names_no_head` is the same test for a door). A node's own row names no head; a withdrawal
  is not read for one; any one of the owner's several live binding rows is the head.
- **A consent stance** (`consent_state::stance_fold`, CC 3.3.1; 0.6.10 replaces the 0.6.9 fold, which was wrong). The
  per-party BOUNDARY fold, as the Constitution corrected it on 2026-12-01: "Each party's consent is its own, and each
  party's rows are folded apart from every other party's." Call `stance_fold(&c, &rows, &whose, party, word, at, scope,
  target_ended)` over the concluded `consent:state:*` rows of one subject on one target, once per party. `Stance::
  {Granted(scopes), Revoked, None, Ended}`. A `withdraws` / `recants` is a boundary, not a deletion: present it as
  `Word::Revoked` (it is the same as a `revoked` row, once `withdraws::admits` admits it) and the party's latest
  revocation's `at` (its `asserted_at`) is that party's `R`. The party's own grants at or before `R` are out whatever the
  revocation named, so revoking the newest grant never resurrects an older one; only the party's own later grant that
  follows EVERY admitted revocation of the party (each is in its causal past, directly or through the rows it extends; a
  regrant concurrent with a newer revocation is out) and is stated after `R` undoes it. A grant that names no revocation, a grant by another party, or a grant stating no
  instant (with `R` stated) does not. There is no "both or neither" and no deciding row; between the counting grants
  the frontier by causal past speaks and concurrent grants unite their scopes. `Revoked` is a party that revoked and has
  no counting grant; `None` is no row or no grant. `target_ended` is your reading that the subject withdrew the target
  (`withdraws::admits`, CC 2.4.1.1 rule 2): `Ended`, apart from any revocation. `consent:scope:{kind}` is the `scope`
  member of a `consent:state:granted` row; a `consent:scope:{kind}` row of its own is admitted and read by nothing
  (CC 3.3.1: descriptive, it confers nothing). `consent:community_trust` uses the same per-party fold: group its rows by
  `attested_key_id`, call it for each party (the node, its owner, the agent key), and read the conjunction CC 3.3.1
  states (capture runs only while every party a grant binds has a live consent); that grouping and conjunction are not
  built here. The `at` of one party is never compared with another's.
- **Who may sign a row of a family** (`signers::may_sign(family, signer, subject, owner_of_subject, &facts)`, persist K9).
  The family model's `signer_rule` column is now generated into the crate (`signers::SIGNER_RULE`, from
  `tools/family_placement.py`, in `signers_table.rs`; the placement table `audience_table.rs` is unchanged). The model
  has no `withdraws_by` column in `v1.0-rc23-pre10` (its `subject_may_withdraw` is a boolean map; `withdraws_by` is
  the caller's table, as above), so none is generated. The kernel reads the words the model uses: `self`,
  `owner_of_subject` (and `owner_of_subject(for_key_id)`), `seat_role(duty)`, `roster_member(at)`, `steward`,
  `any_registered`, and `minter`, with `via` `delegates_to(args)` and the condition `not_subject`. You give the
  facts by the `SignerFacts` trait (the seat, roster, steward, registration and live delegation are your readings over
  your concluded rows). A cell that is prose, a gap, or uses any other word is `Answer::Undecided(pattern)`, never
  admitted: 33 of the 189 cells are undecided at this pin, and a family no pattern matches is `Refused(FamilyUnknown)`.

### The leaves of a room's MLS group (Server, persist M-c and M-d; `mls`, 0.6.10)

MLS keys only addressing and live call media (CC 5.1, CC 5.4.4). A leaf is a seated member's DEVICE key, never a node
key; its door is the `mls:leaf_vouch` check. The crate answers three questions over the concluded rows, and computes no
group id: the chat group's id is `SHA-256` over the deterministic encoding of `["CEG-mls-group/3", room, gen]` and a call
group's of `["CEG-mls-call-group/3", room, call, gen]` (CC 2.6.1.11; `gen` is the group generation of the room's
`mls`, 0.6.19); the crate has no crypto, so you compute them and a door recomputes from a group id that the group is of
the room the vouch names.

- **Present the vouch** by `mls::LeafVouchRow` (beside `SeatRow` and `KeyEndRow`; every default fails closed):
  `is_leaf_vouch`, `vouch_member` (the row's `author`: the person, the agent, or in a private room the voice; the
  device key is the row's signer), `vouch_room` (the room the presented entry discloses, as an `Obj`; the entry's blinded
  `leaf_key` and `suite` are the door's, read from the presentation, not here), `vouch_from`, `vouch_until` (in
  `KeyEndRow::T`; the text requires an end, and a vouch stating none is not live), and on a `withdraws` of a vouch,
  `vouch_withdraws` (the vouch it names). Give each `Parties` as for any withdrawal (`who`): the vouch's signer withdraws
  under rule 1 and its member (its subject) under rule 2.
- **`mls::leaf_vouch_live(&c, &law, &spec, &who, &room, &device, &t) -> BTreeSet<Id>`**: the live vouches of `device`
  for `room` at the instant `t` you read, over the whole concluded set: concluded, for that room, `valid_from <= t <
  valid_until`, its member seated in the room (`seat::live_roster`, by person), the device one of the member's live
  keys (`seat::person_keys`: a vouch under a key that is not the member's is `leaf_vouch_not_by_member`), the device key
  not revoked (`key_end::revoked_at`), not withdrawn (`withdraws::admits`) and not superseded (a vouch of the same
  device for the room that has it in its causal past replaces it, and a newer vouch that is itself withdrawn or lapsed
  still replaces it, so a withdrawn renewal leaves no leaf). Two concurrent vouches of one device are BOTH live: both ids
  are returned and none is picked (the answer is a set, not one id). Empty is no live vouch.
- **`mls::members_at(&c, &law, &spec, &who, &room, &head) -> Result<BTreeSet<Key>, Wait<Id>>`**: the leaves at a roster
  head: the device keys with a live vouch whose member is seated there. `head` is the row that names the roster head, as
  `seat::members_at_row` reads it (the Commit or Add row). Everything is read in that row's concluded past, so a vouch,
  a withdrawal or a revocation not in it is not read: the row you present must name the vouch it relies on. The instant
  is that row's own `asserted_at` (`Dated`; no clock), and a row stating none has no leaf. A person with three vouched
  devices has three leaves (the person's own key has none unless it is a vouched device); a key holding a `node` seat
  over the room is never a leaf, as member or as device. **A machine's seat is the key's own (0.18.0).** The key that
  holds an `agent` seat, or a member's seat that is an agent's place, is a leaf by its own vouch under its own name,
  whoever lists it, and no person's list is read for that leaf (a further key of an agent is read by the agent's own
  list, as before). Once that seat has ended the key is owed nothing new there, and while it stands or after, the key is no device of the person
  whose list names it (0.19.0). No person is read in by a machine's seat, an agent's or a node's:
  a person whose list names such a key and who holds no seat in the room has no leaf there (CC 4.5.4, "in a scope of
  its own"; CC 3.1.4, "the signer is the member whose leaf it is" and "a node key never vouches"). The keys returned are
  the DEVICE keys (the vouch's signer), not the vouched MLS leaf keys; map a device to its leaf key through its live vouch.
- **`mls::delta(&c, &law, &spec, &who, &room, from: Option<&Id>, &to) -> Result<Delta { adds, removes }, Wait<Id>>`**:
  the leaves added and removed between two heads (`from` `None` is the empty group; `to` is read first for a `Wait`). A
  removal is a seat that ended or a resignation, a device key revoked, a vouch that lapsed or was withdrawn. A Commit
  stands only where it realises every removal concluded in its roster head's past (the Constitution's ruling of
  2026-12-01; the text is owed), so a node refuses the call key and the addressing key under an epoch while `delta`
  from that epoch's head to the current head holds a removal.
- **What persist gathers** for each reading: the concluded seat-lane rows for the room (its founding record, offers,
  acceptances, withdrawals and removals; the members' self rosters and their key records and revocations, as for
  `seat::members_at_row`); every `mls:leaf_vouch` row for the room and every `withdraws` of one (not only the live ones:
  a superseding or withdrawn vouch is read); the key-lane revocations of the device keys; and the head rows. The
  reading of a device's revocation is `seat::person_keys`', which reads no instant (a key-lane revocation whose
  `revoked_after` is later than `t` already leaves no leaf), and `key_end::revoked_at` at `t`.
### The MLS Commit readings (Edge 2b, 2c, 2d; `mls`, 0.6.11)

Read from the Constitution's checked TLA+ model `formal/mls_commit` (`MlsCommit.tla`, RULE.md); no sentence of the Parts
states the rule yet, so the text is owed and this is as shipped there. An `mls:commit:v1` row is authored, never counted.
It names in `refs.head` the roster head it realises, in `refs.prev` the Commit it extends, in `refs.further_prev` the other
branches it decides, and in `refs.also.cites` each KeyPackage it spends. No clock, no hash, no crypto: the group ids are
yours (see above) and you gather the Commits of a group.

- **Present the Commit** by `mls::CommitRow` (beside `LeafVouchRow`; every default fails closed): `is_commit`,
  `commit_prev` (none on the first epoch), `commit_further_prev`, `commit_cites`, and `commit_leaves`, the device keys the
  group's tree holds once the Commit is applied, as you read the group (the crate reads no MLS bytes; none stated, so the
  Commit does not stand, and it spends no KeyPackage: CC 3 and 4 ruled exactly that). The Commit's roster head is its `SeatRow::head()` (`refs.head`), and the row is its own head row
  for the seat side (who is seated, the removals concluded, the device revocations, all read in that head's past), and
  states its `asserted_at`. **It names no vouch** (0.6.12, CC 5.1: "A Commit does not name vouches ... The vouch is the
  leaf's door, checked by whoever reads the tree"; a vouch cannot be a cited row, since "A row that vouches for several
  rooms is placed at `self`, and each room sees only its presentation"): the vouches are the `mls:leaf_vouch` rows you
  hold, which you present in `c` from the leaf credentials of the tree you read.
- **`also.voice` on the four MLS families, and the vouch's link (0.6.20, M10, ruled 2026-12-04).** An `mls:commit`,
  `mls:key_package`, `mls:welcome` or `mls:leaf_vouch` row signed by a self-roster key that is not the roster's genesis key
  names in `refs.also.voice` (exactly one) the newest head of that self's key roster in which the signing key is seated
  (as a consent row does, ruling C2.2; it is one of `Row::names`, so the roster sits in the row's past). The kernel reads:
  (i) the signer's party in the row's own past (unchanged, C1.8); (ii) in `mls::members_for_commit` each VOUCH's
  member-to-device link in the VOUCH's own causal past (it was read in the Commit head's past, where a device's self-roster
  add never is), through `seat::author_person_at`; evictions of the device and device revocations are still read in the
  Commit head's past too. So present each vouch with the voice head it names among its `names()`; a vouch naming no voice
  has no member-to-device link and its leaf is not live. `members_at` and `leaf_vouch_live` are unchanged (the vouch is in
  the head's past there).
- **The party of an authored row: `seat::author_person_at`, `seat::author_revoker_at` or `seat::person_at` (0.6.20, M10.5,
  M10.6, M10.6').** `seat::author_person_at(c, at, law, spec, k) -> Option<Key>` is the party of a GRANT (or vote, or a
  vouch's member-to-device link) the key `k` SIGNED, and what `consent::Reading::person` must give for
  `consent_state::party_of`. It is the voice `k` speaks as over the concluded rows in `at`'s past, `at` included
  (`Persons::over(..).voice(k)`, as Persist reads it: the person's genesis key; `k` itself for a key of no roster, an agent's
  key too; none for a key of two persons or one revoked in that past), THEN none unless EVERY end of `k`'s voice the reader
  holds (a landed self-roster eviction of `k`, or a revocation of `k` in either lane) reaches row `at`: the row is among the
  end's ancestors, or the end names it (or a row with it in its past) in `trusted_through` (`SeatRow::trusted_through`, the
  end's `refs.trusted_through`, at most 64: the newest rows of the ended key held good; for consent, the newest row of each
  consent series, the `prev` chain putting the rest in the end's past). No instant. A key with no held end passes through
  unchanged. A grant the end does not reach counts for no one.
  **M10.6' (CC):** a consent REVOCATION by an ended key that the end does not reach still blocks. `seat::author_revoker_at`
  gives it the voice read in its OWN past (no end read), via `Reading::revoker` and `consent_state::revoker_party_of`, for
  one purpose: that person's later grant from a live key, with the revocation in its past, lifts it. It never grants, counts
  as the person for nothing else, and nobody else lifts it (the crate keeps this as the one `revoking` branch of
  `author_party_at`). A `Reading` implementor that reads `author_person_at` MUST override `revoker` with
  `author_revoker_at`. Call `seat::person_at` for a COUNT over persons: it keeps its head-wise rule 4 (an eviction
  concurrent with the row cuts the key only for a row that has every head the eviction names in its past); counts are
  unchanged.
- **A Commit of a leaf that has ended (0.17.0, CC 5.1; `models/causal_kernel/MLS_ENDED_LEAF.md`).** `branch_standing(_from)` answers `Err(CommitWait::Row(id))` or
  `Err(CommitWait::Unrealised(ends))`, and `commit_head(_from)` a `GroupHead { head, waiting }`. What a host does with each:
  - `Row(id)`: fetch the row. It is always said first.
  - `Unrealised(ends)`: a sender on that line has ended and nobody has committed the end. Fetch nothing. Keep the key in use and stay on the line; derive no new key from
    it. A member's device commits on the tip in `waiting`, with those rows in the Commit's past (`refs.also.cites`) and the leaf out of the tree; then the line stands.
  - **Read `waiting` before you extend `head`.** Where C2 waits on top of C1, `head` is `One(C1)`: a Commit on C1 leaves the line everybody is on. Each device goes on from where its own state is.
  - A device that sits at an older Commit lets the devices on the waiting tip go first, and commits at its own place only after a pause.
  - `Ok(false)` for a line a device sits on, while it still holds its seat: it first realises on that line an end it owes, and only then asks to be added again.
  - A Welcome: throw it away only on `Ok(false)` of `branch_standing_from`, never on `Unrealised`. A joiner added by a member in good standing goes in at once, whatever waits
    beneath, and may realise the end itself; one added by the ended device waits.
  - Give every roster and key row, every vouch and every withdrawal you hold, as before: an end you leave out is not read, and the Commit stands.
  - Where every leaf that could commit has ended nothing is realised: the room needs a successor group.
- **`mls::branch_standing(&c, &law, &spec, &who, &room, &commit) -> Result<bool, CommitWait<Id>>`**: the Commit STANDS where every
  row it cites (head, prev, further_prev) is held, every Commit it names stands, it states a head and a tree, and its tree
  holds no leaf that is not a leaf at its roster head (`mls::members_for_commit` of the Commit, new in 0.6.12: `members_at`,
  except that the vouches are the rows HELD in `c`, not only those in the Commit's past, and (0.6.21, M11'') an END of
  a vouch, its withdrawal or a later vouch of the same device that replaces it, binds a Commit only where the end is in
  the Commit's causal past; a vouch counts where it is live for the room at the Commit's own `asserted_at`, as
  `leaf_vouch_live` reads it, and its member is seated at the head; a node key is never a leaf; `members_at` itself is
  unchanged for the Add row): it realises every removal concluded in
  its head's past (a seat ended, a resignation, a revoked device, a lapsed or withdrawn vouch). **Derive a call key only
  from a standing branch.** A standing Commit need not be a head. A row that is not a Commit does not stand.
- **`mls::commit_head(&c, &law, &spec, &who, &room, &commits) -> GroupHead<Id>`** (its `head`; `waiting` above): over the Commit ids you name, the standing
  Commits that no standing Commit names in `prev` or `further_prev`: `Empty` (none stands and none waits; the first epoch is
  the head), `One(id)`, `Fork(set)` (two Commits on one predecessor are both branches until a later Commit names both),
  `Waits(id)` (the least missing id: none stands and at least one waits). **A Commit with an unheld name (head, prev,
  further_prev or a cite) does not stand and is no candidate** (RULE.md: "simply does not stand until that arrives"; no
  refusal is named), so a stranger's Commit naming a row nobody holds cannot freeze the head: a standing branch beside it
  is still `One`. No instant, arrival order or digest picks a branch. A deciding
  Commit that does not stand decides nothing: the fork stays open.
- **Which MLS rows of a room's OTHER calls a store may leave out** (0.14.0; the rule holds from 0.12.1). Always give every roster and key row,
  every leaf vouch and its withdrawals, every row in the past of a row you give, and any row that names a Commit of the group asked about.
  Then the Commits, KeyPackages and Welcomes of other groups change nothing in `branch_standing`, `commit_head`, `commit_delta`,
  `welcome_counts` (which reads only the Commit cited) and `key_package_spent_by` (the Commits that cite the package). For
  `key_package_served` of a last-resort package give every held KeyPackage of that device and the Commits that cite each. For the `_from`
  readings and `welcome_starts` of group Y they change nothing where, for the reader's device keys: no held Welcome cites a Commit of Y that
  spends one of its KeyPackages; or it has signed no Commit of Y and acknowledged none that spends one of its KeyPackages; or every Commit of
  Y that such a Welcome cites is another's and is acknowledged by a row the reader signed. Otherwise (a member added again to a call it took
  part in) give the whole set: an ask is one for the room, and the newest heads and a key's newest rows are read over every group. Where the
  answer is a wait, the row it names may be another of the missing ones.
  0.17.0: the same rule word for word, for `CommitWait`, `GroupHead::waiting` and the `_from` readings too (`check_call_groups.py`). An end is the room's and is always given; what
  realises it is a Commit of the group asked about.
- **The Welcome and Commit door (CC 5.1; `models/causal_kernel/MLS_DOOR.md`; EDGE_PATH.md row G2).** Four functions a host asks at the door of a group, each of the readings
  above and worked out beside none. The kernel reads no MLS bytes and compares none: the host states the byte comparisons and the well-formedness of a presentation as facts.
  - **`mls::vouch_door(&c, &law, &spec, &who, &room, &Presented { vouch, presentation_ok, leaf_is_entry }, At::Instant(t) | At::Commit(&id), stop) -> VouchDoor<Id>`**:
    `Read(id)` where the presented vouch is in force for a leaf of the room, or `Refused(VouchRefusal)`, the FIRST of `leaf_vouch_presentation_invalid`,
    `leaf_vouch_absent`, `leaf_vouch_ended`, `leaf_vouch_other_room`, `leaf_vouch_other_leaf`, `leaf_vouch_not_by_member`, `leaf_vouch_suite_retired` (`VouchRefusal::as_str`; the
    enum's `Ord` is that order), or `Waits(id)` for a Commit not held. `presentation_ok`: the array's length 1, 8 or 32, the leaf key's width under the suite, one entry
    disclosed, the leaf key not the signer's. `leaf_is_entry`: the leaf key the LeafNode carries is the entry's. `At::Commit`: read at the Commit's instant with ends read only
    where they are in its past. `stop`: the instant 0x004D stops, where the release states one. `max_term: Option<T>` (a new argument): `leaf_vouch_max_secs`, 2,592,000 s, in the unit of your instants, or `None` to read no bound; a vouch whose `valid_until - valid_from` is over it is refused `leaf_vouch_presentation_invalid`, the first of the leaf's refusals, read from the row alone (derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it, #328; a name of its own is owed). A new row method: `LeafVouchRow::vouch_suite()` (default none: a presentation that is not valid).
  - **`mls::commit_door(&MessageFacts { external, group_is_rows, suite_is_rows, adds_cited, tree_is_rows, leaf }) -> Result<(), CommitRefusal>`**: the first of `mls_commit_group_not_the_rows`,
    `mls_commit_suite_not_the_rows`, `mls_commit_tree_not_the_rows`, `mls_commit_external` (the sender is no leaf), then the leaf's door (`CommitRefusal::Leaf(VouchRefusal)`, under the
    `leaf_vouch_*` token; the host states the refusal `vouch_door` answered for the leaf the Commit carries, or `None`), then `mls_commit_add_not_cited`: the order the text states the
    checks in. `MessageFacts::passing()` is the base with no refusal (`tree_is_rows: true`, `leaf: None`), so that `MessageFacts { external: true, ..MessageFacts::passing() }` states only
    what it names. None of these has a token in the text and none is a refusal at a door (derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may
    overturn it, #328): **admit the row** (only a member can read `message`), and the member **does not apply it**: for that member the Commit does not stand. The names are the
    crate's own, owed by the text. The order changed: the external Commit was read first, and is now read at the sender's place, after the group id, the suite and the tree.
  - **`mls::device_duty(&c, &law, &spec, &who, &room, &me, &DeviceFacts { applied, seated, host_asks, cannot_follow }) -> BTreeSet<Duty<Id>>`**: per start (`welcome_starts`)
    `Wait { start, row }` (the least row its Commit names in `refs.prev` or `refs.further_prev` that is not held; the Welcome is not refused), `Go(start)`, `Hold(start)` (applied, and no row
    of the device acknowledges it: place the KeyPackage row first); `Ask(Removed | Host | Line)` where the device holds its seat and has no withdrawal of its own unanswered;
    `Asked(id)` for such a withdrawal. `Line` and the rule that a held group gives way to a Welcome are not the kernel's (MLS_DOOR.md, Asked).
  - **`mls::committer_duty(&c, &law, &spec, &who, &room, &Plan { me, heads, names, t, tree, commits, suite }) -> Result<CommitterDuty<Key, Id>, Wait<Id>>`**: `own` (`Commit`;
    `Update` where its own vouch lapsed and nothing else ended it; `None`), `removes` (the leaves of `tree` no leaf the Commit may carry, read in the rows it names and the
    withdrawals of `cites`), `adds` (each device that asked and holds its seat, with the KeyPackages of it held, served and of `suite`; pick one; none: remove only), `cites` (the
    withdrawals the Commit names under `refs.also.cites`). New: `mls::leaves_before` (what `members_for_commit` reads, for a Commit that is not yet a row).
  The vouch readings and the start readings were cut open to serve these and changed no answer: one function finds the ways a vouch is not in force (the door and liveness share it),
  one finds an ask and whether it is answered (a reader's start and the duty share it).
- **`mls::commit_delta(&c, &law, &spec, &who, &room, &commit) -> Result<Delta, Wait<Id>>`**: `delta` from the Commit it extends
  (`prev`; none is the empty group) to the Commit; a Commit that does not stand has one too; `Wait` on that Commit's own unheld names. A node holding a key under the
  epoch of the earlier Commit refuses it while `removes` is not empty.
- **A vouch's end binds only the Commits it is in the past of (0.6.21, M11'', Constitution 2026-12-05).** The vouches are
  read from the rows held (a Commit does not name vouches), but an END of a vouch, its `withdraws` or a later vouch of the
  same device that replaces it, counts for a Commit only where that end is in the Commit's causal past. A Commit with the
  end in its past stands only where its tree does not carry that leaf under that vouch (the removal rule extended to a
  vouch's end; a device whose leaf is live under another vouch keeps it); a Commit without the end in its past is
  untouched. A vouch's withdrawal is placed at the room's scope, one per room, and a committer names it under
  `refs.also.cites`, so it is in the Commit's past; a Commit that names in `prev` a Commit with the withdrawal in its past
  has it in its own. A vouch's withdrawal carries no `trusted_through`. A term's lapse (`valid_from`/`valid_until` against
  the Commit's `asserted_at`) is read as before. Since 0.6.12 and before 0.6.21 the ends were read over the held set, so a
  held withdrawal ended the vouch for every Commit carrying the leaf, past ones included, and the room's chain stopped
  standing for that reader. `members_at` (the Add row) and `leaf_vouch_live` (the instant) are unchanged.
- **The end of a device's KEY binds only the Commits it is in the past of (0.16.0, CC 5.1).** The removal of a device from its person's list, or the
  revocation of its key, ends its vouch for a Commit only where that end is in the Commit's causal past; so does a second person's list that names the
  key. The Commits before it stand, whoever sent them, and the next one takes the leaf out. From 0.6.20 to 0.15.0 an end that neither had the vouch in its
  past nor named it in `trusted_through` ended the leaf for every Commit that carried it, and the group had no head at that reader. Nothing to do: the
  answer is read from the rows held, so such a group has its head again. A removal still names the device's vouches in `trusted_through` while nodes on
  an older kernel read it.
- **A last-resort KeyPackage (0.6.21, M12).** An `mls:key_package` row may state `last_resort` (literal true):
  `CommitRow::key_package_last_resort() -> bool`, default false. Several standing Commits may cite it and
  `key_package_spent_by` names none: it is never spent. A KeyPackage that states none is consume-once as before.
- **A joiner reads from its Welcome's Commit (0.6.21, M13).** A joiner holds no trees for the Commits before the one its
  Welcome cites, so the full standing reading (every named Commit held and standing) never held for it.
  `mls::commit_stands_alone(&c, &law, &spec, &who, &room, &commit) -> Result<bool, Wait<Id>>` reads ONE Commit against its
  own tree, never `prev` or `further_prev`: held, a Commit, states `mls` and a tree, its `mls` is its head version's (a
  well-formed one), its tree is a subset of `members_for_commit` (removals in the head's past, vouch ends in the Commit's past,
  vouches in force), its cited KeyPackages state its suite; `Wait` on an unheld head or cited KeyPackage. `branch_standing`
  is every named Commit standing AND this. **`mls::welcome_counts` now reads the cited Commit by it**, and additionally
  needs the Commit to cite a KeyPackage row signed by the Welcome's `sub` (the joiner's device); the signer, the seated
  joiner and the composite tree digest are as before. **The starts are derived**: the Commits cited by a held Welcome whose
  `sub` is one of `me` and for which `welcome_counts` is true (a wait makes no start; there may be several).
  `mls::branch_standing_from(&c, &law, &spec, &who, &room, me: &[Key], &commit)`, `commit_head_from(.., me, &commits)` and
  `commit_delta_from(.., me, &commit)`: a Commit stands for the reader where it stands by the full reading, OR it is a
  start, OR it stands alone and every Commit it names stands for the reader by this rule, so recursion stops at a start.
  **`me` is a SET** (a node re-added under a new device key holds Welcomes to two of its keys; the starts are the union, and
  joining per-key answers outside is not equivalent: a deciding Commit naming a branch that reaches start 1 and another that
  reaches start 2 stands under the union, not under either key alone). Cost: one pass over the held rows for the candidate
  Welcomes, once per call; no Welcome for `me`, exactly the plain reading. `commit_delta_from` differs from `commit_delta`
  only for a start whose `prev` is not held: its delta is from its own tree (its stated leaves added, none removed).
  A KeyPackage row is told by `CommitRow::is_key_package` (default false, like `is_commit`: the adopter presents it).
- **A Welcome's `sub` is the member; a device signs the KeyPackage (0.7.4, CC 5.1).** `WelcomeRow::welcome_joiner` returns the
  row's `sub`: the MEMBER whose device joins (a person, an agent, or in a private room a voice), not a device key.
  `mls::welcome_counts` reads it seated at the Commit's roster head, and the Commit must spend a KeyPackage row signed under
  ANY live device key of that member (its first key or a later one). The link from member to device is read as a leaf
  vouch's is: in the KeyPackage row's own causal past, so a device's KeyPackage names the head of its person's key roster that
  seats the device (as its vouch does); an eviction or revocation of the device in the Commit's past ends it. A further device
  of a seated member takes a leaf with no change of the roster. `welcome_starts` and the `_from` readings take `me` as the
  reader's DEVICE keys: a Welcome makes a start only where the Commit spends a KeyPackage signed by a key of `me` that serves
  the member; a Welcome for a sibling device of the same member gives no start.
- **A reader whose line was decided against is started again (0.12.2, "decided against").** `mls::welcome_starts` (and so `branch_standing_from`,
  `commit_head_from` and `commit_delta_from`) answers yes for more Welcomes and, for a row that was no MLS row, no for some it said yes to; no signature changes.
  Pinned text: CIRISConstitution rc24 `53f85465`, CC 5.1 "A reader's start". The rule and its seven conditions are in the CHANGELOG and in `models/causal_kernel/DECIDED_AGAINST.md`, which states them. A Welcome that counts also makes the
  Commit Y it cites a start where every current start of the reader is decided against by a Commit X, with an ask of the reader (a KeyPackage naming a Commit
  that reaches X, spent by Y) and, where another person is seated, that person's or another device's row reaching X.
  **What a client does, in order:** (1) it holds a Commit X that names its line in `further_prev` and it cannot apply it; (2) it places a fresh KeyPackage row that
  names X; (3) a member other than X's signer, or another device of the reader's own person, adds it again, in a Commit Y after X that cites that KeyPackage; (4) it
  takes the Welcome of Y in place of the group it holds for that `gen` and `call`, and places its join row naming Y, **before any other row**. A Welcome citing X
  itself can never be such a start. **A KeyPackage and a Welcome name no roster head** (0.12.3): present `head()` empty for them. A Commit that is a second voice is signed by a person
  seated at the head it names; a KeyPackage or a Welcome has only to be signed by a person of the set the rule reads at the newest roster heads held, or by another device of the reader's own person (that person must be seated at those newest heads too).
  **Acknowledgement is by naming.** A row of the device acknowledges a Commit only where it is a Commit, a Welcome or a KeyPackage and names it (a Commit the
  reader signed acknowledges its `prev` line); a message, a resignation, a grant or a roster row acknowledges nothing, however the Commit comes to be in its causal
  past. The device is the keys of `me`, never its person. So the join row names exactly one Commit and comes first; a device that places it late is no worse off than
  before except where it signed a Commit without it (the Commit then acknowledges its own line).
  **What a host supplies** (each default is none or no, so a fact not supplied gives no start, never a wrong one): `is_commit`, `commit_prev`, `commit_further_prev`,
  `head`, `commit_mls` and `version_mls`, `commit_call`, `commit_leaves` (for Y through the Welcome counting; for X and its chain only where held), `commit_cites` and
  `is_key_package`, `welcome_commit`, `welcome_joiner`, `is_welcome`, the row's signer and names, `seat::author_person_at` and `seat::members_at_row`, and agent
  recognition (since 0.18.0 by the key's seat in THAT room: an `agent` seat, or a member's seat that a row with the key's `agent` word in
  its past gave; a word that is only held makes no agent of a person there) and the agent's owner (`seat::live_owner`: the owner binding rows; none stated reads as "no owner shown") for 7. In a private room the person is the voice, read through its roster by the same function.
  **A host notices a fact it does not supply** by replaying `tests/fixtures/mls_m13.json`'s `starts` cases through its adapter (as `tests/mls_commit.rs` does): a case the
  crate answers yes and the adapter answers no names it. `commit_leaves` can hide: a host that supplies trees only for Y gets the same answers as one that supplies all of
  them, by design; one that supplies none gets no start, because the Welcome does not count without Y's tree.
  Cost: for each target (a start, a deciding Commit, Y) the Commits that have it in their chain are found once, in one walk; no chain is kept for a Commit. `tests/mls_commit.rs` counts the reads and the heap held for 10, 100, 400 and 2,000 Commits.
- **`mls::key_package_served(&c, &law, &spec, &who, &room, &commits, &package) -> bool`** (0.6.21, M12): whether a store
  serves the KeyPackage. It is held and a KeyPackage (`CommitRow::is_key_package`, default false: the adopter
  presents it); an ordinary one is served while unspent (`key_package_spent_by` empty); one stating `last_resort` is
  served only while no other held KeyPackage with the same signer (the device) is unspent among `commits`. Unspent is
  spent by no standing Commit among `commits`. **The store serves through this function and does not decide itself.**
- **`mls::key_package_spent_by(&c, &law, &spec, &who, &room, &commits, &package) -> BTreeSet<Id>`** and
  `key_package_spent(..) -> bool`: a KeyPackage is spent by each standing Commit among `commits` that cites it
  (consume-once); a fork whose branches cite one KeyPackage names both. A Commit not held, or waiting on a name (a cited
  KeyPackage not held included), does not spend.
- **Judgement calls** (RULE.md leaves them open): the tree is presented by the caller (`commit_leaves`) and the removals owed are
  read as the leaves in it that are no leaf at the head, where the model inherits trees along `prev` and removes; the order
  of roster heads along a branch is not checked (the model does not either); RULE.md's "a Commit that arrives before what it
  names does not stand until it arrives" is read as written: the Commit is no candidate, and `Waits` is returned only when
  nothing stands (a first reading, `Waits` over any unheld name, would let one stranger's Commit freeze a room's head).
### A room's MLS group and suite change (`mls`, 0.6.19; Constitution rulings M4, M5', M6)

A `group:roster` version row carries `mls = {gen, suite}`; an `mls:commit` row carries `mls` always, and a call group's
Commit also `call` (32 bytes, the call id; not a ref, in no `Row::names`, nothing waits on it); a KeyPackage states `suite` (M9, required). A higher `gen` is the successor group. `suite` is `mls::SUITE_CLASSICAL` (77) or `mls::SUITE_COMPOSITE`
(0xF04D, 61517), nothing else. The 32-byte `group` member of a Commit is gone: the group id is derived, as above. The crate
always applies these rules and does not gate them: a row that states no `mls` fails closed.

- **Present** by `mls::CommitRow`, each default `None`: `commit_mls() -> Option<Mls>` (the `mls` a Commit
  states; `Mls { gen, suite }`), `commit_call() -> Option<[u8; 32]>` (the call id; none is the room's chat group) 
  `version_mls() -> Option<Mls>` (the `mls` of a `group:roster` version row; none on every other row),
  `key_package_suite() -> Option<u64>` (a KeyPackage's `suite`) and `commit_names_tree() -> bool` (a Commit's
  `evidence_refs` is non-empty).
- **A Commit stands** (`branch_standing`, `commit_head`, `key_package_spent_by`) only where, beside the readings above:
  its `mls` equals its head version's (a Commit stating none, or a head version stating none, does not stand); its head
  version is well-formed (its suite is one of the two; no version in its past states a higher gen; a version in its
  past of the same gen states the same suite, so no suite change in place; the classical suite is not stated once a
  version in its past states the composite); the Commits it names (`prev`, `further_prev`) state the same gen and the
  same `call` (none equals none); and (M9) every KeyPackage it cites states a `suite` equal to the Commit's `mls.suite` (one stating
  none: the Commit does not stand). `key_package_spent_by` counts only such Commits.
- **A successor group ends the Commits of the group it leaves**: where a held concluded version of another gen has the
  Commit's head version in its past, the Commit stands only if it is in that version's causal past. A reader not holding
  that version reads the Commit as before.
- **Two concurrent successors wait**: two held versions of a different gen or suite from one fork point, neither in the other's past,
  with no held version descending from both: a Commit of either version is `Wait` (on the least id that is the lesser of such
  a pair), never one picked; a version descending from both of the higher gen ends the wait. No instant, arrival order,
  digest or ranking decides.
- **`mls::welcome_counts(&c, &law, &spec, &who, &room, &welcome) -> Result<bool, Wait<Id>>`**, with the trait
  `mls::WelcomeRow: CommitRow` (`is_welcome`, `welcome_commit`, `welcome_joiner`, each default none): a Welcome counts only
  where the Commit it cites stands (a wait propagates; a Commit not held is a wait on it), the Welcome's signer is the
  Commit's signer, its joiner is seated at the head the Commit names (`seat::members_at_row` of the Commit), and, where the Commit's suite
  is 61517, the Commit names its tree (`commit_names_tree`: `evidence_refs` holds exactly the tree-blob digest, at most
  one entry and only under 61517; admission refuses anything else, so non-empty means it names the tree). Under 77
  nothing changes. It is read
  at read time, not at admission: a Welcome may arrive before its Commit.
- **The door checks that stay yours**: a message's group id and suite against the row; a vouch's suite equal to its group
  head's; a call group's suite the room head's. The crate has no crypto and reads no MLS bytes.
### Location proofs and geographic admission (Server 0.6.0, persist K37 to K40; `location`, 0.6.11)

A geographic community admits a member only on a location proof (CC 3.3.3, family `location_proof:v1`: placement
subject-only, rule 1 only, descends `row`; CC 3.2, CC 0.8.2). The crate reads the proof's `cell`, the 64-bit H3 index you
verified and decoded; it reads no coordinate, no clock, no hash. Every instant is yours.

- **Present the rows** by `location::LocationRow` (beside `Row`; every default fails closed): `is_location_proof`,
  `proof_subject` (the member it locates), `proof_cell` (`u64`), `proof_from` (the instant the proof states for itself,
  if any), `proof_until` (`valid_until`, required: none is not in force), `proof_withdraws` (on a `withdraws`: the proof it
  names), and on a roster version `version_instant` (its `asserted_at`) and `version_cites` (`refs.also.cites`). A
  geographic community's record presents its constraint cell by `location::GeographicRoom::geographic_cell` (default
  none: not geographic).
- **`location::h3::contains(constraint, cell) -> Option<bool>`** (K38): the crate computes H3 containment. The constraint
  contains the cell iff its resolution is not finer and the cell's parent at that resolution is the constraint.
  `None` refuses an index that is no cell (mode other than 1, bit 63 or bits 56-58 set, base cell past 121, a used digit
  of 7, an unused digit that is not 7); a refused index is contained in nothing. `h3::resolution(h) -> Option<u8>` and
  `h3::parent(h, res) -> Option<u64>` are the pieces. The pentagon rule (no digit 1 after a pentagon base cell's leading
  zeros) is not read.
- **`location::in_force(&c, &same_author, &proof, &at) -> Result<bool, Wait<Id>>`** (K37): in force iff it states a
  `valid_until` with `at < valid_until` (half-open), `at` is not before its own stated instant, and no admitted
  `withdraws` of it is among the concluded rows. The withdrawal is `withdraws::admits` (rule 1 only: the proof names no
  subject, so its subject withdraws nothing; `same_author(proof_signer, withdrawal_signer)` is your reading of the
  attester's keys). `Err(Wait(proof))` where it is not held.
- **`location::admits_member(&c, &same_author, &version, constraint_cell, &new_members) -> Result<bool, Wait<Id>>`**
  (K39, **as shipped a pure check you apply, not an arm of the seat lane**: the seat lane reads no community constraint
  cell). Apply it to a `group:roster` version of a `geographic` community that the seat lane has concluded, with the
  members it adds (its roster less its heads', as the seat lane reads them). It admits only if each new member has a
  proof cited under `refs.also.cites` and EVERY cited proof naming the member is in force at the version's own
  `asserted_at` (a version stating none admits nothing) and contained in the constraint cell. A member with one good
  proof and one bad one cited is not admitted. Uncited or uncontained is `Ok(false)`: treat the version as concluding
  nothing. A cited proof not held is `Err(Wait(least id))`. Only withdrawals in the version's own causal past are read,
  so a version must name the withdrawal it relies on to be affected by it.
- **`location::rooms_containing(records, cell) -> BTreeSet<Id>`** (K40): the ids of the geographic community records
  whose constraint cell contains `cell`; a record with no constraint cell, or one that is no cell, is in no room.
- **What persist gathers**: the concluded proof rows and `withdraws` of them for the members in question, the version and
  its cited proofs, and the community's record for its constraint cell.

### Moderation readings: a report's state, held for a viewer, the members' lift (Server #911, #914; `moderation`, 0.6.11)

Read from CC 4.5.13 and CC 4.5.5 at `v1.0-rc23-pre12` (family `view_consent:{class}` is new there). Inputs only: no clock, no
hash, no crypto; every instant is yours. Each function takes what another lane of the crate already concludes and adds the one
reading CC 4.5.13 states over it. `models/causal_kernel/moderation.py` is the reference (`check_moderation.py`, fixture
`moderation.json`).

- **`moderation::report_state(&window_spec, &Readings, now) -> ReportState::{Open, Keep, Gated, Removed, TakenDown}`** (#914).
  **0.15.0: `Readings` has `word` (`ReportWord`, from `moderation::report_word`) in place of `withhold` and `lifted`; build it with `Readings::new`. A `TakenBack` word reads `Open`, an `OutOfForce` one `Keep` where a keep counts or the vote was `For`, else `Gated`, a `CannotSay` one `Gated`.**
  A `content_class:reported` row raised in the room opens a 48 h window ("The proposal opens a 48-hour participation
  window"); `window_spec` is the `moderation_action` table (`window::spec_from_policy`), of which only `secs` is read. You
  present `Readings`: `opened` (the instant your node's window opened; `None` for a report filed privately with the duty
  holder, which "opens no window" and changes no state), `keep` (a moderator's approve-to-keep is held:
  `moderation::keep_counts`), `word` (what a moderator's withhold makes of the report: `report_word`, never your own reading), `taken_down`
  (`withdraws::taken_down` is not empty: a duty holder's notice under a legal basis, "executed without a window"), and `vote`
  (`Vote::read` over two outcomes of the window lane, below). The order: `TakenDown`; what `word` says where a withhold answers the report (`Gated` where it stands or was lifted:
  "An item restored by a lift returns consent-gated ... and is never restored to plain view"); `Open` with no window;
  `Keep` for an approve-to-keep or a carried vote-to-keep; `Gated` for a carried vote against ("auto-hidden behind an active
  interstitial, and that vote never deletes it": no tombstone, and nothing later reverses it); `Gated` once the window has closed on votes that carried
  nothing (`Vote::Uncarried`: a tie, or one vote below the floor); `Removed` once the window has
  closed (`now - opened >= secs`, half-open) with none of these ("report undefended ... each node reads the removal from the
  closed window; content does not survive"; the tombstone names the proposal, the `content_class:reported` row); else `Open`.
  **The vote**: run `window::outcome_bound` over the proposal twice, with the `moderation_action` table and with its two
  ballot words swapped (`ballot:moderation_action` `against` as the value); `Vote::read(&keep, &against, counted)` is `For` when only
  the first landed (`landed`), `Against` when only the second did. Where neither did, `counted` decides: `Some(false)`, no vote
  was counted, is `None`; `Some(true)`, and `None` where you cannot say, is `Uncarried`. Count a person's vote where the lane does:
  not one by a key off the roster the proposal names, and not a person's disagreeing ballots. The window lane's strict majority of the
  voted with its floor of two voices is read there, not here.
- **`moderation::held_for(&c, &same_author, state, &viewer, &item, class) -> Viewer::{Shown, Held, ShownByChoice}`** (#911).
  Present rows by `ModerationRow` (beside `Row`; every default fails closed): `is_view_consent`, `view_class` (the `{class}`,
  the flag it answers: `reported`), `view_sub`, `view_cites` (`refs.also.cites`), `view_placed` (your `audience` reading: it
  is placed where the item is placed), `view_withdraws` (on a `withdraws`: the row it names). `Gated` is `Held` unless the
  viewer's own live view-consent naming the item is held (`ShownByChoice`): signer **and** `sub` both the viewer, the class,
  the item among its cites, placed, and not ended by an admitted `withdraws` of its signer (`withdraws::admits`, rule 1;
  `same_author` is your reading of the signer's keys). "Gates only that viewer's own reading and is no input to any fold": it
  enters no count, and another person's consent never counts. `Open` and `Keep` are `Shown`; `Removed` and `TakenDown` are
  `Held` whatever the consent (nothing is left to show). `moderation::consented` is the same reading as a bool.
- **`moderation::lift_standing(&members, &author, &objections, act_held, &window_spec, now, closes) -> LiftStanding::{Stands { open },
  Lifted}`** and **`moderation::objections_missing(...) -> Missing { needed, unheard }`**: the members' check on a duty holder's
  lone act (`moderation_overturn`). `members` are the persons seated at the head the act names (`seat::members_at` less
  the agents), `author` the act's author (apart: no voice and not counted over), `objections` the `objection:raised` rows
  naming the act, each as `Objection { by, first_held, after_release }` (the instant your node first held it, and whether it has the counting withdrawal of the act in its own past: fill it from `moderation::objection_after_release(&concluded, &law, &spec, &withhold, &objection, own)`, 0.20.0, `REPORTS.md` R18; `false` for an act that is no withhold), `act_held` the instant your node first held the act (the window opens there: "the clock of a window ... nodes may
  differ while it is open"), `window_spec` the `moderation_overturn` table (0.20.0: there is no freshness argument: `v1.0-rc26` has no such sentence). An
  objection counts only if its signer is a member other than the author, it is not after the act's release, and it was first held before `act_held + secs`. The count is `seat::group_count` under `Policy::Lift` (more than a half of the
  members, the author apart, never fewer than two voices), never a second count; `Lifted` stays lifted. `needed` is
  `voices_needed(members less author)` less the voices counted (`0` once lifted); `unheard` the members with no counted
  objection while the window is open (a late or after-release objection leaves its signer unheard), none after it closed; where
  `needed` exceeds `unheard.len()` no lift is possible ("Where the author is one of two members no lift is possible").
- **An undefended report's removal is held for a window first (0.20.0, `REPORTS.md` R19, #188).** `ItemRead::item == Item::Removed` means hold the item back now and keep its bytes
  withheld for `ItemRead::withheld_secs` (`moderation::removal_withheld_secs()`, the `CommunityStandards` window, 30 days) on your own clock from the instant you execute the
  tombstone; delete them after. The members' lift of such a removal is not read (CC 8.3.4 lists it open).
- **A contested count (0.12).** `Vote::read` gives `Vote::Contested` where either count is contested (two landings that stand state different outcomes), and `report_state` keeps such a report `Open` in plain view at any time, past the close too: no tombstone, no gate (CC 4.5.13, "How the fallback closes"). A moderator's keep, a withhold, a lift and a takedown still come first. Match `Vote` with a `Contested` arm.
- **Whether the act's window closes (0.12).** `lift_standing` and `objections_missing` take a last argument, `moderation::WindowCloses`. Its default, `WindowCloses::Yes`, is the close as before: pass `WindowCloses::default()` for every act but one. Pass `WindowCloses::No` for the lift of a lone removal of an agent's key (CC 4.5.13, "The lift of an agent's removal"): that act reads no window, so no objection is late and `Stands` stays `open: true`.
- **What the lift does not reach**: an immediate-removal basis and a ruling on a privately filed report are not objectable
  (CC 4.5.13); the caller does not present them.
- **What persist gathers**: the proposal, its ballots and the moderator acts for the window lane and the seat lane; the
  takedown notices of the item; the objections with the instants your node first held them; the viewer's view-consents and
  withdrawals of them.

### Erasure, the kept table, revoke-all, an in-room owner binding (persist, 0.6.10)

- **Revoke-all is a value, not a missing one** (`KeyEndRow::revocation()` now returns `Option<(&Key, Option<T>)>`).
  `Some((key, None))` is a revocation with no `revoked_after`: revoke-all, which voids every row the key signed alone (its past,
  the reader's own line and a final count alike); since 0.11.1 a voice in a count stands in its past, in a final count or in an act the reader acknowledged. With several revocations of one key the bound is the least, an absent
  bound the least of all; a later revocation may lower it, never raise it. Update every `revocation()` implementation:
  return `Some((key, Some(t)))` where you returned `Some((key, t))`, and `Some((key, None))` for an absent bound. Answers for
  presented bounds do not move (`fast_paths.rs`, `key_end.json`); `check_revoke_all.py`'s cases are `revoke_all.json`.
- **The kept table** (`withdraws::kept(family, &selectors)`, `withdraws::KEPT`). The family model's `subject_may_withdraw`
  column is generated into the crate (`kept_table.rs`, by `tools/family_placement.py`). `admits` reads it beside
  `Parties::kept` when your `WithdrawRow::family()` returns the target's family (default `None`: your list alone) and
  `selectors()` its selectors (`act=group`, `leaf=lifecycle:foo`). A per-selector cell with no selector presented, a gap
  and an unknown family are KEPT (fail closed); of several selectors the row is kept if any resolves to kept.
- **A kept copy** (`withdraws::keeps_copy(row, node, &parties)`, persist K25): this node's copy is the signer's own or a
  named party's own `self` copy, by person; it keeps its disclosures and serves them to no one.
- **May a row be erased** (`erasure::may_erase(row, &act, plane, &past, &parties, node, held, kept_elsewhere)`, persist K18
  and K19). `ERASURE_ROUTE` is the model's `erasure_route` column: 160 families purge, 6 dsar and purge, 11 none, 12
  undecided (the gaps). It gates a notice and a purge only. **An admitted withdrawal (`Act::Withdraws(w)`) is read from the
  model's `descends_on_withdrawal` column, `erasure::DESCENDS_ON_WITHDRAWAL`, never from the route** (CC ruling 2026-12-01;
  CC 6.1.5 N5): `bytes_and_words` answers `Erase(Plane::Bytes)` (drop the row's disclosures and blob, keep the statement),
  `row` answers `Erase(Plane::Row)` (drop the whole row and its disclosures, keep the withdrawal as the record), `nothing`
  answers `Keeps` (standing changes only; the disclosures stay until a notice or a purge reaches them). The same cell applies
  to a route-`none` family. A gap or an unknown value is `Descent::Undecided` and REFUSES (`Reason::DescentUndecided`): the
  store drops nothing. Pass `node`, the key whose copy this is: the signer's own or a named party's own `self` copy
  (`withdraws::keeps_copy`) answers `Keeps`. `kept_elsewhere` is yours, as `held` is: a record another section keeps (CC
  2.7.10: "a purge never drops bytes another section keeps"; a withdrawal's descent is bound the same) refuses
  (`Reason::KeptElsewhere`) for every act, and does not wait. Legal hold is NO route: pass it as `held`, and an erasure that
  would stand WAITS (`Hold::LegalHold`; record `erasure::LEGAL_HOLD_VIOLATION_ATTEMPT`,
  `hard_case:legal_hold_violation_attempt`, if it was asked to drop anyway). The other acts: `Act::Takedown(&notices)` (the
  ids `withdraws::taken_down` reads in force; the BYTES plane only, whatever the descent cell),
  `Act::StewardPurge(erasure::purge_counted(&root, &head, &signers, &reader))` (the head must be a bundle in force and the
  signers a strict majority of its holders; any plane).
- **A blob's naming row**: override `blob::FileRow::names_digest(&self, d)` so a statement whose `redacted_claim_keys`
  holds the digest names it (CC C18); the default is the row's own digest.
- **An in-room owner binding** names the key it owns, which is on no roster: present it as `AudienceRow::owned_key()` and the
  binding is placed in its room with that key within its audience (any other named outsider still refuses it).

## A key's own revocation that states a moment (0.9.1): what a host supplies

`SeatRow::revocation_bounded()` on the revocation row: whether it carries `revoked_after`. `SeatRow::held_first(end)` on any other
row: whether the reader's store held that row, by the statement the revoked key signed, before it held the revocation `end` (compare
the instants or the order at which the store first held each; equal is not first). A settled count is no part of this fact (0.10.1): the settled act stands by its own rule. A host that cannot tell answers `false`: the row then stands only
where the revocation has it in its past. Held first or in the past, the row's own instant must also be before the moment
(`SeatRow::revocation_spares(act, act_in_past)`: `instant < moment`; no instant stated: `act_in_past`). Leave both out and every act beside a revocation falls.

## The one chat of two persons (`one_chat`, 0.11.0): what the Server presents, and the function it stops keeping

Replaces the Server's own choice of which room of two is the chat (`pair_room`, `pair_with`, `settle_pair_races` and the stored `pair/{owner}/{other}` map: the lower room id winning a both-opened race,
the invitee's acceptance setting the pair). One kernel answer, a function of the rows held: `one_chat::chat(&c, &law, &spec, &a, &b, &facts)` for the two PERSONS' identity keys. Show the messages of
`rooms` (every room of two the two are or were in); write into `chat`, and where there is none into the first of `half` (lowest id first). A room in `open` can still displace the choice: show that the
chat may change when its rows arrive; `unread` says what each lacks.

Present: the founding row's `cohort_subkind` (`SeatRow::cohort_subkind`): `pair` in its FIRST version makes the room one of two (CC 3.2); another value is not one. `OneChatRow::pair_before` (required) is the HOST'S BRIDGE and not the Constitution's reading: for a room founded before that member existed, say whether your own record (the Server's `pair_with`) says it is of two; it is asked only where the founding row states no `cohort_subkind` at all. `SeatRow::asserted` is the founding row's own stated `asserted_at`; never an arrival or admission time (two stores would choose differently). In a private room give the voice of each person
(`Facts::voice(room, person, voice)`: the voice's first room key); leave it out and the room is unread and open, never out. Rebuild nothing: the answer is a function of the held rows, so two devices that hold
the same rows choose the same room in any order.

## The installer kind (`manifest::Kind::Installer`, 0.11.0): what a host presents

Present an `agent_files:installer:{platform}` row as a manifest row of `Kind::Installer` (target: the platform; `evidence_refs`: the two digests IN ORDER, the tree blob's first; `cites`: the manifest rows it cites). The blob fact of its tree blob is
`Blob::Held { files: Some(n), file_digest: Some(sha256 of the entry), .. }` (leave either `None` where you did not read it: the row then waits as for a blob not read; a blob that lists none or several has no one entry digest: state `files` and leave `file_digest` `None`, the row is refused by its count). `manifest::installer_form(row, &blob)` tells whether the second digest is the whole file's SHA-256 or a chunk manifest's; for a chunk manifest compare the JOINED bytes' SHA-256 with the entry's at arrival (`installer_arrived`'s `sha_matched`). An approval that cites nothing stands as shipped (the door refuses it before the kernel). A chunk's own length is not checked: each chunk is checked by its digest. Every `Blob::Held` construction names `files` (`None` for the other kinds).
**Replaces** whatever the host kept to tell an installer from an approval: the same call, `manifest::stands`, answers it. For the fetch of the installer's bytes present the installer row to `blob::may_offer` / `may_receive` as a file row
whose `installer_bytes_of(d)` says, for its own digest (the second of `evidence_refs`) and for each chunk of its chunk manifest (which the row also names through `names_digest`), the size the held and checked tree blob's one entry states, or `None` where that blob is not held yet:
the gate then answers `wait_tree_blob` and never goes ahead as undeclared. When the bytes arrive, `blob::installer_arrived(entry, length, sha_matched, chunked)` compares what you counted and hashed with the entry: a `Mismatch` means the bytes are no installer (do not serve or run them), the row still stands.

**One chat, rulings added (0.11.0).** A room of two in which a third person is seated now is no candidate (`OneChat::third`, still in `rooms`); a key whose person cannot be told counts as
possibly a third and puts the room in `open`. **While a room is in `open`, found no new room for the pair and accept no invitation into one** (a new room is founded last and would be the chat for good, so a
proof that is only slow would leave a lasting duplicate); write to `chat` meanwhile if there is one. In a room of two with exactly two voices the Server takes the second voice as the other person without waiting for
its proof (it knows whom the room is with, `pair_with`): state that voice in the facts (`Facts::voice(room, person, voice)`) as the person of `pair_with`; then the kernel and the Server agree and the everyday case never waits.
A third voice is stated only when proven. A room of two is read from the founding row's `cohort_subkind: pair`; `pair_before` is only the host's bridge for rooms founded before that existed.

## Does an agent act in a room under its owner's trace consent (`agent_consent`, 0.12): what a store and a screen supply

CC 4.5.4 "An agent acts in a room under its owner's trace consent", CC 3.3.1 `consent:community_trust`; the rules page is `models/causal_kernel/AGENT_CONSENT.md`. It reads no clock and no arrival order: rows and their causal past only.

**What to supply.** `agent_consent::AgentConsentRow`, beside `RefusedPeerRow` (so the family, the seat reads and the key reads you already present are the ones it uses). **Required, with no default**: `act_room()` (the room the row acts in), `act_verb()` (`accepts`, `withdraws`, `recants`, or `None`), `act_targets()` (what a withdrawal, a recant or an acceptance is of) and `grant_placed()` (a grant's `GrantPlace::Room(id)`, `Commons` or `Unstated`). Read from the traits you already have: `cites()`, `head()`, `subjects()`, `to()`, `cosigners()`. Optional: `grant_attested()`, `key_about()`, `identity_key()` and `agent_voice()` (your own fact of the agent's voice key; none means an identity row about any key but the signer's is bound). A row that leaves a fact unstated waits (family, room, head, a placement, a key row's subject) or gives no consent (no cites, no subjects); none of them reads as a row that acts. A row or a parent that is not held waits on the least one missing.

**What a store must make sure of.** Only the agent's OWN owner's grant counts. For a row to act, the store must hold, in the row's own causal past (its `names`), the agent's owner-binding (an `owner` offer of the agent's key, signed by the key and by its owner) and the grant, and the grant must have its node's owner-binding in ITS past. The node's owner (read in the grant's past) and the agent's owner (read in the row's past; for `may_act` over every row held) must be the same person; a device of that person counts. A grant of another person's node, or one whose node binding is not in its past, is `NoConsent::NotOwner`: no grant, and its revocations and regrants change nothing for this agent. The agent's own binding not held at all makes the answer wait on `Missing::Owner(agent key)`; held but no one owner reads (two owners, withdrawn, revoked, unaccepted) is `NotOwner` for every grant. Present the grant's `grant_attested()` (the node) too: without it the grant counts for nobody.

**Agents seated as members.** A key the rows know as an agent's (a registration that says agent, or an agent's voice in a private room, read from every row held) is bound whether it is seated as `agent` or as `member`; a `member` unseat of such a key is its removal too. Present `SeatRow::agent_registration` and the held records of the voice as for the other agent reads.

**A grant placed at a private room asks the owners in that room** (OWNERS.md; the Constitution's answer of 2026-12-24). A grant whose `placed` room is a private community (its founding row says `membership` private) asks both owners, the node's and the agent's, IN that room: the owner read over the bindings whose owner is a room key of a voice of that room (`seat::live_binding_in`, `seat::owner_at_rows_in`). A grant placed anywhere else, in the Commons or in a public room, asks the general owners (the person's bindings). The agent's owner is read once per class of the grant weighed. The store therefore hands over all the bindings of the agent's key and of the node's, the person's and each room key's, and the roster rows of the voices that own. A private room's class with no binding of the agent is `not_owner`, never a wait (a stranger can place a grant at any private room); `waits` on the agent's owner is only for an agent with no binding of any class. **The room must be the same object in two places:** the room a voice's founding row states (`SeatRow::room`) and the room an act states (`act_room`, and the grant's `placed`) must be the same `Obj`, so a store that knows a room only by its group id must say that id for both, as `Obj::Row`.

**Two calls.**
- `agent_consent::acts_under(&concluded, &law, &spec, &row_id) -> ActsUnder`: for a **store**, whether this row, signed by an agent's key, concludes. `Acts(grant)` (the least cited grant that stands): admit and serve it. `NotBound(why)` (a self room, no agent seat at the head the row names, or one of the exemptions): the consent rule does not apply; read the row by its other rules. `Nothing(why)` (`Revoked`, `NoGrant`, `NotNamed`, `GrantAuthor`, `PlacedElsewhere`): the row concludes nothing. `Waits(Missing)`: do not decide; the row, the fact or the agent's owner-binding is named, so ask again when it arrives.
- `agent_consent::may_act(&concluded, &law, &spec, &key, &room_id, &heads) -> MayAct`: for a **screen** or a node about to sign, whether this key may act in this room now, reading the roster at the heads you name. `Yes(grants)` with every grant that stands: show the agent's controls. `NotSeated`, or `Removed(unseat_row)` (a concluded unseat ended the seat; whether it is in force or lifted is the window's to say), `Revoked { party, row }` (the party that revoked and the revocation row, which the screen can name), `NoGrant`: do not offer them. `Waits(Missing)`: show nothing yet. It waits only on rows that matter to the agent (the roster rows at the heads, its owner-binding, the grants that count for it with their node bindings, their revocations); a gap in any other row is nobody's wait here, while `acts_under` waits on any row missing from the row's own past. Where several revocations are unanswered it names the least row id.

The two calls agree: a row that has every row held in its past and cites a grant acts exactly where `may_act` lists that grant. The reasons come in one order in both (read, seat, missing row or fact, revoked, no grant). An exemption is by FAMILY (`agent_consent::EXEMPT`, the registry's exact strings; a family not listed is bound), and an acceptance or a withdrawal by verb and by its target: its own seat, its own rows, a grant that names it. Build the `Concluded` set once per held set and ask as often as you like.

## The gather for a refused peer (`refused_peer_gather`, 0.12): what a store answers, and the loop it writes

`refused_peer::Reader` answers over every row held. A store cannot hand over every row for each arriving row, so the gather says, round by round, which few rows the answer needs, then runs that same reading over exactly those rows. **Its answer is the full reading's, always**, waits included. The rules are in the full reading and are not restated: the page is `models/causal_kernel/REFUSED_PEER_GATHER.md`.

**Changes to the full reading (0.12).** Line 5 is the text's: "a row named by a row the node holds whose signer the node knows". The node knows a key of its own person (its voices among them), a device of a contact of that person, a key seated now in a room its person is seated in, and a key of the host's trust set (`Facts::trusted`, empty by default: nobody). A row by any other key brings in nothing of the peer's, and the row waits for the row it names; so a fresh key no longer carries a refused person's post in. `Reader::knows(k)` decides one key; `Facts::voices` is a SET of voices per private room (`BTreeMap<room, BTreeSet<key>>`). Two methods are required on `RefusedPeerRow`: `roster_name()` (the name of the roster the row is on: the identity key of a self's or a voice's roster, the group id of a room, stated by the row beside `obj()` because a group id is not a row id) and `row_kinds()` (a change of a roster, a vote on one, both, or neither).

**The loop.**
```
let mut got = Got::new();                                    // keep `prepare`'s part until a row it read changes
loop {
    match step(&node, &row, concluded, &facts, &got, &law, &spec, prepared.as_ref()) {
        Gather::Done(take) => break take,                    // Taken | NotTaken(refusal) | Waits(..)
        Gather::Ask { questions, pasts } => {
            for q in questions { got.give(q, store.ask(q), store.unreadable(q)); }     // IsNamed: got.give_named(id, yes)
            for p in pasts { for (a, v) in store.in_past(p.row, p.others) { got.give_past(p.row, a, v); } }
        }
        Gather::Waits(x) => break wait_on(x),
    }
}
```
`prepare(node, facts, got, ..)` is the same loop for the node's part (the refusals in force and the keys of its person): it is the same for every arriving row, and `Prepared::rests_on` names the questions it rests on. `known(part, ..)` is a gather of its own for one part of the known set (`Person`, `Contacts`, `Room(group)`, `Trusted`) for a store that keeps the set as a table; `bytes_of`, `claim` and `yes` answer 1.4 and 1.5. The step is a pure function of its input: no state, the same `got` in any order gives the same answer, it never asks a question that is in `got`. An empty answer is an answer ("asked, none held"). No refusal held: one round. A row from someone never refused asks no past question, no `RoomRoster`, no `IsNamed`.

**The questions** (`refused_peer_gather::Question`, `#[non_exhaustive]`; one index lookup each; none returns a room's content). The store maps each to its families and columns:

| question | the rows | looked up by | asked when |
|---|---|---|---|
| `Refusals(node)` | `config:refused_peer`, `config:admission` about the node | family, subjects | first, always |
| `Row(id)` | that row | id | a row the reading must read is named and not given |
| `Ends(id)` | withdrawals of `id` | kind withdraw, target | a refusal, offer, acceptance or binding is read |
| `Owners(k)` | every owner-binding about `k`, a person's and a room key's; their acceptances come by `NamersIn` | scope owner, obj | `k` may be a node |
| `Seats(k)` | offers and unseats naming `k` on a self's or voice's roster | to, obj | `k` may be a device |
| `Roster(name)` | the roster rows of a self's or voice's roster, never content | roster name (the identity key) | a key's seat or removal there must be judged |
| `RoomRoster(group)` | the roster rows of a room (`group:roster`, `membership:*`), never content | the group id the row states | only for a row that may be from a refused peer, and the `Room` part |
| `NamersIn(id)` | the votes, receipts and replies on a change or binding: rows naming `id` under a wire role of `VOTE_ROLES` and of a wire family of `VOTE_FAMILIES` (both filtered inside the lookup) | role, family | for each roster change and binding read |
| `IsNamed(id)` | yes or no: does a held row whose signer the node knows name `id` | names, the known set | the arriving row only, only at line 5 |
| `KeyRows(k)` | key records and revocations of `k` | kind, key, succ_of | a line or a signer's standing reads them |
| `Contacts(k)` | owner-bindings the person `k` authors, addressed to someone | scope owner, to, for_key | the `Contacts` part only |

`IsNamed` is the store's join: it keeps the known set (the parts' union) and answers yes or no without walking rows that strangers can write; `touched_by` and `touched_by_part` say when to ask again.

**The contract on complete pasts.** A row the store GIVES has its past complete. `in_past(b, [a, ..])` is the store's exact answer for each `a`: `Yes` is a yes in spite of a gap; a `No` over a past with a gap is never given. The step asks it once, in one question per row, only where the row may be from a refused peer (and in `prepare`), for the pairs the rows' names leave open; a yes is added as ancestry beside what the rows name (`Graph::with_order`, which leaves `names()` as the row's own, and `cut::WithOrder` around your spec, which carries the pairs through every graph the seat's readings rebuild from the rows they are handed). **No row between two others is ever handed over**: the store answers `in_past` and nothing more. `Waits(row)` is for the arriving row alone; any `Waits` makes the row wait on the row it names. A store may keep a yes or a no between held rows, never a `Waits`. A row held whose signer is NOT proven is absent for every question. A row whose signer IS proven and whose past is not all held is not given: it is listed beside the answer it would have been in (`Got::give`'s `unreadable`: its id and its signers). It counts only where the key the question asks about signed it itself: for `Seats(K)`, `Owners(K)` and `KeyRows(K)` of the arriving row's signer, that row waits on it; for `Refusals(node)`, where the node or a key of its live owner signed it, every row waits on it; for every other question it is absent, which leaves the refusal or the seat standing and never the permissive answer.

**When to drop a kept answer.** For each landed or erased row, ask `touched_by(&question, &row)` of each kept answer (and `touched_by_part(&part, &row)` of each kept part of the known set): it may say yes too often, never no wrongly. Ask each question a landed row touches again, before giving the answers to the round: the answer is then that of the store as it stands at the last round. A kept `Prepared` is dropped when any row touches a question in `rests_on`. A past answer between two held rows never changes.

**What a wait names.** A wait on a room whose founding row is not held names its group id (the one the row states), not a row id.


## What is read once for a pass (`seat::RosterMemo`, 0.12.1): what a host with its own `CutSpec` returns

To judge a counted row the kernel reads the persons behind its voices, over the row's past, and judges every counted row there in the same way. What it reads of one exact set of
rows is kept in a `RosterMemo` for the pass, so it is read once. No answer depends on it: without a memo the answers are the same and take longer, and longer by a factor for each
person who joined the room.

- `seat::conclude`, `seat::for_reader` and `key_grant::concludes` make one themselves. A host that uses them has nothing to do.
- A host that concludes with `layers::conclude` and calls `seat::seat_rule` or `window::rule` from a rule of its own returns a memo from `CutSpec::roster_memo()`. The default is none, and the
  kernel then starts a new one for each reading.
- **Make a new memo whenever the law, the key view, the links, the held records, the trust root or `order()` may differ.** The memo is keyed by row ids alone. A host that concludes in steps, the key
  view from the first and the links from the second, makes one for each step.
- A `CutSpec` that wraps another forwards `roster_memo()`, as it forwards every other method. `cut::WithRosters` wraps a spec and gives it a memo; several questions over one conclusion may share it.
- Since 0.16.1 the memo also keeps which landings of a list's one-day changes stand and which of its counts are met. A `CutSpec` of a host's own that returns no memo from `roster_memo()` answers
  `CutSpec::landing_stands_in` as `SeatCut` does (`window::self_roster_stands` over `cut::WithRosters::new(self, memo)`); with the default the answers are the same, and the cost multiplies with every one-day change built on another.
- All the key grants of one mint may be asked over one set, the room's rows and all of them, in place of a set for each grant.

## Tips of a roster, and a key grant that names several heads (`seat`, 0.13.0; CC 2.7.8)

**`head()` must return every head a row names.** `SeatRow::head()` is the slice `refs.head` followed by `refs.further_heads`, as one set. Its default is empty. A key grant, an
audience's placement, an MLS Commit and every counted or lone act are read at the fold of all the heads `head()` returns (`members_at_row`, `members_at`); a host that returns
`refs.head` alone reads a row at one head, and a grant between two members who were admitted concurrently concludes nothing.

**Three items say what the record version states, for the comparison of tips.** Where a roster has several tips and the record versions in force at them differ in `consensus_protocol`,
`consensus_protocol_entrenched`, `policy` or `membership`, the roster is the members common to them until a version names the tips. Each of the three is read on the record row, the founding
record or a change of the record (a counted offer of scope `record` that states `consensus_protocol`):

| Item | Return | Meaning |
|---|---|---|
| `regime_entrenched()` | `Fact<bool>` | `Stated(b)`: the record states the flag. `Unstated`: it states none, and reads false. |
| `regime_policy()` | `Fact<&Word>` | `Stated(w)`: the record states a `policy`; `w` is any string that is equal exactly when two policy maps are equal, such as the hex of the SHA-256 of the member's canonical encoding. `Unstated`: the record carries none; it equals another absent one and nothing stated, a stated empty map included. |
| `regime_membership()` | `Fact<bool>` | `Stated(true)`: private. `Stated(false)`: public. `Unstated`: the record states none; a change of the record then has the founding record's, and a founding record reads public. |

- **The default of all three is `Fact::Unread`**: the host does not read the member. A fact the host does not give never makes two versions equal, so tips under two different record
  versions wait at their common members. Two tips under one record version are equal whatever the version leaves unread.
- Do not return the row's own `policy()`, the act's word, and do not return `private_room()` for `regime_membership()`: that reads the founding row only and cannot say it is unread.
- Answer `protocol_entrenched()` and `regime_entrenched()` both. `protocol_entrenched()` is the flag the version states: `Some(true)`, or `None` where it states none (`Some(false)` and `None` are one act). A version that names an entrenched head and does not return `Some(true)` concludes nothing, so a host that does not read the flag sees its changes of an entrenched room stop, which is the safe side.
- A host that answers all three from its rows gets the text's comparison; one that answers none gets the wait between record versions and no other change.

## The life of a halt (`accord_halt`, 0.16.0): what a node records and asks

CC 4.2.1, 4.2.1.1, 4.2.1.3; the rules page is `models/causal_kernel/ACCORD_HALT.md`. Verify reads the rows' bytes and statements and counts the elapsed time; the kernel says which halts stand.

- **Present** each `accord:invoke:constitutional` row held as a `HeldHalt` (its signer; `edge`: whether the node held a live acceptance edge when it admitted the row; `latch`: what the node
  recorded), and each `accord:lifecycle:confirmed` or `accord:lifecycle:active` row as a `LifecycleRow` (the halt its `refs.target` names, the bundles its `refs.head` names, the keys whose
  statements are held, `counted`: what the node recorded). Present no notify and no drill: they pause nothing. Present the charter's `halt_fuse_secs` on the bundle.
- **The drills owed (H12, H13).** Present each notify and drill row held as an `Invocation` (its kind, signer, `invocation_id`, `nonce`, `valid_until`, `seq`: the place in the order in which this node
  admitted rows, and `at`: the instant it admitted the row, in the unit of `valid_until`; the kernel reads no clock). `accord_halt::replayed(rows)` names the second rows: kept, and they change
  nothing (`accord_invocation_replayed`); never refuse one. `Halts::drill_less(rows)` names the holders of the bundles in force with no drill of their own key held. The 7 days from the genesis
  bundle's publication stay with the host. Record `seq` and `at` when the row is admitted and never change them.
- **Present every constitutional row held, each under its own row id.** Two rows that share an `invocation_id` or a nonce are two halts. Never rank them, keep one of them, join them, or clear a latch
  because another row came. The same holds for lifecycle rows: present each one held, with its own statements only.
- **Record.** After every accord row and every bundle admitted, and once at start, call `record()` and store what it says before the next one: each latch (elapsed 0, the fuse in force) and each row counted,
  with the elapsed time it names. Never recompute a stored fuse or a stored count.
- **Keep the record of a halt that lapsed or was resumed for as long as the row is held.** A held halt with no latch recorded latches when it is asked: a node that never applied it must, and a node that forgot it cannot be told
  from one that never did. A node that takes this reading over from a latch that kept no record may pause once more, for one fuse at most, for each such row held (side by side, not in a chain); a counted
  resumption that names the row prevents it.
- **Elapsed time** is a count no setting of the wall clock moves, carried across restarts. Time the node cannot account for counts as none.
- **Ask `paused()`** before every effectful act of an agent and before an admitted unit's effect, with the elapsed times of that moment. The agents act only where it is empty. No other
  code asks it: serving, storing, messages and audiences go on. Raising a deferral to a person is no effectful act.
- **A gathering screen** asks `count(row)`: `Short` wants more statements, `Waits` a bundle not held, `Replaced` means the holders sign again over the bundles in force.
- `HaltState::Waits` is no "no": keep the row and ask again when a bundle comes.

## A key's kind, by its place (0.18.0)

The rule (`models/causal_kernel/KEY_KIND.md`; the Constitution's ruling of 2026-12-31 UTC, CIRISConstitution#335, on CC 8.3.4, CC 2.4.1.1,
CC 2.6.1.7 and CC 3.2): a key is a machine's (a node's, an agent's) IN A PLACE where the row that gives it that place is the key's own
word that it is one, or has that word in its past. A row the key signs in that place is read with the place's kind. A word that the
placing row neither is nor has in its past changes nothing there, whenever it is held or signed later, and no end of a key is read for
its kind. It replaces "what any held record of the key states" (0.9 to 0.16) and the standing rule of 0.17.0.

**A key's own word** (`seat::word_of`): a `registered` record of the key that it signed and that states `node` or `agent`; the first
record of a list that states one; an owner-binding over the key that the key signed whose `SeatRow::target_kind()` is `node` or `agent`.
Present `target_kind()` on an owner-binding (the `{target_kind}` of the family name): `person` or none is no word. A row another key
signed over the key is no word of it. Only a row that concluded is a word.

**What a host asks.**
- `seat::kinds_at(&c, &law, &spec, row, key)` gives `(node, agent)` for the place that `row` gives `key`. **Where the kernel is given an
  `Identity` as a caller's fact** (a trust-root grant's, a manifest's `identity`), a machine's answer at the row that grants is `node`.
  The answer `(false, false)` there is not by itself a person's: a grant seldom has a record of its grantee in its past, so it answers
  the same for a machine whose word the grant does not name. State `user` or `accord_holder` only where it answers `(false, false)` AND
  every record of the key that is held says so. Where a held record of the key says `node` or `agent`, or the held records disagree,
  state no `user`: the grant then stands only on an owner's acceptance, and no recovery rests on it. This fact leans to the machine
  where a seat leans to the person, because a grant read as a person's asks no owner (`RootView::recovery_grant`). The price: a
  person who holds a grant loses its use by a later machine's word of their own key, until the root's holders grant anew. A producer
  ends the question: a grant to a machine names the machine's word, and then the grant's own past decides. This is to become a kernel
  answer, so that no host states it.
- `Seats::kinds_of(scope, obj, key)` and `Seats::placed(scope, obj, agent)` answer for a seat as it stands: a member whose seat is an
  agent's place is on the roster and in no count. A fact a host keeps of a seated key ("the subject is an agent") is read from these,
  never from a record of the key that is merely held.
- `seat::person_keys`, the voices of a count, `seat::live_owner`, `seat::founding_reading`, `seat::room_locked_in`,
  `agent_consent` and `mls` read the rule themselves: nothing to pass.
- **A key the room has seated as a machine signs there as itself.** `seat::machine_seated_in(rows, law, spec, room, key)` answers
  whether a row among `rows` has seated `key` in `room` as a machine: an `agent` seat, or a seat that the key's own word in its seating
  row's past makes a machine's place, whether or not that seat still stands. `rows` is the past of the row the key signs, as it
  concluded; hand it the past you hold for a row that is offered and not held yet, and the same call serves a held row. The kernel
  reads this itself wherever it reads a voice, an answer or a person's act in a room (a count, a lift, a receipt, a window, a duty
  holder's lone act and its receipt, a countersignature, a moderator election, and `seat::persons_over` with `seat::same_person`), so a host passes
  nothing there. A host asks it for what the kernel does not read through a voice: **a statement placed at the room that the key
  signs under a person's name is not that person's where this answers true**, at the door and wherever a held statement's voice is
  read again. A row the key signs as itself is the agent's own and goes on as before. It reads the rows given and nothing beside
  them, so the answer for a row never changes later.
  - **What a host shows.** The machine's seat that such a key holds is the key's own, an agent's or a node's seat in that room, and no
    seat of the person whose list names it (a member's seat it holds in a person's place is that person's): `Seats::placed(scope, room, false)` lists the holders in a machine's place, `Seats::kinds_of` says which
    kind. A roster for a reader is the persons and, beside them, those keys.
  - **`seat::persons_over` and `seat::same_person` change with it**: over a room, a key the room has seated as a machine is no key of
    the person whose list names it.
  - Since 0.19.0 the kernel reads it on every row of a room that it reads at all ("Who a key is in a room", below). The author of content stays the host's.
  - **Put no agent's or node's key on a person's device list**, its further keys included. A machine is its own identity, held by an owner-binding. Listed as a
    device by a row that names no record of it, it is a device of that person everywhere but in a room that has seated it as a machine.
- **A founding by a machine's key names the machine's word.** A host that founds a room with a node's or an agent's key names that
  key's first records in the founding row. A founding that leaves them out gives the key a person's place, so a room that a node's key
  founds alone concludes; with the record named it concludes nothing, as before (`KEY_KIND.md` 5f).
- `seat::agent_keys` is unchanged and is NOT a seat's kind: the keys with an `agent` word or an `agent` seat anywhere, which
  `withdraws::WithdrawRow::agent()` is filled from (CC 2.4.1.1 rule 5 needs the owner-binding in the target's own past besides).

**The scope of a seating row.** The signed bytes of an admission state no scope, so a host gives the row one (`member` or `agent`). Since 0.19.0 the kernel reads
the kind of a room's seat itself, whatever the host states ("Who a key is in a room", below). A removal states the scope of the seat it ends. The kernel
reads a lone removal against the seat the key holds at the head the removal names, whatever scope it states, so no word a key signs later lets one key
remove a person.

**The names of a list's next change.** `seat::next_change_names` gives, beside the tips and the answers, every first record of the list
that is held and is not in the tips' past. Name them all: a list with several first records is read from every one that a row's past
holds, and a change that names only a first record that says `agent` reads an agent's list. Never take "the first record of least id" for
the head yourself.

**What a producer owes.** A row that gives a machine its place names the machine's word: the admission that seats an agent, the
founding record or roster row that lists a node, the list change that adds a machine's key. Without it the entry gives a person's place
(or, for a node listed in an `infrastructure` founding, concludes nothing).

**What it costs** (the Constitution's words, shortened): a machine whose rows never carry its word reads as a person's, as a fresh `user`
key does; a key can read as a person's in one room and a machine's in another; a key seated as a person's whose word turns up later
keeps that seat until the room removes it.

**Host caches.** An owner answer no longer changes when a later record of the OWNER's key arrives, unless that record is in the past of
the binding or of the owner's `user` record (a `user` record that has the key's machine word in its own past is no registration).
`refused_peer_gather::touched_by(Seats(owner_key), row)` still says yes to every record of the owner's key, which is more than is needed
and is safe. Drop a kept reading of a person's keys or of a count when a row that PLACES a key arrives (an addition to the list, an
admission), as before.

## Who a key is in a room (0.19.0)

The rule (`models/causal_kernel/KEY_IN_ROOM.md`; CIRISConstitution#335): in a room, on a row of it, a key signs as nobody (it ended itself, or the row names an author that the
key may not say), else as the machine it is where a row in that row's past has seated it there as one, else as the person whose list names it, else as itself. It is read at the past
of the row the key signs, and nowhere else. One function of the kernel answers it for a count, a vote on a row of its own, a leaving, an acceptance, the taking back of a row, a
lone act and its receipt, a window, an election, a grant placed at the room, and the call group. A host passes two facts.

- **`SeatRow::author`, on every row that names one.** The identity the row is signed as: the wire's `iss`, and on a resignation its `member`. Until 0.18.0 it was read on
  owner-bindings alone. A row whose named author is not who its signer signs as there is kept, and is nobody's: no voice, no act, no leaving.
  **State it also where it is the signing key itself** (0.19.1). Older rows are signed so by every device. The kernel reads such a row of a key that a person's list has as the
  person's, unless the key had an identity of its own (a first record that it signed as itself: a person's, an agent's or a node's): then it is that identity's. 0.19.0 read it as nobody's, so a host on 0.19.0 states
  `None` there; take that out with 0.19.1. What you hold decides where the row's past says nothing, so give the kernel the lists and the first records of the key as for any row.
  A row that names a person is read by that person's list alone, an act and (from 0.20.0) a vote alike, so leave no other person's list out of the rows for it. `None` says
  nothing, and the row is read by its signer alone, as before.
- **`SeatRow::cosigner_author(key)`, on a counted row** (0.20.0): whom that cosigner signs as, the `iss` of its own statement over the row. Default `None`: the signature is read by
  the lists of keys, as before, and then a key that two persons' lists hold is no voice. Stated, the signature is the named person's voice where that person's list has the
  key. One key is at most one voice of one answer of a count, whichever persons its rows name. State it on a row whose bytes name an author; on a counted row (several statements over one payload) state `None`, and read a
  statement whose `iss` is not its key's with `seat::Persons::statement_voice`, as now.
- **`SeatRow::held_kinds(key)`, on a row that seats a key in a room** (an admission, or the founding record for each key it lists). `Some((node, agent))`: what the FIRST RECORDS of
  that key that you hold say, all together: `node` and `agent` are true only where EVERY one of them says node or agent, and say which was said. `Some((false, false))` where one of
  them says neither: the key is a person's. `None` where you hold no first record of it. The kernel reads it only where the row's own past holds no first record of the key (a
  silent row: producers wrote admissions of agents so before 0.18.0); otherwise the row's own past decides. So fill it for every seating row, and take out what you wrote for the
  silent row in 0.18.0.

What changes for a host:

- **The scope you state for a seating row may stay as it is.** `agent` stated for a key whose records are a person's is read as a member's seat, and `member` stated for a key whose
  every first record says `agent` as an agent's. Where nothing says what the key is, the stated scope stands.
- **A device that the room has seated as a machine** need not be left out of a person's devices any more: the call group reads it.
- **Who a Commit will read as seated** is `mls::seated_before(&c, &law, &spec, &room, &heads, &names)`, before the Commit is a row: `heads` the roster heads it will name, `names` the
  ids of every other row it will name. Its past is those rows and what lies under them. It gives the persons and the agents by name, or `Wait` with the least id that is not
  held. It reads no instant and no suite: which device of a person has a live vouch is `mls::members_for_commit`'s, once the Commit is placed. A plan asks it again for each
  smaller past it tries.
- **A leaving is the person's from any live device, wherever it is read.** Name the head of the leaver's own device list in the leaving (`refs.also.voice`): the kernel reads whose
  device signed it from the leaving's own past.
- **The ballots a count is taken of** are `window::unwithdrawn_in(&c, &law, &spec, answers, &words, says)`, for a host that shows them or names them in a landing: a ballot is taken
  back from any live device of its voter. `window::unwithdrawn` matches the signing key alone, and disagrees with the kernel's own count where a second device took a ballot back.
- **A removal from a person's list of keys** ends that list's own keys and nobody else's, and no seat of a room: a seat that names the removed device stays the person's, who votes
  and leaves under their other devices. Seats are still named by the key their row names: `Seats::holders`, `Seats::roster` and `seat::members_at` answer the removed device's key.
  Whose it is, is `seat::Persons::over(&rows, law, spec, Some(&room), kv).member(&key)`, the person's first key. Give it the room: with `None` it answers by the list as it
  stands now, the key itself. So a host that looks for a person's seat among the keys of a roster compares `member(key)` with the person, and not the key with
  `seat::person_keys`, which holds live keys alone.
- **`seat::Links::with`** takes every row of a list held outside the set, the removals included: a removal is read for no key it removes, and the next addition names it as its head.
  A host that left the removals out takes that filter away, or a device added after a removal is not linked to its person.
- **The author of content** is the host's: a statement placed at a room that a key signs under a person's name is not that person's where `seat::machine_seated_in` answers true
  over the statement's own past. A removed device's content stays its person's ("An eviction ends authority and not authorship", CC 2.6.1.7).

## Emergency relief and lasting settings (`mesh_config`): what a node hands in and asks

CC 4.2.1; the rules page is `models/causal_kernel/MESH_CONFIG.md`. The host verifies each row's statements; the kernel says which rows stand.

- **Present** each `mesh_config:{key}` row held as a `mesh_config::Row`: its root (an index into the lineages), form, key, integer `value`, the bundles `refs.head` names, `asserted_at`; a durable row with the keys
  whose statements are held; an emergency row with its one signer (`author`) and its `valid_until`. Present a root as a `Lineage`: its `Root`, its reader, and `accepted`: whether an acceptance edge the node reads accepts it now.
- **Hand in** `now` in the unit of `valid_until`, the node owner's own defaults (else the registry's, `mesh_config::REGISTRY`), and the keys this node holds a consumer processor for.
- **Ask** `Mesh::setting(key)` before reading a key's value: the most restrictive value that stands across the roots, else the owner's default, and `taken`. Report a relief as taken only where `taken` is true.
  `Mesh::states()` gives each row's state. A key outside the registry is `State::Refused`: refuse it at admission, and keep a registry key.
- A relief ends at its `valid_until` with no further row: ask again with a later `now`. The signer cell of the family is undecided (rules page, Asked 1): the kernel reads the statements you verified.

## Public rooms (`public_rooms`): what a host presents and asks

CC 3.2, CC 4.4.3.4, CC 4.4.3.6, CC 5.1; the rules page is `models/causal_kernel/PUBLIC_ROOMS.md`. The eight questions of that page were answered by the Constitution session on 2027-01-01 (CIRISConstitution#338). Until a host passes the facts below, a room reads as its roster's (`Reading::Roster`): every answer is what it was.

- **Two new methods on `AudienceRow`, each with a default that reads as before.** `declared_membership()` is the `membership` a version of a community's record states (`None`: states none, which reads public seating); `declared_subkind()` is the `cohort_subkind` it states (`None`: states none, which reads `Roster`). They are read by `public_rooms::version_of` and by nothing else. (The second is not named `cohort_subkind`: `SeatRow` has that method, and a row type that is both would be ambiguous.)
- **Ask `public_rooms::reads(founding, later)` once for a room**, with the FOUNDING version and its later versions, and keep the answer. `Reading::Anyone` (the founding record states `cohort_subkind: public`) or `Reading::Roster`. A later version's subkind or membership concludes nothing, so a host may pass `&[]`. `Err(DeclarationRefusal::PrivateRefused)`: the founding record states `membership: private` and `cohort_subkind: public`, and is refused, `membership_private_refused`; treat the room as nobody's. The kind of a record (`Kind`) is the host's fact, read from the record as `seat` reads it. Ask `declaration(rec, founding)` for each version a node is offered: `Refused`, `ConcludesNothing` (a later version that states another membership or another subkind) or `Stands`.
- **A request for a row is asked in two steps.** Place the row as before (`audience::place`), then ask `serves(roster, owner_of_node, held)` of the node the reader asked: only a node whose OWNER is on the roster serves (`held` is not read: a node that is not a member's and has read the row serves nobody). Then `ask_row(reading, room, held, &Asker { key, owner, person }, node_serves)`, where `held` is `Some((&row, &placed))` for a row the node holds and `None` for one it does not (`may_read` is `ask_row` for a held row). The answer: `Read::OnAsk` for any row placed in a public room (content, roster, votes, removals), `Read::ByAudience` as before for every other row, `Read::No(why)`. A report filed privately with a duty holder is placed at `self` and is no row of the room. Nothing is pushed differently: `copy::route` is unchanged, and a node whose owner has not joined is offered nothing.
- **The two refusals of a request, by the text's names (CC 3.2).** Each is a refusal of the REQUEST, and neither refuses a row. A node outside the roster answers `NotRead::NotAMembersNode`, token `public_room_not_a_member_node` ("A node outside the roster serves the room's rows to nobody"). A member's node asked for a row that is not placed in the room answers `NotRead::PublicRoomRowNotPlaced`, token `public_room_row_not_placed`, and "gives the same answer for a row it does not hold": a row unplaced, placed elsewhere, or not held, asked by one outside its audience, is answered the one way, so pass `held: None` for a row the node does not hold and never answer it otherwise. An asker who is in the audience of a row placed elsewhere reads it as before. A room read by its roster keeps `NotRead::NotPlaced` (`not_placed`) and `NotRead::NotAudience` (`not_audience`). **Renamed since 0.19:** the tokens `not_a_member_node` and `not_placed` of a public room are the two above.
- **The joiner rule, at the admission door (`seat`).** The seat rule asks it; the host does not ask `acceptance_counts` beside the walk. In a room whose FIRST record states `cohort_subkind: public`, a joiner's acceptance counts only from a key on a node with a live federation-scope owner-binding (CC 4.4.3.6). `seat::public_consent` is the one place it is asked, of `public_rooms::acceptance_counts`; it is read where an acceptance is judged (`widening_enabled`, `proposal_state`, and the seat rule's widening arm: the reason is `Refusal::AcceptanceUnannounced`, token `membership_acceptance_unannounced`, beside `membership_acceptance_unresolved`, `_mismatch` and `_withdrawn`; renamed from `AcceptanceNotCounted`, `acceptance_not_counted`). An acceptance that is not counted is KEPT: its row concludes and is never refused (CC 2.7.3), and the widening that cites it concludes nothing and where the joiner's signature on an admission is read (the member seat and the agent seat both). A room's own founders are not asked. **What a host passes:** implement `CutSpec::joiner_nodes(&self, key)`, the nodes the joiner's key has an occurrence on that hold an owner-binding, each as a `JoinerNode`: whether the binding is live (`seat::live_owner`), whether it is an owner binding (`audience::is_owner_binding`), and where `audience::place` puts it (`Some(Placement::Commons)` is federation scope). The default states none, so in a public room no key is known and no acceptance counts (fail closed); a room that is not public never asks it. A wrapper of a spec delegates it (`WithOrder`, `WithRosters` do). **What changes for a host:** a public room's admissions need the answer above, and nothing else does; every other room reads as before.
- **The founding refusals (`seat::founding_reading`).** The seat rule asks `public_rooms::declaration`: a founding record that states `membership: private` with `cohort_subkind: public` is refused whole, `FoundingRefusal::MembershipPrivateRefused` (`membership_private_refused`), and seats nobody; a later version of a community's record (scope `record`) that states another `cohort_subkind` than the first version's concludes nothing, `FoundingRefusal::SubkindAfterFounding` (`cohort_subkind_after_founding`: the text names no token for a version that "concludes nothing"; this one is ours). The host presents what a row states through `SeatRow::private_room` (founding row) and `SeatRow::cohort_subkind` (any version; the doc now says so). The other refusals of `public_rooms::declaration` (an infrastructure community or a designated body that declares `private`, `membership_not_a_community`) are not read by the seat rule yet.
- **The listing.** Pass the room's `community:listing` rows as `Listing` (its id, the ids it `supersedes`, whether its signer held the duty when it signed, whether it is withdrawn) and the `regard:*` rows as `Regard` (signer, positive, withdrawn, whether the family is `regard:room`, whether `audience::place` puts it at federation scope, the ids it names). `live_listings` gives every live listing: two that neither supersedes both stand, and a later listing that names both settles them. `listing_shown(.., trust)` gives the live listings a reader is shown: each only through a regard by a key of the reader's trust set for that very row. The trust set is the host's (`trust`).
- **Items and replies.** `is_item(room, row, &placed, signer_on_roster)`; `reply_shown(author, trust, &rosters_of_rooms_the_reader_reads)`.
- **A stream.** `viewer_link(reading, node_is_members, leg)`: a viewer's link is its own request to a member's node, answered downstream (`ServedDown`); the viewer's media and a relay of its frames are `Closed`. A viewer is granted no key: `key_grant::concludes` is unchanged and refuses a recipient with no seat. `publisher_allowed(reading, publisher_on_roster)` (`av_binding_publisher_not_member`), `leave_forces_rotation(reading, Leaver::Viewer | Leaver::Member)`: a viewer's leaving forces none, a member's removal does.
- **Holding claims.** `holding(reading, holder_owner_on_roster)`: a public room's claim is placed at federation scope (`Placement::Commons`), any other room's at the room's scope; it counts only from a node whose owner is on the roster. Place the claim row at the scope the answer names, and count it only where `counts` is true.
- **The seat.** `age::public_seat(reading, &held, &facts, &own)` answers `Seat::Open` or `Seat::BandNotAdult`: the seat is open where the person's band reads `adult` on their own node, at any level, so their own declaration is enough; "any `adult` entry" is not the rule (the text: "only where their band reads `adult` (CC 3.4.11), and their own declaration is enough", CC 3.4.13). It ASKS `age::public_seat_ok`, which asks `age::band_of`, and works no band out. Ten cases state it (`tests/fixtures/age.json`, the question `public_seat`): nothing on record, no; own `adult`, yes; own minor then own `adult`, yes; own `adult` then own minor, no; own `16_17`, no; a provider's minor and own `adult`, no; a provider's `adult` and own minor, no; a provider's `adult`, yes; a provider's minor the subject withdrew and own `adult`, no; a guardian's binding standing and own `adult`, no. The answer is a REPORT: the node signs no acceptance and reports `public_seat_band_not_adult` (`Seat::token`) to that person's own surface alone, and tells no other node; it refuses no row (CC 2.7.3). **The duty seat's bar is a different, stricter rule** and is unchanged: `age::bars_duty_seat` reads every minor entry held, and only an assured `adult` entry lifts it, so the two differ. **Renamed since 0.19:** `public_rooms::public_seat(reading, &own_entries)`, `AgeEntry`, `NoSeat` and the token `public_seat_no_adult_entry` are gone. How a guardian speaks for a ward with several guardians is not read here (the minors step).
- **No other answer changes.** `audience::place`, `audience::receives`, `copy::route`, `key_grant::concludes` and `content::answers` are unchanged. In `seat`, only a public room's admission and founding answer differently (above); every room that is not public answers as before.

## Age bands and guardians (`age`, 0.20.0): what a node hands in and asks

CC 3.2, CC 3.4.11, CC 3.4.13; the rules page is `models/causal_kernel/AGE_BANDS.md`, the model `age.py`. **A band stays with its person.** Every reading of an age entry is made on the person's own node, and no function reads the entry of another
person: a host that asks `age::band_of` for a person whose own node it is not holds no entry and reads none. What a node reads of another person is the statements a row carries. **No count and no lock reads an age entry**, and the crate's counts, locks and windows do not call `age`.

What a host states (each has a default that reads as before: no assessor, a key is its own person, no binding):

- **`age::Facts::is_assessor(key)`**: the key holds the duty `assure:age` under a root the node trusts. No row says it. Default `false`: no witness entry counts, so only the person's own declarations read.
- **`age::Facts::person_of(key)`**: whose person a key is (the one person map, `consent::person_over`). Default: the key itself. The self rung has one signer, the person, whichever device signed.
- **`age::Facts::ward_stands(person)`**: a guardian's binding stands over the person; while one does, the person's own `adult` raises nothing. `age::binding_stands` reads it from the bindings. Default `false`.
- **`seat::SeatRow::registrant_in_minor_band()`**: on a person's registration row (`user_registration`), whether this node places that person in a minor band (`age::placed_minor`). Answer it on the person's own node only, and `false` on every other. An owner whose registration says so
  counts for nothing, at every scope (issue #105; the owner reading of `seat`). Default `false`: as before. The refusal's name is not in the text; `age::Refusal::OwnerInMinorBand` is provisional.
- The rows: `age::Entry` (an age entry: id, signer, subject, level, band, `at`), `age::Withdrawal` (a withdrawal, or a recant: read as its author's), `age::Held` (both, the node's own). A level or a band a row states badly (`self` as a level of an assured entry, a word that is no band) is no entry: do not pass it.
  The coarse token `minor` is read as `under_13` (`Band::parse`). No entry ends by its own date; do not pass an end.
- For guardians, per ward: the `age::Binding`s (the owner-bindings over the ward: the ward's own statement that its person is placed in a minor band, the guardian's own statement that it is an adult at the provider level, the standing guardians of its past who agree, a `supersedes`, and the guardians the seat
  reading holds live in the binding's own past); the guardians the seat reading holds live now (`Seats::holders`); the court's attestations (`age::Attest`).
- The statements are made on the signer's own node: the ward's key states "minor" only where `age::placed_minor` of its person holds (a self-declared band is enough); the guardian's key states "adult" only where `age::guardian_states_adult` holds (the provider level; the government level for a high-impact power:
  export of the child's data, irreversible or financial actions, consenting on the child's behalf, unlocking A3 or A4 capabilities).
- For a court's order the table reads the child's band: on the child's own node that is `age::reading(age::band_of(..))`; **on any other node which band it is, the text does not say** (the rules page, "Asked" 1), so `guardians_of`, `order_admitted` and `contested` take it as `table`.
- For the gate: the level the content's rating asks (`age::Level`), and the class (`age::Class`).
- For a node that carries a person: the persons it carries (`announce_ok`, `must_withdraw`), and whether a federation-scope binding stands now.

What a host asks, each on the node the doc names: `band_of`, `reading`, `placed_minor`, `assured_level` (the person's own node); `owner_qualifies_own` (the owner's own node; the kernel's reading is `Seats::owner_qualifies`, on any node); `announce_ok`, `must_withdraw` (the node that carries the person);
`guardian_admitted`, `guardians_of`, `order_admitted`, `contested`, `power_admitted`, `protective_ok`, `public_speech_ok` (by the statements, on any node); `guardian_states_adult` (the guardian's own node); `guardianship_counts`, `guardian_required`, `may_operate` (the ward's own node);
`cosigners`, `cosigned` (the ward's own node, before it places an act of the person at community scope); `public_seat_ok` and `public_seat` (the asking node's own person: the seat is open where their band reads `adult`; their own declaration is enough); `gate_open` (the reader's own node); `bars_duty_seat` (the person's own node, for a duty seat it is about to accept);
`served_row_ok` (any node). A refusal is a `Refusal` with an `as_str` token.

**Not built in the crate: the statement on an acceptance of a duty seat** (the steward's decision; the Constitution session's answer of 2027-01-01 on CIRISConstitution#338). Whoever accepts a conferred or elected duty seat states that they are an adult: one member of the acceptance, and no band; an acceptance without it takes
no seat; a founding record is no acceptance and states nothing; a count reads the member in the row and no age row. The seat rule would ask, for an acceptance of a conferred or elected duty seat, "does the row carry the member?", and conclude nothing where it does not. That changes how stored rows read, so it comes with the re-pin of the
tables, and the name of the member and of the refusal come with the `rc26` text. `age::acceptance_takes_seat` is the question with its place held. A node whose person is barred (`bars_duty_seat`) signs no such acceptance.

Three points stay open and are not decided here: which band a node other than the minor's own reads for a court order's table; the guardian's statement in a private room, where a roster seats voices; and, with several guardians, whose word a guardian needs to speak for the ward in a public room (`public_speech_ok` takes any one standing guardian).

## A count that one person's key alone met (`seat::Seats::single`, issue #226): what a host passes

CC 2.6.1.7 ("An eviction ends authority and not authorship"): "One count is read as a single act and needs the eviction to reach it. It is the count in which no
voice but the ended key's is counted, whether it was met at once or landed after a window." `PERSONS_AND_DEVICES.md` R3d has the rule, the Constitution session's
answers of 2027-01-01 and the scenes; `check_single_act.py` is the model.

Where a person's key came off their list, and that key alone (no other person's voice) met a count, and the removal neither has the count's row in its past nor
names it in `trusted_through` (or names a row that has it in its past), the row has no authority, and the rows built on it (it in their past) are read as without
it. A second key of the same person on the row keeps it. The counts are an admission, a removal, a change of a room's policy, its end, a duty's conferral or
withdrawal, an act of an affiliation's officers, and a family's admission that landed after its window (the proposer's voice alone). Never a founding record, and
never a change of a person's own list of keys.

What the reading asks of a host:
- **Nothing new on a row.** It reads the facts the seats already read: the person's list, the removals that landed, `trusted_through`, the row's past.
- **The reader.** The answer is per reader. `Seats::new(c, law, spec, Some(&own))` reads the reader's own rows as an acknowledgement: a row of the reader's key that is the
  row, or has it in its past and not the removal, keeps it (answer 3). A host that reads for no reader passes `None` and keeps nothing by it. Only the reader's concluded
  rows are read here.
- **The answer.** `Seats::single()` is the set of the rows (indices into the concluded set) read as single acts without authority; they are in `Seats::stale()` too,
  with the rows built on them. A host that hides a row a reader's `stale` holds already hides these. This changes who is seated in a room only where a removed device alone had
  met a count: a lone founder who let somebody in, the one officer of an affiliation, a family's lone admission. A host that presents the removal with the rows
  it keeps in `trusted_through` (the producer's duty, R3c) sees no change for them.
- **Not read:** a key's own revocation (the key view reads it on the count's voices).

## A withdrawal goes where its target went (`audience::audiences_owing`, issue #181): what a host passes

A request in a private room to take a key off a voice's list names that key (`AudienceRow::named`) and is placed while the key is a member at the request's head. Its
withdrawal (`AudienceRow::is_withdrawal`) may name what its target names, as the target was placed, whether the key left the roster before or after the withdrawal; and
it is owed to everyone the request is owed to (the key it names and its nodes), as the withdrawals of answers were. A target that was refused, or is not held, gives
the withdrawal nothing to name. No new fact: a host that already presents `is_withdrawal` and `removal_target` gets both, in `audiences` and `audiences_owing`.
A withdrawal of any row that names a key its target names, and that was refused `named_outside_audience` before, is placed now. Delivery only.

## What a statement under a key's own reference speaks for (`seat::Persons::statement_voice`, `statement_voice_at`, issue #228): what a host sees change

CC 2.6.1.7: "A producer MUST NOT sign any other statement under such a key's own reference. A reader that holds one reads it as it reads a statement of the key signed as the
identity. Where the key had an identity of its own before it was bound, what it signs under that identity speaks for that identity alone. It gives no authority in anything the
person has a seat in." The answer is now the function that reads a row of a room naming its signing key (`KEY_IN_ROOM.md` 2a, rule 1), over the statement row's own past. What you
see change, for `iss == kid`:
- a key that one person's list has: `SpeaksFor(that person)`, where it was `SeatedKeySignsAsItself`;
- the same with a first record of its own in the row's past: `SpeaksFor(the key itself)`;
- a key that two other persons' lists have: `SeatedKeySignsAsItself` (it was `NoVoice`); on one of its two rows, `OwnRow` (it was `NoVoice`);
and for `iss != kid`, a key that two persons' lists have, signing as one of them: `SpeaksFor(iss)` where it was `NoVoice`. A revoked key, an agent's key and an evicted first key stay
`NoVoice`; a key signing as an identity it is not a key of stays `KidNotOfIss`. `SeatedKeySignsAsItself` now means only the two-lists case. Where you match this answer in two
places, match it in both. The rows you hold beyond the statement row's past are not read (`statement_voice_at` reads the row's own past); hand them over as the past only if you
want them read. A counted row's cosigners are read by `SeatRow::cosigner_author` through the same function, so the two agree.
## A dropped row offered again (`erasure::offered_again`): what a node hands in and asks

A node is offered a row, by a peer, a producer or a replay, while it holds a record that the row or its bytes were dropped.
Ask one function at every such door instead of reading the records at each:
`erasure::offered_again(file_with_bytes, has_bytes, &records, own)` answers `Again::Drop` (do not keep the row: a deletion duty
and no verdict on the row or its signer), `Again::KeepWithoutBytes` (keep the row, and never serve or store its bytes:
`purge_tombstoned`) or `Again::Keep`. The rules: `models/causal_kernel/OFFERED_AGAIN.md`.

- **Hand in** `file_with_bytes` (no longer read: pass what you had; the signature is unchanged),
  `has_bytes` (the row has a blob, in-row bytes or disclosures a cut reaches), `own` (this node is the signer's own) and the
  records: `Record::Withdrawn(descent)` for each admitted withdrawal of the row (`may_erase` with `Act::Withdraws` answered
  `Erase`; the descent is `erasure::descent_of(family)`), `Record::Tombstone(plane, notice)` for each standing tombstone
  (`Plane::Bytes` for a takedown that `withdraws::taken_down` reads in force; `Plane::Statement` for a steward purge that
  `erasure::purge_counted` counts), and `Record::Lift(notice)` for a counted reversal. The answer does not depend on the order.
- **A purge's reversal** has no kernel answer yet: state a purge tombstone only while it is not reversed, or state its `Lift`.
- **Every row that goes whole is dropped** where a record dropped its whole row: a row of any family whose `descends_on_withdrawal`
  cell says the row goes (`Descent::Row`), or a purge tombstone that reaches the statement, not files only (derived by the
  Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it, #328). It is a duty and no verdict: the
  row is not refused as wrong, and its withdrawal or tombstone stands in its place. Two holders with the same records answer the
  same, whatever order the records came in. A holder that has the tombstone and not yet its reversal does not keep the row; after
  the reversal (`Record::Lift(notice)`, whether it came before or after the tombstone) it keeps it. A row that is no file row used
  to be kept with its bytes cut: it is now dropped where its whole row went.
- **Not read here:** legal hold (it freezes what the node holds, not what it is offered) and a node's own eviction of a
  stranger's row (CC 5.2: never a refusal, and no record).

## One row's shape by family (`signers::{location_door, score_door, ownership_door}`): what a door asks

A door that reads one row alone asks these instead of its own checks. Each answers `Ok` or a `ShapeRefusal`; `as_str` is the
crate's own name except `text_token()`, which gives the text's. Rules: `models/causal_kernel/ROW_SHAPE.md`. The key that signs is
`signers::may_sign`'s, as before.

- **A location proof** (`location_door(cell_id, stated, author, iss, sub)`): the `cell_id` is 15 lower-case hexadecimal characters
  and an H3 cell (the kernel decodes it), `cell_resolution` is stated, at most 7 (`hard_case:location_proof_resolution_violation`),
  and the cell's own; the attester, the author and the subject are one name.
- **A capacity score** (`score_door(family, is_score, signers, subjects, cites_grant)`): of a `capacity:*` family, no signer is
  one of the subjects, and the row names a grant in `refs.also.cites`. Whether that grant is held and live is `consent_state`'s.
- **The ownership family and a root's grant** (`ownership_door(family, row_type, purpose, dimension, cohort_scope)`): the family
  takes `delegates_to`, `supersedes` and `withdraws` only; `owner_binding` is the purpose of that family alone, and its
  `delegates_to` rows carry it; a grant of dimension `trust:confers:v1` states `cohort_scope` `federation`.
- A host that serves `edition2_payload_invalid` for these today may keep the token and ask the door for the reason.

## Which occurrence holds a session (`session::holder`): what a host hands in and asks

Key the `session:*` rows by `(community_id, session_id)` and ask, of one key's rows and `now` (milliseconds),
`session::holder(&rows, now)`: `Holder::Holder { key, claim, place }`, `Holder::Unclaimed` (nobody acts; there is no weak
claim) or `Holder::Waits(ids)` (a renewal names a row not held). Rules: `models/causal_kernel/SESSION_HOLDER.md`.

- **Implement `SessionRow`** over the row: its id, the signer (the claiming occurrence), the occurrence it is about
  (`attested_key_id`), whether it states `community_id`, `session_id` and `claimed_at`, `claimed_at`, `valid_until`,
  `held_since` and the row it supersedes. The lease bound (86,400 s), the renewal's place and the order of claims are the
  kernel's: a host reads none of them.
- **A row that is no claim** (a missing member, no `valid_until`, another occurrence's, a lease out of the window) is in the
  answer's favour of no one; `session::folded` says which and why (`session_claim_out_of_window`,
  `session_renewal_mismatch`, for the door that refuses the row at admission).
- **Not here:** when to claim or renew, what a store keeps of a dropped claim, and the clock rule at the emitter's door.
## A direct link, and a dialled node (`link`): what a host states and asks

Rules page: `models/causal_kernel/DIRECT_LINK.md`; model `link.py`; scene file `tests/fixtures/link.json`. Each answer has two readings: a **wait** names the rows not yet held (ask again when they arrive), a **no** is final until a row about the same thing changes. Do not turn a wait into a no, or a no into a wait.

**May this node show the peer its address, and may the link go direct** (Edge's `may_go_direct`, Persist's `may_show_address`).
- Ask `link::may_show_address` for this end, and `link::may_go_direct(mine, theirs)` for the link. The link goes direct only where both ends say yes; the peer's end is the peer's node's answer, which you state (`None`: not stated, a wait).
- State: the yes your person gave, if any (`YesGiven::Person` for a contact's acceptance or a room of two, `YesGiven::Room` for allowing a room's members by name; it is a fact on the person's devices, no row: state it only where this device holds the acceptance row, or has its own person's word from another device of that person; what the other person's node says counts none, and until one of the two holds you state `YesGiven::No` and the address is not shown, the link staying on its forwarder (derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it, #328; DIRECT_LINK.md D2a)); whether the peer is a node of your own person (`seat::live_owner` with the persons reading); for a room yes, whether the peer's seat still stands; the contact reading (`contact_end::contact`); the refusal reading (`refused_peer`'s `Yes`).
- A refusal is read first and ends the yes. A yes for a room ends with the peer's seat unless the two are contacts. Sharing a room is no yes (`copy::between`'s `SharedRoom` is a different question).
- Do not read a yes from an owner-binding addressed to the peer or from a route row: the text says the yes is no row. Where you do today, that is a difference from the text (DIRECT_LINK.md, 2.2).

**Does this node answer for this identity key** (A24): `link::answers_for`. State the four readings named in `AnswersFacts`. `CannotSay` concludes nothing (deliver nothing, say nothing); `Waits` names the rows; `No` is final.

**Which room a room key is in** (A25): ask `audience::key_room_of_records` with the `room` of each held record of the key. `RecordNotHeld` is a wait for the record.

**A dialled node** (A60, B40, B41).
- Before the seal: `link::dial_before_seal` with the code's node key, the fact that the plain hello names it, and the key record and route row that crossed (None until they arrive). `Proceeds { keyed_to }`: key the link to that node and to no other. `Refused(r)`: close the link with `r.as_str()` (the text's token) and store nothing. `Waits`: hold until the handshake deadline; a wait never refuses.
- After the seal, only where `link::owner_step(kind)` is true (a `user` code): `link::owner_rows` with the code's identity key and node key and the owner's key record and binding voices. `Admitted`, `Refused(r)` (a token) or `Waits`.
- The number of rows a stranger may hand in is yours (your resource limit); the text gives none. A full bucket puts a row back and refuses no one.

**Which rows a stranger needs to admit a route row** (F38): `link::admission_set` with the route row in force (`route::in_force`), the held rows (what each names and who signed it), the key records of each key, and the set the receiver holds. `Admission::Set { order, lacks }`: send `order`; a set with lacks is not whole, so wait. `Cyclic` is final. The size bound is yours: over it, refuse the whole set and never truncate.
## File bytes (`blob`): what a host asks and what it states

CC 3.1.3.3, CC 3.1.3.4, CC 6.1.5.3; the rules page is `models/causal_kernel/FILE_BYTES.md`. Four questions that a host decided alone are now answered here, each by one function, beside `blob::may_offer` and `blob::may_receive`. The kernel signs nothing, fetches nothing and reads no clock: it says what is due, and the host does it.

- **Does a file row carry its bytes rightly** (Persist, at the door): `blob::carries_bytes_rule(size, bytes)`. `bytes` is `None` where the row has no `bytes` member, else `CarriedBytes { len, matches_digest }`; the host hashes the member and states whether its SHA-256 equals the row's `digest`. A file of at most `blob::SMALL_FILE_MAX_BYTES` (16,384) MUST carry them and a larger one MUST NOT; the length must equal `size`. The answer is `BytesRule::Ok` or `BytesRule::Refused(BytesRefusal::Edition2PayloadInvalid)`, whose `as_str` is the text's token `edition2_payload_invalid`. Do not ask it for the row of a chunked file (it names a stream and has no digest): the text is not settled there (question 2 of the page). `blob::is_small(size)` is the one reading of the bound; the gate that answers `bytes_in_row` asks it too.
- **Which receipt this node signs for a held file row** (Persist, when it drafts its own custody report): `blob::receipt_due(row, files, held_under, copy, seating, digest, rd)`. State `copy` (`CopyHeld`: `NoCopy`, `Unverified`, `Verified`, `Cut`) and `seating` (`public_rooms::seating_of` of the row's room; `None` where the row is in no room). The answers: `ReceiptDue::Sign(ReportState::Here, key)` once the bytes verify and `custody_for` allows; `Sign(ReportState::None, key)` where the node cut the bytes or holds no copy (also for a row that is withdrawn, taken down or lapsed); `Wait(Pending::Row(x))` (`wait_row`) where the row waits on a row not held, `Wait(Pending::CustodyNotForAudience)` (`custody_not_for_audience`) where the bytes came under no row of the audience, `Wait(Pending::NeedsConsent)`, `BytesUnverified` where the digest is not yet checked; `Nothing(word)` where the row is no row for the node (`withdrawn`, `taken_down`, `lapsed`, `not_audience`, `unplaced`). `key` is `SignedUnder::NodeKey` at a clear scope and `SignedUnder::RoomKey(room)` in a private room: the host signs the report under that key and hands a private room's receipt to the holder of the room key. A wait is asked again when its row lands or its fact changes; it is never a refusal.
- **Which held file rows this node still owes a pull for** (Persist's `owed_files`, Edge's `owed_blobs`): `blob::pulls_owed(rows, custody, holders, rd)` asks `blob::pull_owed` of each held file row and lists the ids owed, ascending. State for each row `PullFacts { size, whole, allowed, within_budget }`: the row's `size`; the bytes are held whole and verify; the row's cohort is on the node's allow list (CC 6.1.5.3, the owner's `cohorts`); and the pull is within the node's own budget (a byte or count limit, a battery: the host's resource, the kernel reads only the fact). `holders` are the keys the node signs its own custody reports under (its node key, and the room key in a private room). Each row's own answer is `pull_owed`: `Owed::Owed`; `Owed::Wait(PullWait::Row(x))` (a row not held) or `Owed::Wait(PullWait::OverBudget)`: waits, asked again when the row lands or the budget allows; `Owed::Not(why)`: a final no (`bytes_in_row`, the route's word, `not_in_allow_list`, `bytes_whole`, `dropped_by_none`). A row that waits is not listed and is no refusal.
- **The node's own drop**: `blob::held_none(custody, digest, holders, scope, room)` is the least id of the node's own `none` that ends an earlier `here` of the same holder and that no later `here` lifts, beside `held_here`. A `none` with no `here` before it is "no copy" and drops nothing (as built, the text does not say; question 1 of the page).
- **What the host still decides**: whether the bytes verify; which cohorts the node serves (its class and the owner's allow list); the budget and the order in which rows share it; how the bytes are fetched, and the placement of a large audience; the signature and the instant of a report.
## What a node hands and takes on the key plane (`key_plane`): what a host presents and asks

CC 5.2, CC 5.4.6, CC 2.4, CC 3.3.6.4, CC 2.6.1.10, CC 2.6.1.11; the rules page is `models/causal_kernel/KEY_PLANE.md` (group G3 of `EDGE_PATH.md`). Nothing changes until a host asks: `copy::Readings::required` is still a closure the host hands in, and every existing answer is what it was. The crate gives no refusal token here: a wait is a wait, and a row that is not required waits on a pull.

- **Ask `required_identities(node, &SeatReadings)` once for the node and keep the answer** (`Required { people, keys, holds }`; `required_identities(node, &readings, holds)` takes what the peer holds, which a host MUST state: pass `PeerHolds::Unknown` where it does not know what the peer holds (every revocation is then required of it, as before KEY_PLANE.md K3), or `PeerHolds::Keys(set)` with the keys of which the peer holds the key's record, a row the key signed, or a row that names it, so that a revocation moves unasked only to a peer that holds the key it revokes): itself, its live owner, the person its key acts for and the person its owner acts for, and those persons' live keys and nodes. The facts are answers of the seat readings: `owner_of` is `seat::live_owner`, `person` is the `audience::PersonsOf` the host already passes to `route`, `nodes_of` is `seat::nodes_of`. Ask again when a row of an owner-binding, a roster or a key's end is stored (the reads of `copy::route` name them). Then fill `Readings::required` with `&|row| key_plane::required_row(row, &req)`: the hold decision of `copy::route` and the offer below read one required set, and a host no longer keeps its own.
- **Whether a key-plane row moves unasked, offered or applied: `moves_unasked(row, &placed, peer, &req, asked)`.** `placed` is `audience::place` of the row. `peer` is `Peer::ServeSeat` for a serve seat, else `Peer::Other`. `req` is the required set of the node the row is OFFERED TO when you send, and your own when you APPLY a row you took from an automatic `Have`. `asked`: the peer asked for this row (a pull, not a diff). The answers: `Moves(basis)`: send it (or apply it); `NotRequired`: a key-plane row placed for everyone that names none of the identities: do not send it unasked and do not apply it from an automatic `Have`, and it is no refusal: it comes again when `req` grows, when the peer asks, or (for a revocation, never refused here) at once; `ByAudience(_)`: not this answer's, ask `copy::route`; `Wait(x)`: the placement waits on row `x`, ask again when it arrives; `WaitBundle`: the row states no `cohort_scope` and waits on a genesis bundle that names it (CC 2.6.1.4: a key record or an occurrence may state none): it is NOT placed for everyone, and Edge's reading of such a row as "everyone" is a difference from the text; `Unplaced(word)`: the word of `audience::Refusal::as_str`, or `undecided`. A host that keeps a row it did not apply (Edge keeps the bytes, bounded) is a host's resource and stays its own.
- **The signer joins: `signer_joins(row, &req)`.** Ask it for each row that moved (offered, or taken), and add the identities it returns, in order, to `req.keys`; then ask `RowsAbout` for them so that the rows that prove each key are handed or taken. The list is whole and ordered (signer first, then the parties a row names where it names one of the people); cut it to your own bound (Edge's `MAX_SIGNERS`) and say so where you do. `moved_closure(rows, placed, peer, &req, asked)` does the loop for a set of rows held: every row that moves brings its signer, and every row is asked again until none changes; the answer is the same in every arrival order, so a host may use it where it holds skipped rows, in place of its own re-release.
- **What is handed first on a new link: `first_frame(&held)`.** Present what the store holds of the three types: each genesis bundle (`Held::Bundle { id, counts, prev, cites }`: `counts` is `Root::counted(id).is_ok()`; `cites` are the rows it cites under `refs.also.cites`, each with its shape, a key record, a seat's binding or other) and each row (`Held::Row { id, family, names }`, the accord family rows; a row of another family is left out). The answer is the list in rank order (`Handed { id, kind, rank }`) and what was left out with the reason. Cut it yourself to your count or byte bound at the first group that does not fit: rank 0 (the counted bundles, then the halts) must never be dropped for a rank 1 item. Hand every counted bundle, not the first only, where your peers' stores take it (that Edge hands the first bundle only is its release rule, and ends with it). What crossed to a peer before on a link is your memory, not this answer. A bundle held short of its count is `LeftOut::Uncounted`: it is handed as pending by the store's own rule, not here. The rank and the order are Persist's, as built: the text gives the set and not the order (open question 9 of the page).
- **Which persons' device lists this store lacks: `lists_missing(&persons)`.** For each person the store has a row of, present `PersonList { person, claim, owed, named, held, key_wait }`: `claim` is whether the node holds a row signed as the person (one of their devices) that it may receive by name (a row addressed to it, a room it is in); a public row alone is no claim. `owed` is `seat::device_list_owed(c, law, spec, person, received)` over the rows held, with `received` those rows: the receiver asks the function the sender asks, so the two cannot disagree. `named` is the ids the owed rows name (`Held::lacks`), `held` what the store holds, `key_wait` the held rows of the list that wait on a key or a record. The answer, in person order: the ids to ask for (`lacks`) and the rows that wait on a key (`waiting`: nothing to ask, they are here). A person with neither is not listed.
- **Which held rows want a disclosure set: `wants_disclosure_set(&SetFacts)`.** The row commits to a blind digest (`blind`, read from the row), no set is held, a withdrawal admitted against it (`copy::withdrawn_by`: `Ok(true)`, `Ok(false)`, or `Err(Wait)` for one that cannot be read yet), a tombstone, its placement (`audience::place`), and whether its audience names this node (`audience::receives`). `Wants`: ask the holders for the set. Every other answer is a reason not to: `NotBlind`, `HasSet`, `Withdrawn`, `Tombstoned`, `SelfOrFamily`, `NotAudience`. `Wait` and `WaitBundle`: ask again when the row arrives.
- **Facts a host states, and bounds that stay its own.** Every fact above is an answer of a function the crate already has, stated by the host. A count or byte limit of a buffer, the number of signers taken, the cut of a frame, and the time of any retry are the host's resources, and no function here reads a clock or the order rows arrived in.
- **No other answer changes.** `copy::route`, `audience::place`, `audience::receives`, `seat::device_list_owed`, `root::Root::counted` and `blind::admits` are unchanged.
## The mailbox (`mailbox`): who may hold a sealed envelope for a peer that is away, for how long, and from whom

CC 5.4.6 item 6 and "Who carries what"; the rules page is `models/causal_kernel/MAILBOX.md`. It answers the host's lines C31, C32, C33 and C38 of `EDGE_PATH.md`. Each is one function; the host asks it and does what it says.

- **May this node hold an envelope for this recipient.** `mailbox::may_hold(&facts, &node, &scope)`, with `Scope::Federation` (only a serve seat with an announced owner) or `Scope::Room(room)` (one of the two member-owned always-on nodes the room's own replication consent names; a serve seat as last resort where no member owns an always-on node). `Answer::Yes { last_resort }`: hold it; where `last_resort` is true the client tells the user that delivery then needs both ends awake within two hours. `Answer::Wait(_)`: a row is not yet held, or the room's consent names more than two; hold nothing yet and ask again when a row arrives. `Answer::No(_)`: refuse it; `Refusal::as_str` is the text's token where the text has one (`serve_seat_owner_unannounced`), else the page's word. A phone is never a mailbox, whatever else is true.
- **The facts (`mailbox::Facts`), each a kernel answer the host already has or a fact of a row it verified.** `seat`: the node is named in `serve_nodes` of the bundle in force. `announced_owner`: `seat::live_owner` of the node, where its owner-binding stands at federation scope. `class`: the `device_class` of the node's own occurrence at `self`, or `None` where no such row is held (the text reads that as `server`). `members`: `seat::live_holders` of the room. `nodes_of`: `seat::nodes_of` of a person. `named`: whether the room's own `consent:replication` grant names the node (`consent::peer_set` of the room's key), `Naming::Waits` where `consent::waits` is not empty. Where a host keeps a flag of its own for any of these (an "owned" flag, an opt-out, a preferred peer), that flag is no fact here: state the answer of the kernel's function instead.
- **Until when.** `mailbox::hold_secs(ttl_secs)` is the number of seconds to hold an envelope with that term: the shorter of the term and `RENDEZVOUS_MAILBOX_RETENTION_SECS` (7,200). `held_until(received, ttl_secs)` is the instant, and `held_at(now, received, ttl_secs)` says whether it is still held: before that instant, and no longer at it. Instants are seconds; a host that counts milliseconds divides, and does not keep a retention of its own: a host setting above 7,200 seconds is not the text's.
- **What a peer may hand in.** `mailbox::may_hand_in(&standing, kind)`, with `standing` from `copy::between` of the sender and the peer and `kind` the flag the host gives the envelope (the kernel never opens it). From a stranger only the sealed asks and answers cross (a device-join request, a contact request and its acceptance, an invitation and its answer, a group key wrap); a scoped body, a room body and a live stream's chunk are refused `Refusal::StrangerScopedBody`. From a peer that has said yes, any kind. The hop count of an envelope is the host's: the text states none.
- **To which peers a sender hands an envelope to hold.** `mailbox::forwarders_for(&facts, &peers, &scope, kind, direct)` over the peers the host offers, each with its standing; each answer is `may_hand_to`'s: the peer may hold (above) and the standing lets the kind cross. While a direct link to the recipient stands, no scoped body is handed to a forwarder (`Refusal::DirectLinkStands`). The answer is in the text's order (`mailbox::rank_of`): a consented contact, then a peer of no standing, a serve seat last (the direct link to the recipient, where one stands, is used before any of them); the host follows it. Every always-on member-owned node the room's consent places holds the mailbox: there is no cap of two.
- **Not decided here, and the host's:** the bytes and counts a buffer holds and what it does when full, rate limits, whether a node is awake, and whether an envelope was collected. They are resources of the host and are stated by it.

## Four facts a host must now state (`RouteRow::{waits, genesis_pair, identity}`, `CustodyRow::lapsed`): the release after 0.20.0

Four methods had a default and are required now, so the compiler asks every adapter for them. A default let an adapter compile that never
presents a removal of a device as `Kind::Evicts`: its `route::in_force` then goes on naming the address of a device its person removed.

- `RouteRow::waits()`: on an eviction whose conclusion the self roster's lane cannot tell yet, the row it waits on; `None` on every other row.
- `RouteRow::genesis_pair()`: on an eviction, true where its `identity_key_id` equals its `occurrence_key_id`; false on every other row.
- `RouteRow::identity()`: on a binding, the identity it is an occurrence of (its `identity_key_id`); `None` is read as the evicted genesis
  identity, the safe side.
- `CustodyRow::lapsed()`: the caller's instant is more than 72 hours after the report's own instant. Only `blob::live_holders` reads it; no
  gate does. An adapter that never asks `live_holders` may answer false.

With these, check that the adapter presents `identity:occurrence_revocation` as `Kind::Evicts` and loads it for the route: a row presented
as `Kind::Other` ends nothing.
## The relays of the Anonymous Tier (`onion`): what Edge asks and what it states

Edge decides today which nodes relay for the tier (`relay_decision`, `on_relays`, `is_relay`, `hop_key_valid`, `pick_route`,
`enable_anonymous_mode`); Persist's `ask/relay.rs` lists referral candidates. Each of those is one function of `onion`, and the
rules page is `models/causal_kernel/RELAYS.md`, each rule with the sentence of the text. The kernel has no clock, hashes nothing
and compares no bytes: what it is given below, the host states.

| Ask | Function | The answer means |
|---|---|---|
| is this hop key valid | `onion::hop_key_valid(Option<HopKey>)` | `Valid`; `Absent` (no key: not yet capable, not placed); `Refused(r)`: `r.as_str()` is `onion_hop_ml_kem_768_reuse` or `onion_hop_x25519_reuse`, and the node carries no valid hop key |
| may this node be a relay for the period | `onion::placed(&Node)` | `Relay`; `Not(why)`; `Wait(row)`, ask again when the row is held. `reports` are a serve seat's: `seat_opted_out`, `seat_without_hop_key`, independent of each other |
| does this node relay packets now | `onion::relays_now(hop, seat, setting, device)` | `Ok`, or `NotNow::{NoValidHopKey, OptedOut, DevicePolicy}`; the hop key first, a seat always after it |
| who is dealt to each layer | `onion::deal(period, &[Listed])` | three sets, at most one relay for each owner; `withheld` are the relays left out for that rule |
| the candidates of a walk | `onion::walk`, `onion::guards`, `onion::cover_exit` | sets: the host draws uniformly and keeps its guard. `guards` says the layer each candidate is dealt to; `walk`, asked with the kept guard, answers the guard alone for its layer and the candidates of the two other layers for the two other hops |
| may anonymous mode be enabled | `onion::availability(&Deal, answering)` | `unavailable` is `None`, or `Floor` then `Liveness`; the counts are the client's |
| a transit identity whose route is this row (A55) | `onion::transit_route` | `Is`, `IsNot`, or a wait (the route's row, or records that disagree) |
| a node listed for referral (E47) | `onion::referral_listed` | the route in force and announced; that the node offers relay and reports a free slot are Edge's live facts |
| what the exit may hand the store | `onion::exit_accepts` | `Store`, `Refused` (`federation_rendezvous_key_not_an_identity`), `NotUsed` (a `rendezvous:route` row whose node holds no serve seat), `Nothing` (a cover packet) |

**Facts to state.** The route row in force is `route::in_force`'s answer (with the pin for a seat), never read again; whether that
row is announced (its scope is not `self`); the hop key's two reuse facts (each half equal to a half of another key of the node:
the transit pair, the row's `encryption_pubkeys`, the transport x25519 and ed25519, the signer's pinned keys); the opt-out marker;
whether the node is in anonymous mode; its owner, `seat::live_owner`; whether the owner's lineage is the one the owner accepted;
the owner's setting and the device (Wi-Fi, charging, metered: `constants.tsv`, `phone_relay_default`); for each relay its rank for
the period (the host hashes: SHA-256 over the 25 bytes of `onion::LAYER_DEAL_TAG` (`ciris:onion:layer-deal:v1`), then the key id as
its UTF-8 bytes, then the period as eight bytes, big-endian; the rank is the first eight bytes of the digest as a big-endian
number), whether it answers (the sender's own probes) and whether its owner is old enough (`constants.tsv` has no row for a least
age: until it has, state every owner as old enough; `walk` never stops for want of an age); the period as a number
(`onion::period_of(unix_seconds)`, `unix_seconds / 3600`, 3,600 s from 1970-01-01T00:00:00Z).

**What changes for Edge.** The deal has no steward cap (the text: "there is no steward cap on who relays"); a set naming two
relays of one owner is no longer refused whole: the relay of lower rank stays; a seat's two reports are both given; owner age is
a filter of the walk's other hops, not a leg of who is a relay. Three points were answered by the
Constitution's session (2027-01-02, CIRISConstitution#338; the steward may overturn them, #328), each the one place in the crate to
change: which relay of an owner stays (`onion::owner_keeps`: the lowest rank for the period), the period and the hash (`onion::period_of`,
`onion::LAYER_DEAL_TAG`; the layers are dealt in turn, `onion::layer_of`), and the least owner age (no constant exists: the host's
`aged` fact states every owner).
- **An agent's deputy act, in each of the three rooms** (`models/causal_kernel/DEPUTY_ACT.md`, "An agent as a deputy"). In an ordinary room, a private room and a public room the host passes the same things. The edge is a duty-scoped offer by M (`Conf::Seat`) whose `under()` names M's seat row; the agent's own key signs the acceptance; the agent's act is signed by that key and names the edge, the acceptance, the agent's own record and owner-binding, and fills `under_edge()` from `refs.also.under`. Three things to know: (1) where the agent's key is also on a person's device list, its own record must be among the rows the act names, or the key is read as the person's device and the act is the person's; (2) the act is in force on the seat the edge hangs from (`act_in_force`, `keep_counts`, `item_state` read the delegator), so no standing of the agent's own need exist; (3) in a public room the host states facts (`joiner_nodes`) only for a key that takes a seat; a deputy's key that takes none needs none, and a `CutSpec` that wraps another must delegate `joiner_nodes`. In a private room the agent's act names its edge in `refs.also.under` and no owner-binding: that is a node's row.

## What a person owes, and which key is owed which epoch (`epoch::grants_owed`, `owed::owed`): what a host hands in and asks

Rules: `models/causal_kernel/OWED.md`. Lines B53 (Edge) and E52 (Persist) of `EDGE_PATH.md`.

**Which epochs is a live key owed (Edge's `voice_room` and `grant_key`).** Implement `OwedGrant` (an `EpochGrant` that also gives
`asserted_at` and whether the row `waits` on a row not held) over every held grant row of the room, whoever signed it, concluded or
not. State the voices seated in the room with their live keys (`VoiceKeys`, read through `seat::person_keys`), the archive mode
(`Archive::RotateForward` is the default) and `now`. Ask
`epoch::grants_owed(&rows, &room, &minter, &roster, &targets, archive, now)`. For each (voice, key) asked, in that order, each once:
`KeyOwed::Owed(epochs)` (ascending; wrap each to the key), or `KeyOwed::Nothing(why)`. `Why::as_str` gives the text's tokens
`key_grant_recipient_not_seat` and `key_grant_key_not_of_voice`, and the crate's words `minter`, `no_mint`, `holds`, `waits`,
`rotation_first`, `no_earlier`. Also `rotate` (a rotation of the current mint is due: mint the next epoch, `epoch::next_epoch`, to
every live key first), `current` and `waits` (rows to read again).

- A key is owed an epoch its voice holds, and the current epoch where no rotation is due. It is owed no epoch it holds, and none whose
  row waits. It is owed none past the archive window (30 days, `EPOCH_KEY_RETENTION_MS`) except the current.
- **Host's own, not the kernel's:** at most 256 grants in a pass (no row of the constants table bounds it), the record of grants sent
  and not yet read (they are no row), the wrap and its bytes, and the counting of waits.
- Drop Edge's extra epoch for a key held "in the earlier shape", and its grant of the current epoch when a rotation is due (the text
  says the minter rotates first).

**What a person owes (Persist's `owed_by`).** Build `owed::Facts` (the person's live devices, the places a live binding is addressed
to, the occurrence rows held, the mints to ask about, and the ids `seat::device_list_owed` gave) and ask `owed::owed(&facts)`: one
`Owed` with `device_list`, `bindings`, `occurrences` and `epoch_grants`. State also the person's live nodes (`seat::nodes_of`), the contacts the person has accepted and the bindings held: a binding of each node is owed to each accepted contact, a later node's as an earlier one's. Sign each `occurrences.owed` row (the person signs; `with` is the device
whose own voice the row waits for). Wait on `occurrences.waits`. Do each `epoch_grants[..].answer` as above.

- **Stays the host's:** an owner binding for each node to each accepted contact, the seal of an invitation, and the count of a voice's
  room keys against the person's devices (each device chooses whether to make a room key). Persist's `OwedAct::AddressedBinding`,
  `InvitationSeal` and `RoomSeat` stay Persist's read; the text does not rule them.
- Not read: a holder's forward (the text says MAY), and a scheduled rotation (no schedule is stated).
- The acceptances owed for duty seats are another lane's; `owed::Owed` is where their part is added.

## An agent with several keys (`seat::agent_keys_at_row`): what a host states

Rules page: `models/causal_kernel/AGENT_KEYS.md`; model `seat.py` over `agent_keys.py`; scene file `tests/fixtures/agent_keys.json`. An owner adds a further key to its agent by one row, and ends it by another; an agent's row of an added key counts as the agent's only where the add stands in that row's own past.

**A host that states none of the facts below compiles and reads as before**: every method has a default, and with no add among the rows nothing new is read.

- **`SeatRow::agent_add`**: on the owner's `identity:occurrence` row that states the class `agent`: `AgentAdd { agent, key, class_agent, own, binding, head, until }`: the agent's identity (its first key), the added key, whether the row states the class `agent`, whether the added key made its own verified statement over the same payload, the owner-binding it names, the first key record it names in `refs.head`, and the end of the term it states (`valid_until`). Default `None`.
- **`SeatRow::agent_evict`**: on the owner's `identity:occurrence_revocation` of an added key: `AgentEvict { agent, key, trusted_through }`. Default `None`.
- **`SeatRow::key_end_through`**: on a revocation of a key (the agent's first key or an added key) that names the rows it holds good in `trusted_through`: the key and those rows. Default `None`. Whoever revokes an agent's first key names the binding (or a row that has it in its past) there, or the added keys fall with it.
- **`SeatRow::agent_cosigned`** and **`SeatRow::stated_until`**: on an owner-binding, the agent's own statement (its cosignature), and the instant it states for its own end. The agent as the binding's signer or among `cosigners()` is read without the first. Defaults `false` and `None`: an add under a binding with no cosign of the agent waits.
- **`CutSpec::held_agent_ends`**: the rows the reader holds beside a row's own past that end an added key (an eviction, the withdrawal of its binding, a revocation that names rows): an end there that does not reach the row takes its authority. Default none: an end counts only in the row's own past.
- **The instant of a row** is `SeatRow::asserted`: a term (the add's, the binding's) is read against the instant the row states, and for "now" against the instant the caller hands to `agent_live`.

What to ask: `seat::agent_keys_at_row(law, rows, a, rid, person)` says which keys count as agent `a` at row `rid`; `seat::agent_counts` whose a row of an added key is (`Agent(a)`, `No`, or `Wait(row)`: a row that decides it is named and not held; waiting is never counting); `seat::agent_live(law, rows, key, now, person)` the adds that stand now (give content only to a live key; none where two agents hold the key); `seat::agent_first_live`. The seat readings (`Seats`, a lone act of a duty holder, a deputy's act, a conferred seat's acceptance) ask the same function: a host states the rows and asks the seat as before.

**Where the owner withdraws the binding and binds the agent again, every added key has to be added again**, or the agent's other places stop without a visible reason. An end of the agent's first key that does not reach the binding ends the binding and with it every added key.

**The persons read an added key at the row asked about** (`Persons::of_row` is given the row): an end the reader holds beside it (`CutSpec::held_agent_ends`) that names the row in `trusted_through` holds it good, as the model answers.

Not decided here: what a host does with an added key's content (it is given to a live key only), the order of two adds that do not know of each other (both are named), and a former owner's rows after a change of owner (part 3 of the page).
## The name a producer writes for a key (`seat::name_for`, CIRISKernel#241): what a host asks before it writes a founder or a duty holder

A room names a person by the first key of their list, and a producer MUST name them so (CC 3.3.6.4, CC 4.5.4). A host does not read a list itself: it asks
`seat::name_for(&concluded, &law, &spec, &key) -> seat::Name<Key>` over the rows it holds, the same reading the kernel reads a seat by, and writes what comes back.
`Name::Named(k)`: write `k`, which is the key itself where it is a first key, is on no list, or was taken off its list, and the first key of the list that gave it a person's
place otherwise. `Name::Wait`: a held row that adds the key to a person's list does not conclude yet; write nothing until it does. `Name::CannotSay`: two persons' lists have the key;
the rows do not say, and the host asks its person. A seat that names a further key is read as its person's all the same (`KEY_IN_ROOM.md` 13); the answer here is for what the host writes.

## Which keys are a person's, read for a reader (`seat::person_keys_for`, `Persons::over_read`): what a host states

CC 3.3.6.4: "A node acknowledges a change of a key roster once it is in force for that node"; a change that names an earlier head "moves no reader that has acknowledged a later bind". The rules page is `models/causal_kernel/READER_KEYS.md`.

- **The fact a host states**: the reader's key, `reader: Option<&R::Key>`, the last argument of `seat::person_keys_for(c, law, spec, person, place, reader)` and of `Persons::over_read(c, law, spec, obj, kv, place, reader)`. It is the key whose own signed rows acknowledge the changes in their past (the same key `Seats::new` takes as `own`). The default is `None`: the answer is then `seat::person_keys`' of today, exactly (`person_keys` is `person_keys_for` with `None`). Nothing to compile changes for a host that states none.
- **Which stored answers change**: none for a host that states no reader. For a host that states a reader, a key a change adds to a list stops being the person's when that change is void for the reader by its line (it names an earlier head and the reader has acknowledged a later one), and a key that change removes stays. A reader with no rows of its own, or none that acknowledge a later change, reads the answer of today.
- **The one reading**: the changes void for a reader are `seat::reader_void` (the one the roster for a reader, `seat::for_reader`, asks too). A place that maps a key to a person for a reader's own surface asks `person_keys_for` or `Persons::over_read`, no second function; `tests/one_reading.rs` lists every caller of `person_keys(` that states no reader, with its reason.
- **Counts are not read for a reader.** Whose acknowledgements read a key's person in a count of a room is a question for the Constitution (`READER_KEYS.md`, "Asked"); a count reads the lists one way for every reader until it is answered.

## Which route is in force, placement by placement, and what a reader dials (`route::in_force_at`, `candidates`, `may_try`)

Rules page: `models/causal_kernel/ROUTE_PLACEMENT.md`; model `route_place.py` over `route_row.scan`; scene file `tests/fixtures/route_place.json`; CC 3.3.6.2. **`route::in_force` is unchanged**: it reads every route row of a key together, as before, and rows already stored read as they did. Nothing to compile changes: four methods of `RouteRow` are new and have defaults.

- **What a host states** (each a method of `RouteRow`, default none): `placement()`, the row's `cohort_scope` with its `community_id` or `family_id` and its `for_key_id`, as one string the host makes of the three and compares by equality (`None` where the row states no `cohort_scope`: it is placed nowhere, and the three functions below do not read it; `in_force` still does); `destination()` (the `transport_destination` it states); `beside()` (the keys stated beside it); `stated_at()` (its instant). A host that states none gets `in_force`'s answers alone.
- **The route at one placement:** `route::in_force_at(&rows, &key, key_state, place)`: `Answer::InForce(row)`, `Answer::Contested(rows)`, `Answer::Undecided(row)` (the row to hold; ask again when it arrives) or `Answer::None`. A seat has no placement: ask `in_force` with the pin.
- **A reader's candidates:** `route::candidates(&rows, &key, key_state, pin, &past)` gives the whole list: one `Candidate { destination, beside, rows, at }` for the rows that state one destination and the same keys beside it, the latest stated instant first, for the placements the reader holds rows of (`route::placements`). The host's loop is its own: *try `list[0]`, `list[1]`, … and stop after four; the next attempt begins with the candidates not yet tried* (the host remembers which it tried; the kernel keeps no count). Where the list is empty and a route is undecided or contested, ask `route::may_try(&rows, &key, key_state, pin, &past)`: the rows the reader MAY still dial, under their own name (they are not in force; the handshake proves the key and puts none in force), in the same order and to the same limit, without any row a held eviction may end. Until a route is in force the reader seals nothing to the node ahead of a handshake.
- **A relay's transit pair and hop key** are read from its row at `federation` alone: give `onion` the answer of `in_force_at(.., "federation")` (its placement string) as its route leg (`onion::route_state`); a seat's from its binding (`in_force` with the pin). `onion` reads no route row and no placement itself.
- **A node that changes its route** replaces or withdraws its row at every placement where it has one; until that reaches a reader, the old route is in force there.

**A file row that is not in its room's content (CIRISConstitution#348, derived).** `copy::Readings` has a new field, `in_content`. For a room's file rows present them to `content::answers` (as content rows of the members) and state `&|id| content::in_content(&answers, id)`; a row whose signer has no seat at the head it names is then no row its bytes are held under: `receipt_due` says `Wait(Pending::Row(id))`, `pull_owed` a wait, the offer and receive gates a wait on that row; ask again when a row that seats the signer arrives. The row itself is routed as before. A host that has no content rows states `&|_| Ok(true)`.

**An asker's answer for one row (CIRISConstitution#338, derived).** Fill `Asker::seated` as before (`public_rooms::seated`). In a public room every asker of a member's node gets `NotRead::PublicRoomRowNotPlaced` for a row it does not hold or holds elsewhere: `Read::NotHeld` is no longer given there. In a room read by its roster a seated asker gets `Read::NotHeld` for a row not held and for a row held for another audience; do not tell the two apart in what you show.
