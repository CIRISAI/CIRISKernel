# The held rows a count still waits for (CIRISKernel#250)

Model `count_waits.py`, check `check_count_waits.py`. Model and page only: the crate has no twin until the Constitution has answered (CIRISConstitution#338).
Text: CC 2.7.3 and CC 2.6.1.7, as Persist's issue quotes them and as they were checked at `v1.0-rc26`.

## The scene

C reports an item. A moderator's withhold or approve-to-keep, or a member's ballot, answers the report and names, behind its own head, a row the reader does not hold:
it is held and does not conclude. A week later the report reads `removed`, a state a host acts on for good. Today the kernel answers only for rows that concluded, so a
host decides by its own rule whether to wait. The scene is `check_count_waits.py`: four rows (A's withhold, A's approve-to-keep, B's ballot under the device's own name,
B's ballot under B's name), each with the signer's device on its person's list and with it removed beside the row.

## What the text says

- "A row waits for what it names." (CC 2.7.3)
- "A gap behind the target is no gap of the act: a withdrawal, a flag or a takedown of content concludes though a row that content names is not held. A gap behind the
  act's own head is one." (CC 2.7.3)
- "A row is never refused for what another row says: a check that reads another row concludes nothing, is not counted, is contested, or is kept and not served" (CC 2.7.3)
- "A waiting statement has no authority, and a count or a door that needs it waits." (CC 2.6.1.7)

## The function

`count_waits.waits_for(S, waiting, targets, room, head, reading, end, closed)`: the held rows, not kept, that the count still waits for. A held row is waited for where:

1. **(a)** it names the report, the item or the act as its target (so it would be an answer in this count);
2. **(b)** it does not conclude only because a row behind its own head is not held (every row it lacks is of its head: the sentence "A gap behind the act's own head is one");
3. **(c)** its signer would be a voice of the count (below); and
4. the wait has not ended (below).

While a count waits, the state the report reads is never `removed`: it is `gated` (`report_while_waiting`; REPORTS.md R7: where the host cannot say, the item is gated and never
removed). Without the function the model answers `removed` for every case of the scene, as a host that does not wait does today.

## (c) Whose voice: the candidate readings

| reading | a signer is a voice where |
|---|---|
| `past` | the signer's person, read over the held, concluded part of the row's OWN past (the rows it names and theirs that are held), is a member of the base. The row's head is not held, so a device listed only behind the head reads as a stranger unless the row names the row that seats it. |
| `ever` | the signer was at some held, concluded row a key of a member of the base (`person_keys_ever`). A device since removed still was one. |
| `none` | never: a row that is not kept is no voice and the count never waits (what a host does by a rule of its own) |

A key no held list has ever named (a stranger) is no voice under either reading: the count does not wait for it.

## The end of the wait: the candidates

| end | the wait ends |
|---|---|
| `gone` | a lacked row has a held withdrawal or tombstone: CC 2.7.3 "A row that names it waits until the reader holds it, its withdrawal or its tombstone". The row then no longer waits. |
| `window` | the count's own window has closed: the count goes on (the state of the scene: `removed`) |
| `never` | nothing ends it |

## The table of cases (`check_count_waits.py` prints it)

Under each reading, with the state the report reads today (`removed`, for a host that does not wait) and with the new function (`gated` wherever a row is waited for):

| case | `past` | `ever` | today |
|---|---|---|---|
| A's withhold (A's device), device on the list, row naming none | go | wait | removed |
| A's withhold (A's device), device on the list, row naming the row that seats it | wait | wait | removed |
| A's withhold, device removed beside it, naming none / naming the seat | go / wait | wait / wait | removed |
| A's approve-to-keep: the same four rows as A's withhold | go, wait, go, wait | wait x4 | removed |
| B's ballot under the device's own name: device listed or removed, naming none / naming the seat | go / wait | wait / wait | removed |
| B's ballot under B's name (the person's own key), device listed or removed | wait | wait | removed |
| a stranger's held row | go | go | removed |
| the named row arrives | go (nothing waits) | go | shown by its count |
| the named row withdrawn | go (the wait ends) | go | removed |

## Which reading the sentences carry, and which they do not decide

- **Carried.** (a) and (b): the second quoted sentence of CC 2.7.3 says where a gap makes a row wait (behind the act's own head) and where it does not (behind the target).
  "A waiting statement has no authority, and a count or a door that needs it waits" carries that a count which needs the row waits, and that the row itself has no
  authority meanwhile (it is not counted). The end `gone` is carried for a row that names a lacked row: it waits until the reader holds that row, its withdrawal or its tombstone.
- **Not decided.** Which signer is a voice (`past` against `ever`): the text does not say how a row whose head is not held is read for its signer; it gives no person before the
  head is held. Whether a count ever goes on while the row is held (the `window` end), and for how long: the text gives no bound. Whether the withdrawal that ends a wait
  must be the withdrawal of the lacked row's own author (the model takes any held withdrawal or tombstone naming it, since the author is not known for a row not held).

## Questions left for the Constitution (CIRISConstitution#338)

1. For a row that is held and does not conclude because a row behind its own head is not held, whose voice is it: the signer's person read from the rows the row itself names
   (`past`), or any key that was ever on a member's list at a row the reader holds (`ever`)? And is a key no held list names a voice?
2. May a count go on without such a row, and when: never; when the count's own window closes (and then may it reach a state that cannot be undone); or when what the row
   names is withdrawn or tombstoned?
3. Is the withdrawal or tombstone that ends a wait any held one naming the lacked row, or the author's own?
