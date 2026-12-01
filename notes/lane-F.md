# Lane F: persons vectors, revocation instants (kernel 0.6)

## Changelog paragraph
Vectors: the persons set writes a running clock (`asserted_at` strictly increasing in causal order, 1000 ms a step)
instead of zero on every row, and a self-ended `registered` unseat is a `key:revocation` with `revoked_after` equal to
its own `asserted_at`, after every row of its past. Before, it had no `revoked_after`, which is revoke-all on the wire
(CC 2.4.1.1), so a reader applying the rule answered `persons.keys_device_revoked` as `[p1]`, not `[p1, p1c]`. New
case `persons.keys_device_revoked_all` (75): the same rows with `brv` carrying no `revoked_after`, expected `[p1]`,
computed by the key-view model (`check_key_view.py`'s `revoke` with `ra` 0), not typed. New pre-write check
`revocation_shape` (called from `founding_agrees`): a `key:revocation` with no `revoked_after` is refused unless the case
says revoke-all; a by-past one must state `revoked_after` = its own `asserted_at`, above zero and above every instant of
a row of its past that the key signed.

## ADOPTING text
Verify must re-vendor `persons.json` (its `kernel_persons_*.json`) and re-mint its persons cases. Every persons case
changes (every `asserted_at`, and the `expires_at` / `founded_at` / `joined_at` that follow them); one is added
(`persons.keys_device_revoked_all`). The answers of the existing 17 cases do not move. The twin's answer is the wire
reader's (it voids a revoke-all key's statements in the key's past); the crate's seat-lane-only `person_keys` has no key
view and answers `[p1, p1c]` for it. No other set changes on re-emit: the key-view set already writes `revoked_after`
on every revocation, and the seats and voices sets emit no key:revocation.

## Audit
`key:revocation` is written in two places only: `kv_forward` (always states `revoked_after` = `asserted_at` = ra; the
VECTORS.md line "a revocation with no bound carries no member" was wrong, since an absent `ra` is written as 0, and is
corrected) and `ps_forward` (fixed). The readers (`ps_present`) read an absent `revoked_after` as `revoke_all`.

## Mechanism
`ps_forward`: `clock`/`now()`; a model row marked `revoke_all` is written with no `revoked_after`. `ps_present` marks
the presented unseat `revoke_all` when `revoked_after` is absent. `ps_answer` reads any world with a `revoke_all` row via
`ps_keyview_keys` (key-lane `revoke` ra 0, seat rows with instants = position). `build_ps_set` refuses a revoke-all
world whose answer equals its by-past twin's.

## Ran
Syntax; `build_ps_set()`, `build_kv_set()`, `build_vr_set()` in memory only (18, 11, 7 cases, all passed). Not the full
emit; the vector JSON files are not regenerated here.

## Open
No Rust test replays `vectors/persons.json`; the twin's key-view answer is checked by the Python back-check only.
