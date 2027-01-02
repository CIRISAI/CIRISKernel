# The Welcome and Commit door (CIRISKernel, EDGE_PATH.md row G2)

Text: CC 5.1 at CIRISConstitution `origin/rc26` (read there 2027-01-01, the part file `part_5_transport_substrate.md`); the constant `leaf_vouch_max_secs` in `constitution/constants.tsv` at that
revision (2,592,000 s). Model: `mls_door.py`, check `check_mls_door.py`; the crate's twin is `mls::vouch_door`, `mls::commit_door`, `mls::device_duty` and `mls::committer_duty`.

Four questions a host asks at the door of a group. Each is asked of the readings `mls` already has (`leaf_vouch_live`, `welcome_starts`, `branch_standing_from`, `key_package_served`,
`members_for_commit`, `seated_before`) and is worked out beside none of them: the vouch readings and the start readings were cut open so that this page and those readings share one
function each (`mls._refusals`, `mls._asks`, `mls._ask_answered`, `mls.leaves_before`).

## What the host states
The kernel reads no MLS bytes and compares none. The host states, as facts:
- of a presented vouch: that its presentation is well formed (the array's length 1, 8 or 32, the leaf key's width under the suite, one entry disclosed, and the leaf key not the signer's), and
  that the leaf key the LeafNode carries is the entry's (`leaf_is_entry`);
- of a Commit message or a Welcome: that the group id inside it is the id the row derives; that its suite is the row's; that its tree is the row's (a host that states no such fact
  states it true, and no refusal of the tree is read); that it is an external Commit (its sender is no leaf of the tree); the answer of the leaf's door for the leaf it carries
  (none, where the door reads each); that each Add's KeyPackage is byte for byte one the Commit cites;
- of a device: the Commits it applied; that it holds its seat; that its host asks to be added again; that it cannot follow its group's line; the leaves of the tree it holds.
The signature checks stay the host's (whether a vouch is signed by the member's device key; whether a Welcome opens).

## vouch_door (A67)
A presented vouch, a room, a leaf: the vouch read, or the FIRST refusal in the order the text names them. Read at an instant, or for a Commit at its own instant with the ends read
only where they are in its causal past.
- **D1** The refusals, in this order: `leaf_vouch_presentation_invalid`, `leaf_vouch_absent`, `leaf_vouch_ended`, `leaf_vouch_other_room`, `leaf_vouch_other_leaf`,
  `leaf_vouch_not_by_member`, `leaf_vouch_suite_retired`. The first six are the text's order; the stop is named last here (see Asked).
- **D2 Presentation.** The host's fact; a vouch row that states a `suite` other than 77 or 61517; and a vouch whose term is over the bound (`valid_until - valid_from` over
  `leaf_vouch_max_secs`, 2,592,000 s, read from the row alone; a term of exactly the bound stands). It is the first of the leaf's refusals (see Asked 8).
- **D3 Absent.** The vouch is not held, or is no vouch; or it states no `valid_from` or no `valid_until`; or the instant is before `valid_from`.
- **D4 Ended.** Its term is over at the instant (`valid_until <= t`); its device key is revoked or evicted; its signer withdrew it; or a later vouch of the device replaces it. What ends a vouch is listed and closed; the end of a seat in the room is not among them (Asked 4). At a Commit, only ends in the Commit's causal past count.
- **D5 Other room.** The vouch names another room than the door's.
- **D6 Other leaf.** The host states that the leaf key is not the entry's.
- **D7 Not by the member.** A node's key, a key the room seated as a machine under another name, a device that is not one of the member's keys, and a key of a person who holds no seat at the head the Commit names (the removal or resignation of the member; Asked 4).
- **D8 Retired.** The vouch states the suite 77, the release states a stop, and `valid_until` is after the stop. Nothing is read where no stop is stated.
All seven are read, and the first in the order is answered; one reading (`mls._refusals`) serves the door and the leaf's liveness, so a vouch is live exactly where it has no refusal.

## commit_door (D01, D02, D04, D42)
The facts of a Commit message (or, for the group id, of a Welcome): group id not the row's; suite not the row's; tree not the row's; external (the sender is no leaf: the sender check); the
leaf's door refuses a leaf it carries; an Add not cited. Ok, or the first in the order the text states the checks: the message against its row (group id, suite, tree, sender), then the
leaf's door (`leaf_vouch_presentation_invalid`, then the five), then the Adds. None of them has a token and none is a refusal at a door: the row is admitted, since only a member can
read `message`, and the member does not apply it. For that member the Commit does not stand. The kernel's own names are `mls_commit_group_not_the_rows`, `mls_commit_suite_not_the_rows`,
`mls_commit_tree_not_the_rows`, `mls_commit_external` and `mls_commit_add_not_cited`, listed in `evidence/crate_own_tokens.tsv` as owed by the text; a leaf's refusal is reported under
its own token (see Asked 5).

