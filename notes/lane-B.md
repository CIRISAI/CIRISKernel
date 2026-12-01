# Lane B (kernel 0.6): who may withdraw, one reading

Branch `k06-b-withdraws`, from `release-0.6.0` (013fc51). Written, not built: the coordinator builds once.

## CHANGELOG paragraph

**One reading of who may withdraw a row (`withdraws`).** Three copies read CC 2.4.1.1's table and disagreed:
`consent::may_withdraw`, the rule-1 and rule-2 reading inside `content::answers_named`, and the `gone` filter of
`route::in_force`. They now fold onto `withdraws::admits(w, target, past, &Parties) -> Result<Admitted, Refusal>`:
rule 0 (a cosigned target, only by its quorum; fail closed), rule 1 (the author, under any key of the member), rule 2
(a party named in `subject_key_ids`, by person, an affiliation barred), rule 3 (a proxy with a live `delegates_to` to
the canonical hash, scope `consent_revocation`, suspended while two `canonical_binding` rows for the hash compete),
rule 4 (a delegate of the author or of a named party; the kept list binds the delegate as it binds the party).
`Admitted { target, rule }` names the row retracted and the rule (CC 2.4.1.1 "Which rule admitted it"); `Refusal` is
`NotAdmitted` (`federation_withdraws_not_admitted`), `Wait(row)` or `Kept`. A retraction's answer in
`content::answers_named` carries the rule: `Judged::admitted`. Existing answers do not move: rules 1 and 2 read as
before in content, consent and route. `withdraws::taken_down` reads the takedown notices in force against a content
row (a moderator never `withdraws`: it takes down, CC 4.5.3, 4.5.5), by `seat::act_in_force`. Consent grants gain
`ConsentRow::for_key` (Q12): an owner's grant that names one machine moves only that machine's rows in `may_send` and
`replication_set`; with none named, behaviour is unchanged.

## ADOPTING text (what the store presents or calls)

Renames and breaks (persist):

* `content::Named` is now `withdraws::Parties<'_, Key, Id>`. `answers_named` and `changed_named` take
  `&withdraws::Parties`. Its two fields keep their meaning (`not_affiliation`, `same_person`); five fields are new:
  `same_author`, `proxy_live`, `delegate_live`, `competing`, `kept` (below). A caller with no proxies or delegates
  passes `|_, _| None` for the two `*_live`, `|_| false` for `competing`, `kept`. `Parties::inert(|p| ..)` runs a
  call over parties that read nothing. `content::answers` and `changed` are unchanged.
* `content::answers_named` ignores `Parties::same_author`: the seat's member (its closure) decides rule 1. Set it to
  key equality.
* `content::Judged` has a new field `admitted: Option<u8>`: on `Rule::Retracted`, the lowest rule (0 to 4) that
  admitted a retraction of the row. The retracted row is the answer's key (`Admitted::target`). A caller that builds
  a `Judged` literal must add it (the crate only reads them).
* `consent::ConsentRow::for_key(&self) -> Option<&Key>` (default `None`): on a grant, the one machine it is for.
* `route::RouteRow::concludes` is now only for an eviction and a delegate presented as a withdrawal; a withdrawal by a
  voice of the binding needs no `concludes`.

What the store reads for `Parties` (each over the withdrawal's past):

* `same_author(target_signer, signer)`: the signer is a key of the author (rule 1). For a trace, only the signer.
* `same_person(named_key, signer)`, `not_affiliation(key)`: as `Named` was. Rule 2 asks `not_affiliation(signer)` and
  matches the signer against each of the target's `subjects()` by key or person.
* `proxy_live(hash, signer) -> Option<RowId>`: the live `delegates_to` row from the canonical hash to the signer whose
  scope includes `consent_revocation` (rule 3). `delegate_live(from, signer) -> Option<RowId>`: the live
  `delegates_to` from `from` (the author, or a named party) to the signer bearing scope `consent_revocation` (rule 4,
  Q1). `admits` also asks the caller's `Past` whether that delegation row is in the withdrawal's past; a past that
  cannot tell gives `Refusal::Wait(row)`.
* `competing(hash)`: two `identity:canonical_binding` rows for the hash by different keys are held (Q3).
* `kept(target_id)`: the target's family is on the kept list (CC 2.4.1.1).
* `WithdrawRow::cosigned()` on a target, `quorum()` on a withdrawal (rule 0: the caller's reading of the quorum).

Takedown and the byte cut (persist, moderator): a moderator never emits `withdraws` for a member's content.
`withdraws::taken_down(&concluded, &law, &spec, &content_id, own) -> Vec<RowId>` returns the takedown notices in force
against the row (`seat::act_in_force` on each held `takedown_notice` whose `of()` is the row). Cut the row's bytes
where it is not empty: a takedown is a tombstone. A `withdraws` is different (Q5): the signer MAY keep its row and its
`withdraws` at `cohort_scope` `self`, and a named party that held it may keep it too. A host's byte cut on a
withdrawal MUST NOT reach that self-kept copy; it cuts the audience copies only.

## Defaults built, pending the Constitution (named in code as Qn)

* Q1: rule 4's delegation must itself bear scope `consent_revocation` (the closure answers on it).
* Q2: no owner arm for content. Consent keeps its own two arms (a node the grant is for; the owner of the grant's
  signer), ruled A3 for consent, on top of `withdraws::admits` in `consent::may_withdraw`.
* Q3: a proxy is suspended whenever two `canonical_binding` rows for the hash by different keys are held.
* Q4: the proxy's `delegates_to` row stands for "established out of band"; nothing more is read.
* Q5: documented in `withdraws` (the signer's self-kept copy against the host's byte cut).
* Q12: `for_key` narrows an owner's grant to that machine (fail closed). A single (owner, peer) pair still folds to one
  winning grant, so an owner with two grants for different machines to one peer reads only the fold's winner.
* Q13: no steward arm.

## Gaps and notes

* Consent's named party (the grant's peer) stays by exact key, not by person, as before: `same_person` there is key
  equality; consent's rule 1 is the person arm cut by the key's end (`person_stands`).
* A proxy's own delegate (rule 4 of a rule-3 party) is read only as far as `proxy_live` reports the chain.
* Rule 0 reads no quorum: it asks the caller (`WithdrawRow::quorum`). No existing reading of the quorum was found in
  the crate, so it fails closed.
* The route `gone` filter reads no proxy or delegate (`Parties` there carry none): a delegate is `concludes()`, as
  before.
* Existing plants whose target text moved were retargeted in `tools/kernel_crate_plants.sh`: route's two `gone`
  plants, content's four named-party plants (two now in `src/withdraws.rs`), consent's `classes`, person and peer arms.
  `WIRE_MAP.md` line for `content::answers_named` still says `Named`: the coordinator renames it to `Parties`.

## Expected on regeneration

* New fixture `withdraws.json` (check_withdraws.py: 26 named cases, a sample of 36288 sweep worlds). New conformance
  run `who may withdraw a row (check_withdraws.py case table)` (added to `tools/kernel_conformance_runs.txt`).
* `consent.json` gains one case (Q12) and a `for_key` field on every grant. No existing answer moves.
* `conferral_content*.json`, `route_row*.json` are unchanged. The conformance counts of existing runs do not change
  (the takedown check in `tests/seat.rs` is an `assert_eq!`, not counted).
* New tests: `tests/withdraws.rs`, `content.rs::a_retraction_records_the_rule_that_admitted_it`.
