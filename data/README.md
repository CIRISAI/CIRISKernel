# `data/` — what the kernel is run on

Three tables and one folder here are about this repository itself and are written in it, not carried: `claims.tsv`,
`ties.tsv`, `parent_paths.tsv` and `runs/` ([About this repository](#about-this-repository), below). Of the rest:
every file here is copied unchanged from the parent repository at commit `60c741e`, except `family_placement.json`
(derived by `tools/family_placement.py`, its pin below) and the five policy files
(`governance_policy.tsv`, `governance_policy.json`, `governance_policy_vectors.json`, `governance_policy_acts.tsv`,
`consensus_protocols.tsv`), copied unchanged from the Constitution's `rc23` at commit
`76965eb434b24663e50dc04c9387ef713a87c69b` (`constitution/` for the tables, `manifests/` for the two JSON files). The
table's own pin, `policy_sha256` in the two manifests, is `a304b48583c14acd283ab4dce4dbdfe0bceb9e6f2a566da95e95b37447cafec0`:
a content hash of the table, not a commit. The steps that brought the acts table there: an infrastructure community's
kind and a node's seat (4c165f8); its record changes under its founders' protocol (6c60be9); a record change meets the
protocol in force and the standing default together, and a family has its rows (682e9e4); the reading of `&` where a
protocol states no rule, the group kind, and `dissolve` (2b509c8); a community's removal never takes fewer than two
voices and the member removed is no voice in it, and a founder seat over infrastructure is added only by a record
change (8c75ae7); open admission removed (`open:self_admit` and the sheet's `joiner` and `unstated` words gone), and
`community_invite`'s base `standing` (76965eb). `consensus_protocols.tsv` at 2b509c8 gives
`founder_only` a removal rule (`founder-target`, `role_at:founder:1`). The parent generates most
of them from its rule tables; the generators are not carried, so treat these as fixed inputs. **Except, for now:**
the four policy tables are the Constitution's `rc24` at commit `ee66f836aefdafa2216a2723bb00e8ccc9a775e2`
(`policy_sha256` `48f8195bfeef3f098cd1733d1165aef55ad36f9f329f6488bf983488539092d6`), with one row kept that the
Constitution has dropped: `election_open`, in `governance_policy_acts.tsv`, `governance_policy.tsv` and
`governance_policy.json`, unchanged from the pin before. The kernel's election still reads an opening row; the row goes with
the election the Constitution now states (CC 4.5.13 "The moderator election"), in the release that builds it.
`governance_policy_vectors.json` and `consensus_protocols.tsv` are that commit's, unchanged.

| File | What it is | Read by | From (parent) |
|---|---|---|---|
| `family_placement.json` | the family model's placement cells, derived: per family the placements its rows may take (the default, or the placements the CC table pins), or undecided where the cell is not table data; the table's `scopes`, `reach` and `copy`. **Pin (final)**: derived from the Constitution's tag `v1.0-rc23-pre10` (commit `dccf056977cb175fc8eaf58e6dbfbd47dab73e88`), `manifests/family_model.json` sha256 `eb330187db024616f505241f5e6b7e098f026451b2bdecb8cc812ba407405c98` (`_source` in the file; `data/family_model.json` is that file, copied unchanged). Since `v1.0-rc23-pre7` (`66bdf477`, sha256 `3e28e0d2`) the twelve unread erasure routes read blind `[body.note]` in the manifest: no `blind` cell is a gap now. The ownership family's placement is `self_collective | targeted_family | targeted_room | commons` and follows no row. `python3 -I tools/family_placement.py <path to family_model.json> [--branch B --commit C]` rewrites it and `crates/ciris-kernel/src/audience_table.rs`; `--check` holds the two together | `audience.py`, `check_audience.py`; the crate's `audience::FAMILIES` | `manifests/family_model.json` (Constitution), through `tools/family_placement.py` |
| `governance_policy.tsv` | the governance policy table: one row per decision family (who may decide, the counts to enact, cancel and floor, the window and its length, whether the act is irreversible). The authored source | people | `constitution/governance_policy.tsv` |
| `governance_policy.json` | the same table as data, with each rule parsed | `seat.py`, `window.py`, `roster.py` | `manifests/governance_policy.json` |
| `governance_policy_acts.tsv` | which row of the policy table governs which counted act: one row per (act, scope, community kind), the policy rows it may take and whether the row chooses (`row`) or the act fixes it (`fixed`: the counted row states it or none; another stated policy concludes nothing). The authored source | `seat.py` (`ACTS`), into the seat fixture's law | `constitution/governance_policy_acts.tsv` |
| `consensus_protocols.tsv` | the closed set of `consensus_protocol` words a community's record may declare (CC 3.3.4): per kind, who is counted and the rule the count meets, for an admission and for a removal. A word outside it is no protocol | `seat.py` (`PROTOCOL_KINDS`, checked by `check_acts.py`); the crate's `seat::RoomProtocol` | `constitution/consensus_protocols.tsv` |
| `governance_policy_vectors.json` | test vectors for the policy table: inputs and the verdict each row gives | the parent's `check_door.py` (not carried); here for reading | `manifests/governance_policy_vectors.json` |
| `transitions.json` | the transition table: for each family, the acts, the scopes and what each does, including the key effect of each membership act | `key_plane_model.py` | `manifests/transitions.json` |
| `witnesses.tsv` | seventeen cases where judging each row on arrival gives two results from one set of rows, with both orders and both results | `check.py` | `formal/derivation/order/witnesses.tsv` |
| `divergences.json`, `divergences.tsv`, `divergences/` | the divergence list (below) | `tools/divergence_counts.py` (counts only) | `manifests/divergences.json`, `manifests/divergences.tsv`, `manifests/divergences/` |

## The divergence list

Each entry is a test: a place where the behaviour of a shipped implementation differs from the text. An entry
gives a set of rows in the kernel's row form (`case`), one named question (`ask`), the verdict the text gives
(`expect_kernel`) and the verdict the shipped code gives today (`expect_shipped`). Implementer names (`persist`,
`edge`, `agent`, `tooling`) appear in it as they do in the parent; they name the components of the parent
project whose shipped behaviour was compared. `_meta` in the JSON states the row form and the contract.

`python3 -I tools/divergence_counts.py` prints the counts. At this commit it prints `divergences: 87 entries; 72
runnable, 11 stated, 4 wording-only`. "Runnable" entries are run under the text's rule and under the shipped rule
by the parent's `tools/check_divergences.py`, which needs the parent's toolchain and is not carried; "stated"
entries cannot be expressed as rows, each with its reason; "wording-only" entries differ in words and in no
behaviour.

The per-implementer Markdown files in `divergences/` are generated views of the same entries. They mention a
returns file in the parent (`formal/derivation/divergence_returns.tsv`): an implementer that holds a verdict
wrong returns the entry there with its own case. A counterexample from a reviewer of this repository goes the
way [`../REVIEW.md`](../REVIEW.md) describes.

Nothing from the parent's vendored evidence (`constitution/vendor/`) is carried.

## `ui_primitives.json`

The screen standard as the parent carries it (a draft): twenty-four primitives, the states they are drawn in,
and the laws a screen keeps. A screen is a function of the rows a node holds, the viewer's key and the clock;
the checks that hold a screen to the kernel run in the parent repository (`formal/screen`,
`tools/check_ui_primitives.py`).

## About this repository

Three tables read from the pages and the code, each written by a tool and held current by a step of `./check.sh`
(`--check`), and a folder of kept runs. They list what is written down. They prove nothing by themselves: where a
link is missing the cell is empty or says so.

| File | What it is | Written by |
|---|---|---|
| `claims.tsv` | a row for every use of a status label in the pages (the labels of [`../OBJECT.md`](../OBJECT.md)): the label, the clause and the claim word for word with their lines, the theorems a clause names resolved to `proofs/File.lean:LINE`, the names that did not resolve, the commands and the outputs a clause quotes, and the first commit that carried the text. 198 rows. The changelog and `divergences/` are not read | `python3 -I tools/claims_table.py` (its header gives the columns) |
| `ties.tsv` | a row for every public function of the crate: the Python reference its own comment names, the Lean theorems and TLA+ specs [`FORMAL_GAPS.md`](../crates/ciris-kernel/FORMAL_GAPS.md) names for it, the test files that call it, the conformance runs of those tests, and the fixtures they load. 568 rows. All matching is by text | `python3 -I tools/ties_table.py` (its header gives the columns and the limits) |
| `parent_paths.tsv` | every place a page writes a path and then "(parent repository)", and whether the path is in the parent's tree at the two commits [`../PROVENANCE.md`](../PROVENANCE.md) names. 29 citations of 23 paths | `python3 -I tools/parent_paths.py` (`--verify` asks GitHub again) |
| `runs/` | whole runs of `./check.sh`, kept: each step's output, time, peak memory and exit, and the versions of the tools ([`runs/README.md`](runs/README.md)) | `CHECK_LOGS=<dir> ./check.sh` |

What the tables show missing, at the commit that added this section:

- `ties.tsv`: of 568 public functions, 49 name a Python function as their reference in their own comment, 99 fall
  under a module's reference only, and 420 name none; `FORMAL_GAPS.md` has a row for 84 and names a Lean theorem
  for 50; 292 are called by a test that reports a conformance run, and 260 have none of the three links.
- `python3 -I tools/ties_table.py --orphans`: `FORMAL_GAPS.md` rows 30 and 31 name `trust::honours`, and the crate
  has no public function of that name. Nine functions it lists are called by no test file, by a text match
  (`head::View::carried`, `counts_at`, `missing` and `settled`, `key_end::conclude_rule`, `line::void`,
  `seat::is_identity_reference`, `seat::Seats::one` and `tips_fold`). Its rows name four theorems that are in no
  file of `proofs/` (`Election.free_perm`, `free_agrees`, `TrustSet.reaches_mono_budget`,
  `verdict_is_the_capped_walk`).
- `claims.tsv`, column `unresolved`: three names in clauses labelled as proved resolve to nothing in `proofs/`
  (`revoked_after`, `free_perm`, `free_agrees`, all in `kernel/KERNEL.md`). Columns `commands` and `lean_files`:
  five commands and one Lean file that clauses name are not carried here.
- `parent_paths.tsv`: 27 citations are of paths present at both commits; 2 are of names, not paths.
