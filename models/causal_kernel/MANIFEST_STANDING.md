# Does this manifest row stand (kernel 0.9.0, rules page, DRAFT 3: CC's six further answers folded in, 2026-12-22)

Text: CIRISConstitution rc24 `214a9d7`, CC 3.1.2.1 (lines `P3:n` of part 3), CC 4.2.1, CC 4.5.5, CC 2.7.7,
CC 2.4.1.1, CC 3.1.3.2. Order of authority: the text, then what shipped, then fail-closed.
CC's answers to the ten questions are folded in and listed at the end; none needs a text change.

## 1. The question and the answer

For one reader and one manifest row `m`, over the rows the reader holds:

- **Stands**: every line below holds. The answer also says whether the descriptor check was made
  (`blob_checked`): a build or tree row stands without its blob, and no host reads that as bytes verified.
- **Refused(row, token)**: a row the reader holds is the wrong one (P3:159). The token is a line of the
  verdict table; the row is `m` or, for a build that composes, the cited row that failed (P3:198).
- **Waits(rows or parts)**: nothing held is wrong and something needed is not held, or not yet counted.

A wait is never a pass and never a refusal. The answer is a function of the held set: no arrival order,
no clock, no bytes. The caller supplies the facts that need bytes (section 6).

`m` is one of three kinds, by its family: a build manifest (`provenance:build_manifest:{target}`), a
file-tree manifest (`provenance:file_manifest:{target}`), an approval (`agent_files:build:{target}`).

## 2. What the caller presents

- `m`, with: signer, `refs.head`, `refs.also.stands_on`, `refs.also.cites`, its project, version and
  target, whether it is a `supersedes` and of which row.
