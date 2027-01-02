# An agent with several keys (rules page, draft 5: model and crate built; part 3 below)

Text: CIRISConstitution `rc25` `59a7f514`, CC 3.3.6 ("An agent in several places", "What an added key signs", "How an added key ends"), CC 2.6.1.7,
CC 2.4.1.1, and the wording on two agents settled on 2026-12-27. No clock and no arrival order: every answer is read from the rows held and
their pasts. The answers of the text's owner of 2026-12-27 are in; K13 is settled the same day. Model: `agent_keys.py`, checked by
`check_agent_keys.py`. Not in it yet: K3 and K12 (KEY_KIND.md's reading) and K11 (the seat lane's).

An agent is named by its first key, `A`. Its owner `O` adds a further key `K` by one row, the add.

## What adds a key
1. **K1 An add.** An `identity:occurrence` row adds `K` to `A` where all of these hold in the row's own past:
   its identity is `A` and its occurrence key is `K`; it states the class `agent`; `K` made its own verified statement over the same payload; it
   names an owner-binding of `A`, and that binding stands there; and the owner that binding names signed it, from any live device of that person.
   The binding may be of leaf `node` or `agent`. Besides:
   - the binding carries the agent's own cosign (`A`'s statement). A binding with the owner's statement only makes the add wait;
   - `A` is an agent's by its own word: a held record of it states `agent`, or it cosigned a binding of leaf `agent`. Where its own word states
     `node` alone the add fails, once every row it names is held with its statements; until then it waits;
   - the row names `A`'s first key record in `refs.head`.
2. **K2 What adds nothing.** A row a key of the agent authored, whatever class it states; a row with another class or none; a row without `K`'s
   statement; a row by anyone who is not the owner at that row. This holds for stored rows too: such a key is added when the owner adds it.
3. **K3 Kind is not membership.** `K`'s own statement over a row of class `agent` that names it makes `K` a machine's key, whoever authored the
   row (KEY_KIND.md gains this source). It types neither the author nor the identity, and it does not make `K` a key of `A`.
4. A row refutes nothing about a key that did not sign it.

## Whether a row counts as the agent's
5. **K4 The row.** A row `x` signed by `K` is `A`'s where an add of `K` to `A` is in the past of `x`, and `x` stands against every end held of
   (a) the add, (b) the owner-binding the add names, (c) the key `K`. `x` stands against an end where the end has `x` in its past, or names it, or
   a row that has it in its past, in `trusted_through`. An end in the past of `x`, or one concurrent with it that does not reach it, leaves `x`
   with no authority. No row the reader signed
   keeps `x` otherwise: whose a row is reads alike on every node.
6. **K5 The ends.** Of the add: the owner's `identity:occurrence_revocation` of `K` under `A`, one row, no window; and the end of the
   term the add states (`valid_until`), read as the binding's is. Of the binding: its withdrawal,
   its owner's revocation of it, a change of owner, and the instant it states for its own
   end (`delegation_valid_until`), read against the instant `x` states, and for "now" as the host says it has passed. Of the key: its own revocation and the end of its term.
   **The end of `A`'s first key is none of these.** `A` stays the agent's name, and its added keys speak for it while the binding stands.
   The binding stands on `A`'s cosign, though: an end of `A`'s first key that does not reach the binding ends the binding, as it ends every row of that
   key it does not reach. So whoever revokes an agent's first key names the binding (or a row that has it in its past) in `trusted_through`, or the
   added keys fall with it.
   An add falls also where the owner's device that signed it is ended and that end does not reach the add.
7. **K6 An add and an eviction** of one key with neither in the other's past: evicted. An add that has the eviction in its past is a new add: rows
   that have the new add in their past are read by it, and earlier rows by the add they stand on.
8. **K7 A change of owner** silences every added key. What `K` signed under the old add counts where it stands against the old binding's end. What it
   signed after that end and before the new owner's add never counts, also once the new owner has added it: a row is read by the adds in its own past.
9. **K8 Two agents.** A row that has adds of `K` to two agents in its past, both standing there, is neither's. An add that ended in the row's own
   past is not counted. A row that does not have the second add in its past is read by the first alone, a concurrent one included. The holder of
   `K` chooses what a row cites, so it can sign for one of two agents; the text accepts that limit.

