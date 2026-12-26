# Decided against: a fourth case of a reader's start, and the acknowledgement it rests on

Pinned text: CIRISConstitution rc24 `53f85465`, CC 5.1 "A reader's start".

Model: `mls.py` (`decided_against_arm`, `_ArmsCtx.direct`, `_ArmsCtx.reach`), cases and planted breaks in `check_commit.py` Part 9. The Rust (`mls.rs`), the fixture section `starts` and `growth`, and the crate plants follow this page. Nothing is released.

## Wording

**What acknowledges.** A row of the device acknowledges a Commit C only where it names C.
- A KeyPackage (a join row, an ask) acknowledges the Commits it names.
- A Welcome acknowledges the Commit it cites.
- A Commit acknowledges its `prev` and its `further_prev`.
- A Commit the reader signed also acknowledges every Commit on its `prev` line. It does not follow `further_prev`.
- No other row acknowledges anything: not a message, a resignation (its `refs.trusted_through` names tips), a grant or a roster row.
- The device is the keys of the reader, never its person.

**Joiner (a).** A Welcome that counts makes the Commit C it cites a start where the reader has signed no Commit of C's group. No row it signed may acknowledge a Commit of that group that cites a KeyPackage it signed.

**Asked (b).** The reader's ask is its acceptance of the seat or its withdrawal of its vouch. A Welcome makes C a start where C's past holds that ask and it is unanswered.
The ask is answered by a Commit that cites a KeyPackage of the reader and has the ask in its own past, or by an MLS row of the reader that has the ask in its causal past.

**Acknowledged (c).** A Welcome that counts makes C a start where some row of the reader, other than C, acknowledges C and the reader did not sign C.

**Decided against (the fourth case).** A Welcome that counts makes the Commit Y it cites a start for the reader it names, in Y's group, where every current start s of the reader is decided against. A Commit X decides against s where all seven hold.
The reader's current starts are its starts by (a) to (c) in Y's group, leaving out any that another of them has in its chain. The chain is `prev` and `further_prev` alone.
1. X and every Commit in its chain stand by every check that needs no tree. A tree that is stated must still fit. A missing tree does not make a Commit fall.
2. X names in `further_prev` a Commit F that is s or has s in its chain.
3. X names a `prev` that is not s and has no s in its chain.
4. Y is X or has X in its chain. By 6 it is not X.
5. Every roster head X names is a head Y names, or is in the causal past of a head Y names.
6. Y cites a KeyPackage signed by a key of the reader that names a Commit reaching X. That is the reader's ask.
7. O is the persons seated at the newest roster heads among the Commits the reader holds, less the reader's person and X's signer's person. Where X's signer is the reader's own person, or O is empty, nothing more is asked. Otherwise a Commit, Welcome or KeyPackage that reaches X is signed by a person of O or by another device of the reader's own person. A second voice is a Commit whose signer is seated at the head it names, or a Welcome or KeyPackage row, which names no head. The signer of a row that names no head is read at those newest roster heads: otherwise its signer is one of those other persons, or another device of the reader's person, who must be seated there too.

An agent is no person. It is in no O and endorses nothing. Where an agent signs X, nothing is waived: an endorsement from a person of O or from another device of the reader's own person is asked even where O is empty. Where an agent signs X, its owner goes with it. The owner is not in O and gives no second voice, and a second voice is still always asked. The owner is read by the crate's one owner reading (`seat::live_owner`, the model's `live_owner`: the general reading that `audience.receives` and the other owner rules use, which also reads a voice's binding in a private room).
Where the rows show no owner of the agent, or two, no person can be told apart from the owner: only another device of the reader's own person is a second voice.
Where the reader's own person owns the agent that signs X, the agent is not the reader's device and no waiver applies. Another device of the reader's own person is still a second voice, and so is a third person. The owner is shut out only as "another person" in O.
Where a person signs X, that person's agent endorses nothing. An agent that is the reader is its own party.

"Reaches" is by MLS rows naming each other: a Commit its chain, a Welcome the Commit it cites, a KeyPackage the Commits it names. Y itself is the endorsing row when somebody other than X's signer makes it. A person is read through the rows where they show whose key it is, else by key; a key's person is read at the newest rows it signed.
A Commit, row or link not held gives no start until it is held. The case holds for a call's group and a room's. In a private room the person is the voice, read through its roster by the same function.

## What the cases show

| world | cases | answer |
|---|---|---|
| the field case: the reader on B's branch only; X decides for A; Y after X adds it again | DA.1, DC.1 | start |
| the second form: added on both branches, took one, a Welcome for the other left unread; two people, three or four devices; a room of three | DE.1 to DE.9b | start where 7 holds |
| a reader cut off at the same time as another | DE.9, DE.9b | start for each |
| the ask before any join row: the reader stays a Joiner | DE.3 | every Welcome a start |
| X itself adds the reader (form 1) | DC.7, DM.8b | no start: X cannot spend an ask that names X |
| one person with devices, a call and a private room | DP.1 to DP.4 | start; no ask, no start |
| the third person hidden by a stale head on X, by an F of M's, or silent | DE.7 to DE.11 | O read at the newest heads held; a reader that holds no admission can be told nothing (DE.10d) |
| a lone member makes X and Y | DM.2 to DM.10 | no start without an endorsement |
| a leaver's resignation names a Commit; the reader's message names the new head | DT.1, DT.2, DT.5 | nothing acknowledged |
| the same through conditions 6 and 7 | DT.3, DT.4 | no endorsement, no ask |
| the reader signed a Commit further down its line, no join row | DE.16, DE.19 | the Commit acknowledges its prev line: a start |
| the reader's Commit names a Commit in `further_prev` | DE.17, DE.18 | that Commit is acknowledged, not its prev line |
| the reader signed a Commit and holds no start, then asks | DE.14 | no start (arm (b) serves it) |
| Bob's phone follows c3; the laptop is the reader | DE.15 | the phone's rows acknowledge nothing for the laptop |
| the founder (its first row is its own first Commit, no join row): alone; a later Commit on a line others extended; removed and welcomed again; with a resignation and a message | DF.1 to DF.4 | as 0.12.1, except where a plain message was the acknowledgement |
| a device that joined, wrote no join row, signed no Commit | DF.5 to DF.5c | still a Joiner: its Welcome is a start |
| an agent: signs X; signs X and Y; in a room of the reader's person and the agent only; makes Y beside three people; is the reader; its owner is a, shown nowhere, two, or the reader's person | DG.1 to DG.10 | an agent alone moves nobody's device; it endorses nothing; its owner goes with it; as the reader it is its own party |

