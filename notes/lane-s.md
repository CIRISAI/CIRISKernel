# Lane S (k06-fix-s): seat.rs review findings F3, F4, F7, F9, F13, agent DRY

## Changelog paragraphs
- A live seat carries the SET of roots it stands on (`Live::roots`; `Live::root` stays the least, depth the least). A
  root-qualified `Seats::stands/holders/holders_at/stands_at/stands_at_instant(.., Some(root))` matches any of them: a
  seat under an authored conferral stands while ANY one of its signer's standings does (Q21), and is seen from each.
  No unqualified answer moves.
- One revocation reading: `key_end::revoked_at(c, k, at)` (both lanes, instant-aware: a key-lane revocation takes
  effect at its `revoked_after`; a seat-lane unseat of `registered` states no bound). `live_owner`, `live_binding`,
  `live_binding_at` (read at `t`), `live_holders`, `nodes_of`, `members_at_row` and the new `live_roster` read it.
  Answers that move: a key whose key-lane revocation states a `revoked_after` later than the instant asked is still
  live at it (was: revoked); a revocation a standing rotation of the key stands in the way of is none (as every other
  key reading), and a group-counted unseat of `registered` is no self-revocation (was: counted).
- `seat::live_roster(c, law, spec, room)`: `Seats::roster` less the self-revoked keys. `members_at_row` is the same
  reading at the row's own past (less keys revoked in it); it dropped none before.
- `Seats::contested() -> &BTreeSet<(I, I)>`: the contested pairs of widenings (lesser id first). A deciding row must be
  over the SAME group and itself neither void (behind the reader's line / not counted) nor contested (fixed point).
- `owner_is_person`: the `user` registration must be signed by the owner key itself; only an admitted withdrawal frees
  a steward-bound key (`withdrawal_admitted`, the Withdraw arm's own test).
- One agent recognition helper: `seat::agent_keys_of(law, rows, seated)` / `seat::agent_keys(c, law, spec)`.

## ADOPTING (what the store must call or present)
- BREAK: `live_owner`, `live_binding`, `live_binding_at`, `live_holders`, `nodes_of`, `members_at_row`,
  `owner_confers` now need `R: KeyEndRow` (the `_at` forms and `owner_confers` also
  `Dated<Instant = <R as KeyEndRow>::T>`): they read the key lane's revocations. A row type that already feeds
  `key_end` has both.
- `Seats::owner` is the RAW reading (no revocation): ask `live_owner` / `live_binding(_at)`.
- Whoever means "the keys on the roster now" calls `live_roster` (the copy plane's placement reads it).
- `withdraws::WithdrawRow::agent()` is filled by the CALLER from `seat::agent_keys_of` / `seat::agent_keys`.
- `Live` gains the field `roots` (a struct literal outside the crate must add it).

## Open
- `key_record_ended` / `Persons` still read the seat lane's own `revoked_itself` over a past plus the key view; the
  owner and holder readings do not (they read `revoked_at`).
