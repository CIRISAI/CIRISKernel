# A key's kind across its records (rules page, draft 2)

Text: CIRISConstitution rc25 `028097f3`, CC 8.3.4 "A key's kind across its records" (an open item there), CC 2.6.1.7, CC 3.2 "Who owns a key".
Model: `seat.machine_kinds`, `seat.machine_key`; check: `check_key_kind.py`, and the node's key in `check_acts_by_person.py`. No clock, no
arrival order. Draft 2 (0.16.3) adds 3d and 3e and says in 4 which rows each of them reads.

**1. The rule.** A key is a machine's where any HELD row types it `node` or `agent`. It is then a machine's in every reading, whatever other
record of it says and in whatever order the rows are held. A record of such a key that states `user` or `accord_holder` gives it nothing.

**2. What types a key.**
- a key record (a `registered` offer over the key) whose identity types include `node` or `agent`;
- an owner-binding over the key whose `target_kind` is `node` or `agent`, live or ended (a withdrawal of the binding does not un-type the key);
- an agent voice's room key.
A binding that states no `target_kind`, or states `person` (a guardian's binding of a ward's key), types nobody. A key no row types is a person's.

**2a. Who signed it.** Only a row signed by the key itself types the KEY. A stranger's record or binding over a key types nobody, however it is held
(`HELD_RECORDS`, the owner gate's rows).

**3. A record types its own key** whatever has happened to the key since: a revocation, a rotation, a withdrawal. The key of an agent that revokes
itself, leaving its agent record out of the end's past, is still a machine's.

**3a. Key and identity are two asks.** A person is named by their genesis key (the founder of their self roster), so asking about that name asks about
the PERSON. A key that was taken and then evicted could otherwise make the whole person a machine's by signing an `agent` record of itself: every other
device would lose its vote. So `machine_kinds(P, k)` types the KEY (the row's signer is k; no end of k is read), and `machine_kinds(P, k, identity=True)`
types the PERSON k names only where the typing row, signed by k or by another key of its person for k, STANDS against every end of k: it is in the end's
past or named in its `trusted_through` (`seat.person_row_stands`: the lane's own `author_unreached` reading of a landed eviction not undone by a standing return and of a revocation, and a rotation, each by `end_reaches`), or, for a host's own display, taken up by a row the reader signs. The crate's owner readings read no reader: an owner must read alike on every node. A key that founds no person is its own
identity and the key rule applies. Per reading: a signer of a row (`not_a_person` in a founding's signers, counts, `node_typed`, `is_agent_key`, entries and
seats) asks the KEY; who owns a key (`owner_is_person`, `owner_qualifies`, the presentation of an owner's record) and a person named in a founding's `to`
(`infra_person_unsigned`) ask the PERSON. Cases: P1 (genesis), P1b, P1c; P1 evicted then signs an agent record: the key is a machine's, the person is not,
P1b still counts, the person still owns N, P1b's founding stands; the same with P1 revoking itself; a rotation P1 to P1c, then P1 states `agent`: P1c stays a person's.

**3d. On another key's list** (0.16.3; CC 2.6.1.7: an occurrence "never binds a `node` or `agent` key under an identity whose genesis record is
`user` or `accord_holder`"). A machine's key that a person's own list names, or a voice's list of room keys, is its own key there, a node's as an
agent's (`seat.machine_key`, the key ask). So:
- a row it signs is no voice of that person in a count, and no act of theirs (`rep_of`, `own_key_live`, `lists_hold_two`);
- it is none of the person's keys (`person_keys`), so nothing that goes to the person's keys goes to it;
- it is on the list and in no count of the list (`counted_keys`).
The person's other keys are untouched: they speak, and they are counted, as before. Cases: K on p1's list with p1's second key, K's record saying
`node`, `agent` or `user`, in the row's past or held beside it; a room of four that admits by three voices; the list's own count; a voice's
further room key. Every act of `check_acts_by_person.py` is run with a node's key on the person's list as it is with an agent's.

**3e. The key that founded a list, in the list's own count** (0.16.3). A list's own count is a count of its keys. The key that founded the list is
left out of it as a machine's only where the list's founding record, or a row of the change's OWN past, types it (`seat.typed_in`). So an agent's
own signature adds no key to the agent, where its record is part of its list. A record of the founding key that is only held beside the change
takes nothing from a change the list has made: a count is read over the row's own past (R3b of `PERSONS_AND_DEVICES.md`). And a first key that is
off its list is none of the person's keys whatever record it signs: where the person it named is no machine's (3a), that key is what its ends make
it (`seat._typed_own`). Cases: p1 with two further keys, the first key taken off by the two others, then a record of p1 saying `agent` or `node`,
held beside the rows or naming the removal: the list stays as it was, the two others are the person's keys.

**3f. The first room key of a voice** (0.16.4). A voice is named by its first room key as a person is by their genesis key (CC 3.1.3.2: "A voice
is named by the identity reference of its first room key"), and its founding records are read as a self's are (CC 2.4.1.1 "Which record begins a
self": "The founding records of a voice are read the same way within their one room"). So the ask about the name of a voice is the ask of 3a: a
record of the first room key types the VOICE only where it stands against every end of that key (`seat.founds_person` takes a voice's founding as
it takes a self roster's). A first room key that the voice's other keys took off the list, and that then says it is an agent's or a node's, is
none of the voice's keys (`person_keys`, `_typed_own`), and the voice still owns the nodes its keys bound in the room (`owner_voice`). Before
0.16.4 the name of a voice was asked the key ask: such a key read as its own key, which is the voice's name, so as a key of the voice again; and
the voice read as an agent's, which owns nothing. Cases: a voice with three room keys, the first taken off by the two others, then a record of it
saying `agent` or `node`, held beside the rows, among them, or naming the removal (`check_key_kind.py` LIST_CASES); a node bound by the first room
key or by the second (`check_node_claims.py` N5.16 to N5.19).

**3g. A name in a room** (0.17.0). A room seats NAMES: a person's (their genesis key), or in a private room a voice's (its first room key).
Wherever a room asks a seated name its kind, it asks the identity ask of 3a: a record of the first key types the name only where it stands
against every end of that key (CC 8.3.4: it "types the identity the key founded ... only where it stands against the key's own ends"). The
places: the seat of a member (`Seats`, `node_barred`), the base of a room's count (`agents_at`), the signers of a room's founding record
(`no_person_founder`, the persons who signed it) and its duty entries (`founding_entries`), a founder's seat in an infrastructure community,
the duty seat, the lock (`no_duty_holder`), the subject of a family's lone admission, the persons of an MLS group, and in the crate the
holder of a deferral seat (`seat::deferral_seat_at`, which this reference is given as a table) (`seat.name_node`,
`seat.named_agents`, `seat.name_agent`, `seat.name_not_person`, `seat.agent_keys_named`). The consent of an agent's seat asks about the key
that acts, so it asks the key ask. So a record that a first key signs of itself after it was taken off its list takes nothing from the
person or the voice: not the seat, not the place in a count, not the duty, not the room. A key that founds no list is its own name: the key
ask, as before. A list's own count asks keys, as before (3d, 3e). A first key that is still on its list and says it is a machine's types the
name, as before.

*Where the ends are read from.* A removal from a list is a row of the list. It is not in the past of a room's head, and a founding record has
no later row in its past at all. So a name's kind is read with the ends of its first key from three places: the rows read; the counted row's
own past (`STANDING`: `members_at` reads the room's heads, the count holds the whole past); and the rows that concluded in the pass before
(`LINK_ENDS`). No typing row is read from the last two. Which removals landed is read from the rows of the lists and of the keys alone
(`_list_row`), so that no room's seat is read for it (a room's seat asks this); what an end reaches is read from the whole graph.

*The passes.* The first pass has no pass before it. It can read a person as a machine's, and a row can conclude there only because that
person was left out of a count. Its rows of the lists are final all the same, since a list's count asks keys. So where those rows take a
typing from some name (`seat.ends_take_typing`), a reader makes the first pass again with them beside every row's past and with no device
link (`seat.ended_rule`, the middle pass), and reads the links from that result (`seat.concluded_linked`). A reader that leaves the middle
pass out keeps what the first pass concluded.

Cases (`check_key_kind.py` NAME_CASES; `check_family_lone_admit.py` 41b to 41d): a room of four whose member has three keys, the first taken
off by the two others, then a record of it saying `node` or `agent`, held beside the rows or among them: the person keeps the seat and the
place in the count, their second key votes with two others, and two others alone are two of four; the vote naming the removal, or not naming
it and read with the passes; the room's moderator in the same position: the room stands, it has its moderator and is not locked; a room
that one person founded alone stands; a family lets such a person in by the second key's acceptance; the removed first key itself signing a
vote has no voice in any pass; an older founding record that two such persons signed reads as before. For the persons of an MLS group:
`check_commit.py` DN.1 to DN.3.

**3b. The term** (`key_end.recs`). A key record of a machine's key that states `user` or `accord_holder` states no end and gives the key no term: it is
skipped by `live`, `ended` and the latest end, in any order. A person's key is unaffected.

**3c. The host's `Identity`.** The root grant's and the manifest's `Identity` stay the caller's fact. The host must fill them by this one rule: a grantee's
key is a person's unless a held row types it `node` or `agent` (key rule for a signer, person rule for an owner).

**4. Which rows are read.** The rows the reader holds, not only the row's own past (as `not_a_person` always did): the row's past, the rows a
caller reads over, and the key records the reader holds beside them (`HELD_RECORDS`; in the crate `CutSpec::held_records`). The person map of a
count reads them too (0.16.3; the crate's read only the rows before). The one reading that goes by the change's own past alone is 3e. Whether a
RECORD concludes depends on its own past alone, and is not changed by any of this: a later `user` record of an agent's key may conclude, and
gives nothing.

**5. One function.** Every reading that asks "is this key a person, a user, an accord holder" reads `machine_kinds`: the counts and founders
(`not_a_person`), node and agent entries and seats (`node_typed`, `is_agent_key`), who qualifies as an owner (`owner_is_person`, `owner_qualifies`),
and since 0.16.3 the voice of a count, an authored act and a person's keys (`machine_key`: before, these read an agent's key alone).
Before, `owner_is_person` read the `user` record alone: an agent's key with a later self-signed `user` record was an owner wherever its own
binding was withdrawn or not held. Changed answers: that case, and nothing else in the checks.

**6. Not in this page** (open, asked): a grant's own `identity` field (the trust root: root seat, recovery, `manifest.owner_of_identity`); a door's
`persons_only` read of a founding row's `identity_type`; `key_end`'s read of a record's own type for its end ("for its term").

**7. The owner gate can now take a reading back** (`owner_at_rows`, `live_binding`, `Seats.owner`). They said the person gate "can only move a reading from
no owner to the one owner, never back". With 1 to 5 a held record or binding that types the owner's key `node` or `agent` takes an owner reading back
to none, whenever it is held and whether or not it is in the row's past. Case (`check_key_kind.trace_problems`): a trace row names the binding of N
by AG, AG has a `user` record: the row reads the owner AG. An agent record of AG held later and in no past: none; held first: none.
Readings checked for a cached or concluded use of the old promise. In the model: none. `Seats` keeps its answers per object (one held set, one gate);
`refused_peer`'s `_owners_cache`, `_refusals_cache`, `_nkeys_cache` are per concluded state; the seat memos are keyed by the rows and by
`HELD_RECORDS`; none keeps an owner across a change of the held set. For the crate (not read here, to check in its review): a kept owner or
refusal answer must be dropped by a row that types the owner key, not only by a binding over it: `refused_peer_gather::touched_by` for
`Owners(k)` reads bindings over `k` alone, and the reading's other questions (`Seats(k)`, `KeyRows(k)`) must be asked for the OWNER key so that a
`registered` record of it touches them; `Prepared::rests_on` is only as complete as that. Hosts that keep an owner answer across arrivals
(Persist's) must drop it on any record of the owner key.
