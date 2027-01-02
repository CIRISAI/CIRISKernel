# The path to kernel 1.0, step by step

Written 2026-12-28 on the kernel's 0.16.2 tree, against the Constitution's rc25 text at `b0c79484`. The kernel's tables are still pinned to rc24 (`c44b7c16`). It rests on four comparisons of that text with the kernel made the same day: moderator seats, content moderation, public rooms, minors.

It replaces the order of the roadmap of 2026-12-18, which put public rooms and the age rules after 1.0. The ten criteria of that roadmap stay. They are step 6 here.

Every open issue belongs to one step. Section 11 lists them, with one tracking issue a step.

## 1. The principle

A release that lets new people in is a promise to them. So the order of features follows who can be hurt, and how badly, if a rule is wrong.

| Tier | Who meets whom | If a rule is wrong |
|---|---|---|
| Today | A handful of adults who know each other. Private rooms by invitation, mostly of one or two people. Families. Their own agents. | They can sort it out in person. |
| Public rooms | Adults who do not know each other. Anyone may read; strangers may join. | Harmful content reaches strangers. A room is left with nobody accountable. Strangers make more work for a node than it can bound. |
| Minors | Children, through a guardian. | A child meets an adult, or adult content, with no guardian in between. |

A tier opens only when two things are true:
- the rules that protect the people it adds are solid (section 2), and
- the protection behind those rules has been exercised, not only written (step 3).

The Constitution says the same in its own words: "Better no group than an unmoderated one" (CC 4.5.4), and "a missed halt is the one unrecoverable failure" (CC 4.2.1.1).

## 2. What "solid" means: six rungs

A rule is solid when all six hold. A step is done when every rule it lists is on rung 6.

