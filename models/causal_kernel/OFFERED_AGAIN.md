# A dropped row offered again

The rules page for `erasure::offered_again` (model `offered_again.py`, check `check_offered_again.py`, fixture
`offered_again.json`). Lines E03, E15 of `EDGE_PATH.md`, group G6. Text read at `origin/rc26`.

## The question

A node is offered a row. It holds a record that the row, or its bytes, were dropped: a withdrawal that stands, or a
tombstone. Does it keep the row, keep it without its bytes, or not keep it?

One function answers it, and every door asks it: the door of a row a peer offers, of a row a producer writes, of a
row a replay brings. The host does not read the records itself.

## What the text rules

1. **A row that goes whole is dropped, and stays dropped (CC 3.1.3.4, "Erasing a small file").** "A file row that
   carries `bytes` is erased by dropping the whole row ... The withdrawal or the purge's tombstone stays as the record.
   A node that holds that record does not keep the dropped row if it is offered again, a deletion duty and not a
   verdict on the row (CC 2.7.3)." So: a record drops the row whole: an admitted withdrawal whose family descent is `row`
   (CC 2.7.10: "where the whole row drops, its withdrawal or its tombstone stands in its place"), or a standing tombstone
   of a purge that reaches the statement. The answer is **drop**. It says nothing against the row or its signer. It holds
   for every row that goes whole (a row of any family whose `descends_on_withdrawal` cell says the row goes), not for
   files only: derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it (#328).
   It is a duty and no verdict: the row is not refused as wrong, and its withdrawal or tombstone stands in its place.
   Two holders with the same rows hold the same, in whatever order the rows came, so a holder of the withdrawal or the
   tombstone does not keep the row whether it came before or after. A holder that has the tombstone and not yet the
   reversal still does not keep it.
2. **A tombstone cuts the bytes (CC 4.5.3, `purge_tombstoned`).** "While a tombstone stands, a node never serves the
   record's bytes, reason `purge_tombstoned` ... This is a deletion duty, not a verdict on the row, and a reversal lifts
   it." A duty-holder's takedown reaches the bytes plane only: "the row's statement is still served, with no disclosure
   set", and a notice "cuts every bytes-plane object the row commits to: its blob, its in-row bytes". So a row with
   bytes, offered again under such a tombstone, is kept **without its bytes**.
3. **A withdrawal of a row whose family descends `bytes_and_words` cuts the bytes too** (CC 6.1.5 N5, the family's
   `descends_on_withdrawal` cell), for every holder but the signer. A cell `nothing` cuts nothing.
4. **The signer's own copy** keeps everything a withdrawal would drop (`withdraws::keeps_copy`). A tombstone is no
   withdrawal: it reaches the signer's node too.
5. **A reversal lifts the tombstone (CC 4.5.3, "Withhold windows and reversal").** "The reversal voids the notice and
   lifts the tombstone, so the rows regain their standing." A row offered again after the reversal is kept whole. Bytes
   destroyed stay destroyed; the publisher offers them again.
6. **Order does not matter.** The answer is a function of the records the node holds, not of the order they arrived in
   (CC 2.7.3: "the same in every arrival order"). The reversal lifts the notice it names whether it arrived before or
   after the notice.

## What the text does not rule

CC 5.2 lets a node evict a stranger's row and never takes that as a refusal; that is a node's own choice and is no
record, so it is no input here.

A purge's reversal has no kernel answer today (a takedown's has: `withdraws::taken_down` drops a lifted notice). The
host states a purge as standing only while it is not reversed. Legal hold (CC 2.7.10) is not modelled: it freezes what
the node holds and does not change what is offered.

## The answer

`("keep",)`, `("keep_without_bytes",)` or `("drop",)`. The order is: drop, then without bytes, then keep. The first argument of `offered_again` (the row is a file row that carries bytes)
is no longer read.

| the row | the standing records | the signer's own node | answer |
|---|---|---|---|
| any row that goes whole (a file row that carries bytes, or a row of any other family) | a withdrawal of descent `row`, or a purge tombstone that reaches the statement | a withdrawal: keep | drop |
| any row with bytes (a file row that carries bytes too, where no whole-row record stands) | a takedown tombstone; a withdrawal of descent `bytes_and_words` | a withdrawal: keep | keep without bytes |
| any row | none of the above, or every one lifted | | keep |

## Checks

`check_offered_again.py`: the named cases, every history of up to four events (the row, a withdrawal, a takedown, a
purge, a reversal of the takedown or the purge, in every order) whose answer must not depend on the order of the
records (for a file row, the signer's own node and a row that is no file row), and the planted breaks, each of which must change a named case or a history.
