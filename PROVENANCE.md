# Provenance

**Source.** <https://github.com/CIRISAI/CIRISConstitution>. The extract is at edition 1.0-rc23-pre15 (tag
`v1.0-rc23-pre15`, commit `ee06cae`), the tag crate 0.6.22 pins (crate 0.9.0 pins branch `rc24`, commit `e74fe24`, for its generated tables only; the files below are as checked at pre15). The carry is from branch `rc19`, commit `60c741e`
("The decimal re-cut: four levels, gaps closed"), edition 1.0-rc19, on 2026-11-13. The table below gives each
carried file against both.

**"(parent repository)".** Where a page here writes a path and then "(parent repository)", the file is not carried:
it is in that repository, which is public. [`data/parent_paths.tsv`](data/parent_paths.tsv) lists every such citation
and whether the path is in the parent's tree at the carry's commit (`60c741e97cffab9fd3522eaeff1d493f9393c852`) and at the
checked edition's (`ee06cae20819c987c6572300b9513c62e1f0941c`); `tools/parent_paths.py --verify` asks again.

**Status of this repository.** The parent specification is the normative home of everything here. This
repository is an extract for review: the kernel's text, proofs, models and data, carried so that they build and
run without the parent's toolchain. Where this repository and the parent differ, the parent governs.

**What is new here** (written for this repository, not carried): `README.md`, `OBJECT.md`, `CHARACTERISTICS.md`,
`GOVERNANCE.md`, `REVIEW.md`, `PROVENANCE.md`, `check.sh`, `tools/divergence_counts.py`, `.github/workflows/ci.yml`,
`.gitignore`, sixteen proof files (`Admission`, `CappedCounter`, `CutFix`, `DerivedCircle`, `Held`, `KeyOfIssuer`,
`Ops`, `Persons`, `Repurge`, `Retained`, `SeatCount`, `SeatWalk`, `TipsFold`, `TwoRoom`, `Versions` and `WindowTable`, each `.lean` under
`proofs/`, with their lines in `proofs/build.sh`), `proofs/Audit.lean`, `models/README.md`, `data/README.md`, the headers of `kernel/KERNEL.md` and `kernel/TEXT.md`, and
the notes added to the carried READMEs.

## Changes to carried code

Paths only, nine lines; no model logic changed. Each points a read at `data/` or a sibling folder here:

| File | Parent path read | Path here |
|---|---|---|
| `models/causal_kernel/causal_kernel.py` | `formal/kernel_lib` | `models/kernel_lib` |
| `models/causal_kernel/seat.py` (2) | `formal/kernel_lib`; `manifests/governance_policy.json` | `models/kernel_lib`; `data/governance_policy.json` |
| `models/causal_kernel/window.py` | `manifests/governance_policy.json` | `data/governance_policy.json` |
| `models/causal_kernel/roster.py` | `manifests/governance_policy.json` | `data/governance_policy.json` |
| `models/causal_kernel/attacks.py` | `formal/roster_fork` | `models/roster_fork` |
| `models/causal_kernel/check.py` | `formal/derivation/order/witnesses.tsv` | `data/witnesses.tsv` |
| `models/causal_kernel/keyplane.py` | `formal/key_plane/key_plane_model.py` | `models/key_plane/key_plane_model.py` |
| `models/key_plane/key_plane_model.py` | `manifests/transitions.json` | `data/transitions.json` |

`proofs/build.sh` prints `proofs:` where the parent's prints `causal_order:`. Comments, docstrings and printed
source strings in the models still name the parent's paths.

## Every file carried

