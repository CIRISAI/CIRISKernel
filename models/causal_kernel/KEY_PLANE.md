# What a node hands and takes on the key plane (rules page)

Status: the model and its check are built (`key_plane.py`, `check_key_plane.py`: 232 cases, 53 planted breaks); the crate module is built (`crates/ciris-kernel/src/key_plane.rs`, 53 planted breaks in `tools/kernel_crate_plants.sh`). This is group G3 of the map of Edge's path (`crates/ciris-kernel/EDGE_PATH.md`: lines A53, A59, B15, B17, B18, B30, B47, B48). The host's code is evidence of what is decided today, not the rule: where it and the text differ, the text rules and the difference is in section 6.

A quotation is word for word from the Constitution's branch `rc26`, directory `constitution/`, with its CC number. Only the bold and italic marks and the links of the source are left out. Each was checked with `git grep -cF` at `rc26`. Where the text does not decide a point, the page says "as built, the text does not say" and the point is a question in section 6; the model then chooses the answer that concludes nothing or waits.

## 1. What this page is for

Edge decides today, by itself, which rows it hands a peer and takes from one on the key plane, which identities it requires, which persons' device lists it asks for and which rows want a disclosure set. The kernel answers every "whether" and "who" that is a rule of the text, as a pure function of the rows and of facts a host states. This page gives one reading for each question of the group.

Nothing here works out again what another function answers. The host asks that function and states the answer as a fact: the owner of a node is `seat::live_owner`, a person's nodes are `seat::nodes_of`, the person of a key and a person's live keys are `audience::PersonsOf`, a row's placement is `audience::place`, a bundle that counts is `root::Root::counted`, the list owed is `seat::device_list_owed`, a withdrawal in force is `copy::withdrawn_by`, whether a node is in an audience is `audience::receives`.

## 2. The rules

**K1. What a node requires.** A node requires the rows about the identities it must know to seal, address and take part: itself, its live owner, the person its key acts for (and the person its owner acts for), and that person's live devices, which are their live keys and their nodes. This is the one answer `copy::Readings::required` reads.
- "A row moves to a peer when it is requested or required, and appropriate" (CC 5.2)
- "the peer must hold it to seal, address and take part" (CC 5.2, the table)
- "A seat offers a person's node only what is required or appropriate for it, and the rest waits on a pull" (CC 5.2)
- "A node with no owner is offered no more than that." (CC 5.2)
- Model: `required_identities(node, S)` gives the people and the keys; `required_row(row, req)` says whether a row is required (a row of the key plane that is a revocation or names one of them; any other row is left to its audience). Breaks: `req_no_self`, `req_no_owner`, `req_no_person`, `req_no_person_keys`, `req_no_person_nodes`, `req_owner_person_unread`, `rr_off_plane`, `rr_revocation_unread`, `rr_signer_counts`, `rr_people_only`, `plane_key_only`.
- As built, the text does not say: which identities "seal, address and take part" reaches. The list above is Edge's (A53). Whether a person's devices are their live keys, their nodes, or both is not said; both are read. The person of a node's own key, and the person of its owner, are both read.