Planted breaks, one for each (the agent as a person among them): conditions 1 to 7 and their parts, the current-start filter, the group, the roster read (X's head, F's head, a union), another device, X's signer's own person, the person reading, the acknowledgement by the causal past, by the chain, by own Commits off, by own Commits through `further_prev`, by person.

## Near misses that stay no, one for each condition

1: DA.4, DV.4c to DV.4e (a tree that fits no head, no head, another gen). 2: DA.3. 3: DA.2f. 4: DA.5, DC.5b. 5: DA.16b. 6: DC.6, DT.4. 7: DC.2, DM.4, DT.3. The first form where the reader's line is the one X extends: DA.2, DE.4.

## Where the answer differs from 0.12.1

Every other case, the 236 included, answers as 0.12.1 does. These differ, and each is a row that is no MLS row acknowledging a Commit it never held:
- DT.1: a joined reader's message names the new head after a resignation that names c2a; 0.12.1 makes c2a a second start.
- DT.2 and DF.5c: the same message makes a reader that has not taken its Welcome no Joiner; 0.12.1 leaves it without a start.
- DT.5: the reader's own message after its withdrawal answers its ask; 0.12.1 loses the start.
- DF.4: the founder in DT.1's world; 0.12.1 makes c2a a second start.
- DF.3c: a founder welcomed again that acknowledged g2 only by a plain message naming it; 0.12.1 gives g2, here none until it places its join row (DF.3b).

A founder never has a join row. Its first Commit has no `prev` and acknowledges nothing; its own later Commits acknowledge their `prev` line.

## What it gives up

- The reader checks only the tree of Y. If X or the Commits before it hold a tree the room refuses, it cannot see that (DV.4, DO.4b). It cannot get back by this case; it withdraws its vouch, as before.
- Two people acting together pass 7 (DM.5). In a room of two, the only other person can move the reader alone and harms only her own call.
- Another device of the reader's own person stands in for a third person: a member who also persuades that device passes.
- A reader that holds no admission of a third person cannot be told of that person (DE.10d). A person who joins after Y can turn a yes into a no before the reader takes Y (DE.11b); once its join row names Y, Y stays a start by (c) (DE.11c).
- A Commit the reader signed on a line acknowledges the Commits on that line, as the line it holds. Nobody else can change that chain: the Commit's `prev` is the reader's choice and the chain beyond it is fixed by the Commits it names. On a branch that lost, the Commits acknowledged are that branch's, and it is the reader's own start there that X decides against (DE.19).
- Persons not shown by the rows are read by key. An agent's rows are read as its key. In a room of two persons and one person's agent, the agent signing X and that person signing Y does not start the other person's device, while that person signing X alone would be waived (DG.10): that is meant.

## Facts the case reads from a row (for a host's adapter)

| fact (accessor) | read by | default | what happens if not supplied |
|---|---|---|---|
| `is_commit`, `is_welcome`, `is_key_package` | all | no | no Commit stands, no Welcome counts: no start |
| `commit_prev`, `commit_further_prev` | 2, 3, 4, the chain, own Commits | none | no X decides, nothing acknowledged by a Commit: no start |
| the roster head (`head`) | 1, 5, 7 | none | the Commit falls |
| `commit_mls`, `version_mls` | 1 | none | the Commit falls |
| `commit_call` | the group | none (the chat group) | calls read as one group: the case can only say no more often |
| `commit_leaves` | Y through the Welcome counting; X and its chain where held | none | Y: the Welcome does not count |
| `commit_cites` | 6, the Welcome counting | empty | no ask read: no start |
| `welcome_commit`, `welcome_joiner` | the Welcome counting | none | no Welcome counts |
| the row's signer and names; the person of a key; the roster at a row | 6, 7, the arms | required | |

Every default is none or no, so a fact not supplied gives no start. A host notices by replaying the `starts` cases through its adapter: a case the model answers yes and its adapter answers no names a fact it does not supply.

The Welcome's acknowledgement has no planted break: a Welcome is signed by the signer of the Commit it cites, so a Welcome of the reader's names its own Commit, which no reading acknowledges for the reader.

## History, two lines

The first wording read X by the full standing reading, which needs trees the reader does not hold, and read "past" as the causal past. Then a row of the reader acknowledged what it reached through any row, and the ask needed an exception; a resignation's `trusted_through` showed that in 0.12.1 a message can acknowledge a Commit it never held (DT.1, DT.2, DT.5).
