# What a row waits for: the five namings, and "is this row kept" (CC 2.7.3)

Asked by a store (CIRISKernel#247). Two answers, each by one function: whether a name is a parent of the row that names it, and whether a row is kept over the rows a host has stored.

## The text

CC 2.7.3, as it stands word for word at `v1.0-rc24` (the text the tables are pinned to), `v1.0-rc25` and `v1.0-rc26`:

> Admission stops, and ends at one kept set, in every arrival order. A row waits for what it names. Five namings make no row wait. `refs.prev` and `refs.further_prev` on a content row, and `refs.trusted_through` on a row that ends a seat, a key revocation or a `keeps` row, are named for the fold ([CC 3.1.3.2](part_3_the_namespace.md#3.1.3.2)). So is `refs.also.cites` on a held row ([CC 3.3.6.4](part_3_the_namespace.md#3.3.6.4)). The fourth is `refs.head` on an `identity:occurrence` placed wider than a family or a room, whose reader is not owed the roster. The fifth is `refs.answers` on a content row, which names the message a reply or a reaction answers ([CC 3.3.11](part_3_the_namespace.md#3.3.11)). A row named only under one of these five is not in the past of the row that names it, whether the reader holds it or not. One that the same row also names as a target or as any other head is. So is one that a row which is no content row also names as a predecessor.

`v1.0-rc26` adds, after that:

> A row that goes whole when it is withdrawn ([CC 2.7.10](#2.7.10)) carries nothing into another row's past. What it names is not there through it, whether or not the reader holds it. A row that names it waits until the reader holds it, its withdrawal or its tombstone. Where an end names it in `refs.trusted_through` it holds good itself alone, and a producer names beside it the rows behind it that it holds good.

## The rule

A row names other rows, each under one or more roles of its `refs`: `head`, `further_heads`, `prev`, `further_prev`, `target`, `answers`, `trusted_through`, and each role of `also` (`cites` among them). A host states, for a name, the roles it is named under, and for the row, which of four kinds it is for this rule. The kernel guesses neither from a family name.

**A name is no parent only where every role it is named under is one of the five for that kind of row.** Every other name is a parent.

| the naming | the sentence | the row it is on | role | before 0.22.3 (`window::is_parent_of`) | the text |
|---|---|---|---|---|---|
| 1 | "`refs.prev` and `refs.further_prev` on a content row" | a content row | `prev`, `further_prev` | a parent | no parent |
| 2 | "`refs.trusted_through` on a row that ends a seat, a key revocation or a `keeps` row" | a removal or a resignation of any seat, a key revocation, a `membership:keeps` row | `trusted_through` | no parent only on an end of a list (policy `self_roster_evict`, a key's own revocation, an unseat of scope `self` or `key`) | no parent |
| 3 | "So is `refs.also.cites` on a held row" | the held row of a window | `also.cites` | no parent | no parent |
| 4 | "`refs.head` on an `identity:occurrence` placed wider than a family or a room" | that occurrence | `head` | a parent | no parent |
| 5 | "`refs.answers` on a content row, which names the message a reply or a reaction answers" | a content row | `answers` | a parent | no parent |

What makes a name a parent again, by the text:

- "One that the same row also names as a target or as any other head is." A name under `target`, `further_heads`, or any role that is not one of the five for the row's kind is a parent, whatever else it is named under.
- "So is one that a row which is no content row also names as a predecessor." `prev` and `further_prev` are parents on any row that is no content row. `answers` likewise is a parent on a row that is no content row, `trusted_through` on a row that is no end, `cites` on a row that is no held row, `head` on any other row.
- A landing's every name is a parent (CC 3.3.6.4): it is none of the four kinds.

A name that is no parent is not waited for and is not in the past of the row that names it, "whether the reader holds it or not". It is "named for the fold": a rule that reads it reads it by its name once it is held, and never through the past.

## The finding

The crate's function was narrower than the text it is pinned to from the day it was written (0.7.4): it knew naming 3, and naming 2 only on an end of a list. The smallest case: a removal from a room's member seat that names row `zz` only under `trusted_through`, with `zz` not held. By the text the removal is kept without `zz`. Before 0.22.3 it waited until `zz` arrived (`check_named_rows.py`, "a row of a room with `trusted_through`"). A `membership:keeps` row that names a tip not held is the same.

## What a host states

`window::is_parent_of` reads all five from the row. Three of them need facts a row type did not state before; each has a default that gives the earlier answer, so a host that states nothing waits for the same rows as before, less naming 2 on the ends it already states:

| fact (`window::WindowRow`) | default | stated from |
|---|---|---|
| `content_prev()` | empty: `prev` names are parents | on a content row, the ids under `refs.prev` and `refs.further_prev` |
| `replies_to()` | none: the name is a parent | on a content row, the id under `refs.answers` (the message a reply or a reaction answers) |
| `wide_occurrence_head()` | none: the head is a parent | on an `identity:occurrence` placed wider than a family or a room, the id under `refs.head` |
| `ends_or_keeps()` | false | true on a row that ends a seat and on a `keeps` row, where the row type states neither a `SeatKind::Unseat`, a resignation nor a key revocation for it |

A host says a content row by stating `content_prev` or `replies_to`; it states them on no other row.

## What reads differently on rows already stored

- **A host that states nothing new.** A removal from a room's seat (an unseat of a scope other than `self` or `key`), a resignation, and a revocation of a key by its owner, each naming a row only under `refs.trusted_through` that the host does not hold, waited before and are kept now. Where the host holds that row, it is no longer in the removal's past; what the removal holds good is read by its name.
- **A host that states the new facts.** A reply or a reaction no longer waits for the message it answers, a revised file for its earlier version, a wide occurrence for its head, a `keeps` row for its tips; and none of these is in the row's past.
- **No row that was kept starts to wait**, with one exception the text decides: an end that names one row both under `refs.trusted_through` and under `refs.also.cites`. `cites` on a row that is no held row is a parent, so the row is waited for. Before, the crate read it as a reference.

## Rules that read a named row through the past

"A row named only under one of these five is not in the past of the row that names it, whether the reader holds it or not." Each rule that reads a content row's predecessor or the message it answers was looked up in the model and the crate:

| rule | how it reads the row | once the name is no parent |
|---|---|---|
| the content fold of a room, what the tips hold good (`content::answers`: `held_good`; CC 3.1.3.2) | by name: it follows `ContentRow::prev` over the rows held, and drops a predecessor not held | the same answer |
| the head of a file's revisions (`content::revision_head`, `revision.py`) | by name: the rows that name each other under `prev`; a `prev` not held makes the ANSWER wait, which is the rule's own wait and no wait of the row | the same answer |
| a withdrawal's standing and reach (`withdraws`) | the target and the heads, which are parents; no predecessor and no answered message | the same answer |
| what an end of a key reaches (`seat.end_reaches_in`, the crate's `seat::end_reaches`; CC 2.4.1.1: "a row it names in `trusted_through` with that row's past") | through the past of each row the end holds good | it reads less: an earlier version of a trusted content row is reached only where the end names it too. The text decides it ("a producer names beside it the rows behind it that it holds good", rc26), so the rule is not changed; `check_held_answer.py` part 5 pins the four cases |
| a reply or a reaction | no rule of the crate or the model reads the message a content row answers | nothing to change |

## Is this row kept

`held::kept_of(row, lookup, bound)` (model `held_answer.kept_of`): over the rows a host has stored (`lookup` gives a stored row by id), walking parents only (`ciris_kernel::parents`):

- `Kept`: every parent is stored, and theirs, all the way back;
- `Waits(id)`: the least id, at any depth, that is named as a parent and is not stored;
- `Bound`: more than `bound` rows would be read: the host waits.

It is `held::Held::holds` for a store that keeps no bit of its own: over the same rows both give the same answer (`check_held_answer.py`, every arrival order). Cost: one lookup for each row in the row's past, once each. A store does better to keep one bit a row from `Admitted.kept`.

## Cases (`check_held_answer.py`)

Each of the five namings alone (no parent), each with a second role that makes it a parent again, the same role on a row of another kind (a parent), a row that is no content row naming a predecessor (a parent), the bound, a ring of names, what an end reaches through a tip's past, and two scenes of a store: a file row F that names a held row C where C names a row M not stored (F waits on M); a revised file whose earlier version (`prev`) is not stored (it does not wait).