**K2. Whether a key-plane row moves unasked.** A row of the key plane (a family of `key:`, `identity:` or `ownership:`) that is placed for everyone moves to a node that is not a serve seat only where it is a revocation, was asked for, or is required (K1). To a serve seat it moves: the seats keep the commons among themselves. A row placed for keys is the audience's answer, not this one. A row whose placement waits on a row, or that states no scope and waits on a bundle, is a wait and never a no. The same function answers for the sender (offered) and for the receiver (applied): "offered to" and "applied by" differ only in whose required set is read.
- "A row moves to a peer when it is requested or required, and appropriate" (CC 5.2)
- "an automatic diff is not a request" (CC 5.2, the table)
- "It never moves because it is federation-tier" (CC 5.2)
- "Anti-entropy over the commons is what serve seats do among themselves." (CC 5.2)
- "the public self-authenticating rows, which are key records and revocations, occurrences, a sender's own allegiance rows" (CC 5.4.6, "Who carries what")
- "Every road to a consent, first contact, adding a device, joining a room, the halt and the revocation of a key, runs on strangers alone" (CC 5.4.6)
- "Being in an audience permits serving a row and does not cause a send; a peer's own request for it is a cause." (CC 2.7.5)
- "A row whose audience is everyone may be served to anyone, and a stranger is routed nothing outside that." (CC 2.7.5)
- "An occurrence that states no `cohort_scope` is placed nowhere, and it waits on a Valid bundle that names it as a seat's binding" (CC 5.4.6)
- "A row the first bundle of a lineage names MAY state no `cohort_scope`" (CC 2.6.1.11)
- Answers: `moves` with a basis (`serve_seat`, `revocation`, `asked`, `required`); `not_required` (the row waits on a pull: never a refusal, never a finding about the signer, and it comes again when the required set grows); `by_audience` (off the key plane, or placed for keys: ask `copy::route`); `wait` (the placement waits on a row); `wait_bundle` (the row states no scope); `unplaced` (no placement: the word of `audience::Refusal` or `undecided`).
- Model: `moves_unasked(row, placed, peer, req, asked)`. Breaks: `mv_off_plane_narrowed`, `mv_keys_as_everyone`, `mv_wait_as_no`, `mv_bundle_as_everyone`, `mv_undecided_as_everyone`, `mv_seat_narrowed`, `mv_revocation_narrowed`, `mv_asked_ignored`, `mv_everyone_moves`.
- As built, the text does not say: (a) that a key record or an occurrence that names none of the peer's identities is not required. The consent-free set of CC 5.4.6 lists key records, revocations and occurrences as rows a stranger carries; CC 5.2 names "the consent-free set" as what is required. Read together word for word, every key record would be required by every peer. Edge, and this page, read "required" as "names an identity the peer requires". The row then waits on a pull. (b) that a revocation always moves: read from CC 5.4.6 (it travels on strangers alone) and from the rule of the two sources for revocations, "A node checks for key revocations and revocation snapshots it does not hold" (CC 5.2, "Two sources for revocations"); the text does not say a revocation moves unasked to every peer. (c) what "the key plane" is: CC 2.4 names the key claim (`key:record`), the occurrences and the revocations; Edge reads the prefixes `key:`, `identity:` and `ownership:`; the model reads Edge's.
- Against the map of Edge's path: its second-pass paragraph for G3 says "`cohort_scope` is "always" stated on a row (CC 2.6.1.4), so there is no row of the key plane "with no scope". No question." The text at `rc26` says otherwise: "always, save an accord row, and a key record or an occurrence that waits for a first bundle" (CC 2.6.1.4), and "A key record or a seat's binding MAY state none, and then waits on a Valid bundle that names it" (CC 2.1, the payload table). So a key-plane row that states no scope is a wait on a bundle, as `audience::placement_of` reads it, and it is not "placed for everyone". Edge reads it as placed for everyone (`row_facts_of` takes an absent scope as the commons; the text differs: finding). The same stand-in reads `species` and `biosphere` as "everyone"; the kernel reads a row by `audience::place`, which is what the caller states.

**K3. The signer joins.** A row that moved, offered or applied, brings its signer into the required set, so that the rows that prove its key are handed or taken too; and where the row names one of the peer's people, every party it names joins as well (a consent, a contact). An identity already required is not added again. The answer is the identities to add, in order: the signer first, then the parties in key order. The bound on how many the host takes is its own resource (Edge: 4096) and stays a fact the host states; the host cuts this list and says when it did.
- "a row is admitted only once its signer's key-claim row is held" (CC 2.4, "Admission order")
- "A row waits for what it names." (CC 2.7.3)
- "What is required moves before any walk, so a fresh grant or a contact's own row never waits behind history." (CC 5.2)
- Model: `signer_joins(row, req)`; `moved_closure(rows, placed, peer, req, asked_ids)`: the rows that move where every row that moves brings its signer and every row is asked again until none changes. The answer is the same in every arrival order (`closure_once` is caught by the permutations).
- As built, the text does not say: that the parties a row names join when it names one of the people. The text says a row waits for what it names and is admitted once its signer's key record is held; it does not say the named parties' rows move with it.
- Model: breaks `join_no_signer`, `join_named_never`, `join_named_always`, `join_named_by_keys`, `join_known_again`, `join_named_first`, `closure_once`.

