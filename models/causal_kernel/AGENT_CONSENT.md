# Does an agent act in a room under its owner's trace consent (rules page, draft 2)

Text: CC 4.5.4 "An agent acts in a room under its owner's trace consent (normative)", CC 3.3.1 `consent:community_trust`
(who the parties of a grant are), CC 2.4.1.1 (who may withdraw), consent_state.py (Party, party_of, C1.8, C1.9). Model:
`agent_consent.py`, cases: `check_agent_consent.py`. Causal past only: no instant is read, though CC 3.3.1's own fold reads dates.
Line numbers below are of `part_3_the_namespace.md`.

## 1. Two questions, one order

`acts_under(S, row)`: does this row, signed by an agent's key, act under a consent. `may_act(S, k, room, heads)`: may this key act in
this room now, over every row held and the reader's roster heads (a node about to sign; a screen).

The reasons come in ONE order, the same in both. The first that holds is the answer:
0. **What is needed to read at all**: the row's `family`, `room` (founding row held) and roster `head` stated. Unstated: **Waits**
   (`fact:<name>:<row>`, or the room's founding row). Room kind `self`, or an exemption (section 3): **NotBound**.
1. **Not seated, or removed.** The key holds no agent seat over the room at the head: NotBound (`no_agent_seat`) for a row; for may_act
   `not_seated`, or `removed` with the unseat row that ended it. A person's key never holds one.
2. **A missing fact or row.** A row in the past (a cited row among them: a cite is a parent) not held; a cited grant (every grant naming k,
   in may_act) with no stated `placed`. **Waits** on it. A grant that stands makes the unstated one of another irrelevant.
   **K's owner** is read here too: in the acting row's past (seat.owner_at_rows; for may_act over every row held, seat.live_binding). No
   binding of K held at all: **Waits** on `owner:<K>` (K's own row, which no stranger can write: a binding needs the owned key's own
   signature). A binding held and no one owner reads (two owners, withdrawn, revoked, unaccepted): every grant is `not_owner`.
3. **Revoked** (section 2): **Nothing(revoked)** for a row; may_act answers `revoked` with the party and the revocation row.
4. **No grant.** Names none, none naming k, not signed by the node or an owner, **not the owner's** (`not_owner`, section 2a), placed elsewhere: **Nothing** (`no_grant`,
   `not_named`, `grant_author`, `placed_elsewhere`); may_act `no_grant`. A row that names any grant of the agent's placed elsewhere concludes
   nothing, though another grant it names stands (CC 4.5.4 at rc24 eb4d3e0a).

Otherwise **Acts(grant)**; may_act `yes` with every grant that stands (names k, signed by the node or an owner, placed at the room or in the
Commons) when no revocation is unanswered. The agreement is checked: over every world of the check file, a row that has every row held in
its past and cites a grant acts exactly where may_act lists it; where may_act says no, no citation acts.

## 2. Revocations, over a causal past alone (the row's own; for may_act every row held)

- A revocation is a row with verb `withdraws` or `recants` whose target is a grant naming k, ANY such grant, not only the cited one: an
  agent on two nodes is silenced by one node's revocation until that node answers.
- Its signer must be a party of that grant. A party is the person read AT the row (seat.person_of; consent_state.party_of: an unresolved
  signer is its key). The parties of g are read the same way at g, for `attested` and every `subject_key_ids` key. The node and the agent
  key are parties as keys; an owner is a person, so a device change or a removed key does not change who revoked. A stranger's withdrawal
  ends nothing.
- A withdrawal of a revocation, by the same party, is a revocation too (C1.9): a grant answers it only with the withdrawal in its past.
- Each party is folded apart. Party p's revocation v is **answered** only by a grant naming k that p signs, in the past, with v in ITS past.
  "Later" is by causal past: a grant concurrent with v, or naming the grant and not v, does not answer, whatever its date. Another
  party's grant never answers it.

## 2a. A grant counts for K only for K's owner (added 2026-12-24, after the review)