## device_duty (D22, D23, D24, D27)
A device's starts (`welcome_starts`, read with the ends of the senders' leaves) and what it holds; a list of duties, none where nothing is asked.
- **U1 wait** `("wait", start, id)`: the start's Commit names in `refs.prev` or `refs.further_prev` a row that is not held: the least such id. The Welcome is not refused.
- **U2 go** `("go", start)`: every such row is held and the device has not applied the start.
- **U3 hold** `("hold", start)`: the device applied the start and no row it signed acknowledges that Commit (the reading of "what acknowledges" of a reader's start): it places a KeyPackage row naming it
  before any other row in the room.
- **U4 ask** `("ask", why)`: the device holds its seat and one of three things holds: it applied a Commit whose tree lacks a leaf of its own that the Commit it extends held (`removed`), its host asks
  (`host`), it cannot follow its group's line (`line`: the host's fact, or the rows' where they show it, Asked 2), and no withdrawal of its own is unanswered.
- **U6 a Welcome over a held group** `welcome_over_group`: whether a device that holds a group applies a Welcome's group and so gives up the one it holds: exactly where the Welcome's Commit is a start for it (`welcome_starts`, the one reading of a start; Asked 1). `("applies", c)`, `("wait", c, id)` for a start that names a row not held, `("applied", c)` for a start already applied, `("keeps",)` where it is no start.
- **U5 asked** `("asked", id)`: a withdrawal of the device's own vouch that is not answered (the reading of "Asked" of a reader's start, read beside no cited Commit): it places no further one.

## committer_duty (D34, D35)
A device about to make a Commit, naming the roster heads `heads` and the rows `names`, at the instant `t`, over the tree it holds: `("wait", id)` for the least of those not held, or
- **C1 own** `commit` where its own leaf has a vouch in force at the Commit; `update` where its vouch has lapsed (its term is over) and nothing else ended it: it signs exactly the Update that replaces its
  leaf; `none` otherwise.
- **C2 removes** the leaves of the tree that are no leaf the Commit may carry (`leaves_before`: the reading of `members_for_commit` of a Commit that is not yet a row), the withdrawals of C4 named, and the old leaf of each device that asked (C4): the Commit removes the old leaf whatever vouch the device may since have.
- **C3 adds** each device that asked (C4) and holds its seat, with the KeyPackages of it that are fresh (Asked 6): held, served (`key_package_served`: no Commit has spent it), of the Commit's suite, and its leaf key stands under a vouch in force that is not the one withdrawn (the KeyPackage's fact `vouch`, a vouch of the device for the room, in force at the Commit's instant over the rows the Commit names with the KeyPackage); the committer picks one. A device with none is removed only, and there is no wait for one.
- **C4 cites** the withdrawals of a vouch for the room that are held, whose device holds its seat, and are not answered: the Commit names them under `refs.also.cites`.