**K4. What is handed first on a new link.** The set is, by type: the counted bundles; the key records and the seat bindings that a counted bundle cites; and the accord's rows. Rank: rank 0 is the counted bundles in ancestry order (a bundle after the bundles it names under `prev`), then the halt rows in ancestry order (a row after the accord rows it names); rank 1 is, for each counted bundle in that order, the key records it cites then the bindings it cites (a row cited twice once, at its first), then the other accord rows in ancestry order. Ties by id; never by an instant or by arrival. A bundle whose count is not met is left out, and so are the rows only it cites (a bundle held short of its count is another answer: it is handed as pending, not here). A cited row that is neither a record nor a binding is left out, and so is a row of no accord family. The cut to a count or to a byte bound is the host's: it cuts the list at the first group that does not fit, so that no rank 0 item is dropped for a rank 1 item.
- "the public self-authenticating rows, which are key records and revocations, occurrences, a sender's own allegiance rows" (CC 5.4.6)
- "and the accord's rows and tombstones" (CC 5.4.6)
- "A node carries an accord row only when its signature verifies as a seated holder's of the roster the row names" (CC 5.4.6)
- "Every row the bundle seats stands in `refs.also` under `cites`, by row id" (CC 2.6.1.11)
- "a bundle and the rows it names verify with no key from outside them" (CC 2.6.1.11, "What a bundle waits on")
- The set is the text's; the rank and the order are Persist's (`ask/accord.rs`), as built, the text does not say. That a bundle and what it cites are served to anyone is read from CC 5.4.6 and from "A row whose audience is everyone may be served to anyone" (CC 2.7.5). Whether a later bundle (a successor) is handed on a link is the host's release decision today (Edge hands only the first bundle by default); the set here holds every counted bundle.
- Model: `first_frame(held)`, asked in every arrival order of the rows held. Breaks: `fr_arrival_order`, `fr_uncounted_in`, `fr_cites_of_uncounted`, `fr_halt_rank1`, `fr_records_rank0`, `fr_bindings_first`, `fr_cited_twice`, `fr_other_cited_in`, `fr_any_family`, `fr_no_tie_by_id`, `fr_halt_by_id`.
- Against the text: Persist's list of accord families also names `accord:human_dignity` and `accord:*`. The text's list of what a stranger carries is the halt, the notify and the drill and the roster's confirmation, resumption and decisions; the crate reads the families of `copy::STRANGER_CARRIES`. Where a held row of `accord:human_dignity` is handed, that is a difference from the text (finding; question 4 below).

**K5. Which persons' device lists this store lacks.** The receiver's side of `seat::device_list_owed`. A person is read only where this node holds something from one of their devices that it may receive by name (a row addressed to it, a room it is in): a stranger's rows naming a person make no person here. For such a person the answer names the ids that the owed rows name and that are not held (ask for them), and the owed rows held that wait on a key (nothing to ask for: they are here). A person with neither is not listed. In person order.
- "A reader of a public row alone is owed nothing" (CC 3.3.6.4)
- "What a further device signed waits at a member that lacks the list until somebody who holds it is in reach." (CC 3.3.6.4)
- "They are owed to every node that a key of the person ever bound with the node's own cosignature" (CC 3.3.6.4, "Who is owed a change of the roster")
- The owed set is `seat::device_list_owed` over the rows held, asked by the host with the person's rows the node may receive; this function does not work it out again. The ids the owed rows name that are not held is a fact of the store (`Held::lacks`).
- Model: `lists_missing(persons)`. Breaks: `lm_no_claim_gate`, `lm_waiting_asked`, `lm_held_asked`, `lm_complete_listed`, `lm_unordered`, `lm_owed_unread`.
- As built, the text does not say: that a receiver asks for the rows it lacks. The text says who is owed the list and that a row waits; it does not say that the lacking side pulls.

**K6. Which held rows want a disclosure set.** A held row wants a set when it commits to a blind digest, this node holds no set for it, no withdrawal admitted against it and no tombstone stands, it is not a row of `self` or of a family, and its audience names this node. A withdrawal that cannot be read yet, or a placement that waits, is a wait; it is never read as "none".
- "A holder that is not a reader is sent the statement with no set." (CC 2.6.1.10)
- "At `self` and `family` a set is presented only to a peer granted its key." (CC 2.6.1.10)
- "A node holding a withdrawal, a notice or a tombstone against the row presents no set and does not keep one presented to it." (CC 2.6.1.10)
- "A set that was never presented is indistinguishable from one erased." (CC 2.6.1.10)
- Model: `wants_disclosure_set(f)`. Answers: `wants`, `not_blind`, `has_set`, `withdrawn`, `tombstoned`, `self_or_family`, `not_audience`, `wait`, `wait_bundle`, `unplaced`. Breaks: `ds_blind_unread`, `ds_has_unread`, `ds_withdrawn_unread`, `ds_withdrawal_wait_as_none`, `ds_tombstone_unread`, `ds_self_family_wanted`, `ds_audience_unread`, `ds_placement_wait_as_no`.
- As built, the text does not say: that a node asks for a set for a row it holds. The text says who is sent a set and who is not; the want is Persist's (B30). A row of `self` or a family is not asked for: the text says a set is presented there "only to a peer granted its key", so a node that is granted the key may want one; the host has no fact for that and the answer is `self_or_family`.
- A row a blind member is sealed clear is the door's (`blind::admits`), not this function's. "Which members are blind is a column of the family model" (CC 2.6.1.10); whether a row commits to a blind digest is a fact the host reads from the row.

## 3. The questions the kernel answers

