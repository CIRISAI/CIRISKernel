# Decided against: a fourth case of a reader's start

Model: `mls.py` (`decided_against_arm`, called from `welcome_starts`), cases and planted breaks in `check_commit.py`, Part 9
(`DA`, `DAS`, `DAH`). The arm is on by default; the MUT string `decided_against_off` gives the reading without it.

## The field case

A and B are in one group. A commits an Add of C and B an Add of D on one predecessor. A later Commit X decides for A's branch and
names B's in `refs.further_prev`. D was welcomed into B's branch only, its leaf is not in the deciding line's tree, and it holds
no state to apply X from. D has placed its owed KeyPackage row (so arm (c), "Acknowledged", makes B's Commit its start and it is
no Joiner). Today its only way out is to withdraw its vouch, which takes it out of the room.

## The rule, as proposed and as modelled

Proposed: a Welcome that counts makes its cited Commit Y a start for the reader it names where one Commit X exists with: (1) X
stands by the reading that uses no start; (2) X names in `refs.further_prev` a Commit that is the reader's start or has it in its
causal past; (3) the Commit X names in `refs.prev` does not have the reader's start in its causal past; (4) Y is X or has X in its
causal past.

**Modelled, with the wording that the cases require (the verdict: sound, with changed wording):**

> A Welcome that counts makes the Commit Y it cites a start for the reader it names, in the group of Y, where every *current start*
> s of the reader is *decided against*. The reader's current starts are its starts by the three existing cases, in Y's group,
> leaving out any that another of them has in its past; there is at least one. A start s is decided against where a Commit X
> exists with all of:
> 1. X stands by the reading that uses no start;
> 2. X names in `refs.further_prev` a Commit that is s or has s in its past;
> 3. X names a `refs.prev`, and it is not s and does not have s in its past;
> 4. Y is X or has X in its past;
> 5. every roster head X names is a head Y names or is in the causal past of one.
>
> "In its past" in 2, 3 and 4 and in "current start" means by `refs.prev` and `refs.further_prev` alone, never by a row a Commit
> cites or names for another reason. A start this case gives is not a start in this reading. The taker owes the KeyPackage row as
> for any start.

What changed from the proposal, and why each change is needed (each has a case and a planted break):

| change | why | case, plant |
|---|---|---|
| the past in 2 to 4 is the chain of `prev` and `further_prev`, not the causal past | a Commit may cite or name any row; one that cites a row naming D's start has that start in its causal past without being on D's line, and would make an unnamed line look decided against, or hide a decided one | DA.8, DA.8b; `da_causal_past` |
| 3 says "is not s and does not have s in its past" | X whose `prev` is s itself extends D's line; reading "has it in its past" as excluding the Commit itself gives a start | DA.2, DA.2f; `da_prev_exclusive` |
| 3 needs a `prev` | X naming only a `further_prev` extends nothing; fail closed | DA.2e |
| "every current start", each by an X in Y's past | "some start" lets a stale second start pull a reader that has a live line; "every start" strands a reader whose older start lies below the fork (common ancestor) | DA.14, DA.17, DA.19, DA.19b; `da_some_start`, `da_all_starts` |
| one X per start, not one X for all | a reader holding two starts on two branches needs two deciders; one X never covers both until a Commit names both | DA.14c, DA.19b; `da_one_x` |
| condition 5, the roster head | X may drop a member by naming a roster head after a removal; a later Y naming an older head still stands (a Commit is read at the head it names) and would bring the removed member back | DA.16b; `da_head_unread` |
| starts of the reader in Y's group only | a start of the same reader in a call group is never decided against by a Commit of the chat group; counted, it blocks every rejoin | DA.10; `da_group_unread` |

## Case table (all `welcome_starts` for the reader d2 unless stated; every case also read with the rows in reverse)