## The answers
10. **K9 For a row:** counts for `A`; does not count; waits on row X, where a row that decides it is named and not held. Waiting is never counting.
11. **K10 For now:** `K` is live for `A` where an add of it stands against every end held of the add, the binding and the key, and no add to a second
    agent stands beside it. Only a live key is given content. The answer names every add that stands
    and that no other standing add of `K` to `A` has in its past, since the content keys are stated on the add; where there are several, all are named and
    none is picked. The terms (the add's, the binding's, the key record's) are read against one instant the caller hands in. The same is asked of `A`
    itself: its first key may be ended while its added keys go on. This asks about the rows held now, never about one row.
12. **K11 In a room that seats identities** a seat, a consent or a removal that names `A` reaches every key that signs as `A`. A removed agent speaks
    on through no other key. In a private room each room key of an agent is a voice of its own, admitted and removed by itself.
    **The consent of an agent is read for the agent a row's signer signs as at the row, never for the signing key** (CC 3.3.6, "What the key signs is the agent's wherever a rule
    asks whose a row is, and the key needs no owner-binding of its own"): `agent_consent.signs_as` asks `agent_counts`, and the seat, the owner, the grants, the revocations and the
    removal that `acts_under` reads are the agent's, on the seated path and as a deputy's. Where an added key signs, the agent's owner at the row is `agent_owner_at_row` (the binding
    that stands in the row's own past: K5). A key that is no added key at the row is read as itself. Checked by `check_agent_consent.py` (the added key's cases beside the first key's,
    `consent_by_signer`) and `check_agent_keys_rooms.py` (the deputy cases; the seat-layer cases again with the consent not asked, so that the consent does not mask a break of that layer).
    The plant `first_key_end_unread` (an end of the first key is not read for the binding) is caught by the duty cases whose binding is signed by the owner and cosigned by the first key (`obo`, as CC 2.6.1.4 writes it): where the first key itself signs the binding its statement is the signature, read once, so no case of that form can separate the plant.
13. **K12 An added key is an agent's** wherever a rule asks for the kind: in no count, no voter, no owner, no founder.

## Cases the check must hold
Persist's five, and the ones beside them:
- the first key is revoked and the binding stands: `K` goes on counting, and is live;
- a new owner: a row before the old binding's end and in its past counts; one concurrent with the end does not, unless the end names it; one signed
  after the end and before the new add never does; one that has the new add in its past does;
- evicted and added again: rows named in the eviction's `trusted_through` count, rows between do not, rows on the new add do;
- an add and an eviction, neither in the other's past: evicted;
- no class, another class, or the agent's own key as author: adds nothing, and `K`'s statement over class `agent` still types it;
- no statement by `K`: adds nothing and types nobody;
- two agents: both adds in the past, neither; one ended in the past, the other's; one add only in the past, that one's;
- the binding of leaf `node`: as `agent`;
- removed from a room by `A`'s name: a row of `K` there is out as a row of `A`'s first key is;
- each case in every order of the rows held.

- the add's own term: a row that states an instant at or after it does not count, and `K` is not live once the caller's instant has reached it;
- the first key ended, an added key live: `A`'s own key is not live, `K` is;
- the same owner withdraws the binding and binds the agent again: the old adds are ended, and each key is added again; a second live binding of the
  same owner with no end of the first changes nothing; the end of the binding at one placement ends the adds that name it and no other;
- the first key revoked with the binding in the revocation's reach: `K` counts; with the binding out of its reach: `K` does not;
- the two owners of K13, each arrangement.

**To tell hosts** (ADOPTING, when built): where the owner withdraws the binding and binds the agent again, every added key has to be added again, or the
agent's other places stop without a visible reason.

## Two owners (K13)
A key with standing bindings by two distinct owners has no owner (CC 2.4.1.1 rule 5). The case: somebody else holds `A`'s first key, cosigns with it a
binding `R` of their own over `A` beside the true owner's `T`, and adds a key of theirs under `R`.
- An add that has both bindings in its past, both standing there, adds nothing.
- That alone does not settle the case: the holder of the first key need not have `T` in the past of `R` or of the add. Then the add under `R` and the
  adds under `T` have the same shape, and no reading of the rows held tells them apart without a tie-break. Reading both as nothing would let that holder
  silence the true owner's keys.
