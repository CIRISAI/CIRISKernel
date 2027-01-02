# The re-pin to the Constitution's rc26 (CIRISKernel#182): what is pinned, what differs, what reads it

Written 2027-01-01 by the tables-and-windows lane. The pin is the Constitution's `rc26` branch at commit `a12d360fee97239bcbd4314709fe98b43b86ea96` (the Constitution tagged rc26 as `v1.0-rc26`, commit `61b58543ea72425bdaa81317f9f9b4e2e597e08d`, on 2027-01-02; the ten files this tree copies or reads are the same bytes at the tag as at `a12d360f`, so the copy stands and the tag is the pin).
The sections below marked "at `ed588ed0`" were read from the earlier head `ed588ed0c5eabc8912d5eea782e1bd5d1bafa8ca`; the diff of the two heads touches `CHANGELOG.md`, `constitution/part_2_the_grammar.md` and
`constitution/part_4_composition_governance.md` (three lines) and none of `manifests/family_model.json`, `manifests/governance_policy.json`, `manifests/governance_policy_vectors.json`,
`constitution/governance_policy.tsv`, `constitution/governance_policy_acts.tsv`, `constitution/consensus_protocols.tsv`, `constitution/constants.tsv`, `constitution/mesh_config_keys.tsv`, `manifests/transitions.json`
(checked with `git diff --quiet ed588ed0c5eabc8912d5eea782e1bd5d1bafa8ca a12d360fee97239bcbd4314709fe98b43b86ea96 -- FILE`: all nine the same). Every "now" below is read with `git show` in the Constitution's checkout (read only).
`data/lock_table.tsv` is the kernel's own table (the Constitution vendors it from here): not re-pinned.

## 0. The copy, and the commands to run it again

Copied in this piece: `data/family_model.json`, and from it the derived `data/family_placement.json` and the four tables `src/{audience,signers,kept,erasure}_table.rs`.
**The three `governance_policy` files were copied in the second piece (R1, section 8), not in the first.** `rc26`'s `moderation_action` row has Enact `none`, and `window.py` builds `WINDOWS["moderation_action"]` at import from the old `role_at`
branch of that row (`_row_table("moderation_action", "within_k")`): with the new row and the old branch the model cannot be imported. So the first push (family model, tables, R2 to R8, R11) left them at `rc24`, and the R1 piece copies them and changes the branch together.
`constitution/constants.tsv` is not kept in `data/`; the values the crate reads from it (`SHAPED_*`, `LARGE_ROW_BYTES`, `HALT_FUSE_SECS`, `LONE_ADMIT_FLOOR_SECS`, `EMERGENCY_TTL_MS`) do not differ at `a12d360f` (section 2D).

```
C=/home/emoore/CIRISConstitution; P=a12d360fee97239bcbd4314709fe98b43b86ea96
git -C $C show $P:manifests/family_model.json > data/family_model.json        # sha256 5a52fabcec26c58d06bf0294e7f3c2cf28201c1aa5f277226bb59e54840a5148
python3 -I tools/family_placement.py data/family_model.json --branch rc26 --commit $P --final
python3 -I tools/family_placement.py --check data/family_model.json --branch rc26 --commit $P      # family_placement: ok
# the second piece (R1): the three policy files, each a `git show` of the commit
git -C $C show $P:constitution/governance_policy.tsv          > data/governance_policy.tsv
git -C $C show $P:manifests/governance_policy.json            > data/governance_policy.json          # _meta.policy_sha256 55fc802e4bf72f53b6097de76fc720c265ae4d3714303e6bfcfabb8650aa3e20
git -C $C show $P:manifests/governance_policy_vectors.json    > data/governance_policy_vectors.json
git -C $C diff --quiet $P:constitution/governance_policy_acts.tsv c44b7c16fb0153c7462585fc3b3ae73b111bbe5a:constitution/governance_policy_acts.tsv   # the acts and protocols tables: the same bytes at both commits
```

The file is a `git show` of the commit, never a checkout's working file. `--check` without the path, branch and commit also answers `ok`, but only the three-argument form holds the derived file to the source.
Files that differ after the copy: `data/family_model.json` (995 lines), `data/family_placement.json`, the four tables (25 lines in all).

## 1. What is pinned to what

