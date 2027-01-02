# Note to Joseph M. Hellerstein: draft

Draft of 2 January 2027 for the research lead. Nothing has been sent. Every word is the lead's to change or drop.

## For the research lead, not part of the note

**What changed the note.** "The Free Termination Property of Queries Over Time" (Power, Koutris and
Hellerstein, ICDT 2025, arXiv 2502.00222) was read on 2 January 2027: sections 1 to 7 in full and the
two-phase set paragraph of Appendix B; the rest of the appendices were not read. Three things follow.

1. The kernel's "final by acknowledgement" is an instance of that paper's Definition 3, a *free termination
   state*. The general shape is the author's own, from January 2025. Section 4.1 of that paper already gives
   a query that is neither monotone nor antitone and still has such states (`R(c) ∧ ¬S(c)`).
2. The same paper says what a CRDT with removal cannot do. Of the two-phase set: "we can never positively
   partially free terminate as any element in the {INSERTS} set could always be added to the DELETES set by
   some future update." Complete CALM, Section 6.2, says of the same set: it "does not enforce the block: it
   accepts the deletion, and the answer is contradicted." Those two sentences are the nearest thing in this
   author's work to a statement that the kernel answers. The kernel's answer is narrow and exact: a held act
   terminates with "counts" at n − t + 1 receipts, at its own head.
3. So the claim to make to this author is not that the paper rules such a solution out. Nothing in the
   paper is contradicted. The kernel changes the specification, as the paper says one must: receipts are
   added to the input, and the answer emitted is the monotone one. The claim is: here is the blocking
   pattern of Section 6 enforced by commitments that each voice makes alone, with the count exact.

**What the note rests on.** `proofs/CappedCounter.lean` in CIRISKernel, on branch `capped-counter`, commit
`43bf739faf7dd73c428fbb08acebf9a7ff32dcfd`, pushed on 2 January 2027 on the lead's word. The branch is one
commit on top of `main` at `34f78be` (kernel 0.20.0). Pull request 243 is open for it, on the lead's word, and
it is not merged. The repository's CI ran on the pull request on 2 January and every one of its seven shards
passed; the shard that builds the proofs printed the line below. At 09:30 UTC on 2 January `main` was at
`b5103524` (kernel 0.22.0). Neither 0.21.0 nor 0.22.0 touches `proofs/`, and on a merge of the branch with
that `main` the gate prints the same line. The file has 120 theorems, Lean 4.14.0, no Mathlib. It imports the kernel's `Settled.lean` and changes nothing the
kernel concludes. On that commit `bash proofs/build.sh` prints:

    proofs: 35 files, 827 theorems reported, 5341 declarations audited, plant caught, rc=0

The file's sha256 at that commit is `9be57f3522e9f47b06975e49eda68c359cb3b31c404543f16c156a3a335a5ee1`.
Without the file the same gate prints 34 files, 763 theorems and 5066 declarations at `34f78be`. The kernel's
`README.md` and `REVIEW.md` said 771 and 5106, the figures of kernel 0.7.12; the branch gives both the
figures of this run.

