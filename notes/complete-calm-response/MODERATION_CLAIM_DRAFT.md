# Moderation in a replicated set of signed rows: the claim, its sources and its limits

Draft of 2 January 2027 for the research lead. None of the text drafted below has been put into the paper
or into any page of the kernel. The Lean file it cites is on branch `capped-counter` of CIRISKernel (commit
`43bf739f`), pushed on the lead's word; pull request 243 is open for it, its CI is green, and it is not
merged. Every word is
the lead's to change or drop.

**Corrected since the first copy of 2 January.** Limit 5 of section 3 said "The moderator election is not
built in the kernel". That is the paper's sentence (CIRIS_Web4.md section 14), true at the paper's pin,
`kernel-v0.11.2`, and not true now: the kernel has had the election and the lock since 0.13.0. The first copy
repeated the paper without checking the kernel. Limit 5 is rewritten, row 12 is added to the table of section
2, and item (e) is added to section 4.

## 1. What was asked, and what the search found

The instruction: moderation in a CRDT is claimed as an open problem, the kernel claims to do it, so the paper
must make that claim.

**The sentence itself was not found.** No source was found that says, in those words, that moderation in a
CRDT is an open problem. Searched on 2 January 2027:

| Where | How | Result |
|---|---|---|
| Hellerstein, "Complete CALM", arXiv 2602.09435, versions 1 to 6 | text of each PDF, the string `moderat` | 0 occurrences in every version. Version 6 has one "open problem" sentence, on Kaki et al.'s isolation levels. |
| The three repositories (kernel, Constitution, Study) | `open problem`, `unsolved`, `remains open` on a line with moderation, CRDT, access control or a named system | 0 lines |
| The web | five searches for moderation or revocation with CRDT or local-first and "open problem" | no page with the sentence; the sources below |
| Martin Kleppmann's pages (PaPoC 2025 keynote, SRDS 2026 keynote, the 2021 post on decentralised content moderation) and the slides on Speaker Deck | fetch | **not read**: the hosts are not reachable from this session |

A search is not proof of absence. If the lead has the source in mind, it should be named in the text. Until
then the text below cites only what was read.

**What was found instead** is four statements, each read at its source, of what removal in replicated data
cannot yet do. Together they are the gap the kernel's claim fits. The first is by the author of Complete CALM.

1. **Presence cannot be final.** Power, Koutris and Hellerstein, "The Free Termination Property of Queries
   Over Time", ICDT 2025, arXiv 2502.00222 version 1. Read: sections 1 to 7 and the two-phase set paragraph of
   Appendix B.
   - On the two-phase set, the plain CRDT with removal: "we can never positively partially free terminate as
     any element in the {INSERTS} set could always be added to the DELETES set by some future update."
   - Hellerstein, "Complete CALM", version 6, Section 6.2, on the same set: "An answer that exposes an item
     as present blocks its deletion before it arrives, the third pattern above. The two-phase set does not
     enforce the block: it accepts the deletion, and the answer is contradicted."
   - Section 6 of the same: "A system either enforces such an output with a commitment or leaves it
     unenforced, risking observable inconsistency."
2. **Two admins who remove each other need an arbiter.** Kegan Dougal, "ERA: Epoch-Resolved Arbitration for
   Duelling Admins in Group Management CRDTs", PaPoC '26, arXiv 2601.22963 version 2 (8 April 2026). Read in
   full.
   - "Demotion (or revocation) is problematic in these systems because it is a non-monotonic operation [17]."
   - "A Byzantine admin can exploit concurrency to influence the duel, whereby we argue that an external
     arbiter is required to order concurrent events."
   - "The Duelling Admins problem is a manifestation of the lack of finality in CRDT state."
   - "ERA resolves the Duelling Admins problem by providing a central point of coordination via a finality
     arbiter."
   - On deciding by a count: "Consensus is vulnerable to Sybil attacks [12], because existing Admins can
     backdate sockpuppet Admin accounts to gain a majority, breaking safety property P3."
   - On late against back-dated: "the resulting DAGs are structurally identical. No peer can distinguish
     these cases from the DAG alone."