- So this page reads each add by its own past, and the add under `R` counts until the repair. Until then its holder signs as the agent with the first key anyway,
  so the add gives nothing more. The repair is the revocation of the first key, holding `T` good and not reaching `R`: `R` falls, and with it every add
  under it, whenever it arrives. `T` and its adds stand.
- The limit, stated and not repaired: whoever holds an agent's first key can end the agent. The key's own revocation, or one signed as "owner" under `R`, may name `R` and
  not `T`: `T` and its adds fall. Beside the true owner's revocation both bindings fall and nothing is left. No row held says which of two owners is the true one, so no
  revocation wins over another. The agent begins again under a new first key.
- What the model shows over every set of the ten rows of that case: with the true owner's revocation held, no key added under `R` counts for a row or is live,
  whatever else is held; and an add under `T` is lost only where an end that does not reach `T` is held.
- A second repair needs no revocation: a finding of seizure on the recovery path (CC 3.2) takes `R` away. The model reads it as no row of its own yet.

## At rc26 (lane-freeze): each rule read again against the text, and where the join stands

Read at `origin/rc26`, CC 3.3.6 ("An agent in several places", "What an added key signs", "How an added key ends", "The first key and
the owner's binding"), CC 2.6.1.7, CC 4.4.3.30 and CC 3.1.3.2. The model and its check were ported unchanged from
`origin/kernel-agent-keys` (566dffc6) and run here: `RESULT: ok: 47 cases, 1024 sets of the two-owner world, 10 of 10 planted breaks
caught`. The paragraph "How an added key ends" differs from rc25 (59a7f514) as the page already reads it (the add in the row's past, each
end, `trusted_through`, the evicted device, two owners); "The first key and the owner's binding" is new at rc26 and says what K5 and K13 say.

| rule | at rc26 |
|---|---|
| K1 an add | Holds. The text names the add's four members, the first key record in `refs.head`, and the binding "of either leaf" under `refs.also.cites`. The agent's own cosign on the binding and the agent's own word are the page's, from "The owner's binding stands on the first key's cosignature" and KEY_KIND.md; the text does not state the wait. |
| K2 what adds nothing | Holds: "One that a key of the agent authors adds no key, whatever class it states or leaves out ... A reader applies this to every such row it holds". |
| K3 kind is not membership | Holds, word for word ("types that key a machine's ... whoever authored the row ... neither its author nor its identity ... a row that states no class types nobody"). KEY_KIND.md does not read it yet (its item 8). |
| K4 the row | Holds: "A row of an added key is the agent's only where it has the add in its past and stands against each end of the add, of the binding the add names, and of the key"; "No reader's own row keeps it otherwise". |
| K5 the ends | Holds. The text says the owner evicts "by one row", "its own revocation and the end of its term"; the add's `valid_until` read as the add's term is the page's reading of "its term". The first key's end ends the binding unless it reaches it: "The first key and the owner's binding". |
| K6 add and eviction | Holds: "Where an add and an eviction of one key have neither in the other's past, the key is evicted." The text does not say an add that has the eviction in its past is a new add; it follows from "evicted and added again". |
| K7 change of owner | Holds: "a change of owner silences every added key, and a later owner adds one by a row of its own"; "An owner that withdraws its binding and binds the agent again adds each key again". |
| K8 two agents | Holds: "A key signs as neither of two agents in a row that has both adds in its past, where both stand there. An add that has ended in the row's own past is not counted ... A row that does not have the second add in its past is read by the first alone." |
| K9, K10 the answers | The page's; the text asks only whose a row is. |
| K11 rooms | Holds: "a seat, a consent or a removal that names the agent reaches every key that signs as it ... In a private room each room key of an agent is a voice of its own, admitted and removed by itself". |
| K12 kind | Holds for the kind; CC 4.4.3.30 adds that an agent key "speaks for itself and never for its owner" in consent, and "an owner's row counts toward a key it owns only where it names that key in `for_key_id`". |
| K13 two owners | Holds: "No add counts in a row that has the bindings of two owners in its past, since the agent has no owner there", and "The owner's own revocation of the key is signed under its binding, so it reaches that binding and no rival one. So whoever holds an agent's first key can end the agent". |

**In the text and not on this page:** (1) "The owner states the content-KEM keys of the agent's first key in the same way, by a row that
names the agent's identity as both": an add whose occurrence key is the first key adds no key and is no case yet. (2) "An agent ended so
begins again under a new first key. What it kept is its owner's `self` content, which the owner gives to the new agent": the former owner's
record (G7 part 3, question 8) and not a rule about keys.

**The join (model built in `seat.py`; the crate is not).** The stand-alone model's rules above are the page; `seat.py` is the one reading, and
`check_agent_keys_seat.py` writes every case of `check_agent_keys.py` again in `seat.py`'s rows and requires both to agree (45 cases, and every
subset of the two-owner world). These functions are now the answer:

