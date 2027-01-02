# Which occurrence holds a session

The rules page for `session::holder` (model `session.py`, check `check_session.py`, fixture `session.json`). Line E49 of
`EDGE_PATH.md`, group G9. Text read at `origin/rc26`, CC 3.1.3.1 ("`session:*` - which occurrence of a self is handling an
exchange", normative), with the constant `session_claim_max_secs` (86,400 s) of `constants.tsv`.

One question: among the `session:*` claims of one `(community_id, session_id)`, which occurrence holds the session now?
The host keys the rows by those two members and hands in the rows of one key. The answer is a function of the rows and
`now`: "every occurrence computes the same holder with no coordination round-trip".

## What counts as a claim

1. **Form.** "`session_id` and `claimed_at` are this family's, REQUIRED on every `session:*` row ... A row missing any of
   the three [with `community_id`] is not a claim and MUST NOT be folded as one." "A row without `valid_until` is
   malformed on this family."
2. **Self-report.** "`attesting_key_id` MUST equal `attested_key_id` and MUST be the claiming occurrence ... A row about an
   occurrence authored by anyone else is not that occurrence's claim and MUST NOT be folded as one."
3. **The lease is bounded by the row alone.** "`claimed_at < valid_until` and `valid_until - claimed_at` MUST NOT exceed
   86 400 seconds ... A claim over the bound is refused (`session_claim_out_of_window`) and never enters the fold." A lease
   of exactly 86 400 s folds.
4. **A renewal keeps its claim's place** ("A renewal keeps its claim's place (normative)"). A renewal supersedes a claim and
   carries `held_since`. It keeps the place only where its signer is the superseded row's claiming occurrence and its own
   `claimed_at` is before that row's `valid_until`; its `held_since` must equal the superseded row's `held_since`, or that
   row's `claimed_at` where it carries none. "A row that carries `held_since` keeps that place or concludes nothing,
   `session_renewal_mismatch`. So does a row that carries `supersedes` without `held_since`, or `held_since` without
   `supersedes`. So does a row that supersedes a row which concluded nothing." A claimant whose lease lapsed signs a fresh
   claim with neither.

## Who holds

5. **The earliest place, ties on the lowest key.** "Concurrent claims ... MUST settle on the earliest place, ties broken on the
   lowest occurrence `key_id`." The place is a kept `held_since`, otherwise the row's own `claimed_at`. No order of arrival
   is read.
6. **Live.** A claim is live from its `claimed_at` ("a lease runs forward from its claim") and ends at its `valid_until`
   (the horizon is the row's own, "never a consumer-local timeout"; half-open, as every other end). "A superseded row stays
   live until its successor's `claimed_at`, never before": a concluded renewal ends the row it supersedes at its own
   `claimed_at`. The text does not say a claim that begins after `now` is not live; it is read so from "runs forward from
   its claim", and a claim dated far ahead never enters (CC 2.6.7, at the emitter).
7. **No weak claim.** "An unclaimed exchange is never acted on": no live claim answers `none`, never a variant a comparison
   could promote to a right to act.
8. **A wait is no pass.** A renewal whose superseded row is not held waits on it ("a reader checks one hop"). While one
   waits, the answer is the wait, not the holder among the rest: what the missing row says could change it.

## The answer

`holder(key, claim id, place)`, `none`, or `wait(ids)`.

## Not here

The horizon's renewal cadence, when to claim and release, and what is stored of a dropped claim (its stub, CC 3.1.3.1) are the
consumer's and the store's. The clock rule of CC 2.6.7 is the emitter's door.

## Checks

`check_session.py`: 32 named cases, each read with the claims in both orders, and 19 planted breaks, each of which must change a
named case.