| Parent path | Path here | Change at the carry | Against the parent |
|---|---|---|---|
| `formal/causal_order/Carry.lean` | `proofs/Carry.lean` | unchanged | byte for byte at `v1.0-rc23-pre15` |
| `formal/causal_order/Causal.lean` | `proofs/Causal.lean` | unchanged | byte for byte at `v1.0-rc23-pre15` |
| `formal/causal_order/Consent.lean` | `proofs/Consent.lean` | unchanged | byte for byte at `v1.0-rc23-pre15` |
| `formal/causal_order/Duty.lean` | `proofs/Duty.lean` | unchanged | byte for byte at `v1.0-rc23-pre15` |
| `formal/causal_order/Harden.lean` | `proofs/Harden.lean` | unchanged | byte for byte at `v1.0-rc23-pre15` |
| `formal/causal_order/Harden2.lean` | `proofs/Harden2.lean` | unchanged | byte for byte at `v1.0-rc23-pre15` |
| `formal/causal_order/Harden3.lean` | `proofs/Harden3.lean` | unchanged | byte for byte at `v1.0-rc23-pre15` |
| `formal/causal_order/KeyEnd.lean` | `proofs/KeyEnd.lean` | unchanged | byte for byte at `v1.0-rc19` |
| `formal/causal_order/Merge.lean` | `proofs/Merge.lean` | unchanged | byte for byte at `v1.0-rc23-pre15` |
| `formal/causal_order/Order.lean` | `proofs/Order.lean` | unchanged | byte for byte at `v1.0-rc23-pre15` |
| `formal/causal_order/README.md` | `proofs/README.md` | title, pointers, run line and a carried note changed | differs from the parent at `v1.0-rc23-pre15` |
| `formal/causal_order/Reader.lean` | `proofs/Reader.lean` | unchanged | byte for byte at `v1.0-rc23-pre15` |
| `formal/causal_order/Recount.lean` | `proofs/Recount.lean` | unchanged | byte for byte at `v1.0-rc23-pre15` |
| `formal/causal_order/RosterHead.lean` | `proofs/RosterHead.lean` | unchanged | byte for byte at `v1.0-rc23-pre15` |
| `formal/causal_order/Seat.lean` | `proofs/Seat.lean` | unchanged | byte for byte at `v1.0-rc23-pre15` |
| `formal/causal_order/SeatG.lean` | `proofs/SeatG.lean` | unchanged | byte for byte at `v1.0-rc23-pre15` |
| `formal/causal_order/Settled.lean` | `proofs/Settled.lean` | unchanged | the parent's at `v1.0-rc23-pre15` with one block of its own: rule 4 read from the head the cut names (`countsFrom`, `older_cut_voids` and the theorems with them) |
| `formal/causal_order/Terms.lean` | `proofs/Terms.lean` | unchanged | byte for byte at `v1.0-rc23-pre15` |
| `formal/causal_order/TwoMechanisms.lean` | `proofs/TwoMechanisms.lean` | unchanged | byte for byte at `v1.0-rc19` |
| `formal/causal_order/Window.lean` | `proofs/Window.lean` | unchanged | byte for byte at `v1.0-rc23-pre15` |
| `formal/causal_order/build.sh` | `proofs/build.sh` | label of the last line changed | differs from the parent at `v1.0-rc23-pre15` |
| `formal/causal_kernel/README.md` | `models/causal_kernel/README.md` | a carried note added under the title | differs from the parent at `v1.0-rc23-pre15` |
| `formal/causal_kernel/arrival.py` | `models/causal_kernel/arrival.py` | unchanged | byte for byte at `v1.0-rc23-pre15` |
| `formal/causal_kernel/attack_expected.tsv` | `models/causal_kernel/attack_expected.tsv` | unchanged | differs from the parent at `v1.0-rc23-pre15` |
| `formal/causal_kernel/attacks.py` | `models/causal_kernel/attacks.py` | one path changed | no such path at `v1.0-rc23-pre15` |
| `formal/causal_kernel/causal_kernel.py` | `models/causal_kernel/causal_kernel.py` | one path changed | differs from the parent at `v1.0-rc23-pre15` |
| `formal/causal_kernel/check.py` | `models/causal_kernel/check.py` | one path changed | differs from the parent at `v1.0-rc23-pre15` |
| `formal/causal_kernel/check_attacks.py` | `models/causal_kernel/check_attacks.py` | unchanged | differs from the parent at `v1.0-rc23-pre15` |
| `formal/causal_kernel/check_cut.py` | `models/causal_kernel/check_cut.py` | unchanged | byte for byte at `v1.0-rc23-pre15` |
| `formal/causal_kernel/check_key_end.py` | `models/causal_kernel/check_key_end.py` | unchanged | differs from the parent at `v1.0-rc23-pre15` |
| `formal/causal_kernel/check_purge.py` | `models/causal_kernel/check_purge.py` | unchanged | differs from the parent at `v1.0-rc23-pre15` |
| `formal/causal_kernel/check_roomkey.py` | `models/causal_kernel/check_roomkey.py` | unchanged | byte for byte at `v1.0-rc23-pre15` |
| `formal/causal_kernel/check_rosters.py` | `models/causal_kernel/check_rosters.py` | unchanged | no such path at `v1.0-rc23-pre15` |
| `formal/causal_kernel/check_time.py` | `models/causal_kernel/check_time.py` | unchanged | byte for byte at `v1.0-rc23-pre15` |
| `formal/causal_kernel/checkpoint.py` | `models/causal_kernel/checkpoint.py` | unchanged | differs from the parent at `v1.0-rc23-pre15` |
| `formal/causal_kernel/cut.py` | `models/causal_kernel/cut.py` | unchanged | differs from the parent at `v1.0-rc23-pre15` |
| `formal/causal_kernel/key_end.py` | `models/causal_kernel/key_end.py` | unchanged | differs from the parent at `v1.0-rc23-pre15` |
| `formal/causal_kernel/key_end_expected.tsv` | `models/causal_kernel/key_end_expected.tsv` | unchanged | differs from the parent at `v1.0-rc23-pre15` |
| `formal/causal_kernel/keyplane.py` | `models/causal_kernel/keyplane.py` | one path changed | differs from the parent at `v1.0-rc23-pre15` |
| `formal/causal_kernel/purge.py` | `models/causal_kernel/purge.py` | unchanged | differs from the parent at `v1.0-rc23-pre15` |
| `formal/causal_kernel/purge_expected.tsv` | `models/causal_kernel/purge_expected.tsv` | unchanged | differs from the parent at `v1.0-rc23-pre15` |
| `formal/causal_kernel/roomkey.py` | `models/causal_kernel/roomkey.py` | unchanged | differs from the parent at `v1.0-rc23-pre15` |
| `formal/causal_kernel/roster.py` | `models/causal_kernel/roster.py` | one path changed | no such path at `v1.0-rc23-pre15` |
| `formal/causal_kernel/roster_expected.tsv` | `models/causal_kernel/roster_expected.tsv` | unchanged | differs from the parent at `v1.0-rc23-pre15` |
| `formal/causal_kernel/route.py` | `models/causal_kernel/route.py` | unchanged | differs from the parent at `v1.0-rc23-pre15` |
| `formal/causal_kernel/seat.py` | `models/causal_kernel/seat.py` | two paths changed | no such path at `v1.0-rc23-pre15` |
| `formal/causal_kernel/time_expected.tsv` | `models/causal_kernel/time_expected.tsv` | unchanged | byte for byte at `v1.0-rc23-pre15` |
| `formal/causal_kernel/window.py` | `models/causal_kernel/window.py` | one path changed | no such path at `v1.0-rc23-pre15` |
| `formal/causal_kernel/window_adversary.tsv` | `models/causal_kernel/window_adversary.tsv` | unchanged | no such path at `v1.0-rc23-pre15` |
| `formal/causal_kernel/witness_runs.tsv` | `models/causal_kernel/witness_runs.tsv` | unchanged | byte for byte at `v1.0-rc23-pre15` |
| `formal/causal_kernel/witnesses.py` | `models/causal_kernel/witnesses.py` | unchanged | byte for byte at `v1.0-rc23-pre15` |
| `formal/kernel_lib/README.md` | `models/kernel_lib/README.md` | a carried note added under the title | differs from the parent at `v1.0-rc23-pre15` |
| `formal/kernel_lib/kernel_lib.py` | `models/kernel_lib/kernel_lib.py` | unchanged | byte for byte at `v1.0-rc23-pre15` |
| `formal/kernel_lib/reexpress.py` | `models/kernel_lib/reexpress.py` | unchanged | differs from the parent at `v1.0-rc23-pre15` |
| `formal/roster_fork/README.md` | `models/roster_fork/README.md` | a carried note added under the title | differs from the parent at `v1.0-rc23-pre15` |
| `formal/roster_fork/fork.py` | `models/roster_fork/fork.py` | unchanged | byte for byte at `v1.0-rc23-pre15` |
| `formal/roster_fork/fork_check.py` | `models/roster_fork/fork_check.py` | unchanged | byte for byte at `v1.0-rc23-pre15` |
| `formal/key_plane/key_plane_model.py` | `models/key_plane/key_plane_model.py` | one path changed | differs from the parent at `v1.0-rc23-pre15` |
| `constitution/governance_policy.tsv` | `data/governance_policy.tsv` | unchanged | differs from the parent at `v1.0-rc23-pre15` |
| `manifests/governance_policy.json` | `data/governance_policy.json` | unchanged | differs from the parent at `v1.0-rc23-pre15` |
| `manifests/governance_policy_vectors.json` | `data/governance_policy_vectors.json` | unchanged | differs from the parent at `v1.0-rc23-pre15` |
| `manifests/transitions.json` | `data/transitions.json` | unchanged | byte for byte at `v1.0-rc19` |
| `formal/derivation/order/witnesses.tsv` | `data/witnesses.tsv` | unchanged | byte for byte at `v1.0-rc19` |
| `manifests/divergences.json` | `data/divergences.json` | unchanged | byte for byte at `v1.0-rc19` |
| `manifests/divergences.tsv` | `data/divergences.tsv` | unchanged | byte for byte at `v1.0-rc19` |
| `manifests/divergences/agent.json` | `data/divergences/agent.json` | unchanged | byte for byte at `v1.0-rc23-pre15` |
| `manifests/divergences/agent.md` | `data/divergences/agent.md` | unchanged | byte for byte at `v1.0-rc23-pre15` |
| `manifests/divergences/edge.json` | `data/divergences/edge.json` | unchanged | byte for byte at `v1.0-rc19` |
| `manifests/divergences/edge.md` | `data/divergences/edge.md` | unchanged | byte for byte at `v1.0-rc19` |
| `manifests/divergences/persist.json` | `data/divergences/persist.json` | unchanged | byte for byte at `v1.0-rc19` |
| `manifests/divergences/persist.md` | `data/divergences/persist.md` | unchanged | byte for byte at `v1.0-rc19` |
| `manifests/divergences/tooling.json` | `data/divergences/tooling.json` | unchanged | byte for byte at `v1.0-rc23-pre15` |
| `manifests/divergences/tooling.md` | `data/divergences/tooling.md` | unchanged | byte for byte at `v1.0-rc23-pre15` |
| `formal/KERNEL.md` | `kernel/KERNEL.md` | file pointers rewritten; a header added | differs from the parent at `v1.0-rc23-pre15` |
| constitution/part_2_the_grammar.md, lines 1066–1253 (CC 2.7) | `kernel/TEXT.md` | a pointer to the parent's section, below a header | the parent's section at the edition the crate's CHANGELOG names |
| `LICENSE` | `LICENSE` | unchanged | byte for byte at `v1.0-rc23-pre15` |

- `manifests/ui_primitives.json` → `data/ui_primitives.json`; it differs from the parent at `v1.0-rc23-pre15`.
