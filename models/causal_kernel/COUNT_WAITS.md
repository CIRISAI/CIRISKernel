# The held answers a report's undefended reading waits for (CIRISKernel#250)

Model `count_waits.py`, check `check_count_waits.py`; the crate's twin is `count_waits::waits_for` and `count_waits::outcome`. The Constitution's session answered the question of
#250 on 2027-01-02 (CIRISConstitution#338): the sentences are in its text for rc27 (commit a1cc4f8c, CC 4.5.13), quoted below word for word as the coordinator checked them.

## The scene

C reports an item. A moderator's withhold or approve-to-keep, or a member's ballot, answers the report and names, behind its own head, a row the reader does not hold: it is
held and does not conclude. A week later the report reads `removed`, a state a host acts on for good. Persist's four answers are A's withhold, A's approve-to-keep, B's ballot
under the device's own name and B's ballot under B's name, each with the signer's device on its person's list and with it removed beside the answer.

## What the text says (CC 4.5.13, rc27)

- "An answer that waits for a row its reader does not hold is no counted vote and no decision (CC 2.7.3). A report is not undefended while the reader holds such an answer that
  its signer has not withdrawn. A ballot holds it off where the reader's held rows make its key a key of a person seated at the head the report names. A decision holds it off
  where they make its key a key of a holder of `moderate` there, or of that holder's deputy. Where no vote was counted and such an answer is held, the report has no outcome: no
  tombstone is written and no gate is set. The answer is counted once it concludes, as an answer concurrent with a landing is. A row by any other key makes no wait, since it
  never defaults to a voice (CC 2.6.1.7)."
- "The count goes on over the rows that concluded, and it never reads the report as undefended while such an answer is held."
- "An answer that names the report, by a key that the rows the reader holds make a key of a person seated at the head the report names. For a decision that is a holder of
  `moderate` there, or its deputy."
- "Until the answer concludes, or its signer withdraws it. No window ends the wait." "A moderator's own act ends it at once, and so do the votes of two members."
- "Where no vote was counted and no decision answers the report, the report is undefended and the tombstone below is written" (rc26). "A held answer is no silence."

## The function

`count_waits.waits_for(S, waiting, report)`: the held answers the report's undefended reading waits for, ascending. A held row that did not conclude is waited for where:

1. it is an answer of the report: it names the report, and is a ballot (a member's vote) or a decision (a moderator's withhold or approve-to-keep, or a deputy's decision that
   states the edge it acts under);
2. its signer's key is, by the rows the reader holds (their live keys: `person_keys`), a key of a person seated at the head the report names (a ballot), or of a holder of
   `moderate` there, or of that holder's deputy (a decision; a deputy is the delegate of an accepted edge whose top delegator holds `moderate`);
3. its signer has not withdrawn it (a held withdrawal by the signer or by another live key of the same person).

A row by any other key (a stranger: no held row links it to such a person) makes no wait. The function is asked by the undefended reading alone (point 1: the count goes on over
the rows that concluded). `count_waits.outcome` reads the state `report_result` gives and, where it is `removed` (no vote was counted and no decision answers) and a held
answer is waited for, answers `no_outcome`: no tombstone, no gate. A state that is read from a vote that concluded (keep, gate) or from a decision that concluded (held) is
unchanged. The answer is counted once it concludes: a row that arrives (so the wait ends) is read as any concluded answer is, as an answer concurrent with a landing is; the
recount is the reading of the rows, which holds no earlier answer.

## The ends of the wait

It ends when the answer concludes (it is then counted), or its signer withdraws it (the report is undefended again). A moderator's own act ends it at once (a concluded
decision answers the report), and so do the votes of two members (a count that carried keeps or gates). **No window ends the wait.** The cost the text states: a seated member
can keep an undefended item from removal by an answer that never concludes.

## Not taken (the candidates this page weighed, each excluded by a sentence)

| candidate | why it is not taken |
|---|---|
| the count's own window closing ends the wait | "No window ends the wait." |
| the wait never ends | "Until the answer concludes, or its signer withdraws it." |
| the signer's person read over the held, concluded part of the row's own past (its head is not held) | "by a key that the rows the reader holds make a key of a person": all the held rows, not the row's own past |
| a key that was ever listed, though since removed | the same sentence: a removed key is not, by the held rows, a key of the person |
| a stranger's row makes the count wait | "A row by any other key makes no wait" |
| a held answer is no vote, so the report stays undefended (the host's rule today) | "it never reads the report as undefended while such an answer is held" |
| a gate is set for want of an outcome | "no tombstone is written and no gate is set" |
| another key's withdrawal ends it | "that its signer has not withdrawn" |

## The cases (`check_count_waits.py`, each in both arrival orders)

State read today (a host that does not wait reads `removed`) and with the function; `waits` the held answers waited for. The four of Persist: A's withhold, A's approve-to-keep
and B's ballot under the device's own name wait with the device on the list and make no wait with it removed (the held rows make it no key); B's ballot under B's name waits
either way. Also: a stranger's held row (no wait); a member's held decision that is no holder of `moderate` (no wait); a row that names no report (no wait); the answer
withdrawn by its signer (the wait ends: undefended again, `removed`); a withdrawal by another key (waits); the named row arriving (counted: held); one counted vote beside a
held answer (gated, kept: from the vote); a moderator's concluded withhold beside a held answer (held); a deputy's held decision (waits), and a deputy whose edge it never
accepted (no wait).