| case | sentence it rests on | answer |
|---|---|---|
| DA.1 field case: pb is d2's start, x (prev pa, further pb) decides, y on x Adds d2 | 1 to 5 hold | pb, y |
| DA.1b the cited Commit is x itself; DA.1c three Commits after x; DA.1d a call group | 4 allows X itself and later; groups equal | start |
| DA.2 x2 extends pb (prev pb, further pa); DA.2b prev is a later Commit of pb's branch | 3: d2's line is the one X extends | no start |
| DA.2c d2's start is g0, below the fork; both branches have it in their past | 3 | no start |
| DA.2d prev and further_prev both on pb's line; DA.2f prev is pb, further a later Commit of it | 3, inclusive | no start |
| DA.2e X names no prev | 3 needs a prev | no start |
| DA.3 x names pa and a third branch pc, not pb; DA.3b x names several further_prev, one is pb | 2: a line not named is live; several names are read each | no start; start |
| DA.4 x does not stand (pa states no tree); DA.4b the same with x as the cited Commit | 1 | no start |
| DA.5 cited Commit on a third branch (on pa); DA.5b on pb | 4 | no start |
| DA.6 pb moved on before x (x names pb2 on pb) | 2: "has s in its past" | start |
| DA.7 d2's start is pb2, x names pb, earlier | 2: pb's line does not have pb2 | no start |
| DA.8, DA.8b a Commit cites d2's ack row | the chain is the only link | start; no start |
| DA.9 F's prev is not held; DA.9c y's prev is not held; DA.9b, DA.9d the missing Commit arrives | a row not held is a wait: no start now, the start when it arrives | no start; start |
| DA.10 d2 also holds a start in a call group | starts of another group are not read | start |
| DA.11 two deciders x1 (against pb) and x2 (against pa) | each decides against one line only | d2: pb, y1; d3: pa, y2 |
| DA.11c a Welcome for d2 on x2, which extends pb | 3 | no start |
| DA.12 z names y1 and y2; d3 has taken y2 | d3's current start is y2 (pa is in its past); z decides against it | pa, y2, z |
| DA.12b d2 on y1, nothing for d2 on z | | pb, y1 |
| DA.12c d3 has not yet placed the row for y2 | pa is current; x2 decides against it and z descends x2 | pa, y2, z |
| DA.14 d2 holds pb and pc, x names pb only; DA.14b x names both; DA.14c two deciders | every current start | no start; start; start |
| DA.15 d2 took y (its row names y); a second Welcome on another branch | the row is the choice of line | no start for the second |
| DA.15b before the row is placed | both Welcomes are starts (a fork, the device chooses) | y and yb |
| DA.16 x's head is after the removal of p1 and y names it | p1 is not seated at y's head, the Welcome does not count | no start |
| DA.16b y names the older head | 5 | no start |
| DA.16c d2 evicted by a row in x's past | the KeyPackage serves no Welcome of a Commit past the eviction | no start |
| DA.17 an older start g0 and a newer pb | only the newer is current | g0, pb, y |
| DA.19, DA.19b two starts pa and pb on two branches | y1 on x1: the line x1 extends is d2's own; z names y1 and y2 | no start; start |
| DA.18, DA.18b, DA.18c, DA.18d (`DAS`, `DAH`) y after y0 without a tree | x stands for d2 with the arm on and off; y stands as a start; z stands by chain; heads x and z (y shadows nothing, as M13.13) | |
| DA.13h, DA.13i, DA.13j heads | the two deciders, both readers: fork y1, y2; then z names both: one head z | |

Planted breaks, one for each condition: `da_x_not_standing` (1), `da_further_unread` (2), `da_prev_unread` and `da_prev_exclusive`
(3), `da_cited_unrelated` (4), `da_head_unread` (5); and for the wording: `da_causal_past`, `da_some_start`, `da_all_starts`,
`da_one_x`, `da_further_start_only`, `da_group_unread`; and `decided_against_off`. All are caught.

## Answers to the points

- **Field case:** d2 gets the start y, so the Welcome of y is the one it applies. The model has no MLS state; "can be added" is the
  start and the Welcome counting.
