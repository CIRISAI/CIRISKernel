# `data/runs/` — whole runs of `./check.sh`, kept

`CHECK_LOGS=<dir> ./check.sh` keeps a run where it would otherwise delete its logs. A folder here is one such run,
copied as `check.sh` wrote it. Nothing in it is edited by hand.

## What a folder holds

| File | What it is |
|---|---|
| `steps.tsv` | a row for each step, in the order run: `label`, `log` (the step's file in this folder), `command` (as run from the repository root), `seconds`, `peak_kb` (the step's peak resident memory, by GNU `time`), `exit`, `last_line` (the last line the step printed that is not blank; it is the line `check.sh` shows for the step). Tab-separated, UTF-8, no quoting |
| `<name>.log` | everything the step printed, standard output and error together |
| `versions.txt` | the tree the run was made on; the Python, Lean, rustc, cargo and Java that ran; the machine; the two switches the run was started with |
| `proofs/<File>.log` | what Lean printed for a proof file: one line for each theorem the file prints, naming the axioms it depends on |
| `proofs/audit.out` | the audit's own line: how many declarations it checked |
| `proofs/versions.txt` | the Lean that compiled them, and the line of `proofs/lean-toolchain` |
| `results.json`, `results_cut.json` | the counts `check.py` and `check_cut.py` write as they run |

The path of the checkout is written `<repo>` and the home directory `<home>`: `check.sh` rewrites both as it keeps
each file.

A run is evidence for the tree it names. It says nothing of another tree.

## `kernel-v0.7.11/`

One run of every step but the crate's planted breaks, made on 2026-12-18 on one machine (32 processors, 31 GB of
memory; the tools are in `versions.txt`). All 69 steps exit 0. The steps took 6,439 seconds, one after another, and
the largest peak of any step was 2.0 GB.

- **The command.** `CHECK_LOGS=<dir> CHECK_SKIP_PLANTS=1 ./check.sh`.
- **The tree.** `versions.txt` names the tree `7835a61623ef88effffb4c62f2d43554dc0e1eae`. It is the tree of commit
  `699d41ac9cea217000b9becb2bc96b79a3422e60` of this repository, the commit before the one that added this folder:
  `git rev-parse '699d41ac^{tree}'` prints it. The commit `versions.txt` names beside the tree is the working commit
  the run was started from. That commit is not in this repository; its tree is.
- **Against the tag.** That tree is the tag `kernel-v0.7.11` with twelve files changed
  (`git diff --stat kernel-v0.7.11 699d41ac`): the three tables about this repository in `data/`, the three tools
  that write them, `check.sh` and `proofs/build.sh` (so that a run can be kept), `proofs/lean-toolchain`, the two
  workflows, and `PROVENANCE.md`. The crate, the models, the proofs, the specs and the fixtures are the tag's.
- **What was not run.** The step `ciris-kernel plants` (`tools/kernel_crate_plants.sh`: 1,518 planted breaks, each a
  rebuild of the crate and its whole test suite). It runs apart, and its list, a row for each plant with the test
  that caught it, is added to this folder when it has finished. Until then nothing here says that each of the 1,518
  is caught on this tree. What this run does hold is `targets.log`: each plant names text that is in its file. The
  planted breaks inside the model checks, the proof build and the specs are part of those steps, and were run.
- **Steps added since.** `check.sh` now also holds the three tables to the pages and the code (three steps); they
  are not in this run.

### Lines this run gives

| Step | Last line | Log |
|---|---|---|
| the proof build | `proofs: 34 files, 771 theorems reported, 5106 declarations audited, plant caught, rc=0` | `lean.log`, `proofs/` |
| conformance | `ciris-kernel: 169 conformance runs (of 169 listed), 7117134 cases, 0 disagreements` | `conform.log` |
| the specs | `tla: 10 specs, 1287115 distinct states, 10 pass with their plant caught; Door states fixture current; 2 configurations, 10250 distinct held states, 10160 act answers, 0 disagreements` | `tla.log` |
| the fixtures | `kernel_fixtures: 73 fixtures, 0 out of date` | `fixtures.log` |
| the plants' targets | `kernel_plants_targets: 1518 plants, 0 with a target that is not in its file` | `targets.log` |

`steps.tsv` has the other sixty-four.

### Counts on the pages that are not this run's

Found by searching the pages for counts of steps, checks, theorems, plants, cases and runs, and reading each against
`steps.tsv`. The search is a text search; the list is what it found, and is not claimed complete. Each is left as
written.

| Where | What it states | What this run gives |
|---|---|---|
| `kernel/KERNEL.md`, claim `C-e159d7b7b5` of [`../claims.tsv`](../claims.tsv) (`check_duty_seats.py`) | 70 cases in every arrival order, fourteen planted breaks caught | `109 cases, 329 answers, 4962 orders, 23 of 23 planted breaks caught` (`dutyseat.log`) |
| `kernel/KERNEL.md`, claim `C-bbc0739a49` (`check_removal_in_force.py`) | 71 cases in arrival orders, sixteen planted breaks caught | `96 cases, 7025 arrival orders, 23 of 23 planted breaks caught` (`inforce.log`) |
| `models/README.md`, the table of checks | describes 34 of the 61 model checks, seven of them in more than one row; a description carries the counts of the day it was written (`check_audience.py`: 43 hand-written cases, nine planted breaks) | every step is in `steps.tsv` (`check_audience.py`: `111 cases; 52 of 52 planted breaks caught`, `audience.log`) |
| `docs/index.html` (the site) | 26 proof files, 602 theorems, ten model checks, 29 conformance runs with 7,148,733 cases, five specs | an earlier run's; this run's lines are above |
| `crates/ciris-kernel/PERF.md`, section 4 | `check.sh` on commit `22c4027`: 17 steps, 602 theorems, 29 conformance runs with 7,148,733 cases, 5 specs | that commit's run, stated as such |
| `crates/ciris-kernel/CHANGELOG.md`, [0.7.5] | 0 disagreements in 7,116,882 cases | that release's count; this run's is 7,117,134 in 169 runs |
| `holon/README.md` | a run of 2026-11-23: 19 steps, 26 Lean files, 602 theorems, 36 conformance runs with 7,259,595 cases, 5 specs | that run's, dated as such |

## Keeping another

```
CHECK_LOGS=data/runs/<name> ./check.sh
```

from a clean checkout (`versions.txt` says how many paths differed from the commit; it should say 0). The whole run,
with the crate's planted breaks, takes many hours on one machine; `CHECK_SKIP_PLANTS=1` leaves that step out, and
the run says so in `versions.txt` and on its own line.