| question | function in `seat.py` | what it does |
|---|---|---|
| the row kinds | `add` (agent, key, cls, own, binding, head, until) and `evict` (agent, key, tt) | the owner's add and eviction. Nothing else states a class, so with no `add` among the rows nothing below reads anything (K2's default: a row that states no class adds nobody). |
| the keys that count as agent A at a row | `agent_keys_at_row(P, a, rid)` | the one function: the first key unless an end stands against the row, and each added key whose add counts for a row of it at `rid`. Everything else asks it. |
| whose a row of an added key is | `agent_counts(P, x)` | `("agent", A)`, `("no",)` or `("wait", row)`, read by `agent_keys.counts` over `agent_rows(P)`. |
| a key's identity in a row | `_rep(P, k)` (so `rep_of`) | a key with a standing add in `P`, which is the row's own past, reads as the agent's identity (`agent_of_added`); nothing else in `rep_of` changes. `statement_voice` waits for #228. |
| a key's kind (K3) | `word_of` (so `kinds_in`, `kinds_at`, `kinds_at_in`) | the added key's own statement over a class `agent` row is its word. |

The rules are `agent_keys.py`'s and stay there; `agent_rows` only maps `seat.py`'s rows into that model's (an `owner` offer is a binding,
with the agent's cosign as `cosigned`; a `registered` offer or a first record is a key record; a withdrawal of a binding is its end), so
there is one algorithm. The crate (`seat::agent_keys` and the `SeatRow` facts) is not written: it waits on the build result of the earlier
pieces.

## Built (lane-freeze-built): K10 to K12 and the three readings

The model is `seat.py` (the one reading) over `agent_keys.py` (the rules); the checks are `check_agent_keys.py`, `check_agent_keys_seat.py` and
`check_agent_keys_rooms.py`. The crate is `seat::agent_keys_at_row` (and `agent_counts`, `agent_live`, `agent_first_live`) in `src/seat/agent.rs`, replayed from
`tests/fixtures/agent_keys.json` (`tests/agent_keys.rs`).

| question | function | where it is read |
|---|---|---|
| K10 which adds of `K` stand now | `agent_live(P, k, now)`, `agent_first_live(P, a)` | the caller's instant reads a term; the first key may be ended while an added key is live |
| K4 to K9 which keys count as `A` at a row | `agent_keys_at_row(P, a, rid)` | the one function; every reading below asks it |
| a deputy's act (DEPUTY_ACT.md R2) | `_rep` (so `acts_for`, `rep_for_act`) | an act signed by an added key is the agent's where its add stands in the act's own past |
| a duty seat (the agent holds a duty; a lone act of a holder) | `_rep` | the same; a lone removal of another agent's key by an added key of an agent that holds `moderate` |
| a conferred seat's acceptance by `A` | `carriers` of the duty walk | an acceptance signed by an added key, the add in its past, is the agent's own statement |
| K11 a removal of `A`'s seat | `_rep` | a key that signs as `A` is out where a removal of `A`'s seat is in the row's past, as the first key is |
| K12 an added key's kind | `word_of`, `_rep` | it is an agent's key: in no count, no voter, no owner, no founder |

