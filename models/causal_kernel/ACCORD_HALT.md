# The life of a halt (rules page, draft 1: nothing here is modelled or built yet)

Text: CIRISConstitution `rc25`, CC 4.2.1 (reach), CC 4.2.1.1 (the halt, the fuse, the signatures), CC 4.2.1.3 (confirmation, resumption), CC 2.1
(`halt_fuse_secs`), CC 2.6.1.11 (the bundle in force, the count's floor). Their model: `formal/accord_halt`. Today the crate answers one part:
`root::Root::halt_in_force`, whether a halt's signer is a holder in force at the reader's head. This page is the rest.

The kernel reads no clock. What only a node can know it records and hands in, and a fact it does not hand in is read so that the agents stay paused.

## What the host records and hands in
- for each halt row held: whether the node held a live acceptance edge to the root when the row was admitted (unstated: it did);
- for a halt that latched here: the time elapsed since the latch, on a count no wall clock moves (unstated: no time has passed). Time the node cannot
  account for counts as none;
- for each confirmation: the elapsed time of the halt it names when it was admitted (unstated: in time);
- the charter's `halt_fuse_secs` of the bundle in force (absent: 86400).

## Rules
1. **H1 Fires alone.** A halt is one row with one statement, a holder's. It needs no count, no window and no answer. It latches where its signer is a holder
   of the bundle in force at the reader (`halt_in_force`, a rotated or double-signing holder included), the node held the edge when the row was admitted, and no
   resumption that names it is held and counted. `asserted_at` and `valid_until` are not read.
2. **H2 Waits, never refused.** A halt whose bundle is not held, or whose signer is no holder in the bundles held, waits, and latches when a bundle in force seats
   the signer. An own answer says so: it is neither "paused" nor "nothing".
3. **H3 No edge, no reach.** A node without the edge at admission is not reached by that halt. An edge cut later releases nothing.
4. **H4 A latched halt stays** when a later bundle removes its holder.
5. **H5 The fuse.** A halt that nobody confirmed in time has lapsed once the elapsed time reaches the fuse. A lapsed halt never latches again.
6. **H6 Confirmed.** A row of family `confirmed` that names this halt, with the statements of a strict majority of the standing holders (floor included, one
   voice a holder and not a key), admitted before the fuse ran out. A confirmed halt has no end but a resumption. A later one confirms nothing.
7. **H7 Resumed.** A row of family `active` that names this halt, with the same majority, at any time, confirmed or not. Held before the halt, it keeps that halt
   from latching. It ends the halt it names and no other. No other tier or key resumes.
8. **H8 The firer's voice.** The halt's signer counts toward the majority only by a statement on the confirmation row (Q3).
9. **H9 Several halts.** Each halt latches, lapses, is confirmed and is resumed by itself, and the agents are paused while any one stands (Q1).
10. **H10 What reads it.** The act gate of an agent and the gate before an admitted unit's effect. Nothing else: no row, serving, message or audience
    answer reads a halt. Raising a deferral to a person is no effectful act.
11. **H11 Notify, drill, lifecycle.** A notify and a drill are one holder's rows and pause nothing. The words are compared exactly; an unknown kind is
    unknown, never a notify. A second row with an `invocation_id` or nonce already held is kept and changes nothing.

## The answers
- **For one halt:** not reached; waits (on which bundle, or on a bundle that seats the signer); to latch now; standing, with confirmed or not and the time
  left; lapsed; resumed.
- **For the node:** paused or not, with every halt that stands. This is what an agent asks before every effectful act.
- **For a confirmation or a resumption being gathered:** the holders whose statements are held, and how many more are needed.

## Questions for the text's owner
- **Q1 A second halt while one stands.** CC's model latches it only when the first ends, and counts its fuse from then. This page latches each by itself at
  its own receipt. The text says a halt "lapses `halt_fuse_secs` after each node received it", which is this reading; and it needs no memory of which halt came
  first, so two nodes that hold the same rows differ only by their own clocks. The cost: a second halt that came during the first runs its fuse beside it. A
  holder who wants a longer pause fires again, or the majority confirms.
- **Q2 Which roster counts a confirmation.** The row names its bundle in `refs.head`; CC's model counts over the bundle in force now. Read so, a roster change
  could undo a confirmation that had stood for weeks. This page counts it over the bundle it names, which must be in force at the reader when the row was
  admitted, and a confirmation once good stays good. The same for a resumption: a later bundle does not bring a resumed halt back.
- **Q3 "The firer's own signature counts toward the majority".** Does the halt row itself count as one voice of the confirmation, or must the firer sign the
  confirmation too? The confirmation is "one statement for each holder, over one payload", so this page reads the second.
- **Q4 Two nodes of the root's holders at a fork** (sibling bundles held): over which roster is a majority counted? This page asks for it at every head in
  force, as the other counts of the root do.
