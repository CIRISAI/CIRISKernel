# The life of a halt (rules page, draft 2: modelled, nothing built in the crate yet)

Text: CIRISConstitution `rc25`, CC 4.2.1 (reach), CC 4.2.1.1 (the halt, the fuse, the signatures), CC 4.2.1.3 (confirmation, resumption), CC 2.1
(`halt_fuse_secs`), CC 2.6.1.11 (the bundle in force, the count's floor). Their model: `formal/accord_halt`. Today the crate answers one part:
`root::Root::halt_in_force`, whether a halt's signer is a holder in force at the reader's head. This page is the rest.
Model: `accord_halt.py`, checked by `check_accord_halt.py` (29 cases, 20,198 orders in which a node may admit the rows, 13 planted breaks).

The kernel reads no clock. What only a node can know it records and hands in, and a fact it does not hand in is read so that the agents stay paused.

## What the host records and hands in
- for each halt row held: whether the node held a live acceptance edge to the root when the row was admitted (unstated: it did);
- for a halt that latched here: that it latched, the fuse in force then (Q7), and the time elapsed since the latch, on a count no wall clock moves (unstated: no time has passed). Time the node cannot
  account for counts as none;
- for each confirmation and resumption that the kernel once called counted: that it did, and the elapsed time of the halt it names then (unstated: in time);
- the charter's `halt_fuse_secs` of the bundle in force (absent: 86400).

## Rules
1. **H1 Fires alone.** A halt is one row with one statement, a holder's. It needs no count, no window and no answer. It latches where its signer is a holder
   of a bundle in force at the reader (of any of them, where a fork holds several: Q6), a rotated or double-signing holder included, the node held the edge when the row was admitted, and no
   resumption that names it is held and counted. `asserted_at` and `valid_until` are not read.
2. **H2 Waits, never refused.** A halt whose bundle is not held, or whose signer is no holder in the bundles held, waits, and latches when a bundle in force seats
   the signer. An own answer says so: it is neither "paused" nor "nothing".
3. **H3 No edge, no reach.** A node without the edge at admission is not reached by that halt, also where it takes the edge later. An edge cut later releases nothing.
4. **H4 A latched halt stays** when a later bundle removes its holder.
5. **H5 The fuse.** A halt that nobody confirmed in time has lapsed once the elapsed time reaches the fuse. A lapsed halt never latches again.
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
    unknown, never a notify. A second row with an `invocation_id` or nonce already held is kept and changes nothing.

## The answers
- **For one halt:** not reached; waits (on which bundle, or on a bundle that seats the signer); to latch now; standing, with confirmed or not and the time
  left; lapsed; resumed.
- **For the node:** paused or not, with every halt that stands. This is what an agent asks before every effectful act.
- **For a confirmation or a resumption being gathered:** the holders whose statements are held, and how many more are needed.

## Settled with the text's owner (2026-12-27)
Q1 each halt latches by itself (H9). Q2 the roster is the one the row names, and counted stays counted (H6, H7). Q3 the halt row is no voice (H8). Q4 a majority at
every head in force. Q5 a resumption held before its halt keeps it from latching, whatever `valid_until` says (H1).

## Open
- **Q6 Who fires at a fork.** Where two sibling bundles are in force at a reader, the crate's `halt_in_force` asks that the signer is a holder in their FOLD, so a holder
  only one of them seats, or one of them removed, stops nothing there. This page and the model let a holder of ANY bundle in force fire: a missed halt is
  the one unrecoverable failure, and a wrong one costs a fuse.
- **Q7 Which fuse.** `halt_fuse_secs` is the charter's of the bundle in force. This page takes the one in force when the halt latched. Read at the time of
  asking, a later bundle with a longer fuse would stop agents again whose halt had lapsed, and one with a shorter fuse would end a halt early.