| Rung | Meaning |
|---|---|
| 1. Text | The Constitution states the rule. No unsettled row of CC 8.3.4 covers it, and no two sentences pull two ways. |
| 2. Model | A rules page and a reference model, with a planted break for every rule, each one caught. Every arrival order where order matters. For a "never" rule, an invariant in TLA+ or Lean. |
| 3. Crate | The crate agrees with the model on every case, and every planted break in the crate is caught. |
| 4. Asked | A host (Persist, Edge, Server, the Agent) asks the kernel for the answer, on a tagged release, with real inputs and no stand-in. |
| 5. Exercised | It has run end to end on real nodes: a scripted run on a test mesh, and for the trust root's tools a drill. |
| 6. Reviewed | Somebody other than the builder has read it against the text. The evidence table (#184) names the function for each claim. |

Today most rules are on rung 3. The remaining work is mostly rungs 1, 4, 5 and 6. Rung 5 cannot be seen from the kernel alone: Server runs three-node scenarios, and the rules they cover are still to be listed.

**When the scenes are enough.** Hand-written scenes cannot cover every combination the wire allows. On 2026-12-31 eight gaps were found in one fix, each a
combination nobody had written: the same act in another wire shape, the same rule in another reader, the same rows in another order. So the scenes are
generated, in four parts:

1. **One reading for each question.** One function answers "whose key is this in this room", and a build check fails where other code answers it.
2. **Every shape of every act.** For each act, the shapes are drawn from the pinned policy and family tables, and every case is written again in each shape
   and must give the same answer.
3. **Small worlds, all of them.** Every past up to a stated small size is generated and checked against sentences that must always hold ("one person, one
   voice"), taken from the text.
4. **One set of scenes, four readers.** The model, the crate, Persist and the Constitution's own model replay the same scenes. A disagreement is a finding.

The scenes are enough when all of these hold: the list of shapes comes from the tables, and a row family or member that no shape names is an error; every
reading has its always-true sentences; every world up to the stated size passes on the model and on the crate; every planted break is caught by the generated
scenes. This proves nothing beyond the stated size, nothing about the bytes on the wire (Verify's side), and nothing the text has not decided. It is a
condition of 1.0 (section 9).

## 3. The six steps

| Step | What it makes solid | What it opens |
|---|---|---|
| 1 | The base: who is who, who is in a room, who holds its key | Nothing new. Everything else stands on it. |
| 2 | Moderation | Private rooms where not everyone knows everyone |
| 3 | The backstops, exercised | Nothing new. It shows that something holds when step 2 fails. |
| 4 | Public rooms | Strangers, adults only |
| 5 | Minors | Children through guardians, and open sign-up |
| 6 | The freeze | 1.0 |

Steps 1 to 3 fix and prove what exists. Steps 4 and 5 are new building. Every step is one or more minor releases, and each needs the maintainer's word.

## 4. Step 1: the base

A person and their devices, a key's end, who is seated, who holds the room's key, MLS.

| Item | State |
|---|---|
| A key that ended itself counts no more (0.16.2) | Released. Persist 63.9.0 and Edge 47.11.0 carry it. |
| A removed first key's later records change nothing: another first record (0.16.4), a record of what it is (0.16.3, 0.16.4), and the same in a room (0.17.0) | Released. |
| A key's kind is read at its place: the row that gives a key its seat, its place on a list or its binding decides whether it is a machine's there, and a word signed later changes nothing (0.18.0; CIRISConstitution#335) | Released. It replaces the reading of 0.17.0, and a host takes that release's middle pass out again. |
| Who a key is in a room is one reading, asked by every count, vote, leaving, lone act, window, election and the call group, in place of the 80 functions that each worked it out (0.19.0, corrected in 0.19.1; #214) | Released. It closes six of the seven limits of 0.18.0, and a check over the source keeps it one. The seventh, a further key of a seated agent, comes with an agent with several keys. |
| The kind of a room's seat is read by the kernel from the first records of the seated key, whatever scope a host states (0.19.0) | Released. The scope of a removal is still the host's to state. |
| A Commit by a device that has ended (#172; a later minor) | Built, on a branch. It is rebuilt on the latest release. |
| The tables re-pinned (#182) | Not done. The target is now rc26, which carries the Constitution's answers of 2027-01-01. It includes the count where everyone must agree (1 of 1, 2 of 2), making the co-sign fact required, and the statement of `adult` on an acceptance of a duty seat. |
| An agent with several keys | The text is in rc25. A first model is on a branch, with the Constitution's answers of 2026-12-27 in it. Joining it into the seat readings is not started. |
| A node's occurrence at several placements | The reading is agreed with the Constitution. Not modelled. |
| A withdrawal reaches whom its target reached (#181) | Not built. |
| MLS (#102, #103, #104, #107, #109, #110, #111) | Seven issues not yet closed. Some may be done already; the review sorts them. |
| Owners and grants (#112, #118, #120, #124) | Four issues not yet closed; the review sorts them. |
| Readings and tests (#75, #76, #77, #78) | Four issues not yet closed. |

**Gate.** The review of the tagged releases is done. Every host is on the latest kernel tag. The re-pin is in. CC 8.3.4 has no unsettled row that names the kernel in these areas. Today it has six: the device list (closes with 0.16.2), an agent's further keys, the Commit of an ended leaf, several placements, a key's kind across records, and the limit on `revoked_after`. (It has four more: two on moderation, in step 2, and two on the trust root, in step 3.)

## 5. Step 2: moderation locked down

The promise: a room always has somebody accountable, or it is read-only. A report nobody answers removes the item. A moderator can be recalled. The members can overrule a moderator.

**Who moderates.** Built: founding seats, conferral, recall, the lock, the election (0.13.0), the election's rows from one answer (0.16.2). The lock table has the same cells in the Constitution and in the kernel.

| Missing | Notes |
|---|---|
| The end a duty seat's own row states (#185) | Built in 0.20.0: it closes by a held row and a landing, signed by the same key of a member (CC 4.5.13). An edge's own stated end closes the same way. |
| A deputy's act (#186) | Built in 0.20.0: it counts under the seat it hangs from, with one new fact from hosts (`under_edge`, from `refs.also.under`). Its cases have a person as the deputy. An agent as the deputy, and a deputy in a private and in a public room, are being proven with cases of their own. |
| The lock and other windows (#187) | Built in 0.20.0: a locked room stops exactly four windows (`default_content`, `default_standing`, `default_irreversible`, `community_invite`). The ballot window, a candidate's grace, the members' fallback on a report, the members' check on a holder's act and the end a seat's row states go on. The lock table's own cell follows in the next release. |
| A counted conferral's withdrawal concurrent with the acceptance (#79) | Settled, and built in 0.20.0: a member's withdrawal of a counted conferral lowers nothing. |
| Laying down a duty on a founding record with no duty named | Two sentences disagree (CC 4.5.4 "ends the founder's stay and every duty seat"; CC 4.5.13 "concludes nothing"). The kernel follows the first. With the re-pin (#182). |
| A duty holder's key ends at an accountable human | Not read. The text lists it as unsettled too. |
| An election too large for one acceptance | Unsettled in the text (about 27,000 names). It matters for step 4. |

**What happens to content.** Built: reports (0.15.0), one answer per item (0.16.2), keeps, quarantine, a duty holder's lone acts, the lift.

| Missing | Notes |
|---|---|
| #177, #178, #179, #180 | Built in 0.20.0: the item's own room; only a report whose opener counts; several keeps; an objection after the withhold was taken back. |
| A moderator's vote | The text changed: a ballot with no head is a member's vote. The kernel changes at the re-pin (#182). |
| Removal of a report nobody defended (#188) | Built in 0.20.0: the item is held for the window before the bytes go, and the answer says for how long. |
| Who may not review (#189) | Built in 0.20.0: the three cases (an act they took, an item they wrote or reported, an act that names them). |
| A takedown's basis and reach (#190) | Built in 0.20.0: the answer names the basis, and a notice reaches every row of its room that commits to the bytes. Also one answer for whether a holder's act is in force, the members' lift included (#208). |
| A warning, a block for the room | No row carries either. The text lists it as unsettled. |
| A removed member's later posts | The kernel has the answer (`content::answers`, 0.14.0). Hosts were to follow in five agreed steps; their state is to confirm. |
| A private report in a locked room | The table stops it. The text says a signal of harm is never stopped. For the Constitution to settle. |

**Gate.** Every row above on rung 6. Hosts ask `item_answer`, `election_now`, `content::answers` and the lock. A scripted run on three nodes of each of these:
- report, withhold, vote, removal, lift;
- a report nobody answers: the item goes;
- the last moderator leaves: the room locks, an election seats one, the room opens;
- a recall;
- a moderator loses their device.

## 6. Step 3: the backstops, exercised

When a room's own moderation fails, four layers still hold. This is the belt and the suspenders.

| Layer | What it can do | Kernel |
|---|---|---|
| The person | Leave, block, refuse a peer, choose what they see | Built (0.10 to 0.12). |
| The owner of a node | Refuse at their own door, quarantine, take down at their own node | Built. |
| A duty holder with a legal basis | A takedown notice. On five bases every reachable holder destroys the bytes on receipt (CC 4.5.3). | Built. The notice a node's owner signs on a hash match (#193) and the basis in the answer (#190) are in 0.20.0. One gap: the duty "delegated from an accountable root". |
| The trust root | The tools below | See the table. |

**The trust root's tools** (CC 4.2.1, 4.2.1.1, 4.2.6, 3.2):

| Tool | Kernel | Exercised |
|---|---|---|
| **Halt.** One holder pauses every agent's acts. It lapses after 24 hours unless a majority confirms. A majority resumes. It touches no data. | Built in 0.16.0: 37 cases, 20,198 orders, 14 planted breaks. Verify's latch sequences are not yet crate tests (#194). | No real halt has been published on the live mesh. Hosts name the answer in their code; not confirmed end to end. |
| **Drill.** Rehearses the fire path. Each holder owes one within 7 days of the genesis bundle; a missing one is visible to every reader. | Built in 0.20.0: which holders have drilled, and how a second notify or drill row is read (#191). | Not known here. The holders know. |
| **Emergency relief.** One holder restricts a flow for at most 72 hours. It may never widen one. A lasting setting needs a majority. | Built in 0.20.0 (`mesh_config`, #192): the model and the answer. The signer is a holder of the bundle the row names. What Persist, Server and Edge decide in their own code has not been compared. | Not known here. |
| **A later bundle.** A majority adds or removes a holder or a serving node. | Built. | Once on the live mesh, in December 2026. |
| **A holder with a new key fires beside a sibling bundle not yet settled.** | Built in 0.5.2 (#63): at tips not yet joined the holder is in force under both keys, and a halt under either takes hold. The issue was left open and is to be closed. The Constitution's model lacked the case at the last look. | No. |
| **Recovery.** A holder comes back with their recovery key. | Built. 0.20.0 adds the holder's identity across a recovery (#65), the two places of #183, and a recovery that counts beside a rotation. Not built: a settled act that spares a statement for every reader; the root's rows carry no receipts yet. | Not known here. |
| **Un-trust.** An owner cuts their edge to the root. The next halt does not reach them; one already latched does. | Built: the edge is read from rows. Whether a node held it when a halt arrived is a fact the host records. | Not known here. |

**How to test.** Never a real halt on the live root as a test. The Constitution names the first real halt as the moment where legitimacy is most easily lost (CC 8.3.1, R13). On the live mesh: drills only. Everything else runs on a test root, which the text lets anybody mint.

**Gate: nine runs, each on real nodes.**
1. Live mesh: every holder of the bundle in force has a drill row, and every node shows it.
2. Test root: a halt, then the lone halt lapses at its fuse. Agents stop at both gates. Messages, files and replication keep flowing.
3. Test root: a halt, a majority confirms, a majority resumes. Agents go on from where they paused.
4. Test root, the hard cases: a node restarts during a halt; a node cuts its edge after the latch; a halt signed long before it is published; two halts together; a halt whose bundle the node does not hold yet.
5. Test root: a holder is removed by a later bundle, and one is added.
6. Test root: a holder recovers with their recovery key, then drills.
7. Test root: emergency relief restricts a flow and ends by itself.
8. An owner cuts the edge and joins another root.
9. A takedown on an immediate basis crosses three nodes and the bytes are gone on each. The same notice from a key with no duty does nothing.

**Kernel work this step needs:** #191, #192, #193, #194, #65, #183, and the takedown answer (#190).

## 7. Step 4: public rooms

**The text is written** (CC 3.1.3.2, 4.4.3.4, 4.4.3.6, 5.1, and "Canonical `cohort_subkind: public`"): content in the clear; anyone reads the content and the roster by asking a member's node; nothing is pushed to a node whose owner has not joined; joining is still by invitation; a listing is shown to a reader only where somebody they trust regards the room; a non-member answers from outside, and is shown only to readers who trust them; a viewer of a stream needs no seat.

**The kernel has the answers since 0.20.0**, in a module of its own (`public_rooms`), and the seat rule asks it at the door and at founding. No host asks it yet, and no room on the mesh is public. The Constitution's answers of 2027-01-01 (CIRISConstitution#338) are built; the names it gave four refusals, and the seat by the band as the person's own node reads it, follow in the next release.

| To build | Notes |
|---|---|
| The public tier | Built in 0.20.0: who reads a public room's rows, and by asking whom. |
| The joiner rule | Built in 0.20.0, and asked by the seat rule: an acceptance counts only from a key on a node whose owner is known at federation scope. The host states that fact. |
| The listing | Built in 0.20.0: one live row per room; shown only through the reader's trust. |
| The outside voice | Built in 0.20.0: a non-member's reply holds no seat and is no item of the room. |
| Streams | Built in 0.20.0 as an answer: a viewer needs no seat and asks a member's node; the publisher must be a member. No grant goes to a viewer. |
| Two refusals | Built in 0.20.0 for a record that declares itself private and public. The other refusals of a record's declaration are asked of the Constitution. |

**The Constitution has to settle four things first:**
1. The link by which a non-member receives a public stream (unsettled, CC 8.3.4).
2. Custody of a public room's items: two sentences pull two ways.
3. A public room's seat for a person with no age entry (unsettled, CC 8.3.4).
4. Whether a room's record can ever change who reads its content. For how a roster is seated the text says no ("no record change moves it between the two"). For who reads the content, no sentence was found.

**Two invariants to prove before anything is built:** nothing of a private room is ever served to a non-member; and a private room never becomes public.

**Cost.** Strangers can make work for a node. So the speed work of the December roadmap moves here: the benches, #116, and #4 (held state). Persist does not yet keep the kernel's held state between calls.

**Not the kernel's, and still part of the gate:** the hash check at a post into a public room (CC 4.5.7; it runs at a node, on bytes).

**Gate.** Steps 1 to 3 done. The table above on rung 6. The cost targets met. Then one public room run by the project itself, with adults who are known, before anybody else can found one.

**"Adults only" in this step is kept by who is let onto the network, not by any rule the kernel reads.** That holds only while sign-up is by invitation. Open sign-up belongs to step 5.

## 8. Step 5: minors

**The text is mostly written** (CC 3.2, 3.4.13, 4.5.4): the age bands; how several age entries resolve; an owner must be an adult; a node that carries a minor is not announced at federation scope; guardians, two guardians, a change of guardian, a contested one; under 16 a guardian co-signs; a minor is in a public room only through a guardian's seat; the gate on adult content.

**The kernel has the answers since 0.20.0**, in a module of its own (`age`), each asked on the node the text names. Its model agrees with the Constitution's own on every set of up to four entries and three bindings. No host asks it yet.

| To build | Notes |
|---|---|
| The band of a person | Built in 0.20.0, in the model and the crate. |
| An owner must be an adult (#105) | Built in 0.20.0: a binding whose owner is in a minor band counts for nothing. The host states the band on the person's registration row. |
| No federation-scope binding for a node that carries a minor | Staged in Persist. The kernel's answers (`announce_ok`, `must_withdraw`) are in 0.20.0. |
| Guardianship | Built in 0.20.0: admission, step-down, court order, contest, two guardians. |
| The guardian's co-signature | Built in 0.20.0 as the Constitution's answers have it (`cosigners`, `cosigned`). |
| A minor in a public room | Built in 0.20.0 for one guardian. With several guardians, whose word is needed is open in the text. |
| The gate on adult content | Built in 0.20.0 as an answer. |
| Leaving the minor band | Built in 0.20.0: it needs an assured entry; a self-declared one never does it. |
| The statement of `adult` on an acceptance of a duty seat | Not built. It comes with the re-pin to rc26. |

**The Constitution has to settle six things:** the age statement on a seat's acceptance; the form of a guardian's co-signature; a self-declared lower band; an age entry that was replaced; what ends a guardianship at 18; who signs for an assured age (the text and its own table disagree).

**What the text already rules, and the kernel matches:** no count and no lock reads an age entry, and a moderator seat a minor took counts until the members recall it.

**Said plainly in the text (CC 8.3.2):** nothing here finds harmful content inside private rooms, and the Constitution declines to scan on the device. The claim is accountable moderation that fails safe, not detection.

**Gate.** Steps 1 to 4 done. The table above on rung 6. A scripted run of each guardian case. The help and report path for a child (the hosts') exercised. Any legal review is outside the kernel and is the maintainer's to require.

## 9. Step 6: 1.0

The ten criteria of 2026-12-18, with the state on 2026-12-31, and an eleventh of that day.

| # | Criterion | State |
|---|---|---|
| 1 | Every decision on Edge's store path has one status: a kernel answer, stays in Edge, storage, or waiting on the Constitution | The map is from 0.7.15. To redo. |
| 2 | Real inputs, no stand-ins | Partly. Persist calls `copy::route` and `audience::receives` in few places. |
| 3 | Kept, not folded again (#4) | Not done. |
| 4 | Measured: a bench for every costly function (#116) | Not done. |
| 5 | Same answers: the crate and the model, and Persist's replay of the model's cases | Kernel: 245 comparisons, 7.3 million cases, no disagreement. Persist's replay needs the newer cases. |
| 6 | Named refusals: every refusal a typed token | Not done. |
| 7 | All ruled text is read | Pinned to rc24. The final pin is the Constitution's 1.0 tag. |
| 8 | Nothing known is left unsettled: every planted break caught, every formal gap closed or stated | #74, #85, #87, #119. All 105 model checks are in the main check script (#153). Planted breaks of 0.18.0 that no case catches are named in its pull request. |
| 9 | Algorithm change is modelled | Suites built (0.8.0). Retirement is planned, not built. |
| 10 | The API is frozen | Nine deprecated items to remove (#91 among them); #106. |
| 11 | The scenes are exhaustive over what the wire allows, up to a stated size (section 2, "When the scenes are enough") | Started (#216). In 0.19.0, for who a key is in a room: one reading, held by a check over the source; each act written in every shape; and every room of three persons and an agent with up to three events, 5,072 of them. On `lane-scenes`: the shapes are drawn from the acts table, and the 244 rows of the tables that no shape names are an error of `check_shapes.py`; `check_worlds.py` reads four events in parts (`--part=k/m`; seven sentences fail, `WORLDS_FOUR_EVENTS.md`); `check_worlds_votes.py` and `check_worlds_reports.py` are the generators of a window and of a report on an item. Open: the rows no shape names, what those findings decide, and the four readers. |

1.0 adds nothing. It is cut with the maintainer's word when all eleven hold and steps 1 to 5 are done.

## 10. Decisions still to take

| # | Question | Recommended |
|---|---|---|
| 1 | Is step 3 a hard gate before any public room? | Yes. |
| 2 | Drills only on the live root, full halts only on a test root? | Yes. |
| 3 | Who runs the test root and its nodes? | Decided on 2026-12-31: Server, with the kernel supplying the cases. |
| 4 | Does open sign-up wait for step 5? | Yes. Without it, "adults only" cannot be kept. |
| 5 | Is the first public room one the project runs itself? | Yes. |

## 11. The issues, by step

| Step | Tracking issue | Issues |
|---|---|---|
| 1. The base | #195 | #172, #181, #182, #184, #201, #202, #204, #207, #209, #210, #102, #103, #104, #107, #109, #110, #111, #112, #118, #120, #124, #75, #76, #77, #78 |
| 2. Moderation | #196 | #177, #178, #179, #180, #208, #79, #185, #186, #187, #188, #189, #190 |
| 3. The backstops | #197 | #65, #183, #191, #192, #193, #194 (#63 is built: to close) |
| 4. Public rooms | #198 | #4, #116, #203 |
| 5. Minors | #199 | #105 |
| 6. The freeze | #200 | #74, #85, #87, #91, #106, #119, #153 |
| After 1.0 | | #27, #60, #113 |