Checks at this head: `check_agent_keys.py` 48 cases, 1024 sets of the two-owner world, 16 of 16 planted breaks; `check_agent_keys_seat.py` 46 cases, 5 of 5; `check_agent_keys_rooms.py`
28 room cases, 20 deputy cases, 11 of 11 (every case in every arrival order). With no `add` among the rows every existing case answers as before (`check_agent_deputy.py`,
`check_duty_seats.py`, `check_agent_seat.py`, `check_agent_consent.py`). One rule has no planted break because it cannot change an answer: an end of the binding in the add's own past
is also read by `counts` and `live` (the crate keeps no separate test of it).

As built, where the text does not say (each is marked here and nowhere else):
- **The reader's held ends.** K4 says an end that is beside a row and does not reach it takes the row's authority. `_rep` reads the row's own past, so the
  reader hands in the rows it holds beside it (`seat.holding_agent`, in the crate the `links` of the persons reading); an end there that does not reach the row ends it.
- **The agent's own cosign on a binding** is the agent as the binding's signer or among its cosigners, or the fact `cosigned` (default false: the add waits).
- **The owner's device** is read by the persons reading (`person_in`); the crate passes the persons' voice.
- With no `add` among the rows nothing is read: every answer is what it was.

## Answered (the Constitution's session, 2027-01-02 06:06Z, CIRISConstitution#338; derived from `v1.0-rc26`, the steward may overturn any)

All three questions posted are answered "as built"; this is the one place they are marked.
1. The acceptance. Asked: "Where an added key of an agent signs the agent's own acceptance of a duty seat conferred on the agent, and the agent's owner cosigns it, does the duty seat stand as it does when the agent's first key signs it?" Answered: "Yes, as built, where the acceptance has the add in its past and stands against each end of it." Limit: **in a private room** "each room key of an agent is a voice of its own, admitted and removed by itself" (CC 3.3.6), so a duty conferred on one key of the agent is accepted by that key, and an added key does not accept it (`rep_of` reads an added key as itself in a private room; case "private room: an added key accepts..." and plants `agent_private_unread`, crate "in a private room").
2. The agent's own statement on a binding. Asked: "Is the agent's own statement on an owner-binding its signature as the binding's signer or a cosigner, or a member the binding states?" Answered: "Its signature, as built: a statement of its own over the binding's payload. No member states it." Limit: **which key**: "The owner's binding stands on the first key's cosignature" (CC 3.3.6), so an added key's signature on a binding is not the agent's statement on it (`agent_rows` reads the agent's FIRST key only; case "binding: a second binding signed by an added key..." and plants `cosign_added_unread`, crate "its signature on an owner-binding").
3. A held eviction beside a row. Asked: "A row of an added key has, beside it and not in its past, the owner's eviction of the key, which does not name the row. Does the row count for the agent?" Answered: "It does not count, as built." (CC 3.3.6: "The eviction is an end of the add, has the row nowhere in its past and does not name it.")

## Part 3: a former owner's record (derived, 2027-01-02, CIRISConstitution#338; the steward may overturn it, #328)

"It is for the former owner's `self`, and never for the new owner's. Who a key speaks for is read at the row and 'never at a later head' (CC 5.1, of CC 4.4.3.30),
and an owner is one at a time: 'the outgoing owner's binding is withdrawn, superseded or lapsed before the new owner binds' (CC 7.5.7). So the row was placed in the `self` of the
owner whose binding is in its past. 'An owned agent discloses its owner's `self` content to no one outside that `self`, whatever the owner has done' (CC 1.13.3.4), and the
new owner is outside it. The agent was within that `self` 'by ownership' (CC 6.1.5.3), so once the binding has ended the agent's key is no longer among those the row is for."

The rule: an agent's row is placed in the `self` of the owner whose binding is in the row's own past; the new owner is not in its audience; once that binding has ended the agent's key is not
among those the row is for. Who a key speaks for at a row is asked of the existing reading (`agent_keys_at_row` and `person_of`); no second one is written. What the agent's node does with
copies it holds is not said beyond that sentence of CC 1, and the kernel concludes nothing on it.

