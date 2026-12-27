# An agent with several keys (rules page, draft 1: nothing here is modelled or built yet)

Text: CIRISConstitution `rc25` `ce69bae9`, CC 3.3.6 ("An agent in several places", "What an added key signs", "How an added key ends"), CC 2.6.1.7,
CC 2.4.1.1, and the wording on two agents settled on 2026-12-27. No clock and no arrival order: every answer is read from the rows held and
their pasts. Where the text does not decide, the question is at the end and the rule is marked (Q).

An agent is named by its first key, `A`. Its owner `O` adds a further key `K` by one row, the add.

## What adds a key
1. **K1 An add.** An `identity:occurrence` row adds `K` to `A` where all of these hold in the row's own past:
   its identity is `A` and its occurrence key is `K`; it states the class `agent`; `K` made its own verified statement over the same payload; it
   names an owner-binding of `A`, and that binding stands there; and the owner that binding names signed it, from any live device of that person.
   The binding may be of leaf `node` or `agent`.
2. **K2 What adds nothing.** A row a key of the agent authored, whatever class it states; a row with another class or none; a row without `K`'s
   statement; a row by anyone who is not the owner at that row. This holds for stored rows too: such a key is added when the owner adds it.
3. **K3 Kind is not membership.** `K`'s own statement over a row of class `agent` that names it makes `K` a machine's key, whoever authored the
   row (KEY_KIND.md gains this source). It types neither the author nor the identity, and it does not make `K` a key of `A`.
4. A row refutes nothing about a key that did not sign it.

## Whether a row counts as the agent's
5. **K4 The row.** A row `x` signed by `K` is `A`'s where an add of `K` to `A` is in the past of `x`, and `x` stands against every end held of
   (a) the add, (b) the owner-binding the add names, (c) the key `K`. `x` stands against an end where the end has `x` in its past, or names it, or
   a row that has it in its past, in `trusted_through`. An end in the past of `x`, or one concurrent with it that does not reach it, leaves `x`
   with no authority. (Q1: whether a row the reader signed also keeps `x`, as it does for a seat's end.)
6. **K5 The ends.** Of the add: the owner's `identity:occurrence_revocation` of `K` under `A`, one row, no window. Of the binding: its withdrawal,
   its owner's revocation of it, a change of owner. Of the key: its own revocation and the end of its term.
   **The end of `A`'s first key is none of these.** `A` stays the agent's name, and its added keys speak for it while the binding stands.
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
    agent stands beside it. Only a live key is given content. This asks about the rows held now, never about one row.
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

## Questions
- **Q1** Is a row of `K` that the reader took up before it held the end kept for that reader, as for a seat's end (CC 2.4.1.1), or is an owner-binding's
  end read alike by everyone? An owner must read alike on every node, so this page says: no reader is read.
- **Q2** The same owner withdraws the binding and binds the agent again. This page reads the old adds as ended, and the owner adds the keys again. A second
  live binding of the same owner, with no end of the first, changes nothing.
- **Q3** The owner's device that signed the add is evicted later. This page reads the add as any row of that device: it stands where the eviction
  reaches it, and otherwise the add falls, and `K` with it.