- Every held row of the same signer, project, version and target (the slot's rows), in full: no cap.
- Every held `withdraws` and `supersedes` naming a row of the slot.
- The grants whose `sub` is the signer, each with every voice, its scope tokens, its `projects`, the
  bundles it names, and every counted withdrawal of it.
- Every `membership:acceptance` and `membership:decline` answering one of those grants, every withdrawal
  of one, and the owner-bindings of the signer's key with their re-bindings.
- The root (bundles and the reader's heads), as `Root` already takes them.
- For each row `m` cites: the same, to any depth.
- Receipts of `m` (CC 2.4.1.1).

A caller that bounds any of these says so (`complete: false` for that part) and the answer **waits** on
that part. A bound never turns into Stands or Refused (CC, 2026-12-21). The two lines that read an absence of
receipts (8 and 16) cannot refuse while the receipts part is bounded: they wait on it (the reference's choice).

## 3. The grant judged

The grant is the one `m` reaches by its own names: `m.stands_on` is an acceptance, and the acceptance
names one grant in `refs.answers` (P3:85, P3:110). No other grant is tried. (As shipped, every grant of
the signer was tried in row-id order; that reading is dropped.)

- `m` carries no `stands_on`, or the row named is held and is not an acceptance:
  `build_row_stands_on_nothing`. It is named after the three lines of 4.1 and before the grant's lines (the
  reference's order; the lines of 4.2 to 4.4 are not read without a grant).
- The row named is not held: wait on it.
- The grant the acceptance names is not held: wait on it.
- The grant is named only through the acceptance; if that acceptance answers another grant of the signer, that grant
  is the one judged.

## 4. The lines, in the order they are named

Where several lines fail, the answer names the first in this order. The text fixes the order of 4.1's
three; the rest is this page's, and it names the refusal without changing the verdict (CC 1). The blob's
refusals (section 6) are named before the lines of 4.1 (the reference's order, as shipped: the row, then the blob,
then the grant); within them the first failure in the order of section 6.

### 4.1 The manifest row's own slot

1. `build_manifest_withdrawn`: a `withdraws` of `m` that stands under any rule of CC 2.4 is held
   (`withdraws::admits`: the signer, and by rule 5 the owner of an `agent` key) (P3:142; CC 5).
2. `build_manifest_superseded`: a `supersedes` of `m` by the same signer is held, from any slot. A
   `supersedes` by another signer concludes nothing (CC 2.4; CC 4). A later withdrawal of the superseding row
   does not restore `m`.
3. `build_manifest_equivocation`: another held row of the slot, not withdrawn, differs from `m` in its
   descriptor, and neither supersedes the other (P3:114, P3:137). Both are refused. Two rows that
   each supersede a third and differ from each other are this case (CC 3). It applies per family, to a
   tree manifest and an approval alike; an approval's slot is the signer, the blob's project and
   version, and the family's target, and "differ" is citing different blobs, so an approval's
   equivocation waits until both blobs are held (CC 10).

These three are decided from held rows alone, so they refuse even while the grant still waits.

### 4.2 The grant

4. `grant_other_grantee`: the grant's `sub` is not `m`'s signer.
5. `pipeline_grant_out_of_role`: the grant carries `projects` and a scope token that is neither
   `infra:attest` nor below it (CC 4.2.1 bound 1). One grant may carry several tokens (P3:83, P3:196).
   `infra:attest:provenance` is in role: it reaches both provenance families and not
   `agent_files:build` (CC 6). A token below a family's stem is in role and does not reach the family:
   `build_manifest_scope_not_granted`.
6. `build_manifest_scope_not_granted`: no scope token of the grant covers `m`'s family token under
   `seat::covers` (CC 4.5.5). Tokens: `infra:attest:provenance:build_manifest`,
   `infra:attest:provenance:file_manifest`, `infra:attest:agent_files:build`.
7. `build_manifest_project_not_granted`: the grant has no `projects`, or does not list `m`'s project
   (P3:108). For an approval the project is the blob's (section 6).
8. `grant_withdrawn`: a counted withdrawal of the grant is held, and `m` has no clean receipt, as CC 2.4.1.1 and the
   conferral-end rules (E1 to E8) read "clean" (P3:161; `standing::answers`; CC, 2026-12-22): a receipt that has the end in
   its past is not clean; a row signed after the end (it names the end, or its head is after the end's head) is not made
   under the grant; an end from an older head than one in its own past concludes nothing (E1), so `m` stands. The grant is
   ended for `m` where the rule that decides it under the grant is E4 (names the end), E3 (a later head, or one say) or E2
   (counted at its own head, not in force).
9. The grant's count: short of a strict majority, or no voice yet: **wait** (P3:137). The count is over
   the holders in force at the reader's own heads (P3:85, CC 3.2 T6): `Root::grant_in_force`, with
   `grant_count_short` read here as a wait. `grant_voices_not_in_force` and `grant_scope_not_in_force`
   are not lines of the table: the grant does not resolve at this reader, and the answer **waits**
   (CC 7). A grant that names a bundle the reader does not hold, or one that is no bundle of the lineage, is not
   counted at this reader: wait (the count input's value `bundle_not_held`, the same unresolved wait).

### 4.3 The head

10. `build_row_other_head`: `m.head` is held and is neither a bundle the grant names nor a descendant of
    one; an Invalid bundle is no bundle of the lineage (P3:85). Descent from any one named bundle is
    enough.
11. `m.head` not held, or its count not met: wait.

### 4.4 The owner's answer

12. `grant_contested`: an acceptance and a decline of the grant by the same owner both stand.
13. `grant_declined`: the owner's decline stands. Terminal. A decline by any other key is no decline
    (P3:163) and is not read.
14. `acceptance_other_grantee`, `acceptance_by_grantee`, `acceptance_not_by_owner`, `acceptance_other_scope`,
    `acceptance_withdrawn`, named in this order, of the acceptance `m` names. `acceptance_other_grant` cannot arise:
    section 3 judges the grant the acceptance answers, so it is no value of the answer (the token stays in the table).
    The grantee's own signature and a signer that is not the owner come from `standing::owner_of` (section 8).
15. `acceptance_other_binding`, `owner_binding_other_key`, `grantee_has_no_owner`: `standing::owner_of` and
    `standing::answers`, with the table's token names. A cited binding not held: wait on it.
16. A re-binding of the acceptance's binding, held: `m` is in force for nobody unless receipted
    (P3:110; `standing::answers`), read the same way under the binding's own record: a re-binding is its end, and only
    the owner's clean receipt keeps the row. Its token is `acceptance_other_binding`.
    `grantee_has_no_owner` is two live owners, or a person's key. An acceptance that cites no binding, and one whose cited
    binding is ended, are `acceptance_other_binding`; where both lines apply, `acceptance_other_binding` is named. No
    negative read is made (CC, 2026-12-22). Two live owner-bindings of the grantee's key held, with a cited binding the
    reader does not hold: the answer waits on that binding, and `grantee_has_no_owner` is not named (its line requires that
    the reader holds every binding the acceptance cites).

### 4.5 Builds that compose

17. Each row in `m.cites` that is a manifest row is judged the same way, under its own signer's grant.
    Not held: `m` waits on it. Waits: `m` waits. Refused on a line of the table: `m` is
    `Refused(that row, that line)` (P3:198). A cycle cannot arise (a row's id covers its refs; CC 8); the walk
    keeps a visited set and waits if it ever meets one, and the model spends no state on it.

## 5. Refuse and wait together

A refusal decided from held rows is given even where another part waits (P3:159: a held row that is the
wrong one). Among refusals, the order of section 4. With no refusal, every wait is listed. Each refusal line is stable as rows are
added, except where the text names a later row that lifts it: a clean receipt lifts `grant_withdrawn` and the
re-binding line (4.2 line 8, 4.4 line 16); a withdrawal of the slot's other row lifts equivocation; a withdrawal of
one of the owner's two replies lifts `grant_contested` (CC 2.7.7 rule 6). A lone decline stays terminal.

## 6. Facts that need bytes (caller-supplied)

The crate decodes nothing and hashes nothing. Per manifest row the caller states raw facts, never a verdict, and the kernel
compares them with the row:

- blob not held;
- blob held and the host did not read it (`Unread`): the descriptor check is not made;
- blob held and read: its length, its digest, the codec's token where it fails its own format (a `build_manifest_*` or
  `file_manifest_*` token, P3:91-104), and the project, version and target it states.

The row states `manifest_size` and `manifest_hash` (a build or tree row; the table of CC 2.6.1.4) or `evidence_refs` (an
approval, P3:196). The kernel names `build_manifest_descriptor_mismatch` (P3:114, P3:196), the first failure in the text's
order. A build or tree row: its length against `manifest_size` (a fetcher checks size before hashing, P3:85), then its digest
against `manifest_hash`, then the codec's token, passed through, then project, version and target against the row's. An
approval: its digest among its `evidence_refs`, then the codec's token, then the blob's target against its own; its project and
version are the blob's, and the row carries no length. An approval whose blob is not held, or held and unread, waits (P3:196).
A build or tree row whose blob is not held stands, with `blob_checked` false (CC 2). `blob_checked` is true only where the blob
is held and the host read it.

## 6a. What the answer carries besides the verdict

- `signer_granted`: `yes`, `no` or `waits`, always computed, for the grant section 3 reaches. `yes`: lines 4 to 9
  of 4.2 all hold (right grantee, in role, scope covers the family, project listed, not withdrawn or receipted,
  count met). `no`: section 3 refuses, or one of lines 4 to 8 fails. `waits`: otherwise (the acceptance or grant not
  held, the count waiting, an approval's project unknown, a bounded grants or receipts part). It does not depend on
  the slot, on cited rows or on blob facts (but for an approval's project, which is the blob's).
- `grant` and `acceptance`: the ids judged, whenever section 3 reaches them, whatever the verdict.
- `other`: for `build_manifest_equivocation`, the lowest id of the held rows the row differs from; for
  `build_manifest_superseded`, the lowest id of the superseding rows.
- `supersedes`: the id `m` itself names, if it is a `supersedes`.
- `m` itself not held: the answer waits on it.

## 7. Not read

Lapse (P3:112) is about time, not standing, and stays outside this answer (CC 9). The boot statement and the
`attestation:*` rows that cite a manifest are other answers.

## 8. Where each fact comes from (the kernel owns the whole answer; written as the batches land)

`manifest::stands` reads a `View`; the facts below are produced by kernel functions over rows, so a host presents rows and
byte facts only. Batches A (the root's side), B (the owner's side) and C (the blob, withdrawals, the one call) are in.

- **Count** (`Grant.count`). `Root::grant_in_force(gid, reader)` is the grant's count at the reader; `manifest::count_of`
  maps its answer: `Ok` is `met`; `grant_count_short` is `short`; `grant_voices_not_in_force` and `grant_scope_not_in_force`
  are their own values; `grant_bundle_void`, `genesis_bundle_not_anchored` and `grant_bundles_not_antichain` are
  `bundle_not_held`, the unresolved wait: `grant_bundles_not_antichain` is no verdict line, the grant is not counted at this
  reader (an ancestor of a named bundle is no tip, CC 2.6.1.9, CC 2.7.8);
  `grant_unknown` is "the grant is not held" (wait on the grant). A reason not known reads as the unresolved wait, never as met.
- **Descent** (`descent(head, bundle)`). `Root::descends(head, bundle)` (P3:85): `yes` where the head is the bundle or the
  bundle is on its prev chain and the head is held, counted and not void; `head_not_held` where the head or a predecessor
  its count needs is not held (the chain by names stops at a bundle not held, and that is a wait, never `no`);
  `count_not_met` where it is held and its count is not met and nothing on the chain is Invalid; `no` otherwise, an
  Invalid bundle (void by S'' and T, refused on a ground no later row lifts, or built on one) included.
- **A counted withdrawal of a grant** (`Grant.withdrawn`, `Grant.withdrawal_waits`, line 8 and the wait of 8b). CC 4.2.1 (3):
  the holders end a grant by a `withdraws` of the grant row, counted by a strict majority of the holders of the bundle in
  force; the row names in `refs.head` the head it acts from. CC's ruling (2026-12-22): it is counted as the grant is. The
  count is a strict majority of the holders of the bundle it names in `refs.head`, and that bundle must be in force at this
  reader by the grant's own rule for its head: a bundle the grant names, or a descendant of one (`Root::descends`), on the
  reader's line (one of the bundles in force, or in the past of one; tips that fold under CC 2.7.8 are each on the line).
  `Root::withdrawal_counts(gid, head, signers, reader)` gives three answers. **Counts**: `grant_withdrawn` is named at line 8
  (unless `m` has a clean receipt). **Waits** (the grant or the reader's anchor is not held, the head is not held or its
  count is not met): `grant_withdrawn` is not yet named and the grant's answer stands as it was, with the wait
  `grant_withdrawal`; it does not change which refusals are given, and like every wait it prevents Stands; a clean receipt of
  `m` settles the row either way, so it does not wait then. **Nothing** (the head is Invalid, of another lineage or older
  than the grant's bundle, a sibling of a successor the reader acknowledged, or the signers are short): it counts nothing
  here. It is `rebind_counts` with two differences: the head must descend from a bundle the grant names, and "on the line"
  is any head in force or in the past of one (`rebind_counts` asks every head in force, which a tip that folds fails).
  `manifest::grant_end` folds the answers over every held withdrawal of the grant: counted where one counts, else waits where
  one waits, else none.
- **The owner of the grantee's key** (`Acceptance.owner_of`, lines 14 and 15). `standing::owner_of` now gives each fault of
  P3:149 to P3:155 its own name, in this order: the grantee's own signature (`acceptance_by_grantee`); the acceptance cites
  no row, or two, or a row that is no binding (`acceptance_other_binding`); a cited binding not held (a wait, `binding`);
  the binding names no key, or another key than the grantee's (`owner_binding_other_key`, P3:153); the acceptance's signer
  is not the owner the binding names (`acceptance_not_by_owner`, P3:149); the binding is ended, a re-binding of it in the
  acceptance's past (`acceptance_other_binding`). Until 0.9.0 the middle two were `acceptance_other_binding`. The table's
  "or is another owner's" under `acceptance_other_binding` and the wording of `acceptance_not_by_owner` meet where the cited
  binding is the grantee's live binding to someone else; it is named `acceptance_not_by_owner`.
  `manifest::owner_of_from` maps `standing::answers`' answer to the input.
- **grantee_has_no_owner** comes from exactly two places. (1) Two live owners: `standing::answers` reads a second binding of
  the node to another owner, neither re-binding the other and no re-binding of it in the act's past, as `two_owners`, for the
  row and every act under it. (2) A person's key: a grant naming a key whose identity type is `user` and not `node` has no
  acceptance (`owner_of_identity`, from `RootReading::seat_grant`'s rule, CC 3.1.2.1). Nothing else gives it. An acceptance
  that cites a binding the reader does not hold waits on that row (`binding`): a missing binding is never "no owner". An
  acceptance that cites none is `acceptance_other_binding`, whatever else is held. (Verify names `grantee_has_no_owner` for an
  acceptance that cites none when no binding of the key is held at all; CC ruled (2026-12-22) that both are
  `acceptance_other_binding`, and that no negative read is made.)
- **The replies** (lines 12 to 14). `manifest::replies` computes, from rows: `acceptance_other_grantee` (the acceptance's
  `sub` is not the grantee); `acceptance_withdrawn` (a held withdrawal of the acceptance that `withdraws::admits` admits;
  who may withdraw is its rule's, the author's own keys); and for each held decline of the grant `by_owner` (its signer is
  the owner of the grantee's key by the binding the acceptance cites; none where there is none; a decline by any other key
  is no decline, P3:163) and `stands` (no withdrawal of it admitted and none waiting). Contested (CC 2.7.7 rule 6: an
  acceptance and a decline by the same owner that both stand: neither counts) and declined are read from these by
  `stands`; a withdrawal of either ends the difference. A withdrawal that cannot yet be told (`admits` waits) leaves a reply
  neither standing nor gone: a wait (`withdrawal`, on the acceptance or the grant). `acceptance_other_scope` stays a caller
  fact (placement is the producer's duty, P3:110). `Shape::OtherGrant` is dropped.
- **Lines 8 and 16** (`Grant.withdrawn`, `receipted`, `Acceptance.rebound`). CC ruled (2026-12-22) that the kernel's
  conferral-end reading is the text's, and the page's earlier flat reading ("a counted end is held and no receipt") drops
  "clean". `manifest::ends` is `standing::answers` over the rows: the manifest row is an act (`head` its `refs.head`, `on`
  the acceptance), the grant's counted withdrawals are `GrantEnd` rows presented with the rows they name, receipts are
  `Receipt` rows. The grant is ended for the row where the rule under the grant is `NamesEnd`, `LaterHead`, `OneSay` or
  `Forward`; the binding likewise under its own record. A receipt that has the end in its own past is not clean; a row signed
  after the end is not made under the grant, a receipt notwithstanding; an end from an older head than one in its own past
  concludes nothing (E1), so the row stands; one say (a receipt concurrent with the end, for a row at a later head) keeps the
  row counted and out of force. E1 is applied by `standing::answers` (through `conferral::answers`) to the End row wherever it
  is presented, from the rows it names; `Root::withdrawal_counts` only counts the withdrawal and does not apply E1.
  `check_manifest_ends.py` compares the model with `chain_answers` over 896 worlds with no difference; the flat reading is
  kept there only as a planted break (it differs from the kernel's in 581 of those worlds).
- **A blob** (`Blob`): section 6; the comparison is the kernel's (`manifest::blob_lines`), the bytes' decoding and hashing the
  host's.
- **A withdrawal of a row** (`View::withdrawals`): `withdraws::admits` over the row and each held `withdraws` of it,
  `manifest::withdrawal_of`: admitted by a rule of CC 2.4 is `stands`; not admitted and `Kept` are `no` (none of the three
  manifest families is kept: their `kept` cells are `May`); a wait is `waits`.
- **The one call** (`manifest::stands_held`, `manifest::Held`): a host presents rows (one row type implementing
  `ManifestRow`, `StandingRow` and `WithdrawRow` with the same `Id` and `Key`, plus `HeldRow`'s five facts), the root and the
  reader, and the facts that need bytes or a store; `Held` implements `View` from the functions above. The model is
  `check_manifest_rows.py` (worlds from rows; each fact from the model function that is its source). Where
  several ends of one standing are held (two counted withdrawals of a grant, two re-bindings of a binding) each is read on its
  own and any one of them ends the row: a further end lifts nothing.
- **Scopes and projects** (`Grant.scope`, `Grant.projects`). `RootGrant::scopes()` (every scope token the grant carries;
  default: its one `duty()`) and `RootGrant::projects()` (the projects it lists; default: none). Decoding stays the
  caller's; the rules over them (lines 5 to 7) are the kernel's.

## CC's answers (2026-12-21; no text change needed)

1. Order: the row's own three first is the text's; the rest is the reference's. A refusal from held rows is given while another part waits.
2. A build or tree row stands without its blob; only an approval waits on it. Report the descriptor check as not made.
3. Two rows that each supersede a third and differ: equivocation.
4. Superseded: same signer required; same slot not required.
5. A withdrawal that stands under any rule of CC 2.4 counts, rule 5 included.
6. The directional rule decides reach; `infra:attest:provenance` is in role for both provenance families.
7. A grant that does not resolve at the reader's heads: wait.
8. A cites cycle cannot arise.
9. Lapse is outside.
10. Equivocation applies to a tree manifest and an approval; an approval's needs both blobs held.

CC's six further answers (2026-12-22; folded into the lines above):

1. Line 16's token is `acceptance_other_binding`.
2. Stability: the refusal lines are stable except where a named later row lifts them (receipt; withdrawal of the slot's other row; withdrawal of one of the two replies). A lone decline stays terminal.
3. Superseded: a later withdrawal of the superseding row does not restore `m`.
4. A token below a family's stem is in role and does not reach the family.
5. A grant naming a bundle the reader does not hold, or no bundle of the lineage, is not counted at this reader: wait.
6. The grant is named only through the acceptance; if it answers another grant of the signer, that grant is judged.

## 9. The installer (`agent_files:installer:{platform}`, kernel 0.11.0; CC 3.1.2.1 "An installer", rc24)

A fourth kind, `Installer`: the statement that one file installs the builds the row names. Its scope token is `infra:attest:agent_files:installer`. "Its
payload, its standing and its verdicts are the approval's", so every line above that reads an approval reads an installer: the project and version are the
blob's, the blob's target is the row's platform, a blob not held or not read waits, the cites are judged the same way, equivocation is per project,
version and platform, supersession is from any slot, and two versions, neither superseding the other, both stand. An installer and an approval of one
signer and target are two kinds: neither is the other's equivocation.

**The row.**

1. The blob (the tree blob) lists exactly ONE file. The host's fact `Blob::Held { files: Option<u64> }` states how many; several is
   `build_manifest_descriptor_mismatch`; 0 files is `file_manifest_empty_files` (CC and Verify: normally it arrives as the host's `codec` token, which wins). `files: None` for an installer is as a blob not read: the row waits on the blob and `blob_checked` is false.
   For the other kinds the field is not read. `Blob::Held { file_digest }` is the SHA-256 the blob's one entry states; `None` for an installer whose blob lists one file is as a blob not read (the row waits).
   A blob that lists none or several has no one entry digest, and one that fails its format (`codec`) has no count: both are refused by that and never wait.
   The second `evidence_refs` digest equal to it is the whole file; a different one is a chunk manifest's digest (`manifest::installer_form`), and then the joined bytes' SHA-256 is compared
   with the entry's at arrival (host fact), the bytes refused if they differ, the row stands.
2. `evidence_refs` is a SEQUENCE of exactly two different digests: the tree blob's first, then the installer's own. One, three or two equal:
   `edition2_payload_invalid` (the door's token, from the row alone). The blob's digest not the first: `build_manifest_descriptor_mismatch`. The count and the equality are facts of the row alone and are refused whether or not the
   blob is held (a refusal from held rows beats a wait, section 5 of the first part of this page); "the blob's digest is first" needs the blob.
   Order within the blob refusals: the digest first, then the codec's token, then the file count, then the target.
3. The row cites at least one manifest row (`refs.also.cites`): none at all is refused `edition2_payload_invalid`, the door's token, named before every
   other line. **As shipped an approval that cites nothing stands** (every approval case of `check_manifest.py` has an empty `cites`). CC's ruling: leave it. The door
   (Verify) refuses such a row before the kernel sees it, so nothing changes in practice; the refusal here is the kernel's for an installer that reaches it.
4. The cited rows are judged as an approval's are (builds that compose): a cited build that is refused fails the installer and the answer names the cited
   row and its line; a cited row not held waits.

**The fetch of the installer's bytes (the blob gates, not the row).** The second digest is the installer's own bytes, or a chunk manifest of version 1
(CC 3.1.3.4); the manifest and each chunk it lists are blobs of the installer row (the host's `names_digest` says so, as for any row naming several blobs).

5. The declared size of the installer's bytes (and of each chunk, "a chunk of a large file is as large as the file", `planes`) is the size the tree blob's
   one entry states, once that blob is held and checked: the host's fact `installer.entry`. Until then a fetch of those bytes WAITS on the tree blob
   (`wait_tree_blob`, naming the installer row): it never goes ahead as undeclared. Only the fetch waits, never the row. After the route has decided (a
   withdrawn, taken down or unplaced row still answers by its own word) and before the plane's bound. An approval keeps its own rule (its blob not held is undeclared).
6. The bytes that arrive (`blob::installer_bytes`): whole, their length and SHA-256 are the entry's; chunked, the sizes the manifest states for its
   chunks do not sum to more than the entry's size, and its `total_size` and the joined length are the entry's size, and the joined SHA-256 the entry's.
   A chunk's own length is not checked (decided): each chunk is checked by its digest.
   Bytes that disagree with the entry are no installer: `build_manifest_descriptor_mismatch` about the BYTES, and the row stands. The chunk sizes, the list and
   the lengths are host facts; the crate hashes nothing.

**Breaks for a host**: `Blob::Held` gains a field (`files`), `Kind` a variant (`Installer`), `Token` a variant (`PayloadInvalid`, `edition2_payload_invalid`),
`blob::Pending` a variant (`TreeBlob`); `blob::FileRow` and `planes` gain a method and a family. Everything else is unchanged.
