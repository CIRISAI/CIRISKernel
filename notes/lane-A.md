# Lane A (kernel 0.6): owner binding row, owner conferral, members at a row, authored conferral, key record life

Branch `k06-a-owner`. Written, not built: the coordinator builds once.

## Changelog paragraphs

- `seat::live_binding(c, law, spec, node) -> Option<(K, BTreeSet<I>)>` (and `live_binding_at(.., t)`): the live owner of
  a node and EVERY live binding row that seats it (CC 2.4.1.1: "Where one row between two keys is the whole record, as
  an owner-binding is, that row is the head"; CC 3.4.7.3: "a same-owner refresh is idempotent"). Several rows of the
  SAME owner (re-signed at room scope and at federation) are one owner, all returned, none picked: a trace names them
  all in its `refs.head` (TEXT + as shipped: persist `owner_of`). Only distinct owners give no owner (`None`). There is
  no `Several` refusal (Q8 ruled; the first push of this lane had one: dropped). `live_owner` and `nodes_of` read the
  same owner as before; `Seats::owner` is built from the private `owner_rows`, with `Seats::owner_binding(node) ->
  Option<(K, BTreeSet<I>)>` beside it.
- `seat::owner_confers(c, law, spec, node, caller, scope, t) -> Option<Conferral { owner, offers }>`: the live owner of
  `node` has conferred `scope` on `caller` (CC 2.6.1.9: the owner's offer and the delegate's own statement, both read
  by `Seats`). The scope is read by `seat::covers` (colon boundary, a parent covers its child, never the reverse: TEXT,
  CC 4.5.5 "Sub-scope matching is directional"; as shipped, persist v42 `scope_covers`; `seat::covers` was checked and
  implements exactly that: equal, or the wanted scope longer with a `:` right after the held one). A held `secrets`
  covers a wanted `secrets:reader`; a held `secrets:reader` does not cover `secrets`. An owner's delegation to its own
  key confers nothing (Q7, still a default). `offers` is the SET of the caller's covering offers (CHANGED from the first
  push's single `offer`: with covering, two rows can seat the caller, and none is picked).
- `seat::members_at_row(c, law, spec, row, room) -> Result<BTreeSet<K>, Wait<I>>`: the roster at the head the row names
  itself, over its concluded past: `member` seats, `agent` seats (TEXT, CC 4.5.13 "on the roster for content, wraps and
  audience") and, in an INFRASTRUCTURE community only, `node` seats (TEXT CC 4.4.3.19, as shipped: persist
  `subject_within_audience` takes every key on the roster). `Wait` where the row or a head is not held.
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
- Trace sealing: `seat::live_binding` replaces its min(row id) pick; name every returned row in `refs.head`.
- `audience::Joins::at_head`: `|room, id| seat::members_at_row(&c, &law, &spec, id, room)`.
- Key records: `key_end::record_in_force` replaces "kept" as the test of a record's life; `revocation_in_force` for a
  revocation; `greatest_end` for a key's latest end.
- WHAT_OWN_KEY_END (persist `src/ask/seats.rs`): `seat::live_holders` is the holders reading that reads revocation.
- Where an instant is passed (`owner_confers`, `live_binding_at`) the row type must be `Dated`.

## Defaults and rulings

- Q6: TEXT, covering by colon boundary (above). Q8: TEXT + as shipped, one owner and all its rows. Q9: TEXT (agents) +
  as shipped (infrastructure nodes). Q21: ruled (any live standing; no shallowest rule, no refusal).
- Q7 (no self-delegation) is still a fail-closed default pending the Constitution's ruling.
- Deviation from the brief, kept: `Seats::owner` is not literally `owner_binding(..).map(|x| x.0)`; with Q8 now ruled the
  two agree, but both read the one private `owner_rows`, which is the single reading.
- `greatest_end` returns `None` for no records and for an open record (no end); read `live` to tell them apart.
- `members_at_row` reads infrastructure from the founding row of `room` held in `c` (`kind_of`).

## Tests, fixtures, plants

- Model: `models/causal_kernel/check_owner_lane.py` (53 cases, each answered in both row orders; 12 model plants all caught); additions in `seat.py`
  (`live_binding`, `owner_confers`, `members_at_row`, `live_holders`, `Seats.owner_rows/owner_binding`, the authored
  branch of the walk) and `key_end.py` (`record_in_force`, `revocation_in_force`, `greatest_end`).
- Fixture to generate: `owner_lane.json` (new; `tools/kernel_fixtures.py` `owner_lane_cases`). No other fixture changes.
- Test: `crates/ciris-kernel/tests/owner_lane.rs`; five new conformance names in `tools/kernel_conformance_runs.txt`.
- Plants: 9 added before the closing `plant_run`; the existing plant "seat: the one owner reading ignores a re-binding"
  now targets the moved `owner_rows` text.