## Quotations, CC 5.1 at `origin/rc26`
- A presentation: (D2)
- "The array's length is exactly 1, 8 or 32, padded with random digests, and a row of any other length is refused, `leaf_vouch_presentation_invalid`."
- "A leaf key whose width does not match its vouch's suite is refused, `leaf_vouch_presentation_invalid`."
- "A presentation discloses exactly one entry, and a row presented with none or with more than one is refused at that room's door, `leaf_vouch_presentation_invalid`."
- The door of a leaf: (D1 to D7)
- "Every Add, Update and Commit path checks every LeafNode a Commit carries against its vouch: the committer's, and each one the Commit adds or updates."
- "A path refuses a leaf whose vouch is absent, ended, for another room, for another leaf key, or under a key that is not the member's. The five refusals are named in that order: `leaf_vouch_absent`, `leaf_vouch_ended`, `leaf_vouch_other_room`, `leaf_vouch_other_leaf` and `leaf_vouch_not_by_member`. `leaf_vouch_presentation_invalid` is named before the five."
- "A withdrawal ends a vouch for this check only where it is in the causal past of the Commit being applied."
- "A vouch's term is half-open: it is in force at an instant `t` where `valid_from ≤ t < valid_until`. A vouch presented before its `valid_from` is refused `leaf_vouch_absent`, since no vouch is in force for that leaf at that instant."
- "A door recomputes from a group's id that the group is of the room the vouch names"
- "A lapsed leaf's signature is accepted on exactly an Update that replaces it, under a vouch that is in force."
- The stop: (D8)
- "A vouch for a 0x004D leaf whose `valid_until` is after the stop is refused, `leaf_vouch_suite_retired`. One that ends at the stop or before it stands until it ends."
- A Commit message: (commit_door)
- "A member's door makes these checks of the bytes in `message` before any group state changes. The group id inside `message` equals the id derived from the row's room and `mls.gen`, with its `call` for a call group"
- "The suite of `message` equals `mls.suite`."
- "Each Add in a Commit's `message` carries, byte for byte, the KeyPackage of an `mls:key_package` row the Commit cites. A member checks it, and a Commit with any other Add does not stand."
- "No family carries a GroupInfo, so no member rejoins by an external commit."
- What a committer removes: (C1, C2)
- "A Commit stands only where every leaf its tree carries has a vouch in force at the Commit's instant. So a committer MUST remove, in the Commit it places, every leaf whose vouch has ended."
- "A vouch has ended for that Commit where its term is over at the Commit's instant, or where its withdrawal is anywhere in the Commit's causal past."
- "A committer that will not remove such a leaf does not name the row that brings the end into its Commit's past."
- "A device renews its own lapsed leaf by an Update: it places the new vouch first, and that vouch's term covers the Update's instant."
- Asking to be added again: (U4, C3, C4)
- "A device asks where it holds its seat and one of three things holds: it has applied a Commit that removes its leaf, its host asks, or it cannot follow its group's line."
- "A device MUST NOT hold more than one unanswered withdrawal for a group."
- "The next committer names the withdrawal, removes the old leaf and Adds the device from that KeyPackage in the one Commit. A committer that holds the withdrawal and no fresh KeyPackage of the device removes the leaf only. A committer SHOULD NOT Add a device that has signed a Commit of that group unless it holds that device's withdrawal. A Commit that Adds such a device without naming its withdrawal still stands, and it gives that device no start."
- A reader's start: (U1, U3, U5)
- "A device applies a Welcome's group only once it holds each row the cited Commit names in `refs.prev` and `refs.further_prev`. The device waits to apply, and the Welcome is not refused."
- "A device that takes a start MUST place a KeyPackage row naming that Commit before it sends any other row in the room. It keeps a record that it owes the row until the row is placed. A row the device signs that acknowledges that Commit serves as that row does."
- "An ask is answered where a Commit, Welcome or KeyPackage row the reader signed has it in its causal past. It is answered too where a Commit naming a KeyPackage row of the reader has it in its past."

