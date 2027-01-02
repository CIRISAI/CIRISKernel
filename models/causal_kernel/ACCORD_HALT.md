# The life of a halt (rules page, draft 3: modelled, and in the crate as `accord_halt`)

Text: CIRISConstitution `rc25`, CC 4.2.1 (reach), CC 4.2.1.1 (the halt, the fuse, the signatures), CC 4.2.1.3 (confirmation, resumption), CC 2.1
(`halt_fuse_secs`), CC 2.6.1.11 (the bundle in force, the count's floor). Their model: `formal/accord_halt`. Up to 0.15.0 the crate answered one part:
`root::Root::halt_in_force`, whether a halt's signer is a holder in force at the reader's head. This page is the rest.
Model: `accord_halt.py`, checked by `check_accord_halt.py` (70 cases, 20,198 orders in which a node may admit the rows, 30 planted breaks; H12 and H13 are in the crate as `accord_halt::replayed` and `Halts::drill_less`).

The kernel reads no clock. What only a node can know it records and hands in, and a fact it does not hand in is read so that the agents stay paused.

## What the host records and hands in
- for each halt row held: whether the node held a live acceptance edge to the root when the row was admitted (unstated: it did);
- for a halt that latched here: that it latched, the fuse in force then, and the time elapsed since the latch, on a count no wall clock moves (unstated: no time has passed). Time the node cannot
  account for counts as none;
- for each confirmation and resumption that the kernel once called counted: that it did, and the elapsed time of the halt it names then (unstated: in time);
- the charter's `halt_fuse_secs` of the bundle in force (absent: 86400).

## Rules
1. **H1 Fires alone.** A halt is one row with one statement, a holder's. It needs no count, no window and no answer. It latches where its signer is a holder
   of a bundle in force at the reader (of any of them, where a fork holds several), a rotated or double-signing holder included, the node held the edge when the row was admitted, and no
   resumption that names it is held and counted. `asserted_at` and `valid_until` are not read.
2. **H2 Waits, never refused.** A halt whose bundle is not held, or whose signer is no holder in the bundles held, waits, and latches when a bundle in force seats
   the signer. An own answer says so: it is neither "paused" nor "nothing".
3. **H3 No edge, no reach.** A node without the edge at admission is not reached by that halt, also where it takes the edge later. An edge cut later releases nothing.
4. **H4 A latched halt stays** when a later bundle removes its holder.
5. **H5 The fuse.** A halt that nobody confirmed in time has lapsed once the elapsed time reaches the fuse. A lapsed halt never latches again: the host keeps the
   latch it recorded for as long as the row is held, lapsed or resumed. A halt held with no latch recorded (one a node held and never applied) latches when it is asked,
   its fuse from zero.
6. **H6 Confirmed.** A row of family `confirmed` that names this halt, with the statements of a strict majority of the standing holders (floor included, one
   voice a holder and not a key), counted before the fuse ran out. It is counted over the bundles it names in `refs.head`, which are the ones in force
   at the reader when it is counted; a majority is asked at every one. Once counted it stays counted, whatever bundle follows. One that names a bundle not
   held waits; one that names a replaced bundle is not counted, and the holders sign again. A confirmed halt has no end but a resumption. A later one confirms nothing.
7. **H7 Resumed.** A row of family `active` that names this halt, with the same majority, at any time, confirmed or not. Held before the halt, it keeps that halt
   from latching. It ends the halt it names and no other. No other tier or key resumes.
8. **H8 The firer's voice.** The halt's signer counts toward the majority only by a statement on the confirmation row. The halt row is no voice.
9. **H9 Several halts.** Each halt latches, lapses, is confirmed and is resumed by itself, and the agents are paused while any one stands. A second halt is never lost, and ten sealed rows published at once buy one fuse and not ten.
10. **H10 What reads it.** The act gate of an agent and the gate before an admitted unit's effect. Nothing else: no row, serving, message or audience
    answer reads a halt. Raising a deferral to a person is no effectful act.
11. **H11 Notify, drill, lifecycle.** A notify and a drill are one holder's rows and pause nothing. The words are compared exactly; an unknown kind is
    unknown, never a notify. A constitutional row that shares an `invocation_id` or a nonce with another is a halt of its own: it latches at its own
    receipt, and a lifecycle row names one halt by its row id. A shared id or nonce never ranks, joins or clears a halt. The same row held twice is one
    row. A lifecycle row is counted by its own statements: an `invocation_id` or nonce it shares with another row neither joins the two nor keeps either
    from being counted. A second notify or drill with an `invocation_id` or nonce already held within `valid_until` is kept and changes nothing.

## The answers
- **For one halt:** not reached; waits (on which bundle, or on a bundle that seats the signer); to latch now; standing, with confirmed or not and the time
  left; lapsed; resumed.
- **For the node:** paused or not, with every halt that stands. This is what an agent asks before every effectful act.
- **For a confirmation or a resumption being gathered:** the holders whose statements are held, and how many more are needed.

## Settled with the text's owner (2026-12-27)
Q1 each halt latches by itself (H9). Q2 the roster is the one the row names, and counted stays counted (H6, H7). Q3 the halt row is no voice (H8). Q4 a majority at
every head in force. Q5 a resumption held before its halt keeps it from latching, whatever `valid_until` says (H1). A shared `invocation_id` or nonce joins no
two halts (H11).

Q6 a holder of ANY bundle in force fires at a fork: a missed halt cannot be recovered, and a wrong one costs one fuse. (Up to 0.15.0 `halt_in_force` asks the fold.)
Q7 a halt runs the fuse in force when it latches, and a later bundle changes no running fuse; where sibling bundles state different fuses, the longer is taken.
A confirmation held before the halt it names arrives confirms that halt when it latches (H6).

## The drill and the second row (H12, H13; CIRISKernel #191)
Text: CC 4.2.1.1 as of `rc26` (CIRISKernel#237). Word for word: "A second row of one kind, `notify` or `drill`, with an `invocation_id` or a `nonce` already held within
`valid_until` is kept and changes nothing, reason `accord_invocation_replayed`. It is never refused, since that reads held rows. The row already held is one that the
same key signed, and another holder's row with the same id or nonce is a row of its own. Of the two the second is the one with the later `asserted_at`, and at a tie the
one with the greater row id. It is a second row only where its `asserted_at` is before the other's `valid_until`." (At `rc25` the last three sentences were absent; the kernel
up to the 0.20.0 work read any signer, ordered by the place and instant at which the node admitted each row, and counted `asserted_at` equal to `valid_until` as inside.)

What the host hands in, for each notify and drill row held: its kind, its signer's key, its `invocation_id`, its `nonce`, its `valid_until` and its `asserted_at`. All six
are the row's own fields; the kernel reads no clock and no order of arrival, so the answer is the same in every order a node holds the rows. (`asserted_at` is in the unit
of `valid_until`.)