**Built.** `seat.agent_owner_at_row(P, rid)` (crate `seat::agent_owner_at_row`) gives, for a row signed by a key of an agent (its first key, or an added key that counts as the
agent at the row, by `agent_keys_at_row`), `None` or `(owner, ended)`: the owner whose binding is in the row's own past and stands there (its withdrawal is not in that past), and
whether the reader holds an end of that binding. Two owners' bindings standing there: none (CC 2.4.1.1 rule 5). The row states it as `agent_owner` (`AudienceRow::agent_owner`, default
none), and `audience.place` reads it for a row placed at `self`: the audience is the owner's keys and its person's, and the agent's key (and the keys the row names) while the binding has not
ended; never a later owner's. With no owner stated nothing changes. Checked by `check_agent_owner_row.py` (11 cases, each in 3 orders, 6 planted breaks). The audience names keys, as it does for any row placed at `self`: the owner's key and its person's live keys. Which nodes those keys' rows go to is not a second reading here: it is `audience.receives`
(a node receives where some key of the audience has it in its owner's self), as for every other row. So nothing is asked of the Constitution on it.

## Part 4: which nodes an agent's row still reaches (EDGE_PATH.md G7: A12, F51)

The lines of Edge's path on an agent's rows under a former owner ask three things of a node: which rows still read as the agent's, which a node still hands, and which a node holds and does not
serve. The first is part 3 (`seat.agent_owner_at_row`, whose row it is and whether its binding has ended) over `agent_keys_at_row` (E19, F50: the keys that count as the agent at the row; a statement of an
added key is read by `statement_voice` over the same `_rep`). The second and third are the row's audience read by a node, and that is `audience.receives`, the one reading of whether a node gets a row:
some key of the row's audience is the node, a key of its person, its live owner, or a key of the owner's person. No second function is written; the cases below only ask it.

The rule, for a row an agent signed under an owner's binding that has since ended, and a new owner's binding that stands now:
- the former owner's nodes get it (the audience has the owner's key and its person's keys);
- the new owner's nodes never get it (the new owner is outside the former owner's `self`, CC 1.13.3.4, as part 3 quotes it);
- the agent's own node gets it while the binding stands (the agent's key is in the audience) and stops getting it once the binding's end is held: the agent's key is not among those the row is for.
- With no binding in the row's past the row is the signer's own, as before.

Checked by `check_agent_owner_row.py` (the same 11 cases, each now also asked of three nodes: the former owner's, the new owner's and the agent's own) and by `tests/agent_keys.rs`
(`audience::receives` over the same audience). **Cases whose answer changed:** none; the node answers are new.

**Built before this part, and now marked so in `EDGE_PATH.md`:** A12 and F51's "is this row the current owner's" (part 3: it is the former owner's, never the new owner's), F50 (`seat::agent_keys_at_row`, `agent_counts`), E19's agent
further key (`seat::statement_voice_at` over `_rep`). **Guard:** `check_one_reading.py` and `tests/one_reading.rs` (`an_agents_row_has_one_reading_of_its_owner`): the audience reads the row's stated
`agent_owner` and no function but `agent_owner_at_row` defines it.

**Differs from Persist (F51):** Persist serves an agent's rows under an earlier owner at `self` to nobody; part 3 places them in the former owner's `self`, so the former owner's nodes get them.

**Questions left, word for word** (the text does not decide them; the kernel concludes nothing on either):
1. "CC 1.13.3.4 says an owned agent discloses its owner's `self` content to no one outside that `self`, whatever the owner has done. When the agent's owner changes, does the agent's own node keep the rows it wrote under the former owner and stop serving them, or drop them?" Candidates: (a) keeps and does not serve, (b) drops. As built the kernel says only who the row is for; what a node does with a copy it holds is the host's.
2. "CC 6.1.5.3 and CC 3.3.6 say an ended agent begins again under a new first key, and what it kept is its owner's `self` content, which the owner gives to the new agent. Is a durable record of the agent written under the former owner carried in the new owner's `self` only by a row of the former owner's that gives it, or by no row at all?" Candidates: (a) only by a row of the former owner that gives it, (b) never. Which places hold the versions of a record (F51) is storage and is not asked here.
