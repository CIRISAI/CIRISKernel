# The moderator election and the lock, as the rules now state them

This is the reference the Rust kernel is built from. It states every rule of the election and of the lock in plain words,
each with the sentence it rests on, and then the table of cases with the answer derived by hand from those sentences
before any of the model was run. `seat.py` (the section "the moderator election"), `election_worlds.py`,
`check_election.py` and `check_election_close.py` carry it out; `check_election.py` reads every case below, in every
arrival order of its rows, and each rule has a planted break that a case catches.

The text is the Constitution at `c44b7c16`: CC 4.5.13 ("The moderator election", "One result on every node", "The floor in
a small room", "Ranked choice is one count", "The clock of a window"), CC 4.5.4 rule 2, rule 3, "The authority set" and
"Named-moderator binding", and Part 3 (the rows `ballot:moderator`, `ballot:moderator_acceptance`,
`ballot:moderator_decline`, `window:{state}`). The rules author's own small model is
`formal/moderator_election/election_rows.py` (expected answers E1 to E9, eleven planted errors); the cases below include
each of them.

## The rows, as the model writes them

| Row | The model's row | Carries |
|---|---|---|
| ballot | kind `ballot` | `of` the election id, `ranking` best first, signer |
| decline | kind `decline` | `of` the election id, signer |
| acceptance | an offer of `moderate`, conf `group`, policy `moderator_election` | `of` the election id, `head` the roster it names (`refs.head`), `set` the ids of the rows counted (the digest's stand-in), `to` and signer the winner; its names hold its set, so it waits for it |
| window held | kind `ewin` (`window:held`) | `eid`, `cand` (none for the ballot window, the candidate for a grace), `at` the signer's own instant |
| window landed | kind `eland` (`window:landed`) | `held` the id of its held row, `at` the signer's own instant |

The election id is the tuple `("election", room, tips)`, not a hash. `tips` is the sorted ids of the latest seating rows that
count, or `()` for a room never seated (the genesis of the roster). The caller hashes it; the kernel never does.

## The rules

R1. **Nothing opens an election.** "Nothing signed opens an election, since a seat that reaches the end its own row states has
no row of its ending. So the election is **named by what every node holds**." There is no `election_open` row, act or policy
row. A room with no duty holder is locked (R26) and the ballot is open to every member.

R2. **The id.** "Its id is the digest of the community id and of the latest seating rows in order of id or, for a room never
yet seated, the genesis of the roster." The model writes `("election", room, tips)`: tips sorted by id, `()` for genesis.

R3. **A seating row** "is a row that seats a duty holder and counts: a founding record that names one, a conferral with its
acceptance, or an election's acceptance that stands." In the model: the founding row where it names a duty holder (its own
id); a counted or lone conferral of a duty that the holder accepted (the conferral's id); an acceptance that stands (R23).

R4. "An acceptance that lost to a larger set, or that ties, is no seating row."

R5. "The latest seating rows are those in no other seating row's causal past."

R6. "An id is read in the causal past of the row that names it." A ballot, decline or acceptance counts only where the id it
names is the id read in its own past.

R7. "A ballot names that id, and every ballot under it belongs to one election. An acceptance counts only ballots that name
its own id, so members who held different seating rows vote again once they hold the same ones." And, Part 3: "A ballot
naming an unknown election id or a non-member is kept and not counted; a late ballot is stored, never refused, and is void
only against the seating that wins."

R8. "A member leaving while the room is locked therefore changes nothing about the election (a resignation is the member's
own act and a lock traps nobody; nothing is admitted or removed)." A leaving, a ballot, a decline, a window row or a losing
acceptance never moves the id; a new seating does; the order of arrival does not.

R9. **One ballot a person.** "There is **one ballot per person** however many keys they hold, folded exactly as a vote is. A
person's agreeing ballots are one ballot. Disagreeing ballots neither withdrawn are no ballot until a withdrawal leaves one,
and no instant decides." A ballot its own signer withdrew is none; a withdrawal by any other key withdraws nothing; a
withdrawal of a withdrawal revives nothing.

R10. **Up to three ranks.** "Each person ranks **up to three**." The text does not say what a fourth does; the model keeps
what the kernel does today: a ballot ranking more than three is void, the whole ballot. (A question for CC, below.)

R11. **Instant runoff.** "The count is **instant runoff**, the weakest standing candidate eliminated in turn, until one
remains. A tie seats nobody, and the count runs again over the ballots then held." And: "While no option holds more than
half of the ballots still counting, the weakest standing option is eliminated ... A ballot with no standing choice left
stops counting. A tie for weakest goes against the option later in the choice's declared order. An election declares no
order, so a tie there seats nobody."

R12. **The floor.** "The floor of two voices applies." "The floor in a small room is the smaller of two voices and the size
of the electorate, so a room of one elects itself by its own ballot." The size is the electorate of R13, whatever the count
strikes later: a decline does not lower it.

R13. **The electorate.** "The acceptance names the roster in `refs.head`. The electorate is the persons that roster seats,
less each whose resignation is in the acceptance's set. A ballot of any other person counts for nothing." The roster is read
at the head the acceptance names, as persons (an agent is no voice and no candidate).

R14. **A person who left.** "A person who left is struck from every ranking, and the ballot that ranked them is kept." The
leaver is no candidate and no voice. The model strikes, in the same way, a name that is no member of the roster: the text is
silent on a ballot that ranks a non-member (a question for CC, below).

R15. **The acceptance binds the set.** "the winner's acceptance row binds the ballot set it was seated on ... The set covers
every ballot, withdrawal, decline and resignation row of the election in the acceptance's causal past, so the count over it
is reproducible. An acceptance whose set leaves such a row out concludes nothing." The model checks the set equals exactly
those rows. A resignation row of the election is a member's own end of its stay, by a person the roster at the head seats.

R16. "An acceptance waits until the node holds that set." (Part 3: "It waits until the node holds that set.") The acceptance
names its set, so it is not read until every row of it is held.

R17. "So does an acceptance that has a standing acceptance of its election in its causal past." It concludes nothing.

R18. **The two clocks.** "The 24 h ballot window and each candidate's grace close by two rows of `window:{state}`, signed by
one member of the roster the election names. They are a held row, naming the election id where an opener would stand and for
a grace the candidate, and a landing that names that held row." The window has run when the landing's instant less the held
row's is at least the window's length, "both instants are one signer's own, and no node's clock is read" ("The clock of a
window"). An instant missing: not run. The held row and the landing are by the same member of the roster at the head.

R19. "An acceptance is not counted unless the count over exactly that set yields the signer, the set meets the floor, and the
node holds the landing that closes the ballot window."

R20. **Passed over.** "A candidate is passed over only by a held landing that closes that candidate's grace, and an acceptance
concurrent with that landing is counted with it (the clock of a window, below)." And: "An answer concurrent with a landing is
counted again with it, and an answer that has the landing in its past counts for nothing." So a candidate is passed over by a
held landing of its grace unless the candidate has an acceptance that does not have that landing in its past (concurrent with
it, or before it); an acceptance with that landing in its past counts for nothing.

R21. **The grace.** "The grace is the policy member `election_grace_secs`, and it reads 86,400 seconds where the policy names
none." The ballot window is 24 hours (86,400 seconds).

R22. **A decline.** "A decline is the candidate's own signed row, `ballot:moderator_decline`, and it stands for that election:
no withdrawal of it counts. A decline in the set an acceptance was counted over strikes its signer as a candidate, and that
signer's ballot still counts. A candidate passed over is struck in the same way. A decline concurrent with its signer's own
acceptance seats nobody. A decline that has that acceptance in its causal past concludes nothing, and the holder leaves the
duty by ending the seat." The decline of one who had declined, or was passed over, strikes the name again and changes
nothing. Where a struck candidate was not the winner the model re-runs the count with the name struck (the rules author's
model does the same); the text says "the first in the set's runoff order who has not declined", which is the same where the
struck are the first in order and may differ otherwise (a question for CC, below).

R23. **Which acceptance stands.** "Among the valid acceptances a node holds, the one counted over the larger set stands, a
larger set being a count. Two acceptances over different sets of equal size are a tie, and neither seats anyone. The tie ends
when the node holds an acceptance counted over the union of the two sets." Equal sets are one set: acceptances over one set
by one winner are one seat.

R24. **Nothing is unseated by arrival.** "The seat is a function of the rows held and never of their arrival ... a node never
unseats on arrival order alone, and every node holding the same rows seats the same moderator." "A node stores every ballot
and acceptance it receives rather than refusing a late one."

R25. **The seat.** The winner is a member (it is on the roster at the head). The count reads no age row and no guardian's binding, and
the lock neither (CC 4.5.13, ruled at pin rc24 53f85465): a member in a minor band is barred at their own node, which signs no
acceptance for them; they may decline; the members may recall. So `cands` is the electorate. The host's client offers no acceptance to a
person whose own band is minor (ADOPTING). (An earlier reading, that a minor or a person with no accountable root is struck as a
candidate from facts the caller states, is withdrawn.)

R26. **The lock.** "A community with no duty holder left **locks**: read-only to everyone, since nobody can moderate." CC
4.5.4: "When a community has no duty holder left, because the last holder's seat ends (`withdraws` ..., the members' recall, or
the end the seat's own row states ...) or because its last holder left, the community locks and elects." A community is
locked in the causal past of a row where no person holds a duty over it there (an agent holds no duty as a person); and, from
the founding, where the founding record seats nobody ("from the founding if the founding record seats nobody").
While another duty holder remains, "a vacant seat is conferred under line (iv), and the community does not lock."

R27. **What a locked room does.** "Members may read, and nobody may post, admit or act until a moderator is seated." The rows
a locked room still takes are in ONE table (`LOCK_TABLE` in `seat.py`), marked **awaiting CC, 2026-12-25**: the election's
own rows (ballot, decline, acceptance, window rows), a resignation, a person's withdrawal of their own row. An admission, a
removal, a conferral or end of a duty by a count, and any other counted act over the room conclude nothing. "A locked
community issues no licence and confers no `license` seat." The lock is read in the causal past of the row it stops.

R28. **Only communities.** Families, self rosters, voices, infrastructure rooms and affiliations have no such election and no
lock: the model reads the lock only where the room is a community (`kind_of` says `community`), and every other kind keeps what
it does today. The text names the affiliation: "an affiliation with no officer is dissolved (CC 4.4.3.12)", never locked.

## The changes an election is read over (CIRISKernel#245)

The sentences it rests on, as the rules above quote them (CC 4.5.13, "One result on every node"): the election "is **named by what every node holds**", and "every node holding the same rows seats the same moderator". (Both checked word for word against `v1.0-rc26` at the release.)

**RV1. One set of changes.** What `election_now` answers (its heads, its seating rows, its id, its set, its cites and the lock itself) is read over the changes the room's roster takes for every reader: the concluded rows less the changes void by their own past (`void_changes`: self-forked, and built on a void change unless rescued), and less nothing of a reader's line. A reader's line decides nothing about an election (`_alike`); a void by the rows' own past is the same for every reader, so it is not a reader's.
**RV2. One function.** `seat.taken(rows)` gives that set. `election_now`, `election_id`, `no_duty_holder` (the lock) and `acceptance_view` (the seats' own reading of an acceptance) all ask it; `check_one_reading.py` and `tests/one_reading.rs` fail where an election answer is read over the concluded rows directly.
**RV3. The property.** Where `election_now` answers `open` with a winner and the close is there (`early`, or a landing), the acceptance built exactly from the answer (1) concludes, (2) is taken by the seats: the winner holds the duty, for every reader, (3) after it `election_now` answers `not_locked` and the room has a holder. `check_election_void.py` runs it over the scene of the report, two moderators who each sign a change at once (one voice each side: neither is void by the T rule, and the acceptance names both and stands), a change over a void head that is rescued, a change over a void head built by the void side's voices, a void seating row, and every pair and triple of changes over the heads of a small room.
**Stored rows.** An acceptance stored with a void head stays set aside, as before: the seats read it so, and `election_now` now never tells a winner to build one.
**A reader's line.** What a reader with a line of its own reads of an acceptance is the next section.
Plants: `now_over_concluded`, `id_over_concluded`, `view_over_concluded`, `taken_void_unread` (the lock reads `seats_of(taken(P))` whose seats drop the same changes, so that place alone changes no answer). Crate: `seat::taken` and its plants in `tools/kernel_crate_plants.sh`.

## An acceptance on a reader's line (the Constitution's answer of 2027-01-02)

The question asked after 0.22.2: does a reader's own line decide whether an election's acceptance counts for it? The answer, in the Constitution's words (given to this lane by the coordinator, who checked each against its text; the last is the sentence of the coming pin, rc27):

- "the line decides which heads count, never whether the acceptance does".
- CC 2.7.8: "A head the reader holds void is no counted version there, so the count is over the rest".
- CC 4.5.13 (rc27): "A head of that roster that a reader holds void is no counted version for that reader, and the roster is read on the rest".
- CC 2.7.9: "A reader's own acknowledged head closes older heads for that reader only".
- CC 4.5.13: "A ballot of any other person counts for nothing".

**RL1. Read on the rest.** A reader reads an acceptance on the heads it names that the reader does not hold void. The roster is the one at those heads. Each ballot's standing is read there: a ballot of a person who is no member at the heads left counts for nothing. The set, the id, the lock and the close are read as for every reader.
**RL2. Two cases set it aside, and no other.** (1) Every head it names is void for that reader: there is no roster left and no count. (2) The count over its set, read on the heads that are left, does not give its signer (another key, or nobody, or the floor is not met). The second is that reader's own residual.
**RL3. Every other reader is untouched.** A reader with no line, and a reader whose line holds none of the named heads void, read the acceptance as before.
**RL4. Not a reader's void.** A head void by its own past (`void_changes`: the same for every reader) is not read so here: an acceptance stored with such a head stays set aside, as RV says. `election_now` never tells a winner to name one. Whether the sentence of rc27 reaches that head too is a question for the re-pin, not built here.

**What 0.22.2 read, and what changes.** Until 0.22.2 a counted act counted for a reader only where every counted act among the heads it names counted for that reader, and an acceptance was such an act: one head held void set the whole acceptance aside, so for that reader the winner held nothing, though for every other reader it held the duty. Now the acceptance is read on the rest, and it is set aside only in the two cases.

**The worked case** (the Constitution's; `check_election_void.py`, `LINE_CASES`). A room of A, B and C, with A and B its moderators. k1 admits D and k2 admits E, both over the founding row; k3 admits F over k1. F cosigns k3, so F's line holds k2 void: k2's head is strictly behind k3's. Both moderators lay the duty down, everyone votes C, and C's acceptance names k2 and k3. For F the roster the acceptance names is k3's: A, B, C, D and F. E is no member there, so E's ballot counts for nothing. The count over the set still gives C and the floor is met: F reads C as the moderator, as every other reader does. Until 0.22.2 F read no moderator.

**Case 2** (same room). A, B and E vote B, C and D vote C, F votes F: B wins with three of six. For F, E is no member; B and C have two each and nobody is given: the acceptance is set aside for F alone. Every other reader reads B. Where D votes B instead, B wins without E's ballot too, and F reads B.

**Case 1.** No rows of the model make every named head void for a reader while the acceptance stands for another (a reader's own line is a change of the room, and a newest change built on it is void for that reader only through a second head, which only a merge names, and a merge is judged by its own heads). The case is pinned at the function: `acceptance_on_rest` with every named head stated void answers no.

**The six rooms of 0.22.2.** `k1:AB@g k2:ABC@g k3:ABC@k1`, `k1:AB@g k2:ABC@k1 k3:ABC@g`, `k1:ABC@g k2:AB@g k3:ABC@k2`, `k1:ABC@g k2:ABC@g k3:ABC@k1`, `k1:ABC@g k2:ABC@g k3:ABC@k2`, `k1:ABC@g k2:ABC@k1 k3:ABC@g`. In each, one head is void for one reader and every ballot is for one candidate, so neither case holds: all six now seat the winner for every reader.

**One reading.** `seat.acceptance_view` reads an acceptance on the heads it names that are among the rows it is handed; a caller that reads for a reader leaves that reader's void changes out (`election_standing`, and `seat.acceptance_on_rest`, which the line asks through `checkpoint.ON_REST` so that the acceptance itself is not held void for a void head). Both ask the acceptance's own rule (`election_count`, `_valid_acceptance`); neither counts a second time.
Plants: `acceptance_any_void_head` (the reading of 0.22.2), `acceptance_rest_every_head` (the roster read on every named head), `acceptance_rest_unasked` (case 2 not asked), `acceptance_all_void_seats` (case 1 not asked).

## Reading in a causal past (the one design choice the text leaves to the model)

Two readings are made in the causal past of a row, never over the rows a node holds: the election id (R6) and the lock (R26).
Both need to know which acceptances stand there. An acceptance stands only where its landing of the ballot window is held
(R19), so in a past it stands only if the landing is in that past. A row of the next election (a ballot, an acceptance) and a
row written after a seating (an admission, a removal, a withdrawal of the seat) therefore names the landing of the acceptance it
relies on, as the node that wrote it, holding the landing, would. A ballot that names an id built on an acceptance without that
landing in its past reads the older id, and counts for nothing in the next election (Q11). A reading of the seats at a head
or on a line of such a row carries the window rows its reading row holds (`_windows_beside`, `Seats._tip_rows`), since the
landing is not in the past of the acceptance it closes. Everything else in R19 to R23 is read over the rows held.

The lock's one switch is the law's `lock` (`seat.LAW_LOCK`; the crate's `SeatLaw::lock`), and its default is the text's: a community
with no duty holder is locked, from its founding where the founding record seats nobody (R26). Only `not_read` leaves the lock out, and a
check of other rules that uses it states so.

## What the model does not have a fact for

* None: the count reads no age row, no binding and no instant. A seat whose row states an end that has passed stays until a landing closes it, which is no part of this release (case H06).
* The `election_grace_secs` policy member is read from the room's founding row where it is stated (R21).
* `duty_seat:end` (the row of CC 4.5.13 that ends one duty seat by a count) is read as a counted `unseat` of that duty: `check_acts.py` has its
  cases; the election's own cases end a seat by the recall and by the holder's withdrawal.

## Questions for the rules author

* **Q1 (R3).** A conferral's seating row: the model names the conferral's own id. "A conferral with its acceptance" may mean
  the acceptance row. The id of the room's election changes with the answer.
* **Q2 (R10).** What does a ballot ranking four do: void whole (as the kernel does today), or its first three count?
* **Q3 (R14).** A ballot that ranks a name that is no member of the roster (never one who left): kept with the name struck (the
  model, as the rules author's model does), or void?
* **Q4 (R22).** A decline by a candidate who was not the count's winner: does the count run again with the name struck (the
  model), or is the winner still the first in runoff order who has not declined? The two differ when striking a name moves
  ballots that were not decisive.
* **Q6 (R26).** "Read by causal past, at the head a row stands on": the model reads the lock over the whole causal past of the
  row. A lay-down is not a counted change, so a row that names an older head would not see it if the lock were read at that
  head alone.
* **Q7 (R13).** An acceptance names the roster in `refs.head`, which must be the newest counted changes in its past (H1). A
  person admitted before the lock is therefore on the roster even if admitted after the last holder's lay-down began to
  travel; the model reads exactly that. Say if the electorate is meant to be older.
* **Q8 (R19).** Is a ballot that has the ballot window's landing in its own past void ("an answer that has the landing in its
  past counts for nothing"), or is it counted, as "the ballot stays open until a seating lands" says? The model counts it.
* **Q9 (R27).** The exact list of rows the lock stops; awaiting CC, 2026-12-25.
* **Q10 (R1).** May a ballot cast while a duty holder still holds count in the election that follows the holder's end (the id
  is the same until a new seating row)? The model counts it: nothing opens an election, and the acceptance is valid only where
  the room is locked in its past.
* **Q15 (R11).** The kernel's count (CIRISConstitution#241 E1) takes the options with no first choice out together before it
  looks for the weakest; the text, and the rules author's model, say a tie for weakest seats nobody, which seats nobody at
  once whenever two members have no first choice and no option has a majority (every member is a candidate, so that is the
  usual case in a room of five). The model keeps the kernel's count (A12; `check_ranked.py`). Which is the rule?
* **Q11 (R6, R19).** The id and the lock are read in the naming row's causal past, and an acceptance counts only where the
  node holds the ballot window's landing. So an acceptance is a seating row in a past only with its landing in that past. Is
  that the reading (the model), or is a seating row any acceptance of the past that stands for the node?
* **Q12 (R6, R7).** Two acceptances under two ids (members who held different seating rows) both stand for a node that holds
  them both: the model seats both winners (G10). Is a second moderator from a second id intended, or does the later reading
  supersede the earlier?
* **Q13 (R26).** "From the founding if the founding record seats nobody": the model locks a member-only community at its
  founding, so its admissions and removals conclude nothing. Many existing check worlds are such rooms; the report lists
  what moved. The law's `lock` switches the reading.
* **Q14 (R26).** The revocation of the last holder's key: the text names no end of the seat in it, and the model reads none
  (H07, as shipped). Say if a revoked key's duty seat is ended.

## The cases, each derived by hand from the sentences above

Notation. **Wn** is a room of n persons A, B, ... founded with A the one holder of `moderate`; **lm** is A laying `moderate`
down, so the room is locked. **E0** is the id of its first election, `("election", "g", ("g",))` (the founding row seats a
duty holder, so it is the one seating row). **bK** is K's ballot, `K>XY` ranks X then Y, **acc(K; S)** is K's acceptance over
the rows S with head `g`, and every case that seats someone has the ballot window held and landed by A (instants 0 and
86,400) unless it says otherwise. "K seated" is K holding `moderate` at the end; the answers are for every key named. Each
case is read in every arrival order of its rows (up to six rows above the first, all orders; more, forty fixed shuffles),
and a missing row always waits and never seats (see "The orders and the waits" below).

### A. The count and the floor (R11, R12; E1, E5)

| id | world | answer | sentence |
|---|---|---|---|
| A01 | W1; bA `A>A`; acc(A; bA) | A seated | R12: "a room of one elects itself by its own ballot" (E1) |
| A02 | W1; no ballot; acc(A; none) | A not seated | R12, R19: no ballot, the floor of one is not met |
| A03 | W2; bB `B>B` only; acc(B; bB) | B not seated | R12: the floor is min(2, 2) = 2 and there is one ballot (E5) |
| A04 | W2; bA `A>B`, bB `B>B`; acc(B; bA,bB) | B seated | R12, R11: two ballots meet the floor; B has both |
| A05 | W2; bA `A>A`, bB `B>B`; acc(A) and acc(B) over both | A, B not seated | R11: a tie for weakest seats nobody |
| A06 | W3; bB `B>B`, bC `C>B`; acc(B; bB,bC) | B seated | R12: min(2, 3) = 2 ballots, B has both |
| A07 | W3; bB `B>B` only; acc(B; bB) | B not seated | R12: one ballot, the floor is two (E5) |
| A08 | W3; bA `A>B`, bB `B>C`, bC `C>C`; acc(C) and acc(B) over the three | C seated, B not | R11, R19: first choices B 1, C 2 of 3: C; B's acceptance is not the count's yield |
| A09 | W5; H5 = bA `A>B`, bB `B>B`, bC `C>C`, bD `D>C`, bE `E>C`; acc(C; H5) and acc(B; H5) | C seated, B not | R11: C has 3 of 5; B's acceptance is not the yield |
| A10 | W5; as A09 but bD ranks four, `D>CABE`; acc(C) and acc(B) over the five | C, B not seated | R10: a ballot ranking four is void whole; A, B, C, E leave B 2, C 2: a tie |
| A11 | W5; as A09 but bD `D>CAB` | C seated | R10: three ranks count: C has C, D, E |
| A12 | W5; bC `C>DB`, bD `D>C`, bE `E>C`, bB `B>AD`, bA `A>DA`; acc(D; the five) | D seated | R11 with the ruling E1 of CIRISConstitution#241 that the kernel's count carries: first choices D 2, C 2, A 1, B and E none; no majority of five, so B and E, with no ballot, go out together, then A (1), whose ballot passes to D: D 3. Read literally ("a tie for weakest seats nobody"), B and E tie for weakest at none and nobody is seated (Q15) |

### B. One ballot a person (R9, R7)

D has a second device key `d2` (a self roster of D that lists it); `d2` signs for D.

| id | world | answer | sentence |
|---|---|---|---|
| B01 | W5; A, B, C, E as H5; bD2 `d2>C` (D's device); acc(C) | C seated | R9: a device's ballot is its person's: C has C, D, E |
| B02 | as B01 with bD `D>C` and bD2 `d2>C` | C seated | R9: agreeing ballots are one ballot |
| B03 | as B01 with bD `D>C` and bD2 `d2>B` | C not seated | R9: disagreeing ballots, neither withdrawn, are no ballot: B 2, C 2, a tie |
| B04 | as B03, and `d2` withdraws bD2 (in the set) | C seated | R9: until a withdrawal leaves one: D's `D>C` stands, C 3 |
| B05 | W5; H5 but D withdraws bD and casts bD2 `D>B`; acc(B; all seven rows) | B seated | R9, R15: A, B, D rank B (3 of 5) |
| B06 | as B05 with D's withdrawal of its withdrawal | B seated | R9: a withdrawal of a withdrawal revives nothing |
| B07 | W5; H5 but E's ballot names another election; acc(C; bA..bD) | C, B not seated | R7: kept, not counted; A, B, C, D leave B 2, C 2 (E9) |
| B08 | as B07 with E's ballot in the acceptance's set | C not seated | R15: a set holding a row that is not of the election is not the set (the break "any id counts" would seat C: E9) |
| B09 | W5; a ballot of X, who is no member (no row seats X), `X>C`, with H5 less bE; acc(C; H5 rows less bE, bX) | C, B not seated | R13: a ballot of any other person counts for nothing: A, B, C, D leave B 2, C 2 |
| B10 | W5 where the room's count has admitted D's device `d2` as an agent before A laid the duty down; A, B, C, E as H5; bD2 `d2>C`; acc(C) | C not seated | R9, R13: a key the room has seated as a machine signs there as itself (KEY_KIND.md 5b; CC 4.5.4 "It is in no count and in no base of any count, whatever scope the count reads"): its ballot is no ballot of D: B 2, C 2, a tie |
| B11 | as B10 with bD `D>C` in place of bD2 | C seated | R9: D still votes under D's own key: C has C, D, E |
| B12 | as B11, the ballot window's two rows signed by `d2` | C not seated | R19: the window's rows are a member's; `d2` signs in this room as itself, so the window is not run |
| B13 | the room of B10; A, B, C rank D; acc(D); a decline signed by `d2`, concurrent with the acceptance | D seated | R22: the decline is no decline of D (signed by D it seats nobody) |

### C. The electorate and who left (R12, R13, R14, R15; E2, E3, E8)

| id | world | answer | sentence |
|---|---|---|---|
| C01 | W2; A resigns (rA, after lm); bB `B>B`; acc(B; bB, rA) | B seated | R13, R12: the electorate is B alone, the floor min(2, 1) = 1 (E2) |
| C02 | as C01 with the set leaving rA out | B not seated | R15: "leaves such a row out concludes nothing" (E8) |
| C03 | W2; A declines (dA); bA `A>AB`, bB `B>AB`; acc(B; bA, bB, dA) and acc(A; the same) | B seated, A not | R22, R12: A struck, A's ballot counts for B: 2 of 2 (E2); a decliner is struck as a candidate |
| C05 | W3; A declines (dA); bA `A>AB`, bB `B>B`, bC `C>CB`; acc(B; bA,bB,bC,dA) | B seated | R22: A's ballot still counts, passing to B: B 2, C 1 (a decliner's ballot is not dropped) |
| C06 | W5; E resigns (rE); bA `A>EB`, bB `B>B`, bC `C>C`, bD `D>C`, bE `E>C`; acc(C; five ballots, rE); acc(B; same) | C, B not seated | R14, R13: A's ballot is kept with E struck (B); E's own ballot counts nothing; B 2, C 2 tie (E3) |
| C07 | W5; E resigns; bA `A>B`, bB `B>B`, bC `C>B`, bD `D>C`, bE `E>C`; acc(B; five, rE) | B seated | R13: E's ballot counts nothing; B 3 of 4 |
| C08 | W5; E resigns; bA `A>E`, bB `B>E`, bC `C>E`, bD `D>C`; acc(C; four, rE) | C seated, E not | R14: the ballots that ranked E have no standing choice and stop counting; D's counts: C (the floor is four ballots) |
| C09 | W5; X admitted before lm (counted admission aX, head g); bA `A>X`, bB `B>X`, bX `X>X`, bC `C>C`, bD `D>C`; acc(X; five, head aX) | X seated | R13: the roster at the head the acceptance names seats X: X 3 of 5 |
| C10 | W5; a counted removal of E (rm, by B, C, D, head g) concurrent with lm; H5; acc(C; H5, head rm, names rm, lm) and acc(B; the same) | C, B not seated | R13: the roster at rm does not seat E, so bE counts nothing; B 2, C 2: a tie |

### D. Declines (R22; E4, E7)

| id | world | answer | sentence |
|---|---|---|---|
| D01 | W5; H5; C declines (dC); acc(B; H5, dC); acc(C; H5, dC) | B seated, C not | R22: C struck; C's ballot, D's and E's stop counting; A and B count: B 2 of 2 |
| D02 | W5; H5; acc(C; H5) stands; then C's decline dC with the acceptance in its past | C seated | R22: "concludes nothing" (E7) |
| D03 | W5; H5; acc(C; H5); C's decline dC concurrent with it (dC names lm only) | C, B not seated | R22: "A decline concurrent with its signer's own acceptance seats nobody" (E4) |
| D04 | W5; H5; C declines (dC), then withdraws the decline (wdC); acc(B; H5, dC, wdC); acc(C; H5, dC, wdC) | B seated, C not | R22: "no withdrawal of it counts" |
| D05 | as D01 with C's second decline dC2 in the set | B seated | R22: a second decline strikes the name again |
| D06 | W5; H5; all five decline; acc(C; H5, five declines) | nobody seated | R22, R11: every candidate struck: no option, no winner; the room stays locked |
| D07 | W5; H5; a decline of X (no member) in the set; acc(C; H5, dX) | C seated | R22: a decline counts only for a member of the roster |
| D08 | W5; H5 but B declines (dB), acc(C; H5, dB) | C seated | R22: B was not the winner: the count with B struck is still C's |
| D09 | W5; bA `A>B`, bB `B>B`, bC `C>CBA`, bD `D>ECB`, bE `E>ECD`; E declines (dE); acc(C; the five, dE) and acc(B; the same) | C seated, B not | R22 (Q4): first choices B 2, C 1, E 2: no majority; A and D, with none, go out together, then C (1), whose ballot passes to B: B 3, so B leads the count with E standing. With E struck, D's and E's ballots pass to C: C 3 of 5 over B 2. The model runs the count again with E struck: C. (Taking the first of the runoff order, B, who is not struck, would seat B.) |

### E. The windows and the grace (R18 to R21)

Cases E01 to E10 use W5 and H5 with acc(C; H5) and the window as written in the row; E11 to E19 add the grace of C and ask about B's acceptance (E11 to E19 name the grace landing in B's acceptance's past unless the row says no landing).

| id | world | answer | sentence |
|---|---|---|---|
| E01 | no window row | C not seated | R19: the node must hold the landing that closes the ballot window |
| E02 | landing at 86,400 | C seated | R18: "at least the window's length" |
| E03 | landing at 86,399 | C not seated | R18: the window has not run |
| E04 | the landing states no instant | C not seated | R18: an instant missing is not run |
| E05 | the held row states no instant | C not seated | R18 |
| E06 | held row by A, landing by B | C not seated | R18: "signed by one member" with that member's own two instants |
| E07 | held row and landing by X, who is no member | C not seated | R18: a member of the roster the election names |
| E08 | a held row, no landing | C not seated | R18: two rows |
| E09 | the window rows name another election id | C not seated | R18: "naming the election id" |
| E10 | two held rows: a landing at 100 on one and at 86,400 on the other | C seated | R18: the node holds the landing that closes |
| E11 | H5; the grace of C (held at 0, landed at 86,400, by A); acc(B; H5) | B seated, C not | R20: C is passed over by a held landing; B is the next: B 2 of 2 |
| E12 | as E11 with no landing of C's grace | B not seated | R20: "only by a held landing" |
| E13 | as E11 with the grace landed at 86,399 | B not seated | R20, R21 |
| E14 | as E11 with the grace of B (not C) landed | B not seated | R20: that candidate's grace |
| E15 | as E11 and C's own acceptance concurrent with the landing; acc(B), acc(C) | C seated, B not | R20: "an acceptance concurrent with that landing is counted with it" |
| E16 | as E11 and C's acceptance having the landing in its past; acc(B), acc(C) | B seated, C not | R20: "an answer that has the landing in its past counts for nothing" |
| E16b | as E11 with two acceptances of C, one with the landing in its past | that one does not stand, the other does | R20: the same, per acceptance |
| E17 | as E11 with the grace stated at 3,600 s (the founding record's `election_grace_secs`), landed at 3,600 | B seated | R21: the policy member |
| E18 | as E17 landed at 3,599 | B not seated | R21 |
| E19 | as E11 with the grace's held row by A and landing by B | B not seated | R18 |

### F. The set and which acceptance stands (R15, R16, R17, R23; E8)

| id | world | answer | sentence |
|---|---|---|---|
| F01 | W5; H5 where bD names bA (so bA is in the past of acc); acc(C; bB,bC,bD,bE) leaving bA out | C not seated | R15: a row of the election in its past is left out (E8) |
| F02 | W5; H5; B's decline dB in the acceptance's past but not its set; acc(C; H5) | C not seated | R15: a decline left out |
| F03 | W5; D withdraws bD (wD); acc(C; H5 without wD) with wD in its past | C not seated | R15: a withdrawal left out |
| F04 | W5; H5; acc(C; H5 and lm) | C not seated | R15: the set is exactly the rows of the election |
| F05 | W5; acc(C) names bD, and bD is not held | C not seated until bD arrives | R16: it waits for its set |
| F06 | W5; H5; a late ballot bF concurrent with acc(C; H5) | C seated | R7, R24: a late ballot is stored; it is no row of the set |
| F07 | W5; H5; D withdraws bD (wD) and ranks `D>B` (bD2); acc(C; H5) and acc(B; H5, wD, bD2), concurrent | B seated, C not | R23: the larger set (7 against 5) stands |
| F08 | W5; S1 = bA `A>B`, bB `B>B`; S2 = bC `C>C`, bD `D>C`; acc(B; S1) and acc(C; S2), concurrent | B, C not seated | R23: different sets of equal size are a tie |
| F09 | as F08 and acc(C; S1, S2, bE) over the union with bE `E>C` | C seated, B not | R23: an acceptance over the union ends the tie (C has C, D, E: 3 of 5) |
| F10 | W5; H5; acc(C; H5) stands; acc(B; H5) with acc(C) in its past | C seated, B not | R17: a standing acceptance of its election in its past |
| F11 | W5; H5; two acceptances by C over the same set | C seated | R23: equal sets are one seat |
| F12 | W5; H5; acc(C; H5) and acc(B; bA, bB) | C seated, B not | R23: an acceptance over a smaller set loses to the larger |

### G. The id, the seating rows, a second election (R2 to R8)

| id | world | answer | sentence |
|---|---|---|---|
| G01 | a room founded with members only (p1, p2, p3, no duty holder): ballots name the genesis id; bp1 `p1>p2`, bp3 `p3>p2`; acc(p2) | p2 seated | R26, R2: locked from the founding; the id is the roster's genesis |
| G02 | as G01 with the ballots naming `("election", "g", ("g",))` | p2 not seated | R2: a room never seated has the genesis id |
| G03 | W5; H5; acc(C; H5) seats C; C ends its seat (wC, withdraw of acc); ballots nA `A>D`, nB `B>D`, nD `D>D` naming `("election","g",("ec",))`; acc2(D; the three) | D seated | R2, R8: the second election is named by the seating row ec |
| G04 | as G03 with the three ballots still naming E0 | D not seated | R7: a ballot counts only for the id it names |
| G05 | as G03 with another acceptance eb(B; bA, bB) over a smaller set concurrent with ec, and the second election's ballots having both in their past | D seated | R4: a losing acceptance is no seating row; the id is still `("ec",)` |
| G06 | W5 with two holders A and B (both named at founding); lmA and lmB concurrent; acc(C; H5, names lmA, lmB) | C seated | R26: both seats ended in its past |
| G07 | as G06; acc(C; H5, names lmA only) | C not seated | R26: B still holds in its past: the room is not locked |
| G08 | W5; A, the lone holder, confers `review` on B (s1, B accepts), then A lays `moderate` down and B lays `review` down (lmA, lmB); C and D have s1 not in their past and vote under `("election","g",("g",))`; A, B, E vote under `("election","g",("s1",))`; acc(C; the C, D ballots) | C seated | R7: the C and D ballots name the id read in their past: that acceptance counts them |
| G09 | as G08; acc(B; the A, B, E ballots) alone | B seated | R7: the other id's ballots are not its set |
| G10 | as G08; both acceptances | both stand | R6, R7: each acceptance is read in its own past; the two ids are two elections (the report lists what a node holding both reads: the roster fold at two tips, not the election, decides who holds) |

### H. The last holder's seat ends (R26)

For each end, the acceptance names the end (so it is in its past); the control (the case id with an `x`, H01x to H06x) has the
end concurrent with the acceptance (not named), so the room is not locked in its past. C seated or not.

| id | end | answer with the end in its past | answer without | sentence |
|---|---|---|---|---|
| H01 | A lays `moderate` down | C seated | C not | R26: "the last holder's seat ends (`withdraws`)" |
| H02 | the members' recall of A | C seated | C not | R26: "the members' recall" |
| H03 | A resigns (its stay ends) | C seated | C not | R26: "or because its last holder left" |
| H04 | A leaves (its own withdrawal of its member seat) | C seated | C not | R26 |
| H05 | A is removed from the roster by a count (the window is B's: A is no member at the head) | C seated | C not | R26 and "a non-member holds no duty" |
| H06 | the end the seat's own row states has long passed | C not seated | C not | R26: a stated end does nothing until a landing closes it (SEAT_END.md closes it by a held row and a landing, and case S03 of `check_seat_end.py` is this case); no clock is read |
| H07 | A's key is revoked | C not seated (as shipped: a revoked key's seat is no row's end) | C not | R26: the text names no such end; open |

### I. The lock (R26, R27, R28)

| id | world | answer | sentence |
|---|---|---|---|
| I01 | W5, lm; a counted admission of X naming lm | X not a member | R27: nobody admits while locked |
| I02 | W5, lm; a counted admission of X concurrent with lm | X a member | R26: read by causal past: its past shows a holder |
| I03 | W5, lm; a counted removal of E naming lm | E still a member | R27 |
| I04 | W5, lm; E resigns naming lm | E not a member | R27: "a lock traps nobody" |
| I05 | two holders A and B; lmA only; admission of X naming lmA | X a member | R26: "While another duty holder remains ... the community does not lock" |
| I06 | two holders; both end concurrently; admission of X naming both | X not a member | R26 |
| I07 | a room of members only: admission of X naming the founding row | X not a member | R26: "from the founding if the founding record seats nobody" |
| I08 | as I07 with an election seating p2 (ec) and the admission naming ec | X a member | R27: "until a moderator is seated" |
| I09 | W5, lm; an admission of an agent AG naming lm | AG holds no agent seat | R27: nobody admits while locked (agents included) |

### J. The kinds of room (R28)

`room_locked` over the founding row alone: J01 a community with no duty holder is locked; J02 a community with a holder is not;
J03 a family, J04 a self roster, J05 a voice's roster of room keys, J06 an infrastructure community and J07 an affiliation with
no duty holder are never locked (R28).

### K. The seat (R25)

| id | world | answer | sentence |
|---|---|---|---|
| K04 | A09 with an agent AG on the roster whose ballot `AG>B` is in the set (counted, B would have 3 and C 3: a tie) | C seated | R13: an agent has no vote and is no candidate |

### L. A private room (voices)

A private room's members are voices, each with room keys; a row is signed by the voice, the room key signing in its name.

| id | world | answer | sentence |
|---|---|---|---|
| L01 | five voices vA to vE; H5 over voices; acc(vC; H5) | vC seated | R9: the voice is the voter |
| L02 | as L01 with vD's second room key ranking the other way | vC not seated | R9: a voice that says two things says nothing: B 2, C 2 |

### The orders and the waits

Every case above is also read in up to forty arrival orders of its rows (every order where there are six rows or fewer above
the first), and each must give the same answer. For every case in which an acceptance seats someone, each row of that
acceptance's past (and each of its window rows) is left out in turn: the acceptance then never seats (a missing row waits,
or the node does not hold the landing), and the same acceptance with the row restored seats.

### The planted breaks

Each plant is a string in `seat.MUT` that breaks one rule; a case must change its answer. `check_election.py` prints, for
each plant, the case that catches it. The plants are listed at the head of `check_election.py` with the rule each breaks.


## Later rulings (2026-12-25), as built

* **The lock's table is `data/lock_table.tsv`** (one row a family, branch kernel-next); `check_lock_classes.py` holds the model's
  classes (`seat.LOCK_TABLE`, `LOCK_FAMILY`) to it, `check_lock_worlds.py` reads ordinary roster worlds with a moderator (every
  answer equal) and without (as the table says). It replaces "awaiting CC" in R27. A stopped row concludes nothing, reason
  `community_locked`. Every acceptance of an admission, and a proposal of one, is stopped; a decline, a resignation, one's own
  withdrawal, reports and votes on them go on. A stopped row stays without effect after a seating; it is made again (I10 to I14).
* **`law.lock`** (`seat.LAW_LOCK`): "text" by default, from the founding where the founding seats nobody, no start instant; only
  "not_read" unlocks, and the old count worlds say so once at their top. The election reads only "no duty holder", never the lock.
* **R19, the early close** (`law.early_close`, `seat.LAW_EARLY`, "on" by default): "where the set holds, from every person of the
  electorate, one ballot that counts, the acceptance needs no landing of the ballot window"; the electorate is also read at the
  newest counted heads among the rows the reader holds (G14 to G18: a stale head cannot hide a voter).
* **The count of a poll** is `poll_count.py`, free of any row family.

## The nine points and the keyless person, as ruled and built (2026-12-25)

* **E1 stays** (options no counting ballot places first go out together), also in `poll_count.py`. **Struck and recounted** stays.
* **Who may not hold the duty** is no part of the count: it reads no age row and no binding (R25); `cands` is the electorate. No switch.
* **A ballot ranking more than three** is malformed at the door; if it reaches the count it is void. **A rank outside the
  electorate** is struck and the ballot kept; **an unknown election id**: kept, not counted.
* **A conferral's seating row** is the conferral's own row, and one only where its acceptance is held.
* **The acceptance rests on the landing it names** (in its own causal past) **or on the early close read in its own past**; one with
  neither concludes nothing (`election_count`), and the winner signs again naming the landing, the earlier one not blocking it
  (G15, G15b). The early close is also read at the reader's newest heads (layer 2, G14). A later row reads the seating in its own
  causal past (I15, I16, plant `early_past_unread`).
* **A person with no key that stands.** CC 4.5.4: "K's removal from C's roster ends it, and so does K's leaving"; CC 2.4.1.1: "only the
  key's own revocation ends its liveness". Whether a key stands is the kernel's one reading of a person's keys (`person_keys`, over the
  rows of the acceptance's causal past): a key seated in the person's own roster as it is read at those heads (removals, several
  heads), not revoked; a stranger's roster that lists a key, or a key offered and never accepted, adds nothing (H08c to H08e). The rows
  the acceptance names are the rows that show a person has none: the `revoke` rows of the person's keys and the removals (counted
  unseats of its roster's seats) in its past; the person's roster rows themselves are in the past of those. Those rows are rows of the
  acceptance's SET, as resignations are: a set that leaves one out concludes nothing (H08b), and a set that holds a revocation of a
  person who still has a standing key is not the set. On the wire both the landing and these rows are named under `refs.also.cites`; the
  landing is not in the set, the rows showing that a person has no standing key are; `refs.head` stays the room's roster only. A
  person whose rows are not in the past counts in the electorate even where the reader holds them (H07b; H08f: the election stands
  and when the row arrives A holds the duty beside B). Such a person is of no electorate, no candidate, and is not asked by the early
  close (H07a, H07e, H07f). For the lock: a duty holder whose key does not speak for a person over the past and which has no other key
  of its own that stands is no duty holder (`no_duty_holder`, `holder_stands`); a holder with another standing key still holds (H07c).
  A key that stands again later, or one the signer did not hold, unseats nobody: the seat A holds stands beside B's (H07d, ruled).
  Plants: `keyless_unread`, `holder_keys_unread`.

### Limits of "a key that stands" (as built, 2026-12-25)

* **A revocation of A's key by ANOTHER key of A's**, outside an eviction, is not read: the person then counts as having a key (the safe
  side). The way out: the roster evicts the key (a counted eviction is read, H08a).
* **A rotation** (CC 2.4.1.1, the ruling (1) on r114, `key_end.revocation_stands`): a revocation of a key is no end while a rotation of
  it stands, in the revocation's past or concurrent with it; a rotation with the revocation in ITS past concludes nothing (H09c, H09d,
  H09e). A person lives through the key she was rotated to (`key_end.successor`): a rotated-to key that is revoked leaves her none,
  naming both revocations (H09f); the roster's void of a rotation (a counted eviction of the rotated-to key citing it) gives the old key
  back (H09g). So a moderator who only changes her key is never keyless, the room never locks (H09, H09b); plants `rotation_ends_key`,
  `rotation_chain_unread`, and the key lane's `retired_key_revokes`. Where a host cannot tell a rotation from a revocation it must report
  the key as standing: an unstated fact about a key is "has a key".