12. **H12 A second row is kept and changes nothing.** Read in the order of `asserted_at`, and at a tie of the row id (the greater is the second), a notify or a drill is a
    second row when an earlier row of the SAME KEY and the same kind, itself not a second row, has the same `invocation_id` or the same `nonce`, and this row's `asserted_at`
    is before the earlier row's `valid_until`. The answer is `accord_invocation_replayed`. The row stays held and is never refused. Another holder's row that copies an id or a
    nonce is a row of its own. A row of family `constitutional` is never a second row, whatever it shares. An `asserted_at` equal to `valid_until` is outside. Planted breaks:
    `replay_any_key` (another key's row is a second row), `tie_lesser_id`, `until_inclusive`, `order_by_id`, `replay_any_kind`, `replay_id_only`, `replay_nonce_only`,
    `replay_forever`, `replay_chain`, `replay_halts`, `second_window`. Every case is asked in every order the rows can be held in (permutations). No planted break reads
    `replayed` inside `drill_less`: a second row is of the same key and kind as a kept one, so it adds no holder (the break "a second row counts as a drill" is equal to the rule and is gone).
    Rests on:
    > "A second row of one kind, `notify` or `drill`, with an `invocation_id` or a `nonce` already held within `valid_until` is kept and changes nothing, reason `accord_invocation_replayed`. It is never refused, since that reads held rows." (CC 4.2.1.1)

    > "A `constitutional` row that shares an `invocation_id` or a `nonce` with another is a halt of its own: it latches at its own receipt" (CC 4.2.1.1)

    and, for the window, the payload table of CC 4.2.1.1: "`nonce` ... minted by the holder; single-use within `valid_until`", "`valid_until` ... bounds the
    reuse of the nonce, never the reach of a halt".
13. **H13 The holders with no drill.** Of the holders of the bundles in force, those for whom no drill row is held that is signed by a key a bundle in force
    seats for that holder. A second row (H12) is no drill; a notify is no drill; a key no bundle in force seats is no holder's. One holder is one holder, however
    many drills they signed or keys they hold (a rotated holder is one, as in H6). A holder a later bundle removed owes nothing, and a drill of theirs counts for
    nobody. The kernel says who has none and nothing about lateness: the reader holds the genesis bundle's publication time and the 7 days. Rests on:
    > "Within 7 days of the genesis bundle's publication, each holder signs and publishes an `accord:invoke:drill`, so the fire path is rehearsed on every holder's key as the mesh begins" (CC 4.2.1.1)

    > "A missing drill row is visible to every reader, and its breach is public, with no automatic consequence." (CC 4.2.1.1)

    and for "of its own key", "`drill` | **one** holder" in the table of signatures per kind (CC 4.2.1.1) and "One holder's signature is the row's one statement,
    verified against the holders of the bundle in force."

### Open questions for the text's owner (the kernel has chosen the plainest reading of each; none is settled)
1. "already held within `valid_until`": the model counts the earlier row's `valid_until` against the instant this node admitted the later row. The text could mean
   the later row's `valid_until`, or the instant of the reader's question. Which? And is the last instant of `valid_until` inside the window (the model: yes)?
2. "already held": a second row is read by the order in which one node admitted rows. Two nodes that admit the same two rows in the other order keep the other
   one, so they differ on which holder has drilled. Is that accepted, or does a rule that does not read arrival order (for example the lower row id is the first)
   wait for the Constitution?
3. A second row by another key: the model reads it as a second row (the text names no signer). Then one holder who copies another's `invocation_id` or
   `nonce` makes that other's later drill, or their own, count for nothing. Does a holder's drill count for them when it only copies another's id?
4. Is a second row's `valid_until` a window for a third? The model says no ("changes nothing").
5. A holder with two keys after a rotation or a recovery: whose drill counts? The model counts a drill by any key a bundle in force seats for the holder, and none by
   a key the holder has left everywhere. Does a drill under the old key, signed before the rotation, count?
6. A drill signed before the bundle in force, or before the genesis bundle: the kernel reads no `asserted_at`, so it counts. Should a drill signed
   before the genesis bundle's publication count as "within 7 days of" it?
7. At a fork (several bundles in force) a holder of any one of them owes a drill and a drill under any seated key counts, as for the halt (Q6). Is a drill owed once
   for a holder who is in force at two sibling bundles?
8. Does a drill by a holder whose bundle seats them only after the 7 days (a holder added later) owe a first drill, and by when? The kernel lists them as having
   none until they drill.
9. Is a notify's `payload_digest` or a drill's missing `payload_digest` read at all by "a second row"? The model reads neither.