**What changed in the file since the copy of earlier on 2 January** (sha256 `2be8462f…`, gate line "883
theorems reported"). The proofs are the same. Three things differ:

1. The file prints the axioms of 64 of its 120 theorems: the ones its header and the kernel's
   `proofs/README.md` name. The kernel's other long files print their results in the same way
   (`Settled.lean` prints 76 of 115). The audit still checks all 5341 declarations, and a `sorry` planted in
   an unprinted lemma, in a scratch copy, fails the build. So the gate line reads 827 where it read 883.
2. The header and one comment now say the case t = 1 "has the shape of" the election of Appendix G.1, as the
   note does. They said "is".
3. The header names one more assumption: an acknowledgement is whatever row `isAck` marks, as in
   `Settled.lean` Part 12, and the text's receipt is a clean one. The note's paragraph on the result states
   the condition ("If the acknowledgement has no cut by the same member in its past"). Its list of what is
   weak has a new second bullet saying the file does not state that condition. That bullet is new since the
   draft the lead last saw.

**Decisions the note leaves open.**

1. How the file reaches the author. The note says "attached". The file is now public on the branch, so a
   link can replace the attachment. A link pinned to the commit works while the branch exists:
   `https://github.com/CIRISAI/CIRISKernel/blob/43bf739faf7dd73c428fbb08acebf9a7ff32dcfd/proofs/CappedCounter.lean`.
   After a merge the file is at `https://github.com/CIRISAI/CIRISKernel/blob/main/proofs/CappedCounter.lean`.
   If the file goes as an attachment before the merge, `check.sh` in this folder runs the kernel's gate on a
   checkout of `main` with the attached file added.
2. Whether the last sentence, on dates, stays. It states independence and makes no claim of priority, but a
   reader may take it as one. Given point 1 above, priority is not there to claim.
3. Whether it goes before CIDR (24 to 27 January 2027), and who signs.

**What was checked against the papers, and how.**

- Versions 1 to 6 of arXiv 2602.09435 were read as text taken from the PDFs on arXiv's public mirror. The
  capped counter and the guard results are in versions 5 and 6 only ("capped" and "sufficient guard" occur 0
  times in versions 1 to 4). Version 5 is stamped 23 November 2026 on its first page and version 6 is
  stamped 1 December 2026. An earlier report in this session gave 25 November for version 5; the stamp on
  the PDF reads 23.
- Versions 1 to 4 cite the Free Termination paper. Version 4 says: "The two results are orthogonal".
  Versions 5 and 6 do not cite it ("free termination" occurs 0 times in each).
- Every quotation in the note was copied from the version 6 text or from the text of arXiv 2502.00222
  version 1.
- `Settled.lean` with `ack_blocking_quorum`, `say_settled_final`, `countsAt_final` and `final_iff_settled`
  was first committed in CIRISConstitution, commit `0775c64e`, `formal/causal_order/`. The commit's own date
  is 13 November 2026, 19:22 at UTC−6, which is 14 November in UTC. The commit is in the history of the
  public `main` branch as cloned on 2 January 2027. A commit's date is what its author's machine wrote, not
  a record of when it became public.

**A search that found nothing.** The paper's acknowledgments say generative AI tools were used in
"synthesizing Lean proofs for all mathematical arguments". No public copy of those proofs was found on 2
January 2027. Searched: one web search for the paper's title with "Lean" and "Lifted Monotonicity"; GitHub's
public repository search for `complete calm lean`, `coordination criterion lean hellerstein`, `lifted
monotonicity lean` and `functional calm lean4`, 0 repositories each. A search is not proof of absence.

---

## The note

**Subject:** A removal that free-terminates with "present": the blocking pattern of Complete CALM, enforced
by single-voice commitments (checked in Lean)

Dear Professor Hellerstein,

Two sentences of yours describe what a replicated set with removal cannot do. From "The Free Termination
Property of Queries Over Time" (ICDT 2025), Appendix B, on the two-phase set: "we can never positively
partially free terminate as any element in the {INSERTS} set could always be added to the DELETES set by some
future update." From "Complete CALM" (arXiv 2602.09435, version 6), Section 6.2, on the same set: it "does
not enforce the block: it accepts the deletion, and the answer is contradicted."

The attached Lean file checks a small case in which the block is enforced and "present" does terminate. It
is sent in case it is of use before CIDR. It asks for nothing except a correction, if your definitions have
been read wrongly.

**The setting.** CIRISKernel (https://github.com/CIRISAI/CIRISKernel) is a function from a set of signed
rows to answers. Each row names its parents by digest. There is no server, and no order among rows beyond
that naming. One answer is not monotone: whether an act counts. An act names a head, and the head fixes a
list of n members. Cuts by t of those members, concurrent with the act, void it. One more row can change
the answer, so by Functional CALM it cannot be emitted as final without a commitment.

**The result.** A member can sign an acknowledgement of the act. If the acknowledgement has no cut by the
same member in its past, that member has no say in a cut of the act, whatever else it signs and in whatever
order the rows arrive. So in every larger set of rows the number of members with a say is at most n − a,
where a is the number of such acknowledgements held. Once n − t + 1 members have acknowledged, that number
is below t and "no cut" holds in every larger set.

The threshold is exact: the answer is final exactly when n − t + 1 members have acknowledged
(`final_iff_settledAt`, `receipts_needed`). This assumes the members are listed once each and that a member
which has not acknowledged can still sign. With t = 1 it has the shape of your election in Appendix G.1,
"once every voter has voted no ballot remains to arrive": every member must have acknowledged
(`one_can_cut_needs_all`).

**In your terms.** Three readings, each checked.

1. *Free termination.* The sets of rows that hold the act and are settled are exactly the free termination
   states (Definition 3) of the query "the act counts", with the answer yes, under the same two
   assumptions (`freeTerm_counts_iff_settled`). For a function, a free termination state is an input whose
   output is legal with equality as the order on outputs (`freeTerm_iff_legal`, which is one line).
2. *The blocking pattern.* This is the third pattern of Section 6, "outputs that block an input before it
   arrives". Here no participant closes the polls. Each acknowledgement blocks only its signer's own later
   cut. It is a commitment its signer makes alone, like the ballot of Section 4.5: "a single-voter
   commitment involving no communication". Of these, n − t + 1 are needed and are enough, and nothing
   orders them or agrees on them. What a node computes is the monotone answer "held and settled", with false
   below true. It is true exactly when the answer under equality is true and final (`settled_mono_fn`,
   `settled_iff_counts_final`).
3. *The capped counter.* Section 5.2 and Appendix E.3: your 9 and 10 are n − a and t. Above a settled set
   the count of members with a say stays below t, the test is constant, and "no cut" is a legal output
   (`count_capped_legal`, `count_guards`).

Nothing here contradicts either paper. The specification is changed: acknowledgements are added to the
input, and the answer emitted is the monotone one.

**Where it is not your example.**

1. Your counter is monotone. The kernel's count is not: an acknowledgement lowers it (`Model.count_falls`).
   So Proposition 9(2) does not apply with the count as the value passed between the stages. It applies as
   written when that value is the pair of sets, who voted to cut and who acknowledged, ordered by inclusion
   (`cutMet_mono_above`). The conclusion itself uses only the Guard test and the fact that the test is
   constant on the counts that occur (`capped_legal`).
2. The cap is not a property of the upstream stage. Inputs establish it, and it holds only above them.
3. Membership. The acknowledgements cap the count at the act's own head, and at an older head whose members
   are all members still (`countsFrom_final_subset`). They do not cap a cut counted at an older head and
   signed by members who have since left (`Model.settled_yet_voided`). The kernel answers that case only for
   a reader that has itself acknowledged the newer head. So this does not get around what Section 4.3 says
   of the list of all participants. The list is fixed head by head, and a change of members is where the
   result stops.

**What is weak.**

- Your definitions were copied by hand, for functions only and at canonical states, and "reaches" was read
  as "is extended by". No public copy of your Lean proofs was found on 2 January 2027, so the copy has not
  been checked against them.
- In the file an acknowledgement is whatever row a parameter marks. The condition above, that it has no cut
  by the same member in its past, is the kernel's rule. The file does not state it; only Part 9 of the
  kernel's `Settled.lean` does.
- The arithmetic is quorum intersection (Gifford 1979; Malkhi and Reiter 1998). Finality from a locally
  checkable set of signed acknowledgements, with no total order, is the approach of Guerraoui, Kuznetsov,
  Monti, Pavlovič and Seredinschi (PODC 2019). None of it is new.
- Nothing is given for liveness. If t or more of the members withhold, no answer becomes final.
- The rules, the proofs and the implementation have the same authors. There is no independent
  implementation.

**Three questions.**

1. Version 4 of Complete CALM called free termination and the criterion "orthogonal", and versions 5 and 6
   do not cite it. For a function the two meet in one line, as in reading 1 above. Is that the relation you
   intend, or does the general model separate them?
2. Is a guard that inputs establish, and that holds only above those inputs, within what Definition 41
   means?
3. Is the n − t + 1 here an instance of what Section 8 calls Determination Complexity: the number of
   commitments "intrinsically needed to determine a spec"?

**The file.** `CappedCounter.lean`: 120 theorems, Lean 4.14.0, no Mathlib, no axioms beyond `propext`,
`Quot.sound` and `Classical.choice`. It imports the kernel's `Settled.lean` and proves the kernel's two
theorems again through the cap, with their statements unchanged (`same_statements`). Its header lists what it
assumes. The kernel's own build gate prints the axioms of 64 of them, the ones that state a result, audits
every declaration, and gives:

    proofs: 35 files, 827 theorems reported, 5341 declarations audited, plant caught, rc=0

The kernel's proof of the threshold is dated 13 November 2026 in the project's public repository. Version 5
of Complete CALM, the first to carry the capped counter, is stamped 23 November 2026. The two were written
apart.

[name]
