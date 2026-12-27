# An agent with several keys (rules page, draft 4: a first model, nothing built in the crate yet)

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