- **A line not decided against:** no start (DA.2 to DA.3, DA.11c, DA.19). The existing "named without its asking" cases are
  untouched: all 236 existing cases keep their answers.
- **X that does not stand:** no start (DA.4). **Third branch:** no start (DA.5).
- **Two competing deciders:** the proposer's expectation (a reader may take either Welcome) is not what the model reads. Each
  decider decides against one line only: x1 against pb's, x2 against pa's. A reader on pb gets the Welcome of the line of x1 and
  none from x2's line, which extends its own (DA.11c); a reader on pa the reverse. A reader holding both starts needs no start
  from either and waits for a Commit that names both (DA.19). No reader hops: every start this case gives is strictly later in the `prev`/`further_prev`
  order than the start it replaces (s is in the past of F, F in the past of X, X in the past of Y), and that order has no cycle,
  so any chain of rejoins is finite and ends where nothing decides against the reader's current start. After z names both, only
  the reader on the line z does not extend rejoins (DA.12). Readers holding the same rows and the same keys answer the same;
  d2 and d3 differ only because their current starts differ. The heads they read are equal (DA.13h, DA.13i).
- **Condition 2 where the losing branch moved on:** "has s in its past" covers it (DA.6); "is s" alone does not (`da_further_start_only`).
- **A reader holding two starts:** neither "some" nor "every" as written. The right term is "every current start", where a
  start is current unless another start of the reader has it in its past, each decided against by its own X in Y's past.
  "Some" lets a reader with a live line (DA.14) be pulled by a stale one. "Every start" strands a reader that took a newer start
  above an older one below the fork (DA.17). One X for all starts strands a reader on two branches (DA.19b).
- **Condition 3:** nearly right; it must say "is not s and does not have s in its past", read over `prev`/`further_prev` only.
  X whose prev and further_prev both have s: no start (DA.2d); s a common ancestor: no start (DA.2c); several further_prev: each
  is read (DA.3b); no prev: no start (DA.2e). A better term for "the line X extends": the chain of `prev` from X, closed over
  `further_prev` links, as `_chain` reads it.
- **A reader removed on the deciding line:** the Welcome counts only for a member seated at Y's head and a KeyPackage not ended
  in Y's past, so a removal in X's head's past or an eviction in X's past gives no start (DA.16, DA.16c). A Y naming an older
  roster head than X's would have brought the member back; condition 5 closes that (DA.16b).
- **Someone who can sign Commits making X and Y:** what the case adds over arms (a) to (c) is that a reader which has already
  acknowledged a line (so it is no Joiner) is moved to a line of the signer's choosing, without its ask, when the signer's X
  decides against its line. The limits: X must stand and name the reader's line only in `further_prev`; Y must descend from X;
  Y's Welcome must count (seat at Y's head, a KeyPackage of that device, the same signer); and the reader must have no current
  start that is not decided against. The room already reads X as the head for everyone whatever the case says (a Commit naming both
  decides), and a reader who holds the fork point's state applies X's line today; the case only gives state to a reader that
  holds none. A reader that does not want the line has the same exit as before, withdrawing its vouch. The model has no signer
  checks on Commits, so who may sign X is not tested here.
- **Circularity:** none. Condition 1 reads the full reading (no start). The reader's starts in 2 and 3 are those of arms (a) to
  (c), which read only the reader's own rows and the full reading. A start this case gives is not read by this case, nor by any
  arm, so no start of this case changes whether any Commit stands (DA.18 reads `x` the same with the arm on and off). Taking the
  start y into the reader's current starts happens only through the reader's own row (arm (c)), which is the owed KeyPackage row.
- **Room against call:** no answer differs; the group (gen and call) is read and nothing else (DA.1d, DA.10). The case is sound
  for both. For a call, the media key is derived from a standing branch, which X's line is.