## Asked
1. **Replacing a held group.** "CC 5.1 says a Welcome that counts makes its Commit a start in four cases. It does not say when a device that already holds a group of that room applies the Welcome and gives up the group it holds. Edge applies it only if the host asks to be added again, or the group is stranded, or the device is no longer a member of it. Is that the rule, and what is 'stranded'?" (EDGE_PATH.md line D23.) Derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it (#328). The rule is the four cases of "A reader's start", and no other: a device gives up the group it holds for a Welcome's group exactly where the Welcome's Commit is a start for it, and a member a Welcome names without its asking reads the group as it did. The three reasons a device asks are "it has applied a Commit that removes its leaf, its host asks, or it cannot follow its group's line"; each makes the device place an ask, and the unanswered ask is what makes the Commit a start. Built: `welcome_over_group` asks `welcome_starts` and nothing else (U6).
2. **The line.** "CC 5.1 says a device asks where 'it cannot follow its group's line'. Which rows does a device read to know it cannot, and is it the case that a listed Commit names in `refs.further_prev` a Commit the device applied and in `refs.prev` one it did not, and the device cannot apply that line itself (EDGE_PATH.md line D27)?" Derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it (#328). The rows show it where a Commit that stands names under `refs.further_prev` a Commit the device applied, or one with it in its chain, and under `refs.prev` one the device did not apply and that does not have it in its chain (a chain is by `refs.prev` and `refs.further_prev`). The other ways a device cannot follow, such as lost state or a message it cannot open, are no rows: there the host states `cannot_follow`, as before. Built: the kernel answers `("ask", "line")` from the rows where they show it, and from the host's fact for the rest.
3. **The stop against the five.** "CC 5.1 names the five refusals in order and names `leaf_vouch_suite_retired` under the stop. Is a vouch for a 0x004D leaf that ends after the stop refused `leaf_vouch_suite_retired` before or after the five, when more than one holds?" Answered as built, 2027-01-02 (CIRISConstitution#338; the steward may overturn it, #328). After (the stop stays after the five).
4. **A member who is not seated.** "Which of the five refusals is a leaf whose vouch's member is no longer seated in the room (removed, or resigned), where the vouch's own term runs on?" Derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it (#328). `leaf_vouch_not_by_member`. What ends a vouch is listed and closed: its term, its withdrawal in the Commit's past, and "the removal or revocation of a device's key". The end of a seat in the room is not among them; a key of a person who holds no seat at the head the Commit names is "a key that is not the member's". Before this the answer was `leaf_vouch_ended`. Cases whose answer changed: "a vouch of a member who was removed" is `leaf_vouch_not_by_member` (it was `leaf_vouch_ended`); where the term is over, the vouch is withdrawn, or it has not begun, the earlier name in the order is still the one named.
5. **The Commit refusals.** Derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it (#328). None of the three checks (an external Commit; the
   group id inside `message`; an Add's KeyPackage) has a token, and none is a refusal at a door: the row is admitted, and the member does not apply it, so that for that member the Commit
   does not stand, with no token. The text gives no order between these checks and the six leaf-vouch names, and the outcome is the same in any order; where the kernel reports one reason it
   takes the order the text states them in: the checks of `message` against its row (group id, suite, tree, sender), then the leaf's door, then the Adds. An external Commit is one whose
   sender is no leaf, and it fails the sender check. Names for the reasons are the kernel's own until the text has them.
6. **A fresh KeyPackage and the window.** "CC 5.1 says a committer that holds the withdrawal and no fresh KeyPackage of the device removes the leaf only. Is a KeyPackage fresh where it is held, served and states the Commit's suite, and is there a wait for one (Edge states a coalescing window)?" Derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it (#328). As built, with two conditions the text adds: no Commit has spent it (already the reading of `key_package_served`, and now a case), and its leaf key stands under a vouch in force that is not the one withdrawn. There is no wait: "A committer that holds the withdrawal and no fresh KeyPackage of the device removes the leaf only." The exclusion of the withdrawn vouch is stated in the code but has no planted break of its own, and needs none: the Commit names every withdrawal it answers, so that vouch is ended in the rows the Commit names and fails the in-force reading first; a break of the exclusion alone changes no answer. Built: `committer_duty` reads the KeyPackage's `vouch` (a fact the host states; the default states none, so a KeyPackage with none is not fresh). The old leaf of a device that asked is removed in the one Commit, whatever vouch the device may since have (C2). Cases whose answer changed: the adds cases now carry a vouch for their KeyPackage.
7. **More than one withdrawal answered.** "A withdrawal is answered where a Commit, Welcome or KeyPackage row the reader signed has it in its causal past. Is a KeyPackage row a device places BEFORE its withdrawal (as 'a fresh vouch and a fresh KeyPackage, then the withdrawal' orders them) the same as one placed after, when it is read?" Answered as built, 2027-01-02 (CIRISConstitution#338; the steward may overturn it, #328). Built as the text reads: only a row that has the withdrawal in its causal past answers; a KeyPackage placed before the withdrawal does not answer it.

## Planted breaks
Each is in `mls_door.MUT` (listed there), and `check_mls_door.py` fails on each.

## Cases
`check_mls_door.py`: 102 cases over the room of `check_mls_ended.py`, each in both arrival orders: the seven refusals one by one and in every pair of the order; a vouch at a Commit; the facts of a Commit
message and their order (group id, suite, tree, sender, the leaf's door, the Adds); a term over the bound; a device's start that goes, waits, holds and asks (and asks for its line from the rows); a Welcome over a held group; a committer with nothing to do, with a member removed, with a withdrawal (with and without a KeyPackage, spent and answered), and with its own
leaf lapsed, withdrawn and in force.
8. **A term over 30 days.** Derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it (#328). The text names no token for a vouch whose term is
   over `leaf_vouch_max_secs`. The bound is read from the row alone (`valid_from`, `valid_until`), at the door where the row is admitted, and the text's one name for a vouch that is wrongly
   made is `leaf_vouch_presentation_invalid`, so that is the name taken: such a vouch is refused under it, first among the leaf's refusals. A name of its own is owed.