| File or place | Pinned to now | rc26 | Cells that differ |
|---|---|---|---|
| `data/governance_policy.tsv`, `data/governance_policy.json`, `data/governance_policy_vectors.json` | rc24 `c44b7c16` (`policy_sha256` `48f8195b…`, as `data/README.md` says) | `policy_sha256` `55fc802e…` | section 2B: 4 + 9 + 11 |
| `data/governance_policy_acts.tsv`, `data/consensus_protocols.tsv` | rc24 | the same bytes | 0 |
| `data/family_model.json` | `a290a6dc…` (`data/README.md` says rc23-pre10 for this file; 202 families) | `5a52fabc…`, 202 families | 49 (section 2A) |
| `data/family_placement.json`, `crates/ciris-kernel/src/{audience,signers,kept,erasure}_table.rs` | rc24 `c44b7c16`, model sha `9042a4ae…` | `5a52fabc…` | 9 cells of the generated Rust (section 2C); `tools/family_placement.py` run into a scratch copy, output kept out of the tree |
| `data/transitions.json` | rc23-era, 184 families (`PROVENANCE.md`: unchanged since `v1.0-rc19`; `CHANGELOG`: not re-pinned, #106) | 202 families | summary, section 2E: nothing reads it |
| `data/divergences.json`, `data/divergences.tsv`, `data/divergences/` | rc23-era | 126 lines against 89 | summary, section 2E: `tools/divergence_counts.py` counts only |
| `data/witnesses.tsv` | `formal/derivation/order/witnesses.tsv` (parent), not in the rc26 manifests | not diffed | none found at rc26 under that path; the file is `formal/causal_kernel/witnesses.py` there now (not compared) |
| `constants.tsv` values in `planes.rs` (`SHAPED_*`, `LARGE_ROW_BYTES`), `root.rs` (`HALT_FUSE_SECS`), `seat.rs` (`LONE_ADMIT_FLOOR_SECS`), `mesh_config.rs` (`EMERGENCY_TTL_MS`) | `v1.0-rc23-pre10` `dccf056` (the doc comments say so) | `constitution/constants.tsv` at rc26 | section 2D: 4 rows, none of which a constant here reads |
| `models/causal_kernel/mesh_config.py` (`REGISTRY`), `src/mesh_config.rs` (`REGISTRY`) | rc26 (written from `constitution/mesh_config_keys.tsv` at rc26) | the same | 0 |
| `WIRE_MAP.md`, `WIRE_MAP_CONSENT.md`, `VECTORS.md` (the wire tables) | `origin/rc23-next` `d5d42bf`; `PROVENANCE.md` says the extract is `v1.0-rc23-pre15` `ee06cae`, 0.9.0 pins rc24 `e74fe24` for its generated tables | `constitution/signed_object_v2.tsv` (925 lines) and `signed_object.tsv` | no copy here; section 2E gives the counts against `d5d42bf` |
| Records of a pin, prose only | `PROVENANCE.md` (67 x `v1.0-rc23-pre15`), `README.md` (8), `data/README.md` (`rc23`, `rc24`, `v1.0-rc23-pre7`, `v1.0-rc23-pre10`), `kernel/KERNEL.md` (`v1.0-rc23-pre7`), `ROADMAP.md` (`rc24`, `rc25`, `rc26`), the headers of the four `*_table.rs` (rc24), `tools/family_placement.py` (defaults), `tools/kernel_vectors.py` | | to be rewritten with the copy; `data/README.md`'s line for `data/family_model.json` and the header of `data/family_placement.json` disagree today (rc23-pre10 against rc24) |
| `data/lock_table.tsv` | the kernel's own | | not a copy; the duty lane owns its change |

Not in this repository as copies, so not pinned: `signed_object*.tsv`, `protocol_admissibility.tsv`, `mesh_config_keys.tsv`, `manifests/*.cddl`.

## 2. The cells

### 2A. The family model: `data/family_model.json` (pinned `a290a6dc…`) against rc26 (`5a52fabc…`): 202 families on both sides, no family added or removed

| Family | Cell | Was | Now | Read by |
|---|---|---|---|---|
| `accord:human_dignity` | emitter_class | seat:holder | shut | nothing reads it (no model, no crate table) |
| `accord:human_dignity` | signer_rule | {"who": "seat_role(holder)", "via": "none", "conditions": []} | {"who": "nobody", "via": "none", "conditions": []} | crate `signers_table.rs` (`signers::may_sign`); models `check_signers_presented.py`, `seat.py` kind rules |
| `act:ack` | body | {"rule": "act-ack", "members": [{"member": "author", "type": "identity-ref", "presence": "optional", "when": … | {"rule": "act-ack", "members": [{"member": "author", "type": "identity-ref", "presence": "optional", "when": … | nothing reads it (no model, no crate table) |
| `act:ack` | descends_on_withdrawal | row | nothing | crate `erasure_table.rs` (`erasure::DESCENDS_ON_WITHDRAWAL`); `erasure.py`, `check_erasure.py` |
| `age_assurance:{level}:{band}:{version}` | signer_rule | {"who": "seat_role(attest)", "via": "delegates_to(infra:attest_assurance)", "conditions": ["not_subject"]} | {"who": "seat_role(attest)", "via": "delegates_to(assure:age)", "conditions": ["not_subject"]} | crate `signers_table.rs` (`signers::may_sign`); models `check_signers_presented.py`, `seat.py` kind rules |
| `ballot:moderation_action` | names_head | roster | none | nothing reads it (no model, no crate table) |
| `ballot:moderation_action` | standing_act | exercise | none | nothing reads it (no model, no crate table) |
| `ballot:moderator` | names_head | roster | none | nothing reads it (no model, no crate table) |
| `ballot:moderator` | standing_act | exercise | none | nothing reads it (no model, no crate table) |
| `ballot:moderator_acceptance` | names_head | none | roster | nothing reads it (no model, no crate table) |
| `ballot:moderator_acceptance` | standing_act | acceptance | acceptance | nothing reads it (no model, no crate table) |
| `ballot:moderator_decline` | names_head | none | none | nothing reads it (no model, no crate table) |
| `custody:{kind}` | body | {"rule": "custody-ack", "members": [{"member": "author", "type": "identity-ref", "presence": "required", "whe… | {"rule": "custody-ack", "members": [{"member": "author", "type": "identity-ref", "presence": "required", "whe… | nothing reads it (no model, no crate table) |
| `deferral:request` | body | {"rule": "deferral-request", "members": [{"member": "author", "type": "identity-ref", "presence": "required",… | {"rule": "deferral-request", "members": [{"member": "author", "type": "identity-ref", "presence": "required",… | nothing reads it (no model, no crate table) |
| `deferral:response:{outcome}` | body | {"rule": "deferral-response", "members": [{"member": "author", "type": "identity-ref", "presence": "required"… | {"rule": "deferral-response", "members": [{"member": "author", "type": "identity-ref", "presence": "required"… | nothing reads it (no model, no crate table) |
| `delivery_ack:{stream_id}` | body | {"rule": "delivery-ack", "members": [{"member": "author", "type": "identity-ref", "presence": "required", "wh… | {"rule": "delivery-ack", "members": [{"member": "author", "type": "identity-ref", "presence": "required", "wh… | nothing reads it (no model, no crate table) |
| `group:roster` | authorship | counted | verb=withdraw & act=own => authored ; counted | `tools/kernel_vectors.py` (the door check of a row's authorship, reads `data/family_model.json`) |
| `group:roster` | body | {"rule": "group-roster", "members": [{"member": "group_kind", "type": "\"family\" / \"community\"", "presence… | {"rule": "group-roster", "members": [{"member": "group_kind", "type": "\"family\" / \"community\"", "presence… | nothing reads it (no model, no crate table) |
| `group:roster` | subject_may_withdraw | false | {"*": true} | crate `kept_table.rs` (`withdraws::kept`); `withdraws.py`, `check_kept.py`, `check_withdraws.py` |
| `identity:occurrence` | body | {"rule": "identity-occurrence", "members": [{"member": "author", "type": "identity-ref", "presence": "require… | {"rule": "identity-occurrence", "members": [{"member": "author", "type": "identity-ref", "presence": "require… | nothing reads it (no model, no crate table) |
| `identity:occurrence` | emitter_class | self | owner\|self | nothing reads it (no model, no crate table) |
| `identity:occurrence` | signer_rule | {"who": "self", "via": "none", "conditions": []} | {"who": ["self", "owner_of_subject"], "via": "none", "conditions": []} | crate `signers_table.rs` (`signers::may_sign`); models `check_signers_presented.py`, `seat.py` kind rules |
| `identity_amendment` | body | {"rule": "identity-amendment", "members": [{"member": "author", "type": "identity-ref", "presence": "required… | {"rule": "identity-amendment", "members": [{"member": "author", "type": "identity-ref", "presence": "required… | nothing reads it (no model, no crate table) |
| `identity_amendment` | read_by | ["state", "stands", "may", "missing"] | ["state", "stands", "may", "missing"] | nothing reads it (no model, no crate table) |
| `key_grant:{axis}` | body | {"rule": "key-grant", "members": [{"member": "author", "type": "identity-ref", "presence": "required", "when"… | {"rule": "key-grant", "members": [{"member": "author", "type": "identity-ref", "presence": "required", "when"… | nothing reads it (no model, no crate table) |
| `key_grant:{axis}` | subject_rule | {"kind": ["attested = recipient voice, recipient_key one live key of it (AV-84 exception)", "cardinality 0"],… | {"kind": ["attested = recipient voice, recipient_key one live key of it (AV-84 exception)", "cardinality 0"],… | nothing reads it (no model, no crate table) |
| `location_proof:{version}` | lifecycle | {"withdraws_by": "{attester}", "retraction_class": "peer", "supersedes": "same_attester", "expires": "valid_u… | {"withdraws_by": "{attester}", "retraction_class": "peer", "supersedes": "same_attester", "expires": "valid_u… | nothing reads it (no model, no crate table) |
| `membership:{stage}` | body | {"rules": ["membership-change", "membership-reply"], "members": [{"member": "dimension", "type": "tstr", "pre… | {"rules": ["membership-change", "membership-reply"], "members": [{"member": "dimension", "type": "tstr", "pre… | nothing reads it (no model, no crate table) |
| `mesh_config:{key}` | emitter_class | steward | seat:holder | nothing reads it (no model, no crate table) |
| `mesh_config:{key}` | signer_rule | {"who": "steward (this node's trust root)", "via": "delegates_to(trust:confers)", "conditions": []} | {"who": "seat_role(holder)", "via": "none", "conditions": []} | crate `signers_table.rs` (`signers::may_sign`); models `check_signers_presented.py`, `seat.py` kind rules |
| `objection:{state}` | subject_may_withdraw | true | false | crate `kept_table.rs` (`withdraws::kept`); `withdraws.py`, `check_kept.py`, `check_withdraws.py` |
| `observation:access_assumption` | authorship | authored | verb=withdraw => authored ; subject | `tools/kernel_vectors.py` (the door check of a row's authorship, reads `data/family_model.json`) |
| `observation:reachability` | authorship | authored | verb=withdraw => authored ; subject | `tools/kernel_vectors.py` (the door check of a row's authorship, reads `data/family_model.json`) |
| `observation:result:{kind}` | authorship | authored | verb=withdraw => authored ; subject | `tools/kernel_vectors.py` (the door check of a row's authorship, reads `data/family_model.json`) |
| `observation:result:{kind}` | because | {"subject_rule": ["unbuilt"], "freshness": ["unbuilt"], "lifecycle": ["unbuilt"], "replication": ["unbuilt"],… | {"subject_rule": ["unbuilt"], "projection": ["unbuilt"]} | nothing reads it (no model, no crate table) |
| `observation:result:{kind}` | blind | ["body.note"] | ["body.note"] | crate `audience_table.rs` (`audience::BLIND`); the value is the same, only the note changed |
| `observation:result:{kind}` | body | {"members": [{"member": "witness_relation", "type": "\"self\"", "presence": "unstated", "in_cddl": true, "cc_… | {"rule": "observation-result", "members": [{"member": "author", "type": "identity-ref", "presence": "required… | nothing reads it (no model, no crate table) |
| `observation:result:{kind}` | departs | ["subject_rule", "freshness", "lifecycle", "replication", "projection", "erasure_route", "governance"] | ["subject_rule", "projection"] | nothing reads it (no model, no crate table) |
| `observation:result:{kind}` | erasure_route | null | purge (steward purge on a cosigned notice); legal_hold: none in code | crate `erasure_table.rs` (`erasure::may_erase`); `erasure.py`, `check_erasure.py` |
| `observation:result:{kind}` | freshness | null | {"judged_at": "receipt", "W": null} | nothing reads it (no model, no crate table) |
| `observation:result:{kind}` | governance | null | none | nothing reads it (no model, no crate table) |
| `observation:result:{kind}` | lifecycle | null | {"withdraws_by": "{attester, subject}", "retraction_class": "peer", "supersedes": "same_attester", "expires":… | nothing reads it (no model, no crate table) |
| `observation:result:{kind}` | replication | null | {"tier": ["local", "federation"], "audience": {"self_collective": "owner's nodes", "targeted": "cohort_plus_s… | nothing reads it (no model, no crate table) |
| `observation:result:{kind}` | subject_rule | null | {"kind": "none", "cardinality": "0", "must_be_registered": "attested yes", "for_key_id": "none", "in_audience… | nothing reads it (no model, no crate table) |
| `provenance:file_manifest:{target}` | lifecycle | {"withdraws_by": "{attester}", "retraction_class": "peer", "supersedes": "same_attester", "expires": "expires… | {"withdraws_by": "{attester}", "retraction_class": "peer", "supersedes": "same_attester", "expires": "expires… | nothing reads it (no model, no crate table) |
| `revocation:{entity_type}:{reason}` | body | {"rule": "entity-revocation", "members": [{"member": "author", "type": "identity-ref", "presence": "required"… | {"rule": "entity-revocation", "members": [{"member": "author", "type": "identity-ref", "presence": "required"… | nothing reads it (no model, no crate table) |
| `transport:canonical_rebind` | body | {"rule": "canonical-rebind", "members": [{"member": "refs", "type": "refs", "presence": "required", "when": "… | {"rule": "canonical-rebind", "members": [{"member": "cohort_scope", "type": "\"self\" / \"family\" / \"commun… | nothing reads it (no model, no crate table) |
| `trust:{job}:{version}` | body | {"rule": "trust-accepts", "members": [{"member": "author", "type": "identity-ref", "presence": "required", "w… | {"rule": "trust-accepts", "members": [{"member": "author", "type": "identity-ref", "presence": "required", "w… | nothing reads it (no model, no crate table) |
| `window:{state}` | body | {"rule": "window-step", "members": [{"member": "author", "type": "identity-ref", "presence": "required", "whe… | {"rule": "window-step", "members": [{"member": "author", "type": "identity-ref", "presence": "required", "whe… | nothing reads it (no model, no crate table) |

Count: 49 cells.


### 2B. The policy tables (pinned rc24, policy `48f8195b…`) against rc26 (policy `55fc802e…`)

| File | Cell | Was | Now | Read by |
|---|---|---|---|---|
| `governance_policy.tsv`, `.json` | `family_lone_admit` enact | `1/1` (rule `fraction 1/1`) | `—` (rule `none`) | `window.spec_from_policy` (`window.rs` twin), `seat.py` `POLICY`, `tables::law_from_tables`. **Built**: a row with no Enact never lands by assents (section 3) |
| `governance_policy.tsv`, `.json` | `moderation_action` enact | `role:moderate at 1` (rule `role_at`, roles `moderate`, count 1) | `—` (rule `none`) | `window.py` `WINDOWS["moderation_action"] = _row_table(...)` at import (the `role_at` branch of `spec_from_policy`), `seat.py`, `tables::law_from_tables`, `check_policy_spec.py`, `check_acts.py`, `check_window_rows.py`. **Rule change** (section 4, R1) |
| `governance_policy.tsv`, `.json` | `moderation_action` corridor | `role` | `community` | `spec_from_policy` (`min_count` key: `community` is 2 voices, `role` is its own entry); `seat.py`. **Rule change** (R1) |
| `governance_policy.tsv`, `.json` | `moderation_action` note | "a holder of `moderate` acts alone in the window; …" | "a holder of `moderate` rules alone by an act of the duty, a withhold or an approve-to-keep, and no vote of a holder resolves the window; …" | nothing reads a note; it states R1 |
| `governance_policy.json` | `_meta.policy_sha256` | `48f8195b…` | `55fc802e…` | `policy_spec.json` fixture (`policy_sha256`), `tests/policy_spec.rs` (the pinned hash) |
| `governance_policy.json` | `counted_columns.counted_at` | "named: the set of the roster the proposal names" | "named: the set at the roster head the counted row names (CC 2.7.4)" | the words of the `named` value; `spec_from_policy` reads the word `named`, not its gloss. Not a change of any answer (the seat lane reads the head the row names already, `KEY_IN_ROOM`, `WINDOW_BOUND`) |
| `governance_policy.json` | `decider` | one line: `enact_votes = enact_num * base // enact_den + 1` | two lines: `enact_votes = base` where the fraction is the whole base, else the old line | `spec_from_policy` `frac`. **Built** (section 3). `tables::law_from_tables` already read n/n as the whole set |
| `governance_policy.json` | `families[family_lone_admit].enact`, `.enact_rule` | `{1,1}`, `fraction` | `null`, `none` | as the tsv row above |
| `governance_policy.json` | `families[moderation_action].enact`, `.enact_rule`, `.corridor`, `.note` | as the tsv row above | as the tsv row above | as the tsv row above |
| `governance_policy_vectors.json` | `_meta.policy_sha256` | `48f8195b…` | `55fc802e…` | none (the parent's `check_door.py`, not carried) |
| `governance_policy_vectors.json` | `rule_vectors[family_lone_admit]`, 5 vectors (votes 2, 3, 5, 9, 100) | rule `fraction 1/1`, a vote count | rule `none`, votes `null` | none (for reading) |
| `governance_policy_vectors.json` | `rule_vectors[moderation_action]`, 5 vectors (votes 1) | rule `role_at moderate 1`, votes 1 | rule `none`, votes `null` | none (for reading) |

Count of policy cells: 4 (tsv) + 9 (json) + 11 (vectors: the hash, 5 and 5) = 24.

### 2C. The generated Rust tables (rc24 `9042a4ae…` against rc26 `5a52fabc…`), read from `tools/family_placement.py` run in a scratch copy

| Table | Family | Was | Now | Read by |
|---|---|---|---|---|
| `signers_table.rs` | `accord:human_dignity` | `Rule(SeatRole("holder"))` | `Undecided` (rc26: `who: nobody`, "no holder signs the leaf, and a row under it is out of role", CC 3.4.1) | `signers::may_sign`. **Rule change** (R2) |
| `signers_table.rs` | `age_assurance:{level}:{band}:{version}` | `DelegatesTo("infra:attest_assurance")` | `DelegatesTo("assure:age")` (CC 3.4.11) | `signers::may_sign`; `check_age.py`. **Rule change** (R3) |
| `signers_table.rs` | `identity:occurrence` | `who: [SelfKey]` | `who: [SelfKey, OwnerOfSubject]` (CC 3.3.6) | `signers::may_sign`. **Rule change** (R4) |
| `signers_table.rs` | `mesh_config:{key}` | `Undecided` | `Rule(SeatRole("holder"))`, via none (CC 4.2.1) | `signers::may_sign`. **Mechanical, agrees with `mesh_config`** (section 3) |
| `kept_table.rs` | `group:roster` | `Barred` | `PerSelector([("*", true)])` (rc26 authorship `verb=withdraw & act=own => authored ; counted`) | `withdraws::kept`. **Rule change** (R5) |
| `kept_table.rs` | `objection:{state}` | `May` | `Barred` ("Only the key that signed an answer withdraws it.", CC 3.3.6.4) | `withdraws::kept`. **Rule change** (R6) |
| `erasure_table.rs` | `observation:result:{kind}` route | `Undecided` | `Purge` ("purge (steward purge on a cosigned notice)", CC 2.4.1.1) | `erasure::may_erase`. **Rule change** (R7) |
| `erasure_table.rs` | `act:ack` descent | `Row` | `Nothing` ("A private room's widening names the duty holder's receipt and waits for it, and so does an effect that cannot be undone.", CC 2.7.10) | `erasure` descent. **Rule change** (R8) |
| `audience_table.rs`, `data/family_placement.json` | header, `FAMILY_MODEL_SHA256`, `source` (branch, commit, sha256) | rc24 | rc26 | `family_placement.py --check` |

Count: 8 cells of a table, and the pin lines (section 2C has no other change: every placement and blind list is the same).

### 2D. `constitution/constants.tsv` (pinned `v1.0-rc23-pre10` `dccf056`) against rc26

| Row | Was | Now | Read by |
|---|---|---|---|
| `phone_relay_default` | "relays while charging on an unmetered network…" | "relays while charging on Wi-Fi that is not metered…" (CC 5.4.6) | nothing reads it |
| `file_manifest_max_bytes` | absent | 8,388,608 bytes (8 MiB): a file-tree manifest blob is never longer, and its length is checked before it is decoded (CC 3.1.2.1) | no constant here holds it; the kernel reads no blob length (the bytes are Verify's). **Rule change** if the kernel is to answer it (R9) |
| `default_trust_score_floor` | score ≥ 0.7 … (CC 4.4.3.33) | row gone | nothing reads it |
| `retirement_objection_window_secs` | absent | 300 s: the objection window of a planned retirement, unless the decider's record names a longer one (CC 7.5.5) | no constant here. **Rule change** if a planned retirement is built (R10) |

Count: 4 rows. `mesh_config_keys.tsv`: 0 cells (the registry here is rc26's). `governance_policy_acts.tsv`, `consensus_protocols.tsv`: 0 cells.

### 2E. Tables here or cited that nothing in the kernel reads cell by cell

- `data/transitions.json` (184 families, rc19-era): at rc26, 202 families; 24 families added (`act:ack`, `admission:unit`, `ballot:moderation_action`, `ballot:moderator_decline`, `contribution:{subject_kind}`, `delivery_ack:{stream_id}`, `duty_seat:end`, `holon:claim`, `holon:stake`, `location_proof:{version}`, `mls:commit`, `mls:key_package`, `mls:leaf_vouch`, `mls:welcome`, `observation:result:{kind}`, `provenance:file_manifest:{target}`, `regard:{subject_kind}`, `stream:head`, `study:comparison`, `study:link`, `study:statement`, `study:use`, `view_consent:{class}`, `window:{state}`), 6 removed (`cosign:{state}`, `delivery_receipt:{stream_id}`, `lineage_witness:{stage}`, `transparency_log:consistency`, `transparency_log:cosigned:{tree_size}`, `transparency_log:inclusion`), 52 transitions added, 18 removed, 48 cells changed among the kept. Read by nothing (`key_plane_model.py` is not carried; `PROVENANCE.md` lists it only as the source). 148 cells counted here (30 families, 70 transitions, 48 cells).
- `data/divergences.json`, `.tsv`, `divergences/`: 57 lines of the list differ from rc26's `manifests/divergences.tsv` (126 lines). Read by `tools/divergence_counts.py`, which counts. 57 cells counted here.
- `signed_object_v2.tsv` (wire member table) against `d5d42bf`, which `WIRE_MAP.md` cites: 2 member rows removed, 476 added (33 objects new: `build_approval`, `capacity_*`, `chunk_manifest`, `config`, `consent`, `consent_replication`, `content_body`, `content_class`, `duty_lay_down`, `duty_seat_end`, `file_manifest`, `holon_stake`, `location_proof`, `mesh_config`, `mls_commit`, `mls_key_package`, `mls_welcome`, `moderation_ballot`, `moderator_acceptance`, `moderator_ballot`, `moderator_decline`, `observation_result`, `quarantine`, `reconsideration`, `slashing`, `study_*`, `trace`, `view_consent`), 34 changed. Not a copy; the wire pages read it in prose. 512 cells counted here.

### Count

Cells that differ, counted by file: family model 49; policy 24; generated tables 8 (each also a cell of 2A, counted once there); constants 4; transitions 148; divergences 57; wire members 512; 794 in all, of which 8 generated-table cells are counted once, inside the 49. **Of these, the cells a model or the crate reads: 8 generated-table cells, the policy cells of two families, the `decider` gloss and the constants row none reads.** The rest are read by nothing.

## 3. Built (mechanical, model first; no copy of any table made)

Each has a case where an answer changes and the existing cases keep theirs (`check_policy_spec.py` ends `ok: 21 families, 8 give a table; … 40 of 40 plants caught`, the same line as before).

1. **An Enact that is the whole base is every voice** (`decider`, rc26). `window.spec_from_policy` read "strictly more than 2/2 of the base", which no number of voices meets; it now reads 1/1 and 2/2 as the whole base with the row's floor (`("atleast", n, d, floor)`), for the Enact only. Crate: `window.rs` `frac(..., enact: true)`, `How::AtLeast`. Cases W1, W2 (changed answers: a table, where a never-met clause stood), W3 (2/3 unchanged). Plant `whole_base_unread` (model, crate plant in `tools/kernel_crate_plants.sh`).
2. **A row with no Enact never lands by assents** (`family_lone_admit` at rc26, "assents don't shorten its window"). A two-path row whose `enact_rule` is `none` has no Enact clause at once and none at the close; a mirror with none is still refused. Cases W4, W5 (answers change: refused `enact_rule unknown` before, a table without the clause now), W6 (unchanged). Plant `enact_none_unread`. The vendored `family_lone_admit` row still has 1/1 and still refuses on its cancel cell; the real row is read when the table is copied.
3. **The `mesh_config:{key}` signer cell** is `seat_role(holder)`, via none, at rc26. `mesh_config.py` and `mesh_config.rs` read the signer as a holder of a bundle the row names in `refs.head`: the same rule. No change to `mesh_config`. The generated `signers_table.rs` changes from `Undecided` with the copy.
4. **`election_open`.** Nothing reads it: no model (`seat.py`, `window.py`), no crate source, no fixture. The policy row is gone since rc24 and the README keeps the history. What the text has in its place: CC 4.5.13 "The moderator election", "nothing signed opens an election"; the election is named by the rows every node holds (`ELECTION.md`). One stale phrase fixed: `WIRE_MAP.md` (the `policy` line of the wire table) named `election_open` for an opening.
5. **`cosigned_by_key` is required.** For a host: `StandingRow::cosigned_by_key()` has no default; a host states it for every row it presents (a binding the node's key did not sign: false). Before, an impl that said nothing read every binding as cosigned, so an owner the key never agreed to could be in force. Model: `check_conferral_two.half_of` raises `Unstated` for a binding row that states no `half`; every builder of a binding row states it (`half: False`); plant `half_default_unread`, caught by one case. The seat lane states `half: False` (it reads each signature itself). Adapters that must state it: `src/seat.rs` `StandsOn` (states true), `tests/conferral_two.rs` `SRow` and `tests/manifest_ends.rs` `SRow` (both read `half` from the fixture, required for a binding), `tests/manifest_rows.rs` `HRow` (states true: the model's rows there are all cosigned). External hosts: Persist's `PRow` (told 2026-12-28). There is no crate plant for a required method: the compiler refuses an adapter that leaves it out.
   Fixtures to regenerate (done in this tree): `conferral_two.json`, `manifest_ends.json`, `manifest_rows.json`, `policy_spec.json`.

## 4. Rules that change (the maintainer's decisions of 2027-01-01 are sections 6 to 8)

| | Cell | What rc26 says | What the kernel does now |
|---|---|---|---|
| R1 | `moderation_action` (enact `none`, corridor `community`) | "a holder of `moderate` rules alone by an act of the duty, a withhold or an approve-to-keep, and no vote of a holder resolves the window; on the moderators' absence a strict majority of the members who voted, never fewer than two voices; any member proposes and any member lands the fallback" (policy row note) | `window.py` builds `WINDOWS["moderation_action"]` from the `role_at` branch at import: a moderator's ballot `for` lands, `against` refuses, at once. Copying the row refuses that branch (`enact_rule unknown`) and the model fails to import. The scenes of `window_adversary.tsv` and the moderation model read the old ruling of 2026-11-28 |
| R2 | `accord:human_dignity` signer `nobody` (CC 3.4.1) | "no holder signs the leaf, and a row under it is out of role" | a holder signs it (`SeatRole("holder")`) |
| R3 | `age_assurance:…` via `delegates_to(assure:age)` (CC 3.4.11) | a delegation under a root the reader trusts, by `assure:age` | `infra:attest_assurance` |
| R4 | `identity:occurrence` signer `[self, owner_of_subject]` (CC 3.3.6) | "an agent's identity: its owner only, and a row a key of the agent authors adds no key" | `self` only |
| R5 | `group:roster` withdrawal: authored on `verb=withdraw & act=own`, else counted (CC 2.4.1.1, 3.1.3) | the subject may withdraw where one party authors it | `Barred` (every row counted) |
| R6 | `objection:{state}` not withdrawable by the subject (CC 3.3.6.4) | "Only the key that signed an answer withdraws it." | `May` |
| R7 | `observation:result:{kind}` erasure route `purge` (CC 2.4.1.1) | steward purge on a cosigned notice | `Undecided` |
| R8 | `act:ack` descends `nothing` (CC 2.7.10) | "A private room's widening names the duty holder's receipt and waits for it, and so does an effect that cannot be undone." | `Row` |
| R9 | `file_manifest_max_bytes` 8 MiB (CC 3.1.2.1) | a file-tree manifest blob is never longer, and its length is checked before it is decoded | no kernel answer; a byte fact is Verify's |
| R10 | `retirement_objection_window_secs` 300 s (CC 7.5.5) | the objection window of a planned retirement | no planned retirement here |
| R11 | `observation:*` families' `authorship` (`verb=withdraw => authored ; subject`), 3 families, and `group:roster` | who authors a withdrawal of an observation | `tools/kernel_vectors.py`'s door check reads `authorship` (the value now has arms)  |
| R12 | the 15 `body` cells, 3 `lifecycle`, 2 `subject_rule`, `freshness`, `governance`, `replication` of `observation:result:{kind}` and the `read_by`, `names_head`, `standing_act`, `emitter_class` cells of the ballot and window families | wire members and reading words of families the kernel does not read by these columns | nothing reads them; listed so the copy is not a surprise |

The copy is section 0.

## 5. Scene files to regenerate after the copy

`policy_spec.json`, `window_bound.json`, `tables.json`, `seat.json` (its law comes from the policy tables), `acts.json`, and with R1 the moderation and window scenes (`moderation.json`, `window*.json`); with R2 to R8 the fixtures of `signers`, `kept`, `erasure` and `audience` (`kept.json`, `withdraws.json`, `erasure.json`, `signers.json` and `audience.json`), and `lock_table`'s check (`check_lock_table.py` reads `data/family_model.json`'s family list: it holds, the list of 202 is the same). Run as `--only=` with an equals sign, one list, after the last edit.

## 6. What R2 to R8 and R11 changed (built with the copy)

The text was read from the Constitution's `constitution/part_3_the_namespace.md` at `a12d360f` (sentence numbers are the text's, not the table notes). For each: the case whose answer changes, the existing case it
replaces, the planted break that catches it.

| | The sentence (at `a12d360f`) | Model and check | Case whose answer changes | Planted break |
|---|---|---|---|---|
| R2 | CC 3.4.1: "No holder signs it: accord authority gives no verdict on an agent's conduct (CC 4.2.1). The leaf is listed so that the closed set names it, and a row under it is out of role." | `signers.py` reads the cell; `check_signers.py` | "accord:human_dignity: a holder signs nothing under it": was admitted, now `undecided accord:human_dignity` | `undecided_admits` (model); crate plant "signers: a holder signs accord:human_dignity" |
| R3 | CC 3.4.11 and 3.4.7: `age_assurance:*` is signed by an age assessor who holds `assure:age` under a root the reader trusts, and is not the subject; the duty is held by a person or an institution, "not an `infra:*` scope" | `check_signers.py` | "age_assurance: a delegate of an age assessor (assure:age)" admitted; a delegation named `infra:attest_assurance` now refused (the replaced case of the old name) | `delegate_unread`, `delegate_any`; crate plant "an age assessor's delegate is the old attest_assurance" |
| R4 | CC 3.3.6, "An agent in several places": "Under an agent's identity an occurrence adds a key only where the agent's owner authors it and it states the class `agent`. One that a key of the agent authors adds no key" | `check_signers.py` | "identity:occurrence: the subject's owner" admitted (was refused: the cell was `[self]` alone) | `owner_unread`; crate plant "an occurrence is signed by the key alone" |
| R5 | CC 2.4.1.1 and 3.1.3 (`group:roster`, authorship `verb=withdraw & act=own => authored ; counted`) | `withdraws.kept` (`check_kept.py`), `check_withdraws.py` | "group:roster: the act is the named party's own" not kept (admitted, was kept); no act presented stays kept (fail closed) | `table_kept_unread`, `table_star_unread`; crate plant "a roster row is barred from its named party's withdrawal" |
| R6 | CC 3.3.6.4: "Only the key that signed an answer withdraws it." | `check_kept.py`, `check_withdraws.py` | "objection:{state}, a named party may not withdraw an answer": kept (was admitted); the signer's own withdrawal is admitted | `table_kept_unread`; crate plant "an answer may be withdrawn by a named party" |
| R7 | CC 2.4.1.1: the steward purge on a cosigned notice erases `observation:result:{kind}` (the route was undecided) | `check_erasure.py` | "observation:result: a steward purge erases the statement": was `route_undecided` | `held_refuses`-family plants of the route, and the crate plant "an observation result has no purge route" |
| R8 | CC 2.7.10: "A private room's widening names the duty holder's receipt and waits for it, and so does an effect that cannot be undone." | `check_erasure.py` | "act:ack: a withdrawal drops nothing": was `erase row`. The old case "an undecided route with descent row" moved to `view_consent:{class}` (still undecided, still `row`) | crate plant "an acknowledgement's withdrawal drops the whole row" |
| R11 | CC 2.4.1.1 and 3.1.9.4 (`observation:*`: `verb=withdraw => authored ; subject`), CC 2.4.1.1 and 3.1.3 (`group:roster`) | `tools/kernel_vectors.py`, `family_check`: the arms are read term by term (`verb=`, `act=`, `leaf=`, `identity=`; `&` joins terms) | none: `python3 -I tools/kernel_vectors.py --check` says `every set matches` | none; the door check has no plant (asked below) |

Existing cases changed: in `check_signers.py` the one case "age_assurance: a delegate of an attester" (replaced by three); in `check_erasure.py` the family of "an undecided route with descent row"
(`act:ack` to `view_consent:x`, and the header comment). No other existing case changed its answer; `check_kept.py`, `check_withdraws.py`, `check_erasure.py`, `check_signers.py`, `check_audience.py`,
`check_blind.py`, `check_lock_table.py` end `ok`.

**R4: does the seat reading follow the new cell?** No. Only the signers table does. `KEY_KIND.md` (draft 3) and `KEY_IN_ROOM.md` say a further key of an agent, added by its owner's `identity:occurrence`, is not read
yet: such a key "reads by the person's list" until the reading of an agent with several keys (`KEY_KIND.md` item 8 of its list, limit vii of 0.18.0); `seat.py` reads `identity:occurrence` only as a self-roster offer
(`self_roster_add`), never as an owner's add of an agent's key. The cell says who may sign the row; the text's other half, "a row a key of the agent authors adds no key, whatever class it states", is a reading of
what the row concludes and is part of that unbuilt reading. (The cell keeps `self`, so a key of the agent signing an occurrence about itself still passes the signer check and then adds nothing.)

**R9.** `file_manifest_max_bytes` (8,388,608 bytes, CC 3.1.2.1) is a fact the host states to the kernel where a manifest is read. No kernel function takes a bound: `manifest::Blob::Held` carries the blob's length
(`len`, compared with the row's `manifest_size`) and the codec's token (`codec`, "passed through"), and a host whose decode refuses a blob over the bound states that refusal as the codec token. The bound itself stays with
Verify. **R10 and R12** stay as in section 4.

## 8. R1, `moderation_action`: the second piece

**The text** (CC 4.5.13 at `a12d360f`, `part_4_composition_governance.md`): "A moderator rules by an act of the duty, a withhold or an approve-to-keep, and a holder's vote resolves no window alone" (end of "A moderator's approve-to-keep");
"On their absence, the community vote carries ... tallied by a strict majority of the members who voted ... the floor is two voices"; a ballot that names no head "is a member's vote, a moderator's too". The row (`data/governance_policy.tsv`): enact `none`, floor
`more than 1/2 of those who voted, at least 2 voices`, corridor `community`, note "a holder of `moderate` rules alone by an act of the duty ... and no vote of a holder resolves the window".

**What the kernel already answered for a report (0.15.0, `REPORTS.md`, `moderation.py`).** A moderator's act on a report is a withhold (`withhold_reading`, `report_word`) or an approve-to-keep (`keep_counts`), read by the end of the seat
(R1, R11, R12 of `REPORTS.md`); the members' vote is `read_vote`, taken from two outcomes of the window table. The reading of the moderator's act is already the new rule: no function of `moderation.py` reads a moderator's ballot as resolving the window. The
window table the report's vote was read from was the old one.

**Who still asked the old window** (the `role_at` branch of `spec_from_policy`, `WINDOWS["moderation_action"]`), function by function:

| Where | What asked it | Now |
|---|---|---|
| `window.py` `spec_from_policy`, mirror branch | `er.kind == "role_at"`: a holder's ballot `for` landed, `against` refused, at once (`One` over the role); the members' count at the close | the branch is gone; `er.kind == "none"` gives the members' count at the close only; a `role_at` enact is refused (`enact_rule` unknown). Planted break `holder_ballot_resolves` puts the old clauses back |
| `window.py` `rule`, the met-clause loop (`holders_disagree_unread`) | two holders' disagreeing ballots resolve nothing (only the `role_at` clauses could disagree) | removed with its plant: no table has two at-once clauses over one role with different outcomes. The first met clause resolves |
| `window.py` `moderation_action_world` (9 scenes) and `window_adversary.tsv` lines 69 to 77 | the ruling of 2026-11-28 | rewritten to the rc26 row; two scenes change (below) |
| `window.py` `WINDOWS["moderation_action"]` | built at import from the row | built from the rc26 row: no clause at once, one clause at the close |
| `check_policy_spec.py` | the `DIFFERS` and `MIRROR_SOURCE` texts for `moderation_fallback` (the older hand table); the plant `holders_disagree_unread` | texts updated; the plant replaced by `holder_ballot_resolves` (caught by 3 rows) |
| crate `window.rs` `spec_from_policy` (the `("role_at", f, k)` arm) and `outcome_bound` (`met_once`/`one_over`/`disagree`) | the same two readings | the arm is `("none", f, k)` (members' count at the close); `outcome_bound` returns the first met at-once clause; crate plant "two holders' disagreeing acts resolve" removed |
| `moderation.py` `read_vote`, crate `moderation.rs` `report_state`, host path (`ADOPTING.md`: "run `window::outcome_bound` twice with the `moderation_action` table") | the table, which is the row's | no code change: the table the host builds from the row is now the members' count only. A holder's `for`/`against` ballot is a voice, not a resolution |
| `moderation_fallback` (hand-written, `window.py`), and every scene that opens a `moderation_fallback` window (`check_reports`, `check_moderation`, `check_key_in_room`, `check_window_person`, `check_lock_windows`, `check_agent_seat`, `attacks`) | a moderator's `answered` at once (one word, one outcome), the members' `fallback` at the close | not the old ruling: it has one outcome for its one word, and stays as it is. It is not the row's table (the reference check lists it as differing, as before) |

**Scenes whose answer changes** (`moderation_action_world`, `window_adversary.tsv` 69 and 70; all other scenes of the world keep their answers):
- "a moderator's ballot for resolves the window at once": was `landed`, now `open`;
- "a moderator's ballot against resolves it at once": was `refused`, now `open`.
The scene files that carry the windows and the policy (every fixture that lists `WINDOWS` or `policy`) regenerate from the new row: `policy_spec.json`, `window_bound.json`, `seat.json`, `acts.json`, `acts_person.json`, `tables.json`, `law_tables.json`,
and the fixtures that embed the law (the list in the commit). `window_adversary.tsv` is hand-kept in this tree (it does not reproduce from `adversary_table()`: 22 other lines differ, as before): only lines 69 to 77 were rewritten.

The two readings do not differ in a way the text leaves open, except the one question below.

## Asked

1. `tools/kernel_vectors.py`'s door check (R11) has no planted break of its own, and the vector sets it checks carry no row that an arm decides between (a withdrawal of a roster row signed `authored`). Shall a
   case be added to the vector generator for a roster withdrawal by its own signer, so that the arms are exercised? Nothing in the tree asks it yet.
2. CC 4.5.13: "A `for` that names a head is an approve-to-keep and never a vote, also where it does not count as one." In the model the approve-to-keep is a row of its own kind (`approve_keep`) and never an answer of the window; on the wire both are
   `ballot:moderation_action` rows and the difference is `refs.head`. Which function takes a `for` that names a head out of the answers the window counts: the host's adapter, or a function of the crate? This tree has none (`ADOPTING.md` now
   says the host does it). Until it is answered a host that hands such a ballot to the window counts a voice that the text says is no vote.


## 9. What a host has to change at the re-pin

Each item names its rule (sections 3, 4, 6 and 8). The pin is `a12d360f`; the head of `rc26` read at the build was `88705e21` (one commit later: `claims.tsv`, digests, `csd4_chain.json`, `divergences.json`, a tool; none of the nine files this tree copies differs).

**Signatures**
- `accord_halt::Invocation` drops `seq` and `at` and gains `asserted_at` (the row's own field, in the unit of `valid_until`). A host states the row's `asserted_at`, not the order or the instant at which it admitted the row. (The replay rule, CC 4.2.1.1.)
- `standing::StandingRow::cosigned_by_key` has no default. A host states it for every row it presents: true where the node's key signed the binding, false where it did not; a row that is no binding is not asked. (Section 3, item 5.)
- The policy tables a host builds a window from are the `rc26` rows: `family_lone_admit` has no Enact; `moderation_action` has no Enact and its corridor is `community`. A host that copied the `rc24` rows copies these.

**New facts and changed facts**
- A second `notify` or `drill` row is read per key: a row is a second row only where the SAME key signed the earlier row, of the same kind, with the same `invocation_id` or `nonce`; the order is `asserted_at`, a tie to the greater row id; and it is a second row only while its `asserted_at` is before the earlier row's `valid_until` (before: at or before). (The replay rule.)
- A ballot that names a head on `ballot:moderation_action` is an approve-to-keep and never a vote. Nothing in the crate takes it out of the answers a window counts; the host's adapter does (`ADOPTING.md`). Asked below, section "Asked", item 2. (R1.)
- A withdrawal of an `observation:*` row or of a `group:roster` row: the host states who authored it (`tools/kernel_vectors.py` reads the family's `authorship`). (R11, R5.)
- The refusal words: none renamed in this piece (see "Renames owed" in `crates/ciris-kernel/REFUSALS.md`; `rc26`'s list has `namespace_family_unregistered`, `subject_outside_audience` and `duty_acceptance_adult_unstated`, each still served under the crate's old word).

**Answers that differ on stored rows**
- The count of the whole base: an Enact of 1/1 or 2/2 is every voice (it was never met). A row with no Enact never lands by assents. (Section 3, items 1 and 2.)
- A host that called `window::outcome_bound` on a table it built from the `rc24` rows gets other answers; see the next section.

## 10. What a stored room reads differently

| A stored row or room | Read before | Read now | Rule |
|---|---|---|---|
| a holder's `for` on a `moderation_action` window | landed at once | open; the members' count at the close resolves it | R1 |
| a holder's `against` on the same window | refused at once | open | R1 |
| two holders' disagreeing ballots on it | resolved nothing | each is a voice; the count resolves | R1 |
| a row under `accord:human_dignity` signed by a holder | admitted | undecided | R2 |
| an `age_assurance` delegation named `infra:attest_assurance` | admitted | refused; `assure:age` is admitted | R3 |
| an `identity:occurrence` signed by the owner of its subject | refused | admitted by the signers table; the seat reading adds no key of an agent (unbuilt) | R4 |
| a `group:roster` row withdrawn by the party the act names, where `act=own` | kept | not kept | R5 |
| an `objection:{state}` withdrawn by a party other than its signer | admitted | kept | R6 |
| a steward purge on an `observation:result:{kind}` row | route undecided | erases the row | R7 |
| the withdrawal of an `act:ack` row | erases the row | drops nothing | R8 |
| an Enact of the whole base (1 of 1, 2 of 2) | never met | met by every voice | whole-base count |
| `family_lone_admit` assents | landed it at once | land nothing; no Enact | no-Enact rule |
| a second `notify` or `drill` row of another key | a second row | a row of its own | replay rule |
| a second row of the same key, its `asserted_at` equal to the earlier row's `valid_until` | a second row | not a second row | replay rule |
