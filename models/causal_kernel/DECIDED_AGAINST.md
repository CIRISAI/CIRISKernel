# Decided against: a fourth case of a reader's start

Model: `mls.py` (`decided_against_arm`, called from `welcome_starts`), cases and planted breaks in `check_commit.py`, Part 9
(`DA`, `DAS`, `DAH`). The arm is on by default; the MUT string `decided_against_off` gives the reading without it.

## Final wording (2026-12-25, night), the model; the Rust and the fixture follow once the wording is agreed

**A correction to 0.12.1 (arms (a), (b), (c)): an acknowledgement is where a row NAMES the Commit.** A row of the device acknowledges a Commit C
only where it is itself an MLS row (a Commit, a Welcome or a KeyPackage) and names C itself: a join row (a KeyPackage) the Commit it names, a Welcome the
Commit it cites, a Commit its own `prev` or `further_prev`. Nothing is followed further, and no other row carries it: not a message, a resignation (its
`refs.trusted_through` names the tips of what the leaver signed, so a Commit among them), a grant or a roster row. The device's own rows are the rows signed
by the keys of the reader, never by its person.
- arm (a) "Joiner": the reader has signed no Commit of C's group and no MLS row that names a Commit of that group that cites a KeyPackage of its own (or is one);
- arm (b) "Asked": as before, with b3 read over MLS rows of the reader only (the ask is the reader's withdrawal of its vouch or its acceptance, which is not an
  MLS row, and "C's past holds the ask" stays the causal past of C: a Commit cites the rows it rests on);