`required_identities`, `required_row` (K1); `moves_unasked` (K2); `signer_joins`, `moved_closure` (K3); `first_frame` (K4); `lists_missing` (K5); `wants_disclosure_set` (K6). One function for each question, in the model and in the crate.

## 4. The facts a host states

- The seat readings: the live owner of a node (`seat::live_owner`), the person of a key and a person's live keys (`audience::PersonsOf`), a person's nodes (`seat::nodes_of`).
- A row's placement, as `audience::place` gives it; whether it is a serve seat the row is offered to (a fact of the link and the route rows); whether the row was asked for.
- A bundle counts (`root::Root::counted`); each bundle's `prev`; what it cites, by shape (a key record, a seat binding, or other); each accord row's family and the accord rows it names.
- For a person: whether this node holds a row signed as the person that it may receive; the owed ids (`seat::device_list_owed`); the ids they name that are not held; the held rows that wait on a key.
- For a held row: whether it commits to a blind digest; whether a set is held; the withdrawal against it (`copy::withdrawn_by`); a tombstone; whether the audience names this node.
- Bounds that are a host's resource (a count or byte limit of a buffer, the number of signers taken, the cut of a frame) stay the host's. No number of the text is read by these answers; no constant is added.
- Time: the kernel has no clock; none of these answers reads an instant.

## 5. What the kernel does not decide

- Whether a bundle counts, which accord rows stand, what is in force (`root`, `accord_halt`).
- The cut of a frame to a count or a byte bound, what crossed to a peer before on a link, and the host's release rule for a successor bundle.
- Whether a row is well formed, a signature verifies, a disclosure's digest matches.
- The order in which a host stores, sends or retries: the answers are the same in every arrival order.
- A revocation that the host never received: that is a missing row, not an answer (the two sources of CC 5.4.6 are the host's asking).

## 6. Open: questions for the Constitution, word for word

1. "CC 5.2 says a row moves to a peer when it is requested or required, and appropriate, and names the consent-free set of CC 5.4.6 as what is required. CC 5.4.6 lists key records, revocations and occurrences among the public self-authenticating rows a stranger carries. Is a key record or an occurrence that names none of a peer's identities required of that peer because it is in that set, so that it moves unasked to every peer? Or is it required only where it names an identity the peer needs to seal, address and take part?"
2. "Which families are 'the key plane' of CC 5.2 and CC 2.4? CC 2.4 names the key claim (`key:record:v1`), the occurrences (`identity:occurrence:v1`) and the revocations (`key:revocation:v1`). Edge reads every family of the prefixes `key:`, `identity:` and `ownership:`. Is an owner-binding (`ownership:`) and an `identity:canonical_binding` row of the key plane? The family table gives the audience of a key record, an occurrence and a revocation as 'key-plane reach'; where is that reach defined?"
3. "Does a revocation of a key move unasked to every peer, or only to a peer that holds a row the key signed or names? CC 5.4.6 says the revocation of a key runs on strangers alone."
4. "CC 5.4.6 lists the accord's rows a stranger carries as the halt, the notify and the drill, and the roster's confirmation, resumption and decisions. Is a row of the family `accord:human_dignity` one of them, handed first on a new link to anyone?"
5. "When a row moves to a peer, does the signer of that row join what the peer requires, so that the rows that prove its key move too? CC 2.4 says a row is admitted only once its signer's key-claim row is held. And where the row names one of the peer's people, do the other parties it names join too?"
6. "Does a node that lacks a person's device list ask for the rows it lacks, and of whom? CC 3.3.6.4 says who is owed the list and that a row signed by a further device waits at a member that lacks the list."
7. "CC 2.6.1.10 says a set at `self` and `family` is presented only to a peer granted its key. Does a node that is granted the key want a set for such a row? And does a node want a set for every held row that commits to a blind digest and is for it, or only for a row it is asked to show?"
8. "Is a person's device a key of the person (a key on their device list) or a node the person owns, or both, for the identities a node requires?"
9. "CC 5.4.6 says a stranger carries an occurrence. Does a node hand a bundle that is held short of its count, as pending, to anyone? (Persist does; the text does not say.) And is the order of the first frame, bundles and halts first, then what the bundles cite, then the other accord rows, the text's?"

## 7. The crate

`crates/ciris-kernel/src/key_plane.rs`: one function for each question above, each over the facts of section 4. The scene file is `tests/fixtures/key_plane.json` (written by `tools/kernel_fixtures.py --only=key_plane.json`); the test is `tests/key_plane.rs`. The host's part is in `ADOPTING.md`. The refusal tokens of `manifests/refusal_tokens.tsv` at `rc26` that these answers would carry: none. These answers are waits and no-mores, not refusals; a placement that the table refuses carries the word `audience::Refusal::as_str` already gives.