- **Order and missing rows:** the cases are read in both row orders. A Commit or a link not held leaves X not standing or the link
  unproved, so there is no start until it arrives (DA.9 to DA.9d). A row that arrives later can only add a start through the
  rows above, except that a later start of the reader's own (arm (c)) can end one (DA.15), which is the choice of line.

## A reader that already rejoined (checked 2026-12-25 after review)

Question: D took a Welcome citing Y (past X) and is live at Y. Can a member then move it forward with an unasked Welcome at Y2?

Reading from the text: no. The start y is given by this case, but the device that takes it MUST place a KeyPackage row naming y before
any other row, and that row has y in its causal past: by arm (c) ("Acknowledged") y is then one of the reader's starts, read from
ROWS alone. Its older start (pb) has y's chain above it, so y alone is the reader's current start. y is not decided against by
anything that is only on its own line, so a Welcome at y2 later on y's line gives nothing (DA.20); one on another branch of x gives
nothing either (DA.20b, as DA.15). When y's own line is decided against by a later X2, y is decided against like any current start
and D gets a start again (DA.20c). A removal does not reopen it: an old Welcome below the removal is not decided against (DA.20d),
and a deciding X2 after the removal with a Y3 naming an older roster head is stopped by condition 5 (DA.20e). Nothing new in the
wording is needed, and no circular reading comes back: the new case still never reads a start it gave, only the reader's own row
does that, through arm (c). Planted break `ack_unread` (existing, arm (c) dropped) changes DA.20 to DA.20e, so the cases catch it.

The one window left, as for arm (a) Joiner: before D has placed the row, a Welcome at y and one at y2 (both past X) are both starts
(DA.15b), a fork the device settles by the row it places. A reader's local state (what it applied) is not a row and is not read.

## The proposal as written against the wording above

The proposed text leaves "the reader's start", "causal past" and "has it in its causal past" open. Read each way, these are the
cases where its answer differs from the wording above (proposed answer, then this wording's):

| proposed, read as | case | proposed | this wording |
|---|---|---|---|
| any reading | DA.8: a Commit that cites d2's ack row (pb in its causal past, not on its line) | pb (x's prev has pb in its causal past: no start) | pb, y |
| any reading | DA.8b: a third branch cites the row; x does not name pb | pb, y (wrongly decided against) | pb |
| any reading | DA.16b: Y names a roster head older than X's, after a removal | pb, y (the removed member is brought back) | pb |
| "some start" | DA.14: d2 also holds pc, a live line x does not name | pb, pc, y (pulled though it has a live line) | pb, pc |
| "some start" | DA.19: d2 holds pa and pb; y1 only extends x1 | pa, pb, y1 | pa, pb |
| "some start" | DA.20e | pb, y, y3 (past the removal) | pb, y |
| "every start" | DA.17: an older start below the fork | g0, pb (stranded) | g0, pb, y |
| "every start" | DA.12: d3 with pa and y2 | pa, y2 (stranded at z) | pa, y2, z |
| "every start", one X | DA.14c, DA.19b, DA.20c | no start (stranded) | start |
| "prev has s in its past" read as excluding P itself | DA.2f: x2 extends pb | pb, y | pb |

So as proposed it is unsound at DA.8b, DA.16b and (read "some start") DA.14, DA.19, DA.20e: each lets a start in that should not
be given. It is too narrow, stranding a reader, at DA.8, DA.12, DA.14c, DA.17, DA.19b, DA.20c (read "every start"/one X).

## One observation (not changed)

y after a Commit with no tree (DA.18d): y stands only as a start and shadows none of what it names, so d2 reads x and z as two
heads. That is the existing reading for every start (M13.13); here y descends from x, so a variant could let it shadow x.
Left as it is.

## Not covered

Who may sign X, Y and the Welcome (the model checks no authority of a Commit's signer), real MLS state, concurrent roster heads
beyond DA.16b, the Rust twin, and the fixtures (`tools/kernel_fixtures.py` was not run; none of the 236 existing answers changed).