- arm (c) "Acknowledged": some MLS row of the reader, other than C, names C.
Worlds that go wrong in 0.12.1 and are right here: DT.1 (a resignation names c2a, the reader's message names the new head: c2a becomes a second start by (c)),
DT.2 (the same leaves a reader that has not taken its Welcome no Joiner and without a start by (a)), DT.5 (the reader's own message after its withdrawal
answers its ask and R loses its start by (b)). Two Commits that cite the reader's KeyPackage are needed for DT.1 and DT.2, a single one is not. Of the
236 earlier cases none changes.

**No exception for the ask is needed.** The ask names X only, no counting Welcome for the reader cites X, and X's prev (c2a) is never named by it: it
acknowledges nothing (DE.1, DE.3, DE.13, DE.15 answer as before with the ask treated like any row). The "chain" reading (a row acknowledges what its MLS rows
reach) needed the exception; the direct reading does not, and no case of the 236 or of Part 9 differs between them (`ack_chain` is the other reading).

**What the direct reading costs.** A reader that took the Welcome at C, placed no join row, then signed a Commit whose prev is a LATER Commit on C's line
acknowledges C by nothing it named: it is no Joiner (it signed a Commit) and holds no start from that Welcome (DE.16; DE.16b `ack_chain`: a start). A client
that places its join row before any other row, as the rules say, never meets it. A Commit of the reader that names C in `further_prev` only acknowledges C, as
the causal past always read it (DE.17).

**The fourth case ("decided against").** A Welcome that counts makes the Commit Y it cites a start for the reader it names, in Y's group, where every
current start of the reader is decided against. The reader's current starts are its starts by arms (a) to (c), in Y's group, leaving out any that another
of them has in its chain. In conditions 6 and 7 "has X in its past" is read through the chain of MLS rows (Y may come several Commits after X): the ask has X in its
past by naming a Commit that reaches X; the endorsing row is a Commit, a Welcome or a KeyPackage of the other person or device that reaches X. A third person's
message that has X in its past through a resignation is no endorsement (DT.3), and a KeyPackage that names a resignation, not X, is no ask (DT.4). The
sentence "a device signs no row that has a Commit it cannot apply in its causal past, but the ask" is not kept.

A start s is decided against by a Commit X with all seven:

1. X and every Commit in its chain stand by every check that needs no tree (held and concluded, a Commit of the group, a head stated
   and held, `mls` the head version's and well-formed, every cited row held); a tree that is stated for one of them must fit as before,
   a missing tree alone does not make it fall;
2. X names in `refs.further_prev` a Commit F that is s or has s in its chain;
3. X names a `refs.prev` that is not s and has no s in its chain;
4. Y is X or has X in its chain (and by 6 Y is not X);
5. every roster head X names is a head Y names or is in the causal past of one;
6. Y cites a KeyPackage row signed by a key of the reader that has X in its causal past (the reader's ask);
7. let O be the persons seated by the rows the reader holds at the NEWEST roster heads among them (the heads named by the Commits it
   holds that no other such head has in its past), not at a head somebody named for X, F or Y, less the reader's person and X's signer's
   person. Where X's signer is the reader's own person, or O is empty, nothing more is asked. Otherwise a row held and concluded, with X
   in its causal past and signed by a person seated at the head it names, is signed by a person of O or by another device of the
   reader's own person (a key that is not the reader's).

"Chain" is `refs.prev` and `refs.further_prev` alone. The reader's current starts are its starts by the three earlier cases, in Y's group,
leaving out any that another of them has in its chain. The reader's ask (a KeyPackage row of the reader that names a Commit no counting Welcome for it cites, and has a Commit such a Welcome cites in its past: it speaks of a later Commit, not of the one joined at) is no acknowledgment of a seat: arms
(a) "Joiner" and (c) "Acknowledged" leave it out and read every other row as before (`ack_ask_counts`, `ack_mixed_ok` are the old readings).
That is the one exception, for one kind of row, in one place. It is what the second form needs (the ask names c3, whose past holds the Welcome
Commit c2a the reader left unread: read as a row of the reader that would make c2a a current start on X's prev line, and condition 3 would
fail) and what a reader that asks before it took any Welcome needs (DE.3: it is still a Joiner, every Welcome a start, as DE.2). The earlier
wording, "a row about that Commit alone" (`ack_sole`), moved case (c) for every reader (DE.12, DE.12b); and "conditions 2 and 3 void for a
reader with no start" (`da_vacuous`) is not needed with the exception and is gone. The 236 earlier cases keep their answers, and so does
an ordinary reader (DE.12).

What each part of 7 gives up, one line each:
- *O empty* (a room of two: the only other person is X's signer): she alone can move the reader, and can harm only her own call.
- *X's signer is the reader's person*: Bob's other device can move Bob's laptop; it harms only Bob.
- *Another device of the reader's own person*: where others exist, one row of the reader's own other device stands in for a third person's;
  a member who also persuades the reader's other device passes (the reader controls both).
- *The newest heads the reader holds, not a head somebody named*: X's signer chooses the head X names and may sign an F of its own that
  names a stale head too, and then Y (DE.7, DE.10; plants `da_roster_of_x`, `da_roster_of_f`, `da_roster_union`). M can hide a person only
  from a reader that does not hold that person's admission (DE.10d). A person who joins after Y can turn a yes into a no until the reader
  has taken Y (DE.11, DE.11b); once its join row names Y, Y is a start by (c) and stays (DE.11c). A person who left before the newest head
  is not in O (DE.8); one seated at a newer head but silent makes the reader wait for another person or its own other device.
- *Seated at the head the row names, by person*: a person who is seated nowhere endorses nothing; two keys of one person are one person.

**Answers (2026-12-25, later).** *Hiding the third person with an F of M's:* yes, M signs F' on s naming a stale head, then X and Y: O read at
F's head is empty and the reader moves on Alice's word alone (DE.10b). Cure (a), the newest heads among the rows the reader holds, is the rule
(DE.10); cure (b), the union of the heads of s, F, X and Y, fails: all of them predate the person (DE.10c). (a) gives up a reader that does not
hold the admission (DE.10d) and lets a person who joins after Y turn a yes into a no before the reader took Y (DE.11b); (b) is stable but hides.
Recommended: (a). *Arm (c):* it cannot be narrowed to the ask alone. Any later row of the reader with a Commit past c3 in its past (a note
naming the head it follows) has the same effect as the ask, and a reader cut off follows c3 as its head. What moves, for every reader: a reader
holding Welcomes at two incomparable Commits and a row of its own whose past holds both, and neither alone, had both as starts and has neither
(DE.12, DE.12b `ack_mixed_ok`); nothing else changes (the 236 cases keep their answers).

**The three points of 2026-12-25 (evening).** (1) *Which world needs "2 and 3 void":* only DE.3, the reader that asked before it placed any join
row; with it off DE.3 answers none (`da_vacuous_off` in the comparison). (2) *What it allowed on its own:* a reader with two unread Welcomes and no
join row that signs an ask naming X: Y becomes a start where 1, 4, 5, 6, 7 hold, that is, only a Welcome that spends the ask and descends X with
another person (or O empty) behind it. Before the ask the same reader was a Joiner and any Welcome was a start; so it is narrower than the
reader had been, and a lone M had more power over it before the ask than after (DE.2 against DE.3b). A removed person has no seat at Y's head,
so its Welcome does not count. It also gave a start to a reader that signed a Commit of the group, holds no start and asks (DE.14b), which
case (b) (a withdrawal as the ask) serves instead. (3) *The ask no acknowledgment, the reader stays a Joiner:* yes, and it solves both with
nothing else moved: DE.3 [c2a, c2b, c4], DE.12 as it was, the 236 cases and every other case unchanged. What it leaves: a reader that signs a
NOTE (any row that is not an ask) naming c3 before it asks has c2a as a current start by (c), and is stuck (DE.13; DE.13b with `ack_sole` is
a start): fail closed, the exit is withdrawing the vouch or a new call. It rests on Edge's fact that a cut-off reader signs nothing but the
ask. DE.14: a reader that is no Joiner and holds no start gets none from an ask (DE.14b with `da_vacuous` would).
**One person with devices, in a call and in a private room** (DP.1 to DP.4): one person (p1) with three devices, nobody else seated; in a
private room (the founding row declares `membership` `private`) the person is the voice and its devices the voice's room keys, read
through the same self roster by `author_person_at`: c2a by one phone, c2b by the other, the laptop took c2b, c3 and c4 by the phones: a start
(X's signer is the reader's own person); the first form too (DP.3); no ask, no start (DP.4).

**Forms covered** (cases DC, DM, DE): the field case (first form: the reader on B's line only; DC.1, DA.1) and Edge's second form, where the
reader was added on BOTH branches and took one of them (DE.1 to DE.9): in a room of two people with three devices (A1, B1, B2) and with four
(A2 too), a room of three, the reader cut off with another reader at once (DE.9, DE.9b), before and after the join row and where
no join row was placed before the ask (DE.3), c4 removing the stale leaf and adding it anew in one Commit (the model reads trees as sets of
device keys, so the one Commit holds the key once and stands alone, its Welcome counts).
The second form's trap: the ask names c3, whose past holds c2a, whose Welcome the reader holds and left unread; read as case (c) it would make c2a a
current start of the reader, which is on X's prev line, so condition 3 would fail and the reader would be stuck. The sole-row reading above
closes it (plant `ack_mixed_ok`, DE.1).

**Considered and left out**: Edge's shortcut of reading the old Welcome for c2a now needs a condition set of its own.

**Open**: persons where the rows do not show a key's person are read by key; an agent's key, a private room's voice, and a room where Alice
and Bob are one person's devices only were not tried.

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
> 1. X stands by the reading that uses no start (first version; see "Second version" below for the wording now);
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

## Second version (2026-12-25): the reader does not hold the trees (what the first version missed)

The first version read condition 1 as "X stands by the reading that uses no start", which reads the tree of X and of every Commit in
its chain. The reader D, on the branch that lost, cannot apply the deciding line: it states trees only for the Commits in the past of
its own starts and for the Commit Y its new Welcome cites. It has none for A's Commit or for X (unless Y is X). So on D's device
condition 1 answered no in both forms (Y = X, and Y after X): DA.1 gave D trees it cannot have. Part 9 now reads every case a
second time with the trees as the reader has them (`dview`, cases `DV`), and the first wording (plant `da_full_x`) fails DV.1f, DV.1g
and every DV yes-case.

### Condition 1 now

> 1. X and every Commit in its chain stand by every check that needs no tree: held and concluded, a Commit of the group (the same
>    gen and call as the Commit that names it), its head stated and held, its `mls` the head version's and well-formed, every row it
>    cites held. Where a tree IS stated for one of them it is held to that tree as before: a stated tree that fits no head makes it
>    fall. A missing tree alone does not. Y itself keeps the full reading, with its tree, through the Welcome counting.

(`_Stands.loose`; plants `da_loose_tree_unread`, `da_loose_head_unread`, `da_loose_mls_unread`, `da_x_not_standing`.)

### What it gives up

- Y's tree is the only one D can check. If X or A's Commit holds a tree the rest of the room refuses, D cannot see it (DV.4, DV.4b:
  yes, where the first wording and a reader that holds the tree say no, DV.4c). D is then on a line the room does not read, as a
  Joiner under case (a) can be, and unlike a Joiner it had a line. DO.4b: the room refuses pm, xm and ym; its head stays pb2.
- D cannot get back by this case. A later Commit that names Y's line in `further_prev` stands only if Y stands, and it does not
  (DO.4b). The exit left is today's: withdraw the vouch (arm (b)). Where the room does accept the line (DO.4), nothing is lost.
- Two devices holding the same rows and different trees answer differently. That is already so: `welcome_counts` reads Y's tree and
  arm (b1) reads the full standing, both of which depend on which trees a device holds.
- It brings back nobody who was removed (DV.n3: x's head after the removal, y naming the older head; condition 5 and the
  seat at Y's head) and moves nobody on a line the room reads, unless condition 6 and 7 below are dropped (DM.2).
- Narrower conditions, not modelled: a missing tree allowed only for Commits not in the past of the reader's starts. It gives the
  same answers where D holds the trees of its own past, but a reader welcomed at its start holds none before it, so it would
  fail there. X's signer a member at Y's head: M below is a member, so it stops nobody who matters.

## The lone member (the rules author's question)

M, a seated member, signs pm, xm (further_prev naming pb2, D's live line, which the room reads) and ym, and sends them to D only with
a Welcome. D's line is the room's. Cases DM.1 to DM.10, each under the candidate it names (`MUT` strings `da_ask_off`,
`da_endorse_off`; both on is candidate C, the rule; both off is A).

| | what D reads | stops M? | asks of the client |
|---|---|---|---|
| 0.12.1 (case off) | keeps pb (DM.1) | yes | nothing |
| A: trees may be missing, nothing else | ym is a start (DM.2): D moves on M's word alone | no | nothing: Edge's client takes the Welcome |
| B: A and the reader asked (6) | ym is a start if ym spends a KeyPackage of D's with xm in its past (DM.3); with an ordinary one, no (DM.3b) | no, if D's client asks by itself when X names its line | places the ask row first; form 1 is gone (DM.8, DM.8b) |
| C: B and endorsed (7) | no start while only M holds xm (DM.4); a start once another member's row has xm in its past (DM.5), including ym itself signed by another (DM.6) | yes, a lone member; two members, or one person with two keys, are not stopped (DM.7) | the same as B, and it can see before it asks whether xm is endorsed (rows alone) |

What the rest of the room reads (DO.1 to DO.4c): nothing changes. D's ask and D's join row name rows the room does not hold, so
for the room those rows are not concluded (a row naming a row not held waits) and neither is anything D signs after them: D is mute
to the room until xm and ym reach it, and D holds them and can serve them. So M cannot do it in silence, and the room's head stays
pb2 (DO.1). If the room then accepts M's line (DO.4) it follows it like any Commit that names both. If it refuses (DO.4b) D is on a
line nobody reads and can only withdraw its vouch. Under A the move itself comes with no act of D's; under B it comes with an act of
D's that the client, shown xm, performs by itself; only C asks something of the room's rows before the client acts.

**The ask is not a start.** D's ask row names xm. Case (c) reads only Commits a counting Welcome cites, and none cites xm, so xm is
no start (DM.9). Where one does (D "joined at xm"), the same row makes xm its current start, which is not decided against: no
start for ym (DM.10). So the ask needs nothing of its own as long as no counting Welcome for D cites X.

**Is the fourth case only a second kind of ask in (b)?** Nearly: with 6 the ask is D's own row before Y, and "answered" is (b3)'s
and (b1)'s reading. It is kept apart because (b) leaves the roster and this case needs the reader's current starts and the decided-against
test, which are read over the starts of (a) to (c); conditions 2 to 5 are still needed with the ask (they say WHY the line is dead; the
ask alone lets an endorsed Commit that extends D's own line pull it).

### The rule (C, taken 2026-12-25)

> A Welcome that counts makes the Commit Y it cites a start for the reader it names, in Y's group, where every current start s of the
> reader is decided against by a Commit X with conditions 1 (as above), 2, 3, 4 and 5, and
> 6. Y is not X, and Y cites a KeyPackage row signed by a key of the reader that has X in its causal past (the reader's own ask);
> 7. a row held and concluded, signed by a person other than the reader and other than X's signer, naming a roster head at which that
>    person is seated, has X in its causal past.

- **Y counts as the row of 7** when somebody other than X's signer makes it: in Edge's case B or C adds D again instead of A, so 7 costs
  no extra row and no delay (DC.1, the main case). With A making Y and nobody else's row after X, there is no start until one comes
  (DC.2, DC.2b): a wait, never a wrong start.
- **By person** where the rows show whose key it is (`author_person_at`), else by key. A sibling device of the reader is the reader's
  person (DC.3); two devices of X's signer are one person (DC.8b); a device of the reader's person signing X is not another person to
  the reader (DC.8 with Y by b: a start). Plant `da_endorse_by_key` fails DC.3 and DC.8b.
- **The row must be held and concluded, and its signer seated at the head it names.** A row naming a row not held is not concluded
  (DC.5); a signer seated nowhere (DC.4, DM.7) is no endorsement; plant `da_endorse_unseated`.
- **Form 1 is no start**: a Welcome citing X itself can never be one, since X cannot spend a KeyPackage that has X in its past
  (DC.7, DV.1f, DM.8b); Y after X is the only form. One more Commit.
- **A Commit that cites the ask but is no Commit past X** (on A's branch) is no start (DC.5b, plant `da_cited_unrelated`): the ask
  alone puts X in the causal past of the KeyPackage, not of Y's chain.
- What C still gives up: two people acting together (DM.5; the model cannot tell them from honest ones); D's blindness to a tree the
  room refuses; form 1; and a wait where only X's signer has made rows after X.
- Heads are read with the trees the reader holds: for D at Y the heads are its old line and Y (the fork [pb, y]): Y stands only as a
  start and shadows nothing, as for any start. The standing and heads cases (DAS, DAH) state every tree.

## Facts the case reads from a row (for a host's adapter)

| fact (accessor) | read by | default if not supplied | what happens |
|---|---|---|---|
| a Commit (`is_commit`) | all | no | no Commit stands, no start |
| `commit_prev`, `commit_further_prev` | 2, 3, 4, the chain | none | no X decides, no start |
| the roster head (`head`) | 1, 5 | none | the Commit falls; condition 5 cannot hold |
| `commit_mls`, and the head version's `version_mls` | 1 (the group, its mls) | none | the Commit falls: no start |
| `commit_call` | the group of a start and of Y | none (the chat group) | calls read as one group; the case then needs every current start of that merged group decided against, so it can only say no more often |
| `commit_leaves` (the tree) | Y by the Welcome counting; X and its chain only where stated | none | Y states none: the Welcome does not count, no start. A chain Commit stating none: read without (by design) |
| `commit_cites`, `is_key_package` | 6 (Y's KeyPackage of the reader) and the starts of (a) to (c) | empty, false | no ask is read: no start under C |
| `welcome_commit`, `welcome_joiner`, `is_welcome` | the Welcome counting | none | no Welcome counts, no start |
| the row's signer and its names (`Row::signer`, `names`) | 7, 6 and the past | required | |

Every default is none or no, so a host that does not supply a fact gets no start, never a wrong one. A host notices by replaying
`mls_m13.json`'s `starts` cases through its adapter: any case that answers yes and the host's adapter answers no names a fact it
does not supply. `commit_leaves` is the one that can hide: a host that supplies trees only for Y and none elsewhere gets the same
answers as one that supplies all of them, by design; a host that supplies none gets no start from the Welcome counting.

## Cases: no to yes, and near misses

No to yes (0.12.1 answers no; every one also read with the reader's trees as `DV`, which gives the same answer): DA.1, DA.1b, DA.1c,
DA.1d, DA.3b, DA.6, DA.8, DA.9b, DA.9d, DA.10, DA.11, DA.11b, DA.11c, DA.12, DA.12c, DA.14b, DA.14c, DA.15b, DA.17, DA.19b, DA.20c;
and with the reader's trees only: DV.1g (form 2), DV.4 (the give-up), and under the rule DC.1, DC.2b, DC.8, DM.5, DM.6.

A near miss that stays no, for each condition: 1: DA.4 and DV.4c (a stated tree that fits no head), DV.4d (no head), DV.4e (another
gen); 2: DA.3 (x does not name pb), DV.n1 (c3 without `further_prev`); 3: DA.2f (prev is pb itself), DV.n4 (d2 already on the
deciding line); 4: DA.5 (cited Commit on a third branch), DV.n2 (a Welcome citing A's Commit); 5: DA.16b, DV.n3 (d2 removed before Y);
6: DC.6 and DM.3b (an ordinary KeyPackage), DC.7 (Y is X); 7: DC.2 and DM.4 (only X's signer or M has made a row), DC.3, DC.4, DC.5.


## One observation (not changed)

y after a Commit with no tree (DA.18d): y stands only as a start and shadows none of what it names, so d2 reads x and z as two
heads. That is the existing reading for every start (M13.13); here y descends from x, so a variant could let it shadow x.
Left as it is.

## Not covered

Who may sign X, Y and the Welcome (the model checks no authority of a Commit's signer), real MLS state, concurrent roster heads
beyond DA.16b, the Rust twin, and the fixtures (`tools/kernel_fixtures.py` was not run; none of the 236 existing answers changed).
