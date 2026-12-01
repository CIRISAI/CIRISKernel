# Lane A (kernel 0.6): owner binding row, owner conferral, members at a row, authored conferral, key record life

Branch `k06-a-owner`. Written, not built: the coordinator builds once.

## Changelog paragraphs

- `seat::live_binding(c, law, spec, node) -> Result<Option<(K, I)>, Several<I>>` (and `live_binding_at(.., t)`): the
  live owner of a node and the one binding row that seats it (CC 2.4.1.1: "Where one row between two keys is the whole
  record, as an owner-binding is, that row is the head"). Several live binding rows of one owner (re-signed at room
  scope and at federation) are `Err(Several(ids))`: never a pick, never the least id (pending the Constitution's
  ruling, Q8). `live_owner` and `nodes_of` read the same owner as before; `Seats::owner` is now built from the private
  `owner_rows`, with `Seats::owner_binding(node) -> Option<(K, I)>` beside it. `Seats::owner` still returns the owner
  key where it has several binding rows (one owner); `owner_binding` is `None` there.
- `seat::owner_confers(c, law, spec, node, caller, scope, t) -> Option<Conferral { owner, offer }>`: the live owner of
  `node` has conferred `scope` on `caller` (CC 2.6.1.9: the owner's offer and the delegate's own statement, both read
  by `Seats`). Exact scope match (pending Q6: a held `secrets` does not cover a wanted `secrets:reader`); an owner's
  delegation to its own key confers nothing (Q7); several offers of the caller in the scope give none.
- `seat::members_at_row(c, law, spec, row, room) -> Result<BTreeSet<K>, Wait<I>>`: the `member` seats at the head the
  row names itself, over its concluded past (Q9: scope `member` only). `Wait` where the row or a head is not held.
- `seat::live_holders(c, law, spec, scope, obj)`: `Seats::holders` less the keys that revoked themselves (the one
  `revoked_itself` check `live_owner` and `nodes_of` share; no second walk). Optional addition; no existing answer
  changes.
- A seat conferral naming no `under` (`Conf::Seat`) now stands on ANY live standing of its signer that authorises it
  (`may_confer`), and stays while at least one stands (CC 2.4.1.1 "Another standing", CONFERRAL_END E7; Q21 ruled).
  Never refused for two candidates; placed at the least depth, then the least root (no id picks). The crate's own
  `seat_rule` still requires `under` of a seat offer, so this changes an answer only for a store whose own conclusion
  rule concludes such a row. No existing fixture row has `Conf::Seat` with no `under` (every `conf: seat` case names
  one); none is expected to move (not run: search by reading the model's cases only).
- `key_end::record_in_force(c, id, now)`, `revocation_in_force(c, id)`, `greatest_end(c, k)` (CC 2.4.1.1 "A key's own
  end"): a record is in force when concluded, covering `now` half-open, and its key has not revoked itself by `now`; a
  revocation never lapses; the greatest end is the latest `valid_until` among a key's concluded records, `None` where
  there is no record or one states no end.

## ADOPTING (what the store must present or call)

- Persist's secrets server: `seat::owner_confers` for "the node's owner conferred this scope on this caller" (pass
  `t` to read at a row's instant).
- Trace sealing: `seat::live_binding` replaces its min(row id) pick; `Err(Several)` must be handled (refuse, or ask
  the owner to re-sign once).
- `audience::Joins::at_head`: `|room, id| seat::members_at_row(&c, &law, &spec, id, room)`.
- Key records: `key_end::record_in_force` replaces "kept" as the test of a record's life; `revocation_in_force` for a
  revocation; `greatest_end` for a key's latest end.
- WHAT_OWN_KEY_END (persist `src/ask/seats.rs`): `seat::live_holders` is the holders reading that reads revocation.
- Where an instant is passed (`owner_confers`, `live_binding_at`) the row type must be `Dated`.

## Defaults built (open questions)

- Q6 exact scope for `secrets:*`; Q7 no self-delegation; Q8 several binding rows refused; Q9 `member` only.
- Q21: ruled (any live standing; no shallowest rule, no refusal).
- Deviation from the brief: `Seats::owner` is not literally `owner_binding(..).map(|x| x.0)`, because that would turn a
  re-signed binding (one owner, two rows) from `Some(owner)` into `None` and move `live_owner`/`nodes_of`/audience
  answers. Both read the one private `owner_rows`.
- `greatest_end` returns `None` for no records and for an open record (no end); read `live` to tell them apart.
- When several offers by different rows seat the caller in the scope, `owner_confers` returns none (no pick).

## Tests, fixtures, plants

- Model: `models/causal_kernel/check_owner_lane.py` (47 cases, 9 model plants all caught); additions in `seat.py`
  (`live_binding`, `owner_confers`, `members_at_row`, `live_holders`, `Seats.owner_rows/owner_binding`, the authored
  branch of the walk) and `key_end.py` (`record_in_force`, `revocation_in_force`, `greatest_end`).
- Fixture to generate: `owner_lane.json` (new; `tools/kernel_fixtures.py` `owner_lane_cases`). No other fixture changes.
- Test: `crates/ciris-kernel/tests/owner_lane.rs`; five new conformance names in `tools/kernel_conformance_runs.txt`.
- Plants: 8 added before the closing `plant_run`; the existing plant "seat: the one owner reading ignores a re-binding"
  now targets the moved `owner_rows` text.
