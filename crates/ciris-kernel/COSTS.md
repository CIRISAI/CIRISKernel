# Costs: what the crate's answers cost, measured

ROADMAP section 9, criteria 3 and 4: "Measured: a bench for every costly function". Strangers in public rooms can make
work for a node, so each answer a host asks on its hot path needs a known cost. This file says what each costs now, by
the size of its input, which have no bench, and what was changed.

## 1. How it is measured

- The harness is `examples/persist_paths.rs` (`.github/workflows/bench.yml` runs it by hand, at sizes 3, 16, 128, 1024,
  and can run two builds against each other in one job, `tools/kernel_bench_ab.py`). Each bench gives the median of nine
  samples of at least 20 ms, and the allocations of one call. It checks its answer once before it times, and that a
  second call gives the same answer.
- Size is what the bench says it is: members of a room, rows of a ledger, keys of a list, devices of a person, changes
  of a list. The column names the size of each bench in its name or section.
- These numbers: `cargo run --release --example persist_paths -- --sizes 16,128,1024`, on a 4-core shared container, not
  pinned, one run each. Read a difference of less than 2x between two runs as noise (the same bench moved 2x between two
  of my runs). The growth columns are the exponent `p` of `time ~ size^p` between two sizes, so they hold where the
  noise does not matter: a linear answer reads near 1.0, and n log n reads about 1.06 from 128 to 1024.
- "Faster than n log n" is marked where the exponent from 128 to 1024 is above 1.25.

### The bench did not run as it stood

On `kernel-next-work` (and on `main`) the bench stopped at its first check, in `seat::group_count=seat_rule/majority`, so
the workflow printed 7 lines of about 240 and nothing after. Its rows had gone stale:

- `author()` gave the first key of `to` for every row. Since 0.19.0 a row whose author is another key than its signer is
  nobody's in a room, so the counted row that seats a key counted for nothing. Now only an owner binding states an author.
- A counted row that seats a key needs a proposal and the key's acceptance (0.12). The ballot had neither, and its
  admission of the members was a counted row of its own that needed them too. The ballot now has its founding record seat
  the members, and the proposal and acceptance for the one key its counted row seats.
- The law says the lock is not read, as the count's own tests state.

The fix is in `examples/persist_paths.rs` only (commit `e75abfd8`). No crate function was changed by it. The numbers of
the benches that use the ballot (`seat_rule`, `members_at`, `Seats::new`, `window::*`, the ledger) changed with it, because
the seat rule now counts the row: they are not comparable with `PERF.md`, which was made on the old ballot.

## 2. What each bench costs, and how it grows