3. **No tie-break, and an anchor for back-dating.** Keyhive (Ink & Switch), `design/convergent_capabilities.md`
   and `design/threat_model.md`, branch `main` of github.com/inkandswitch/keyhive as fetched on 2 January
   2027. Read: those two files.
   - "Peers who revoke each other are resolved by rotating the role, not by a tiebreak." Listed under
     Limitations as "Mutual destruction": "Peers holding `Admin` over the same node can revoke each other,
     and both revocations stand. Recovery is rotating the role."
   - "Keyhive cannot distinguish a genuinely old operation that arrives late from a back-dated one.
     Applications that need this must add a timestamping or anchoring service."
4. **Left out of what has been verified.** Florian Jacob, Johanna Stuber and Hannes Hartenstein, "Towards
   System-Oriented Formal Verification of Local-First Access Control", arXiv 2604.23560 version 1 (26 April
   2026). Read: abstract, related work and the result discussion.
   - Their verified algorithms work by "avoiding mutual authorization revocations among equally-privileged
     entities", and whether the approach scales to "real-world local-first access control systems like Matrix
     or Keyhive remains future work".
   - On Kleppmann's work (the sentence is put together across a column break in the PDF's text): he
     "focuses on resolving mutual authorization revocations among equally-privileged entities [18], which are
     out of scope for this work."