A grant naming K counts only where the owner of the node it is placed by (`attested`), read AT THE GRANT in its own past (the owner-binding it
names; seat.owner_at_rows), is a PERSON who is also K's owner, read in the acting row's past (for may_act over every row held). Persons by
roster, not keys: a device of the owner counts. Any other grant naming K (a stranger's node, a node of another person) is `not_owner`:
no grant to act under, and its revocations revoke nothing for K, nor does its regrant answer anything. A stranger's grant cited beside one
that counts is no grant and does not void the row (the placement rule's void is for a grant of the agent's placed elsewhere only). Unreadable:
a node whose binding is not in the grant's past, or a node with no one owner: `not_owner` (never a wait: a stranger could cause it). K with
no binding held: a wait on `owner:<K>`. K with two owners or none now: `not_owner`, fail closed. K changes owner: a row from before the new
binding stands (its past reads the old owner); a row with the change in its past is under the new owner, and the old owner's grants do not count.

may_act waits only on rows that matter to K: the roster rows at the heads, K's owner-binding, the grants that count for K with the node bindings
that make them, their revocations, and the rows those need. A gap in any other row, a stranger's included, is nobody's wait. acts_under
still waits on any row missing from the acting row's own past.

## 2b. Which owner: by the class of the grant (OWNERS.md; agreed by the Constitution 2026-12-24)

A node's public key can be bound by the person (the general owner) and, in each private room, by a room key (the owner in that room); seat.py
reads the two classes apart (`live_binding`, `live_binding_in`, `owner_at_rows(.., room=)`, `owner_class`). So the owners a grant asks depend on
where it is placed:
- a grant placed at a PRIVATE room (seat.private_room: a community whose founding record says `membership` private) asks BOTH owners, the
  node's at the grant and the agent's in the acting row's past, IN THAT ROOM. A binding of the general class, or of another private room, is not read;
- a grant placed anywhere else (a household, a community by public keys, the Commons) asks the GENERAL owners.
The agent's row and may_act read the agent's owner by the class of the grant they weigh, not once for all grants: a room key's agent has only a room
owner (a general read falls back to it only for a key that lives in one room, seat.py), an agent by public key only a general one, so a grant
placed at a private room is `not_owner` for an agent with no owner in it. A node with both bindings in the grant's past (either order of
naming, any number of other rooms' bindings) counts: it no longer reads as two owners. A class with no owner is `not_owner` and never a wait
(a stranger can place a grant at any private room); only K having no binding at all, in the general class, waits on `owner:<K>`.

## 3. The exemptions: exact families, and where each comes from

By family, never by row kind where a family is stated. Acceptance and withdrawal are verbs (by kind or by the wire family
`membership:acceptance`, `membership:resignation`), judged by their target. The families below were placed 2026-12-24: **our reading, sent to
the Constitution session 2026-12-24**, the list since confirmed by it (text commit to follow). `{..}` is any non-empty rest.

| exemption | rows | registry line |
|---|---|---|
| its acceptance of its seat | verb `accepts` or `membership:acceptance`, every target an offer or proposal seating k; another's seat is bound | 4.5.4 text; 348 |
| its withdrawal of its seat, of its own rows | verb `withdraws`/`recants`, every target a row k signed, an offer or acceptance seating k, or a grant naming k; someone else's row is bound; a target not held waits. `membership:resignation` (1905) names no target and is exempt | 4.5.4 text |
| its own key rows | `key:record` (251), `key:revocation` (253): `about` is k. `identity:occurrence` (252), `identity:occurrence_revocation` (254): `identity_key_id` is k or the agent's own voice (`agent_voice`, a store fact). Any other identity is bound; unstated waits | registry |
| its own consent rows | every registered `consent:*`: `consent:state:{stance}`, `consent:stream:{kind}`, `consent:deletion_sla:{days}`, `consent:deletion_complete`, `consent:decay:{stage}`, `consent:partnership_grant`, `consent:partnership_accept`, `consent:scope:{kind}`, `consent:replication:{version}`, `consent:community_trust` (568-578) | registry |
| its `view_consent` rows | `view_consent:{class}`, any class (868) | registry |
| encryption | `mls:leaf_vouch` (547), `mls:key_package` (548), `mls:commit` (549), `mls:welcome` (550), `key_grant:{axis}` (271: content, epoch, stream) | registry |
| delivery | `delivery_ack:{stream_id}` (2874), `custody:ack` (465) | registry |
| a deferral it raises | `deferral:request` (886; the exact registry name) | registry |
| a row it signs as a scorer | every `capacity:*` (539, 769): its signer is always the scorer, since such a row is never about its own signer (2798) | registry |

**Bound, ruled:** `delivery:{class}` (529: a measured claim, no delivery row), `act:ack`, `rendezvous:route` (556), `deferral:response:{outcome}`
(887), `consent:{kind}` generic and any other family not listed.

## 4. What a store must supply

Per acting row: `agent_voice` and `identity_key_id` (identity rows), `family` (a stated string; "unknown" waits), `room`, `head`, `cites` (the same ids are in `names`), and where it is one `verb` and
`targets`, and for a key row `about`. Per grant: `family consent:community_trust`, `attested`, `subjects`, `placed` (a room id or `commons`), and the node's owner-binding in its causal past (`names`). Owner-bindings of K and of each node (seat offers, scope `owner`, both signatures); persons by self roster.
Per revocation: `verb` and `targets`. A row's past is read from `names`; an id in it not held waits.

## 5. Ruled 2026-12-24 (Constitution session)

1. Several cited grants are fine and at least one must be a grant to act under. An unanswered revocation in the row's past of ANY grant
   naming the key stops the row, even beside another cited grant that stands (case: two cited, one revoked, nothing/revoked).
2. A grant to act under is signed by the node or its owner.
3. A `recants` counts only from the grant's attester (CC 2.4.1.4, CC 3.3.1 "only the attester recants"); from any other party it
   concludes nothing and is no revocation. OUR READING: the attester is the party that signed the grant, so another live device of the
   same person still recants. Every named party still withdraws.
4. A withdrawal of a row the agent did not write is bound (section 3).

## 6. Not decided by the text (stated here, not guessed silently)


3. (dropped: a cited row is a parent, so the grant and what it answers are in the row's past.)
4. Room kinds other than family, community and self (voice, infrastructure, affiliation) are read as bound. Untested for infrastructure.
6. "Its own consent rows" is read as the families listed, whoever the consent is about (ruled so 2026-12-24).
7. A revocation by a key that is no party of the grant it names ends nothing.
8. A withdrawal of a grant naming k, by k, is read as its own consent row (exempt), and not as the withdrawal of someone else's row.
9. may_act's removed answer is any concluded unseat of k's agent seat over the room; whether it is in force or lifted is the window's.
10. "Grant not held" in may_act is a wait on the id: a row that matters to K (above) whose past names a row not held. The model cannot name a grant it was never told of.
11. A stranger's grant cited beside one that counts: read as no grant, the row acts (see 2a). Two owners of K: `not_owner`, not a wait. A node's binding missing from its grant's past: `not_owner`.
12. A grant of a node whose owner binding is held but whose own past gap hides the binding in a real store: counted as not_owner until the row arrives.

## 6. Private rooms (Server's questions, 2026-12-24)

Everyone in a private room speaks by a room key: the owner by a voice, the node and the agent each by a room key the owner's voice owns
through an in-room owner-binding (CC 3.1.3.2). The grant names those three room keys and is placed at the room. It asks both owners IN that
room (section 2b). A node or an agent that uses one public key everywhere has the person's (general) binding and a room key's in each
private room: the two classes are read apart, never together, so it has no second owner (before 2b it did, and no grant counted).
Cases: the node with both bindings in either order of naming, with another room's binding in the past, a general grant (and a Commons grant)
beside a room binding; a grant placed at the room but under the general owner only, and an agent with a general owner only, are `not_owner`.
An agent's key is bound however the room seated it: an `agent` seat, or a member's seat held by a key the rows know as an agent's.