The whole output at sizes 16, 128 and 1024 (`base` in the sense of the criteria: no change of mine is in the first
section; #116 is below).

| bench | 16 | 128 | 1024 | growth 16→128 | growth 128→1024 | faster than n log n | allocs at 1024 |
|---|---|---|---|---|---|---|---|
| `graph::Graph::new` | 541 ns | 7.3 µs | 60.1 µs | n^1.25 | n^1.01 |  | 7 |
| `graph::Graph::new+ancestors(last)` | 676 ns | 8.3 µs | 65.2 µs | n^1.20 | n^0.99 |  | 14 |
| `seat::seat_rule/ballot/majority` | 85.0 µs | 989.4 µs | 5.7 ms | n^1.18 | n^0.84 |  | 46053 |
| `seat::seat_rule/ballot/founder_only` | 82.5 µs | 950.4 µs | 5.5 ms | n^1.18 | n^0.84 |  | 44922 |
| `seat::seat_rule/ballot/unanimous` | 85.9 µs | 1.0 ms | 5.7 ms | n^1.19 | n^0.83 |  | 47169 |
| `seat::group_count/majority` | 156 ns | 1.5 µs | 7.1 µs | n^1.09 | n^0.74 |  | 0 |
| `seat::group_count+sets/majority` | 464 ns | 5.4 µs | 27.1 µs | n^1.18 | n^0.77 |  | 147 |
| `seat::group_count=seat_rule/majority` | 83.7 µs | 947.3 µs | 5.5 ms | n^1.17 | n^0.85 |  | 46053 |
| `seat::group_count/founder_only` | 26 ns | 44 ns | 24 ns | n^0.26 | n^-0.28 |  | 0 |
| `seat::group_count+sets/founder_only` | 243 ns | 2.8 µs | 13.7 µs | n^1.17 | n^0.77 |  | 99 |
| `seat::group_count=seat_rule/founder_only` | 79.0 µs | 942.6 µs | 4.9 ms | n^1.19 | n^0.80 |  | 44922 |
| `seat::group_count/unanimous` | 330 ns | 4.2 µs | 20.1 µs | n^1.22 | n^0.75 |  | 0 |
| `seat::group_count+sets/unanimous` | 715 ns | 9.4 µs | 50.4 µs | n^1.24 | n^0.81 |  | 194 |
| `seat::group_count=seat_rule/unanimous` | 85.3 µs | 977.9 µs | 5.7 ms | n^1.17 | n^0.85 |  | 47169 |
| `seat::members_at` | 20.4 µs | 233.6 µs | 1.4 ms | n^1.17 | n^0.86 |  | 10858 |
| `seat::voices` | 625 ns | 6.2 µs | 37.3 µs | n^1.11 | n^0.86 |  | 567 |
| `seat::left_in_past` | 9 ns | 12 ns | 9 ns | n^0.15 | n^-0.16 |  | 0 |
| `seat::met` | 4 ns | 6 ns | 4 ns | n^0.17 | n^-0.18 |  | 0 |
| `seat::Seats::new` | 46.9 µs | 592.8 µs | 4.4 ms | n^1.22 | n^0.96 |  | 24139 |
| `seat::Seats::new/one_offer_seats_all` | 15.9 µs | 208.5 µs | 1.3 ms | n^1.24 | n^0.89 |  | 9709 |
| `seat::Seats::holders` | 1.2 µs | 10.8 µs | 76.3 µs | n^1.05 | n^0.94 |  | 1132 |
| `seat::Seats::one` | 485 ns | 2.9 µs | 22.6 µs | n^0.86 | n^0.98 |  | 106 |
| `owner/conclude+Seats::holders` | 115.4 µs | 5.4 ms | 248.6 ms | n^1.85 | n^1.84 | **yes** | 2642626 |
| `owner/Seats::new+one` | 88.1 µs | 5.1 ms | 281.6 ms | n^1.95 | n^1.93 | **yes** | 2612901 |
| `trust::reaches/hit` | 878 ns | 3.8 µs | 277.8 µs | n^0.70 | n^2.07 | **yes** | 147 |
| `trust::reaches/miss` | 2.8 µs | 11.6 µs | 326.1 µs | n^0.68 | n^1.60 | **yes** | 174 |
| `trust::reaches/last` | 2.4 µs | 11.7 µs | 292.6 µs | n^0.75 | n^1.55 | **yes** | 172 |
| `derived::reach/5` | 4.4 µs | 13.7 µs | 172.7 µs | n^0.55 | n^1.22 |  | 166 |
| `trust::EdgeIndex::reaches/hit` | 946 ns | 874 ns | 17.5 µs | n^-0.04 | n^1.44 | **yes** | 147 |
| `trust::EdgeIndex::reaches/miss` | 2.5 µs | 3.7 µs | 22.5 µs | n^0.19 | n^0.87 |  | 174 |
| `trust::EdgeIndex::new` | 1.6 µs | 11.0 µs | 139.9 µs | n^0.93 | n^1.22 |  | 8 |
| `line::settle` | 396 ns | 264 ns | 253 ns | n^-0.20 | n^-0.02 |  | 2 |
| `line::void` | 32 ns | 22 ns | 23 ns | n^-0.18 | n^0.02 |  | 0 |
| `seat::Seats::tips` | 47 ns | 32 ns | 31 ns | n^-0.19 | n^-0.02 |  | 1 |
| `seat::Seats::new+holders/two_tips` | 29.2 µs | 88.8 µs | 107.9 µs | n^0.53 | n^0.09 |  | 819 |
| `seat::Seats::new+holders/two_tips_at_the_end` | 30.4 µs | 86.8 µs | 106.3 µs | n^0.50 | n^0.10 |  | 819 |
| `seat::Seats::new+tips_common/two_tips_at_the_end` | 27.3 µs | 83.5 µs | 101.2 µs | n^0.54 | n^0.09 |  | 743 |
| `seat::Seats::new+holders/many_tips` | 28.2 µs | 89.8 µs | 108.9 µs | n^0.56 | n^0.09 |  | 831 |
| `head::View::new` | 15.9 µs | 222.9 µs | 2.3 ms | n^1.27 | n^1.12 |  | 9671 |
| `head::View::answers` | 81.8 µs | 701.8 µs | 37.8 ms | n^1.03 | n^1.92 | **yes** | 322576 |
| `head::View::settled(one act)` | 803 ns | 1.3 µs | 11.0 µs | n^0.23 | n^1.03 |  | 101 |
| `head::purge` | 66.2 µs | 771.7 µs | 26.0 ms | n^1.18 | n^1.69 | **yes** | 222210 |
| `held_view::cold(View::new over the store and the rows since)` | 56.8 µs | 390.0 µs | 3.9 ms | n^0.93 | n^1.11 |  | 13849 |
| `held_view::resume+admit(rows since)` | 70.4 µs | 375.7 µs | 3.8 ms | n^0.81 | n^1.12 |  | 13419 |
| `held_view::resume` | 37.8 µs | 341.2 µs | 3.5 ms | n^1.06 | n^1.12 |  | 13278 |
| `held_view::checkpoint` | 1.6 µs | 10.7 µs | 62.4 µs | n^0.91 | n^0.85 |  | 15 |
| `held_view::checkpoint_bytes` | 1.7 µs | 12.7 µs | 100.5 µs | n^0.96 | n^0.99 |  | - |
| `held_view::new` | 37.4 µs | 639.5 µs | 4.2 ms | n^1.37 | n^0.90 |  | 14975 |
| `held_view::admit(one receipt)` | 1.3 µs | 2.8 µs | 7.1 µs | n^0.38 | n^0.44 |  | 9 |
| `held_view::admit(one act, 16 receipts waiting)` | 20.4 µs | 31.3 µs | 32.1 µs | n^0.21 | n^0.01 |  | 45 |
| `held_view::refold(one receipt)` | 36.0 µs | 621.7 µs | 3.9 ms | n^1.37 | n^0.89 |  | 13775 |
| `held_view::clone` | 11.0 µs | 102.0 µs | 825.1 µs | n^1.07 | n^1.01 |  | 10855 |
| `held::past_bytes(window=64)` | 120 ns | 952 ns | 8.1 µs | n^1.00 | n^1.03 |  | - |
| `held::past_bytes(every past)` | 120 ns | 1.5 µs | 69.6 µs | n^1.22 | n^1.84 | **yes** | - |
| `held::admit(one)` | 4.4 µs | 2.5 µs | 13.6 µs | n^-0.28 | n^0.81 |  | 96 |
| `held::admit(one)/rule_reads_nothing` | 1.1 µs | 2.0 µs | 3.7 µs | n^0.29 | n^0.29 |  | 24 |
| `held::past_of_x(depth)` | 8 ns | 7 ns | 12 ns | n^-0.05 | n^0.28 |  | 0 |
| `held::refold(one)` | 6.7 µs | 112.3 µs | 4.6 ms | n^1.36 | n^1.79 | **yes** | 42243 |
| `held::new/in_order` | 14.4 µs | 272.3 µs | 6.3 ms | n^1.41 | n^1.51 | **yes** | 51063 |
| `held::new/shuffled` | 17.3 µs | 429.7 µs | 20.0 ms | n^1.55 | n^1.85 | **yes** | 50273 |
| `held::admit_dependents/1` | 2.7 µs | 5.5 µs | 24.8 µs | n^0.34 | n^0.72 |  | 187 |
| `held::refold_dependents/1` | 7.0 µs | 115.9 µs | 4.5 ms | n^1.35 | n^1.76 | **yes** | 42326 |
| `held::admit_dependents/16` | 19.0 µs | 54.1 µs | 202.5 µs | n^0.50 | n^0.63 |  | 1552 |
| `held::refold_dependents/16` | 18.2 µs | 137.7 µs | 4.7 ms | n^0.97 | n^1.70 | **yes** | 43572 |
| `held::admit_dependents/256` | 361.1 µs | 779.8 µs | 2.8 ms | n^0.37 | n^0.62 |  | 23224 |
| `held::refold_dependents/256` | 194.7 µs | 592.9 µs | 7.0 ms | n^0.54 | n^1.18 |  | 63502 |
| `held::clone` | 1.3 µs | 13.6 µs | 54.6 µs | n^1.12 | n^0.67 |  | 1225 |
| `window::rule/conclude` | 285.9 µs | 6.1 ms | 157.8 ms | n^1.47 | n^1.57 | **yes** | 101076 |
| `window::outcome` | 165.4 µs | 4.5 ms | 156.2 ms | n^1.58 | n^1.71 | **yes** | 54709 |
| `key_end::live` | 276 ns | 3.1 µs | 10.5 µs | n^1.16 | n^0.59 |  | 1 |
| `key_end::ended` | 276 ns | 3.4 µs | 10.3 µs | n^1.21 | n^0.53 |  | 1 |
| `key_end::retained` | 3.1 µs | 46.3 µs | 368.5 µs | n^1.31 | n^1.00 |  | 252 |
| `key_end::conclude` | 8.5 µs | 91.8 µs | 559.2 µs | n^1.14 | n^0.87 |  | 5140 |
| `audience::family_in/table` | 2.5 µs | 13.8 µs | 17.2 µs | n^0.82 | n^0.11 |  | 0 |
| `audience::family_of` | 29.3 µs | 24.3 µs | 17.4 µs | n^-0.09 | n^-0.16 |  | 0 |
| `audience::receives/miss` | 57 ns | 120 ns | 67 ns | n^0.36 | n^-0.28 |  | 0 |
| `audience::receives/list_hit` | 1.0 µs | 4.8 µs | 37.7 µs | n^0.75 | n^0.99 |  | 1120 |
| `audience::contains/all_reached` | 17.3 µs | 622.1 µs | 38.5 ms | n^1.72 | n^1.98 | **yes** | 1146881 |
| `copy::route/peer_in_room` | 18.7 µs | 28.3 µs | 203.1 µs | n^0.20 | n^0.95 |  | 2424 |
| `copy::route/me_in_room` | 18.5 µs | 28.2 µs | 204.9 µs | n^0.20 | n^0.95 |  | 2422 |
| `moderation::item_answer/lifted` | 905.2 µs | 5.6 ms | 45.9 ms | n^0.87 | n^1.01 |  | 649799 |
| `content::answers/chain` | 12.9 µs | 114.1 µs | 1.2 ms | n^1.05 | n^1.11 |  | 4700 |

Notes on the table:

- `owner/*` size is bindings of one node (every other one withdrawn). `trust::*` size is keys in a chain. `head::*` and
  `held*` are acts with their receipts. `window::*` is members answering one window. `key_end::*` is key records.
  `audience::family_in/table` is the number of patterns of the family table, up to its 388. `audience::contains` is
  the keys of the audience asked about, each a key of the person's list, with a `keys` closure of the host that copies
  the whole list for each call. `audience::receives` and `copy::route` size is keys in the room or on the list.
  `moderation::item_answer` is members each objecting to the one flag. `content::answers` is the member's acts.
- `seat::Seats::tips`, `line::settle`, `line::void`, `seat::left_in_past` and `seat::met` read a value that the setup
  has built: they are constant in the size, and their cost is in the setup of the bench (its section).
- `trust::reaches/*` build their edge index on every call; `trust::EdgeIndex::reaches/*` is the call with a kept index
  (`PERF.md` has these as they were before; the growth here is the same).
- `seat::person_keys/device_list` and `mls::members_for_commit/n_devices` are too slow past a few tens, so the harness
  runs them at their own sizes, below.

### Reading a person's list of devices (`seat::person_keys`, issue #203)

Size is the number of changes on the list, each a device added and taken off again, each counted by two keys and built
on the one before (the shape of `roster_change.json`'s `cycles`). Every row concluded. The issue's own numbers are
0.09 s at 9, 0.30 s at 12 and 0.71 s at 15 (`seat::person_keys`, 0.16.2 source).

| changes | time | allocations | growth |
|---|---|---|---|
| 4 | 4.9 ms | 89820 |  |
| 8 | 79.0 ms | 1074502 | n^4.03 |
| 12 | 448.6 ms | 5711354 | n^4.28 |
| 16 | 1.6 s | 20111100 | n^4.40 |

About the fourth power, and a little more from 12 up. (The harness skips it at 128 and 1024: its cost would be weeks.) *After the second lane: section 5.*

### A commit's members (`mls::members_for_commit`)

Size is the devices of one member, each vouched, all in the commit's tree, every row concluded (the rows of
`mls_commit.json`'s commits scaled; the answer is checked to hold all n devices).

| devices | time | allocations | growth |
|---|---|---|---|
| 2 | 812.7 µs | 8120 |  |
| 4 | 3.5 ms | 38792 | n^2.10 |
| 8 | 27.3 ms | 323833 | n^2.97 |
| 16 | 365.0 ms | 3845956 | n^3.74 |
| 32 | 3.5 s | 57103993 | n^3.27 |

About the cube. It is asked once per Commit a node takes, and a person with 32 devices costs 3.5 s. *After the second lane: section 5.*

## 3. The inventory: the public functions that take a set of rows

`279` public functions of the crate take rows in some form (a concluded set, a past, a graph, a slice or an iterator of
rows). `24` have a bench. The rest have none: their growth is not measured. The list is by module, from the signatures.
Functions that take their facts as closures over a host's own reading (`audience::family_in`, `family_of`, `receives`,
`contains`, `place`; `copy::route`) are not in this count: their benches are in section 2.

| module | functions taking rows | with a bench | bench | without a bench |
|---|---|---|---|---|
| `agent_consent` | 2 | 0 |  | `acts_under`, `may_act` |
| `amendment` | 1 | 0 |  | `profile` |
| `audience` | 2 | 0 |  | `audiences`, `audiences_owing` |
| `blob` | 9 | 0 |  | `held_here`, `live_holders`, `custody_for`, `kept_by_other_row`, `may_offer`, `may_offer_under`, `may_offer_unwithheld`, `may_receive`, `arrived_for` |
| `conferral` | 1 | 0 |  | `answers` |
| `config` | 1 | 0 |  | `config_value` |
| `consent` | 18 | 0 |  | `conclude_rule`, `voice`, `federation_of`, `placed`, `waits`, `ownership_ends`, `person_ends`, `may_withdraw`, `withdrawn`, `in_term`, `winners`, `in_force`, `grants_in_force`, `peer_set`, `bilateral`, `may_send`, `send_grants`, `replication_set` |
| `consent_state` | 4 | 0 |  | `stance_fold`, `stance_fold_with_basis`, `consent_read`, `consent_read_why` |
| `contact_end` | 1 | 0 |  | `contact` |
| `content` | 5 | 1 | `answers` | `answers_named`, `changed`, `changed_named`, `revision_head` |
| `copy` | 2 | 0 |  | `withdrawn_by`, `owner_confers_reads` |
| `cut` | 2 | 0 |  | `new`, `new_without` |
| `derived` | 10 | 0 |  | `wins`, `slot`, `slot_spoken`, `counts`, `live_edges`, `means`, `tally`, `fold_default`, `claims`, `claims_withdrawn` |
| `graph` | 4 | 1 | `new` | `with_order`, `sub`, `reserve` |
| `held` | 6 | 2 | `new`, `admit_all` | `of`, `reserve`, `differential`, `differential_foreign` |
| `held_view` | 2 | 2 | `admit_all`, `resume` |  |
| `key_end` | 25 | 4 | `conclude_rule`, `live`, `ended`, `retained` | `conclude_rule_with_seat`, `counts`, `counts_by`, `voided`, `closing_voids`, `ends`, `key_ends`, `revoked_at`, `revoked_in`, `revoked_among`, `counts_for`, `own_row`, `bytes_retained`, `live_at`, `ended_at`, `retained_at`, `successor`, `first_key`, `record_in_force`, `revocation_in_force`, `greatest_end` |
| `key_grant` | 2 | 0 |  | `concludes`, `in_force_at` |
| `layers` | 7 | 1 | `conclude` | `kept`, `with`, `new`, `recording`, `sub`, `arrive` |
| `line` | 9 | 2 | `settle`, `void` | `counted_acts`, `own_line`, `own_line_with`, `settle_with`, `settle_except`, `void_with`, `void_except` |
| `location` | 3 | 0 |  | `in_force`, `admits_member`, `rooms_containing` |
| `manifest` | 2 | 0 |  | `ends`, `new` |
| `mls` | 18 | 1 | `members_for_commit` | `seated_before`, `leaf_vouch_live`, `members_at`, `vouches_for_commit`, `delta`, `branch_standing`, `commit_head`, `commit_delta`, `key_package_spent_by`, `key_package_served`, `key_package_spent`, `welcome_counts`, `commit_stands_alone`, `welcome_starts`, `branch_standing_from`, `commit_head_from`, `commit_delta_from` |
| `moderation` | 10 | 1 | `item_answer` | `consented`, `held_for`, `flag_readings`, `withhold_reading`, `keep_counts`, `word_of`, `report_word`, `item_state`, `item_held_for` |
| `one_chat` | 1 | 0 |  | `chat` |
| `ops` | 10 | 0 |  | `sel`, `sel_before`, `group_by`, `least`, `greatest`, `min_of`, `max_of`, `one`, `count`, `sum_per` |
| `quarantine` | 1 | 0 |  | `new` |
| `refused_peer` | 1 | 0 |  | `new` |
| `refused_peer_gather` | 1 | 0 |  | `give` |
| `route` | 3 | 0 |  | `ever_bound`, `linked_bound`, `in_force` |
| `seat` | 98 | 7 | `new`, `person_keys`, `members_at`, `left_in_past`, `voices`, `seat_rule`, `conclude` | `protocol_record`, `protocol_of`, `counted_body`, `stalled_recovery`, `stalled_recovery_waits`, `declared_count`, `keeps_counts`, `root_reading`, `act_in_force`, `lone_act_in_force`, `content_withhold`, `lifts_of`, `persons_over`, `seat_key`, `seat_ends`, `row_counts`, `recovery_verdict`, `founding_reading`, `founding_entries`, `for_reader`, `deferral_seat_at`, `key_record_ended`, `own_row`, `seat_lane_ends_ok`, `registered_ends`, `takes_up`, `agent_keys_of`, `agent_keys`, `place_reading`, `kinds_at`, `kinds_at_in`, `statement_voice_at`, `person_at`, `author_person_at`, `author_revoker_at`, `withdrawal_by_author`, `key_ends_before`, `withdrawal_by_author_kept`, `key_evicted`, `key_evicted_at`, `nodes_of`, `owners_ever`, `linked_keys`, `person_keys_ever`, `nodes_ever_of`, `device_list_owed`, `next_change_names`, `live_owner`, `live_owner_in`, `live_owner_in_unstated`, `live_binding_in`, `live_binding`, `owner_at_rows`, `owner_at_rows_in`, `one_owner`, `live_binding_at`, `live_holders`, `live_roster`, `owner_confers`, `members_at_row`, `of`, `with`, `rule`, `over`, `machine_seated_in`, `persons_of`, `for_reader`, `members_in`, `members_in_scopes`, `left_in_past_by`, `stay_ended_in_past_by`, `stay_ended_in_past`, `answer_keys`, `quorum_standing`, `stands`, `voices_with`, `lift_voices`, `final_by_ack`, `self_roster_ends`, `merge_concludes`, `seat_rule_why`, `group_of`, `widening_enabled`, `proposal_state`, `infra_live`, `count_members`, `count_left_by`, `count_left`, `is_founder`, `still_met`, `authority_gate_at` |
| `standing` | 2 | 0 |  | `owner_of`, `answers` |
| `study` | 1 | 0 |  | `read` |
| `trust` | 1 | 0 |  | `meet` |
| `window` | 13 | 2 | `rule`, `outcome` | `own_withdrawals`, `unwithdrawn`, `unwithdrawn_in`, `rule_why`, `rule_bound`, `rule_bound_why`, `landing_stands`, `self_roster_stands`, `outcome_bound`, `family_lone_stands`, `lone_admission` |
| `withdraws` | 1 | 0 |  | `taken_down` |

What is asked on which path, for the functions without a bench whose use is known from the docs of the crate:

- On every row a node takes, with a peer: `audience::place`/`place_in` (six family readings a row; the `family_of` bench),
  `copy::route`, `copy::withdrawn_by`, `consent::may_send`, `blob::may_offer*` and `may_receive`.
- On every row a node concludes: `seat::seat_rule` and `window::rule`, `key_end::conclude_rule`, `consent::conclude_rule`,
  `mls::*` for a room that has a commit.
- Whenever a node reads a person: `seat::person_keys`, `seat::nodes_of`, `seat::live_owner`, `seat::persons_of`, `seat::members_at_row`.
- On a join or a leave: `mls::delta`, `commit_head`, `branch_standing`, `welcome_starts`.

These are the functions to give a bench next: `seat::nodes_of`, `seat::live_owner`, `seat::members_at_row`,
`audience::audiences`, `consent::may_send`, `blob::may_receive`, `mls::delta`, `mls::commit_head`, `vote::election_counts`.

## 4. The functions that grow faster than n log n

From section 2 (exponent 128 to 1024 above 1.25), in order of what they cost at 1024:

- `owner/conclude+Seats::holders` and `owner/Seats::new+one`: about n^1.9, 250 to 280 ms at 1024 bindings and 2.6 million
  allocations. **Mended by the second lane** (section 5: 15 to 17 ms at 1024, n^1.1 from 512); it is not a change of the versions, it was
  the same at `kernel-v0.6.27`.
- `window::rule/conclude` and `window::outcome`: n^1.6 to n^1.7, 150 ms for one window of 1024 members.
- `head::View::answers`: n^1.9, 38 ms at 1024 (this is issue #4's quadratic past walk).
- `audience::contains`: n^2.0, 38 ms at 1024 keys: it asks the host's `keys` closure of the person once for every key of
  the audience it is asked about, and the closure returns the whole list each time.
- `head::purge`: n^1.7, 26 ms at 1024.
- `held::new/*`, `held::refold(one)`, `held::refold_dependents/*`, `held::past_bytes(every past)`: n^1.5 to n^1.9.
- `trust::reaches/*`: n^1.6 to n^2.1 at 1024 (the edge index is built on each call; with a kept index, n^0.9 to n^1.4).
- `seat::person_keys`: about n^4 in the changes of the list; `mls::members_for_commit`: about n^3 in the devices. **Both made cheaper by the
  second lane** (section 5: 14 and 160 times at 16 changes and 32 devices), to about n^2.9 (16 to 32 changes; 32 to 64 devices) and n^3.5
  (64 to 128 devices): not yet n^2.

Linear or near it (every other bench): `graph::Graph::new`, `seat_rule`, `group_count`, `members_at`, `voices`,
`Seats::new` and its readings, `key_end::*`, `held_view::*`, `copy::route`, `audience::receives`,
`moderation::item_answer`, `content::answers`, `audience::family_in` (by the patterns asked).

## 5. What was changed

### The second speed lane: #203, a commit's members, and `owner/*`

The lane took the three readings of section 4 that grew too fast for a host's hot path and made them cheaper **without changing an
answer**. Each number below is the best of three runs of `examples/persist_paths` (one bench to a process, as in section 1), on the
same shared 4-core container as the rest of this file: it is not pinned, so read a difference of less than 1.5x as noise. BEFORE is
the library at `a52918e5` (this branch before the lane), AFTER its head, both with the harness of the head.

**1. `mls::members_for_commit` (time in the devices of one member).**

Cause: a commit reads each vouch's device by the person's list as it stands in that vouch's own past (`link_person`, M10), and each
vouch read the whole list again: `author_person_at` built the persons over the vouch's past (`rosters_read`, itself about the square of
the list's changes) for each of the n vouches, so n times n squared. All vouches of a commit have the same past but for themselves.

What was done: the vouch row is left out of the rows its own persons are read over where it states nothing a list reads
(`says_nothing_of_lists`: no seat kind, no landing, eviction, addition, key end, head, seat, object or key record; a row that states
any of these is read with itself among the rows, as before), so the vouches with one past ask for the same rows; and `live_in` keeps what
it reads of the lists (the roster memo, `CutSpec::roster_memo`) between the vouches.

| devices | before | after | allocations before | after | growth before | growth after |
|---|---|---|---|---|---|---|
| 2 | 467.7 µs | 404.4 µs | 8224 | 4517 |  |  |
| 4 | 2.2 ms | 561.1 µs | 39486 | 8851 | n^2.22 | n^0.47 |
| 8 | 17.7 ms | 1.4 ms | 330134 | 23486 | n^3.01 | n^1.37 |
| 16 | 247.1 ms | 5.5 ms | 3920362 | 86301 | n^3.81 | n^1.92 |
| 32 | 4.39 s | 27.0 ms | 58143042 | 446469 | n^4.15 | n^2.30 |
| 64 | (not run) | 203.1 ms | | 3381156 | | n^2.91 |
| 128 | (not run) | 2.24 s | | 35600783 | | n^3.46 |

The bench now runs to 128 devices. The cube is gone at the sizes a call group has (a commit of 32 devices: 4.4 s to 27 ms, 160 times
less), and the cost in the vouches is now one reading of the list. What is left is that reading of one device list of n adds (the same
machinery as 2): past 32 devices it grows again about as n^3, so 128 devices cost 2.2 s. It is **not** near linear times log; see
section 7.

**2. `seat::person_keys` over a list with many changes (issue #203; size is the changes, each a device added and taken off).**

Cause, as found by the first lane and checked by counting what the reading does (callgrind, a count of the members read at a head): a
counted change is read in a reading state of its own (`quorum_counted` makes one where the caller gave none, as do `group_void_of`
and `head_current`), and each of them asks for the members at the heads of its past and builds the seats there. Over a list of n
changes, 2n counts were read (so the memo of counts worked), but each read the members at about n heads again: a count of the misses
in `members_at_memo` at 6 changes (on an early build of the fix) found 258 asks for 25 different questions. So the work was n times (n heads times a build over the head's past).

What was done: the members at a head are kept in the roster memo beside the counts (`RosterMemo::members`), keyed as `members_at_memo`
keys them (heads, the rows beside them, the changes void, object, scope) and by the reading state (`StateKey`, as the counts are); a
graph keeps the view it made for one set of flags (`Graph::view`) instead of copying and sorting every row id on each ask of the
count memo. No reading is asked another way.

| changes | before | after | allocations before | after | growth before | growth after |
|---|---|---|---|---|---|---|
| 4 | 4.7 ms | 2.0 ms | 90203 | 35699 |  |  |
| 8 | 53.4 ms | 10.1 ms | 1075849 | 193709 | n^3.49 | n^2.37 |
| 12 | 270.3 ms | 29.3 ms | 5714241 | 581029 | n^4.00 | n^2.63 |
| 16 | 925.3 ms | 66.5 ms | 20116103 | 1309345 | n^4.28 | n^2.85 |
| 24 | (not run) | 223.2 ms | | 4256051 | | n^2.99 |
| 32 | (not run) | 532.2 ms | | 10010294 | | n^3.02 |

(The first lane's run of this table had 1.6 s at 16; the same build gave 0.93 s in this lane's run: the container is shared, and that
run was made while other work was going on.) It is 14 times faster at 16 changes; it is not n^2: the
growth is now about the cube, because each count still builds the seats at the heads of its past, and a build reads its rows over strings. Option 1 of the first lane (a count takes the list at its head from the one before it)
is what would make it n^2, and it changes `Seats::build`; not done (section 7).

**3. `owner/*`: was it a regression, and what is the cost?**

Not a regression. `PERF.md` says 1.0 ms and 0.5 ms at 1024 bindings; `owner/Seats::new+one` over 1024 bindings, built from each tag with
the harness of that tag (the same rows: `owner(n)` is the same function at every tag), best of three, gave:

| tag | 128 bindings | 1024 bindings |
|---|---|---|
| kernel-v0.6.27 (the commit `PERF.md` was written at) | 3.2 ms | 209 ms |
| kernel-v0.6.28 | 4.3 ms | 301 ms |
| kernel-v0.8.4 | 3.3 ms | 320 ms |
| kernel-v0.11.2 | 3.2 ms | 279 ms |
| kernel-v0.14.0 | 4.0 ms | 285 ms |
| kernel-v0.16.0 | 3.2 ms | 332 ms |
| kernel-v0.17.0 | 3.2 ms | 245 ms |
| kernel-v0.18.0 | 4.6 ms | 295 ms |
| kernel-v0.19.0 | 3.6 ms | 331 ms |
| kernel-v0.19.1 | 4.8 ms | 238 ms |
| this branch before the lane | 3.5 ms | 237 ms |

All within the noise of this container of each other: 200 to 330 ms at 1024, at every tag, including the one `PERF.md` was written
at. The figure of `PERF.md` is not reproduced by its own commit with its own bench, so there is nothing to bisect: the cost was there
before `PERF.md` and is not since 0.19.0. What differs between tags is the cause. At 0.6.27 the square is in `Seats::build_r`
(`body_change`, `behind_act`: 513 million instructions over 256 bindings). Since 0.7.4 it is the withdrawal of a binding: each one asks
who its signer speaks for (`binding_voice_read`, so `act_person`), which builds the persons over every row held but the withdrawal
(`Persons::over`: a map of all rows, a set of all keys and a copy of all ids, on each of the 512 withdrawals): 82 percent of the
instructions at 256 bindings.

What was done: the persons over a set that holds no list of keys (no founding offer, no key's own end of its record) with no key view
and no links are each key by itself, whatever rows are left out. `act_person` now says so at once (`no_lists`, read once for a set and
kept in the `Concluded`). Any set with a list, a key view or links is read as before, so a host that has the key lane in its spec does not
gain: where this does not apply, the cost is as in the table above.

| bindings | `owner/conclude+Seats::holders` before | after | `owner/Seats::new+one` before | after |
|---|---|---|---|---|
| 3 | 19.5 µs | 13.6 µs | 11.0 µs | 8.5 µs |
| 16 | 158.7 µs | 67.3 µs | 90.3 µs | 39.6 µs |
| 128 | 3.6 ms | 764.0 µs | 3.5 ms | 537.1 µs |
| 512 | 60.7 ms | 7.7 ms | 55.9 ms | 4.6 ms |
| 1024 | 263.1 ms | 16.5 ms | 237.2 ms | 14.7 ms |

(allocations at 1024: 2642626 to 78018, and 2612901 to 47269.) From 128 to 1024 the growth is n^1.5 and n^1.6 (it was n^2.1 and n^2.0), and n^1.1 from 512 to 1024.

**How equality of answers was shown.** No reading was changed in what it asks; each change keeps something already read, or leaves out a
row that reads nothing, and the cases below show each is so:

- `cargo test --release` in `crates/ciris-kernel`: the same tests pass before and after (section 6), among them the conformance tests
  against the models' checks (`mls`, `mls_commit`, `device_list`, `roster_change`, `owner_lane`, `key_person` and the others).
- `src/kept_tests.rs` reads, for each change, the same inputs twice: as the code is, and with `old_reading` on (a test-only switch at the
  five places where a kept reading is looked up; it makes each reading again every time, as it was before it was kept), and asserts that
  every answer is equal. The inputs: random small rooms (120 of each, `KEPT_CASES` sets the number) in the shapes of `device_list.rs`,
  `mls_commit.rs` and `owner_lane.rs` (random heads, merges of two heads, counts of random sets of keys, keys taken off, keys that
  revoke themselves, vouches replaced, withdrawn, lapsed or signed by a key no list names, bindings withdrawn by the owner, the node, another
  key or a stranger, with and without a list of the owner's); and the **cases of 18 fixtures** (the first 120 cases of each with rows, 1,457 by default and 3,330 with `KEPT_CASES=600`: the models' checks,
  with forks, voids, landings, acknowledgements, revocations), each read for every key in it (`person_keys`, `person_keys_ever`, `owner`), for
  every seat it places (`holders`) and, where it has a commit, its members. The default run is 13 s; `cargo test --release kept_tests --
  --ignored` reads ten times as many and takes about four minutes.
- The test is able to fail: a cache key of `members_at_memo` that leaves out the reading state, and a `no_lists` that is always true, each
  make it fail at once (tried, then taken out).
- The old readings are not kept as a second copy in the library: what is there is one reading, with the switch of the test in a few `#[cfg(test)]` lines.

### #116: `audience::matches` allocated two `Vec`s for each pattern tried

Measured first: `audience::family_of` for five family names took 99 µs and made 2,439 allocations (about 20 µs and 490
allocations for one name; the issue counts 4,600 splits a check, six readings of the name a row). The cause is as the
issue says: `family_in` tries each of the table's 388 patterns, and `matches` split the pattern and the name into two
`Vec<&str>` each time.

Changed: `matches` walks the segments of both with an iterator and no `Vec` (`src/audience.rs`, the function `matches`
only; nothing in `seat.rs` or `window.rs`). It is not the function the issue proposes: that one answers differently for a
pattern whose first segment is empty and whose last is `*` (`":*"`); this one keeps the old answer there.

Proof that no answer changed: the old and the new `matches` were run against each other over every pattern of up to four
segments and every name of up to five segments, from the segments `""`, `a`, `b`, `*`, `{x}`, `a*`, `*a`, `{`, `}`,
`{a`, `**` for patterns and `""`, `a`, `b`, `*`, `{x}`, `{` for names: 16,105 patterns times 9,331 names, 150 million
pairs, equal on each. And `cargo test --release` (below).

| | 16 | 128 | 1024 (the whole table) | allocations |
|---|---|---|---|---|
| `audience::family_of`, five names, before | 99.3 µs | 99.2 µs | 99.2 µs | 2,439 |
| `audience::family_of`, five names, after | 17 to 29 µs | 17 to 24 µs | 17 to 19 µs | 0 |
| `audience::family_in/table`, five names, before | 6.5 µs | 57.3 µs | 99.2 µs | 192 to 2,439 |
| `audience::family_in/table`, five names, after | 1.6 µs | 10.9 µs | 17.1 µs | 0 |

From 4 to 5.6 times faster (four runs, 17 to 29 µs after; the one noisy run is the full one, the other three gave 17.5 µs), and no allocation. Not done: the issue's further step (keep the family of each name, so the six readings
of a row are one); it needs a kept state the crate does not have, and the new cost of one reading is 3.5 µs.

### #203: reading a device list with many changes

Measured (section 2): the fourth power of the changes, as the issue says, 0.087 s for 9 changes here (the issue has 0.09 s),
1.6 s for 16.

Where the time goes (counts from the bench at 3, 5, 7 and 9 changes, `seat::quorum_over`): the counts read for the
first time (the memo's misses) are 28, 66, 120 and 190, about twice the square of the changes; the counts asked of the
memo and found (its hits) are 99, 680, 2,401 and 6,174, about the fourth power. So the work is in the asks, not in the
counts: each of the n² counts read builds the seats of its own past (`Seats::build`, through `rosters_read`) and asks the
memo for every change of that past. And each ask costs time in the size of the view: `view_key` builds a vector of every row of
the graph (its id, concluded, counting) to look the count up. A profile (callgrind, 7 changes) puts 46% of the time inside
`quorum_counted` (`members_at_memo`, `group_void_of`, `void_changes`, then `Cut::new_without` and `voided`, 19% and 15%).

No change made. The ways to make it cheaper that would not change an answer are these, and none is small:
1. a count takes the list at its head from what was read for the change before it, not from the start (the issue's own
   proposal and #4's kept state): a change of how `Seats::build` and `rosters_read` go, in `seat.rs`, where another writer is at work;
2. a memo key that is not the whole view (an id of the view, made once per graph, instead of a vector of every row per ask):
   this cuts the cost of each of the 6,000 asks, not their number, so the fourth power stays;
3. `rosters_known` with no memo in the spec makes a fresh memo per call: a reading of `person_keys` that is asked twice
   does all of it twice.

The test that holds it (`a_device_added_and_taken_off_again_does_not_multiply`, on branch `kernel-list-cost`) is not on this
branch. The bench for it is now here: `seat::person_keys/device_list`.

### #4: incremental folding and cold-start (measured only, no code)

`HeldView` (`held_view.rs`) is the kept state; persist does not yet keep it between calls (ROADMAP section 7, "Cost"). The benches
exist already. Rows are shaped as persist's (32-byte id, 76-byte key), n acts with a receipt each, purged at a checkpoint,
then one act and 16 receipts of it arrive.

| at n acts | 1,024 | 16,384 |
|---|---|---|
| cold: `head::View::new` over the store and the new rows | 3.9 ms | 101 ms |
| one receipt with no kept state: `View::new` again (`refold(one receipt)`) | 3.7 ms | 102 ms |
| one receipt with the view kept (`admit(one receipt)`) | 7 to 8 µs | 34 µs |
| one act and its 16 receipts waiting, view kept (`admit(one act, 16 receipts waiting)`) | 32 µs | 131 µs |
| restart: `resume` from a checkpoint (and `resume+admit` of the rows since) | 3.5 ms (3.8 ms) | 110 ms (110 ms) |
| `checkpoint` (`checkpoint_bytes`) | 46 to 62 µs (100 KB) | 2.9 ms (1.6 MB) |
| `clone` of the view | 0.8 ms | 29 ms |

What a kept state saves: a receipt costs 8 µs instead of 3.7 ms (about 470 times) at 1,024 acts and 34 µs instead of 102 ms
(about 3,000 times) at 16,384: the cost of admitting one row stops growing with the store (it grows about as n^0.5 here, from
the fixed 16 receipts and the tips). It is what the bound `visited = 1 + what it names` says in the test. What it does not save:
a restart. `resume` from a checkpoint costs about the same as a cold fold (3.5 against 3.9 ms at 1,024 and 110 against 101 ms at
16,384), because it fetches and reads the rows back, so a node that restarts pays the whole fold once, and a checkpoint buys
nothing at start. (Not measured: 64,000 acts, the issue's size: the set-up is about two minutes at 16,384 and linear in the
store; and a checkpoint that resumes without the rows, which the crate does not have.)

## 6. The change's proof

`cargo test --release --no-fail-fast` in `crates/ciris-kernel`, whole output read for `FAILED`, `overflowed its stack` and
`process didn't exit`:

- before any change of mine (`kernel-next-work`): 367 passed, 1 failed:
  `one_reading::who_a_key_is_in_a_room_is_answered_in_one_place` (`tests/one_reading.rs:142`). It fails before my changes
  and is not about anything I touched.
- after #116 (`audience::matches`): 367 passed, the same 1 failed. No `overflowed its stack`, no `process didn't exit`.
- `cargo clippy --all-targets -- -D warnings` and `cargo fmt --check` pass.

### The second speed lane

`cargo test --release` in `crates/ciris-kernel` on `kernel-next-work` merged into `lane-speed` (`a52918e5`), the whole output read for
`FAILED`, `overflowed its stack` and `process didn't exit`:

- before any change of the lane: 372 passed, 0 failed, 2 ignored (the one failure of the first lane, `one_reading::who_a_key_is_in_a_room_is_answered_in_one_place`, is
  gone with the newer `kernel-next-work`).
- after the three changes (`014c6ad6`): 376 passed, 0 failed, 3 ignored; the tests are the same tests with the same result, and the four new ones
  (`kept_tests`) and one new ignored (`the_kept_readings_over_ten_times_the_inputs`, about four minutes). No `overflowed its stack`, no `process didn't exit`.
- `cargo fmt --check` and the no_std build (`cargo build --release -p ciris-kernel --target thumbv7em-none-eabihf`) pass.
- `cargo clippy --all-targets -- -D warnings` fails **before and after** on seven places the lane did not touch, all from `kernel-next-work`:
  `mesh_config.rs` (`unnecessary_map_or`, five places) and `tests/accord_halt.rs` (`doc_lazy_continuation`, two places). With those two lints
  allowed (`-A clippy::unnecessary_map_or -A clippy::doc_lazy_continuation`) the crate, the lane's tests included, is clean.
- `tests/one_reading.rs` passes and its list is unchanged: the new `says_nothing_of_lists` makes no call it looks for, and the person map
  `author_party_at` reads is still the one call `Persons::over(` of that function (listed).

## 7. Not done

- Functions changed: `audience::matches` (the first lane; section 5 has the rest), and by the second lane those in the list at the end of this section. #203 is made 14 times cheaper at 16 changes, not fixed: it still grows about as the cube (section 5).
- 255 of the 279 functions taking rows have no bench (section 3 has the list). The ones listed after it are the next ones.
- Size 16,384 (persist's) was run only for `held_view::*`; the others stop at 1,024 (the two slow readings at the sizes of their own tables).
- `head::View` and `held::Held` methods are measured (section 2) but are methods on a kept value, not counted in the table of section 3.
- The numbers are from one run on a shared 4-core container; `tools/kernel_bench_ab.py` on the bench workflow's runner is the way to compare two builds.
- The second lane did not reach n^2 for `person_keys` or near linear for `members_for_commit`. What is left is the reading of one device
  list: a count builds the seats at the heads of its past, and each build reads its rows again. The way to n^2 is the first lane's option 1 (a count
  takes the list at its head from the one read for the change before it), which changes `Seats::build_r` and `rosters_read`. Not done, because the
  answer of a build for a past would then be computed by a second path, and the lane's rule is that only one reading remains.
- `owner/*`: the fast answer holds only for a set with no list of keys, no key view and no links. A host that reads owner bindings with its key lane in
  the spec (`CutSpec::key_view`), or with a person's list among the rows, reads each withdrawal of a binding over the set as before (about n^1.9).
  Keeping that reading across withdrawals needs the persons over a set less the withdrawal, which is a different set for each: not done.
- The numbers are the best of three on a shared container; a rerun may differ by 1.5 times, and the first-lane tables above are single runs.

**Functions and types touched by the second lane** (for the merge; `seat.rs` and `window.rs` have other writers):

- `src/seat.rs`: new `says_nothing_of_lists`, new `no_lists`, new type `MembersKey`; changed `author_party_at` (the rows of its persons), `act_person` (`kv` is
  now an `Option`; its three callers `binding_voice_read`, `Seats::binding_author` and `Seats::owner_revoked` each pass `spec.key_view()` or `None`, as before),
  `quorum_over` (the set of read rows is a vector of flags), `members_at_memo` (the roster memo is looked up and filled), `view_key`, the type `ViewKey`, `RosterMemo` (a new
  field `members`) and its `Default`, `rosters_known` (a line for the test switch). Every test-only line is `#[cfg(test)]`.
- `src/graph.rs`: `Graph` (a field `views`), new `View`, new `Graph::view`, and `Clone`, `with_order` and `push` where they set or clear the field.
- `src/layers.rs`: `Concluded` (a field `no_lists`), `with`, `clone`, `conclude_pushed`.
- `src/mls.rs`: `live_in` (a memo of the lists for its vouches).
- `src/lib.rs`: only for the tests: `#![cfg_attr(not(test), no_std)]`, `extern crate self as ciris_kernel`, `old_reading`, `common`, `kept_tests`.
- `src/kept_tests.rs` (new), `examples/persist_paths.rs` (`H::run`: `BENCH_ONCE=1` does one call and no timing; the commit bench runs to 128 devices).
