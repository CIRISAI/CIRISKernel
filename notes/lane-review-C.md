# Lane C (k06-fix-c): a missing head parks, a takedown can be lifted, Edge's frame limit is an input, the planes model

## CHANGELOG paragraphs

**API breaks (0.6).**
- `audience::Joins::at_head` is now `Fn(&I, &I) -> Result<BTreeSet<K>, Wait<I>>` (was `-> BTreeSet<K>`). Pass
  `seat::members_at_row(c, law, spec, id, room)` straight through: its `Err(Wait(x))` is no longer the caller's to
  swallow.
- `audience::Placed<K>` is now `Placed<I, K>` and has a fourth variant `Placed::Wait(Wait<I>)`: the placement waits on
  a row not held. `audience::follow` is generic over `I: Clone` as well; `audience::bundle_placed::<I, K>()`. A row that
  follows a row whose placement waits waits too (`Placed::Wait`), never `FollowsUnplaced`.
- `copy::Readings` has a new field `takedown_settled: &dyn Fn(&R::Id) -> Result<bool, Wait<R::Id>>`.
- `planes::LinkShaping::ShapedOnly` is now `ShapedOnly { frame_limit: u64 }`; `planes::SHAPED_ROW_MAX_BYTES` is
  removed. The limit is Edge's transport limit, an input per link, not the text's rule. `SHAPED_FILE_MAX_BYTES` and
  `Refusal::TooLarge` (the text's) stay. Edge passes its old number as `frame_limit: 65_600` to keep today's answers.

**F6.** A missing head parks. `audience::place` answers `Placed::Wait(Wait(head))` where the members at the row's head
cannot be read, and `copy::route` answers `Route::Park(Wait(head))` instead of `Discard(Unplaced)`. A head not held is
never a terminal verdict.

**F8.** `Discard(TakenDown)` comes from `seat::act_in_force`, a bool that is not monotone (a reconsideration, a lift by
the members, the end of the signer's standing can flip it, CC 4.5.3, 4.5.5). `route` now asks
`Readings::takedown_settled` for each takedown in force; `Ok(false)` parks on the takedown row, `Err(Wait(x))` on `x`;
only settled takedowns are `Discard(TakenDown)`. A host MUST NOT cut bytes on a takedown until it is settled (the text's
immediate-removal destruction is the host's own provisional act and is not the crate's to make). `Discard(Lapsed)`
depends on the caller's `now` (documented).

**F12.** See the break above. `check_planes.py`/`planes.py` model `plane`, `bulk_family` and `file_family`;
`tests/planes.rs` replays `planes.json` and `copy::withdrawn_by` has a model fold in `copy_row.py`
(`check_copy.py`, every list of up to three withdrawals, replayed by `tests/copy.rs`).

## ADOPTING text

- `Joins::at_head`: `&|room, id| members_at_row(&c, &law, &spec, id, room)`. Handle `Placed::Wait(w)` from `place` and
  `audiences` the way every other `Wait` is handled: hold the row, re-ask when `w.0` arrives.
- The roster closure of `Readings::roster` and of `place` is the ONE roster reading, `seat::live_roster(c, law, spec,
  room)` (`Seats::roster` less the keys that revoked themselves), not `live_holders(.., "member", room)` (members only).
  todo: `seat::live_roster` is the seat lane's (k06-fix-s). The crate's docs already name it; no code here calls it.
- `Readings::takedown_settled`: answer `Ok(true)` once the past holds what the text lets reach the takedown (the
  reviewers' reconsiderations, the members' lifts, the signer's standing), `Ok(false)` while it cannot tell, `Err(Wait(x))`
  where a row it needs is not held. Cut bytes only on `Reason::TakenDown`, never on a `Park` naming a takedown row.
  Re-ask `Lapsed` answers on the retention tick (it reads the caller's `now`).
- `LinkShaping::ShapedOnly { frame_limit }`: Edge supplies its own transport limit; `u64::MAX` states none.

## WIRE_MAP

Not edited (no row named). Row to change: the planes row's "over 64 KiB and 64 bytes is `Refusal::ShapedFrameLimit`"
becomes "over the link's own `frame_limit`".

## Outside this lane (for the seat fixer or the coordinator)

- `src/seat.rs` (a test near line 9791) builds `Joins { at_head: &|_, _| BTreeSet::new() }`: it must become
  `&|_, _| Ok(BTreeSet::new())`. seat.rs is not mine to edit. The doc at `members_at_row` already names the right
  plug-in.

## New names

Conformance: `a withdrawal in force over every list (check_copy.py, withdrawn_by)`, `the two planes against planes.py
(check_planes.py)`. Fixture added on regeneration: `planes.json`; `copy.json` gains `withdrawn_by` and new `routes`
cases (head wait, unsettled takedown, frame limit) and a `frame_limit` field in every link. Plants: copy (2), audience
(1), planes (1), and the existing planes/copy plants re-aimed at the new text.