**Not read, so not cited for any claim:** Matrix's state resolution specification; p2panda-auth; Jacob and
Hartenstein, "To the Best of Knowledge and Belief: On Eventually Consistent Access Control" (CODASPY '25);
Kleppmann's keynotes and posts. The kernel's attack table names "Matrix; Keyline 'bricked'; p2panda-auth
'freezes'" as the sources of its attack 14; those notes are the kernel authors' and were not checked here.

## 2. What the kernel establishes, claim by claim

Status words are the kernel's own. "Proved" is Lean, built here at kernel commit `34f78be` (kernel 0.20.0)
and again with `CappedCounter.lean` added (branch `capped-counter`, commit `43bf739f`). At 09:30 UTC on
2 January `main` was at `b5103524` (kernel 0.22.0); neither 0.21.0 nor 0.22.0 changes a file of `proofs/`,
`kernel/KERNEL.md` or the attack table. "Run" is the
kernel's Python models and the crate's conformance against them, not re-run for this draft. "Conceded" and
"open" are the kernel's. `CappedCounter.lean` is the new file; it is on that branch and not in `main`.

| # | Claim | Status | Where |
|---|---|---|---|
| 1 | The same rows give the same answers in every arrival order | proved | `Causal.door_any_order`, `conclOf_unique` |
| 2 | An act decided by a count is final at its head once n − t + 1 of the n members there have acknowledged it. No arbiter, anchor or order is used | proved | `Settled.say_settled_final`, `countsAt_final`, `ack_blocking_quorum` |
| 3 | That threshold is exact, given that a member which has not acknowledged can still sign | proved | `Settled.final_iff_settled`; again in `CappedCounter.final_iff_settledAt`, `receipts_needed` |
| 4 | In the words of the Free Termination paper: a held act reaches a free termination state with the answer "counts", which that paper says a two-phase set never does | proved | `CappedCounter.freeTerm_counts_iff_settled` (new) |
| 5 | A voice that acknowledged an act and also signed a cut of it has no say, whichever row arrives first | proved | `Settled.ack_never_yes`, `symmetric_say_forced` |
| 6 | When a cut takes two voices or more, one voice alone never meets the count | proved | `CappedCounter.lone_voice_no_cut` (new) |
| 7 | A removed key's row counts only if the removal has it in its past, in every set where the removal is still concluded | proved | `Causal.sign_after_removal_never_counts` |
| 8 | A cut by a voice seated at a later head acts forward; takedown, moderation and the halt act forward too | proved | `Settled.later_head_changes_nothing`, `later_head_changes_nothing_from`, `Rows.later_seat_is_forward` |
| 9 | The receipts that settle an act are also enough against a cut counted at an older head, when every member at that head is a member still | proved | `CappedCounter.countsFrom_final_subset` (new) |
| 10 | Two keys of equal standing that remove each other: neither removal concludes and both stay | run | `check_attacks.py` test 14; KERNEL.md section 6, rule 5 |
| 11 | The moderation readings: a report's state, what one viewer is shown, the members' lift | run | `check_moderation.py`; the crate's `moderation` module |
| 12 | A room with no moderator left locks, and its members elect one by a count (CC 4.5.13, CC 4.5.4) | run | `check_election.py`, `check_election_close.py`, `check_election_now.py`, `check_election_rows.py`; `models/causal_kernel/ELECTION.md`; in the crate since 0.13.0 by its changelog |

Set against the four statements of section 1:

- **Statement 1** is answered, for an act decided by a count. The block is enforced: each receipt takes away
  its signer's say, and at n − t + 1 receipts "counts" is final at the act's head. Rows 2 to 5.
- **Statement 2** is answered in part. No arbiter is used and finality exists (rows 2, 3). The duel itself
  is not resolved: see limit 1 below. The objection to deciding by a count is met only in part: see limit 2.
- **Statement 3.** The kernel has no tie-break either (row 10). It does not tell late from back-dated. For
  rows 2 to 7 it does not need to, since they hold in every larger set of rows.
- **Statement 4.** The kernel's proofs cover the case those authors leave out only as far as row 10, which
  is run and not proved.

## 3. Where the claim stops

Each of these has to be in the text beside the claim.

1. **Two equals on one signature each.** The kernel names no winner. Both stay, the slot is contested, and
   "what settles it is a voice the other cannot remove" (KERNEL.md 6.5). Two duty holders who are the only
   two cannot withdraw each other. This is the duel left unresolved on purpose, and no rule that treats the
   two rows alike could pick one (`Causal.holder_both_or_neither`). The tables must therefore put no slot
   that matters on one signature, and KERNEL.md says nothing yet checks them for it: **open**.
2. **Members who have left.** Under rule 4 read from the head the cut names, a cut counted at an older head
   and signed by members who are no longer members voids an act that is settled at its own head
   (`CappedCounter.Model.settled_yet_voided`, in the definitions of `Settled.lean`). The kernel's answer
   holds only for a reader that has acknowledged the newer head (`Reader.line_voids_old_fork`). For a reader
   with no acknowledgement of its own, a fork by keys that met the count at a past head is **conceded**
   (attacks 4, 18, 19 and 34). Dougal's objection to deciding by a count, that admins can back-date new
   admins to reach a majority, lands here: it needs keys that met a count at some past head.
3. **Withholding.** If t or more of the members withhold their receipts, nothing becomes final. That costs
   liveness and not safety.
4. **Late against back-dated.** The kernel cannot tell them apart. A row that is truly old, by a key since
   removed, and not in the removal's past is not counted, exactly as a back-dated one is not.
5. **Rooms.** What is proved is about acts decided by a count. The moderator election, the lock and the
   moderation readings are run and not proved here (rows 11 and 12), and the text claims nothing for
   moderation of a room as a whole. The paper's section 14 says "The moderator election is not built in the
   kernel". That was so at the paper's pin, `kernel-v0.11.2`. The crate's changelog has "The moderator
   election and the lock, as CC 4.5.13 and CC 4.5.4 state them at `53f85465`" under 0.13.0, and the checks
   of row 12 are in `./check.sh`; they were not re-run for this draft. The same section of the paper lists a
   public room's three unmet bounds. Those were not checked against the kernel as it is now. Windows read
   the node's own clock, and three attacks on windows are conceded (9, 10, 11).
6. **Evidence.** The attack table's classes were written by the authors of the rules. There is no
   independent implementation and no outside attack. The Lean definitions and the crate agree by run, not by
   proof.

## 4. Draft text for the project's paper

"The paper" is read here as `web4/CIRIS_Web4.md` in CIRISConstitution. If another document was meant, the
same passages apply to it. Hellerstein's papers do not speak of moderation. The note to the author
therefore makes the claim in his terms, the two-phase set, and does not use the word.

**(a) Appendix D, Related work: two new items after "CRDTs".**

> - **CALM and free termination** (Hellerstein and Alvaro 2020; Power, Koutris and Hellerstein 2025;
>   Hellerstein 2026). An answer that only grows needs no coordination. An answer a later row can change
>   needs a commitment. Power, Koutris and Hellerstein call a state from which the answer can no longer
>   change a free termination state, and show that a two-phase set, the plain CRDT with removal, "can never
>   positively partially free terminate": an item shown as present can always be deleted later. Hellerstein
>   (2026) names the pattern, an output that blocks an input before it arrives, and notes that the two-phase
>   set "does not enforce the block". The kernel enforces it for an act decided by a count. Each receipt
>   takes away its signer's say, and once n − t + 1 of the n members at the act's head have given one, no
>   later row changes whether the act counts there. No fewer receipts will do (*proved*:
>   `Settled.say_settled_final`, `final_iff_settled`). The arithmetic is quorum intersection and is not new.
> - **Authorisation in replicated data** (Matrix's state resolution; Keyhive; p2panda-auth; Jacob, Stuber and
>   Hartenstein 2026; Dougal 2026) reads who may do what from a hash-linked graph of signed events, with no
>   server deciding. Removal is the hard case there, because a row that arrives late can undo what was
>   authorised, and a late row cannot be told from a back-dated one. Keyhive's design notes send an
>   application that needs the difference to "a timestamping or anchoring service". Dougal argues that "an
>   external arbiter is required to order concurrent events", and calls the case of two admins who remove
>   each other "a manifestation of the lack of finality in CRDT state". The kernel does not tell late from
>   back-dated either. For an act decided by a count it does not have to: the receipts above make it final
>   with no arbiter, anchor or order. A voice that acknowledged and also cut has no say, and a removed key's
>   row counts only if the removal has it in its past (*proved*: `symmetric_say_forced`,
>   `Causal.sign_after_removal_never_counts`). Two keys of equal standing that remove each other are not
>   resolved: both stay. What else this does not do is in section 14.

**(b) Section 12, What is new: one sentence after the list of what is classical.**

> Work on authorisation in replicated data leaves the finality of a removal to a tie-break, a rotation or an
> outside arbiter. Here the receipts of the body that could cut an act give it, at an exact threshold, for an
> act decided by a count.

**(c) Section 14, the kernel's own stated limits: one item, since the claim leans on it and the list does not
have it.**

> - **Two equals, one signature each.** Two keys of equal standing that remove each other stay contested, and
>   neither removal concludes. The tables must put no slot that matters on one signature; nothing yet checks
>   them for it.

**(d) Optional, the kernel README's Lineage.** The sentence on Matrix, Keyhive and p2panda-auth could name
Dougal's ERA beside them. That is not done: it waits on the lead's word on this draft. The two later papers
are named after the sentence on "Keeping CALM" on branch `capped-counter`, with the Lean file.

**(e) Section 14, the item "The moderator election is not built in the kernel": out of date.** The paper is
pinned to `kernel-v0.11.2`; the election came into the kernel in 0.13.0 and `main` is at 0.21.0. The item
has to change when the pin moves. No replacement is drafted here: it needs the kernel's election read
against the text at the edition the paper will then pin, and that was not done. The passages above cite
theorems as they stand at 0.20.0 and 0.21.0, so they too assume the pin moves.

**A decision for the lead.** Passage (a) cites the kernel's own theorems. The reading in the Free
Termination paper's words (row 4 of section 2) is checked only in `CappedCounter.lean`. That file is now in
the kernel's `proofs/` on branch `capped-counter` (commit `43bf739f`), where the gate prints 35 files, 827
theorems reported and 5341 declarations audited. Citing it from the paper waits on that branch being merged.

## 5. What would show the claim false

- A set of rows holding n − t + 1 acknowledgements of an act at its head, and a larger set in which the act
  does not count against the cuts naming that head. In Lean this contradicts `say_settled_final`, so it
  would have to be a difference between the Lean definitions and the crate.
- A change of the members at a head made by fewer voices than its count.
- A pair of rows by one voice, an acknowledgement and a cut, that the crate counts as a cut in one arrival
  order.

None was found in this work. What was tried is in the report that came with this draft.

## Sources

- Power, Koutris and Hellerstein, The Free Termination Property of Queries Over Time, arXiv 2502.00222:
  https://arxiv.org/abs/2502.00222
- Joseph M. Hellerstein, Complete CALM, arXiv 2602.09435: https://arxiv.org/abs/2602.09435
- Kegan Dougal, ERA, arXiv 2601.22963: https://arxiv.org/abs/2601.22963
- Keyhive design notes: https://github.com/inkandswitch/keyhive/tree/main/design
- Jacob, Stuber and Hartenstein, arXiv 2604.23560: https://arxiv.org/abs/2604.23560
- Not read: https://martin.kleppmann.com/2025/03/31/papoc-keynote-byzantine.html ,
  https://martin.kleppmann.com/2026/09/24/srds-keynote.html ,
  https://martin.kleppmann.com/2021/01/13/decentralised-content-moderation.html
