# Changelog — ciris-kernel

## [Unreleased]

The release after 0.22.1 (CIRISKernel#240, from the lane that wrote it).

What changes to compile:

| What | Change |
|---|---|
| `key_plane::Required` | a third field, `holds`: the keys of which the peer holds the key's record, a row the key signed, or a row that names it. the host MUST state it: `PeerHolds::Unknown` requires every revocation (as before), `PeerHolds::Keys(set)` narrows to the Constitution's answer. `required_identities` takes it as a third argument |
| `key_plane::KEY_PLANE_PREFIXES` | gone: `KEY_PLANE_FAMILIES` (the key record, the occurrence, the revocation) |
| `mailbox::Wait::RoomChoseMoreThanTwo` | gone (no cap of two); its word `room_chose_more_than_two` is no longer served |
| `mailbox::forwarders_for` | the peers come in the text's order (`mailbox::rank_of`, `Rank`); the host follows it |
| `onion::walk` | a fifth argument, `guard: Option<&K>` (`None` reads as before) |
| `onion::Guards` | each candidate carries the layer it is dealt to: `BTreeMap<K, usize>` (was `BTreeSet<K>`) |
| `owed::Facts` | three fields: `nodes`, `contacts`, `bindings_held`; `owed::Owed` a part `bindings` |
| `mls::CommitRow::key_package_vouch` | a new method; the default states none, so a KeyPackage with none is not fresh |
| `copy::Readings` | a new field, `in_content: &dyn Fn(&R::Id) -> Result<bool, Wait<R::Id>>`: whether a row is in its room's content. Fill it with `content::in_content(&answers, id)` over `content::answers` for the file rows of a room; a host with no content rows states `&|_| Ok(true)`, and every answer is as before |
| `content::in_content` | new: the one reading of "in its room's content" over `content::answers` |

The Constitution's answers of 2027-01-02 on the key plane, the mailbox, the relays, epoch keys, what a person owes and the door (CIRISKernel#240):

- **K2.** The key plane is the key record, the occurrence and the revocation; an owner-binding and `identity:canonical_binding` are off it.
- **K3.** A revocation moves unasked only to a peer that holds the key's record, a row the key signed, or a row that names it, where the host states what the peer holds; where that is `PeerHolds::Unknown` every revocation moves, as before.
- **K5.** A row that moved brings its signer; a party it names does not join.
- **M1.** Every always-on member-owned node the room's consent places holds the mailbox: no cap of two.
- **M7.** The forwarders are named in the text's order: a direct link first, a consented contact, a serve seat as last resort.
- **R5.** A serve seat is owner-bound under an accepted lineage as any node is (`unowned`, `lineage_not_accepted`).
- **R8.** A guard is the hop of the layer it is dealt to; `walk`, asked with the guard, gives the two other hops from the two other layers.
- **O1.** The window of a past epoch's key counts from the first row of the mint of the epoch that follows.
- **O5.** A later node's binding is owed to each accepted contact (`owed::bindings_owed`); a later device's occurrence was already owed.
- **Door 4.** The vouch of a member who holds no seat is `leaf_vouch_not_by_member` (was `leaf_vouch_ended`).
- **Door 5.** A KeyPackage is fresh also where its leaf key stands under a vouch in force that is not the one withdrawn; the old leaf of a device that asked is removed in the Commit.
- **Door 1.** `mls::welcome_over_group`: a device gives up the group it holds for a Welcome's group exactly where the Welcome's Commit is a start.
- **Door 2.** `device_duty` asks `line` from the rows where they show it; the host's `cannot_follow` stays for the rest.

### One answer for a row not held and a row held for another audience (CIRISConstitution#338, derived)

"A seated asker gets one answer for a row the node does not hold and for a row it holds for another audience." `public_rooms::ask_row`:

- A public room, a member's node: a row not held, held elsewhere or unplaced gets `public_room_row_not_placed` from every asker, a seated one too. A seated asker's request for a row not held used to get `Read::NotHeld` there.
- A room read by its roster, a member's node, an asker the roster seats: a row not held, and now a row held for another audience, get `Read::NotHeld` (it got `not_audience` for the second).
- Every other asker is answered as before: a node that is not a member's, `public_room_not_a_member_node`; an asker outside the roster in a roster room, `not_audience`; an asker in the row's audience reads it.
- No token is new and no signature changed. Asked, as built: a row held but unplaced in a room read by its roster stays `not_placed`.
- A test asks every reading, node and asker that no answer tells the two apart; the model's sweep asks it of every world. New plants: `public rooms: ... (other_audience_told_apart)`, `(public_seated_told_not_held)`.

### A file row that is not in its room's content is no row the bytes are held under (CIRISConstitution#348, derived)

"Neither is a file row that is not in its room's content" (CC 3.1.3.3, rc27): the node signs no `here` for it and offers nothing under it, "the row itself still goes to whoever may receive it", and it asks again when a row that seats the signer arrives. The blob gates (`receipt_due`, `pull_owed`, `may_offer`, `may_receive`) read `Readings::in_content`: a row the route would hold, serve or offer waits (`wait_row`) on itself, or on the row its content answer waits on. A row withdrawn, taken down or lapsed keeps its own word. The same bytes under another row of the same person, seated, are read under that row. The route of the row (`copy::route`) is unchanged. What reads differently on rows already stored: a file row whose signer has no seat at the head it names, read before as a row the bytes are held under, now waits; nothing fails to parse. New plants: `file bytes: ... (content_unread)`, `(content_wait_unread)`, `(content_before_gone)`, `content: ... (in_content_counted)`.

## [0.22.2] (2027-01-02)

One mend, reported by Server (CIRISKernel#245). Nothing changes to compile, and no signature changed.

### An election is read over the changes the room's seats take

The text (CC 4.5.13, `v1.0-rc26`, "One result on every node"): the election "is **named by what every node holds**", and "every node holding
the same rows seats the same moderator".

A change to a room's roster can be void by its own past (it forks itself, or builds on a void change and is not rescued); the seats leave
such a change out, for every reader alike. Up to 0.22.1 `election_now` read the election over every concluded change, void ones too, so it
could name a void change as a head. An acceptance built exactly from that answer named a head the seats do not take, and was set aside:
the winner held nothing and the room stayed locked.

Now one function gives the set, `seat::taken` (the concluded rows less the changes void by their own past), and the election's answer, its
id, the lock and the seats' own reading of an acceptance all ask it. The promise is tested as stated: where `election_now` answers `open`
with a winner and the close is there, the acceptance built exactly from the answer concludes, seats the winner, and leaves the room not
locked with a holder (`check_election_void.py`: the reported scene and 88 generated rooms; in 6 of them one reader's own line sets the
acceptance aside for that reader alone, see "Not mended here").

### What reads differently on rows already stored

- **A room left stuck that way** (an acceptance naming a head the seats do not take, and nobody holding the duty) **now reads as locked
  with an election open**, so a new election can run. Before, the election's answer and the seats disagreed, and no acceptance could land.
- **An acceptance already stored with a void head stays set aside**, as before. Nothing that stood is taken away.
- One stored scene's lock answer changes by design (case G21 of `check_election_close.py`). No other existing case changed its answer.

### Not mended here

- A reader whose own line leaves out one of the heads the answer names reads the acceptance as set aside for itself. That is the reader's
  line (CC 2.7.8), not a void change; six generated rooms show it. Asked of the Constitution (CIRISConstitution#338): does a reader's own
  line decide whether an election's acceptance counts for it?

### The checks

- A check over the source (`tests/one_reading.rs`, `check_one_reading.py`) fails where an election answer is read over the concluded rows
  directly.
- The scene-file job of the crate's workflow may take 150 minutes: the full generator needs about 90 on a GitHub runner now, and the old
  limit of 90 cut the job off on the 0.22.1 release commit.

## [0.22.1] (2027-01-02)

One mend, reported by Persist on 0.19.1 (CIRISKernel#241). Nothing changes to compile.

### A duty seat that names a further key of a person's list is that person's seat

The text (CC 4.5.4, `v1.0-rc26`): "A person's seat is the seat of the person whose list gave the key that place, unless the row's past has the
eviction that ends it." A room names a person by the first key of their list, and where a duty seat (`moderate`, `takedown`, `slash`) names
another key of the list, the person holds the duty all the same.

0.19.1 to 0.22.0 compared the seat's stated name in four places, so the person's own act from such a seat (a takedown, a withhold, a
slashing, a moderator's lone removal) concluded nothing or was not in force. All four now ask the one reading of whose a seat is: the
duty-seat membership test, the tips fold, a lone act's signer against the duty's base, and whether a removal is in force.

### What reads differently on rows already stored

- **A lone act by a person whose duty seat names one of their devices now concludes and is in force**, signed by the first key, by the device
  named, or by another device of the list. Before, it concluded nothing or was read as not in force (`takedown_unauthorised` in a host).
- **A device taken off the list after the seat was given** no longer acts from it; the person's other keys do. **Taken off before the seat was
  given** (the eviction is in the seat row's own past), the name is the device's own, as before.
- No other stored row reads differently: no existing case changed its answer.

### New

- `seat::name_for(c, law, spec, key) -> seat::Name<K>`: the name a producer writes for a key, over the rows held. `Name::Named(k)`: the key
  itself where it is a first key, is on no list or was taken off its list; else the first key of the list that gave it a person's place.
  `Name::Wait`: a held row that adds the key does not conclude yet. `Name::CannotSay`: two persons' lists have the key. A host asks it before it
  writes a founder or a duty holder, so that no host reads a list by a rule of its own (ADOPTING.md, "The name a producer writes for a key").
- A check over the source (`tests/one_reading.rs`, `check_one_reading.py`) fails where code compares a seat's stated name with a person.

## [0.22.0] (2027-01-02)

The answers of the Constitution's session of 2027-01-02, built (CIRISConstitution#338; derived from the text of `v1.0-rc26`, the steward may
overturn any, #328). Each rules page marks its answer as derived, in one place. The tables are still pinned to `rc25`.

### What a host must state, or an agent's deputy act concludes nothing

An agent that acts as a moderator's deputy is read by two facts the host states. Both default to the closed answer, so a host that states
neither reads every such act as concluding nothing:

- **`cut::CutSpec::deputy_consent`**: the owner's trace consent for the act, seat or none. A host whose row is an `AgentConsentRow` answers
  `Some(agent_consent::deputy_acts_under(past, law, self))`. A spec that wraps another forwards it.
- **`cut::CutSpec::joiner_nodes`**: in a public room, now also asked of the key that signs a deputy's act. A key no node announces is
  `seat::DeputyKey::Unannounced` (`deputy_key_unannounced`, the kernel's own word).

### What a host has to change to compile

| Where | Change |
|---|---|
| `mls::vouch_door` | a new last argument `max_term: Option<T>`: `leaf_vouch_max_secs` (2,592,000 s) in the unit of your instants, or `None` to read no bound |
| `mls::CommitRefusal` | new variants `TreeNotTheRows` and `Leaf(VouchRefusal)`: a `match` with no catch-all needs two arms. The order of the checks changed (below) |
| `mls::MessageFacts` | new fields `tree_is_rows` and `leaf`. `MessageFacts::passing()` is the base with no refusal: `MessageFacts { external: true, ..MessageFacts::passing() }` |
| `erasure::offered_again` | its first argument is no longer read: pass what you had (the signature is unchanged) |
| `public_rooms::Read` | a new variant `NotHeld` (a member's node tells an asker the roster seats that it holds no such row: no refusal, no token; the answer P3 of 2027-01-02, derived): a `match` with no catch-all needs an arm |
| `public_rooms::Asker` | a new field `seated: bool`: a host fills it from the new `public_rooms::seated(roster, asker_key, owner_of_asker)`. Read only where a member's node holds no such row |
| `cut::CutSpec::deputy_consent` | new, defaulted `None`. An agent's deputy act is bound by its owner's trace consent, seat or none (D5, derived): a host whose row is an `AgentConsentRow` answers `Some(agent_consent::deputy_acts_under(past, law, self))`. **A host that states none reads an agent's deputy act as concluding nothing** (no default is permissive). A spec that wraps another must forward it (`cut::WithOrder`, `WithRosters` do) |
| `cut::CutSpec::joiner_nodes` | now also asked of the key that signs a deputy's act in a public room (D8, derived): a host that states none reads every deputy's key there as unannounced, and the act concludes nothing (`seat::DeputyKey::Unannounced`, `deputy_key_unannounced`: the kernel's own word) |

New, nothing to change: `onion::period_of(unix_seconds)`, `onion::PERIOD_SECS`, `onion::LAYER_DEAL_TAG`; the reason
`mls_commit_tree_not_the_rows`; `public_rooms::seated`; `seat::DeputyKey`; `agent_consent::deputy_acts_under`.

### What reads differently on rows already stored

A deputy's act and a public room (four answers that differ from 0.21.0, #238):

- **D1.** In the members' check of an act signed by a deputy (the lift, the objections, the base they are counted over) the holder whose seat the act counts under is apart as the author is; where the deputy is a member too, both are (the crate's `act_author`, not public). A room of four: M's own act is lifted by two of the three others, and now so is the same act by M's deputy (it took all three).
- **D5 with D2.** An agent's deputy act concludes only where its owner's grant is in force for it, read in the act's own past, seat or none (`agent_consent::deputy_acts_under`, `CutSpec::deputy_consent`). An act with the end of the owner-binding in its past and no grant of a later owner concludes nothing; the edge stands across that end.
- **D8.** In a public room a deputy's act counts only from an announced key (`seat::deputy_key_announced`, the one reading the door uses for a joiner).
- **P3.** A member's node asked for a row it does not hold by an asker the roster seats says so: `public_rooms::Read::NotHeld`.

The door, the relays and a dropped row (the eight answers of 01:58Z):

- **A Commit's checks come in the text's order**: the group id, the suite, the tree, the sender, the leaf's door, the Adds. An external Commit was read
  first and is now read at the sender's place. None is a refusal at a door: the row is admitted and the member does not apply it.
- **A vouch stated for longer than 30 days** is `leaf_vouch_presentation_invalid` where the host hands `max_term`. Before a host hands it, it looks at
  the term its devices' vouches state today: a device whose vouch states a longer term is refused at the next Commit that presents it, until it
  places a fresh vouch. `None` reads no bound, as 0.21.0 did.
- **A dropped row offered again is dropped for every row that goes whole**, not for file rows only, and is kept again after a reversal.
- **Of one owner's relays, the one of lowest rank for the period stays** (`onion::owner_keeps`); the period is `unix_seconds / 3600`, and the rank
  is the first eight bytes, big-endian, of SHA-256 over `onion::LAYER_DEAL_TAG`, the key id and the period. The owner's age removes nobody.

## [0.21.0] (2027-01-02)

What the lanes corrected after 0.20.0, and the first answers on Edge's store path. The tables are still pinned to `rc25`; the re-pin to `rc26`
(#182) is a release of its own. Each rule was read at `rc26`, and where the text does not decide a point the answer is the closed reading nearest
the text, marked "as built" on its rules page and asked of the Constitution (CIRISConstitution#338).

### What a host has to change to compile

| Where | Change |
|---|---|
| `route::RouteRow::waits`, `genesis_pair`, `identity` | no default any more: a host states each. An unset one read as the permissive answer (`ADOPTING.md`, "Four facts a host must now state") |
| `blob::CustodyRow::lapsed` | no default any more |
| `mls::branch_standing`, `branch_standing_from` | the error is `CommitWait<Id>` (was `Wait<Id>`): `Err(Wait(x))` is now `Err(CommitWait::Row(x))`, and `Err(CommitWait::Unrealised(ends))` is new (#172) |
| `mls::commit_head`, `commit_head_from` | return `GroupHead<Id>` (was `CommitHead<Id>`): the old value is `.head`; read `.waiting` first (#172) |
| `seat::Refusal::AcceptanceNotCounted` | renamed `AcceptanceUnannounced` |
| `public_rooms::Acceptance::NotCounted` | renamed `Unannounced` |
| `public_rooms::NotRead` | a new variant `PublicRoomRowNotPlaced`: a `match` with no catch-all needs an arm |
| `public_rooms::public_seat`, `AgeEntry`, `NoSeat` | gone. Ask `age::public_seat(reading, held, facts, own)`, which reads the held band and answers `public_rooms::Seat` (`Open`, `BandNotAdult`) |

**Words that changed with no change of signature** (a host that compares strings): `not_a_member_node` is `public_room_not_a_member_node`;
`acceptance_not_counted` is `membership_acceptance_unannounced`; `public_seat_no_adult_entry` is `public_seat_band_not_adult`. These are the
text's names.

**Deprecated, each with a typed twin that answers the same** (a build that denies deprecation fails on them): `manifest::count_of`,
`root::detail_of`, `Root::counted`, `Root::refusal`, `Root::void_reason`, `Root::grant_in_force`, `Root::halt_in_force`, `Root::rebind_counts`,
`erasure::purge_counted`, `seat::stalled_recovery`, `seat::root_reading`, `seat::recovery_verdict`, `standing::detail`, `trust::Accepts::refusal`,
`trust_rows::refusal`, `trust_rows::standing`, `window::LoneAdmission::reason`. The note on each names its twin (`*_why`).

### New facts, each with a default

| Fact | Default | Read by |
|---|---|---|
| `root::RootGrant::acknowledges()` | none | a receipt of a root's act names the acts it acknowledges; with none, no act is settled |
| `root::RootGrant::cut_threshold()` | `None` | the host's fact that `t` voices can cut the act a row names (CC 2.7.5) |
| `mls::LeafVouchRow::vouch_suite()` | `None` | the suite a vouch states; only `mls::vouch_door` reads it |

### What reads differently on rows already stored

- **A deputy's act is in force** (#236, #186). 0.20.0 concluded a deputy's act and then did not read it as in force. Now a deputy's takedown takes
  down and a deputy's withhold holds, in an ordinary, a private and a public room. Three more corrections with it: an edge is not voided when the
  roster grows beside a second duty holder; a deputy's lone removal of an agent's key concludes; a deputy key that was revoked no longer acts.
  An agent may be the deputy (`DEPUTY_ACT.md`; 110 cases in the model, 3,744 through the crate).
- **An agent may hold a conferred duty seat** (CC 4.5.4), in an ordinary, a private and a public room: by its own acceptance and its owner's
  signature, with its agent seat as the seat's membership condition. It does each lone act of the duty; it is no voice in a conferral, a
  withdrawal, a recall or a lift; it keeps no room from locking; its seat ends with its owner's binding, its key's revocation, its own
  withdrawal, a moderator's lone removal of its key, or the end the seat states (`DEPUTY_ACT.md`, "holder"; 73 cases in the model, each through
  the crate in three arrival orders). Not built: an owner in a minor band, an owner who leaves the room, an agent as a candidate of an election.
- **A holder whose seat's stated end has landed acts no more.** In 0.20.0 an act that had the landing of its signer's own stated end in its past
  still concluded where it named a head before the landing, for a person's seat as for an agent's. The seats at an act's heads are now read with
  the window rows of the act's own past, as with its withdrawals.
- **A holder's key that revoked itself acts no more from the crate's own reading**, where the revocation is in the act's past. (A host that
  supplies the key view already refused such an act.)
- **A key grant minted by a device that was taken off its person's list concludes nothing** (`key_grant_signer_not_sealer`), and a seat that names a
  further key of a person's list is that person's seat for a grant (#234, part A).
- **A Commit by a leaf that has ended** waits, settles or falls (CC 5.1, #172): it is settled where a standing Commit that realises the end has it
  in its line, it waits where no end is realised, and it falls where one is realised elsewhere. A waiting Commit is no head, spends no KeyPackage
  and gives no new key.
- **Public rooms** (no such room exists today): a request for a row that is not the room's gets the same answer whether or not the node holds it
  (`public_room_row_not_placed`, or `public_room_not_a_member_node` from a node that is not a member's); the seat is read by the person's held age
  band. `public_rooms::may_read` keeps its signature and is now `ask_row` on a held row.
- **The trust root's settled act** (CC 2.7.5): an act counted over a bundle and settled by receipts spares a revoked key's statement for every
  reader, not only for the reader that acknowledged first.
- **The lock**: the members' check on a holder's act and the end a seat's row states have classes of their own (`check_window`,
  `seat_end_window`) and are not stopped by a lock; `seat::vote::LOCK_CLASSES` has the two.

### New: the first answers on Edge's store path (`EDGE_PATH.md`)

Each is a module of pure functions over rows and facts a host states, with its rules page, model, scene file and planted breaks.

| Group | Module | What it answers |
|---|---|---|
| G1 | `onion` | the relays of the Anonymous Tier: a hop key, who may relay for a period, the deal by layer, a sender's candidates, the guard, the floor (`RELAYS.md`) |
| G2 | `mls::vouch_door`, `commit_door`, `device_duty`, `committer_duty`, `leaves_before` | the Welcome and Commit door: is a presented vouch in force, is a Commit message the rows', what a device and a committer do next (`MLS_DOOR.md`) |
| G3 | `key_plane` | what a node hands and takes unasked on the key plane, which identities it requires, the first frame on a new link, whose device list it lacks (`KEY_PLANE.md`) |
| G4 | `blob::carries_bytes_rule`, `receipt_due`, `pull_owed`, `pulls_owed`, `held_none`, `is_small` | file bytes: what a file row carries, which receipt a node signs, which pulls it owes (`FILE_BYTES.md`) |
| G5 | `link` | a direct link and showing an address, answering for a key, a dialled node before the seal, the rows a stranger needs (`DIRECT_LINK.md`) |
| G6 | `erasure::offered_again` | what a node does with a dropped row it is offered again |
| G8 | `mailbox` | who may hold a sealed envelope for a peer that is away, for how long, and from whom (`MAILBOX.md`) |
| G9 | `session`, `owed`, `epoch::grants_owed`, `epoch::current_entitled` | which occurrence holds a session; what a person owes; which epochs a key is owed (`OWED.md`) |
| G10 | `signers::location_door`, `score_door`, `ownership_door` | one row's shape, for three families |

### Refusals as typed reasons

Of the text's 413 tokens, 227 are the kernel's (38 were shown to be another layer's: bytes, a clock, a registry, a contact code). 107 are served
as typed variants whose `as_str` is the text's word, 106 have no kernel function yet, 4 are bare strings and 10 are answered yes or no only. New
typed twins: `root::Why` (41 reasons), `accord_halt::HaltState::admission_why`, `key_end::well_formed_why`, `config::names_no_head_why`,
`seat::keeps_counts_why`, and those named under "Deprecated" above. `evidence/missing_tokens.tsv` says for each token with no function which
function would serve it.

### Tests and speed

- `seat::person_keys` and `mls::members_for_commit` keep their readings across a device list and a call group, so both cost far less (#203).
- The planted-breaks script counts every plant: 42 sat below its last line and were in no count. `tools/kernel_plants_targets.py` now fails on a
  plant below the summary and on a name the shell would run.
- `check.sh` has a shard `worlds` (in 0.20.0 too), and each lane's new check is a step of a shard.

### Not in this release

- Four answers of the Constitution's session of 2027-01-02 on a deputy's act and on public rooms differ from what this release reads, and are
  built next (#238): the holder a deputy acts under stands apart in the members' check as the author does; an agent's deputy act needs its owner's
  trace consent whether or not the agent holds a seat; in a public room a deputy's key must be announced; a seated asker is told that a row is
  not held, which is no refusal.
- A further room key that leaves by its own row (#234, parts B and C); a list that removes a key it never had (#222); one act read once (#226);
  the statement voice (#228); a withdrawal's reach (#181); one list per reading (#230); an agent with several keys (#225).
- The re-pin to `rc26` (#182), with `adult` on a duty acceptance and the rule for a repeated notify or drill (#237).

## [0.20.0] (2027-01-01)

Each of the roadmap's five steps now has its rules in the crate. What was built follows the Constitution session's answers of 2027-01-01
(CIRISConstitution#338). The text they go into is `rc26`; the re-pin of the tables to it (#182) is a release of its own.

### What a host has to change to compile

| Where | Change |
|---|---|
| `moderation::item_answer`, `item_state`, `report_word`, `flag_readings`, `keep_counts` | a new argument after the item: `item_room`, the room's record the item is placed in (#177) |
| `moderation::lift_standing`, `objections_missing` | the argument `fresh` is gone (#180) |
| `moderation::Objection` | the field `signed` is replaced by `after_release` (#180) |
| `moderation::ItemReport` | `keep_row` and `landing` are `keep_rows` and `landings`: there can be several (#179) |
| `moderation::ItemRead` | a new field `withheld_secs` (#188) |
| `withdraws::taken_down` | a new last argument `lifts`, the members' lift of a holder's act (#208) |
| `root::Revocation` | two new fields, `past` and `acknowledged_first`; `Revocation::own` fills both empty (#183) |
| `seat::FoundingRefusal` | two new variants, `MembershipPrivateRefused` and `SubkindAfterFounding`: a `match` with no catch-all needs two arms |
| `seat::Refusal` | one new variant, `AcceptanceNotCounted`: a `match` with no catch-all needs one arm |

Every other new fact has a default that reads as 0.19.1 did.

### New facts, each with a default

| Fact | Default | Read by |
|---|---|---|
| `SeatRow::cosigner_author(key)` | `None` | whom a cosigner of a counted row signs as |
| `SeatRow::window_seat()` | `None` | a held row of the end a duty seat's own row states (#185) |
| `SeatRow::under_edge()` | `None` | a deputy's act names its edge, from `refs.also.under` (#186) |
| `SeatRow::commits_to()` | empty | the digests a row commits to, for what a takedown reaches (#190) |
| `SeatRow::detection()` | `false` | a notice that names a detection row (#193) |
| `SeatRow::registrant_in_minor_band()` | `false` | an owner a row places in a minor band counts for nothing (#105) |
| `audience::AudienceRow::declared_membership()`, `declared_subkind()` | `None` | what a room's record declares, for `public_rooms` and the seat rule's door |
| `cut::CutSpec::joiner_nodes(key)` | none | the nodes a joiner's key is on and whether each owner is known at federation scope; with none given, a joiner's acceptance in a public room does not count |

### Step 1, the base

**A vote is read by the person it names, and each voice of a count needs a key of its own** (`KEY_IN_ROOM.md` 2a rule 1 and 2f). 0.19.1 read an act so;
now an objection, a ballot, an answer in a window and a signature on a counted row are read so too. One key is at most one voice of one answer,
whichever persons its rows name. Only a key that two persons' lists hold is read differently.

**One count.** The fold at several tips asks the seat rule's count for a row, held to the keys the fold seats, in place of a shorter copy of its own (#223).

**A second guardian's step-down concludes** where their binding names an earlier binding (#229): a step-down is judged with the rule the owner reading
already had, that a binding with an earlier binding's offer in its past ends it.

**A row that keeps a seat across a leaving** counts by whose seat the cited leaving ended (#219).

**Every planted break of the model is planted somewhere and caught** (#220): 38 names that no check planted are settled, each by a case that flips it
or, where no answer can change by it, by taking the switch out with the reason. `tools/kernel_vectors.py` runs to its end again (#224). A copy's tie
where the room is reached only through the second key has its case (#85).

### Step 2, who moderates

- A withhold or a keep counts only over the item's own room (#177); a report counts only where its opener counts (#178); several keeps and landings of
  one report are read (#179); an objection signed after the withhold was taken back does not count for its lift (#180).
- The removal of an undefended report is held for the window before the bytes go: `moderation::removal_withheld_secs`, `ItemRead::withheld_secs` (#188).
- A reviewer is recused in three cases (#189).
- A takedown names its basis, and a notice reaches every row of its room that commits to the bytes: `withdraws::takedowns`, `seat::BASES`,
  `seat::basis_requires` (#190, `TAKEDOWN.md`); a notice on a hash match is signed by the owner of the node where it was detected (#193).
- One answer for whether a duty holder's act is in force, the members' lift included: `moderation::in_force` (#208).
- The end a duty seat's own row states closes by a held row and a landing, signed by the same key of a member; an edge's own stated end closes the
  same way (#185, `SEAT_END.md`).
- A deputy's act counts under the seat it hangs from, within the edge's scope; a deputy is no voice in any count and does nothing that is the seat's
  own (#186, `DEPUTY_ACT.md`). The cases have a person who is a member as the deputy. The act concludes; it is not yet read as in force (see "Not in
  this release").
- **The lock stops exactly four windows**: `default_content`, `default_standing`, `default_irreversible` and `community_invite`. The ballot window, a
  candidate's grace, the members' fallback on a report, the members' check on a holder's act and the end a seat's row states go on (#187,
  `LOCK_WINDOWS.md`). 0.19.1 stopped the members' check.
- A member's withdrawal of a counted conferral lowers nothing (#79, `COUNTED_VOICE.md`): confirmed as built, with cases.

### Step 3, the trust root

- The drills the holders owe, and a second notify or drill row: `accord_halt::replayed`, `Halts::drill_less` (#191). Verify's latch sequences are
  replayed through `Halts` in the crate's tests (#194).
- Emergency relief and lasting settings of the mesh: `mesh_config` (#192).
- A holder that one tip recovered is in force under the recovered key where the charters differ; a statement under a key revoked with no bound is no
  voice in a later bundle; a halt under a key a recovery retired takes hold (#183, #65).
- **A recovery counts beside a rotation.** A recovery removes a key and keeps its holder, so both tips count and the holder is one voice under either
  new key until a join names the tips. 0.19.1 read the rotation as keeping the key.
- **A voice that stands counts in that row's count, and its holder is among those the count is taken over.** A statement stands against a revocation
  where the revocation has the bundle in its past (`Revocation::past`), or, for one reader, where that reader acknowledged the bundle by a row of its
  own with no such revocation in its past (`Revocation::acknowledged_first`). Holding a bundle first spares nothing.

### Step 4, public rooms

**New: `public_rooms`** (`PUBLIC_ROOMS.md`): who reads a public room's rows and by asking whom (`reads`, `serves`, `may_read`), the joiner rule
(`acceptance_counts`), the live listings and which a reader is shown, an item and an outside reply, what a record declares (`declaration`).

**The seat rule asks it.** In a room whose first record states `cohort_subkind: public`, a joiner's acceptance counts only from a key on a node whose
owner is known at federation scope (`CutSpec::joiner_nodes`; refused as `Refusal::AcceptanceNotCounted`). A first record that declares both a private
membership and the public subkind founds nothing, and a subkind stated after the founding changes nothing (`FoundingRefusal`). A room that states no
public subkind is read as before. No room on the mesh is public.

### Step 5, minors

**New: `age`** (`AGE_BANDS.md`): the age band and what reads it, one function for each question, each asked on the node it names, refusals typed. The
model agrees with the Constitution's own on every set of up to four entries and three bindings. `SeatRow::registrant_in_minor_band` gives the owner
reading the person's band (#105).

### Tests and speed

- Five test programs in place of 110 (`rooms`, `persons`, `votes`, `messages`, `base`, and `mls_commit`): one build of the crate's tests takes about a
  quarter of the time.
- `audience::matches` allocates nothing (#116). `COSTS.md` gives what each answer on a host's path costs, measured; `examples/persist_paths.rs` is the
  bench.

### Not in this release

- **A deputy's act in force.** In this release a deputy's act concludes, but it is not read as in force: a deputy's takedown takes nothing down and a
  deputy's withhold holds nothing, because the reading asked the deputy's own seat and a deputy has none. The cases for an agent as a deputy in an
  ordinary, a private and a public room found it after this release was cut, with three more: a deputy's edge was voided when the roster grew
  beside a second duty holder, a deputy's lone removal of an agent's key never concluded, and a revoked deputy key still acted in the crate. All
  four are mended in the next release. Do not build on a deputy's act with 0.20.0.
- The lock table's own cell for the windows that go on in a locked room (`data/lock_table.tsv`).
- Public rooms: the names the text gives four refusals, and the public seat by the band as the person's own node reads it.
- The statement of `adult` on an acceptance of a duty seat, and the rest of the re-pin to `rc26` (#182).
- The trust root: a settled act that spares a statement for every reader. The root's rows carry no receipts yet.
- Three planted breaks that no test catches yet: two of the public rooms door (`joiner_signature_unread`, `public_consent_refused_counts`) and one of
  the lock (`lock_election_window_stopped`: the crate does not find the room of an election's window, so a break that made the lock stop one would
  go unseen; no answer differs, since the lock does not stop that window; #235); and the crate plants of #221 and #215.
- One act read once across a room's copies (#226), and the speed work on `seat::person_keys` and `mls::members_for_commit` (#203).

## [0.19.1]

Pinned text: CIRISConstitution `v1.0-rc24` (`c44b7c16`), as 0.19.0.

**What a user notices.** What somebody did in a room from a second phone under an older release counts as theirs: joining, leaving, a vote, an objection. Devices signed those rows under
their own name, and 0.19.0 read such a row as nobody's. No host had taken up 0.19.0.

**Corrected: a row that names its signing key as the author** (`SeatRow::author`, `KEY_IN_ROOM.md` 2a, rule 1; found by the Constitution's session). "A reader that holds one reads it as
it reads a statement of the key signed as the identity" (CC 2.6.1.7), so such a row of a key that a person's list has is the person's. Where the key had an identity of its own it
speaks for that identity alone, and for a seat of its own. Which of the two it is, is read from the row's own past first, and where that says nothing from what is held:

1. a first record of the key's own in the row's past: its own name;
2. a person's list that has the key in the row's past: the person;
3. a first record of the key's own that is only held: its own name;
4. a person's list that is only held: the person.

A first record of its own is the founding record of a list of its own, or the key's word that it is an agent's or a node's. So an agent that leaves still takes nobody with it, also where
a person's list has its key. Every act and every vote in a room is read so. 0.19.0 told a host to state `author` on every row that names one: that stands, and now holds for these rows too. A host that states `None`
on them since 0.19.0 takes that out.

**Changed: an act in a room that names a person is read by that person's list alone**: "A statement's key MUST be a key of its `iss`" (CC 2.6.1.7). Until now it was nobody's where another
list had the key as well, one of the key's own included, so a device that had been set up as an identity of its own before a person took it in could neither join nor leave a room for them.
A vote is read as before.

**Simpler: one function says by whose lists a row is read** (`lists_at_row`, in the model and in the crate), and one reads a vote on a row of its own against the base of its count
(`Persons::vote`). They take the place of four copies.

**Doc.** `mls::seated_before` says what a head gives that is held and has not concluded: nobody, as for a Commit that is placed.

## [0.19.0]

Pinned text: CIRISConstitution `v1.0-rc24` (`c44b7c16`), as 0.18.0, read with the Constitution's ruling of 2026-12-31 (UTC) on who a key is in a room
(CIRISConstitution#335, the comment "Two things that follow from the rule above": derived, ahead of its next edition).

**What a user notices.**
- Somebody who replaces a lost phone is heard from the new one everywhere. Until now what the new phone signed did not count for them on a row that does not name their
  device list, and once they had replaced every device they had, they no longer owned their nodes and agents.
- Taking a phone off one's list leaves one's rooms as they were. Until now, where a room knew somebody by that phone, the room counted one person more, and the phone kept the vote.
- A device list ends only a key it has had. Until now one person's list could end somebody else's key.
- An agent that leaves a room takes nobody with it. Until now it also took out the person on whose device list its key stands.
- Somebody who leaves a room has left it from whichever device they did it: for its counts, for a decision that is open, and for its calls. Until now a leaving under
  a second device was seen by the roster and by counts, and not by the other two.

**Changed: who a key is in a room is one reading** (`KEY_IN_ROOM.md`; #214). In 0.18.0 eighty functions each worked out whose key a signature is. Now one does, and
it takes the room and the named author from the row itself. It closes six of the seven limits 0.18.0 listed:

- **A vote on a row of its own** (an objection to a removal, a ballot, a decline) is read at its own past, where its key's end is read, and not at the row that
  counts it. An objection given before the room seated the device as an agent is the person's, and stays theirs.
- **Every row a key signs in a room is read so**: a leaving, an acceptance, the taking back of a row, a reply to an invitation, a grant placed at the room, the acts of an
  affiliation's officers, and who puts an admission forward.
- **A row that names an author other than who its signer signs as there is kept, and is nobody's** (`SeatRow::author`, now read on every row): no voice, no act, no leaving.
- **A member's seat of a key that the room has also seated as a machine** stays in the base at all times, and that key casts no vote for it. So no seating and no end of
  an agent's seat moves a base. An admission in scope `agent` of a member concludes again (0.18.0 refused it, since it would have taken a member out of every count).
- **The call group** gives a key nothing new once its machine's seat has ended, and never reads it as a device of the person whose list names it there.
- **The consent to a machine's seat is the key's own**, by its signature on the admission or by an acceptance on a row of its own. A key that two persons' lists hold takes
  such a seat by either.
- **A seat is a name's**: its kind is read from the first records of the key that the seating row's own past holds, all together, and a later word of the key in that past
  changes nothing in it. Where that past holds none, from what the host says of the ones it holds (`SeatRow::held_kinds`). What a host states as `agent` for a key whose
  records are a person's is a member's seat.

The seventh stays: a further key of a seated agent, on a person's list, still speaks there as that person. It comes with the reading of an agent with several keys.

**Corrected: how a list of keys is read** (each in 0.18.0 and before). Found by reading every small room with the model and with the crate (`check_worlds.py`,
`tests/worlds.rs`):

- **A list ends only a key it has had**: "The roster that seats it revokes it by its count" (CC 2.4.1.1). A removal by another list took the key's leaf from every call group, ended
  the owner-bindings it had signed, and made its leavings nobody's. A removal counts only where the list gave the key a place, with its consent, by a row that does not
  come after the removal.
- **Whose a seat is, is read at the row that gives it**: "it stands although the key that accepted it, or signed the founding record, has ended" (CC 2.6.1.7). So where a person
  takes a device off their list, a seat that names that device stays theirs: no base of a count moves, they vote and leave under their other devices, and the removed device
  does neither. A seat given to the key after that is the key's own, and so is one given to a key that had a name of its own by then (its first record, in that row's past). No
  record the key signs later takes the seat, and no second list. Windows read the first part so before; counts, elections and the call group did not.
- **A person's list decides before a record that is only held** what the seat of a silent row is, where that row's past has the list name the key as a person's (`held_kinds`).
- **A reading of a key's place on a list leaves out that key's own ends, and no others.** It left out every removal, and with it every later addition, since that one names the
  removal as its head: a device added after a removal was not linked to its person on a row that does not name the list ("A device added today can therefore sign a row
  written yesterday", CC 2.6.1.7), and `seat::person_keys_ever` did not have it, so the person had no live key where every earlier device was gone, and owned nothing.
- **A key acts for itself where its person's list has let it go**, for a seat of its own. The crate read such an act as nobody's, also of a key that had never been on the list.
- **A leaving that states the signing key itself as its author**, signed while no list named the key, stays that key's where a list adds the key beside it.
- **A `keeps` row reads whose a resignation is by who signed it**, as every other reading does.

**Corrected, found on the way** (each in 0.18.0 and before):

- **The author of an act is who they were at the act.** A count that judges a removal (the lift of it, the room's receipt of it, an admission of the key it removed) sets the
  removal's author apart. It read the author at the count, so a device that the room seated as an agent after the act, or that its person took off the list after it, was no
  longer theirs, and the person had a vote on their own act.
- **A roster read at the heads a row names knows who signed the leavings in that row's past.** It read them over the heads' rows alone, which need not hold the list that
  says whose device signed. Counts took such a leaver out by a step of their own. The call group did not (a Commit that kept or brought back their devices stood), nor did an
  open decision (their ballot still counted), nor a lone act (somebody who had laid `moderate` down under a second device concluded a removal at the same head; no reader
  took it as in force).
- **A leaving that a device signs beside its own removal from the person's list takes nobody out.** A reader who holds both reads it as nobody's. A later counted row that has both
  in its past read the leaving by its own past alone, so the person was on the roster and left out of every count. Both read it alike now.
- **A yes given beside one's own leaving is void by person**, as every end is: a person who leaves under one device is not kept in the room by another of their devices,
  admitted beside that.
- **A person seated by two keys** who leaves under the first leaves with both.
- **A ballot, an answer, a reply, an election's ballot and an invitation are taken back from any live device of their person.** Until now only the key that had signed them
  could: an invitation withdrawn from a second device still let the invited person in ("The inviter withdraws a proposal with the ordinary `withdraws`", CC 3.1.3.2).
- **A request to change one's own device list, taken back by the device that made it, is over.** The day's path read only an answer that says `withdraw`, and a plain
  withdrawal of the request was not heard there: a landing after it still removed the device ("A lone landing that states `landed` with the withdrawal in its past
  concludes nothing", CC 3.3.6.4). And the withdrawal of a request to add a device concluded nothing unless it also named the list's newest change, which is asked of a
  row that ends a seat. A withdrawal by another device stays no voice, on both paths.
- **An objection its person took back** is none of a lift's voices where the lift has that in its past.
- **A vote that only a held list joins to a seat is matched to it as the row that gave the seat has it.** Where a seat names somebody by a first key that their own list
  has taken off since, and another person's list names that key later, that other person's vote counted for the seat.
- **An affiliation's act that its officer's own device countersigned** decides nothing, also after the affiliation has seated that device as an agent.
- **A key the counted row names** (the holder of a duty that is withdrawn) is that key where the room has seated it as a machine: the person whose list names it keeps
  their vote on it.

**New.**
- `mls::seated_before`: who a Commit will read as seated, asked before it is a row: the room's heads, and the ids of the other rows it will name; the persons and the agents by
  name, or the least id that is missing (#217, for CIRISEdge#1301). The same two steps `mls::members_for_commit` takes its members from.
- `SeatRow::held_kinds`: what every first record of a key that the host holds says of it, for a seating row whose own past holds none.
- `window::unwithdrawn_in`: the answers that stand, each taken back by its person from any live device, as the window's own count reads them. `window::unwithdrawn` still matches
  the signing key alone.
- `seat::place_reading` (the one reading of a place's kind), `Seats::roster_keys` (a room's roster split into its persons and its machines).

**Gone, as 0.18.0 said**: `seat::needs_middle_pass`, `seat::Links::ends_only`, `seat::is_machine_key`, `seat::is_machine_person`, `seat::machine_of_person`,
`CutSpec::held_records`.

**What a host does** (ADOPTING, "Who a key is in a room").
- State `SeatRow::author` on every row that names one: its `iss`, and on a resignation its `member`. `None` on a counted row. Until a host does, such a row is read by its
  signer alone, as before.
- Fill `SeatRow::held_kinds` on a row that seats a key. The scope it states may stay as it is: the kernel reads the kind itself.
- Take out what stood in for the call group: a key for which `seat::machine_seated_in` answers true need not be left out of a person's devices any more.
- Ask `mls::seated_before` in place of a copy of its steps.
- Ask `window::unwithdrawn_in` for the ballots a count is taken of, where a host shows them or names them in a landing.
- Give `seat::Links::with` every row of a list, the removals included. It said before that a landing of a removal must not be passed.
- The author of content stays the host's to read, with `seat::machine_seated_in`.

**How it is checked.** `check_key_in_room.py`: 207 scenes in four orders, 42 planted breaks. `check_worlds.py`: nobody chooses the scenes; it makes every room of three persons
and one agent's key with up to three events among twelve (admissions, leavings, removals, a lift, a change of the device list), each with every past it can have: 5,072 rooms.
Ten sentences of the ruling hold in every one (the eleventh is the limit that stays), and two on what a removal from a list leaves alone. The crate reads the same rooms and
gives the same answers (`tests/worlds.rs`: 446 of them are kept as a scene file, and all 5,072 were read for this release). `check_shapes.py` writes each scene again in every shape the wire allows.
`check_one_reading.py` and `tests/one_reading.rs` read the source of the model and of the crate, and fail where another function maps a key to a person without a reason on
their list. `tools/breaks_planted.py` reads the models and fails where a planted break is written down and no check plants it.

## [0.18.0]

Pinned text: CIRISConstitution `v1.0-rc24` (`c44b7c16`), as 0.17.0, read with the Constitution's ruling of 2026-12-31 (UTC) on a key's kind
(CIRISConstitution#335: derived, ahead of its next edition, and departing from the tag's sentences on purpose). CIRISVerify reads the same
rule from 27.4.1.

**What a user notices.** Nothing with the apps as released.

**Changed: a key's kind is read at its place** (`KEY_KIND.md`; CC 8.3.4 "A key's kind across its records", CC 2.4.1.1, CC 2.6.1.7,
CC 3.2 "Who owns a key"). A key is a machine's (a node's, an agent's) in a place where the row that gives it that place is the key's own
word that it is one, or has that word in its past. A row the key signs in that place is read with the place's kind. A word that the placing
row neither is nor has in its past changes nothing there, whenever it is held or signed later, and no end of a key is read for its kind.
Until now a key was a machine's wherever any record of it was held (0.9 to 0.16), and since 0.17.0 the name of a person or a voice only
where the record stood against the ends of its first key. So a key that signed as its person (an admission, a removal, a vote) and says
afterwards that it is a machine's takes nothing back, whichever of the person's devices it is and whether or not it was taken off the list.

- **A seat in a room.** A key seated by a row with none of its words in that row's past holds a person's seat, whatever is held beside it;
  the room ends such a seat by its count. A member whose seating row has its `agent` word in its past is on the roster and in no count
  (`Seats::placed`, `Seats::kinds_of`); with its `node` word, seated in no room but an infrastructure community, as before.
- **A device on a list.** A key added by a row with no word of the key in its past is the person's device. Where the adding row has the
  key's word in its past the key is its own: no voice of the person, none of the person's keys (`seat::person_keys`), in no count of the list.
- **The first key of a list.** A list whose first record is no word of its first key is a person's list and stays one, whatever the first
  key signs later. Of several first records of one key, one that is no word is enough, whichever has the lesser id: they are read together.
- **A room's founding record.** Its signers and duty entries are read at the record: a key is a machine's there where the record's own
  past holds its word (`seat::founding_reading`, which takes the record's own past and nothing beside it).
- **The owner of a key.** The owner is a person at the binding where the binding has no word of the owner in its past (`seat::live_owner`).
- **A record's term.** A `user` or `accord_holder` record with the key's own machine record in its own past concludes nothing; any other
  record covers as its bytes say (`key_end`).
- **An agent's consent, a room's lock, a family's lone admission, the persons of an MLS group, a deferral seat**: each asks the seat or the
  row that gives it. An agent's removal from a member's seat is read from the seat at the removal's own heads.
- **Two rows that give one key the same seat**: a machine's place only where every one of them gives one.
- **An agent's seat is never given to a seated person** (CC 4.5.4): an admission of scope `agent` concludes nothing where a key it seats
  holds a member's or a founder's seat in that room that is a person's place. The room ends that seat by its removal first.
- **The names of a list's next change** (`seat::next_change_names`) hold every first record of the list that is held and is not in the
  tips' past, and the function takes a list named by any of its first records.
- **A one-day window's count** leaves out the same keys a counted row does: an agent's seat, a node's seat, a member's seat that is an
  agent's place, and on a list a key whose place is a machine's. Before, it left out the holders of an `agent` seat alone.
- **`seat::person_at`** answers the key itself for a key whose every place on a list is a machine's (an agent's voice's own room key; a key
  added by a row that has its word in its past), as the voices of a count already read it.

**A key the room has seated as a machine signs there as itself** (`KEY_KIND.md` 5b; the Constitution's reading of 2026-12-31 for CC 4.5.4
and CC 4.5.13). A key that a row in the past of a row has seated in that row's room as a machine (an `agent` seat, or a seat that the
key's own word in its seating row's past makes a machine's place) gives that row nothing under a person's name: no voice, no answer, no
act and no content of the person whose list names it, whether or not that seat still stands. The kernel reads the first three; the
author of content is a host's to read, with `seat::machine_seated_in`. In a room that never seated it so, it is read by its place
on the list. The seating is read at the row's own past, so a seating that arrives later takes no voice from a row already signed. The
base stays by the list: a seat such a key holds in a person's place counts as its person's, so the person has one voice and never two.
Up to 0.17.0 an agent's key never spoke for the person whose list named it, by its seat over any room or by any held record of it; the
place rule takes the held record away, and this keeps the room's own agent out of every count, window, election and duty of that room.
The crate reads it in the count of a counted row, a lift, a count's receipt, a window's answers, a duty holder's lone act and its receipt, a
countersignature, a moderator election (a ballot, a decline, the rows of its window) and `seat::persons_over` (what the moderation
readings and a host compare two keys by). Not read so in this release (`KEY_KIND.md` 5b lists the seven limits): the taking back of a
person's row by another key of that person (the key's own resignation from the room ends that person's seat there too), an acceptance of a seat, a grant placed at the room, an affiliation's officers; a vote on a
row of its own is read at the past of the row that counts it; a key no list names keeps 0.17.0's reading of a member's seat it also
holds; once a machine's seat has ended the call group still reads the key as its person's device; a key two lists hold takes no machine's
seat by an acceptance on a row of its own; and a further key of a seated agent, on a person's list, still speaks there as that person.

**A row that says nothing of the key it seats** (`KEY_KIND.md`, "A silent seating row"; `ADOPTING.md`). Producers wrote admissions of agents
before 0.18.0 with no record of the agent in their past. A host states the scope of such a row from every first record of the key it holds, so
that an agent already seated does not get a vote with this release. The kernel reads such rows itself in the release after.

**The call group: a machine's seat is the key's own** (`mls`; CC 4.5.4 "in a scope of its own", CC 3.1.4 "the signer is the member whose
leaf it is"). The key that holds an `agent` seat, or a member's seat that is an agent's place, is a leaf by its own vouch under its own
name, whoever lists it, and no person is read in by a machine's seat, an agent's or a node's. With a key's kind read by its place, the
roster read by the list alone would have made the person whose list names an agent's key a person of the room's roster.

**New.** `seat::word_of` (a row as a key's own word), `seat::kinds_at` (a key's kinds at the row that places it: what a host fills a
caller's fact of a key's kind from), `seat::kinds_at_in` (the same from a row with its past alone, for a host that states a seating
row's scope itself), `Seats::kinds_of`, `Seats::placed`, `seat::machine_seated_in` (whether a row among the rows given has seated a
key in a room as a machine: what a host asks for a statement placed at that room that the key signs under a person's name).

**What a host does** (ADOPTING, "A key's kind, by its place").
- Take the middle pass of 0.17.0 out. `seat::needs_middle_pass` answers `false` and `Links::ends_only` reads nothing; both stay for this one
  release so that a host that wired the pass compiles, and go in the next.
- Stop filling `CutSpec::held_records`: nothing reads it. `seat::is_machine_key`, `seat::is_machine_person` and `seat::machine_of_person`
  stay for this one release and answer only whether the key has a word among the rows.
- Give `seat::founding_reading` and `seat::founding_entries` the record's own past.
- A fact kept of a seated key (the subject is an agent) is read from `Seats::kinds_of`, never from a record that is merely held.
- A host that gives a seating row its scope itself (the signed bytes state none) states `agent` exactly where `seat::kinds_at_in`
  answers `agent` at that row, and never from a record that is merely held or held later.
- A row that gives a machine its place names the machine's word: its `node` or `agent` record, or the owner-binding it cosigned. Without it
  the entry gives a person's place, or for a node listed in an infrastructure founding nothing.
- A statement placed at a room that a key signs under a person's name is not that person's where
  `seat::machine_seated_in(rows, law, spec, room, key)` answers true over the statement's own past. The kernel reads a voice, an answer
  and a person's act so itself; the author of content it does not.

**What it costs** (the Constitution's words, shortened). A machine whose rows never carry its word reads as a person's, as a fresh `user`
key does. A key can read as a person's in one room and a machine's in another. A key seated as a person's whose word turns up later
keeps that seat until the room removes it.

**Not in this release.** A key that has a person's record and a room record, read once per room (the next release). The keys an owner adds
to an agent. A seat of scope `agent` is an agent's seat whether or not its row has the key's word in its past: it gives no person's place
and no vote. The `agent` fact of a withdrawal's target stays a host's fact from `seat::agent_keys`.

**The reference model.** `seat.word_of`, `seat.kinds_at`, `Seats.kinds_of`, `Seats.placed`, `seat.placed_at`, `seat.agent_places`;
`seat.kinds_at_in`, `seat.person_seated`; `seat.one_head_state` carries what every first record of a list says. `check_key_kind.py` is
rewritten: 14 words, 76 places (each in three orders, in one pass and with the device links), 7 terms, 24 planted breaks. The standing
rule, `STANDING`, `LINK_ENDS` and the middle pass are gone.
A place that lands after a day is given by the request or the proposal, never by the landing: one case each in `check_roster_change.py`
(a key added to a list) and `check_family_lone_admit.py` (41c4).

**A test that had gone quiet.** The unit test that holds a window's two readings of a base equal
(`prefilled_scopes_answer_as_scopes_read_when_asked`) seated no agent from 0.13.0 on: the lock stopped its admission, so a base that kept
the agents read the same as one that left them out. It now states that the lock is not read, seats a key as an agent and then as a
member, and fails unless more than 200 of its rooms have such a key.

## [0.17.0]

Pinned text: CIRISConstitution `v1.0-rc24` (`c44b7c16`), as 0.16.4. Found by the review of CIRISPersist.

**What a user notices.** Nothing with the apps as released.

**Corrected: the name of a person or a voice in a room is typed by what stands** (CC 8.3.4 "A key's kind across its records": a record
"types the identity the key founded ... only where it stands against the key's own ends"; `KEY_KIND.md` 3g). A room seats names: a person's,
or in a private room a voice's. The owner readings asked a name so, and since 0.16.3 and 0.16.4 a person's and a voice's own list did. A
room still asked the name as a key is asked, so a record that a first key signed of itself after it was taken off its list read as the
person's own word. Now such a record takes nothing from the person or the voice:

- the member keeps the seat in the room, where the record says `node` (`Seats::roster`, the members of a count);
- the member stays in the base of the room's counts, where it says `agent`;
- a room that one person founded stands, a founding record's duty entry stands, the duty seat stands, and the room is not locked
  (`seat::founding_reading`, `Seats::holders`, `seat::room_locked_in`);
- a founder of an infrastructure community keeps the founder's seat, and the holder of a deferral seat holds it as a person
  (`seat::deferral_seat_at`);
- a family may let the person in by its lone admission;
- the person stays among the persons of an MLS group (`mls`).

A first key that is still on its list and says it is a machine's types the person, as before. A list's own count asks keys, as before, and
so does the consent of an agent's seat, which asks about the key that acts. `check_key_kind.py` NAME_CASES (22 cases),
`check_family_lone_admit.py` 41b to 41d, `check_commit.py` DN.1 to DN.3 (the persons of an MLS group).

**New: the middle pass** (`seat::needs_middle_pass`, `seat::Links::ends_only`). A removal from a list is in no room head's past, so a name's
kind is read with the ends of its first key from the counted row's own past and from the rows that concluded in the pass before. The first
pass has no pass before it: a row can conclude there only because a person was left out of a count. So a reader makes that pass again with
its own rows beside every row's past, where they take a typing from some name.

**What a host does.** A host that runs the passes itself (CIRISPersist does; a host that reads through it changes nothing): between a pass
with no links and the pass that reads its links, ask `seat::needs_middle_pass`; where it says yes, conclude once more with
`Links::ends_only` of the first result in `CutSpec::links`, the rule run through `Links::rule`, and take `Links::of` from that result
(ADOPTING, "The middle pass"). The fixture `key_kind.json` states under `names` what the three passes read and, under `without_middle`,
what two passes read where that is wrong. And a host that adds a name to a row it presents never adds a row that came later than the row.

**Also.** `seat::machine_of_person` reads which removals of a first key landed from the rows of the lists and of the keys alone, and
what an end reaches from the whole set, so that a room's seat can ask it. A test that a device list with removals does not multiply the
cost of a reading (`tests/list_memo.rs`, #203).

**The reference model.** `seat.name_node`, `seat.named_agents`, `seat.name_agent`; `seat.machine_kinds` with `STANDING` and `LINK_ENDS`;
`seat.person_row_stands` over the lists' own rows; `seat.concluded_linked` with `seat.ended_rule` and `seat.ends_take_typing`. Five planted
breaks in the model (one of them read by two checks), fifteen in the crate.

## [0.16.4]

Pinned text: CIRISConstitution `v1.0-rc24` (`c44b7c16`), as 0.16.3. Found by the review of CIRISPersist.

**Corrected: a key's later first record** (CC 2.4.1.1 "Which record begins a self"; D18 of `PERSONS_AND_DEVICES.md`: every first record of one key is
the one head of its list). Which of two first records has the lesser id never matters now. It did in three places:

- **A first key that a counted removal took off its list stays off it** when the key signs another first record of itself: a person's first device, and
  a voice's first room key. The crate asked whether the removal reaches the list's first record in the graph's own past, while a list is read with
  the record of the lesser id as its head; a later record with the lesser id was in no past of the removal, and the key read as one of the person's
  keys again (`seat::person_keys`, the voices of a count). `check_key_kind.py` LIST_CASES.
- **Beside a removal that landed after a day, such a record is a row of the key, so a sign of life** (D3), as any other row of it is: that removal is
  never final. The crate read it so. The reference model did not, and it could not read a list whose later record names a row of the list.
- **`seat::roster_change`**: of a key's first records the first one held founds the list, a later one changes nothing, and a list's changes are the
  same whichever of its records names it. The reference model named the record of the lesser id as an admission of the first key, also after its
  removal.

**Corrected: the first room key of a voice is read as a person's first key is** (CC 2.4.1.1 "Which record begins a self": "The founding records
of a voice are read the same way within their one room"; `KEY_KIND.md` 3f). A record that a person's first key signs of itself types the person only
where it stands against every end of that key (`seat::machine_of_person`). A voice was not asked so: its name is its first room key, and any record
of that key typed the voice. So a first room key that the voice's other keys had taken off the list, and that then said it was an agent's:

- read as its own key, which is the voice's name, and so as one of the voice's keys again (`seat::person_keys`, the voices of a count);
- made the voice read as an agent's, which owns nothing, so the nodes its keys had bound in the room had no owner (`seat::live_owner`,
  `seat::live_owner_in`).

Now such a record types the voice only where it stands against the ends of the first room key, as for a person: the key stays off, and the voice's
other keys keep their nodes. `check_key_kind.py` LIST_CASES (five cases), `check_node_claims.py` N5.16 to N5.19.

**What a host does.** Nothing.

**The reference model.** `seat.one_head_state` (the head of a list names nothing), `seat.roster_change`, `seat.roster_keys`, `seat.room_removals`,
`window.outcome`; `seat.founds_person` (a voice's founding too) and `seat.owner_voice`. `seat.present`, which writes the rows a fixture's cases
leave out, leaves a record that states `node` or `agent` as written. `check_roster_change.py` has four new cases, each also on a voice's list, and
three planted breaks; `check_key_kind.py` and `check_node_claims.py` have two more between them; the crate has three.

## [0.16.3]

Pinned text: CIRISConstitution `v1.0-rc24` (`c44b7c16`), as 0.16.2. Found by the review of CIRISPersist.

**What a user notices.** Nothing with the apps as released. CIRISPersist refuses to write a node's key onto a person's list of devices; a row made
without it is now read as the rules page says.

**Corrected: a machine's key on another key's list is its own key** (CC 2.6.1.7: an occurrence "never binds a `node` or `agent` key under an identity
whose genesis record is `user` or `accord_holder`"; `KEY_KIND.md` 3d; `check_key_kind.py` LIST_CASES, and a node's key as the signer of every
case of `check_acts_by_person.py`). An agent's key that a person's list names was read so already. A node's key was read as one of the person's
devices. Now, a node's as an agent's: a row it signs is no voice of the person in a count and no act of theirs; it is none of the person's keys in
`seat::person_keys`, so nothing that goes to a person's keys goes to it; and it is in no count of the list. The same on a voice's list of room keys.
The person's other keys speak and count as before.

**Corrected: the person map of a count reads the key records a host holds beside the rows** (`CutSpec::held_records`), as every other reading
of a key's kind does (`KEY_KIND.md` 4). It read the rows alone, so an agent's key counted for the person whose list named it where its record
was not among them.

**Corrected: the key that founded a list, in the list's own count** (`KEY_KIND.md` 3e). It is left out as a machine's only where the list's founding
record, or a row in the past of the change, says so. A record of that key that is only held beside a change takes nothing from a change the list
has made. A first key that is off its list is none of the person's keys, whatever record it signs.

**What a host does.** Nothing new to call. Go on handing every key record you hold in `CutSpec::held_records`: a count's voices and
`seat::person_keys` read them now too. A reading you keep must be dropped when a key record arrives of a key on a list it read (ADOPTING).

**The reference model.** `seat.rep_of` keeps its answers per set of held records as well as per set of rows.

## [0.16.2]

Pinned text: CIRISConstitution `v1.0-rc24` (`c44b7c16`), as 0.16.1. The sentences marked "next edition" are ruled with the Constitution.

**What a user notices.** Of two devices, one wiped and ended by its own key, the other decides alone what goes on the list. A request for a change of the list that waits hides no other change from the device that made or answered it. A room gets
a new key also where a device that has gone had its key passed on by another device of the same person. A reported message whose withhold the members lifted stays behind the notice, also when the moderator takes the withhold back.

**Corrected: a key that ended itself, in the count over a person's list and a voice's list of room keys** (CC 3.3.6.4: "Both thresholds are counted over it, less each key whose own revocation is in the past of the change"; `check_self_line.py`).
Such a key is in neither threshold of a change that has its revocation in its past, in either lane, on both paths. The key lane is read through `CutSpec::key_view`.

**Corrected: an act that is not in force puts nothing behind it on such a list** (CC 3.3.6.4: "A proposal that is open, refused or withdrawn is no successor, whoever acknowledged it"). A reader that signed, answered or marked an open request lost a
change beside its head. New with a default: `line::LineSpec::draws_none`.

**Corrected: whom a room's key reached** (CC 4.4.3.22, next edition; `check_epoch.py`: 34 cases, and every set of up to four rows of a mint with every set of keys that may have it). **0.16.1 told a host to pass the minter's own rows alone. Pass every
held row that names the minter instead.** `EpochGrant::signer` and `EpochGrant::concluded` (new, with defaults) say which rows are the mint's; a rotation is also due where the minter itself may not have the key. A host that answers neither mints
more often than it must, and never too seldom.

**Changed answer: `key_grant::concludes`, a device as the minter** (CC 3.3.2: "an active member occurrence"). A live device of a person, or room key of a voice, that the room's roster holds under another key may mint under its own key and signs its own
grants. Such a grant concluded nothing before, and does so at a reader before 0.16.2. A mint under the voice's own name reads as before.

**New: `seat::election_now`**, the election as it stands for a member's node: who has voted, who has won so far, what is missing, and exactly what the winner's acceptance names (`check_election_now.py` builds that acceptance in every world of the
election's cases, and it seats the winner). ADOPTING now also says what each row of an election must have in its own past.

**New: `moderation::item_answer`**, `item_state` with what each report makes of the item, and with the members' lift by objections as an input.

**What a host does.** Pass every held row of a mint and answer `EpochGrant::signer` and `concluded`. Ask `item_answer` in place of `item_state` where members lift by objections. Present a `ballot:moderation_action` that says `for` and names a head as
the keep row, never as a vote (WIRE_MAP). Everything else is called as before.

**The reference model.** `seat.list_revoked` reads a list's ended keys only where some row of the past is a key's own end, and a window reads it once for a request. No answer changes; the model checks run as fast as they did in 0.16.1.

## [0.16.1]

Pinned text: CIRISConstitution `v1.0-rc24` (`c44b7c16`), as 0.16.0.

**What a user notices.** Once a device is off somebody's list, each room that person is in gets a new key before anything more is written there, however the device went off, also when it ended its own key.
A room gets no new key where everybody who got the last one may still have it. Keys that a removed or lost first device put on a list by itself do not speak for each other to somebody who already holds the owner's own change.

**New: `epoch::seal_under_entitled`, and `epoch::rotation_due`** (CC 4.4.3.10: "A rotation is due at a minter when its current epoch key was wrapped to a device that is not entitled at the minter's head"; CC 4.4.3.22: "A
mint reached a key exactly when a row of the mint names that key in `recipient_key`"; `check_epoch.py`: 11 cases, and 19,531 histories to six events). Before a sealed write a writer asks whether everybody its current key was wrapped
to may still have it. It reads who got the key and nobody else's rows. New with a default: `EpochGrant::recipient`; left out, every write mints. **Ask this in place of `epoch::seal_under`**, which reads the
rows of `seat::room_removals`: a device can go off a list by no row that is a removal, and `room_removals` missed some that are.

**Corrected: `seat::room_removals`** names the removals from a member's list also where the member's FIRST key is off it (the member keeps the seat in the room under that key, and the list was looked for by the keys still live on it),
a one-day removal presented as ADOPTING says, and one the last approval completes. It says what changed; whether a new key is due is `seal_under_entitled`'s to say.

**Changed answer: `seat::roster_change`** for a landing whose request is the counted change itself, and for the answer that completes a count: `Removal` or `Admission`, where it was `Other`. A landing
the reading does not hold, and an answer to a change whose count is not met, are `Other`.

**Corrected: the reader's line over a person's list and a voice's list of room keys** (CC 2.7.8, CC 3.3.6.4; `check_self_line.py`). A later change that names a change the reader holds void is counted without
every change void for that reader and what is built on one. Only the change asked about was left out, so two changes that one key carried alone gave each other their voices. A list without such changes reads as before.

**Faster: one-day changes built on one another** (`tests/list_memo.rs`). Each further one made reading the list 20 to 30 times as long: five took half a minute, optimized. They take some milliseconds. `seat::RosterMemo`
keeps now, for the reading in hand, which landings stand and which counts are met, each under every row it was judged over. A host whose `CutSpec` returns a memo from `roster_memo()`, or that uses `SeatCut`, has nothing to do. New,
with a default: `CutSpec::landing_stands_in`; a spec that has no memo of its own answers it as `SeatCut` does.

**What a host does.** Answer `EpochGrant::recipient` and ask `epoch::seal_under_entitled` before a sealed write, with your wrap set as `entitled` (ADOPTING, "A room's content epochs"). Everything else is called as before.

## [0.16.0]

Pinned text: CIRISConstitution `v1.0-rc24` (`c44b7c16`). The halt's rules are settled with the Constitution (2026-12-27) and get their sentences in its next edition.

**What a user notices.** Nothing by itself: a host has to ask. Then: every halt of a holder counts by itself, so a second one that comes while a first stands is never lost; a halt one holder signed
lasts its fuse (24 hours where the charter states none) and no longer, however many were signed; a majority's confirmation or resumption counts whichever came first, it or the halt, and a later change of
holders undoes neither.

**New: `accord_halt`** (`models/causal_kernel/ACCORD_HALT.md`, H1 to H11; the model first). `accord_halt::Halts::new(root, reader, halts, lifecycle_rows)` answers
`paused()` (the act gate's question, asked before every effectful act of an agent), `state(halt)` (`HaltState::{Unreached, Waits, ToLatch, Stands, Lapsed, Resumed}`), `count(row)`
(`Count::{Counted, Short, Waits, Replaced}`) and `record()` (what the host writes down after each accord row or bundle it admits). No clock is read: the host hands in the elapsed
time since the latch. A fact it leaves out keeps the agents paused. See ADOPTING.

**Changed answer: `Root::halt_in_force`.** Where sibling bundles are in force at a reader, a live holder of ANY of them halts. It asked for a holder common to them, so a holder only one of them seats stopped
nothing until a join. A reader with one bundle in force gets the answer it got. Grants and later bundles are counted as before.

**New on `RootBundle`:** `halt_fuse_secs()` (default: absent, which means `root::HALT_FUSE_SECS`, 86400), and `Root::halt_fuse_secs(reader)`: the fuse in force, the longest where siblings differ. Present the
charter's member.

**Corrected: a room's encrypted group does not stop because one device was removed** (`mls::branch_standing`, `commit_head`, `members_for_commit`, `vouches_for_commit` and what reads
them). The removal or revocation of a device's key counted against every Commit that carried the device, unless it named the device's vouch: other members' Commits stopped standing and
the group had no head. It counts now only for a Commit that has it in its past (CC 5.1): the Commits before it stand, and the next one takes the device out. A second person's list that
names the key is read the same way. In every release from 0.6.20 to 0.15.0; a group stopped by it has its head again, with nothing to send. `members_at` and `leaf_vouch_live` are unchanged.

## [0.15.0]

Pinned text: CIRISConstitution `v1.0-rc24` (`c44b7c16`). The report rules are agreed with the Constitution and get their sentences in its next edition; until then its CC 8.3.4 lists them as open.

**What a user notices.** A reported item no longer disappears for want of votes because a moderator acted on it. An item whose withhold the moderator took back is
shown again; one the members lifted stays behind the consent gate; one whose withhold fell with the moderator's seat is gated, or shown where another moderator or the members kept
it; an item a moderator kept stays kept after that moderator leaves; and where several reports of one item were made, a decision on one (a keep, a count of ballots, a withhold) answers the others too, except one made after that decision was seen. An item is
removed only on a report that nobody answered and on which no ballot was counted. Where the host cannot say, the item is gated, never removed.

**Breaking for a host** (`models/causal_kernel/REPORTS.md`, rules R1 to R13; the model first)
- **One reading.** `moderation::report_word` (words `ReportWord::{NotAnswered, Standing, TakenBack, Lifted, OutOfForce, CannotSay}`, non-exhaustive) is the one
  reading of a report after a withhold, computed from the rows beside `seat::content_withhold`. `Readings` loses `withhold` and `lifted` and gains `word`; it is
  `#[non_exhaustive]` now: build it with `Readings::new(opened, vote)` and set `keep`, `taken_down` and `word` (`report_word`). `report_state` reads `word`.
- **`moderation::item_state`** has new inputs and reads the same word: `(c, law, spec, item, own, reports: &[ItemReport], &window, now, cannot_say, report_class)`; it no
  longer takes `same_author` or `vote`/`window_closed` (every report states its own `Readings`; present each as `ItemReport::new(id, readings)` and set `landing`
  (the row where its ballots landed) and `keep_row` where you hold them). `Item` is non-exhaustive and gains `Removed` and `TakenDown`. `item_held_for` still
  takes `same_author`.
- **`moderation::keep_counts`** (new): whether a moderator's approve-to-keep counts. Fill `Readings::keep` from it, no longer from `seat::act_in_force`: a keep does not fall
  with its signer's seat.
- **A fact the host does not give reads `cannot_say`: gated, never removed.**
- **The producer's duty (R9).** A new report after a release (a withdrawal of the withhold, or a lift) is a new matter only where it has the release in its past:
  a producer that holds the release names it (`refs.also.cites` or its head). A report that does not name it is answered by the withhold's end.
- `ModerationRow::landing_of` (default none): on the row where a report's ballots landed, the report it landed.
- Seat lane, new and public: `seat::lifts_of`, `seat::seat_ends`, `seat::row_counts`, `seat::persons_over` and `seat::same_person` (the persons reading is built once per withhold); `moderation::flag_readings` and `moderation::word_of` (the item's withholds read once). A withhold counts at a reader unless an end of its
  signer's seat is in its past and the key was not seated again after it there, or a seat end is held that it is not in the past of and no row the reader (any device of their person) signed has it in its past and not
  the end. The seat is the one the act stands on (`seat::seat_key`, new and public): its signer's own where that key holds the duty at the head the act names, else that of the key it speaks for. A counted unseat ends the seat of the key it names only; a lay-down and a resignation end the person's seats, from whichever device they were signed.

**An agent's or a node's key** (`models/causal_kernel/KEY_KIND.md`; the model first)

What a user notices: an agent's or a node's key can no longer become an owner, a founder or a voter by a later `user` or `accord_holder` record of its own: where its owner-binding was withdrawn or not held, the kernel used to read such a key as an owner, and now it reads it as a machine's in every reading. A key that was taken and then evicted from a person's roster cannot turn the whole person into a machine by signing an `agent` record of itself; the person's other devices keep their votes and the person keeps what they own. A machine's key whose `node` or `agent` record states an end stays ended: a later `user` record of it gives it no longer term.

New for a host:
- `SeatRow::target_kind() -> Option<MachineKind>` (default `None`, which types nobody) and `seat::MachineKind::{Node, Agent}` (non-exhaustive): the `{target_kind}` of an owner-binding. Present it from the family name's dimension (WIRE_MAP 7.2).
- `seat::is_machine_key(c, law, spec, k)` and `seat::is_machine_person(c, law, spec, k)`: the two asks of the one reading. The first asks the KEY (a row the key signed itself types it `node` or `agent`, whatever else is held and whatever became of the key since); the second asks the PERSON a genesis key names, which a typing row types only where it stands against the key's ends (in the end's past, or named by it). Fill a caller's fact (a trust-root grant's or a manifest's `identity`) by them.
- A row another key signs over a key types nobody, however it is held (`CutSpec::held_records`).
- A host that remembers an owner's answer drops it when any record of the owner's key arrives.

Changed answers: only the cases above: a key typed a machine's by one of its own records, and a `user` record after it. A key no row types is read as before, with one lookup. An agent known only by its owner-binding's `target_kind` is now recognised as one by `agent_keys` and `agent_keys_of`, so it is in no count of members and its consent is read as an agent's.

**The route row in force** (`route::in_force`). A device that restates its address many times keeps a usable one: with the newest row and the row it supersedes held, that row
is in force, and the answer no longer asks for the rows before them. A reader that still holds an older row, and not the rows between, is `Undecided` as before. No rule and no API changes.

**The rest.** `check_call_groups.py` holds which MLS rows of a room's other calls a store may leave out of a question (ADOPTING). `conferral_content.json` gains a reader's own reply as the acknowledgement that keeps a message after its key's removal. `check_reports.py` and its fixture section (`moderation.json` `reports`), `tests/moderation.rs` `what_a_report_is_after_a_withhold`, and a crate plant for every
model plant.

Ruled 2026-12-26: a duty seat held by a minor counts until the members recall it, and no node reads an age row for who holds a duty. The models of the void of a duty appointment (`MinorVoid.tla`, `MinorVoid.lean`, `VoidAt`, `Inv_GraduationLeavesVoid`, `Inv_VoidKeepsWhatStandingLifts`) are removed; `MinorSuspend.tla` and `StandingProtection.tla` read a person's band only for standing protection. No crate source changes for this.

## [0.14.0]

The seat rules of CIRISConstitution rc24 `c5bf97f0` (rules page `models/causal_kernel/SEAT_RULES_0_14.md`, each rule with its sentence, a case and a planted break).

**What a user notices.** Nothing by itself. It lets apps finish four things: when somebody leaves a room or is removed, the people who remain can keep that person's earlier messages in view, alone in a chat of two, and in a locked room too; somebody asked to act for a moderator no longer becomes one; a refusal of a person that a host states incompletely holds rows back where it let everything in; and one message that has not arrived no longer holds back the later ones of a refused person in a shared room.

**Breaking for a host**

- **A deputy's edge seats nobody** (CC 4.5.5). An offer over a community (not its founding row) whose scope is a duty there and that states
  `under()` now concludes nothing, `Conf::Own` or `Conf::Seat`, accepted or not, the lone holder included. Until now a lone holder's edge to a
  member made a full holder. **Present the conferral of a lone holder who is a listed founder as `Conf::Own` with no `under()`; any other lone holder (an elected one, say) confers by the counted row, `Conf::Group`, which one voice carries.** A host that filled `under()` in from a
  holder's seat must stop (`under()` is only what the wire states): its conferrals seat nobody, with no error. Not touched: scopes that are
  no duty (`detect:*`, `infra:*`, licence, owner, a delegation over a key object), counted rows, rows with no `under()`, and a hop that hangs
  from a root grant's seat (the charter decides it, as before).
- **An `infra:*` name in a record's `duties` declares no duty** (CC 4.5.13, Roles): it is read as if absent, in what the record declares and
  in the founding refusal (`founding_duty_unheld` is no longer asked of it). The list is read from the record's first version alone, as it
  was. Every reader of the list now reads it the same way (`record_duties`), so a roster word (`member`, `agent`) in it is ignored in the
  counts of a leaver too, as it was in the founding rules.
- `Seats::stands_at` and `holders_at` read the seating offer's stated end: not the reading for a duty seat, whose own end closes by a
  landing. Ask `stands` and `holders`. (Documentation only: no answer changes.)
- A lock that stops no keeps row: `LOCK_CLASSES` gains `keeps` (`may_conclude`), and `data/lock_table.tsv` `membership:{stage}` says
  `keeps=exempt`. A host with its own copy of the table adds the label (`tests/lock_table.rs` holds the crate to the file).

**A refused peer** (`refused_peer`, `refused_peer_gather`; found by Persist running the gather beside its own door)

- **A refusal row that states no subject waits.** A held `config:refused_peer` or `config:admission` row whose `subjects()` (the wire's `sub`) is empty, signed by the node or a key of its live owner (a stranger's is ignored), used to be
  ignored, so every refusal was ignored and every row taken. Now `Reader::take` and `Reader::bytes` answer `Waits(that row)` (the least id) for every row, and the
  gather answers the same where the row is given beside `Refusals(node)`; the arriving row itself is not held and never waits on itself. A refusal about another node (a subject stated) stays ignored
  and never makes this node wait. `touched_by(Refusals(node), row)` is also true for such a row.
- **The flag `concluded` of the arriving row is read by line 2 alone.** `step` and `Reader::take` no longer wait on a row that has not concluded: with no refusal in
  force, or a row from nobody refused, the answer is `Taken`. For a row from a refused peer, an end that has not concluded ends nothing, so line 2 does not take it;
  lines 1, 3, 4 and 5 do not read the flag, so a counted row that lacks voices is still stored where one of them takes it.
- **A gap behind `prev` does not make a content row wait** (CC 3.1.3.2). New provided methods on `RefusedPeerRow`: `is_content()` (default `false`) and
  `prev_names()` (default empty). The gather ignores a `Waits(x)` of the arriving content row where `x` is named only as prev or further_prev, and reads the answer
  over the rows held. The host's `in_past` names, among the rows not held, one that is not behind prev first. The missing past can leave the answer the same or
  stricter except for a seat or a binding behind the gap, which can make it more permissive (as a row not yet held does): see ADOPTING.md. No adapter has to
  change: with the defaults every gap waits as before.
- **`RoomKeyAnswer::Waits(id)` and `Yes::Waits(id)` are new variants** (both `#[non_exhaustive]`, a minor release): a claim and a yes wait while a refusal row that states no subject,
  or several with this node among them, signed by the node or its owner, is held. In the gather, `claim` and `yes` do the same.
- A content row with a gap only behind prev gets the answer the same row gets without that predecessor (`prev_equal_problems`).
- Host duty: hand over an arriving owner-binding only when both statements are on it.

**Added**

- `seat::Act::Keeps`, the act `keeps` of the acts table. **Take the crate and `data/governance_policy_acts.tsv` together**: a crate before 0.14.0 does not know the act and refuses the new table whole.
- `seat::keeps_counts(p, law, spec)`: whether the `membership:keeps` row `p.row()` counts (CC 3.1.3.2, "The tips"). Present the row as
  `SeatKind::Other` with `obj()` the room, `head()` the roster head it names, `to()` the member whose end it extends and `cites()` the rows
  it cites; answer it from the `other` callback of `seat_rule`, or ask it directly. It extends the ONE cited row that is a removal or a
  resignation of that member, compared by person (none, or two: it concludes nothing, `keeps_cites_no_end`; a cited end is read whether or not it counts itself, any held row of the keeps row's past, and one that does not count adds nothing). The count is the removal's: the
  members at the head less each seat whose end is in its past, counted by person, the agents out and the member the row is about apart, the room's protocol over them with the community's
  floor of two voices; where one voice remains, that voice's signature meets it. The Python twin is `seat.keeps_counts`
  (`check_keeps.py`). The row names the newest heads in its own past, as every counted row does (after a counted removal it names the removal; after a resignation the head stays). A family under `founder_only` counts its founders as its removal does. The ended seats are taken out by key: a person whose other room key still sits is still counted. **Not in this release: an affiliation answers `false`.**
- What the kernel does where an elected or founding lone moderator confers `takedown` on itself and on another member by its own
  signature: both seats stand (a case, no rule changed).
- Who presents a founding row of a room or a family changes no answer: `check_presenter.py` runs every such case of the duty, lone-act and
  election checks again with each other signer as the presenter (765 swaps).

**Documented**

- ADOPTING: `stands_at`/`holders_at` and a duty seat; `under()` is only what the wire states; any signer of a several-founder founding row of
  a room or family may present it, never a person's or a voice's key list; `Conf::Own` for the lone holder's conferral; a file row's `prev` is
  only the file it revises; what `names()` of a content row and of a membership end leaves out; which MLS rows of a room's other calls a
  store may leave out of a question.
- The pin is CIRISConstitution rc24 `c5bf97f0` (the act `keeps`); no table value the kernel read before changed. The comment at
  `audience.rs` on a targeted row's producer quotes the pinned sentence.

## [0.13.0]

Voting. Pinned text: CIRISConstitution rc24 `53f85465` (202 families).

**What a user notices.** A room whose last moderator has gone chooses a new one: its members rank up to three names, and where everybody has voted the result is there at once, otherwise after a day. Until then the room is locked: everything in it stays readable, and nobody posts, joins or is removed. A family lets a person back in after they lose every key, if nobody objects within three days. A report on which votes were cast but nothing carried keeps the item behind a notice.

**Before a host ships this: a room without a moderator reads as locked from its founding**, a chat of two as any other, whenever it was founded (CC 4.5.13, no exception for small rooms). A host that has founded rooms without one gives their people the election, or a new room, in the same release. And a host with a `CutSpec` of its own answers `room_locked`, `election_counts`, `election_stands` and `family_lone_stands`: left out, every community reads as locked and nobody can be elected. `seat::election_wiring` names the ones left out of the first three; `family_lone_stands` it does not check.

**Breaking for a host**

- `moderation::Vote` gains `Uncarried`, and `moderation::Vote::read` takes a last argument `counted: Option<bool>`: whether any vote on the report was counted. `Some(false)` only where you know that none was; `None` where you cannot say.
- `moderation::item_state` takes `window_closed`, after `vote`: whether the report's window has closed at your instant.
- **Tips under different record versions now wait at their common members until the host answers three new `SeatRow` items** (CC 2.7.8, "The protocol and policy in force at a head": the record version's `consensus_protocol`, `consensus_protocol_entrenched`, `policy` and, for a room, `membership`, "compared by equality"). `seat::SeatRow::regime_entrenched()`, `regime_policy()` and `regime_membership()` each return `seat::Fact`: `Unread` (the default), `Unstated` or `Stated(v)`. **The default is `Unread`, and a member the host does not read is equal to nothing but itself**, so two tips under two different record versions wait at the members common to them. Two tips under one record version are equal with nothing read, and a host that answers none of the three still folds tips that stand on one version. Before 0.13.0 the kernel compared the protocol and a founders' seating only, so tips under two versions that differ in one of the other three folded; they now wait.

**The moderator election and the lock, as CC 4.5.13 and CC 4.5.4 state them at `53f85465`** (the model first: `models/causal_kernel/ELECTION.md`, rules R1 to R28, each with a case and a planted break).

- **Nothing signed opens an election** and there is no opening, receipt or close. `SeatKind::ElectionOpen`, the `election_open` act, `seat::election_closed` and the election-close test and fixture are gone. A community with no duty holder is locked; its election's id is named by what every node holds (`seat::ElectionId`).
- **An acceptance concludes over its own causal past and stands over the rows held** (`CutSpec::election_counts`, `CutSpec::election_stands`): its id, the lock, its set (exactly the election's ballots, withdrawals, declines, resignations and the rows that show a person has no key that stands), the electorate (a person with no key that stands is no voter and no candidate; the count reads no age row and no guardian's binding), the floor of two, the ranked count with options no first choice counts going out together, a decline struck and recounted, the ballot window and the candidate's grace on one member's own two instants, the early close where every person of the electorate has a counted ballot in the set, and the larger set standing (two different sets of equal size stand for nobody).
- **The lock** (`seat::LockLaw`, `seat::LOCK_CLASSES`, reason `community_locked`): a counted act, a proposal of an admission and every acceptance of one over a locked room are stopped; the election's own rows, a resignation, a person's own withdrawal and a vote on a moderation action are not. A host asks `seat::room_answer`.
- **Fail closed**: `election_counts` and `election_stands` (default no), `room_locked` (default locked). A hand-built law states `lock`.
- `seat::registered_agents` hold no duty as a person; a revoked device key that held a duty stays a holder where its person has another key that stands.
- `poll` counts a choice from a tally with the same ranked count (no poll opens in this release).
- **Breaking for a host**: `Act::ElectionOpen` and `SeatKind::ElectionOpen` are removed; a store presents `SeatRow::election_id`, `set`, `window_cand`, `window_held`, `election_grace_secs` and answers the three `CutSpec` items above.

**Added**

- **A family's lone admission of a member whose keys are lost** (CC 3.3.4, CC 3.3.6.4, CC 4.5.13, the policy row `family_lone_admit`; ruled 2026-12-25). One member proposes the person, the person accepts, and after the family's window a landing seats the person as a member, unless another member objected. `window::lone_admission(c, law, spec, proposal, waiting)` answers `LoneAdmission::{Seats, Refused, Contested, Pending, Nothing(LoneReason), Waits}`, with the text's tokens (`as_str`, `LoneReason::as_str`); `ProposalState::Joined(landing)` is also the answer for a person seated so. Rules, all read from rows:
  - The kernel builds the table; the caller supplies no table, no name and no length. The proposer alone, by any live device of theirs, signs the held row (a `WinKind::Receipt` of the proposal) and the landing; the landing is signed by the key that signed its held row. A held row or landing by another member concludes nothing.
  - One objection by any other member, from any live device of theirs, refuses it at once, a withdrawn objection included; an objection concurrent with the landing is counted again with it (the proposal is `Contested`); one that has the landing in its past counts for nothing. An objection stops only the proposal it names; the person is seated once.
  - The window's length is the policy member `lone_admit_window_secs` of the family's record version in force at the head the proposal names: absent, not a number, or under 259 200 seconds it reads as 259 200, and where two concurrent versions differ the longer is read. The landing must also come before the proposal's `expires_at`. Instants are `SeatRow::asserted()` of the held row and the landing, in `SeatLaw::ticks_per_second` units (0 reads as 1000); a missing instant, or a length that overflows an instant, never elapses.
  - The landing seats the person as a member and is a roster head: a counted row that names it counts the person, one naming the earlier head does not, and the two are tips. It ends no other seat. The proposal falls where the proposer's seat ended in the landing's past; a counted removal of the proposer beside the landing leaves the person unseated for a reader that holds it, while a resignation of the proposer beside the landing changes nothing (CC 3.3.4; one in the landing's past still makes the proposal fall). Only the member seat is given: a proposal stating the `founder` role lands nothing.
  - A counted family admission of a member that states no word is `cosigned_act`; one that states `family_lone_admit` seats nobody by its signatures. Where the law binds acts, the row (admit, member, family) must list `family_lone_admit` for the window to exist (the Constitution's table at 44b18b82 or later carries it; the earlier one reads `cosigned_act`, fixed, and the window does not exist).
- `seat::SeatRow::lone_admit_window()` returns `seat::LoneWindow` (`Unread`, `Unstated`, `Secs(n)`, non-exhaustive). **The default is `Unread`, and an adapter that does not read the field lands nothing**, because an unset fact never gives a shorter window. Return `Unstated` where the record states none or states a value that is not a number. `seat::LONE_ADMIT_FLOOR_SECS` is 259 200.

**Added (several heads)**

- **A key grant that names several roster heads is read at their fold** (CC 2.7.8, CC 3.3.2). A grant whose signer held several tips of the roster names one in `refs.head` and the others in `refs.further_heads`; its signer, its minter and its recipient are read as members of the fold of the tips it names. `seat::members_at_row` reads every entry of `SeatRow::head()`; a host whose `head()` returned `refs.head` alone read such a grant at that one head, and no grant between members of two concurrent admissions concluded. A tip the grant leaves out is not read (CC 2.4.1.1, "An older head"), a tip it names that is not held makes it wait, and a tip behind another named tip adds nothing. `models/causal_kernel/GRANT_HEADS.md` has the cases; `tests/key_grant_heads.rs` replays them in six arrival orders.

**Changed (new trait items)**

- `cut::CutSpec::family_lone_stands(c, law, l, memo, cut_counts)`, default **`false`**: whether landing `l` of a family's lone admission stands. `seat::SeatCut` answers it by `window::family_lone_stands`; a spec that wraps another forwards it (as it forwards `landing_stands`). A spec that does not answer seats nobody by a lone admission.

**New in the tables**

- **The policy tables in `data/`** are the Constitution's at `53f85465` (policy pin 48f8195b), unchanged; the row `election_open` is gone. Take both the acts table and the policy table: (admit, member, family) now lists `family_lone_admit`, and `self_roster_evict`'s `target_voice` reads `assent`, as the kernel already answered.
- `duty_seat:end` (CC 3.1.3, CC 4.5.13 "Recall"): the row that ends one holder's seat for one duty, however the holder was seated. The seat reading is unchanged: present it as a counted `SeatKind::Unseat` of that duty, as ADOPTING.md says. It is placed in its room, its voices are the room's members, and a withdrawal of it concludes nothing.

**Same signature, different answer** (`seat::seat_rule`, `seat::SeatRow::protocol_entrenched`; CC 3.3.4 "Consensus-protocol amendment", ruled 2026-12-25)

- **A version that names an entrenched head and does not state `consensus_protocol_entrenched: true` concludes nothing.** Stating it false and leaving it out are one act (absent reads false), for a family, a community and an infrastructure record. Before, a change that stated no flag and no protocol (a rename, a role, metadata) concluded, and one that stated a protocol with no flag concluded nothing; the first now concludes nothing too. A host that does not read the flag at all (`protocol_entrenched()` is `None` on every row) sees its changes of an entrenched room stop, the safe side. A version that names several heads is under the entrenched one if any head it names is entrenched. A change of a record that is not entrenched at any head it names is unchanged.

**Same rule, different answer**

- **A removal from a device list found through the acts table** (`window::rule_bound`, `window::outcome_bound`; CC 3.3.6.4). Where the opener's window name is not `self_roster_evict`, the removed device was counted as any other device of the list, so its own objection counted toward refusing its removal. It is now read by the act the opener proposes, as with the name: its assent counts as one voice, and its objection is no voice and only stops the one-day path. A host whose openers carry that window name sees no change.
- **A vote in which nothing carries** (CC 4.5.13, "How the fallback closes"; ruled 2026-12-24). Where members voted on a report and neither side carried, a tie or a single vote below the floor, the item goes behind the notice when the window closes. It was removed. Only a report on which no vote was counted is removed.

**Not in this release**: ordinary polls (the count is here, no poll opens); the landing that closes a duty seat whose stated end has passed; the way back for a `founder_only` family whose only founder lost every key.

## [0.12.3]

**What a user notices.** Somebody cut off from a call gets back in as soon as another person in it has joined the line the room follows. Until now that person's device had to change the call first. A patch: no signature changes, no new accessor. Pinned text: CIRISConstitution rc24 `53f85465`, CC 5.1 "A reader's start" (the sentence on a row that names no roster head).

**Condition 7, rows that name no head.** On the wire a KeyPackage and a Welcome name no roster head (Verify refuses any `refs` member there but `also.voice` and `also.cites`). 0.12.2 skipped any row whose `head()` is empty, so on real rows only a Commit was ever a second voice. Now a Commit must be signed by a person seated at the head IT names, as before; a KeyPackage or a Welcome names none, and its signer has to be a person of O (the persons seated at the newest roster heads held, less the reader's person and X's signer's person), or another device of the reader's own person; the signer of such a row is read at those newest heads in every case, so another device of the reader's person counts only while that person is seated there. Agents and owners as before: an agent endorses nothing and an agent's owner goes with the agent. A person removed before the newest head is not in O, so its KeyPackage or Welcome is no voice. `welcome_starts` answers yes for more Welcomes and never fewer than 0.12.2.

**Tests.** `tests/fixtures/mls_m13.json` holds the new cases (a KeyPackage and a Welcome as the second voice, the removed person, the reader's own person removed, an agent, an owner); no case states a head on a KeyPackage or a Welcome, and the builder refuses one. Planted breaks: a headless row counted as not seated (0.12.2's reading), any signer counted where no head is named, and a sibling device not asked to be seated.

## [0.12.2]

**What a user notices.** Two people adding someone to a call at the same moment no longer leaves a device cut off from it. And an ordinary message, or a leaver's resignation that happens to name a Commit, no longer counts as having joined a group. A patch: no signature changes, no new required method. Pinned text: CIRISConstitution rc24 `0e67aeec`, CC 5.1 "A reader's start".

**`welcome_starts` answers differently in both directions.** Yes for more Welcomes: a reader whose line was decided against is started again (below). No for some a row that was no MLS row used to give: a message after a resignation no longer acknowledges a Commit it never held (below). Every other answer is as 0.12.1 gave it; the 236 earlier cases keep theirs. A host that offers the Welcome of a start and places its join row first (the rule: before any other row) sees only the first change.

**The fourth case: a reader whose line was decided against.** Two members commit an Add on one predecessor, each into its own branch, and a later Commit X decides for one and names the other in `refs.further_prev`. The device added into the branch that lost has no state to apply X from. Edge met it in calls: in 10 of 12 rounds of four people joining at once, somebody was not heard. A Welcome that counts now also makes the Commit Y it cites a start where every current start of the reader is decided against, by a Commit X that:
1. with its chain stands by every check that needs no tree (a stated tree must still fit; a missing one does not make a Commit fall);
2. names in `further_prev` a Commit that is the start or has it in its chain;
3. names a `prev` that is not the start and has no start in its chain;
4. Y is X or has X in its chain; by 6 it is not X;
5. every roster head X names is a head Y names or is in the causal past of one;
6. Y cites a KeyPackage of the reader that names a Commit reaching X (the reader's ask);
7. a person other than the reader and X's signer is seated at the newest roster heads the reader holds: then a Commit, Welcome or KeyPackage reaching X, signed by a person of those or by another device of the reader's own person, is asked. Where nobody else is seated, or X's signer is the reader's own person, nothing more. An agent is no person: it is in no such set, endorses nothing, and where it signs X nothing is waived. Where an agent signs X, its owner (the one owner the crate reads, `seat::live_owner`) goes with it: not in that set and no second voice; where no one owner is shown, or two, only another device of the reader's own person is a second voice. The reader's own agent signing X is no device of the reader's.

The chain is `prev` and `further_prev` alone; "reaches" is by MLS rows naming each other. A Commit or row not held gives no start until it is held. It holds for a call's group and a room's, and in a private room (the person is the voice). A Welcome citing X itself is never such a start.

**What acknowledges (a correction to arms (a), (b), (c)).** A row of the device acknowledges a Commit only where it is itself an MLS row and names it: a KeyPackage (a join row, an ask) the Commits it names, a Welcome the Commit it cites, a Commit its `prev` and `further_prev`; a Commit the reader signed also every Commit on its `prev` line. No other row: not a message, a resignation (its `refs.trusted_through` names the tips of what the leaver signed), a grant or a roster row. The reader's own rows are those of its keys, not its person's; and in arm (b) only an MLS row of the reader answers its ask. Before, any row with a Commit in its causal past acknowledged it: a message after a resignation made a second sibling Commit a start (arm (c)), or took a device that had not yet taken its Welcome out of the Joiner case and left it with no start (arm (a)), or answered the reader's own withdrawal (arm (b)).

Cost: one more scan over the held Commits; where none names a `further_prev` nothing more is read. A question is asked of a few targets (the reader's starts, the deciding Commits, Y): for each, the set of Commits that have it in their chain is found once in one walk down a child map, so a line of n Commits holds n entries, not n*n/2. What the reader's rows acknowledge is one set, walked once down each `prev` line; a key's person is read once, at the newest rows it signed, and a roster once for each list of heads and the seat rows in the past of the row that names them. `tests/mls_commit.rs` counts the reads and the most heap the question holds for 10, 100, 400 and 2,000 Commits, 20 members, a fifth of the Commits the reader's: both grow with the rows (about 13 reads and 0.5 KB a Commit at 2,000), and prints the time (about 0.1 s for 2,000). Reference: `models/causal_kernel/DECIDED_AGAINST.md`, `check_commit.py` Part 9.

**For hosts: no accessor is new.** The agent's owner is read by `seat::live_owner` from the owner-binding rows the host already supplies for a node; none stated reads as "no owner shown". The facts a host supplies are listed in `ADOPTING.md`.

**Tests.** `tests/fixtures/mls_m13.json` holds Part 9 (the second form, two people and three or four devices, a founder, a joiner without a join row, one person with devices in a call and a private room, a lone member, the third person hidden by a stale head, a resignation, an agent): `starts`, replayed in five arrival orders and failing on a field it does not read; `growth`. Planted breaks for each rule. The script that plants them (`tools/kernel_crate_plants.sh`) counts its result after the last one: since 0.11.0, 138 of them stood behind the count, so one of those not caught would have been printed but would not have failed the run. `ADOPTING.md` says when a new room key's first grants may be made.

**What a host does** is in `ADOPTING.md` (the MLS part).

## [0.12.1]

A question over a room costs what its rows cost. No answer changes. A host that concludes with `seat::conclude` has nothing to change. **A host that concludes with `layers::conclude` and a rule of its own must return a memo from its `CutSpec` to gain most of it** (below).

**Faster**

- **Every reading that needs the persons behind keys** (CC 3.3.6.4). Judging one counted admission reads the persons behind its voices, over a past that holds every earlier admission, each judged in the same way: what was read of one past was read again for every row, several times over for each person who joined. `seat::conclude`, `seat::for_reader`, `key_grant::concludes` and every reading of a person now keep what they have read of a set of rows for their own pass. Over Persist's generated private room of eight, one key grant (the room concluded twice, then the question) takes 14 ms where it took 95.
- `seat::room_removals`, `roster_changes` and `roster_change`: the seats before and after a row are built once for the room and all its members' lists.

**New**

- `cut::WithRosters` and `seat::RosterMemo` (`cut::CutSpec::roster_memo`, default none): a host that asks several questions over the same rows, under one law and one state of its key view, links and records, may wrap its spec once and ask them all through it, and what one question reads the next does not read again.
  A host with a `CutSpec` of its own returns one from `roster_memo()`: a new `RosterMemo` for each step that has its own key view or links, since a memo is keyed by row ids alone. A spec that wraps another forwards the method.

**Tests**

- `tests/private_room.rs` holds that room at 4, 6 and 8 people, its answers as 0.12.0 gave them, and bounds the growth. The admissions in `tests/seat_scaling.rs` stated an end past the 30 days that 0.12.0 asks for, so none concluded there; they do again.

## [0.12.0]

Households, blocking and moderation. Pinned text: CIRISConstitution rc24 `ac965531`. Breaks are listed first; each new required method is a fact only the store has.

**Breaking for a host**

- `seat::SeatRow::duty_holders_carried()` is required: whether the row's payload carries a `duty_holders` member at all.
- `blob::FileRow::digest_kind(digest)` is required: whether the row carries the digest as a `File`, as its `Own` content, or as content that goes under a `Consent`; `None` where the store does not know.
- `refused_peer::RefusedPeerRow::roster_name()` and `row_kinds()` are required (the gather asks rosters by name and tells a change from a vote).
- `refused_peer::Facts::voices` holds a SET of voices per private room; `Facts` gains `trusted`.
- `moderation::Vote` gains `Contested`; `moderation::lift_standing` and `objections_missing` take a last argument `WindowCloses`.
- `blob::kept_by_other_row` answers `Kept` (goes; kept, by which row; kept because a row did not state its kind), no longer a bool: `.is_kept()` is the old answer. `blob::Custody` and `blob::Pending` gain `NeedsConsent`.
- `quarantine::QuarantineRow::family_name()` has a default that keeps a row withheld: supply it.

**New**

- `refused_peer_gather`: does a node take a row from a peer it refuses, without handing over the store. `prepare` (the node's part, kept), `step` (one arriving row), `known` (the keys the node knows, in parts) and `bytes_of`
  answer or say which few rows they need, one index lookup each; `touched_by` says when a kept answer is to be asked again. Its answer is the full `Reader`'s. An ordinary message asks nothing about the past, and nothing it
  asks grows with the room or the store. `tests/fixtures/refused_peer_gather.json` holds every round of its cases.
  A change of a self's or a voice's roster whose `roster_name()` is `None` makes the gather wait on that row. Name a room's roster rows too: nothing else reports a missing one.
- `cut::CutSpec::order()` (default: none), `cut::WithOrder` and `Graph::order`: an order between rows the store states beside the names, carried through every graph a reading rebuilds. A host leaves it alone.
- `agent_consent` (CC 4.5.4): `acts_under`, whether an agent's row in a family or a community acts under its owner's trace consent, and `may_act`, whether an agent may act in a room now and if not why. Only a grant of the agent's own
  owner counts, and only that owner's side revokes. Causal past alone; no instant is read.
- `seat::founding_reading` and `founding_entries` (CC 4.5.4): a community's founding record stands, stands with no moderator named, or is refused with its reason.
- `seat::live_owner_in`, `live_binding_in`, `owner_at_rows_in`: a key's owner in one private room.
- `seat::ProposalState::Invalid` and `Refusal::ProposalExpiryInvalid`; `seat::liftable_basis`; `seat::overturn_needed`, the one threshold of a lift.

**Same signature, different answer**

- **Who owns a key** (`live_owner`, `live_binding`, `owner_at_rows`, `nodes_of`, and all that read them). A key bound by a person and, in a private room, by a room key read as having two owners, so none, and an owner's refusal of a
  peer made after the room binding was not in force. The two are read apart now: the person owns the key outside rooms, a room key owns it in its room, and neither replaces the other. Hand over every binding of a key, and the roster
  rows of the room voices that own.
- **An agent in a family** (CC 4.5.13). A family seats agents, and any member removes an agent's key alone. In families and communities, the remover's own withdrawal brings the agent back, and while the removal is in force
  and the remover still a member, a new admission of the key counts without the remover and needs two voices. The lift of an agent's removal reads no window.
- **Removing a person from a family** takes two voices besides the person removed (CC 3.1.3.2), so in a family of two nobody is removed. Under `founder_only` a founder still removes alone. This replaces the reading of 2026-11-30.
- **An invitation** whose `expires_at` is absent, not after its `asserted_at`, or more than 30 days later is invalid for good (CC 3.1.3.2). It never expired before where the member was absent.
- **A community's founding record** that names a duty holder who did not sign, names none though several signed, or leaves a declared duty unheld seats nobody (CC 4.5.4).
- **A members' lift** of a takedown on an immediate-removal basis concludes nothing (CC 4.5.13). **A moderator whose act was lifted** does not repeat it on the same item alone.
- **A contested members' vote** on a report leaves the report as it is; it read as removed at the window's end.
- **A quarantined key's** `membership:*` rows of the room are served: a member's leaving reaches the room (CC 3.1.9.2).
- **Custody** (CC 3.1.3): bytes are held for a file only where they came under a file row. A trace's body answers `NeedsConsent`; a message's words and a disclosure are served under their own row alone. A live row keeps its own content whatever other rows name it.
- **A refused peer** (CC 3.4): a row that a held row names is taken only where the node knows that row's signer (its own person, a contact, a member of a shared room, a trusted key). A peer's node is known by a room binding too.

**Not in this release**: the wait for a duty holder's receipt in a private room (CC 4.5.5; the text names no member for it yet), one member's admission of a person after a lost key (`family_lone_admit`, CC 3.3.4), and the moderator election as the text now states it (0.13). The policy and acts tables keep
their own pin: they carry the three rows of an agent in a family, and neither `family_lone_admit` nor the removal of `election_open`.

## [0.11.2]

A patch. No API change. Pinned text: CIRISConstitution rc24 `d1dfb2e5` (one sentence added to CC 2.4.1.1: the rules for a voice, a seat and a founding record hold whether or not a
revocation states `revoked_after`, as 0.11.1 reads them; the tables are unchanged).

**Same signature, different answer** (`refused_peer::Reader::take`, `bytes`)

- **An invitation from a refused peer into a room whose founding row is not held.** It was read as an invitation into a public room, so no request, and a held row that named it could take it. Whether
  the room is private cannot be told without that row: it now answers `Take::Waits(WaitOn::Row(room))` where no other line takes it. Two things are unchanged: a key of the node's person is
  a request, and a key on another person's own roster is none. It is reached only where the head the proposal names is held and is a row of another room; with the head not held the proposal itself already waited.
- **An invitation presented with no group** (`SeatRow::obj()` absent, or a key) was read as no request too. It now waits on itself (`Take::Waits(WaitOn::Row(proposal))`). This is
  the usual case for a store: a proposal names its room by the declared group id, which only the held founding row ties to a row (`SeatRow::group_id`, `group_of`), so `obj()` is absent until that row is held.
  **For a host:** resolve `obj()` afresh from the held rows and ask again when a founding row lands; the answer names the proposal, not what releases it.

**Documented:** `SeatRow::held_first(end)` with a rotation as `end` compares the OLD key's statement on the row with the old key's own on the rotation record.

## [0.11.1]

A patch. No API change. Closes #160 (CC 2.4.1.1, CC 2.7.8; ruled by the Constitution on 2026-12-23).

**Same signature, different answer** (`key_end::counts_for`, `counts_by`, `KeyReading`, and what reads them: every seat count, a window's answers, an election's ballots, `key_grant::concludes`, consent)

- **A voice of a key that revoked itself.** Until now it counted for a reader any of whose own rows had it in its past, whatever the row was about. Now, beside the
  key's own revocation (a key-lane revocation or its registered self-unseat), it counts only as part of a counted ACT the reader acknowledged before it held the revocation: a row the reader signed over the act's
  object is the act, or has it in its past, without the revocation there. An acknowledged act is not reopened; a voice held first, or dated before the moment, is spared by neither.
  A count final by acknowledgement keeps standing for everyone, and a rotation still takes back no voice a reader took up.
- **A row a key signed alone** (a key grant, a consent, an attestation, a duty holder's receipt). Beside the key's own revocation it now also needs its own instant to be before the moment
  the revocation states; one that states no instant stands only in the revocation's past. And it stands where the store says it was held first (`SeatRow::held_first`), beside a
  revocation with a moment or a rotation, not only where a row of the reader's own has it in its past. With `held_first` left at its default, nothing is added.
- **A revocation that states no moment** voided every voice of the key, a settled act's too. Now it still voids every row the key signed alone, in its past or not, held first or not; but a voice in a count stands
  in the revocation's past, in an act final by acknowledgement, or, for a reader, in an act it acknowledged; and an accepted seat or a founding record under a settled or acknowledged act
  counted over it. Leaving the moment out no longer unmakes what a count settled (ruled 2026-12-24).
- Unchanged: key rosters, and accepted seats and founding records in the revocation's past.

**For a host:** `SeatRow::held_first(end)` is now also asked by `key_end` for a row signed alone, with the revocation or the rotation of its signer as `end`. It is never asked for a voice in a
count or an acknowledgement. Give a key grant its instant (`KeyEndRow::instant`).

## [0.11.0]

API additions, with the breaks listed first. Pinned text: CIRISConstitution rc24 `f9859c61` (CC 3.1.9.2, CC 3.1.2.1 "An installer", CC 3.2 "Canonical `cohort_subkind: pair`", CC 2.4.1.1 `revoked_after`), and the Constitution's answers of 2026-12-23.

**Breaking for a host**

- `quarantine::QuarantineRow::issuer` and `one_chat::OneChatRow::pair_before` are new traits' required methods.
- `manifest::Kind` gains `Installer` and `manifest::Token` gains `PayloadInvalid` and `EmptyFiles`: a `match` on either that has no `_` arm must name them.
- `manifest::Blob::Held` gains the fields `files: Option<u64>` (the blob's file count) and `file_digest: Option<Vec<u8>>` (its one entry's SHA-256), both read for an installer only: every construction of `Blob::Held { .. }` names them (`None` for the other kinds).
- `blob::Pending` gains `TreeBlob(I)` (it is `#[non_exhaustive]`); `blob::FileRow` gains a method with a default (`installer_bytes_of`), `planes::blob_family` is true for `agent_files:installer:{platform}`.

**Same signature, different answer**

- `contact_end::contact`: a binding the reader held before it held a ROTATION of one of its statement keys now stands beside that rotation (CC 2.4.1.1: a rotation states no moment, and is read as any end). In 0.10 it fell unless the rotation had it in its past. `SeatRow::held_first(end)` is asked with the rotation's record as `end`; absent, nothing changes.
- `observation:result:{kind}` is a family of the vendored table (rc24 `f9859c61`): its placements, signers, erasure and withdrawal cells are named instead of the defaults.

**In detail**

New module `quarantine` (CC 3.1.9.2, the `quarantine:{state}` row; rules page `models/causal_kernel/QUARANTINE_WITHHELD.md`): what a standing withhold does.

- `quarantine::Reader::new(c, law, spec, own)` is the prepared reader, built once over a held set (one scan of the concluded rows for the withhold markers, by subject), then
  `withheld(id, placed) -> Withheld::{Free, Withheld(marker), Waits(row)}` once per row served. With no marker held, or none of the row's issuer, the answer is `Free` after one lookup
  and no placement is asked. A reader borrows its set: rebuild it whenever the held set changes. Whether a marker stands is `seat::act_in_force` (cached per marker).
- A row is withheld where a standing `quarantine:withhold` placed in the row's group names the row's ISSUER (`QuarantineRow::issuer`, a REQUIRED accessor with no default: the `iss` the
  row states and the door proved, never derived from a roster). A marker on a person covers every device of theirs whether or not the row names a roster; a node the person owns is its
  own issuer and is not covered; a row the subject only cosigned has another issuer and is free. A duty holder's marker that names a row not held is not kept, so it is free until the row
  arrives and withheld after: nothing waits for a marker.
  Free whoever issued them: key records, roster rows (an offer, unseat or acceptance over a person's own roster or a voice's) and every `quarantine:{state}` row. A marker in one
  group reaches no other; one placed outside any group withholds nothing. A marker never makes a row wait; only the row's own placement can (`Withheld::Waits`).
- `quarantine::Group` and `group_of_placed(&audience::Placed, room, own)`: the host places a row with `audience::place` and hands the kernel its group; a placement that waits, or is
  undecided, waits, and is never read as no group.
- `blob::may_offer_unwithheld(...) -> Offer::{Withheld(marker), Gates(Verdict)}` beside `may_offer_under` (no existing signature or type changes; `may_offer_under` is now a thin call of a private
  body that takes `serves`): the blob is withheld where every row that names it is; a row that waits and no free row: the offer waits on it. Otherwise the gates run over ALL the held rows and
  only the free rows SERVE. A withheld row, and one whose placement waits, stay among the rows custody reads (under the pre-record form custody reads every held row that names the digest, and
  rule 6 says a withheld row is still read), so a quarantine never makes a file travel wider; each is no route to the bytes.

New module `one_chat` (proofs/TwoRoom.lean; rules page `models/causal_kernel/ONE_CHAT.md`): which of two persons' rooms of two is "the chat".

- `one_chat::chat(c, law, spec, a, b, facts) -> OneChat { chat, rooms, half, open, unread, third }`. The chat is, among the rooms of two both PERSONS are seated in now and nobody else, the one whose
  founding row is dated last, then the greatest room id. A room a third person is in is no candidate and is named in `third`; a key whose person cannot be told may be a third, and puts the room in `open`. No invitation, clock, arrival order or mark is an input. `rooms`: every room of two both are or were seated in (a client
  shows the messages of all of them; the choice only says where to write). `half`: the rooms only one is in now, lowest id first. `open`: the held rooms of two founded later than the
  chat (any, where there is none) that cannot be read yet; `unread` names what each unread room lacks (`Missing::{Rivals, Founding, Voice, Date}`).
- A room of two is a fact of its FOUNDING row: its FIRST version states `cohort_subkind: pair` (CC 3.2 "Canonical `cohort_subkind: pair`"; read through `SeatRow::cohort_subkind`, a later version changes nothing); another value is not a room of two whatever the host says. `OneChatRow::pair_before` is the HOST'S BRIDGE, not the Constitution's reading, for a room founded before that member existed: asked only where the founding row states no `cohort_subkind` at all; a REQUIRED accessor with no default. A room that shrank to two is not one. The date is the founding row's own stated one (`SeatRow::asserted`), never the reader's admission time.
- A person is seated where a key of theirs is on the room's live roster (`seat::live_roster`: every leaving, removal and seating again is read; a device is the person). In a private room the
  person behind a room key is no row: the host gives `Facts::voice(room, person, voice)`; where it is not given the room is `Missing::Voice`, in `open` where it could displace, never "not in it".
  Two founding rows declaring one room are never picked between (`Missing::Rivals`); a room with no stated date is `Missing::Date`.
- `seat::founding` is `pub(crate)` (it was private): the one test that a row is a founding row.

The installer kind (CC 3.1.2.1 "An installer", rc24; rules page `models/causal_kernel/MANIFEST_STANDING.md` section 9): no new module.

- `manifest::Kind::Installer`, family `agent_files:installer:{platform}`, scope token `infra:attest:agent_files:installer` (a grant that covers `agent_files:build` only is `build_manifest_scope_not_granted`). Its payload, standing
  and verdicts are the approval's: project and version from the blob, the blob's target is the row's platform, a blob not held or not read waits, the cites are judged the same way, equivocation is per project,
  version and platform, supersession from any slot; two versions, neither superseding, both stand.
- The blob lists exactly ONE file: `Blob::Held { files, file_digest }` (`file_digest`: the entry's SHA-256, `None` for an installer is as a blob not read; `manifest::installer_form` says whether the second digest is the whole file's or a chunk manifest's), 0 is `file_manifest_empty_files`, several is `build_manifest_descriptor_mismatch` (both without an entry digest: refused, never a wait); `files: None` for an installer is as a blob not read (waits, `blob_checked` false).
  `evidence_refs` is a SEQUENCE of exactly two different digests, the tree blob's first: one, three or two equal is `edition2_payload_invalid` (from the row alone, whether or not the blob is held); the blob's digest not first is `build_manifest_descriptor_mismatch`; 0 files is `file_manifest_empty_files` (`Token::EmptyFiles`, normally the codec's token), several files `build_manifest_descriptor_mismatch`.
  No `cites` at all is `edition2_payload_invalid` (`Token::PayloadInvalid`), named first. **As shipped an approval that cites nothing stands** (the text says it MUST name the build it runs on): not changed here: the door (CIRISVerify) refuses such a row as `edition2_payload_invalid` before the kernel sees it.
- The fetch of the installer's own bytes and of each chunk its chunk manifest lists: `FileRow::installer_bytes_of(d) -> Option<InstallerBytes { entry }>` (the host's fact: the size the tree blob's one entry states, `None` until
  that blob is held and checked). Until then `may_offer` and `may_receive` answer `Verdict::Wait(Pending::TreeBlob(installer row))`, `wait_tree_blob`, after the route has decided and never as an undeclared fetch; only the fetch waits,
  never the row. An approval keeps its own rule. `blob::installer_arrived(entry, length, sha_matched, chunked) -> InstallerArrived::{Ok, Mismatch, WaitTreeBlob}`: bytes that disagree with the entry (a length, a SHA-256, chunk sizes
  summing to more than the entry, a `total_size` or a joined length that is not the entry's) are no installer, `build_manifest_descriptor_mismatch` about the BYTES, and the row stands.

## [0.10.1]

A patch. No API change.

**Same signature, different answer**

- An act of a key that revoked itself with a stated moment (`revoked_after`), held first by the reader and dated AT OR AFTER the moment, now falls. In 0.9.1 and 0.10.0 it
  stood: holding it first was enough, whatever date it stated. What is signed with a taken key and sent at once is held first by everybody, so the moment ended none of it,
  and a moment lowered later reached nothing already held. Now an act stands where the revocation has it in its past or the reader held it first, and in both cases only where its own
  instant is before the moment (CC 2.4.1.1). It is the one rule of every act, of an owner-binding (`seat::live_owner`) and of a contact's end (`contact_end::contact`).
- Unchanged: a revocation with no moment voids every act; key rosters, accepted seats and founding records keep their own reading.

**For a host:** `SeatRow::revocation_spares(act, act_in_past)` is now also asked for an act held first and beside the revocation, with `act_in_past` false. It must read the act's
instant (`instant < moment`) and never answer from `act_in_past` where the act states one. An act that states none stands only in the revocation's past.
`SeatRow::held_first(end)` is "held first" alone: leave a count final by acknowledgement out of it (the settled act stands by its own rule, CC 2.7.8).
Ruled by the Constitution on 2026-12-23.

**Not yet so for a signature in a count:** a voice a reader took up before it held the key's revocation (a row of the reader's own has it in its past) still counts for that reader, whatever
date it states (`key_end::counts_for`), and so does a key grant. Ruled to change; it needs its own rule for the acts a reader has already acknowledged first, and comes after 0.11.0. (Done in 0.11.1.)

## [0.10.0]

API additions, with the breaks listed first. Pinned text: CIRISConstitution rc24 `a5c24aa1`.

**Breaking for a host**

- None. Two traits are new. Every accessor has a default but `refused_peer::RefusedPeerRow::family`, which is required: a refusal row whose
  family an adapter does not name would read as no refusal.

**Same signature, different answer**

- None. `seat::live_owner_rows` now reads its live binding rows from `live_binding_rows` (the one filter, shared with the new `live_owners`); its answer is unchanged.

**In detail**

New module `refused_peer` (CC 3.4 "A node's refusal of a peer"; rules page `models/causal_kernel/REFUSED_PEER.md`): does a node take a row from a peer it refuses.

- `refused_peer::Reader::new(c, law, spec, node, facts)` is the prepared reader: built once over a held set (the refusals in force, the node's person's keys), then
  `take(id) -> Take::{Taken, NotTaken(refusal), Waits(WaitOn)}` once per row. With no refusal in force a row is `Taken` after one lookup and no graph walk. A reader
  borrows its set: rebuild it whenever the held set changes. `tests/refused_peer.rs` shows a prepared reader and a fresh one answer alike.
- A row is from the peer where its signer is the peer, a device of the peer's person (seated now, or seated and no counting removal in the row's own past; a removal
  counts only where no later seat of the key is also in that past), a node the peer's person owns (in the row's own past, or over every row held), or a room key the host
  binds. Two live owners, one the peer, wait; every owner a refused peer: from a refused peer. Who carried a row is never read.
- Still taken (any line): a row of a room both are in; a row that ends something held; a key record or roster row of the peer or a node it owns; an owner-binding of the
  peer or a node it owns that is no request; a row a held row names that is no request. A request is exactly a proposal naming the node's person and an owner-binding
  whose `for_key` names it.
- `Reader::bytes`, `Reader::room_key`, `Reader::yes`; `Facts { room_keys, voices }` (the host's: an unset fact waits, never takes), `RoomKey`, `Claim`, `WaitOn`, all
  `#[non_exhaustive]`.
- The admission leaf `refused_peers` is read through `config::config_value`; the owner's withdrawal of a refusal its node signed is a local arm.

New module `contact_end` (CC 2.6.8, CC 2.4.1.1): `contact(c, law, spec, a, with, delegations) -> Contact::{None, Live, Ended, Waits}`; see ADOPTING.md. A binding is also
voided by either statement key's own revocation, read by the ONE act rule of 0.9.1 (`seat::voiding_revocations`: stands in the revocation's past and dated before the moment,
or held first; never under a revocation with no moment), plus a rotation of the key as `key_end::counts_by` reads it. `seat::live_owner`'s node arm (`revoked_at` before any
binding) does not read the cut: a binding a bounded revocation of the node key spares stands to `contact` and not to `live_owner`; flagged, not changed.

- `seat` (crate-private only): `rosters_by_key`, `key_evictions`, `key_evictions_of`, `reseated_before`, `Seats::binding_author`, `Seats::owner_revoked` are `pub(crate)`;
  new `past_cut`, `live_owners` (every distinct live owner, where `live_owner` answers one or none), `roster_sort`, `voiding_revocations` (`own_revocation_voids`, with the rows).

## [0.9.1]

**A date alone no longer holds up an act of a revoked key** (CC 2.4.1.1 "An end is a cut"). No signature changes; two defaulted accessors.

- Under a key's own revocation that states a moment (`revoked_after`), an act that key signed, and an owner-binding it stated, stand where the revocation has the row in its past and the row is dated before the moment; or where the reader held the row first. Before, a date before the moment was enough, so whoever held the revoked key could date a takedown or a node's binding back and every reader took it. Votes, statements and key grants already read it so (`key_end`).
- **What can change on upgrade:** an honest act or node binding dated before the moment, which the revocation does not name, falls unless the host says the reader held it first. Supply `SeatRow::held_first(end)` (default: not held first) and `SeatRow::revocation_bounded()` (default: no moment stated, so `held_first` is not asked). A producer of a revocation that states a moment names the acts and bindings it means to keep; then every reader agrees, where `held_first` is one reader's own fact. No producer of such a revocation is known; no node's store was looked at.
- An accepted seat follows the same cut where the revocation does not have the acceptance in its past: its date alone no longer holds it.
- Unchanged: a revocation that states no moment; an accepted seat or a founding record the revocation has in its past; a device-list row; votes; consents and blocks (a revocation of consent that an end does not reach still blocks).
- `SeatRow::revocation_spares` is asked only for an act in the revocation's past; an implementor changes nothing.
- Model first (`seat.revoked_after_act`; cases in `check_acts_by_person.py` and `check_node_claims.py`), then the crate (`seat::own_revocation_voids`).

## [0.9.0]

API additions, with the breaks listed first. Pinned text: CIRISConstitution rc24 `e74fe24`.

**Breaking for a host**

- `standing::Nobody` gains `OwnerBindingOtherKey` and `AcceptanceNotByOwner`, so an exhaustive match needs both. Rows that answered `acceptance_other_binding` for those two faults now answer `owner_binding_other_key` or `acceptance_not_by_owner`. The verdict is the same.
- `blob::Pending` gains `CustodyNotForAudience` and is now `#[non_exhaustive]`: a match needs a wildcard.

**Same signature, different answer**

- `blob::may_offer` applies the custody rule (CC 3.1.3.3). It takes no record of the rows the bytes were received under, so where several rows name one digest it offers only where every one of them allows it, else `custody_not_for_audience`. Pass the record with `blob::may_offer_under`.
- The seat lane's owner readings (`Seats::owner`, `live_owner`, `owner_binding`, `nodes_of`) read `SeatRow::on_behalf_of()`: a binding that names a group that is no affiliation is no owner-binding. A row that names no group is unchanged.
- `standing::answers` answers where several ends of one standing are held (two counted withdrawals of a grant, two re-bindings of a binding): each is read on its own and any one of them ends the act. Before, it returned `Refused::SeveralEnds`. It never asks the caller whether a row is in its own past. Found by CIRISPersist.

**In detail**

New module `manifest`: does a manifest row stand (CC 3.1.2.1 "Build manifests", CC 4.2.1, CC 4.5.5, CC 2.7.7, CC 2.4.1.1). Rules page `models/causal_kernel/MANIFEST_STANDING.md`.

- `manifest::stands(m, view)` answers `Stands`, `Refused { row, token, other }` or `Waits(list)` for one build manifest, file-tree manifest or approval, from the held rows and the facts the caller gives through `manifest::View` (a grant's count, an acceptance's owner, whether a withdrawal stands, whether a head descends from a bundle, a receipt, the facts of a blob). The crate decodes nothing and reads no clock.
- The grant judged is the one `m`'s own `stands_on` acceptance names. No other grant of the signer is tried.
- A refusal decided from held rows is given even where another part waits; among refusals the first in the page's order is named: the blob, then withdrawn, superseded, equivocation, `build_row_stands_on_nothing`, then the grant's lines, the head, the owner's answer, and the cited rows. A wait is never a pass and never a refusal. A part the caller bounds waits; the two lines that read an absence of receipts wait under a bounded receipts part.
- A build or tree row stands without its blob and says `blob_checked` false; an approval waits on its blob. `blob_checked` is true only where the caller says the blob is held and was compared.
- Superseded needs the same signer and not the same slot. Equivocation applies to a tree manifest and an approval as to a build; two rows that each supersede a third and differ are an equivocation; an approval's slot is the blob's project and version, and it waits until both blobs are held.
- Scope reach is the directional rule (`seat::covers`): a parent token covers its child family, never the reverse; `infra:attest:provenance` is in role and reaches both provenance families and not `agent_files:build`. A grant whose count is short, has no voice yet, does not resolve at the reader's heads, or names a bundle the reader does not hold (or one that is no bundle of the lineage) waits. A token below a family's stem is in role and does not reach the family. A later withdrawal of a superseding row does not restore the row. The grant judged is named only through the acceptance: if it answers another grant of the signer, that grant is judged.
- The answer also carries `signer_granted` (lines 4 to 9 of the grant, whatever the verdict), `grant`, `acceptance`, `supersedes`, and, for equivocation and superseded, `other` (the lowest id of the row it differs from, or of the superseding rows).
- Custody of a blob (CC 3.1.3.3): a node may say it holds a blob for a row, and so offer it, only where it holds the bytes under SOME row whose audience contains that row's audience (`audience::contains`: `Everyone` contains any audience, no set of keys contains `Everyone`, an empty audience is contained by any, a key is reached by a key of its person and a pseudonym's key is not its person's), or under rows authored by that row's signer (the same key or a seated key of the same person; never an agent's or a node's key). `blob::custody_for(b, held_under, files, digest, rd) -> Custody` (`Allowed`, `NotForAudience`, `Wait(id)`); the caller's fact per digest is `HeldUnder::Recorded(entries)` (some entry) or `HeldUnder::PreRecord` (every held row naming the digest); an entry withdrawn, taken down or lapsed is no entry; an entry whose placement is refused or undecided never qualifies, and one whose placement waits is skipped (recorded) or is the wait (pre-record). `blob::may_offer_under(.., held_under)` reads custody after `bytes_not_held` and before the node's own receipt, and answers `Pending::CustodyNotForAudience` (token `custody_not_for_audience`), a wait; where no row serves the route's word stands. `blob::may_offer` keeps its signature and reads `PreRecord`. `Pending` is now `#[non_exhaustive]`. `blob::kept_by_other_row(withdrawn, files, digest, held_under, rd)` is the `kept_elsewhere` fact of `erasure::may_erase`: a blob stays under another row only where custody for that row holds over the entries that lost the withdrawn row. Model: `blob.py` `custody_for`, `kept_by_other_row`; `audience.py` `contains`; checked by `check_blob.py`.
- New module `study`: the study record read (CC 3.1.12). The four families `study:statement`, `study:comparison`, `study:link` and `study:use` are read for each signer apart, by (`iss`, `dimension`, `record`); a row replaces every row of its group that it has in its causal past and no instant decides; one head is the record (`Answer::One`) or its end where that head is a `recants` or a `withdraws` (`Answer::Ended`); two heads or more are no answer until a row names both (`Answer::NoAnswer`). `study::read(&Concluded)` is `derived::claims` with the key (`dimension`, `record`), the one group read the holon claims use. A row of another signer, or a ref to another group, changes nothing in a group. A study row waits for the rows it cites and for no blob. `study::door(row)` refuses a row from facts the decoder passes (`StudyRow`): `study_row_family`, `study_row_score` (not asked of a recants or a withdraws), `study_row_record`, `study_row_evidence` (likewise). The findings `study_record_not_json`, `study_record_schema`, `study_record_fails` and `study_blob_not_the_rows` ride beside the answer (`Study::findings`, those of the head rows) and refuse nothing. Model: `study.py`, checked by `check_study.py`. The blob gates serve a study row's blob under the general rule for families that declare no size (cases added to `check_blob.py`).
- New module `key_grant`: does a key grant conclude (CC 3.3.2), one answer over the rows of one `Concluded` set from `seat::members_at_row`, the person in the row's own causal past (a device removed from its person's roster beside the grant leaves the grant standing), `seat::author_person_at` and the key lane's end rule (`key_end::counts_by`, `counts_for`). `key_grant::concludes(c, law, spec, grant, placed, complete, at, reader) -> KeyGrant`: `Concludes(By::Sealer | By::Forward(id))`, `ConcludesNothing(token)` (the row is admitted and fills no slot: `key_grant_recipient_not_seat`, `key_grant_key_not_of_voice`, `key_grant_signer_not_sealer`), `Waits(WaitOn::Row | Sealing | Incomplete)`, or `NotAGrant`. The legs: the voice is seated (at `self`, the owner; at a room, on the roster at the grant's head); the recipient key is the voice's at the row; a proven key (the signer or a cosigner) speaks for the sealer (epoch: the minter, seated; content: the writer of a row that sealed `at_rest`, the owner that writer or the family the sealing row is placed in by the host's placement reading; stream: the owner, or a seated member where the owner is the room) AND counts by the end rule; one such key is enough. A forward (epoch only) cites a grant of the same mint to the same voice that concludes, directly or through forwards: it stands where some cited chain stands and falls only where every chain falls; chains are followed with a visited set, and where the host says its presentation is not `complete` a chain that cannot be followed waits. `key_grant::in_force_at(c, grant, at, removals)`: a grant concludes at its own head and is out of force from the head of a roster eviction of its signer that is concurrent with it, for any act at a row that has that eviction in its past. `epoch::mint_covers` already gives the same for the epoch seal (a case added). Model: `key_grant.py`, checked by `check_key_grant.py`.
- An owner binding that names a group (`on_behalf_of`, CC 3.4 "A key held for an organisation"). `StandingRow::on_behalf()` (default `OnBehalf::None`: a personal steward's binding) gives the named group with the kind the kernel's own `seat::kind_of` reads from its founding record: `Affiliation` (the binding binds the steward; the steward answers who owns the key whether or not the affiliation's count is met, and the count never makes that answer wait), `NotAffiliation` (admitted, concludes nothing: no owner-binding for any reading, never a live owner, a re-binding that names it as the row it replaces replaces nothing), `NotHeld(group)` (the reading waits on the group's founding record, as it does for a rival binding naming such a group). A verdict that rests on a binding that concludes nothing is `acceptance_other_binding`, the closed list's token; `standing::detail` gives `owner_binding_not_an_affiliation` beside it. `SeatRow::on_behalf_of()` (default none) feeds `seat::root_reading` and the seat lane's own owner reads (`Seats::owner`, `live_owner`, `owner_binding`, `nodes_of`) the same reading from the founding record the rows hold: a binding naming a group that is no affiliation is no binding, and one naming a group not held counts for nothing until it is held. `StandingRow::cosigned_by_key()` (default true): a binding presented as one the key has not cosigned is held and no binding in force (an acceptance citing it is `acceptance_other_binding`; never an owner or a rival; nothing waits on it). Model: `check_conferral_two.py` (8 cases, 5 plants), `check_delegation.py` (3 root-chain cases); a binding presented as a row that is no binding (`Kind::Other`) is `acceptance_other_binding` with no wait.
- Blobs, further (CC 3.1.3.3, CC 2.6.1.4): `blob::arrived_for(files, custody, from_holding, digest, link, rd, length, digest_matched, ceiling)` asks the receive answer again at arrival and returns `Err(FetchFailure::NoLongerAdmitted)` (a new variant; `FetchFailure` is now `#[non_exhaustive]`) where the row no longer admits the bytes; `arrived` is unchanged. A row that has not concluded has no custody and keeps nothing (`kept_by_other_row`), one rule for every family. `CustodyRow::lapsed()` (default false) and `blob::live_holders(..)`: the holders to ask for a digest, advice only, less lapsed reports, and only those the asking party may read; the gates read no clock and are unchanged (a lapsed `here` still counts). A pattern string of the registry and its concrete form answer alike for every reading of a family the blob gates and the route make (case added). A node with no binding in force has no standing of its own in a room, an audience or a count (`check_half_binding.py`). Caller duty beside the owner reads and `copy::route`: ask again for a node when a voice of its owner binding is stored.
- The moderator's content withhold (CC 4.5.13). `moderation::item_state(c, law, spec, same_author, item, own, vote, report_class) -> ItemRead`: `Item::{Held, Gated, Shown}`, every withhold that stands (`Flag {id, signer, class}`, the least id first) and the classes a reader's consent must answer; `moderation::item_held_for` reads the reader's own consent. `seat::content_withhold(..) -> Withhold {No, Stands, Lifted, Out}`: a `content_class:{class}` row is a withhold only where its signer holds `moderate` at the head it names, then a lone act read through E1 to E8 with no carve-out and liftable by the members; `seat::lone_act_in_force(.., duty)` reads any lone act under a duty (`act_in_force` is its wrapper). Defaulted `SeatRow::content_flag()` and `ModerationRow::{flag_class, flag_item, flag_withdraws}`; `report_state` is untouched. Additive.
- `Root::descends(head, bundle) -> Descent` (P3:85): `Yes` where the head is the bundle or the bundle is on its prev chain and the head is held, counted and not void; `HeadNotHeld` where the head or a predecessor its count needs is not held (`past` stops at a bundle not held, so a bare past test would answer No where the truth is a wait); `CountNotMet`; `No`, an Invalid bundle included. `Descent` is in `root` and re-exported by `manifest`. Model `root.py` `descends`, cases `check_root_descent.py` over every arrival order.
- `Root::withdrawal_counts(gid, head, signers, reader) -> WithdrawalCount` (CC 4.2.1 (3), CC 3.1.2.1; ruled 2026-12-22): a `withdraws` of a grant is counted as the grant is: a strict majority of the holders of the bundle its `refs.head` names, and that bundle in force at this reader by the grant's own rule for its head (a bundle the grant names or a descendant of one, on the reader's line; tips that fold are each on it). `Counts`; `Waits(reason)` where the grant, the reader's anchor or the head is not held or the head's count is not met (the grant's answer stands as it was, with the wait `grant_withdrawal`); `Nothing(reason)` where the head is Invalid, of another lineage, older than the grant's bundle, or replaced by the reader, or the signers are short. It is `rebind_counts` plus descent from the grant's bundle, with "on the line" meaning in force or in the past of a bundle in force. `manifest::grant_end` folds the answers over a grant's withdrawals; `Grant` has `withdrawal_waits` beside `withdrawn`, and `WaitPart::GrantWithdrawal`.
- `manifest::count_of(Root::grant_in_force's answer) -> Option<Count>`: `None` where the grant is not held; `grant_bundle_void`, `genesis_bundle_not_anchored` and `grant_bundles_not_antichain` are the unresolved wait (`Count::BundleNotHeld`; the last is no verdict line: an ancestor of a named bundle is no tip, CC 2.6.1.9, CC 2.7.8), and a reason not known never reads as met.
- `standing::owner_of` names each fault of P3:149 to P3:155 apart. `Nobody::OwnerBindingOtherKey` (`owner_binding_other_key`: the cited binding names no key, or another key than the grantee's) and `Nobody::AcceptanceNotByOwner` (`acceptance_not_by_owner`: the acceptance's signer is not the owner the binding names) were `Nobody::AcceptanceOtherBinding` until 0.9.0; the verdict is the same (the act counts for nobody), only the name changes. The order read: the grantee's own signature, no cite or two or a row that is no binding, a cited binding not held (a wait), the binding's key, its owner, the binding ended. Changed words, in `tests/fixtures`: `conferral_two.json` (cases `n7_never_an_owner`: `acceptance_not_by_owner`; `n7_binding_names_no_node` and `n7_binding_of_another_key`: `owner_binding_other_key`) and `root_chains.json` (the root-chain case "the acceptance is signed by a key that is not the binding's owner": `acceptance_not_by_owner`); `seat::root_reading` reports the new names.
- `manifest::owner_of_from` (the owner input from `standing::answers`' answer: two live owners is `grantee_has_no_owner`), `manifest::owner_of_identity` (a person's key has no owner), `manifest::replies` (the acceptance's `sub`, its withdrawal, and each decline's `by_owner` and `stands`, from rows; `Shape::OtherGrant` is dropped, as the grant judged is the one the acceptance answers), `manifest::ends` (lines 8 and 16 read flat). `Acceptance` gains `withdrawal_waits`, `Decline` gains `waits`; `Shape` is `Ok`, `OtherGrantee`, `OtherScope`, and `OwnerOf` has `ByGrantee` and `NotByOwner`. A withdrawal that `withdraws::admits` cannot yet tell is a wait on the acceptance or the grant (`WaitPart::Withdrawal`).
- `manifest::Held` and `manifest::stands_held`, the one call for a host (`HeldRow` = `ManifestRow + StandingRow + WithdrawRow` with the same `Id` and `Key`, and five facts): every fact of the answer comes from the kernel's own function over rows. `ManifestRow` gains `manifest_size()`, `manifest_hash()` and `evidence_refs()`, and `Blob` is raw facts (`NotHeld`, `Unread`, `Held { len, digest, codec, project, version, target }`) that the crate compares with the row (the length before the digest, then the codec's token, then project, version and target; an approval's digest among its `evidence_refs`, then the codec, then its target): `compared`, `digest_ok` and `fields_ok` are gone. `View::acceptance`, `grant` and `declines` take the row `m` they are read for, `View::receipted` is gone (lines 8 and 16 are receipt-aware: `ends`), `View::waits_on` and `WaitPart::Past` are new. `manifest::ends` is `standing::answers` (CC ruled 2026-12-22: the kernel's conferral-end reading is the text's: a receipt that has the end in its past is not clean, a row signed after the end is not made under the grant, an end from an older head than one in its own past concludes nothing); the page's earlier flat reading is a planted break. `manifest::withdrawal_of` maps `withdraws::admits`' answer (`Kept` is `No`; none of the three manifest families is kept). Model `check_manifest_rows.py`: 155 row-level cases, every order, planted breaks of the wiring; fixture `manifest_rows.json`, replayed by `tests/manifest_rows.rs`.
- **Blobs of families that declare no size** (CC 2.6.1.4, CC 5.4.3; model `planes.py`, `copy_row.py`, `blob.py`, cases `check_blob.py`). A row's `evidence_refs` names the blobs it cites, served under the row's own family and audience; `custody:{kind}` (every kind) is never a route to bytes (`planes::custody_family`: a custody row is no naming row of a gate; its digest serves only as the receipt for another row's fetch). A size is declared only on `file:{version}`, the build manifest and the tree manifest (`planes::sized_family`); an approval uses the size of the held tree row that names the same digest; every other family that cites a blob (holon, study, takedown, mls commit, a scores row with evidence_refs) declares none. Where no naming row declares a size the fetch is attempted on the row plane and nothing is refused up front (`planes::plane_bytes_undeclared`), `bytes_in_row` is never answered, and `LinkFacts::whole_size` is not read. New: `copy::route_blob` (a row presented as naming the blob serves, custody excepted), `AudienceRow::cites_blob` (defaulted: the four families of 0.8.4), `planes::{custody_family, approval_family, sized_family, blob_family}` public, and `blob::arrived(shaping, length, digest_matched, ceiling) -> Result<(), FetchFailure>` for the bytes that arrived (CC 5.3.2.11, CC 2.6.1.6): over 16 KiB on a shaped-only link is `FetchFailure::TooLarge` (it comes first; the served string stays "This file is too large to access over shaped links"; a retry on an unshaped link is allowed); a blob no row declares a size for is also bound by the receiver's local ceiling on buffered octets (`ceiling: Some(c)`, a caller fact, read as at least `MIN_FETCH_CEILING` = 1 MiB; `None` where a row declares the size): over it is `FetchFailure::OverCeiling`; a digest that does not match is `FetchFailure::DigestMismatch`; none refuses the row, which stays held. `FetchFailure` is a separate type (`blob::Refusal` is not `#[non_exhaustive]`). No signature changes: `LinkFacts` is untouched; for the four families every answer is as in 0.8.4. Model plants: `declared_any_family`, `undeclared_in_row`, `custody_serves`, `sized_family_wide`, `undeclared_too_large`, `arrived_*`.
- `RootGrant::scopes()` and `RootGrant::projects()`, defaulted (the one `duty()`; none), additive: an implementor changes nothing.
- Model first for each item (`models/causal_kernel`, `models/trust_root`), then the crate; the fixtures are replayed by the crate's tests.

## [0.8.4]

Rule reading, no change to the API (CC 2.6.1.4 members table, CC 3.1.2.1). The bytes of a blob are served under the own family and audience of a row that cites it by digest and declares its size.

- The families are `file:{version}`, `provenance:build_manifest:{target}`, `provenance:file_manifest:{target}` and `agent_files:build:{target}`. Before, only a `file:{version}` row's bytes were served. Every other family is unchanged: its bytes are not served (the answer is `offer`).
- A `custody:{kind}` row is never a route to bytes: its digest names another row's blob. A longer form such as `provenance:build_manifest:{target}:locale:{lang_code}` is not in the set (a pattern matches by exact segment count).
- The plane of such a fetch is the fetch's: `plane_bytes` by the blob's declared size, for the four families alike.
- Docs: `AudienceRow::family` is the row's concrete family name, never a registry pattern; `FileRow` is any row of a family that cites its blob by digest, presented under its own family, and `carries_bytes()` is true only for a `file:{version}` row.
- Model first (`models/causal_kernel/planes.py` `blob_family`, `copy_row.py`; cases in `check_copy.py` and `check_planes.py`), then the crate (`planes.rs`, `copy.rs`).

## [0.8.3]

The pin moves to CIRISConstitution `rc24` at `214a9d7` (`manifests/family_model.json` sha256 `8c648126…`); no change to the API. A grant's acceptance and its decline are placed at the commons (CC 3.1.2.1; CIRISPersist#1357).

- The family model's cell for `membership:{stage}` now allows the commons beside a family and a room. The text bounds it, and the table cannot say it per stage, so the crate reads the bound: "Of the `membership` family, only a grant's acceptance and its decline are placed outside a group" (CC 3.1.2.1). A `membership:acceptance` or `membership:decline` row at `federation` is placed at the commons, for everyone; a proposal, widening, removal, resignation or keeps row at `federation` is `placement_not_allowed`. Inside a family or a room every stage is placed as before.
- The door and placement stay apart (as the Constitution confirms): a placement answer is no door refusal.
- Model first (`models/causal_kernel/audience.py` `OUTSIDE_GROUP`, `leaf_refused`; cases in `check_audience.py` both ways, and an acceptance in a room), then the crate (`audience.rs`).

## [0.8.2]

Rule readings, no change to the API. The pin is unchanged (CIRISConstitution `rc24` at `7e0edf0`). A root's charter covers the sub-scopes of the duties it lists (CC 3.2 T6, CC 3.1.2.1, CC 4.5.5; CIRISPersist#1356).

- A grant exists where the charter of each bundle it names covers its duty (CC 3.2 T6: "that bundle's charter covers it"), and resolves only where the scope in force at the reader covers it, at every head in force; the sub_delegation a charter carries reads the same way. A duty covers itself and every token narrower by a `:` segment, by the directional rule of CC 4.5.5 (`seat::covers`): a charter listing `infra:attest` covers a grant of `infra:attest:provenance:build_manifest`; a charter listing only the sub-scope covers no grant of bare `infra:attest`; a sibling sub-scope covers neither; a token is matched whole, never by prefix. Before, the duty was matched exactly, and a sub-scoped grant under a charter listing its parent concluded nothing (`grant_count_short`).
- `Root::scope_in_force` still lists the tokens every head in force lists; whether a duty is in force is read by covering, not by membership in that set.
- New cases in `models/trust_root/check_root.py` for both directions, a sibling and a prefix; and the case of a later bundle with the same holders and charter that adds serve seats: a grant counted at the earlier bundle, made before it, stays in force with no re-issuance, for a reader that acknowledged the later bundle and for one moved there with no acknowledgement (CC 3.2 T6).

## [0.8.1]

Rule readings, no change to the API. The pin is unchanged (CIRISConstitution `rc24` at `7e0edf0`). One genesis head for every founding record of a key (the ruling of 2026-12-18; CC 2.4.1.1 "Which record begins a self", CC 2.6.1.1, CC 3.3.6.4, CC 3.1.3.2, CC 2.7.8 "The residual", CC 2.7.9).

- Admission is unchanged: each key record is admitted alone, by possession, and concludes as its own row. Two concurrent first records of one genesis key both conclude and none is picked; both row ids stay distinct and citable.
- A self roster, and a voice's roster of room keys, is read at one head: every founding record of a key (typed `user`, no `room`, authored by its `sub`; the first record, or a renewal of the same key that supersedes its own earlier record, CC 2.4.1.1) is the genesis head of that key's roster. A row that names either record as its head, or as its object, reads the same as the row that names the other; the roster is the genesis key plus every landed bind, less every landed eviction reachable from any head named (CC 3.3.6.4). A renewal is a genesis head like the first record ("Renewals that do not name each other all count", CC 2.4.1.1), so no record is picked and none is earliest. No instant is read.
- Self and voice foundings are read apart. One key may be a person's genesis key (records with no room) and a voice in a room (records naming that room). A voice's records naming one room are one head; records naming different rooms are a voice in each room (CC 3.1.3.2: "The record names the key's one room in `room`, and the key has standing in that room only"). Within one room a room key that two different voices seat speaks for neither, and a voice whose removal of the key is in the row's own past no longer holds it.
- One type rule: a key's type is what any held record of it says, toward node or agent, in any arrival order. A voice is an agent's where any held founding record of it says agent (an add under it seats nothing, whichever record carries the mark); a key is a node's where any held record says node. A single record that is typed both user (or accord_holder) and node (or agent) is refused at the door and never held (CC 2.6.1.7).
- A reader's reading of a count over the genesis head by a key that a landed eviction already removed (CC 2.6.1.7: "A vote is read in the past of the row it is on. It counts unless that row has the eviction in its past"; CC 3.3.6.4): a reader with no acknowledgement of its own reads the count as standing; a reader that holds the landed eviction in force and has acknowledged it reads a count by one key at the genesis head as void (a sibling at the head), except a count that two or more keys met at the same head or one the acknowledged change has in its past; a count whose own row has the eviction in its past counts for no one. The reading is the same whether the count sits on the first or a second founding record of the key.
- Withdrawn: the earlier reading in which a second founding of one key was a rival, concluded nothing, and made a fresh reader wait (CC 4.4.3.30's "never picks" stays only for one key on two different persons' rosters).
- **In the crate** (`seat`, `line`; reference `models/causal_kernel/seat.py` `head_map`, `head_past`, `one_head_state`): a
  roster reads every founding record of a family of two or more at its genesis head (the least id, a name only), and reads
  the head's past as a genesis head's: a record of the family names nothing as the roster reads it. A row's own conclusion
  reads the rows as they name them, over its own past. The tips, the lines, the fold, the members at a head, the count's
  past, a counted eviction's cut, and a reader's line read at the head; a reader's roster leaves out the changes the reader
  holds void by its line (`seat.rosters_of`). Existing answers that change: the cases the model lists in
  `check_key_person.py` `ONE_HEAD_NOW` (each case name carries "[one head, CC 3.3.6.4: the answer of the one-record
  twin]"), and in `tests/founding_record.rs` the renewal cases (a renewal presented as a founding offer is the same genesis
  head; concluded by the key rule alone it keeps the person).

## [0.8.0]

The suites in force, read from the bundles, and two readings of the root made plain. The pin moves to
CIRISConstitution `rc24` at `7e0edf0` (the tables change only in the family model's sha256, now 089cbeae; no placement,
kept or signers cell changes). The suites are additive (a default method, a new module, a new function), and so is `mls::vouches_for_commit`. The
two readings below change existing answers, listed in the last bullet.

- **A counted successor is in force without a per-bundle acknowledgement** (changed: `Root::heads`; CC 3.2 T6 "What
  moves the head": "A later bundle moves it, and nothing else does"; CC 2.7.9: "A reader's own acknowledged head closes
  older heads for that reader only"; CC 3.3.4: "A sibling of the acknowledged head is behind no line, and the two wait as
  tips"; CC 3.3.6.4). The reader's line starts at its anchor, or at the bundle it acknowledged; a held, counted bundle
  that descends from the line through counted bundles is in force with no acknowledgement of its own, two counted
  successors of one bundle are both tips, and so is a sibling of the acknowledged head. A bundle strictly behind the line
  moves nothing. An acknowledgement closes what is behind it and admits nothing ahead; callers pass acknowledgement rows
  only as rows that close what is behind them.
- **An unanchored reader has the default suites** (changed: `Root::suites_in_force`; CC 2.1 and CC 2.6.1.13: "Absent
  means the suites this document names"). A reader with no bundle in force gets the default set; its holders, seats and
  grants still fail closed (`genesis_bundle_not_anchored`). It admits -70100 at the door and refuses -70101 as
  `not_in_force`.
- **Existing answers that change** (full list with old and new answers in `models/trust_root/` cases; from
  `heads_changed.md`): in `check_root.py` the join cases (h1 alone no majority; a bundle naming two of three; the reader
  that acknowledged only j1), the in-force cases (per reader; nothing acknowledged; anchor by thumbprints), S'' the tie,
  the grant cost and the grant under s2, RS2, EDGE, ceremony (ii), the settle cases (acknowledging the settler alone, the
  Constitution's case, one base per head, JR0, JR1, the halt residual), rules CL1, CL1b, CL2, CL6, the identity cases
  (acknowledged r alone; the reader holding only the sibling s), recovery, rebind and purge; in `check_root_suites.py`
  cases 4b and 13; in `check_delegation.py` the two (vii) cases. Each follows from a counted successor or a sibling
  moving the head; the old lineage is kept as a variant where a case lost its point.

- **Suites in force** (added: `RootBundle::suites`, `Root::suites_in_force`, module `suites`; CC 2.6.1.13 "Suites in
  force" and "Adding and retiring", CC 3.2 T6 "Two successors of one bundle"; model `models/trust_root/root.py`, cases
  `check_root_suites.py`, replayed by `tests/root_suites.rs`). `RootBundle::suites` presents the charter's `suites`
  member (signature and digest as COSE ids, key exchange as `wrap_algorithm` names), `None` where it is absent; its
  default body returns `None`, so every implementer compiles unchanged, and no associated type is added.
  `Root::suites_in_force(reader, default)` reads the bundles in force for the reader as `scope_in_force` reads their
  duties: one bundle, its suites, the default set where it has no member; several tips (a criss-cross included), the
  suites every tip names, an absent member read as the default set, never a wait and never one tip chosen. So a suite
  one tip adds is not in force until a join names the tips, a suite one tip retires is out at once, and where the tips
  share no suite of a kind none of that kind is in force until a join. A contested join reads as the tips held before the
  joins. A reader with no bundle in force (`genesis_bundle_not_anchored`) has the default set in force.
- **The default set and the door** (added: `suites::DEFAULT_SIGNATURE`, `DEFAULT_KEY_EXCHANGE`, `DEFAULT_DIGEST`,
  `suites::door`; CC 2.6.1.7, CC 3.3.2, CC 2.6.1.11, CC 2.6.1.3). The default set is -70100 (the composite
  ML-DSA-65 with Ed25519; -70101, the hash-floor suite, is defined and not in it), the two hybrid key exchange names
  `x25519_mlkem768_aes256_gcm_hkdf_sha256` and `xwing_hpke_aes256_gcm_hkdf_sha256`, and -16 (SHA-256). Until a bundle
  carries a `suites` member the default set is in force. `suites::door(kind, alg, in_force, implemented)` is `Ok` where
  the suite is in force and implemented, else `suite_refused` with the kind and `not_in_force` or `not_implemented`,
  `not_in_force` winning where both hold. It is never a wait, and is asked for every signature, wrap and digest.
- **A Commit's leaves by vouch** (added: `mls::vouches_for_commit`; model `mls.vouches_for_commit`). The reading of
  `members_for_commit` with the vouches kept: each device a Commit's tree may hold, mapped to the ids of the held vouches it
  stands under, each live for the room at the Commit's own `asserted_at`, not ended in the Commit's causal past, and, for a
  device added back with its key, read per vouch (CC 3.3.6.4: a vouch from before the return is not among them; the
  return stands where its landing is held). Its keys are `members_for_commit`, which now reads through it. For a reader
  that answers per vouch (which vouch a leaf stands under, which presented vouch is at its end): a returned device has an
  ended vouch and a live one under one key, which a key set cannot tell apart.
- **Two refusals** (CC 2.6.1.13). A bundle whose `suites` member leaves a kind with no suite is
  `genesis_bundle_schema`; a recovery that changes `suites` is `recovery_changes_other_seat`, as a recovery that
  changes another seat is. Not in this release: the retirement rules.

## [0.7.16]

Two readings the Constitution session ruled on 2026-12-18, as rule readings. The pin is unchanged (CIRISConstitution `rc24`
at `f4b36c4`).

- **A founding stands only where a person signs it, and a node is seated in no room but an infrastructure community**
  (`seat::seat_rule`, `seat::Seats`; added: `SeatRow::node_registration`, `CutSpec::held_records`, both with defaults;
  `check_key_person.py` FOUNDING_CASES, `tests/founding.rs`). A founding record (a `group:roster` founding row, any room kind)
  concludes only where at least one signer whose signature counts is a PERSON (CC 3.1.3.2 "A node gives no acceptance" and
  "A node at founding"; CC 3.2 "Infrastructure does not vote"). A key is no person where ANY key record held of it has an
  identity type that includes `node` or `agent`; the type is read from the records held, never from the founding's own past,
  so it does not depend on the order the rows came in, and a key with no such record held is a person (CC 3.2 "Who owns a
  key": "A device cannot accept anything for itself"). A founding no person signs is admitted, concludes nothing and seats
  nobody: one reason, `no_person_founder`, which replaces `agents_only_founding` (the all-agent room of 0.5.5 is a case of
  it). In a room that is not `infrastructure` a node's key is never seated, as founder or as member (CC 3.2 Trust + serve: a
  node serves "without being a member of any room"): the rule "every listed member signed" counts only the persons it lists,
  and a later admission of a node-typed key seats nothing. In an `infrastructure` community the founding seats its listed
  node members in scope `node` by the persons' signatures, a node never signs it, and it stands only where every PERSON it
  lists has signed. A roster of keys (kind `self` or `voice`) is no room: a node's or an agent's own roster seats its key (CC
  3.1.3.2; CC 3.2 Trust + serve). A private room founded by its room key stands where a held record of that key is typed
  `user` (CC 3.1.3.2 "A node's row in a private room"); the same with the record typed `node` concludes nothing. The owner
  binding is unchanged (CC 3.2). Persist's world 2 (two node-typed keys, a community founding, consensus `majority`) now
  concludes nothing and seats nobody; it is a case.
- **A device added back with its key** (added: `seat::key_evicted_at`; CC 3.3.6.4 "A device added back (normative)": "It
  SHOULD come with a new key, and the old key stays ended. Where it keeps its key, each row it signs after MUST have its new
  occurrence in its past, by naming under `voice` a head of the roster that seats it again."). An eviction of a device's key
  ends every leaf, vouch and KeyPackage of it from before the return (M10.5). A row the key signs stands for the person only
  where every landed eviction of the key is behind a standing return in that row's own past; a return stands only where it
  has its eviction in its own past, so a return beside the eviction, or before a later one, re-seats nothing.
  `mls::key_package_served` reads this for each KeyPackage in its own past; `mls::members_at` and `mls::members_for_commit`
  read it for each vouch, and the Welcome's KeyPackages likewise. `seat::key_evicted` keeps its meaning (a landed eviction
  is held, whatever follows); `seat::key_evicted_at(&c, &law, &spec, &row_id, &key)` is the per-row reading for a caller
  that holds row ids. `seat::person_keys` already listed the key again; the readers now agree with it.
- **What Persist must do.** Implement `SeatRow::node_registration` where it holds node keys (the twin of
  `agent_registration`; the default `false` reads a node's key as a person's), and move its two `key_evicted` calls to
  `key_evicted_at`. For key records it holds that a founding's past does not name, give `CutSpec::held_records`.
- **A ruled divergence, not changed** (`divergences`). Admitting a node to an `infrastructure` community asks for the node's
  cosignature, where CC 3.1.3.2 says "A node member of an infrastructure community is seated by the founders' quorum on the
  widening alone". The kernel admits less than the text, which opens nothing. The Constitution's divergence manifest records
  it as a persist entry; it is fixed when infrastructure admission is next touched.
- **Planted breaks.** The model's `type_from_past`, `node_signer_person`, `type_any_record_unread`, `node_founder_seated`,
  `node_admitted_seated`, `infra_person_unsigned_ok`, `founding_node_needs_sign`, `person_rule_any_roster` and
  `node_barred_any_roster`, and the four of the return (`evicted_by_whole_key`, `served_by_whole_key`, `evicted_whole_key`,
  `later_eviction_reseated`) are caught by the cases. The crate has nine planted breaks for the founding rules and six for the return, each caught
  by the tests (1536 in all). A tenth, for the own-roster rule, is retired: in the crate a roster of keys is no community,
  so the community test already leaves a node's own roster seat alone.

## [0.7.15]

A reading for a holder that dropped a row's past, and cases for planted breaks that failed no test. The pin is unchanged
(CIRISConstitution `rc24` at `f4b36c4`).

- **Taking a row back when its past is no longer held** (added: `seat::key_ends_before`, `seat::withdrawal_by_author_kept`).
  `seat::withdrawal_by_author` reads, of the target, only its signer and which key-end rows (an unseat, a key's revocation,
  the landing of a one-day eviction) are in its own past. A holder that drops a row's past keeps those ids with it
  (`key_ends_before`, asked of the row before the drop) and later passes them, with the target's signer, to
  `withdrawal_by_author_kept`, which gives the answer the full reading gives. The links are still read from everything
  held. A holder that kept nothing for a dropped past waits and does not ask: an empty set reads the target as signed with
  no end before it, which would give a row a removed key signed after its removal to that key's person. Every case of
  `check_acts_by_person.py` that asks whose withdrawal it is now also answers through the kept form, and three cases
  present a target without its past.
- **A one-day request the target saw and kept signing through** (`check_lone_silence.py`, ten cases). A row of the target
  that has the request in its past is a sign of life unless the waiting row cites that very row; a cited row covers no
  other. So the same request lands only where every such row is cited, and a new request (which has those rows before it)
  lands a day on. The model's planted break `silence_cite_covers_past` reads the other way and is caught.
- **The opener's own withdrawal is its person's** (`check_key_person.py`, three cases): any live device of the person that
  opened a window withdraws it; another person's device does not.
- **Rule 4 for a landed one-day eviction, and a change at its landing** (`check_key_person.py`, six cases).
- **Planted breaks** (1521). Of the nine planted breaks of the 0.7.11 crate that failed no test:
  - four are caught: "a window's answers read by key before the opener's withdrawal", "a resignation ends no stay" (it
    turned off one of two routes by which a resignation ends a stay; it turns off both), and the two of `evicted_from`;
  - one, "a voice's landing recounts over self", changed a field the recount never reads; it is replaced by a break on
    the field it does read, which is caught;
  - two are retired, the reason stated in the script: "two rosters of one genesis key read as two persons" (since one self
    roster per identity no key is on two rosters of one genesis key) and "merge: the tip's departed founders by the seat's
    own leaving only" (the two readings it swaps differ only for a duty, and an infrastructure room's founder is none);
  - two still fail no test: "node claims: a voice's nodes are owned by its first room key alone" and "seat: a proposal's
    window rows are void with it until its count is met". They stay in the list.
  Three planted breaks are added for the readings above.

## [0.7.14]

Two readings in the crate, and the cases that show them. No change to the API. The pin is unchanged (CIRISConstitution
`rc24` at `f4b36c4`).

- **`seat::members_in` reads the answers that land a device list's change** (`seat::members_in`,
  `seat::members_in_scopes`; a window reads its counts through them). A counted change of a person's device list stands
  by the other devices' answers, which come after it (CC 3.3.6.4; 0.6.12). Asked at such a change, the members are read
  with the answers held: `seat::members_at` and the reference model read them, `members_in` did not, and so left out
  the device that change seated. Its own description says it is `members_at` over any rows; now it is. Was, since
  0.6.12: a window opened at a head that landed by an answer row read its counts over the list as it stood before that
  head.
  - What moves: a one-day request to add or remove a device, opened at a head that landed by another device's assent.
    Its counts are now over the list that head gives: the device the assent seated may ask, may be asked about, and is
    one of the others whose objections are counted.
  - What does not: a head that landed by the signatures on its own row; every room; `seat::members_at`.
- **An answer is a window's by the row it answers** (`window::rule` and its forms). A device's assent to a plain change
  of its list and an objection inside a one-day request are the same kind of row on the wire. `window::rule` now
  returns `None` (not a window row: conclude it by the seat) for an answer whose target is held and opens no window,
  whatever `WindowRow::win_kind` says of it. Was: such a row typed as a window's answer concluded nothing, so in a set
  read by `window::rule` first the change it assented to never landed. An adapter that already clears `win_kind` on
  such rows (persist does) reads as before; the reference model's `window.rule` reads the same.
  - It admits what CC 3.3.6.4 counts ("every other roster key votes by an answer row") and nothing else: an answer
    whose target is not held still concludes nothing, and an answer to a window's opening is read as before.
- **The members at named heads, asked directly** (`check_count_heads.py`, `MEMBERS`): 19 readings of
  `seat.members_at` at heads a caller names, over the rows one of its rows has in its past. A counted row asks this only
  at its own heads, after the head rule has passed them, so until now no case and no fixture asked it anywhere else.
  - The newest of the heads named is read: one in another named head's past is dropped, whether or not it concluded. A
    head the asking row does not hold seats nobody.
  - An acceptance after the head completes a seat an offer placed there. An offer that ended completes none: the offer
    or the acceptance withdrawn, or the key removed by a count that has the offer in its past.
  - A device list's change is read with the answers the asking row holds, and without them where it holds none.
  - Several newest heads are folded.
  The seat fixture carries each, and `tests/seat.rs` replays it through `seat::members_at` and `seat::members_in`.
  The model's planted break `acceptance_ends_unread`, retired because no counted row told it apart, is back with the
  case that does.
- **A one-day request at a head that landed by an assent** (`check_count_heads.py`, `LIST_WINDOW`): seven cases over a
  list of three keys whose third was seated by the second's assent. The request lands where it names the assent. Where
  it does not, it is not counted and opens nothing (CC 3.3.6.4, "The head a self-roster row names": a row that names
  as its head a change that landed by answers must name those answers). The third key's objection is counted among the
  others. The seat fixture carries them under the window rule. The model's two cases of a window opened at
  the newest head and at an older one (`WINDOW`) are in the seat fixture too.
- **Planted breaks.** The run of the 0.7.11 crate's 1,518 planted breaks is not finished. Of those run so far, thirteen
  failed no test, each confirmed by `tools/kernel_crate_plants.sh` itself (0.7.13 dealt with a fourteenth). Four are
  caught as of this release:
  - "a window opened at an old head": the model caught its twin; no fixture carried the case.
  - "a count read at every head it names, not the newest" and "an ended offer completed by an acceptance": each shows
    only where the members are asked directly.
  - "no reader exclusion": the line it replaces is in `seat.rs` three times, and the script replaces the first, in
    `seat::roster_void`, not in `seat::for_reader`, which the plant is named for. Its target now carries the lines
    around it.
  Nine are not caught yet. Each gets its case, or is retired with the reason, in a later release, and the whole list
  goes into `data/runs/` when the run ends.
  `tools/kernel_plants_targets.py` now fails on a target that is in its file more than once, unless the plant is listed
  in it: 18 are listed, each of which breaks the first of several places. Two planted breaks are added for the two
  readings above: 1520 in all.
- Not done here: the reader's void set as `seat::roster_void` and `seat::ack_void` read it has no planted break of its
  own. `seat::members_at` and `seat::members_in` are still two bodies for one question; the cases above hold them to
  the same answers.

## [0.7.13]

Text: rule 2 of the batch ruling (a row from behind its signers' own later row), as the Constitution ruled on 2026-12-18.
No change to the API. The pin is unchanged (CIRISConstitution `rc24` at `f4b36c4`).

- **Any later row of its signer puts a row behind** (`seat::recount_on_growth`: the seat walk and the trust walk). A row
  signed at an old head of a room is re-counted at the newest counted changes where the reader holds a later row of one
  of its deciding signers that names a newer head: a vote, an admission, an acknowledgement, a post. A withdrawal of an
  offer that seats a key in a self roster (a person's device list, a voice's list of room keys) ends no seat (CC 3.3.6.4),
  and it is still such a row. Was, since 0.7.4: that one kind of row was set apart and did not count. No sentence of the
  text set it apart.
  - What moves: only a scene where such a withdrawal names a newer change of a room and its signer then signs at that
    room's old head. The late row is now re-counted, as it is where the signer's later row is a post (cases B13 beside
    B11 in `check_duty_seats.py` and `check_trust_rows.py`, each with a control: the same withdrawal naming nothing of
    the room is no row on it).
  - What does not: a device list itself, where no row gives way because its signer signed something newer (D16).
  - It refuses more than before and admits nothing new.
- **Planted breaks.** The crate's planted-break run of 0.7.11 found that the break removing the old exception failed no
  test: no case isolated it. It is replaced by one that puts the exception back, which B13 catches.
- `models/README.md`: the table of checks has a row for each of the 61 model checks `check.sh` runs, in the order it
  runs them (it described 34, seven of them twice), with counts from the kept run of `data/runs/`; the two checks this
  release adds cases to carry their new counts.

## [0.7.12]

Tables and a kept run. No function of the crate, no model and no proof changes; the pin is unchanged (CIRISConstitution
`rc24` at `f4b36c4`).

- **Three tables about this repository** (`data/README.md`, "About this repository"), each written by a tool and held
  current by a new step of `check.sh`:
  - `data/claims.tsv` (`tools/claims_table.py`): a row for every use of a status label in the pages, with the clause
    and the claim word for word, the theorems a clause names resolved against `proofs/`, and the commands and outputs
    it quotes. 198 rows.
  - `data/ties.tsv` (`tools/ties_table.py`): a row for every public function of the crate, with the Python reference
    it names, the theorems and specs `FORMAL_GAPS.md` names for it, and the conformance runs that call it. 568 rows.
    `--orphans` prints what matches nothing.
  - `data/parent_paths.tsv` (`tools/parent_paths.py`): every "(parent repository)" citation, and whether its path is in
    the parent's tree at the two commits `PROVENANCE.md` names. `PROVENANCE.md` says what the words mean.
- **A kept run** (`data/runs/kernel-v0.7.11/`, read with `data/runs/README.md`): one whole `./check.sh` over the 0.7.11
  crate, models and proofs, every step but the crate's planted breaks: 69 steps, each exit 0, with each step's output,
  time and peak memory and the versions of the tools. `CHECK_LOGS=<dir> ./check.sh` keeps a run; `PROOF_LOGS=<dir>`
  does it for `proofs/build.sh` alone. The list of the crate's 1,518 planted breaks, each with the test that catches
  it, is not in this release: that run has not finished.
- **Toolchains stated once.** `proofs/lean-toolchain` names the Lean version and the workflow reads it. Both workflows
  build with Rust 1.95.0 (were `stable`); the MSRV job is as it was.
- **Counts on the pages, corrected from the kept run.** They were those of earlier releases.
  - `README.md`: `check.sh` runs seventy-three steps (was "fifty-six"): sixty-one model checks (was "forty-seven") and
    seven checks of the data and tools (was four; three are new in this release). Thirty-four proof files, 771
    theorems reported, 5106 declarations audited (was 33, 753, 5020). 1518 planted breaks in the crate (was 1272).
    Fifteen proof files are this repository's own (was fourteen: `Persons.lean`, added in 0.7.4, was not counted).
  - `REVIEW.md` and `proofs/README.md`: the same proof line (was 754 theorems and 5022 declarations; in `REVIEW.md`
    also "734" and "4,985"). The seven files added for the crate print 51 theorems (was 52). `Persons.lean` prints 18,
    and `proofs/README.md` now lists them.
  - `crates/ciris-kernel/README.md`: 1518 planted breaks (was 387), counted by `tools/kernel_plants_targets.py`.
  - `models/README.md`: 93 properties for `check_rosters.py` (was 90), 79 facts for `check_roomkey.py` (was 77).
  - `PROVENANCE.md`: `Persons` is among the proof files written here.
  - The counts left as written are listed against the run in `data/runs/README.md`.

## [0.7.11]

Text: CC 5.4.6 item 1 and "An announcement is a binding" (the Constitution's rulings of 2026-12-17); CC 2.4.1.1 rule 1,
CC 2.6.1.7 and R6 of `PERSONS_AND_DEVICES.md` (rulings of 2026-12-18). Two additions to the API:
`route::Kind::OwnerBinding` and `seat::withdrawal_by_author`.

- **Whose withdrawal it is** (`seat::withdrawal_by_author`, new; the seat rule for a withdrawal row). A withdrawal is by
  the author of the row it names where its signer and the row's signer are one party: the withdrawal's signer read as an
  authored act at the withdrawal, the row's signer as who it signed for at the row.
  - A row signed on one device of a person is taken back from any live device of that person, a row signed by a device
    removed since included. Was, in the seat rule: only where the person's first key had signed the row.
  - A removed key's withdrawal stands only where the removal's request has it in its past or names it as trusted, for a row
    it signed before the removal as for one signed after.
  - A key two persons' lists hold speaks for neither, and still takes back a row it signed itself; it takes back nothing
    another device signed.
  - For an adapter: answer `withdraws::Parties::same_author` for a withdrawal row from `seat::withdrawal_by_author` over
    the concluded set, and compare no keys yourself.

- **An owner-binding is an announcement** (`route::ever_bound`). A row presented as `Kind::OwnerBinding` that binds the
  key (`of`), carries the key's own statement, and is at any scope but `self` counts as a binding of the key does: live,
  withdrawn, re-bound or revoked, and whether or not its owner's statement concludes. The owner's key is not bound by it,
  and a row without the node's own statement counts for nothing. The rest of the route lane reads the row as any other:
  it is no route.
- **`linked_bound` reaches the nodes a person bound** (`seat::linked_keys`). The keys one step from a key now include the
  keys it owns or owned by an owner-binding, live or ended (the inverse of its owners). So a node reaches its owner, the
  owner's person, and every node any key of that person bound.
- For an adapter: present each held owner-binding of a key among the rows handed to `ever_bound` and `linked_bound`, as
  `Kind::OwnerBinding` with `of` the node and `self_scoped` answering for its `cohort_scope`. An adapter that presents
  none gets the answer of the route bindings alone. A `match` on `route::Kind` with no wildcard arm needs the new arm.

## [0.7.10]

Tables only: regenerated from CIRISConstitution `rc24` at `f4b36c4` (`family_model.json` sha256 043e3652, 195 families).
Text: CC 6.1.5 N5, and the person and device text (CC 2.4.1.1, 2.6.1.7, 2.7.3, 3.3.6.4, 4.4.3.30, 5.1, 5.4.6) the crate has
read since 0.7.4. No function changed.

- `descends_on_withdrawal` is `bytes_and_words`, was `row`, for 19 families: `accord:*`, `accord:lifecycle`,
  `admission:unit`, `agent_files:{kind}:{platform_or_target}`, `census:expected_active`,
  `evidence:{suite}:{kind}:{cell}:{prefix}`, `hardware_custody:{platform}`, `holon:claim`, `holon:stake`,
  `ledger:checkpoint:{unit}:{version}`, `ledger:head:{unit}:{version}`, `ledger:promotion:{version}`,
  `licensure:{authority_id}`, `mesh_config:{key}`, `provenance:build_manifest:{target}`,
  `provenance:build_manifest:{target}:locale:{lang_code}`, `provenance:file_manifest:{target}`, `session:{kind}` and
  `settlement:*`. A holder other than the signer drops a withdrawn row's bytes-plane objects (its disclosures and blob) and
  keeps the signed statement. `erasure::may_erase` for a withdrawal of one answers `Erase(Plane::Bytes)`, was
  `Erase(Plane::Row)`. No other cell changed.
- For an adapter: a store that kept the statement of a withdrawn row of these families by its own list no longer needs the
  list.
- The vector files name the new pin in their `constitution` line. No vector case changed.
- `tests/fixtures/node_claims.json` is the full generator's file again (0.7.9 shipped it from a run of that one fixture,
  which leaves eight policy names of other fixtures out of its `law` table; no case differs).

## [0.7.9]

No signature changed.

- Final by acknowledgement: the receipts that settle an act are those of the members its cut is counted over. Where a count leaves
  out the key it removes (a member's removal under the room's protocol), that key's receipt is none of the n - t + 1. Was: any
  member's receipt at the head counted, the removed member's too, so such a removal could read final with t members of the count
  unacknowledged. `seat::final_by_ack`.
- A key on two persons' lists speaks for no one (CC 4.4.3.30). For an AUTHORED act (`seat::author_person_at`, an acceptance, a
  withdrawal, a lone act) the lists are read from the rows held: a list holds the key where the key has a standing seat on it,
  unless that list's removal of the key is in the act's own past. A removal beside the act, or after it, frees nothing. Was: read
  from the act's own past, so an act naming one list was that person's. A VOTE is unchanged: it is read in its counted row's own
  past, so a count that concluded stays concluded.
- A device whose place on a list landed through an answer that its act does not have in its past is read from the rows held: its
  acceptance or withdrawal is its person's. Was: nobody's, unless the act cited that answer. An act may still cite it.
- A removal that names an act as trusted reaches it wherever an act's person is read (R3): a seat's withdrawal by the removed
  device, and a binding by a device whose link the binding does not name. Was: there only a removal with the act in its past did.

## [0.7.8]

The rulings of 2026-12-17 (CC 2.4.1.1, CC 3.2 (iii)). No signature changed.

- An owner binding stated by a device that later revokes its own key stands where the revocation's moment comes after it, or has it
  in its past; it falls under a revocation that states no moment, or one before it. Was: it fell under any own revocation.
  `seat::live_owner`, `live_binding`, `nodes_of`.
- An offer of a duty or a role is accepted by the person it invites from any live device. Was: by the invited key alone.
- A one-holder clause of a window (a moderator's answer) reads the holders at the head the opener names: a holder's laying down
  ends no answer it gave before. Was: read over every row held, so the recount dropped it. `window::outcome`.
- A key's own revocation and a vote: outside a device list, a voice on a counted row stands only where the revocation has that row
  in its past, or a settled act was counted over it. A stated moment spares no voice: the instant a row states is its proposer's.
  (As 0.7.x reads it; said here.)
- The model reads an answer that names a list by its first key, as the crate does.
- CI: the budgets of the `check` job and of `fixtures current` follow the clock (150 and 45 minutes); from 0.7.4 both ran past
  their limits on main and were cancelled with no step failed.

**Not in this release.**

- A device whose place on a list landed through an answer that one of its acts does not have in its past: the seat readings (an
  acceptance, the withdrawal of a seat) read that act as nobody's, where `seat::author_person_at` reads the person. Until the next
  release such an act cites that answer (the `cites` of `seat::next_change_names` for the list).
- A key on two persons' lists speaks for no one (CC 4.4.3.30). `seat::author_person_at` reads the lists from the act's own past
  and can still answer a person there; one reading for every function is in the next release.

## [0.7.7]

- A one-day request that is also a counted change (a list change with `evicts` or `adds`, the one row ADOPTING describes) is opened
  by any of its counted signers seated at its head. Was: by its presented signer alone, so a removal led by the key whose own
  addition was its head concluded nothing, and the removed key kept its authority (G2: who is presented as signer changes no
  answer). `window::rule`. No signature changed.
- `withdraws::Parties`: `same_author` and `same_person` read a device by `seat::author_person_at` at the withdrawal row, never by
  the person's live keys.
- New test `signer_links.rs`: the presented signer changes nothing, read with the window rule and the device links.

## [0.7.6]

- An owner binding signed by a device that is later removed stands where the removal reaches it: in its request's past, or named
  in its `trusted_through`, as for any act of the device (R3). Was: only in its past. `seat::live_owner`, `live_binding`,
  `nodes_of` and the owner reading answer so. No signature changed.

## [0.7.5]

No function changed; no answer changed. The checks run after 0.7.4's tag, and what they asked for:

- `tools/kernel_conformance_runs.txt` lists the ten conformance runs 0.7.4 added (0 disagreements in 7,116,882 cases).
- The attack model's memos are bounded, so `check_attacks` stays inside its 2 GB per process again.
- Attack 1 ends the moderator's seat by the moderator's own withdrawal: since 0.7.4 one of a duty's conferrers ends an accepted
  duty seat alone no more.
- New cases: who is presented as a list removal's signer changes nothing, for a person's devices and a voice's room keys.

## [0.7.4]

Text: CC 5.1 (a Welcome's `sub` is the member whose device joins). Fixes `mls::welcome_counts` and `mls::welcome_starts`
for a member's second and later devices.

- A Commit may cite the withdrawal of a vouch it follows: only a cited KEYPACKAGE must state the Commit's suite.
- A Commit whose head is a membership row (an admission, a removal, a leaving) stands on the group of the version beneath it
  (`CommitRow::version_mls` of the version its heads lead down to). Everything else is read at the membership row. A version
  that states no `mls` ends the walk: no Commit stands on it.
- `key_package_served` is false for a device that was removed from its person's list or whose key is revoked.
- A vouch for a leaf is withdrawn by the key that signed it alone (`withdraws::admits`; a caller presents the target's
  `WithdrawRow::family`, `mls:leaf_vouch`). Was: any key of its signer's person, the member it names, and their delegates.
- `welcome_counts`: the Welcome's `sub` ([`WelcomeRow::welcome_joiner`]) is a MEMBER (a person, an agent, or in a private
  room a voice), read as seated at the cited Commit's roster head, as before. The KeyPackage the Commit spends may be signed
  under ANY live device key of that member, not only the member's own key. Answers that change: a Welcome whose `sub` is a
  seated member and whose KeyPackage is signed by one of that member's devices now counts (was: no); a Welcome whose `sub`
  is a device key, not a member, does not count (as before, the device is not on the roster). A KeyPackage signed by a key
  that is not a live device of the member does not serve. The link from member to device is read as a leaf vouch's is
  (`members_for_commit`): in the KeyPackage row's own causal past (`seat::author_person_at`), an eviction or a revocation of
  the device in the Commit's causal past ending it. A KeyPackage of a device therefore names the head of its person's key
  roster that seats the device, as a vouch does. A member's first key reads as itself, as before.
- `welcome_starts`, `branch_standing_from`, `commit_head_from`, `commit_delta_from`: the reader is a DEVICE. A Welcome makes a
  start only where the Commit spends a KeyPackage signed by a key of `me` that serves the Welcome's member. A Welcome for
  another device of the same member (the same `sub`) gives no start. Arms (a), (b) and (c) are unchanged.
- For an adapter: `welcome_joiner` returns the row's `sub`, the member; nothing else to change.

### A person and their devices

Text: CC 2.4.1.1, CC 2.5.4, CC 3.1.3.2, CC 3.2, CC 3.3.6.4. The rules in one place:
`models/causal_kernel/PERSONS_AND_DEVICES.md`. Additive: every function that read by the signing key alone stays, marked
`#[deprecated]`, beside the one that reads by person. Every new trait method has a default. `seat::person_keys` and
`seat::linked_keys` now ask for a row type that also implements `key_end::KeyEndRow`.

**Who acts.** An act signed by any live device of a person is the person's act, in a room as elsewhere.

- The link from a device to its person is read from everything the reader holds, whether or not the act names it
  (`seat::Links`, `CutSpec::links`). A vote is read in its own row's past, and no later row takes it back.
- Whoever took an act, opened a window or wrote a post is that person on every device: a person does not review a takedown
  of their own post, receipt or countersign their own act, or release what they withheld, from a second device.
- A removed device's acts stand where the removal's request has them in its past or names them in `trusted_through`. A seat or a
  duty it accepted in a room stands whether or not the removal names it: it ends when the person leaves or the room removes them.
- A key's own revocation that states a moment spares the acts stated before it. One that states none voids every act of the
  key. Neither voids a row of the person's device list or of a voice's list of room keys unless the revocation is in that
  row's own past, nor a founding record or an accepted seat that the revocation has in its past,
  or that a count final by acknowledgement was counted over. Replacing a key by a new one takes back no seat the old key signed.
- Concluded is not in force. Ask `act_in_force` or `author_person_at` before anything that cannot be undone.

**A device list, and a voice's list of room keys.**

- A change is judged once, at its own row's past, with the answers to it. It is not counted again when its signer signs
  something newer elsewhere.
- Beside a change the reader has acknowledged, at the SAME head, a change whose count two or more keys met stands. A change
  one key carried, and a one-day change, are void for that reader. Beside an acknowledged change at a LATER head a change is
  void unless a later change in force has both in its past.
- A one-day change in its past never keeps a counted change from standing. A landed one-day change does keep a later one-day
  request at the older head from standing; it is asked again at the newer head.
- A change built on a one-day change that was undone is counted over the list as that head reads now. A one-day change built
  on one stands by itself, and the returning device answers it separately.
- A change is built on the heads it names, not on every row in its past. A request that is not in force, or a row that changes
  nothing, falls alone: a change that has merely seen it stands. A change in its past bars a later one only where it is built on
  a head the later one names.
- A one-day removal is final only by more than half of the list as it was before it. Signed again on top of its own landing, over
  the list that landing left, it falls with the landing when the removed device objects.
- The first key of a list is never added back once removed; the device gets a new key.
- A second row that adds a device already on the list changes nothing: it adds no vote and takes nobody off.
- Removals at one head that together would leave nobody on the list conclude nothing.
- A device named in a one-day removal stops it by any row of its own the request did not know. A row the waiting row cites
  is never such a sign. Where a cited row is not held, only an objection by the device stops it.

**Who may take back what.** Who is presented as a row's signer changes no answer.

- An offer ends by the invited key's own withdrawal, or by its lone conferrer's. Before the acceptance a lone conferrer's
  withdrawal also ends a duty or counted offer. One signer of a counted offer ends nothing.
- An acceptance ends by a withdrawal of it that its person signs, from any live device. One a removed device signs
  counts where the removal reaches it, as any of its acts.
- Appointments made together are one batch by the signers with standing.

**A person's nodes.** Any live device of a person claims and releases the person's nodes, and any live room key of a voice
the voice's. A node stays owned while the person has one live key.

**New functions.**

- `seat::next_change_names(c, law, spec, obj, removing, own) -> (heads, cites)`: the rows the next change of a list must name,
  for the key `own` that writes it. A producer names all of them. A removal leaves out what the removed key landed alone; and
  what is void for `own` is left out, except where the row removes the key it added. Remove one key at a time. Always give
  `own` for a removal: without it every change in force is named, and the count is over a longer list.
- `seat::device_list_owed`: the rows of a person's list that a contact is owed.
- `audience::audiences_owing`, `seat::nodes_ever_of`, `seat::person_keys_ever`: a removal, its window and its answers are owed
  to the key it names and to every node the person ever bound. For delivery only.
- `window::landing_stands`, `window::self_roster_stands`: whether a landing still stands over the rows held.
- `seat::left_in_past_by`, `seat::stay_ended_in_past_by`, `seat::count_left_by`, `seat::ended_seats_under`: the readings by
  person, beside the deprecated `left_in_past`, `stay_ended_in_past`, `count_left` and `ended_seats`.
- `parents`, `window::is_parent_of`: which of the rows a row names must be held first. A row it only cites or holds good is
  a reference and is not waited for.

**For an adapter.** Each has a default, and each default reads as before except where stated.

| Method | Say |
|---|---|
| `CutSpec::links` | the device links, after a first pass without them (see `Links`). Default: none, so a link counts only in a row's own past |
| `CutSpec::target_assents` | whether a removal's target may say yes to it. Default: yes for `self_roster_evict` (a changed answer) |
| `Row::is_parent` | `window::is_parent_of(self, id)` |
| `WindowRow::at` | the instant stated on EVERY row, not only on receipts and landings. A row that states none counts as a sign of life |
| `WindowRow::cited` | `refs.also.cites` |
| `WindowRow::named_as_parent` | the ids the row also names under a parent role |
| `WindowRow::self_revocation` | the key a `key:revocation` by that key revokes, and its moment |
| `WindowRow::spans_window` | whether the landing comes a full window after its receipt |
| `SeatRow::revocation_spares` | whether the stated moment spares the act |
| `AudienceRow::removal_target`, `is_withdrawal` | the key a removal names; whether the row is a withdrawal |

**Answers that change for stored rows.** No stored row needs to be rewritten. A person who removed a device before should look
once at what that device had decided, where the removal named nothing in `trusted_through`, and sign again what they keep. Posts
keep their author.

**Vectors.** `tests/vectors/persons.json` follows the rules above: `persons.keys_genesis_revoked` now expects the person's other
devices, and `persons.keys_device_revoked_all` is retired (a key's own revocation voids no row of its device list, so it read as its
by-past twin). Verify re-vendors it; no other vector changes.

**Not in this release.**

- The tables are generated from CIRISConstitution `rc24` at `be9ff19`. `rc24` at `c36b42a` changes `descends_on_withdrawal` from `row`
  to `bytes_and_words` for 19 families (CC 2.7.10): a withdrawn row of these loses its bytes and keeps its signed statement.
  `erasure::may_erase` still answers `Erase(Plane::Row)` for them, as 0.7.3 does. Until the next release a host keeps the statement:
  `accord:*`, `accord:lifecycle`, `admission:unit`, `agent_files`, `census:expected_active`, `evidence`, `hardware_custody`,
  `holon:claim`, `holon:stake`, `ledger:checkpoint`, `ledger:head`, `ledger:promotion`, `licensure`, `mesh_config`,
  `provenance:build_manifest`, `provenance:file_manifest`, `session`, `settlement:*`.
- A duty or a role offered to a person is accepted under the key the offer names, the person's first key. Another device's acceptance of
  it concludes nothing. An invitation to a room is accepted from any live device.
- `tools/kernel_vectors.py --check` stops at `key.view.cosigner_revoked_after`: the tool presents each voice of a counted row as its
  signer in turn, and the model's presentation then gives the widening's proposal the presented signer as its author, a key that
  revoked itself. The committed `keyview.json` is unchanged and its answers stand; the tool is corrected in the next release.
- Not run on this release before the tag: the Lean proofs, TLA+, the whole of `check.sh`, the planted breaks of the crate, and
  `check_attacks`. They run after it, and what they find is fixed in the next release.

## [0.7.3]

Tables only: regenerated from CIRISConstitution `rc24` at `be9ff19` (`family_model.json` sha256 6256a7cf, 195 families).
Text: CC 2.7.10. No function changed.

- `descends_on_withdrawal` is `nothing`, was `row`, for `mls:commit`, `mls:key_package`, `mls:leaf_vouch` and
  `mls:welcome`. A withdrawn row of these families is still held and served to its own audience, and the withdrawal ends
  its effect only. `erasure::may_erase` for a withdrawal of one answers `Keeps`, was `Erase(Plane::Row)`.
- For an adapter: a store that passed `kept_elsewhere = true` for these four families to keep them through a withdrawal no
  longer needs to. `kept_elsewhere` still reads as before for every other act.

## [0.7.2]

Text: CC 5.3.2 "An inline file publishes no head", CC 3.1.3.4, CC 3.1.2.1 "The file-tree manifest".

- An inline file (a `file:v1` row) of at most 16,384 bytes carries its bytes in its row and has no separate blob. A blob
  that a row cites by digest, such as the file-tree manifest blob in `evidence_refs[]` of a
  `provenance:file_manifest:{target}` row, is a separate blob at any size.
- New: `blob::FileRow::carries_bytes(&self) -> bool`, defaulted to `true` (a `file:v1` row); a row citing its blob by
  digest answers `false`. Not a break: an adapter that does not override it answers as before.
- Gate 0 of `blob::may_offer` and `blob::may_receive` reads it: a small blob is `bytes_in_row` where no row names the
  digest or some row naming it carries bytes; it passes to the later gates only where some row names it and none of
  those rows carries bytes. A large blob is unchanged.

## [0.7.1]

Text: CIRISConstitution rc24 at `0465e0c1`, the sentences on how a key bound under an identity signs (CC 2.6.1.7, CC 2.4.1.1 "Which
record begins a self", CC 3.2 "Who owns a key": "The owner is a self", CC 3.3.6.4); tables still at `v1.0-rc24-pre2`.

- The owner of a binding is a self (CC 3.2): a binding concludes only where the party its owner statement's key speaks
  for, in the binding's own past, is its `author`. So a key bound under an identity owns nothing by a binding it
  authors under its own reference. A key whose binding's past holds no seating of it reads there as a key in no
  roster (the cost the text states).
- A key's record is the genesis record of a self only where it is typed `user`, carries no `room`, and its `author` is
  its `sub` (CC 2.4.1.1). A self-roster founding signed by a key that, in the founding's own past, is a live key of
  another identity's roster is the genesis record of nothing. The rule of one self roster per identity is unchanged.
- New: `seat::Persons::statement_voice(kid, iss, own_row) -> StatementVoice` and `seat::statement_voice_at`, what a
  statement speaks for given the identity it signed as (CC 2.6.1.7): `SpeaksFor(party)`, `KidNotOfIss`,
  `SeatedKeySignsAsItself` (`seated_key_signs_as_itself`: a key bound under another identity that signs under its own
  reference outside its two rows is no voice of anyone; the row stands or not on its other statements), `OwnRow` (its
  proof of possession on an occurrence row, which MUST be so signed, or its own revocation of itself, which MAY be),
  `NoVoice`. Read over the statement row's own causal past; a caller whose past is not held waits.
- No new trait method. An adapter calls `statement_voice` at its door with the statement's `iss`; the crate's other
  readings still read `kid`.

## [0.7.0]

Text: CIRISConstitution rc24 99fd50a2, as at 0.6.27; tables still at `v1.0-rc24-pre2`.

The first lock-capable cut (CIRISLock; CIRISVerify FSD-009), with CIRISVerify 24.1.0.

- `key_end::first_key(c, k, ret, roster)`: the first key of `k`'s rotation chain, the key from which `k` descends by
  concluded rotations. It reads the chain of rotation records and its rivals: a key "reaches the genesis key's record
  through rotation records" (CC 2.6.1.7), and "two rotations of one key, neither naming the other, hand on nothing
  until a rotation names both" (CC 2.4.1.1). A key with no rotation into it is its own first key. A step from a
  predecessor `p` stands only where `key_end::successor(p)` is `k`, so a rotation voided by the self roster, one
  without the closing void, and a fork of `p` stand for no step. `None` where the rows show no single descent: two
  predecessors, a step that does not stand, or a cycle. A renewal is no step.
- It serves CIRISVerify FSD-009's naming rule (section 5.7): a stored secret is named by the first key of the peer's
  occurrence. The sentence "A reader MAY refuse a session where the rows it holds do not show that descent" is not
  yet in the Constitution's text. `None` leads only to a refusal, never to a session without the link.
- No new trait method; no existing reading changed.

## [0.6.28]

Tables only: regenerated from CIRISConstitution `v1.0-rc24-pre2` (commit a6405c2, `family_model.json` sha256 c777e658,
195 families). Text as at 0.6.27. No crate reading changed.

- `key:revocation`'s signer cell is now a table cell, `self` or `owner_of_subject`; it was prose, so
  `signers::may_sign` answered `Undecided` for the family and now answers. The cell is wider than the rule: that the
  owner names its binding in `refs.head` and ends that binding only stays the seat lane's reading
  (`SeatRow::key_revocation`, 0.6.25). For this family `Refusal::NotTheSigner` is a row that concludes nothing
  (`key_revocation_no_standing`), not a row refused at admission (CC 2.4.1.1).
- The family model also carries, and this crate does not yet read: the optional `refs` of `key_grant:{axis}` and the
  sealer proven through the roster on each axis (CC 3.3.2, #124); `held_since` on a `session:*` renewal (CC 2.1,
  CC 3.1.3.1). Three refusal names are new in the Constitution's table: `key_grant_signer_not_sealer`,
  `membership_acceptance_withdrawn` (returned since 0.6.24) and `session_renewal_mismatch`.
- WIRE_MAP, the `iss` rule: on every `identity:occurrence` row the bound key's proof of possession has `iss` equal to
  the key's own reference, and the door MUST NOT refuse it under the persons-map rule (ruled 2026-12-14, CC 3.3.6).
  Whether a seated key may sign any other row as itself is under review with the Constitution; the sentence stands
  as it was. No crate reading changes: the crate reads `kid`.
- `data/divergences*`, `data/transitions.json` and `data/ui_primitives.json` are not re-pinned here (#106).

## [0.6.27]

Text: CIRISConstitution rc24 99fd50a2 (CC 5.4.6 item 1, CC 2.6.1.3, CC 2.6.1.7, CC 3.2); tables still pinned at `v1.0-rc24-pre1`.

- `route::ever_bound(rows, key)`: the caller holds a binding of the key at any scope but `self`, withdrawn,
  superseded or ended included ("anonymous from its first run or never ... no later act unlearns them"). New REQUIRED
  `RouteRow::self_scoped()`.
- `route::linked_bound(rows, key, links)` with `seat::linked_keys`: some key the rows link to the key (its owners by
  any owner-binding, live or ended; its self roster mates, evicted included; the keys of its person), followed to the
  end of the closure, is ever bound. A statement under both keys is no link.
- An owner-binding's owner is its payload's `author` (CC 2.6.1.3): the binding seats only where its owner statement
  is the author's or a key of the author's person read in the binding's own past; every owner reading reports the
  author. Its voices are the node key, the author and a key of the author's person; a withdrawal by any other
  presented cosigner ends nothing. New REQUIRED `SeatRow::author()`.

## [0.6.26]

Text: CIRISConstitution `rc24` 1ca8bf0 (CC 4.5.13, CC 4.5.4, CC 3.1.3.1); tables still pinned at `v1.0-rc24-pre1`.

- A counted withdrawal of a duty seat ends it where its voices meet either count, the members' recall or the duty
  holders' own, and it states neither (CC 4.5.13). Each count is judged on its own line, and the withdrawal stands
  where one of them stands: under rule 4 a door's voices count only by standing on that door's line, and the row cuts
  on the line of the door that survives. `SeatRow::counted()` is no longer read for a duty unseat; `act_of` returns
  `Act::Recall` for every counted duty unseat (`Act::DutyWithdraw` is no longer produced for an unseat).
- The duty holders' withdrawal leaves out the holder concerned by its person: no key of that person is a voice, and
  that person is not in its base (CC 4.5.4). New `Persons::apart_keys`.
- Adapters: a duty unseat needs no `counted` member; present the row as is.

## [0.6.25]

Pins Constitution `v1.0-rc24-pre1` (unchanged). One fix (CIRISKernel#114; CC 2.4.1.1 "Who may revoke a key").

- **Fixed: the owner's revocation of an owned key ended nothing** (`seat::Seats::owner`, and through it `live_owner`, `live_binding`, `live_binding_at`, `owner_at_rows`, `one_owner`, `nodes_of`; `check_owner_lane.py`). CC 2.4.1.1: "Its owner revokes it under the owner-binding, and that ends the owner-binding's standing"; "The owner's revocation leaves the key live and unowned and its statements standing, and the key MAY take a new first binding by its own signature." A `key:revocation` of node key N, naming an owner-binding of N in `refs.head`, signed by that binding's owner key or by a key of the owner's person (read in the revocation's own past), ends that binding and no other. A later or concurrent first binding stands. Its `revoked_after` is not read; the key's liveness is untouched (`key_end` reads only the key's own revocation). Any other signer ends nothing (the door's `key_revocation_no_standing`, from the signer table at the next rc24 tag).
- **Added: `SeatRow::key_revocation()`** (default `None`): on a `key:revocation` row, the key it revokes (the same key `KeyEndRow::revocation` gives). **An adapter must present it**, or an owner's revocation ends nothing (fail closed). WIRE_MAP section 7.
- **Changed: `key_end::revocation_in_force`** answers only for a revocation signed by the key it revokes.
- Fifteen cases (`owner_revoke`, `owner_at_rows`, `key_life`); two model plants and two crate plants.

## [0.6.24]

Pins Constitution `v1.0-rc24-pre1` (unchanged from 0.6.23). One fix to the seat law (CIRISKernel#121; CC 3.1.3.2, the text after the refusal list on `rc24`).

- **Fixed: a reply its key withdrew was still read** (`seat::admission`, `proposal_state`, `widening_enabled`; `check_admission.py`). CC 3.1.3.2: "A widening is judged over its own causal past. A decline by K in that past gives `membership_declined`, and both replies in that past give `membership_reply_conflict`. ... K's withdrawal of one reply ends the difference." A reply is withdrawn where the rows read hold a `withdraws` of it signed by its own key (a stranger's withdrawal is none). Over a widening's own past:
  - both live replies: `membership_reply_conflict` (as before);
  - K's decline withdrawn in that past: the acceptance admits;
  - K's acceptance withdrawn, its decline standing: `membership_declined`;
  - K's acceptance withdrawn, no decline: `membership_acceptance_withdrawn` (new, terminal: nothing arrives in a widening's own past; **Added** `seat::Refusal::AcceptanceWithdrawn`).
  `proposal_state` reads the same live replies: a withdrawn decline beside an acceptance is `accepted`, a withdrawn acceptance beside a decline is `declined`, every reply withdrawn is `pending` ("A proposal whose every reply by K is withdrawn is again unanswered, and K MAY answer it again"). A join is final: a withdrawal outside the widening's past changes nothing it gave.
- Ten cases and one model plant (`reply_withdrawal_unread`); one crate plant ("a reply's withdrawal by its key is unread").

## [0.6.23]

Pins Constitution `v1.0-rc24-pre1` (tag object 0a65550, commit ac10449, family_model sha256 2490da3e, 195 families), moved from rc23-pre15. Tables only: regenerated by `tools/family_placement.py` from the new family model. No reading of the crate changed (CIRISKernel#122).

- **Added: `provenance:file_manifest:{target}`** (CC 3.1.2.1, 8.11.9): the file-tree manifest row a pipeline signs. Placement `commons`; blind `[body.note]` (its erasure route is unruled, so the cell fails closed); signer `any_registered` (the reader judges the pipeline's standing); subject may withdraw; erasure route undecided; descends on withdrawal: the row. The door's blind check (`present::k5::blind::admits`) now knows the family where it answered `family_unknown`.
- **Changed: `age_self_declared:band:{band}:{version}` places at `self_collective` only** (CC 3.4.11, "A declared age band stays with its person"), where it took any of the four default placements. A row of the family at a room, a family or the commons is refused at the door's placement check.
- `agent_files:build:{target}` is no new family: it is the kind `build` of `agent_files:{kind}:{platform_or_target}`, already in the tables, and its cells are unchanged. The pipeline's second signature on a build approval, `cohort_scope` `federation` on build, file-manifest and approval rows, a trace's `refs`, and an occurrence citing its build under `refs.also.cites` are payload and door checks the tables do not carry; the store enforces them (CIRISKernel#122).
- The carried proofs and models stay as checked at `v1.0-rc23-pre15` (PROVENANCE.md); the parent's later Lean files are not carried in this release.

## [0.6.22]

Pins Constitution `v1.0-rc23-pre15` (tag object f549027, commit ee06cae, family_model sha256 69f1dbf0, 194 families), moved from pre14: it carries CC 5.1 "A reader's start" (the text of this release's rule) and moves the registry hash; no family cell changed. The text read is `v1.0-rc23-pre16` (tag object 142dc56, commit c0e88fe), whose ten pinned files are byte for byte pre15's: it states two sentences of "A reader's start" as the crate reads them (an ask answered by a Commit that stands by the reading that uses no start; applying a Welcome's group waits on its named rows as a device duty, not a reading). Does NOT read the charter `suites` member. The roll's kernel, frozen with pre15 (Eric reopened the freeze for this fix alone).

- **Fixed: a member's Welcome moved its head onto a Commit nobody else reads** (M13', CC 5.1 "A reader's start", 2026-12-05; `mls::branch_standing_from`, `commit_head_from`, `commit_delta_from`; `check_commit.py` Part 8). Two rules. (i) In `commit_head_from`, a Commit that stands for the reader only because it is a start shadows none of the Commits it names; one that stands by the recursion shadows as before. (ii) A counting Welcome for a key of `me`, citing C, makes a start where (a), (b) or (c) holds. (a) Joiner, both: the reader has signed no held Commit of C's group (`mls.gen` and `call`, absent equals absent) and has signed no held row whose causal past (inclusive) holds a Commit of that group that cites a key_package row signed by a key of `me`. (b) Asked: C's past holds a row signed by `me` that is its acceptance (placed as a row, `CommitRow::is_acceptance`) or its `withdraws` of its own leaf vouch for the room (no liveness read), and (b1) no Commit that cites a KeyPackage of `me` has the ask in its past, among those that stand for the reader by the full reading or are in C's past, and (b3) no held row signed by `me`, standing or not, has the ask in its past. (c) Acknowledged: some held row signed by `me`, other than C, has C in its past. Otherwise it makes no start and the reader reads by the full reading. The starts are found once per call. Added: `CommitRow::is_acceptance` (default false) and `pub fn mls::welcome_starts(.., me)` (the start set, asserted in the replay); the fixture `mls_m13.json` carries `starts`, `seated` and `seat_by` per case. Cases M13.11 to M13.30 (A, B, B2, the stranded world, A3, 18b with and without the reader's Update, the re-admitted member, the joined-by-start member with and without its ack, the second device, W1 and W3, the successor gen, the founder). Changed answers: M13.6 is a fork again (Carol has signed nothing). Plants `start_shadows`, `member_starts`, `joiner_by_full_reading`, `joiner_founder_unread`, `joiner_ack_unread`, `ack_unread`, `asked_unread`, `asked_any_signer`, `asked_reused`, `asked_answer_by_full_only`, `asked_own_row_unread`, `asked_own_row_standing`, `asked_acceptance_unread`.

## [0.6.21]

Pins Constitution `v1.0-rc23-pre14` (tag object 4bfa7f0, commit 4007c95, family_model sha256 b436228e, 194 families), moved from pre13: it carries the text of M11″ (CC 5.1, "The end of a vouch"), M12 (the KeyPackage paragraph) and M13 (the Welcome paragraph), and adds `holon:stake` (tables regenerated). Does NOT read the charter `suites` member. This is the roll's kernel, frozen with pre14.

- **Fixed: a vouch's end collapsed a room's Commits** (M11''; `mls::members_for_commit`, `models/causal_kernel/mls.py`, `check_commit.py` Part 7). Since 0.6.12 the ends of a vouch, its withdrawal and its replacement by a later vouch of the same device, were read over the held set, so a held end ended the vouch for every Commit carrying that device's leaf, past ones included, and the Commits that name them stopped standing. Now the vouches are read from the rows held and an end binds a Commit only where it is in the Commit's causal past: a Commit with the end in its past stands only where its tree does not carry that leaf under that vouch; one without it is untouched. The withdrawal is placed at the room's scope, one per room, and a committer names it under `refs.also.cites`; no `trusted_through` on it. A term's lapse is read as before. `members_at` and `leaf_vouch_live` are unchanged. Cases M11.1 to M11.7, fixture `mls_m11.json`, test `the_end_of_a_vouch`; the case "a held vouch withdrawn" of `mls_commit.json` now answers true.
- **Fixed: a joiner could never read its group's Commits as standing** (M13). `mls::commit_stands_alone` (a Commit read against its own tree, no ancestry; the full reading is the Commits it names standing AND this, the checks written once); `welcome_counts` reads the cited Commit by it and needs the Commit to cite a KeyPackage signed by the Welcome's `sub`; `branch_standing_from`, `commit_head_from` and `commit_delta_from` take `me: &[Key]` (a set) and read standing for the reader, its starts derived from the counting Welcomes for its keys. No Welcome for `me`: the plain readings. Cases M13.1 to M13.10, fixture `mls_m13.json`, test `the_joiner_reads_from_its_welcome`; the Welcome cases M2.12 now cite the joiner's KeyPackage.
- **Added: a last-resort KeyPackage** (M12). `CommitRow::key_package_last_resort` (default false): an `mls:key_package` stating `last_resort` (literal true) is never spent; `key_package_spent_by` names none of the Commits that cite it. `mls::key_package_served` and `CommitRow::is_key_package`: a last-resort KeyPackage is served only while no other KeyPackage of its device is unspent. Cases M12.1 to M12.5.
- **Fixed: the neutral vectors' roster versions all state `mls`** (asked by Verify). 0.6.20's `tests/vectors/` gave `mls` (`{"gen": 0, "suite": 77}`) to only the roster versions built by one emitter (seats 14 of 19; voices, persons and keyview none). Every `group:roster` version in `seats.json`, `voices.json`, `persons.json` and `keyview.json` now carries it (36 of 36); `tools/kernel_vectors.py` reads one `MLS_V0`. No answer changed.
- **Changed (internal): one check that a Commit states its `mls`.** M13's name check re-read `commit_mls` and failed closed on none, shadowing the M2 check (its plant went uncaught); it now takes the Commit's `mls` from its caller. No answer changed.

## [0.6.20]

Pins Constitution `v1.0-rc23-pre13` (tag object be5a2d4, commit 835509a, family_model sha256 d57f63dd, 193 families), moved from pre12. It carries M10 and M10.5/M10.6′ ("A key that has ended", CC 4.4.3.30), the corrected `mls:welcome` signer cell (`RosterMember`, not_subject), and wider placements for `holon:claim`, `key:*`, `mls:*` and ownership, with new blind cells for the MLS families. Does NOT read the charter `suites` member.

- **Added: `also.voice` on the MLS families, and the vouch's link read in the vouch's past** (M10, Constitution session 2026-12-04). `mls:commit`, `mls:key_package`, `mls:welcome` and `mls:leaf_vouch` rows signed by a self-roster key that is not the roster's genesis key name in `refs.also.voice` the newest head of that self's key roster in which the signing key is seated (WIRE_MAP.md, ADOPTING.md). `mls::members_for_commit` reads each vouch's member-to-device link in the VOUCH's own causal past (through `seat::author_person_at`), where it read it in the Commit head's past, in which a device's self-roster add never is; evictions of the device and device revocations are still read in the Commit head's past. `members_at` and `leaf_vouch_live` are unchanged. Cases M10.1, M10.2 in `check_commit.py`; the old cases state each vouch's voice (`also.voice`) in its names and the device's revocation names the vouch in `trusted_through`, so no old answer changed. Plant `vouch_link_in_head_past`.
- **Added: `seat::author_person_at`, `seat::author_revoker_at`, `SeatRow::trusted_through`, `Reading::revoker`, `consent_state::revoker_party_of`** (M10.5 scoped, M10.6'). `author_person_at -> Option<Key>` is the party of an AUTHORED grant (and a vouch's member-to-device link): the voice the key speaks as over the rows in the row's past, row included (`Persons::voice`, as Persist reads it: a key of no roster, an agent's too, reads as itself), then none unless every end of the key the reader holds (a landed self-roster eviction, a revocation in either lane) neither has the row among its ancestors nor names it in `trusted_through`. No instant. Counts over persons keep `person_at` (head-wise rule 4), unchanged: M10.10. `Reading::person` documents that an implementor reads `author_person_at`. Cases M10.3 to M10.11b in `check_key_person.py` (fixture `key_person.json`, `author`), the consent outcomes M10.5 to M10.8 in `check_consent_state.py`; plants `end_in_past_only`, `trusted_through_ignored`, `counts_take_author_end`.
- **Added: an end names the ended key's newest rows held good** (M10.6): `trusted_through` on an eviction or a revocation (for consent, the newest row of each series; the `prev` chain puts the rest in the end's past, which `author_person_at` reads). A GRANT of the ended key that the end does not reach counts for no one.
- **Added: M10.6' (CC ruling): a revocation an end does not reach still blocks.** `seat::author_revoker_at` gives such a revocation the voice read in its own past, for one purpose: that person's later grant from a live key, with the revocation in its past, lifts it. It never grants and counts as the person for nothing else; nobody else lifts it. `Reading::revoker` (default: `person` at the row; an implementor reading `author_person_at` must override it) and `consent_state::revoker_party_of`. Cases M10.6', M10.6'c (fixture `key_person.json` `revoker`; the consent outcomes in `check_consent_state.py`); plant `softened_revocation_grants`.

## [0.6.19]

Pins Constitution `v1.0-rc23-pre12` (8bf8e0d, family_model sha256 cc147cd2, 193 families), unchanged from 0.6.18. Does NOT read the charter `suites` member. The MLS rulings M4, M5′ and M6 (2026-12-04) are read from the Constitution session, ahead of their text.

- **Added: a room's MLS group and suite change** (Constitution rulings M4, M5', M6; `models/causal_kernel/mls.py`, `check_commit.py` Part 6). `mls::Mls { gen, suite }`, `SUITE_CLASSICAL` (77), `SUITE_COMPOSITE` (0xF04D); `CommitRow::commit_mls`, `commit_call` (32 bytes) and `version_mls`, each default `None`. Always applied, no gate: a Commit stands only where its `mls` equals its head version's (none stated on either: it does not stand), its head version is well-formed (gen never lower than one in its past, the same gen the same suite, the classical suite not after the composite, suite one of the two), the Commits it names state the same gen and `call`, and a KeyPackage it cites that states `mls` states an equal `mls` and `call`; a successor group ends the Commits not in its causal past; two concurrent versions of a different gen or suite make a Commit of either `Wait` (never one picked). `key_package_spent_by` counts only Commits a KeyPackage's `mls` and `call` match. Cases M2 in `check_commit.py`, fixture `mls_m2.json`, test `the_group_and_suite_change`, fourteen plants.
- **Added: `mls::welcome_counts` and `mls::WelcomeRow`** (M4.5): a Welcome counts only where the Commit it cites stands (a wait propagates), its signer is the Commit's signer and its joiner is seated at the Commit's head (`seat::members_at_row`). Read at read time, not at admission.
- **Changed: a KeyPackage's suite** (Constitution ruling M9). An `mls:key_package` states `suite` (77 / 61517), required; the KeyPackage `mls`/`call` matching is removed. `CommitRow::key_package_suite` (default none). A Commit stands only where every cited KeyPackage states a suite equal to the Commit's `mls.suite` (one stating none: it does not stand); `key_package_spent_by` counts only such Commits. Cases M2.9, M2.9b, M2.9c, M2.9d; plant `key_package_suite_unread`.
- **Added: a composite Welcome needs the tree digest.** `CommitRow::commit_names_tree` (default false): an `mls:commit`'s `evidence_refs` holds exactly the tree-blob digest, at most one entry and only under 61517 (admission refuses anything else), so non-empty names the tree. `welcome_counts`: a Welcome citing a Commit of suite 61517 that names no tree does not count; under 77 nothing changes. Cases M2.12f, M2.12g; plant `welcome_tree_unread`.
- **Changed (docs): the group ids are `["CEG-mls-group/3", room, gen]` and `["CEG-mls-call-group/3", room, call, gen]`**; the `group` member of a Commit is gone; WIRE_MAP 6.5 states the `mls:commit`, KeyPackage and Welcome members and the `mls` member of a `group:roster` version row.
- **Fixed: `seat::owner_at_rows` read no owner on the wire** (Constitution, T1 clarification, 2026-12-04). It read each row's owner over that row's concluded causal past, but an owner-binding names no row on the wire (WIRE_MAP 4), so the owner's person registration was never in a trace's past and every trace read no owner (and `one_owner` gave `NoOwner`). Now which owner comes from the row's own past (the binding, its withdrawal, every key end), and ONLY the person-registration gate (a registration of the owner key as a person is HELD) is read from the whole concluded set beside each row's cut. The gate reads no end of anything, so it moves a reading only from no owner to the one owner the binding names, never to another owner and never back; readers holding different sets differ only as none and an answer. Crate: `Seats::with_gate`, a `gate` argument to `owner_qualifies_in`/`owner_is_person`/`binding_of` (all others pass `None`: `live_owner`, `live_binding`, `live_binding_at` and the duty seat are unchanged). The 0.6.18 fixture hid it: its binding `b1` named the registration `ru~W1`, which the wire never does. The O9 cases now state their rows with no presentation (the binding names no row) and add `reg_a` and `reg_end`; plants `gate_in_past_only`, `gate_reads_end_whole`.

## [0.6.18]

Pins Constitution `v1.0-rc23-pre12` (8bf8e0d, family_model sha256 cc147cd2, 193 families), unchanged from 0.6.17. Does NOT read the charter `suites` member.

- **Added: `seat::owner_at_rows`, `seat::one_owner`, `OwnerSplit`** (Constitution T1, 2026-12-04; CC 2.4.1.1 rule 5, CC 3.1.8.1). A trace counts for the owner its binding names, read in the trace's own causal past, never by instant; the traces a capacity row counts must all name one owner (`Two` refuses a count spanning an owner change). Reference: `seat.owner_at_rows`, `seat.one_owner`; cases O9 in `check_owner_lane.py`.

## [0.6.17]

Pins Constitution `v1.0-rc23-pre12` (8bf8e0d, family_model sha256 cc147cd2, 193 families), unchanged from 0.6.16. Does NOT read the charter `suites` member.

- **Changed (internal): `joint` and `consent_read_why` read one combination (`classify`)**; `joint`'s answers are unchanged.
- **Documented: a `consent:state:*` row's `refs`** (WIRE_MAP.md section 3, the Constitution's ruling C2): `head`, `also.voice` (widened to a self's roster key), `prev`, `also.cites`.
- **Added: `consent_state::NotGranted` and `consent_read_why`** (asked by Persist, whose scorer reports Granted, Revoked, Expired or Unspecified and must not re-derive the fold). `consent_read_why` takes `consent_read`'s arguments and answers `Result<Vec<usize>, NotGranted>`: `Ok(rows)` is exactly what `consent_read` returns; `Err` says why not. `NotGranted::Ended` (any fold ended), `Revoked(rows)` (some party's fold is Revoked; the rows are the union of those folds' basis rows, their frontier revocations, ascending, unresolved parties' included), `Expired(rows)` (no party blocks and a Granted person fold has covering basis rows, but every covering row is expired; the rows are those), `NotCovered` (no block, a person fold is Granted, no basis row covers `want`), `None` (no block, no Granted person fold). Precedence: Ended, Revoked, Ok (an unexpired covering row), Expired, NotCovered, None. `consent_read` is now `consent_read_why(..).ok()`: one body, the folds computed once, the expired rows classified before they are dropped. `joint` is unchanged. Model `consent_state.consent_read_why`, `check_consent_state.py` (read cases with a `why`; plants `why_expired_as_none`, `why_revoked_rows_wrong`), fixture `consent_state.json` (`read` gains `why` and `target_end`).
- **Documented: a withdrawn revocation (Constitution C1.9)**. A revoke later withdrawn still sets its party's boundary, at the later of its own instant and the withdrawal's; only that party's own later grant undoes it, a withdrawal never does. No logic change: the caller MUST NOT drop a withdrawn revoke. It presents the revoke unchanged (`Word::Revoked` at its own instant) and the `withdraws` / `recants` row that targets it ALSO as `Word::Revoked`, at the withdrawal's own instant, naming the revoke. A grant must name the withdrawal to follow it; one naming only the revocation stays out. Module doc; cases `C1.9 (p)` to `(s)`; plant `withdrawn_revoke_dropped`.
- **Changed (tests): the seat chain test's wall-clock bound is now 60 s** (a loaded box ran it at 23 to 48 s; any blow-up still fails).

## [0.6.16]

Pins Constitution `v1.0-rc23-pre12` (8bf8e0d, family_model sha256 cc147cd2, 193 families), unchanged from 0.6.15. Does NOT read the charter `suites` member.

- **Added: `consent_state::Party`, `party_of`, `consent_read`** (Constitution C1.8, ruling of 2026-12-04). A consent row's party is the person its signer speaks for AT THAT ROW (`Reading::person(signer, row, true)`), never the signer key and never the person read at the head: an owner's revoke by roster key A keeps its party after A is evicted, so a grant by key B of the same self naming it is Granted. `Party::Person(p)` where the signer resolves, else `Party::Unresolved(signer)`. A grant whose signer resolves to no person counts for no one; a revoke whose signer resolves to no person BLOCKS, until that same key grants again naming it (a per-key fold) or the revoke is withdrawn, and even then that key's grant grants nothing and is no evidence. `consent_read(c, rows, principals, rd, word, at, scope, target_end, expired, want)` folds each `Person(p)` for `p` in `principals` (the person ids of the consenting parties; a person not in `principals` is no party and is never read) and each unresolved key with a revoking row, drops expired basis rows, and combines with `joint`; `None` is not granted, `Some(rows)` the evidence. Persist writes no mapping. Model `consent_state.party_of` / `consent_read`, `check_consent_state.py` (cases C1.8 (j) to (o); plants `party_head_read`, `party_signer_key`, `unresolved_grant_counts`, `unresolved_revoke_ignored`, `outsider_party`), fixture `consent_state.json` (`read`).

## [0.6.15]

Pins Constitution `v1.0-rc23-pre12` (8bf8e0d, family_model sha256 cc147cd2, 193 families), unchanged from 0.6.14. Does NOT read the charter `suites` member.

- **Added: `consent_state::joint` and `consent_state::scope_covers`** (Constitution C1.1 and C1.3, ruling of 2026-12-04: the consent read for a `capacity:*` row). `joint(folds, want)` takes each party's `stance_fold_with_basis` result and answers `None` (not granted) where any party is `Revoked` or `Ended` (any standing revoke wins; fail closed), or where no `Granted` party has a basis row whose scope covers `want`; else `Some(rows)`, the ascending deduplicated row indices of every covering basis row (the `evidence_refs`). A `None` party neither grants nor blocks; expiry and the selection of the owner's rows (`for_key_id == K`) are the caller's. `scope_covers(have, want)` is segment narrowing (`analyze` covers `analyze:capacity`, not the reverse), delegating to `seat::covers`. Model `consent_state.joint` / `scope_covers`, `check_consent_state.py` (cases C1 (a) to (i); plants `joint_revoke_ignored`, `joint_any_scope`, `scope_prefix_bare`, `scope_colon_rule`), fixture `consent_state.json` (`joint`, `scopes`).
- **Deprecated: `consent::covers`**, renamed `consent::covers_class` (the replication-class vocabulary, a trailing colon is a namespace prefix). A consent `scope` uses `consent_state::scope_covers`; one covers rule per vocabulary.

## [0.6.14]

Pins Constitution `v1.0-rc23-pre12` (8bf8e0d, family_model sha256 cc147cd2, 193 families), unchanged from 0.6.13. Does NOT read the charter `suites` member.

- **Added: `consent_state::stance_fold_with_basis` and `Basis { row, scope }`** (CC 3.4.5 `evidence_refs`). The same stance as `stance_fold`, plus the rows it rests on, ascending by row index: `target_end` (the caller's admitted end rows of the target) non-empty gives `Ended` with one `Basis` per end row, empty scope; `Granted` gives one `Basis` per FRONTIER counting grant (exactly what `frontier(&counting)` returns), each with its own `scope` (their union is the `Granted` set); `Revoked` gives one `Basis` per revocation of the party on the frontier of the party's revocations (no other revocation of the party has it in its past), empty scope; `None` gives none. It names no row that decides between grants (CC 2.7.7 rules 2 and 3 are still not this fold); a caller filtering by scope keeps the rows whose scope covers its scope. `stance_fold` is unchanged (one shared fold body). Model `consent_state.stance_fold_with_basis`, `check_consent_state.py` (a basis for every case; plants `basis_all_grants`, `basis_union_scope`, `basis_all_revocations`), fixture `consent_state.json` (`basis`, `target_end`).

## [0.6.13]

Pins Constitution `v1.0-rc23-pre12` (8bf8e0d, family_model sha256 cc147cd2, 193 families), unchanged from 0.6.12. Does NOT read the charter `suites` member.

Trust-root bundle count, the Constitution's ruling (CC 2.6.1.11, CC 4.5.13: "one voice never decides who is in a room, whatever the size").

- **Changed (breaking): `root::Revocation` has a new field `by: K`, the key that signed the revocation row.** A key counts as revoked for the count ONLY through its own row (`by == key`): a revocation of K that another key signed takes K out of no base and its bound voids nothing, as in the key lane (`key_end`). Callers building a `Revocation` (persist) must pass the signer; `Revocation::own(key, bound)` builds a self-signed one. Model `revoke(key, bound, by=None)` (default: `key`); fixture `root.json` revokes carry `by` (the crate test adapter defaults it to `key`).
- **Changed: a floor of `min(2, seats)` voices on every root strict majority.** A later bundle needs, for each predecessor it names (a join: each one), at least `min(2, seats)` voices in that predecessor's base beside the strict majority, `seats` the distinct holders the predecessor LISTS (live or not). A lineage worn down to one live holder concludes no later bundle; a predecessor listing one holder passes on that voice. No carve-out for honest revocation. The first bundle is not subject to it. The same floor applies to `Root::majority`: a grant's count (`grant_row`), a canonical re-bind's (`rebind_counts`), and a grant's standing at a reader (`grant_in_force`), `seats` being the fold's holders before `live()`. Not touched: a halt (one holder by name), a holder's own recovery, and a bounded settler's count over its reduced base (per the Constitution's ruling, the floor applies wherever a count confers: a later bundle, a grant, a rebind; a settle confers nothing and is counted over the holders with a say, with no floor; the contested siblings it chooses between must themselves have concluded, floor included). Model `root.py` (`meets`, `majority`), `check_root.py` (cases `R2`/`R3`/`R5`; plants `foreign_revocation`, `one_voice_concludes`, `one_voice_grants`).

## [0.6.12]

Pins Constitution `v1.0-rc23-pre12` (8bf8e0d, family_model sha256 cc147cd2, 193 families), unchanged from 0.6.11. Does NOT read the charter `suites` member.

- **Changed (breaking in effect): a Commit's vouches are those the caller holds, not those in its causal past** (CC 5.1: "A Commit does not name vouches ... The vouch is the leaf's door, checked by whoever reads the tree"; "A row that vouches for several rooms is placed at `self`, and each room sees only its presentation", so a room's node would wait for ever on a cited vouch). New `mls::members_for_commit`: `members_at` of the Commit row, except the vouches, their withdrawals and their supersession are read over every held row; a vouch counts where it is live for the room at the Commit's own `asserted_at` and its member is seated at the head; seats, removals and revocations stay read in the head's past; a node key is never a leaf. `branch_standing`, `commit_head`, `key_package_spent_by` and `commit_delta` read it. `members_at` and `delta` are unchanged (the Add row still names its vouch). A Commit stating no tree does not stand and spends no KeyPackage (unchanged; CC 3 and 4). Model `mls.members_for_commit`, `check_commit.py` (cases; mutations `vouch_in_past_only`, `withdrawn_vouch_counts`, `other_room_vouch`), fixture `mls_commit.json`, crate plants.
- **Added: an addressed row is a row that states `self` and names one recipient** (CC 5.1, CC 6.1.9: "There is no `addressed` value of `cohort_scope`, so an addressed row is, on the wire, a row that states `self` and names one recipient"). New `AudienceRow::recipient() -> Option<&Key>` (default none): `for_key_id`, else `sub`. Where the family's cell allows `addressed` and not `self` (`mls:welcome`, `census:member:share`, `census:share:{class}`), `place` answers `Placement::Addressed` with the signer's self and the recipient alone; no recipient stays `PlacementNotAllowed`; a family allowing `self` keeps `SelfCollective`; a family allowing neither refuses. The `addressed` scope word is still read. Model `audience.py` (row field `recipient`), `check_audience.py` (mutations `addressed_self_refused`, `recipient_unread`, `any_family_addressed`), fixture `audience.json`, crate plants.
- **Changed (breaking): the seat lane reads a root grant's acceptance through the standing reading** (CC 3.1.2.1; CC 2.6.1.9: "On a reply to a root's grant (trust:confers), the author is the owner of the key the grant names and the sub is the grantee"). A `Conf::Root` offer is the owner's acceptance: `signer()` the owner of the key the grant names, `to()` the grantee (a node or an agent key), `cites()` the one owner-binding of the grantee's key it is made under. A root seat stands only on an acceptance `standing::owner_of` accepts (`seat::root_reading`, new and public: `Ok(())` or the registered outcome's name); the grantee holds the seat, its onward hops signed by the grantee. The owner's acceptance is the consent: the grantee does not accept the seat itself. Model `check_delegation.py` (`ROOT_CASES`, the grantee a node `nA` owned by `uA`), `seat.root_seat_reason`; fixture `root_chains.json`; mutations `grantee_signs_root` and `no_owner_read`; crate plants.
- **Added: two registered outcomes, `concludes_nothing`:** `standing::Nobody::AcceptanceByGrantee` (`acceptance_by_grantee`, the acceptance is signed by the grantee's own key; named FIRST, before `acceptance_other_binding`) and, from `RootView::seat_grant` through `RootReading`'s `identity` (`Identity { user: true, node: false }`), `grantee_has_no_owner` (the grant names a key no owner-binding can bind, a person's: "A pipeline with no owner has no acceptance, and its grant confers nothing"). A `RootReading` whose `identity` reports a user-only key for a grantee seats nobody. Model `check_conferral_two.py` (`owner_of_acceptance`, the one reading, case `n7_acceptance_by_grantee`), fixture `conferral_two.json`.
- **Changed (breaking): `audience::Refusal::PlacementUnstated` is `Refusal::PayloadInvalid(&'static str)`** (CC 2.6.1.11: a row stating no placement is refused `edition2_payload_invalid` with detail `cohort_scope`): `as_str()` is `edition2_payload_invalid`, `Refusal::detail()` the detail, `audience::DETAIL_COHORT_SCOPE`. `placement_unstated` was no registered token. Model `audience.py` (`PAYLOAD_DETAIL`), `check_root_placement.py`, fixture `root_placement.json` (`wired` answers carry `detail`).
- **Deprecated: `audience::place_occurrence`, `place_occurrence_in`, `OccurrenceOwner`, `OccurrencePlaced`** (CC ruling 2026-12-02): an identity occurrence's audience is the `cohort_scope` it states, like every row, and `place` reads it so; CC 5.4.6's bindings sentence is the producer's duty. `owner_self` is kept (`receives` and its callers still compose it).
- **Vectors (`seats`):** `seat.root.r8_grant_seats_grantee`, `r9_hop_not_accepted`, `r10_depth_cap` re-cut over a grant naming a node key `nA`, its owner-binding at `federation` and the owner's acceptance citing it, hops signed by `nA`; two cases beside r8: the acceptance authored by `nA`'s own key, and a grant naming a bare person key; neither seats.
- **Added: `SeatKind::Answer` and the self roster's quorum path from vote answers** (CC 3.3.6.4, the Constitution's ruling of 2026-12-02). An addition is the proposer's `identity:occurrence` at `self` (one live roster key authors it, the new key cosigns it; no other roster key signs that row), an eviction the proposer's `identity:occurrence_revocation`; every other roster key votes by an `objection:assent:v1` or `objection:raised:v1` row naming the proposal in `refs.answers`. An answer row presents `seat_kind()` = `Answer`, `signer()` the voting key, `answers()` the proposal (also in `names()`), `says()` `"assent"` or `"raised"`, `obj()` `Obj::Key` of the identity key (`cohort_key_id`); one whose object is not the proposal's roster is not read. A strict majority of the roster at the head the proposal names approving, the proposer counted, lands it at once; a strict majority of the others raising refuses it at once; no clock, no concluder, no landing row. A key counts once however it speaks, and a key that answered both ways says nothing. An occurrence of a key already seated at the head it names is no roster change (no count, no window, it seats nothing new). The lone path is unchanged.
  - `seat::voices` and `seat::voices_with` add the keys of the held `Answer` rows that answer a counted self-roster change and say `assent` (through the key view); new `seat::answer_keys` gives (assenting, raising). Read over the past a count is given: at a row `at`, the answers in `at`'s past; at the current reading, every answer held.
  - **As shipped: the reading is in the crate** (`seat::quorum_standing(c, law, spec, at, q) -> Quorum`, `Quorum::{Landed, Refused, Open, NoChange}`; the model's `seat.quorum_standing`). A counted self-roster change concludes as a PROPOSAL (`seat_rule` returns true for it once its head and admission read) and seats, cuts and counts as a head only where this says `Landed` at the reading: `at: None` reads every concluded row of `c`, `Some(a)` the rows in `a`'s past. Gated: `Seats` (every concluded change not landed over its set is `stale`, with the rows built on it), the head rules (`newer_head_in_past_g`: a change is a head only where it landed over the row's own past), `members_at` (it reads the answers of the changes in the heads' past), `person_at` and `rosters_by_key` (through `Seats`, and `evicted_from`: a concurrent eviction that has not landed cuts nobody). `seat::stands(c, law, spec, i)` is the concluded-set reading ("concluded, and landed where it is a self-roster change"). The answer is kept per (proposal, the rows read, the reading state) in the pass's `MembersAt`, no global. Answers change only where the model's did: a self-roster change that is NOT met no longer fails to conclude; it concludes as a proposal and stands nowhere.
  - **The causal bound on answers** (CC 3.3.6.4, "An answer that names the landing came after it and changes nothing"): an answer is disregarded where its own past already holds the proposal and answers that meet the enact count (or the cancel count) without it. A key that assents and then raises before the count is met says nothing; a raise whose past already holds the met count is ignored (it does not unseat the device: removal is by eviction); two answers of one key with neither in the other's past say nothing, always. Model plants `late_raise_withdraws`, `late_assent_withdraws`.
  - **Known gaps, in the model and the crate alike**: the tips fold of a forked roster (`Seats::tips_fold`) reads the count of an addition over its own past without the answers that landed it, and a re-count of a landed eviction by `contested_out` likewise; a raise is read without the key view (the assents are read through it). Concurrent adds at one head by distinct proposers seat neither (CC 2.7.8, the self-fork), as an unordered pair does in the cosigned form.
  - **Changed (breaking, trait): `says()` moves from `window::WindowRow` to `seat::SeatRow`** (one method for the seat and the window). Every row type that implemented `WindowRow::says` implements `SeatRow::says` instead; the window lane's behaviour is identical.
  - Vectors: the persons set's seven cases that had a roster key's further statement on an `identity:occurrence` (`persons.device_evicted`, `persons.others_keep_person`, `persons.keys_two_devices_one_evicted`, `persons.keys_device_revoked`, `persons.keys_device_revoked_all`, `persons.keys_genesis_revoked`, `persons.keys_agent_key`) are re-cut: the occurrence carries the author's and the new key's statements only, each other approving key an `objection:assent:v1` row, and a row that names a landed change holds the answers that landed it. The same questions keep their answers. Plants: ten in `tools/kernel_crate_plants.sh` (the assent is no voice, another roster's answer counts, another proposal's answer counts, a key answering both ways keeps its assent, raised unread; the Seats gate off, an unlanded change a head, no causal bound, the heads' answers unread, an unlanded concurrent eviction cuts).

## [0.6.11]

Pins Constitution `v1.0-rc23-pre12` (8bf8e0d, family_model sha256 cc147cd2, 193 families). Does NOT read the charter `suites` member.

- **Changed:** the generated tables at pre12: the blind column adds the content rows' `sealed`, chat `text` and `emoji`, `file:v1`'s `name`; the `mls:*` and `view_consent:{class}` families; a family of kind `Facts` confers nothing (`consent:scope:{kind}` is no permission; the 0.6.10 by-hand exclusion is gone). `view_consent:{class}` follows its item (`refs.also.cites`, one cited row that is no permission).
- **Added: `head::drops`, `head::may_drop`, `head::Retain`** (K29, CC 2.7.10: "It MAY then drop the bytes of rows beneath a checkpoint, as this section allows"): for a row, `Keep` or `Stub`, beneath the node's own signed checkpoint only (another node's licenses nothing; a row above or concurrent is kept); beneath it `purge`'s reading (an act not final at the node's own head is kept whole with its receipts and cuts; the kept set is read; a stub keeps the digest, the named digests, the rule fields and the conclusion). Model `purge.may_drop`, `check_retain.py`, fixture `retain.json`, `tests/retain.rs`; five plants.
- **Added: the MLS Commit readings** (`mls`, CC 5.1; read from the Constitution's checked TLA+ model `formal/mls_commit`, `MlsCommit.tla` and RULE.md, as shipped there; no sentence of the Parts states the rule yet): `CommitRow` (beside `LeafVouchRow`; every default fails closed), `commit_head` (`CommitHead::{Empty, One, Fork, Waits}`: two Commits on one predecessor both stand as branches until a later Commit names both in `prev` and `further_prev`; no instant, arrival order or digest picks), `branch_standing` (a Commit stands where every row it cites is held, every Commit it names stands, and its tree holds no leaf that is not a leaf at its roster head, `members_at` of the Commit row: it realises every removal concluded in its head's past; a call key is derived only from a standing branch), `commit_delta` (`delta` from the Commit it extends), `key_package_spent_by` / `key_package_spent` (a KeyPackage is spent by each standing Commit citing it in `refs.also.cites`; consume-once). A Commit with an unheld name (head, prev, further_prev, a cite) does not stand and is no candidate (RULE.md: "simply does not stand until that arrives"): `commit_head` returns `Waits(least missing id)` only where none stands and one waits, `Empty` where none stands and none waits, and a waiting Commit spends no KeyPackage (`key_package_spent_by` returns a set, `key_package_spent` a bool); `branch_standing` and `commit_delta` keep `Wait` for the one Commit's own names. Reference `models/causal_kernel/mls.py`, `check_commit.py` (fixture `mls_commit.json`, `tests/mls_commit.rs`).
- **Added: `location`** (CC 3.3.3 `location_proof:v1`, CC 3.2, CC 0.8.2; persist K37 to K40), inputs only (no clock, no hash, no crypto):
  - `location::h3::{resolution, parent, contains}` (K38): H3 cell containment as bit arithmetic on the 64-bit index. An index that is no cell (wrong mode, a reserved bit set, a base cell past 121, a used digit of 7, an unused digit that is not 7) is refused (`None`); `contains(constraint, cell)` is `Some(constraint res <= cell res && parent(cell, constraint res) == constraint)`. The pentagon rule is not read.
  - `location::in_force` (K37): a proof is in force at the caller's `at` iff it states a `valid_until` with `at < valid_until` (half-open; none is not in force), `at` is not before its own asserted instant, and no `withdraws::admits` of it is concluded (rule 1 only; the proof names no subject). `Err(Wait(id))` where the proof is not held. `LocationRow` carries every default closed.
  - `location::admits_member` (K39): a `group:roster` version of a geographic community concludes as to its new members only if each one's proof is cited, every cited proof naming it is in force at the version's own `asserted_at` and contained in the community's constraint cell; uncited or uncontained is `Ok(false)`, a cited proof not held `Err(Wait(least id))`. **As shipped: a pure check the caller applies, not an arm of the seat lane** (the seat lane reads no community constraint cell). Only withdrawals in the version's causal past are read.
  - `location::rooms_containing` (K40): the ids of the geographic community records whose constraint cell contains a cell (`GeographicRoom::geographic_cell`, default none).
- **Added: `moderation`** (CC 4.5.13, CC 4.5.5; Server #911 and #914; read from the Constitution's `v1.0-rc23-pre12` text, where the family `view_consent:{class}` is new), inputs only:
  - `moderation::report_state` (`ReportState::{Open, Keep, Gated, Removed, TakenDown}`): a report raised in the room opens a 48 h window; a moderator's approve-to-keep or the members' vote-to-keep keeps; a vote against, or a moderator's withhold, gates (consent-gated, never deleted, no tombstone, no later reversal); the window closed with none of these is `Removed` ("report undefended"); a takedown under a legal basis is `TakenDown` with no window; a report filed privately opens no window; a restoration by the members' lift is `Gated`, never plain view. `Vote::read` reads the vote from two window outcomes.
  - `moderation::held_for` (`Viewer::{Shown, Held, ShownByChoice}`, `ModerationRow`, `consented`): a gated item is held unless the viewer's own live `view_consent` naming the item is held (signer and `sub` the viewer, the flag, the item cited, placed with it, not withdrawn by its signer); another's consent never counts; a removed or taken-down item is held.
  - `moderation::lift_standing` (`LiftStanding::{Stands { open }, Lifted}`) and `moderation::objections_missing` (`Missing { needed, unheard }`, `voices_needed`): the members' lift over `seat::group_count` (`Policy::Lift`), with the author apart, the freshness window `W` and the window's close read from the caller's instants. Reference `models/causal_kernel/moderation.py`, `check_moderation.py` (fixture `moderation.json`, `tests/moderation.rs`).
- **Fixed: a seat question's cost grows with unrelated rooms** (performance; answers unchanged): a Seats build re-counts each counted change it holds that has concurrent growth (`recount_on_growth`), and the re-count of a counted change (unlike a lone one) was not kept, so every build re-ran the whole count of each, each count building Seats over its own past again: the cost grew with the counted changes in the past, of any room, and exponentially with their nesting. The re-count's answer is now kept per (conferral, the grown rows) in the memo the lone gate already used, shared by every build of one `conclude` pass; and a row of another room is rejected before its named changes are read. Test: `tests/seat_scaling.rs`.
- **Fixed: one body's concurrent counted changes by the same deciding voices at the same head are one batch** (CC ruling 2026-12-01, CC 2.7.7 and 2.7.8): a person's concurrent device adds no longer alternate (even: none, odd: all) or cost exponentially. They are not growth against each other, each is read at the head it names. A different voice set at one head, a row at an older head behind its signers' own later change, and a lone conferral beside counted growth are re-counted as before. Test: `tests/seat_scaling.rs` (`concurrent_adds_to_one_self_roster`, now asserting).
- **Added: a row's absent placement** (`audience`, CC 2.6.1.11; read from the Constitution's checked model `formal/root_placement`, `RootPlacement.tla` and RULE.md, and the sentences of the Parts as pre12 has them): `AudienceRow::stated_scope() -> Option<&str>` (default `Some(self.scope())`) and `AudienceRow::genesis() -> Genesis` (default `Absent`); `Genesis::{Valid, Held, Absent}`; `audience::placement_of(row, genesis) -> Reading::{At(scope), Wait(Needs::GenesisBundle), Invalid}`: an accord invocation or lifecycle row at `federation` FIRST (never waits, never refused for its placement); a stated scope as stated (a placement value is no door refusal); a key record or seat binding stating none at `federation` under a Valid bundle that names it, else waiting (a bundle merely held places nothing); any other family stating none Invalid. `place` reads a row whose `stated_scope` is `None` through it: new `Placed::WaitBundle` and `Refusal::PlacementUnstated` (`placement_unstated`); `copy::route` parks a `WaitBundle` row on its own id. A store that presents neither method keeps every answer. Model `check_root_placement.py` (the model's invariants over every held set of its universes, 13 planted breaks), fixture `root_placement.json`, crate plants.
- **Vectors:** each key entry states `scope` (`federation`; `community` with `community_id` for a room key) for the record the minter supplies, absent for keys a first genesis bundle names. Every row of the vector sets states `cohort_scope` with its paired group id, except accord rows and the rows a genesis bundle names (CC 2.1, CC 2.6.1.11), and the generator asserts it: a group roster at its group (a family's at `family`, every other group's at `community`, the group's own id), a key record at `federation` (a room key's record at `community` in its room), a key revocation as its key's record, an `act:ack` at the scope of the act it names, an `identity:occurrence` and its revocation where the rows its key signs verify (`community` in a room, `federation`, or `self` among the person's own devices), an owner binding at `self` (at `federation` where the story needs it), a `key_grant:epoch` at `community` in its room, a `withdraws` as its target. New in the keyview set: an ack placed elsewhere is kept and is no receipt of its act.

## [0.6.10]

Pins Constitution `v1.0-rc23-pre11` (c43bf0a, family_model sha256 73ee34a1). Does NOT read the charter `suites` member.

- **Added: `mls`** (CC 5.1, CC 5.4.4): `LeafVouchRow`, `leaf_vouch_live` (every live vouch of a device; concurrent ones all returned), `members_at` (the vouched device keys of members seated at a roster head, never a node key), `delta` (leaves added and removed between two heads). Group ids are the caller's (the crate has no hash).
- **Changed (breaking): `consent_state::stance_fold` is the per-party boundary fold** (CC 3.3.1; the 0.6.9 fold was wrong): a party's grant counts only where every admitted revocation of that party is in its causal past and it is stated after the latest; another party's grant restores nothing. `consent:scope:{kind}` rows are admitted and read by nothing, and are no permission a duty follows (excluded by hand until the model's cell is fixed).
- **Changed (breaking): `config::config_value`** takes `head` and `binding`: an owner's config row about its node names the owner-binding in `refs.head`, else `act_names_no_head`.
- **Changed (breaking): `key_end::KeyEndRow::revocation()`'s bound is `Option<T>`**: `None` is revoke-all (CC 2.4.1.1: "Absent member = revoke-all"); several revocations take the least bound. `key_end::Reach`.
- **Added: `erasure`**: generated `ERASURE_ROUTE` and `DESCENDS_ON_WITHDRAWAL` (the `erasure_route` and `descends_on_withdrawal` columns; a gap is undecided), `may_erase`: an admitted withdrawal is read from the descent cell and never from the route (`bytes_and_words` drops the bytes-plane objects, `row` the whole row, `nothing` nothing; a gap refuses; the signer's own copy is exempt by `keeps_copy`; applies to a route-`none` family too); a duty holder's takedown notice reaches the bytes plane only; a steward purge counted at a strict majority of the bundle-in-force holders reaches any plane; the route gates a notice and a purge. Legal hold (an erasure that would reach a held record waits; `hard_case:legal_hold_violation_attempt`) and a record another section keeps (CC 2.7.10: refused) are the caller's inputs. `purge_counted`.
- **Added: `withdraws::KEPT`, `kept`, `keeps_copy`**: the kept list generated from `subject_may_withdraw` (binds rules 2 to 4; a gap is kept); a signer's or named party's own `self` copy keeps its disclosures, served to no one.
- **Added: `blob::FileRow::names_digest`** (default `digest() == d`): a statement whose `redacted_claim_keys` holds the digest names a disclosure for the blob gates.
- **Added: `AudienceRow::owned_key`**: an in-room owner binding's owned key is within its audience.
- **Docs:** `SeatRow::room()` on a content row a notice names.
- **Vectors:** every membership reply in `seats.json` carries `cohort_scope`, placed as the row it answers (CC 2.1; a reply to a root grant at `federation`), as Verify's pre11 door checks.

## [0.6.9]

Pins Constitution `v1.0-rc23-pre10` (dccf056). Does NOT read the charter `suites` member. Carries 0.6.8 (not tagged on its own).

- **Changed: a follows-`Same` row takes its followed row's placement and audience** (persist K16/K17). Its placement must equal the followed row's (`follows_mismatch`) and its own audience lie within it, by persons (`follows_wider`); its answer is then the followed row's (placement, audience), and in `audiences` it tracks the followed row's carriage inside the one fixed point. A `custody:ack` receipt now reaches a named key, a removed author and a carried key exactly as its file row does. **Added: `audience::place_following`**, the per-row form: a `follows` row is placed only by `follow` over its followed row's answer, never by `place` alone.
- **Changed: an owner's `consent:replication` grant naming no `for_key` moves nothing** (CC 3.3.7 as ruled, Q12): an owner's grant is for one node; a node's own grant carries none and moves its own rows.
- **Changed: `consent::Kind::Announcement` is the node's owner-binding at `cohort_scope: federation`** (CC 5.4.6 as ruled), the owner's row, live while not withdrawn; a withdrawal of it concludes. **Added: `ConsentRow::announces`, `ConsentRow::cites`, `consent::Federation::{Placed, Unplaced, Waits}`, `consent::federation_of`, `consent::waits`**: a federation grant cites each of its two nodes' announcements; one not held waits; one missing, ended or not at federation leaves the grant unplaced at federation (CC 3.3.7). `consent::placed` takes `at`.
- **Removed: `consent::Reading::delegator`** (CC 3.4.7.3: the steward is the granter of the one live owner-binding, the owner, already a principal; an unmarked `delegates_to` confers a job, not custody). The remaining person arm is the node key's own person, its own voice, never custody.
- **Added: `config::config_value`** (`ConfigValue::{Value, Contested, None}`; tokens `value`, `contested`, `none`): a config key is a slot (CC 2.7.7 as ruled): claims via `claims_withdrawn`, rules 2 and 3 via `derived::slot`, rule 5 by the caller's `can_remove` (the owner, who can end the node's binding, settles a contest it undoes; no rank by signer). **Added: `derived::slot_spoken`**; `slot` reads it, answers unchanged.
- **Changed: `derived::claims_withdrawn`**: an admitted withdrawal of another signer's claim ends that claim only and is no claim of its own signer's.
- **Added: `consent_state::stance_fold`** (`Stance::{Granted(scopes), Revoked, None, Ended}`): `consent:state:*` by causal past (CC 3.3.1); a concurrent grant and revoke leaves neither (no consent); a later row naming both decides; the subject's withdrawal of the target ends it.
- **Added: `signers::may_sign`, `signers::reads`, generated `signers::SIGNER_RULE`** (`signers_table.rs`, from the family model at the pin; persist K9). A cell outside the model's word set is `Undecided`.
- **Tests:** a dozen crate plants that sat after the plant script's summary line now run.

### Carried from 0.6.8

- **Added: `seat::proposal_state(&concluded, &law, &spec, &proposal, now) -> ProposalState<R::Id>`**: where an invitation stands (CC 3.1.3.2 Admission). `Waits(id)` (the proposal is not held), `NotAProposal`, `Withdrawn` (its emitter's concluded withdrawal naming it), `Contested` (the invitee holds both an acceptance and a decline), `Declined` (terminal), `Joined(id)` (a concluded widening seats the invitee through it; the least id, a listing choice; a contested pair seats no one), `Accepted(id)`, `Expired` (`now >= expires`, or no end stated; `now` is the caller's instant, no clock here), `Pending`; tokens `waits`, `not_a_proposal`, `withdrawn`, `contested`, `declined`, `joined`, `accepted`, `expired`, `pending`. Precedence in that order: a terminal reply is read before time, a join is final, an acceptance is read before time. Server's pending, accepted, joined, declined, expired and withdrawn map one to one. It reads the replies, the withdrawal and the vouch through the helpers `admission` uses now (`reply_held`, `proposal_withdrawn`, `proposal_vouched`), one reading each. Model `proposal_state` in `seat.py`, cases and mutations (`expiry_beats_accept`, `decline_not_terminal`, `joined_unread`, `withdraw_unread`) in `check_admission.py`, fixture `admission.json` (`states`), `tests/admission.rs`, crate plants.
- **Added: `derived::claims_withdrawn`**: a config claim ended by its subject. The family model's `withdraws_by` for `config:{scope}` is `{attester, subject}`; `derived::claims` ignored a withdrawal by a key other than the claim's signer. A withdrawal of another signer that names the claim now joins its group where `withdraws::admits` admits it (rule 2: the subject, by person, no affiliation); `is_withdrawal` keeps `recants` the signer's own. `claims` is unchanged (it shares the one head reading). Model `claims.py`, `check_claims.py` (mutations `subject_unread`, `any_signer`, `recant_foreign`, `names_unread`), fixture `claims_withdrawn.json`, `tests/claims.rs`, crate plants.
- **Added: `content::revision_head(&rows, &chain, &parties) -> RevisionHead<I>`** (`Head(id)`, `Contested(set)`, `Waits(id)`; tokens `head`, `contested`, `waits`): the head of a file's revision chain over `ContentRow::prev`. Two concurrent successors are contested, both or neither; a row naming both in `prev` heals it; a `prev` not held waits on the least such id. **Who may extend a chain is a person, not a signing key** (K11): a successor counts only where its signer is a key of its predecessor's author (`Parties::same_author`); another person's successor is no revision of that chain, ignored for its head. Model `revision.py`, `check_revision.py` (mutations `key_not_person`, `any_person`, `contested_picked`, `wait_unread`, `first_prev_only`), fixture `revision.json`, `tests/revision.rs`, crate plants.
- **Not built: the consent steward arm's `Reading::delegator`** (CC 3.4.7.3: the steward is the owner, already a principal; the hook goes in 0.6.9). **Docs:** a consent reading's `owner` is `Seats::owner` over the row's past, not `live_binding_at` (a revocation is read once, by `counts`).
- **Changed: `role: member` on a member-scope row is no role.** The seat rule read any stated role other than the three it knows as one that concludes nothing; Server's invite states `role: member`. The role equals the scope, so `seat::role_of` (the one reading of `SeatRow::role`, used at every read in the seat rule) gives `None` for it, on a proposal, an admission and the acceptance-to-widening role comparison alike. `founder` on a community still concludes nothing. Model `role_of` and mutation `member_role_blocks`.
- **Docs:** ADOPTING no longer says families are not built (`seat::CommunityKind::Family`, `seat::kind_of`); a family's wire carries no `duty_holders` (CC 2.6.1.4, 3.3.4): the caller derives `duty_holders()` `founder` from `members[].role`; a section on `proposal_state` and the member-role rule. Vectors tool: a family's founding record states `members[].role` (`founder` or `member`) and no `duty_holders`; a founder's resignation row carries its group's placement as every membership row does.

## [0.6.7]

Pins Constitution `v1.0-rc23-pre10` (dccf056). Does NOT read the charter `suites` member.

- **Fixed (breaking): the row of a file larger than 16 KiB rides a shaped link as any row does** (CC 3.1.3.4, CC 5.4.3, `v1.0-rc23-pre10`: "The plane of a file's bytes is decided by the file's whole size, its `size` member, never by the row's encoded length. The row of a large file carries no bytes and rides a shaped link as any row does"). 0.6.4 to 0.6.6 read the file bound on the row, so the row of a large file was refused toward a shaped-only node. Now only the FETCH of its bytes is refused, by name (`Refusal::TooLarge`): `planes::plane_bytes(size, LinkShaping)` is new, `size` the file's declared whole size, never an encoded length (shaped-only: more than 16,384 is `TooLarge`, else `Row`; offering `Bulk`; none `Single`). `planes::plane(family, whole_size, link)` reads a ROW by its encoded length (a file row's included) and no longer answers `TooLarge`: shaped-only is `Row` or `ShapedFrameLimit` (Edge's `frame_limit`); offering is unchanged (`file:{version}` stays a bulk family). `copy::route` applies `plane_bytes` to `Want::Bytes` of a file and `plane` to every other ask; `LinkFacts::whole_size` is the row's encoded length for `Want::Row` and the file's declared size for `Want::Bytes`. `blob::may_receive` gates on `plane_bytes` (a fetch), so its plane refusal is `too_large` only; the `bytes_in_row` gate stays on the declared size. Models (`planes.py`, `copy_row.py`, `blob.py`) and checks move with it; fixtures regenerate.
- **Re-pinned: the family model `v1.0-rc23-pre10`** (dccf056, sha256 eb330187): the twelve unread erasure routes now read blind `[body.note]` in the manifest, so no `blind` cell is a gap (the crate's fail-closed reading, a gap read as `body.note`, is unchanged in effect). The gap path stays as code for a future gap: `blind::read(Blind) -> &[&str]` is the reading of one cell (new, `pub`); its checks run over a synthetic table.
- **Constants** are `constants.tsv` at `v1.0-rc23-pre10`: `shaped_file_max_bytes` (16,384) and `large_row_bytes` (65,536) are two rows there now.

## [0.6.6]

Pins Constitution `v1.0-rc23-pre7`; does not read the charter `suites` member.

- **Added: `blob::may_offer` and `blob::may_receive`: no blob moves without a receipt at its source** (CC 3.1.3.3, CC 5.3.2: "CIRIS has no concept of a blob without a receipt", the owner's ruling). The receipt is a `custody:ack:v1` row whose `custody_state` is `here`, at the content's scope (its `cohort_scope` and room) and under the holder's own key (the device's key at a clear scope, the room key in a private room: the caller gives the holding keys). It is HELD, not live, by the owner's ruling (2026-12-01): the row's 72-hour freshness is a display reading, not a gate, and the crate reads no clock here. `blob::held_here` is the reading: a `here` counts unless it is withdrawn, or a `none` by the same holder for the same digest at the same scope and room has an instant at or after it (equal: the `none` wins). A holding claim is never a content binding: whether the blob may move is read from the file rows only, through `copy::route` (so withdrawal, takedown, lapse, audience, plane and consent apply as for any row).
- **Offer** (the first gate that fails decides): `bytes_in_row` (a file of at most 16,384 bytes has no blob), the file row's route for the peer asking for bytes (`Serve`; a `Park` is `Wait(Row)`; a `Discard` refuses with its reason; no file row `no_file_row`), `bytes_not_held` (Edge's word), then the sender's own held `here`, else `Wait(OwnReceipt)`. **Receive**: `bytes_in_row`, the receiver's standing file row (`Hold`; none `unsolicited_blob`), the sender's held `here` (else `sender_no_receipt`, a refusal, not a wait), then the plane (`too_large`, `shaped_frame_limit`). Several file rows: Go if any answers, else wait on the least parked id, else the least-id row's reason.
- **Tokens:** `bytes_in_row`, `no_file_row`, `unsolicited_blob`, `bytes_not_held`, `sender_no_receipt`, the route reason's own word (`withdrawn`, `taken_down`, `lapsed`, `unplaced`, `not_audience`, `no_consent`), the plane's own word on both sides (`too_large`, `shaped_frame_limit`); waits `wait_row`, `own_receipt_pending`.
- **Inputs.** Edge supplies the peer's proven key and node (`LinkFacts`), the link's shaping, the digest and declared whole size, and whether the bytes are held locally. Persist supplies the file rows, the decoded custody rows, the `Readings` and the holding keys. **Edge builds and signs no row**: after the bytes verify against the digest (CC 5.3.2.11, Edge's), the receiver's own `here` is produced by persist (or the host through persist).
- **Model and checks:** `blob.py`, `check_blob.py`, fixture `blob.json`, `tests/blob.rs`, and crate plants.

## [0.6.5]

Pins Constitution `v1.0-rc23-pre7`; does not read the charter `suites` member.

- **Added: `blind`.** A row that carries in clear a member its family blinds is malformed, refused at the door (`blind_member_sealed`, CC 2.6.1.10). `blind::admits(&row)` answers `Admitted` or `Refused(BlindMemberSealed | FamilyUnknown)`; the caller states how each blind member is carried (`BlindRow::carries`: `Absent`, `Blind` (minted as a disclosure, its digest in `redacted_claim_keys`) or `Clear`), the crate reads no payload. The table is the family model's `blind` column at the same pin (`audience::BLIND`, `blind::blinds`, derived by `tools/family_placement.py`; the vendored `data/family_placement.json` gains `blind` per family). A gap cell (`Blind::Undecided`, 12 at this pin) is recorded as the source states it and read as `body.note` by `admits`: an unread erasure route is not a known none (ruled 2026-12-01). The door calls it from `HeldSpec::well_formed`. No function of the crate reads a member that can be blinded.
- **Model and checks:** `blind.py`, `check_blind.py`, fixture `blind.json`, `tests/blind.rs`, and crate plants.

## [0.6.4]

Pins Constitution `v1.0-rc23-pre7`; does not read the charter `suites` member.

- **Changed (breaking): `SHAPED_FILE_MAX_BYTES` 65,536 -> 16,384** (the owner's ruling 2026-12-01; the Constitution's text, "Large is more than 16 KiB", to follow, with `constants.tsv` `shaped_file_max_bytes`). It is the shaped-only file bound only, by the file's whole size: a file family or byte fetch over it is `Refusal::TooLarge`. Edge's `frame_limit` (e.g. 65,600) is an input and unchanged; another row is still bounded only by it. Models (`planes.py`, `copy_row.py`) and their checks move with it; fixtures regenerate.
- **Added: `LARGE_ROW_BYTES` (65,536)** names the unchanged offering threshold (an offering pair's row of more than 64 KiB rides the unshaped link, CC 5.3); `Offering` answers as 0.6.3 did.
- **Docs: `whole_size` of a `file:{version}` row is the file's declared whole size (its `size`), whether or not its bytes ride inline in the row**; for any other row, the statement's length.

## [0.6.3]

- **Fixed: a membership proposal names its invitee within its audience** (`SeatAct::Propose`). Persist found it on `persons.device_speaks_for_person`: `audience::place` refused a `membership:proposal:v1` row with `NamedOutsideAudience` while the widening that admits its invitee was pending, because `seats_of` read only offers and unseats. Members must hold the proposal to co-sign the widening that cites it (CC 3.1.3.2), and the joiner to accept it. It seats nobody; the seat-family and own-room conditions are those of an offer.
- **Breaking (minor): `SeatAct` gains a variant** (`Propose`); an adapter matching it exhaustively adds the arm.
- **Vectors: `persons.device_speaks_for_person`'s founding roster states `cohort_scope`** (required, CC 2.1); no answer moves.

## [0.6.2]

**What 0.6.2 is.** A vectors-only point release: no crate code changes. Constitution pin `v1.0-rc23-pre7`.

- **Vectors: a device's `key:record` is timed at the occurrence that admits it, never before** (#73; CIRISVerify read `kid_not_of_iss` at the record's instant on 22 statements of the 0.6.0 persons set). The record takes its admitting occurrence's own instant (the device's possession statement on that occurrence must fall inside its record); a guard (`record_after_admission`) refuses an earlier record in every set. No answer moves; only `tests/vectors/persons.json` changes; Verify re-mints.

## [0.6.1]

CI's full `./check.sh` on the 0.6.0 tag failed two model checkers (`check_duty_seats` on a member: 2 problems;
`check_rosters`: one verdict, "holders are equals: the key that conferred a duty seat does not end it alone", read
"does NOT hold"). Both came from one change in `k06-fix-accept`, which narrowed the `off_ended` exemption to
`Conf::Group`: a community duty seat that a LONE duty holder placed (`Conf::Seat`, the one-founder room's own offer, or a
single founder's `Conf::Self`) was then ended by its conferrer's later withdrawal. That was a regression, not a
deliberate move: the Constitution's ruling 1 says a community duty seat B accepted FIRST is not ended by the
conferrer's later withdrawal, lone or counted (duty holders are equals, CC 4.5.4 (iv); CC 2.7.5 "any bound voice ends
the relation alone").

- **Fixed (model `seat.py` and crate `seat.rs`): `off_ended` exempts a duty seat of a community again**, whatever its
  `Conf` (`duty_seat`: an object that is a community's founding row; every scope but the roster's own). A single key's
  conferral that is no community's duty seat (a delegation, an owner-binding, a grant by the object's own key: the
  object is a key, not a founding row) is still ended by its conferrer's withdrawal from its head on (ruling 4). The
  other `k06-fix-accept` rules stand: an acceptance with its offer's withdrawal in its own past counts for nothing
  (ruling 2), and a lone conferrer's concurrent withdrawal leaves no seat (ruling 3).
- **Answers that move back to their 0.5.x value** (against the 0.6.0 fixtures): the duty-seat checker answers the
  two problems named (the one-founder room's own offer of a scope accepted and then withdrawn by the founder, and the
  same in a room whose record names A its one moderator: B keeps the seat, ruling 1), and the `check_rosters` verdict
  "holders are equals" (holds again). The `check_count_heads` case "a single key's own offer of moderate, accepted,
  then withdrawn by A" expected the seat ended; it now expects B to hold (ruling 1). Its plant `duty_eq_any_conf` is
  replaced by `duty_ranked` (the exemption off), which that case catches.
- **Crate plants**: "a counted offer's proposer ends it alone" and "a single key's duty conferral is exempt ..." are
  re-aimed at the restored text (`&& !eq(o)`), the second renamed "a community duty seat is ended by its conferrer's
  later withdrawal". No new rule, so no new plant.
- Regenerating the fixtures is the coordinator's step: the `k06-fix-accept` fixture rows for the case above move back.

## [0.6.0]

**What 0.6.0 is.** The cut persist v62.0 tags on. It carries everything v62 needs: the Server's day-one rules, and
Edge's 47.1 asks (where a row goes, answers that carry what they read, the plane table, "not a stranger" standing).
API breaks are allowed, and there are several (the **Breaking** list below). A fresh mesh: nothing is kept for an old
caller. It re-pins the Constitution at `v1.0-rc23-pre7` (`66bdf47`), which carries CC 2.4.1.1 rule 5 (the owner of an agent key withdraws what it signed); `manifests/family_model.json` moves to sha256 `3e28e0d2` (the trace family's accountability record), with no placement cell moved; `governance_policy.json`, `governance_policy_acts.tsv`, `family_placement.tsv` and `signed_object_v2.cddl` are unchanged. Every reading below is marked **TEXT** (from the Constitution's
text), **AS SHIPPED** (Eric's principle: where the text is silent, what ran in the mesh before is the default),
**ERIC'S RULING** (Q2: an owner may withdraw its agent's rows, traces included, guarded, as shipped in persist v51),
**DERIVED** (the Constitution's own reading, Eric's to overturn: only Q18 and Q19) or **FAIL-CLOSED** (neither text
nor shipped behaviour exists). Q21 is TEXT (CC 2.4.1.1 "Another standing"). Q1 to Q16 follow the as-shipped verdicts
in each item.

### Added and changed

- **The owner of a node, and every row that seats it** (lane A; `seat::live_binding`, `live_binding_at`). Returns the
  live owner of a node and EVERY live binding row that seats it (`Option<(K, BTreeSet<I>)>`; CC 2.4.1.1: "Where one
  row between two keys is the whole record, as an owner-binding is, that row is the head"; CC 3.4.7.3: "a same-owner
  refresh is idempotent"). Several rows of the same owner (re-signed at room scope and at federation) are one owner,
  all returned, none picked: a trace names them all in its `refs.head` (Q8: TEXT + AS SHIPPED, persist `owner_of`).
  Only distinct owners give no owner (`None`); there is no `Several` refusal. `live_owner` and `nodes_of` read the
  same owner as before; `Seats::owner_binding(node)` stands beside `Seats::owner`, both built from the one private
  `owner_rows`.
- **The owner conferred a scope on a caller** (`seat::owner_confers(c, law, spec, node, caller, scope, t) ->
  Option<Conferral { owner, offers }>`; CC 2.6.1.9: the owner's offer and the delegate's own statement). The scope is
  read by `seat::covers`: equal, or the wanted scope longer with `:` right after the held one; a parent covers its
  child, never the reverse (Q6: TEXT, CC 4.5.5 "Sub-scope matching is directional"; AS SHIPPED, persist v42
  `scope_covers`). A held `secrets` covers a wanted `secrets:reader`; a held `secrets:reader` does not cover
  `secrets`. `offers` is the SET of the caller's covering offers (two rows can seat the caller; none is picked). An
  owner's delegation to its own key confers nothing (Q7: AS SHIPPED, the family model).
- **Members at a row** (`seat::members_at_row(c, law, spec, row, room) -> Result<BTreeSet<K>, Wait<I>>`). The roster
  at the head the row names itself: `member` seats, `agent` seats (Q9: TEXT, CC 4.5.13 "on the roster for content,
  wraps and audience") and, in an infrastructure community only, `node` seats (TEXT, CC 4.4.3.19; AS SHIPPED, persist
  `subject_within_audience` takes every key on the roster). `Wait` where the row or a head is not held. Also
  `seat::live_holders`: `Seats::holders` less the keys that revoked themselves, the one revoked-itself check
  `live_owner` and `nodes_of` share.
- **A seat conferral with no `under`** (`Conf::Seat`) stands on ANY live standing of its signer that authorises it
  (`may_confer`) and stays while one stands (Q21: TEXT, CC 2.4.1.1 "Another standing"; CONFERRAL_END E7). Never
  refused for two candidates; placed at the least depth, then the least root. The crate's own `seat_rule` still
  requires `under`, so this changes an answer only for a store whose conclusion rule concludes such a row; no fixture
  row moves.
- **A key record's life** (`key_end::record_in_force`, `revocation_in_force`, `greatest_end`; CC 2.4.1.1 "A key's own
  end"). A record is in force when concluded, covering `now` half-open, and its key has not revoked itself by `now`;
  a revocation never lapses; the greatest end is the latest `valid_until` among a key's concluded records, `None`
  where there is no record or one states no end. Reference `check_owner_lane.py` (53 cases, each in both row orders;
  12 model plants); fixture `owner_lane.json` (new); `tests/owner_lane.rs`.
- **One reading of who may withdraw a row** (lane B; `withdraws`). Three copies read CC 2.4.1.1's table and
  disagreed: `consent::may_withdraw`, rules 1 and 2 inside `content::answers_named`, and the `gone` filter of
  `route::in_force`. They fold onto `withdraws::admits(w, target, past, &Parties) -> Result<Admitted, Refusal>`: rule
  0 (a cosigned target, only by its quorum; FAIL-CLOSED, the caller reads the quorum), rule 1 (the author, under any
  key of the member), rule 2 (a party named in `subject_key_ids`, by person, an affiliation barred), rule 3 (a proxy
  with a live `delegates_to` to the canonical hash, scope `consent_revocation`, suspended while two
  `canonical_binding` rows for the hash by different keys compete: Q3, TEXT, CC 3.3.14; nothing shipped), rule 4 (a delegate of the author
  or of a named party; the kept list binds the delegate as it binds the party; Q1: TEXT for scope
  `consent_revocation`). `Admitted { target, rule }` names the row and the rule (CC 2.4.1.1 "Which rule admitted
  it"); `Refusal` is `NotAdmitted` (`federation_withdraws_not_admitted`), `Wait(row)` or `Kept`. A retraction's answer
  in `content::answers_named` carries the rule (`Judged::admitted`). Existing answers do not move.
  - **The owner arm** (Q2, ERIC'S RULING 2026-12-01, AS SHIPPED, persist v51.0.0 `admission.rs`; the Constitution
    will amend CC 2.4.1.1, the trace sentence). `withdraws::OWNER` (5, distinct from 0 to 4): an owner withdraws its
    agent's rows, traces included, where it is the agent's single live owner, an owner-binding of it is in the
    TARGET's causal past (`Past::in_past(binding, target)`, never an instant), and it is the only granter in force.
    The owner's rows are a SET (`owner_at_head -> Option<(K, BTreeSet<I>)>`: one owner may hold a room-scope and a
    federation row); the withdrawal's `refs.head` must be one of them.
    The kept list does not bar it. A past that cannot tell gives `Wait(binding)`.
  - **Owner-binding recovery** (Q1, TEXT + AS SHIPPED; CC 3.2; persist v61 `ownership_reclaim.rs`): against a live
    owner-binding, rule 4 also admits a delegate whose `delegates_to` bears scope `owner_binding_recovery` and a
    `wa_adjudication_ref` to a concluded finding (`Parties::owner_recovery`, `WithdrawRow::owner_binding()`).
    FAIL-CLOSED until the store presents it.
  - **Canonical bindings admit nothing** (TEXT wins over AS SHIPPED; CC 3.3.14, CC 2.3.2.2: a binding is "not an
    admission rule"). Persist shipped `identity:canonical_binding` as direct rule-2 authority; nothing in `withdraws`
    admits by a binding. `Parties::competing` reads them only to suspend rule 3.
  - **`withdraws::taken_down`**: the takedown notices in force against a content row (`seat::act_in_force`); a
    moderator never `withdraws`, it takes down (CC 4.5.3, 4.5.5). Q5 (TEXT, CC 2.4.1.1 "What the signer keeps"): a
    takedown is a tombstone and cuts bytes; a withdrawal's signer MAY keep its row and its `withdraws` at
    `cohort_scope` `self`, a host's byte cut never reaches that copy, a deletion DUTY does ("gives way to every duty to
    delete").
  - **Consent: a grant for one machine** (`ConsentRow::for_key`; Q12, AS SHIPPED, the family model's `for_key_id`): an owner's grant naming one
    machine moves only that machine's rows in `may_send` and `replication_set`; with none named, unchanged. **A
    steward's grant** (Q13: TEXT + AS SHIPPED, CC 4.4.3.19; persist v44.6 `consent_by_humans.rs`): a human's grant
    naming a machine counts for that machine where the human is its steward (the person its key is occurrence-bound
    to, `Reading::person`, or a granter of a live `delegates_to` to it, the new defaulted `Reading::delegator`, a SET of granters,
    FAIL-CLOSED until supplied); it bounds the machine's own stance and counts where the machine has none. Read only
    where `at` names a row.
  - Reference `check_withdraws.py` (30 named cases, a sample of 36,288 sweep worlds); fixture `withdraws.json` (new);
    `consent.json` gains two cases and `for_key` on every grant; `tests/withdraws.rs`.
- **What a node does with a row for a party** (lane D; module `copy`; Edge's asks K1, K2 and C). `copy::route(row,
  party, link, readings) -> (Route, Reads)` answers, for `Party::Me | Party::Peer(k)`: `Hold(Keep::Bound |
  Keep::Evictable)`, `Offer`, `Serve`, `Park(Wait)` or `Discard(Reason)` (`Withdrawn` and `TakenDown` carry every
  notice in force, none picked; `Refused(planes::Refusal)`, `Lapsed`, `NotAudience`, `NoConsent`, `Unplaced`,
  `Refused`). The gates, in order: the row is gone (a withdrawal in force read as `withdraws::admits` reads it, a
  takedown in force, a lapse); a row it names is not held (park); no placement; for me the audience
  (`audience::place`, `audience::receives` over `seat::live_owner`) or a required row, for a peer the audience on an
  attributed link and only CC 5's stranger set on any other; the plane (`planes::plane`); consent for a
  replication-class row (Q15, AS SHIPPED: audience alone means "may be served", CC 5 "What moves to a peer"); then
  `Serve` where the peer asks for a file's bytes (Q14, AS SHIPPED: `Serve` is apart from `Offer`), else `Offer`. A
  stranger's commons row that no trusted row names is `Keep::Evictable` (CC 5, "What a node holds from a stranger":
  it MAY be evicted at any time, never a refusal). `copy::between(ties, a, b) -> (Standing, Reads)` is "not a
  stranger": `SharedRoom(room rows)`, `Seat(binding rows)`, `Contact(both grant rows)` or `Stranger`. Q16 (AS SHIPPED;
  the text is silent, CC 5.4.6 uses the term): a consented contact is a live, non-withdrawn, unexpired
  `consent:replication:v1` grant covering `chat:` from each side (Server v0.5.255 `contacts_chat.rs`); one side's
  grant is only a request. `copy::owner_confers_reads` is `owner_confers` with what it read. `copy::withdrawn_by`
  finds every withdrawal in force against a row, each with its rule; a waiting delegation row parks the row. Every
  answer carries `Reads` (K2). Reference `copy_row.py` (not `copy.py`, which would shadow the standard library);
  fixture `copy.json` (new); 26 crate plants. Readings kept as defaults and flagged pending: D1 (CC 5 has a serve seat
  carry a scoped body and be a guard of last resort; it states no standing between a seat and another node, so
  `Standing::Seat` is produced for carriage only, and Edge should not open a call's media link or show an address on
  it alone), D2 (the stranger set by family, `copy::STRANGER_CARRIES`: key records and revocations, occurrences and
  their revocations, the accord's halt, notify, drill and lifecycle rows; read from the text), D3 (a link counts as the
  peer's only when attributed to that key and the transit key matches the route row; else the peer is a stranger on
  that link: FAIL-CLOSED). `Route` is `#[non_exhaustive]`: a `Relay{custody}` variant (K5, K12) adds without a break.
- **A canonical re-bind replaces a seat's pinned binding** (lane E; CC 3.3.6.2). `route::in_force` takes `pinned:
  Option<Pin<&Id>>`. `Pin::Cited(id)` is the binding the bundle in force cites (it must bind the key, else
  `Answer::None`); `Pin::Rebind(id)` is a `transport:canonical_rebind` (a holders' counted row with no statement by the
  node), read as held. A new `route::Kind::Rebind` (`of` the seat key). `Root::rebind_counts(&head, &signers, &rd)`
  counts a re-bind at the head it names over that bundle's holders (the grant's own count); `Root::pinned(rd, seat,
  cited, &[(rebind_id, refs.head, signers)], &renames, &past) -> Result<Pin<Id>, Wait<Id>>` returns the binding in
  force: an in-play re-bind or the cited binding. Reasons: `genesis_bundle_not_anchored`, `rebind_bundle_void`,
  `rebind_bundle_not_in_line`, `rebind_count_short`. Q18 and Q19 are DERIVED (below).
- **Persist's `renames` is the store's reading, not the crate's**: byte equality of decoded public key fields (the
  bundle's `transit_xwing_pubkey` and `onion_hop_xwing_pubkey` for the seat against those of the route row in force),
  presented like `RouteRow::genesis_pair()`. The crate sees no transit key.
- **A revocation's bound is the minimum, and never unmakes the first bundle** (CC 2.6.1.11). `Revocation.bound` comes
  from `revoked_after` alone: persist stops feeding it from `refs.trusted_through`. Several revocations of one key: a
  statement counts only on a bundle at or before every bound (it was: before any one). The lineage's first bundle is
  never unmade by a bound. Where the choice is ambiguous across two lines, present no bound (revoke-all, CC 2.4.1.1's
  absent-member reading). `Root::bound_of` is not built.
- **`RootBundle::rotates` is a set** (CC 2.6.1.11, "Which key a later bundle seats": a bundle may rotate several
  holders). `fn rotates(&self) -> &[(Key, Key)]`, default empty. Each pair is read alone (`signed_rotations`): the old
  key must sign the bundle and the pair must have the shape of a rotation; a malformed pair links no keys and the
  others still count. The owner map, the keys left, `rotates_holder`, the holder identity (`holder_at`, `majority`,
  `grant_row`), the double-signer reading and the fold's rotated-key rule all iterate the set. `root.json` and
  `root_reader.json` carry `rotates` per bundle as a list of `[old, new]`. No existing answer moves (234 cases, 92 of
  92 plants).
- **The plane table** (lane E; Edge K9; CC 5.4.3). `planes::plane(family, whole_size, LinkShaping) ->
  Result<Plane, Refusal>`, `Plane { Row, Bulk, Single }`, `LinkShaping { None, Offering, ShapedOnly { frame_limit } }`,
  `SHAPED_FRAME_BYTES` (1,400), `SHAPED_FILE_MAX_BYTES` (65,536) and `SHAPED_LINK_BOUND` (8), from `constants.tsv` at pin
  13e13bf (`SHAPED_ROW_MAX_BYTES` is removed: see the review fixes below). `None`: one link, `Plane::Single`. `Offering`: a row of a
  `BULK_FAMILIES` family, or anything over 64 KiB, is `Bulk`; every other row is `Row`. `ShapedOnly`: everything is
  `Row` (a `stream:head` row included), except `Refusal::TooLarge` (TEXT, CC 5.4.3: "more than 64 KiB by the file's
  whole size"; applies to the file families and to a byte fetch, asked under the family of what is fetched with its
  declared size) and `Refusal::ShapedFrameLimit` (any other row over the link's own `frame_limit`: Edge's transport limit,
  NOT the text's, which says nothing of a non-file row over the bound). There is no `NoStream` refusal. `BULK_FAMILIES`
  and `bulk_family`: `chat:*`, `file:{version}` (TEXT, CC 5.4.3, CC 3.3.11, CC 3.3.13), `stream:head` and
  `delivery_ack:{stream_id}` (AS SHIPPED, Edge's File class; the text is silent). `planes::file_family` is `pub`.
  Persist reads `bulk_family` rather than keep a copy; Edge retires `mesh::wire::shaper::plane_of`.
- **A private room's room key reaches its voice** (lane G; no crate change). `audience::receives` over a private
  room's wrap set was proven end to end through `Persons::voice` and `person_keys`. A room key reaches the room keys
  of its voice (not an ended one, not an evicted first key's voice) and the node room keys those keys own in the room;
  an agent's room key is its own voice; a device node key that no row of the room names reaches no one. A room key
  maps to its VOICE, never to a person: CC 3.1.3.2 "The binding": "The statement that a voice is a given person's is
  the binding. It is never a row, and nobody signs it." A key record's `author` is the voice (CC 3.1.3.2), so persist's
  `author` stand-in goes. A device receives only through its own room key, or an in-room owner-binding of a node room
  key. New cases in `key_person.json` `receives` (two worlds) and `receives_cases` (19); plants `room_key_no_person`
  (model) and "persons: a room key maps to no person" (crate).
- **The persons vectors are re-timed** (lane F). The persons set writes a running clock (`asserted_at` strictly
  increasing in causal order, 1000 ms a step) instead of zero, and a self-ended `registered` unseat is a
  `key:revocation` with `revoked_after` equal to its own `asserted_at`, after every row of its past. Before, it had no
  `revoked_after`, which is revoke-all on the wire (CC 2.4.1.1), so a reader applying the rule answered
  `persons.keys_device_revoked` as `[p1]`, not `[p1, p1c]`. New case `persons.keys_device_revoked_all` (75): the same
  rows with `brv` carrying no `revoked_after`, expected `[p1]` from the key-view model. New pre-write check
  `revocation_shape` (from `founding_agrees`). Every persons case changes (every `asserted_at` and what follows);
  Verify re-vendors `persons.json` and re-mints; the answers of the existing 17 cases do not move. No Rust test
  replays `vectors/persons.json`; the twin's key-view answer is checked by the Python back-check only.

### Carried from the 0.5 line (previously Unreleased)

- **Added: `audience::receives`, which nodes receive a row** (persist's question). `receives(audience, node,
  person, owner)` answers whether peer node `node` receives the rows of `audience`: `Everyone` yes; `Keys(ks)` exactly
  when some `k` in `ks` has the node in `owner_self(k, person, nodes_of)`, the composition ADOPTING.md told the store
  to write. It is read from the node: the node, its person's live keys (`person.keys` of `person.voice`), its live
  owner and that owner's person's live keys. The two readings are equal because a person's keys are its voice's
  inverse and the live owner is `nodes_of`'s inverse. A new `seat::live_owner(c, law, spec, node)` gives the `owner`
  to pass: the one owner reading (`Seats::owner`) with the revocation check `nodes_of` applies (the node or its owner
  revoked itself: none), so the store cannot pass `Seats::owner` alone; `nodes_of` now reads its owner through the same
  function. Why: persist's hand-written stand-in missed a node that is itself a person's device (it read
  `person_keys` of the node, which a device key has none of, not of its voice), and the nodes a person's devices own.
  No answer moves. Reference `audience.receives` and `seat.live_owner`; `check_key_person.py`: three worlds (devices,
  an agent, two owners, a revoked owner, a device that revoked itself, a key of two persons, a node that revoked
  itself, a node owned by a node) checked node by node and key by key against the composition, 17 named cases, 3
  plants. Fixtures: `key_person.json` gains `receives` and `receives_cases`; no existing answer moves. A new
  conformance run (`tests/key_person.rs`: every node and every one- and two-key audience of each world, against the
  composition and the reference); five new crate plants, and the three `nodes_of` plants retargeted.

**The trust root folds by holder identity** ([CIRISKernel#63]; the first item of 0.5.2). A signed routine rotation of
a holder's key (`RootBundle::rotates`, the old key's statement on the bundle its consent, CC 2.6.1.11 "Which key a
later bundle seats") is no removal of that holder. Before, a rotation on one tip beside a sibling bundle keeping the
old key was read by key as a cut: the siblings were contested (rules 5 and 6), the reader stayed at the fork point,
and a halt under the holder's new key was `halt_signer_not_in_force` until a bundle named both tips. Now:
- **Rules 5 and 6** (`Root::contested`, and the settler's target check) read a bundle's own signed rotation of a
  holder as keeping it (`removes`, `keeps`): a rotation beside a sibling is no cut, and the siblings fold.
- **The fold's common holders are by identity** (`Root::fold`): a holder every tip seats under whichever key each
  seats it at. So at unjoined tips the rotated holder is in force under BOTH keys, each the key a bundle in force
  seats it at, and a halt under either takes hold (`halt_in_force`; the new key's halt is the issue, the old key's
  follows from the sibling still seating it). Once a bundle names both tips only the new key is in force (the old is
  left). Identity is read from the signed rotations of the concluded bundles on the tips' lines only; a recovery
  keeps its own reading in the fold (the stated cost of a recovery beside a charter-changing amend is unchanged).
- **A real removal stays a removal**: a sibling that removes the holder outright is a cut against the rotation, as
  before; and where a tip's line removes the holder, the key another tip rotated it to goes out of the fold with it.
- **A rotation must have the shape of one** (`signed_rotation`): the old key a predecessor seats and the bundle drops,
  the new key the bundle seats and no predecessor seats. A declared rotation onto a key a predecessor already seats
  (another holder's) is a removal and links no keys, in the owner map, the keys left and the fold alike.
- **Grants are counted by holder, not key** (`grant_row`, `grant_in_force`): a holder in force under two keys at
  unjoined tips is one of the holders the strict majority is over.
- **Two rotations of one holder at one head** (the Constitution's ruling): siblings each rotating the same old key to
  a different new key are no cut, but the holder is a rule-6 double signer there (`double_signers`, by owner class),
  with no say in any count at that head until a bundle names both tips. `no_say` now reads the head for a reader at
  two or more of its unjoined successors, not only one at the head itself (one successor in force has decided the head
  for that reader). Its own statement on each rotation stays its consent to its own seat (`contested`, `meets_with`).
  Its halt halts under any of its three keys (`halt_in_force`: a live key seated on the lines of the heads, of a
  holder in force with no say there); the join seats one key.
- **Added** `Root::holder_at(key, tips)`: the holder a key is at those tips (its least key), for a caller counting the
  holders `Root::in_force` lists as keys.

No existing answer of `root.json` or `root_reader.json` moved (no earlier case held a rotation beside an open sibling
that a reader held both of); thirteen cases are added (`check_root.py`, rule `identity`): the rotation beside an open
sibling (the same charter; another charter; a reader at the rotation alone), the rotation joined, a real removal
beside it (a sibling; the sibling's own later line), and two hostile rotations (one the old key does not sign; one
onto a key the predecessor already seats); and, on the rulings, five more: two rotations of one holder (its say
stripped, its halt under each key; a rotation needing its say falls; the join), and the old key revoked with no bound
at a reader holding both tips and one holding only the sibling. Model plants `rotation_is_removal`, `fold_by_key`,
`rotation_outlives_removal`, `rotation_shape_unread`, `grant_count_by_key`, `double_rotation_say`,
`double_signer_tips_unread`, `double_signer_halt_by_key`, `double_rotation_consent_dropped`; nine crate plants, and
five retargeted (the lines they plant into moved). **Caller duty** (WIRE_MAP G43): present `rotates` exactly where the bundle cites a new
key record for an unchanged `holders` identity reference outside a recovery; the crate reads keys, not identity
references. No stored bytes change.

- **Added: an agent's identity amendments** (`amendment`, lane k057; CC 3.1.5, CC 2.7.11, CC 4.3 at the
  Constitution's pin 13e13bf, with its rulings of 2026-12-01). `amendment::profile(rows, agent, seats)` answers, per
  `identity_amendment:v1` row of the agent, whether it counts (`Answer::Counted`), waits on a row (`Answer::Waits`: its
  cited response, the head that response names, or its predecessor), is not counted with the text's reason on the held
  row (`Answer::Refused(Why)`: `identity_amendment_unauthorized`, `amendment_digest_mismatch`, `profile_contested`,
  `profile_unanchored`), or is authorised but off the chain with no reason (`Answer::Detached`); and the profile: the
  counted chain base first, its digests (`Profile::digests`, `d0` first; the caller hashes `["CEG-profile/2", d0, ...,
  dn]`, `amendment::PROFILE_TAG`: the crate does no cryptography), and its `State` (`Anchored`, `Unanchored`,
  `Contested`, `Undecided(id)`). The checks run in the text's order and the first that fails gives the reason (ruled
  2026-12-01): the cited response held; approved and about this agent; its attester's seat at the head it names
  (`refs.head`, no instant), where only the conferrer of the agent's seat or the person holding its unscoped seat
  approves, never an agent handed the answering, never a domain seat; then the digest. A response that is unseated, or
  unlicensed where its seat row names a licensing authority (never read for the conferrer, who answers under no seat
  row), makes the amendment `identity_amendment_unauthorized`; the response keeps its own
  `deferral_response_unseated` or `deferral_response_unlicensed` on its own row (two rows, two reasons). Two base links
  are `profile_contested` and the agent runs its shipped template alone (not an empty chain's digest, not
  `profile_unanchored`). A link whose predecessor is not held waits on it. The caller's row view is a new trait,
  `AmendmentRow` (defaults for every accessor but `id`, `kind`, `signer`, `subject`); the seat reading is the caller's
  `amendment::Seated`. The Constitution ruled all fourteen points the lane raised on 2026-12-01 (ADOPTING.md, "An
  agent's identity amendments").
- **Added: the seat over an agent's deferrals at a head** (`seat::Seats::deferral_seat`, `seat::deferral_seat_at`,
  `seat::DeferralSeat`, `seat::DEFERRAL_SCOPE`). Who a key is over an agent's deferrals: its conferrer (the one owner
  reading, `Seats::owner`), the person the conferrer seated in the unscoped seat, a key handed the answering, a domain
  seat for the request's domain, or unseated. Read from the live seats the seat walk already builds, over the
  concluded rows in the head's past: no second walk. A seat the agent's own key placed seats nobody.
- **Changed: the law's deferral seat is `resolve_deferral`** (ruled 2026-12-01; CC 4.3, CC 3.4.7). An owner, and a
  self, confers `resolve_deferral` (it was `wa`), and a domain seat is `resolve_deferral:{domain}`
  (`tables::seat_law_text`, `seat.py`). A fresh mesh: the store presents the text's scope as it is. Seven fixtures
  whose law carries the word move by the word alone (`seat.json`, `tables.json`, `consent.json`,
  `election_close.json`, `window_bound.json`, `key_person.json`, `key_end_counts.json`); no row of any fixture seats
  that scope, so no answer moves. (The `wa` of the governance policy table's `count_set` cell, in `law_tables.json`,
  `policy_spec.json`, `window_bound.json` and `vectors/policy_dump.json`, is the policy row's word, not the law's, and
  stays.)
- Reference `models/causal_kernel/amendment.py` (38 cases); `check_amendment.py`: 48,821 histories of up to three
  amendments over a pool of nine responses, against an oracle written apart, with the undecided, order, inert, digests
  and approver properties, and 10 plants. New fixtures `amendment.json` and `amendment_worlds.json` (820 histories of up
  to two amendments). `tests/amendment.rs` replays both and drives `deferral_seat_at` over seat rows; two new
  conformance runs. Twenty-two new crate plants. WIRE_MAP 7.16.

### Lane C: admission, the owner a person, a resignation's target, one counted body

**Admission of a member (CC 3.1.3.2 Admission (1) to (5)), a behaviour break.** A counted widening of the `member` or
`agent` seat over a community or a family seats a key not active in the group at its heads only through an admitted
`membership:acceptance:v1` of that key that answers (`refs.answers`) a `membership:proposal:v1` for the same group. The
proposal names that key and only it; its emitter is an active member at the head the proposal names (read at that head,
no instant; a founder where the group counts its founders: `counted_body`; a device key emits for its person, one voice
per person as in every count); it was neither declined nor withdrawn; the widening's stated instant is before the
proposal's `expires_at` (both as the rows state them, no clock); and no widening in the widening's past already seated
the key by that acceptance (a spent acceptance answers `membership_acceptance_unresolved`: the text gives spending no
token). A proposal naming nobody concludes nothing (the open door is cut for 1.0). A key already active is not admitted
again (a role change needs no acceptance). **A private room** follows the same proposal-and-acceptance rule (Q10, RULED
by the Constitution): the acceptance is signed under the room key the joiner joins with. New: `SeatKind::Proposal`;
`SeatRow::answers`, `expires`, `asserted`; `seat::Refusal` (with `token()`, the text's tokens: no new token) and
`seat::widening_enabled`, the door's question before a widening is signed. `SeatKind::Decline` is now also a proposal's
decline.

**Contested widenings (CC 3.1.3.2 (5); CC 2.7.7 rule 2).** Two counted widenings of one key that cite the same
acceptance and are concurrent are contested: each still concludes (a row's conclusion reads its own past and never
retracts) and `Seats` reads both as void, so neither seats its key, in either row order. A counted change of the SAME
group that has both in its own past, and is itself neither void (behind the reader's line, not counted) nor contested,
decides; from it on neither is contested. One widening with the other in its past is the spent acceptance.
`Seats::contested()` returns the pairs (lesser id first), for a caller that must tell a CONTESTED widening from an
absent one.

**The owner is a person (CC 3.2 "Who owns a key"): gated in the owner reading, not in the binding (k06-owner-read).** An
owner binding (an offer of scope `owner`) concludes on its two statements and names nothing, as in 0.5.x: on the wire
it carries no refs, so its owner's registration is never in its past. The qualification is ONE gate,
`seat::owner_qualifies_in`, applied inside the owner reading (`Seats::owner_rows`, which `Seats::owner`,
`owner_binding`, `live_owner`, `live_binding` and `nodes_of` share) over the concluded set that reading holds. An owner
qualifies where it has a concluded `user` registration signed by itself (`SeatRow::user_registration`, in the set, not
in the binding's past), is not steward-bound (only an admitted withdrawal frees a steward-bound key), or is a ROOM KEY
holding a live `key` seat in a voice roster that is no agent's voice. `user` is "contained in the `identity_type`":
`{user, accord_holder}` qualifies, `{accord_holder}` alone does not (Q17, ruled). An owner with no band on record
counts. An agent as owner, an ended room key and a key in no voice roster give no owner, though the binding concludes.
The agent duty seat's owner passes through the same gate. A reading at a head or an instant (rule 5, `live_binding_at`)
reads the set of that head's concluded past: a head that does not hold the owner's registration gives no owner, so a
rule 5 withdrawal there does not qualify (fail closed). The gate is monotone in held rows: a registration arriving
later can only make an owner qualify. Why the rule names `user` only is open for the Constitution.

**A resignation names no target (CC 3.1.3.2; P12(d)).** `SeatRow::resigns()` on a `Withdraw` with no `target()` and no
scope. The crate derives what it ends: every `member` or `agent` seat of the signer over `obj()` standing at the heads
the resignation names; where no stay stands there it concludes nothing and never reaches back. The consent, stay-end and
left-in-past readings and the seat walk read it. WIRE_MAP G9's old presentation (a withdrawal of the member's own
acceptance) is retired: a store MUST NOT write a target.

**One counted body (P13).** `seat::counted_body(p, law, spec, row) -> Option<&str>`: `founder` for a founder-only
family and for infrastructure, `officer` (`seat::OFFICER`) for an affiliation, `holder` for an accord, the founding
scope or `key` for a self roster or a voice, `duty` for a duty act, otherwise `member`. The act table's check and the
protocol's check both call it. It replaces persist's `counted_word`. No answer moves.

**Rivals (P12(a)).** Two concurrent first key records of one genesis key are two founding rows under one declared id:
each concludes, and a reference to the identity by its id alone answers `seat::group_of` = `Err(Rivals([both ids]))`.
The store reads nothing through the reference while it is `Rivals` and picks neither the earlier held nor the lesser
id; a reference naming a row of one chain (`group_at`) resolves on that chain.

### Review fixes (lanes C, S, W, perf and R)

- **A missing head parks (F6).** `audience::place` answers `Placed::Wait(Wait(head))` where the members at the row's
  head cannot be read, and `copy::route` answers `Route::Park(Wait(head))` instead of `Discard(Unplaced)`. A head not
  held is never a terminal verdict. `audience::follow` is generic over the id, and a row that follows a row whose
  placement waits waits too.
- **An unsettled takedown parks (F8).** `Discard(TakenDown)` comes from `seat::act_in_force`, which is not monotone (a
  reconsideration, a lift by the members, the end of the signer's standing can flip it, CC 4.5.3, 4.5.5). `route` asks
  `Readings::takedown_settled` for each takedown in force: `Ok(false)` parks on the takedown row, `Err(Wait(x))` on `x`;
  only a settled takedown is `Discard(TakenDown)`. A host MUST NOT cut bytes on a takedown until it is settled.
  `Discard(Lapsed)` reads the caller's `now`.
- **Edge's frame limit is an input (F12).** `LinkShaping::ShapedOnly { frame_limit }`; `SHAPED_ROW_MAX_BYTES` is
  removed. `SHAPED_FILE_MAX_BYTES` and `Refusal::TooLarge` (the text's) stay. Edge passes `frame_limit: 65_600` for
  today's answer; `u64::MAX` states none. The planes are modelled (`planes.py`, `check_planes.py`, `tests/planes.rs`,
  fixture `planes.json`); `copy::withdrawn_by` has a model fold (`check_copy.py`).
- **Rule 5 reads the owner's rows as a set; a wait names the least row; content's loop 1 is rule 1 (lane W).**
  `Parties::owner_at_head` returns `Option<(K, BTreeSet<I>)>`, every live binding row of the one owner; rule 5 admits
  where the withdrawal's `refs.head` is one of them. Where several rows are pending, `withdraws::admits` waits on the
  LEAST id, whatever order the rules read in. In `content`, loop 1 (the member's own retraction of the member's own row)
  answers rule 1 directly. Consent has ONE steward fold (`may_send`, the new `send_grants` and `replication_set` read
  it): `may_send` names the first of the node's own grants (principals in key order), else the least id of the
  stewards' grants; `send_grants` names them all. `Reading::delegator` is a SET of granters (several stewards, none
  picked).
- **Seats stand on a set of roots; one revocation reading (lane S).** `Live::roots` is the set of roots a live seat
  stands on (`Live::root` stays the least). A root-qualified `Seats::stands/holders/holders_at/stands_at/
  stands_at_instant(.., Some(root))` matches any of them: a seat under an authored conferral stands while ANY one of
  its signer's standings does (Q21). `key_end::revoked_at(c, k, at)` is the one revocation reading (both lanes,
  instant-aware: a key-lane revocation takes effect at its `revoked_after`; a seat-lane unseat of `registered` states
  no bound). `live_owner`, `live_binding(_at)`, `live_holders`, `nodes_of`, `owner_confers`, `members_at_row` and the new
  `live_roster` read it. `seat::live_roster(c, law, spec, room)` is `Seats::roster` less the self-revoked keys, THE
  roster for placement; `members_at_row` is the same reading at the row's own past. One agent helper,
  `seat::agent_keys_of(law, rows, seated)` and `seat::agent_keys(c, law, spec)`; `WithdrawRow::agent()` is filled by the
  caller from them.
- **The chain of lone removals is faster.** `seat`: a row's kept past is asked once (`in_past_of` in the graph, not a
  search per row); persons and lone acts are memoised per pass. The long chain case runs 42.6 s to 14.3 s. No answer
  moves.
- **`Root::pinned` over a partly contested chain (`k06-fix-r`, Q19).** The winner is the one in-play re-bind that every
  other has in its past. Otherwise the in-play re-binds are contested, a chain with one concurrent re-bind included,
  and what stays in force is what stood before the contest: the latest re-bind that every in-play re-bind has in its
  past, or else the cited binding (`Pin::Cited`). Where that "latest before the contest" has several unordered
  candidates the answer falls back to `Pin::Cited` (FAIL-CLOSED; for the Constitution).

### Answers that move in 0.6.0

Each moves on purpose, with its reason. A store with a held copy of an earlier answer re-asks.

1. **Lane C, the admission rule.** A counted widening with no admitted acceptance of a proposal now concludes nothing
   (it concluded as an offer awaiting consent before), and so do the decline and the later admission that named it. A
   widening citing the joiner's acceptance of a proposal in its own past makes the change itself: the maker of a seat
   moves from the acceptance (which completed an offer) to the widening. An acceptance now precedes the widening that
   cites it. Cases: `check_room_keys` F5 and N2 and three cases of `check_roster_change` ("two consents: the offer seats
   nobody, the acceptance completes the seat", "an offer not yet accepted seats nobody", "a resignation naming one tip
   ends the stay at every tip") are REWORKED to proposal, acceptance, widening and pass.
2. **Lane C, the owner a person.** A binding whose owner is an agent, or a key with no `user` registration signed by
   itself (and no room-key seat) among the rows the reading holds, concludes (it names nothing) and gives no owner:
   the node has no owner.
3. **Lane C, a resignation.** It ends the signer's `member` and `agent` seats standing at the heads it names, and reaches
   back to no earlier stay.
4. **Lane C, contested widenings.** Two concurrent widenings spending one acceptance seat neither key.
5. **Lane S (fix-S), a revocation at an instant.** A key whose key-lane revocation states a `revoked_after` later than
   the instant asked is still live at it (was: revoked). A revocation that a standing rotation of the key stands in
   the way of is none (as every other key reading). A group-counted unseat of `registered` is no self-revocation (was:
   counted).
6. **The node bound to an agent receives nothing.** An agent owns nothing (CC 3.2: an owner is an adult `user`, and "an
   agent-role identity" cannot accept for itself): `audience::receives` of a node bound to an agent answers no for the
   agent (a consequence of 2; the case moved with 0.6).
7. **`members_at_row` drops self-revoked keys.** It is the roster less the keys revoked in the row's own past (it
   dropped none before), so a placement and an audience read the same roster as `live_roster`.
8. **`Root::pinned` on a partly contested chain gives `Cited`** where several re-binds are unordered and none is
   before them all (before: the last of those peeled off by the walk).
9. **An acceptance with its offer's withdrawal in its own past seats nobody** (`k06-fix-accept`). Fixed (pre-existing
   since the first crate): an acceptance with its offer's withdrawal in its own past seated the accepter; A offers B a
   duty seat, A withdraws the offer, B accepts with the withdrawal in its past, and B held `moderate`. CC 2.4.1.1: a
   withdrawal "retires its target as a cut does ... An act under the target that the withdrawal has among its ancestors
   stands. One that has the withdrawal in its own past does not count." Accept-then-withdraw is unchanged (a count once
   met is final, CC 2.7.5; CC 4.5.4 (iv): the conferrer's later withdrawal ends no community duty seat). A lone
   conferrer's withdrawal CONCURRENT with the acceptance now seats nobody (DERIVED by the Constitution, FAIL-CLOSED:
   at the withdrawal's head the accepter is no holder, so the withdrawal is the conferrer's own; before, B held).
   A single key's conferral of a duty scope (a lone holder's own offer, `Conf::Seat`, `Conf::Root`) is
   now ended by its conferrer's withdrawal after the acceptance too, as every single-key conferral is (CC 2.7.5 "any
   bound voice ends the relation alone"; before, the duty-seat exemption swallowed it): only a count's seat
   (`Conf::Group`) keeps the exemption. A withdrawal of an acceptance needs the head names every withdrawal needs (the
   newest counted change of the room); so named it ends its signer's consent, and was never a bug.

No other answer of a 0.5.x fixture moves; the vectors and fixtures listed under Breaking are regenerated.

### Breaking

For persist and Edge. Every one is a rename, a signature change or a new variant.

- `content::Named` became `withdraws::Parties<'_, Key, Id>`; `answers_named` and `changed_named` take `&Parties`. Five
  new fields (`same_author`, `proxy_live`, `delegate_live`, `competing`, `kept`) beside `not_affiliation` and
  `same_person`; also `owner_at_head` (Q2, rule 5) and `owner_recovery` (Q1). `Parties::inert` runs a call over parties that
  read nothing. `content::answers` and `changed` are unchanged.
- `content::Judged` has a new field `admitted: Option<u8>` (a caller building a literal adds it); `withdraws::Admitted
  { target, rule }` names the retracted row.
- `consent::ConsentRow::for_key` (default `None`) and `consent::Reading::delegator` (default `None`) are new.
  `route::RouteRow::concludes` is now only for an eviction and a delegate presented as a withdrawal.
- `route::in_force` takes `pinned: Option<Pin<&Id>>`, was `Option<&Id>`: a caller that passed `Some(&id)` passes
  `Some(Pin::Cited(&id))`. New `route::Kind::Rebind` (an exhaustive `match` on `Kind` breaks, as `Evicts` did in 0.5.6).
- `RootBundle::rotates` is `fn rotates(&self) -> &[(Key, Key)]`, default empty; was `Option<(&Key, &Key)>`.
  `root.json` and `root_reader.json` carry `rotates` as a list of `[old, new]`.
- `Revocation.bound` is fed from `revoked_after` alone; persist stops presenting `refs.trusted_through`.
- `seat::live_binding` returns `Option<(K, BTreeSet<I>)>`: the owner plus a set of rows (persist's min-row-id pick
  goes). `seat::owner_confers` returns `Conferral { owner, offers }` with `offers` a SET. `Seats::owner_binding` is new.
- `audience::Joins::at_head` is `seat::members_at_row`.
- `planes::plane(family, whole_size, LinkShaping) -> Result<Plane, Refusal>` with `LinkShaping { None, Offering,
  ShapedOnly }`; `Plane` has `Single`; `planes::file_family` is `pub`. Persist and Edge read `BULK_FAMILIES` and
  `bulk_family` and retire their own copies.
- `amendment::Why` has four variants (`Unauthorized`, `DigestMismatch`, `Contested`, `Unanchored`); the earlier
  work-in-progress variants are gone (`Why::as_str` gives the text's tokens). The amendment lane was never released
  before 0.6.0.
- The law's deferral seat scope is `resolve_deferral`, was `wa` (`tables::seat_law_text`; a domain seat is
  `resolve_deferral:{domain}`). The governance policy table's `count_set` cell keeps `wa`.
- Vectors and fixtures that move: the persons vectors are re-timed (Verify re-mints); `route_row.json` (four
  `pinned_rebind*` cases, every case gains `pin_kind`); `root.json` (the `rebind` list, four new bound cases,
  `rotates` as a list); `root_reader.json` (carries `rotates`); `consent.json` (two cases, `for_key`);
  `key_person.json`; and the seven fixtures carrying the word `resolve_deferral`. New: `owner_lane.json`,
  `withdraws.json`, `copy.json`.
- `audience::Joins::at_head` returns `Result<BTreeSet<K>, Wait<I>>` (was a set): pass `seat::members_at_row`.
  `audience::Placed<K>` is `Placed<I, K>` with a fourth variant `Placed::Wait(Wait<I>)`; `follow` and
  `bundle_placed::<I, K>()` are generic over the id.
- `copy::Readings` has a new field `takedown_settled: &dyn Fn(&R::Id) -> Result<bool, Wait<R::Id>>`.
- `planes::LinkShaping::ShapedOnly` is `ShapedOnly { frame_limit: u64 }`; `planes::SHAPED_ROW_MAX_BYTES` is removed.
  Edge passes `frame_limit: 65_600` for today's answer.
- `withdraws::Parties::owner_at_head` returns `Option<(K, BTreeSet<I>)>`, the owner and EVERY live binding row of it
  (was `Option<(K, I)>`).
- `consent::Reading::delegator` returns a `BTreeSet<K>` (was `Option<K>`). New: `consent::send_grants`.
- `seat::live_owner`, `live_binding`, `live_binding_at`, `live_holders`, `nodes_of`, `members_at_row` and
  `owner_confers` need `R: KeyEndRow` (the `_at` forms and `owner_confers` also `Dated<Instant = <R as
  KeyEndRow>::T>`): they read the key lane's revocations through `key_end::revoked_at`. A row type that already feeds
  `key_end` has both. `Seats::owner` is the RAW reading (no revocation): ask `live_owner` or `live_binding(_at)`.
- `seat::Live` has a new field `roots` (a struct literal outside the crate adds it). New: `Seats::contested()`,
  `seat::live_roster`, `seat::agent_keys_of`, `seat::agent_keys`.
- `SeatKind::Proposal` is a new variant (an exhaustive `match` breaks). `SeatRow` gains `answers`, `expires`,
  `asserted`, `user_registration` and `resigns` (defaulted). New: `seat::widening_enabled`, `seat::Refusal`,
  `seat::counted_body` (replaces persist's `counted_word`).
- A resignation is presented as a `Withdraw` with no target (`resigns()`): a store writes none (WIRE_MAP G9).
- Fixtures that move for lane C and the review fixes: the admission and owner cases (`admission.json`, new), the
  rework of `room_keys` and `roster_change` cases; `planes.json` (new) and `copy.json` (`withdrawn_by`, `routes`, a
  `frame_limit` in every link).

### Readings, by authority

- **TEXT**: Q1 (rule 4's scope `consent_revocation`; also AS SHIPPED, with the `owner_binding_recovery` path), Q3 (a
  proxy is suspended while two `canonical_binding` rows for a hash by different keys are held, CC 3.3.14; nothing
  shipped), Q5 (the self-kept copy: byte cut versus deletion duty), Q6 (scopes cover by colon boundary, CC 4.5.5), Q8
  (one owner, all its rows; also AS SHIPPED), Q9 (agents on the roster for content, wraps and audience; infrastructure
  nodes AS SHIPPED), Q13 (also AS SHIPPED), Q21 (another standing), canonical bindings admit nothing (the text over
  the shipped reading), `TooLarge` for a file over 64 KiB on a shaped-only link, `chat:*` and `file:{version}`
  crossing the unshaped link.
- **AS SHIPPED**: Q1's owner-binding recovery path, Q4 (the proxy's `delegates_to` row stands for "established out
  of band"), Q7 (an owner's delegation to its own key confers nothing; the family model), Q8, Q9's infrastructure
  nodes, Q12 (`for_key` narrows an owner's grant to that machine; the family model's `for_key_id`), Q13, Q14 (`Serve`
  apart from `Offer`), Q15 (replication-class rows also pass consent), Q16 (a consented contact: mutual chat grants),
  `stream:head` and `delivery_ack:{stream_id}` in `BULK_FAMILIES`.
- **Ruled by the Constitution**: Q10 (a private room follows the same proposal-and-acceptance admission; the
  acceptance is signed under the joiner's room key), Q11b (no new refusal token: the text's
  `membership_proposal_unresolved` and `membership_acceptance_unresolved`) and Q17 (`user` contained in the
  `identity_type`). Lane C's; see its section.
- **ERIC'S RULING**: Q2, the owner arm (`withdraws::OWNER`), as shipped in persist v51.
- **DERIVED** (Eric's to overturn): Q18 (a re-bind counts at the head it names, and stays in force under a later
  bundle that seats the same node and names no new transit keys for it, against CC 2.2 and CC 2.7.9 "an act counts at
  the head it names"; a later bundle that names keys for the seat supersedes it, CC 3.3.6.2) and Q19 (two concurrent
  counted re-binds are contested, CC 2.7.7 rules 2 and 3: what was in force before the pair stands; a re-bind naming
  both decides; over a cycle, a malformed past, it ends at the cited binding; where "the latest before the contest" has several
  unordered candidates it ends at the cited binding too: FAIL-CLOSED, for the Constitution).
- **FAIL-CLOSED**: Q11 (the proposal emitter is read as active at the head P names, no instant; a default until the
  Constitution rules it; Q11 STAYS fail-closed), the "latest before the contest" of `Root::pinned` with several
  unordered candidates (it falls back to `Pin::Cited`), rule 0's quorum (the caller reads it), D3 (a link not attributed to the peer, or whose
  transit key does not match, is a stranger link), and `owner_recovery` and `Reading::delegator` until the store
  presents them. No Q1 to Q16 other than Q11 stays FAIL-CLOSED. Q10 is ruled.

### What the Constitution owes in the text

- Q2: the trace sentence of CC 2.4.1.1 (the owner arm, as shipped in persist v51).
- The contact definition (Q16): CC 5.4.6 uses the term and the text defines none.
- The bulk family list (`BULK_FAMILIES`): the text names `chat:*` and `file:{version}` only; `stream:head` and
  `delivery_ack:{stream_id}` stand as shipped.
- A `key:revocation` payload table (Q20), and a rule for `trusted_through`, which bounds nothing in 0.6.
- The re-bind under a later bundle (Q18), and a contested re-bind's leftover (Q19).
- Why the owner rule names `user` only (lane C).
- Also open: Q7 (self-delegation), D1 (a seat's standing to another node), D2 (the stranger set by family).

### Model fixes

- `check_count_heads.py` is reworked to the admission rule (an acceptance case is proposal, acceptance, widening; see the
  k06-fix-models commit and the diff of `models/causal_kernel/check_count_heads.py`). `check_attacks.py`: `seat.py`'s
  id-keyed memos are freed per arrival (`forget_memos`), and the pool fails fast on a dead worker. No crate answer moves.

### Limits that stay in 0.6.0

- **A counted conferral's concurrent withdrawal** (`k06-fix-accept`): a withdrawal by one of several conferrers
  concurrent with the accepter's acceptance lowers the count only where it does not have the met count in its past;
  the crate reads only the lone conferrer's concurrent withdrawal (DERIVED, FAIL-CLOSED); a counted conferral's stays as
  before (the acceptance counts).
- **Q18 survival reads "names new keys" through the caller's `renames`**: the crate cannot see a transit key. If the
  Constitution wants it in the bundle payload, `RootBundle` would gain an accessor.
- **A re-bind's `refs.head` bundle not held makes `pinned` wait on it**, even where that re-bind would not count.
- **`rebind_counts` applies neither the grant's head rule nor rule 6's double signers** (the text names neither for a
  re-bind).
- **Rule 0 reads no quorum**: it asks the caller (`WithdrawRow::quorum`); no reading of the quorum exists in the
  crate, so it fails closed.
- **The route `gone` filter reads no proxy or delegate**: a delegate there is `concludes()`, as before. A proxy's own
  delegate (rule 4 of a rule-3 party) is read only as far as `proxy_live` reports the chain.
- **Consent's named party stays by exact key, not by person**: consent's rule 1 is the person arm cut by the key's end
  (`person_stands`).
- **The seat conferral with no `under` changes no crate answer** while the crate's own `seat_rule` requires `under`.
- **`greatest_end` returns `None` for no records and for an open record**; read `live` to tell them apart.
- **A room key's person is not derivable from rows** (CC 3.1.3.2): whether a peer node should receive a private
  room's rows through a binding the node holds is the Constitution's and the store's; the kernel answers by rows only
  (fail closed: no).
- **Not inputs in 0.6, deliberately**: liveness counts (a relay that answered, a guard that answers, a peer linked
  now) and device state (class, wifi and charging, anonymous mode). `LinkFacts::announced` is carried and not read.
  They belong to the relay tier, planned for 0.6.x or later.
- **`copy`'s `required` set and its stranger-set rows reached by sealed ask are the caller's readings.**
- **No Rust test replays `vectors/persons.json`** (the Python back-check only).
- **The rule-5 test covers rows of the same scope only**: an owner's room-scope and federation rows together (the
  set) are covered by the model's cases, not by a Rust test that mixes scopes.
- **`may_send` names the first of the node's own grants as evidence** (principals in key order), else the least id of
  the stewards' grants; where several grants move a row, `send_grants` lists them all and none is "the" cause.
- **The crate's planted-break run (`tools/kernel_crate_plants.sh`) was not run for this release.**
- **`copy`'s roster has a stale `todo(0.6, F7)` comment** in `src/copy.rs` (`Readings::roster`): `seat::live_roster` is
  on the base and the contract (the roster closure is `live_roster`) is stated.
- **`key_record_ended` and `Persons`** still read the seat lane's own `revoked_itself` over a past plus the key view,
  not `revoked_at`; the owner and holder readings read `revoked_at`.

Limits carried from 0.5.2 and the amendment lane:

- **A reader at the sibling alone** reads only that bundle's keys: a halt under the rotated holder's new key is
  `halt_signer_not_in_force` there (the Constitution confirmed it: the store keeps the row, does not latch it, reads it
  again when a bundle of that lineage lands, and does not carry it onward meanwhile). A holder who has rotated and must
  halt before a join signs the halt under both keys.
- **Recoveries keep their own reading in the fold** (the Constitution's ruling): after a rotation the old key is LEFT
  (still a voice on its own branch, never re-seated); after a recovery it is RETIRED (no voice anywhere the recovery is
  held), so a recovery is not folded by identity, and the cost of a recovery beside a charter-changing amend stands.
  A second issue follows.

## [0.5.6]

**What 0.5.6 is.** A point release, needed before Edge 47.0 and persist v62 final: an eviction ends a route. A
concluded eviction of an occurrence ended its seat but left the evicted key's route row in force, so another node
kept routing to the key the person had evicted. The Constitution pin stays `v1.0-rc23-pre2`. No fixture answer
moves; one new `route::Kind` variant and three `RouteRow` accessors with defaults (`waits`, `genesis_pair`,
`identity`), the last two of which the store MUST fill (ADOPTING.md, WIRE_MAP 7.14).

- **Fixed: an evicted occurrence's route stays in force** (the Constitution's ruling of 2026-11-30; CC 3.3.6, CC
  2.6.1.7: "a key binds only through an occurrence not evicted. An occurrence is evicted only by an eviction that has
  concluded"). The wire eviction (`identity:occurrence_revocation`) names the occurrence by its key and no binding row,
  and the evicted key's `KeyState` stays `Live`, so a store that presented it as `Other` left the binding `InForce`;
  WIRE_MAP 7.14 had the store derive a `Withdraws` of each binding (GUESSED). The crate now reads the eviction itself:
  `route::Kind::Evicts`, with `RouteRow::of` the occurrence key it evicts, `RouteRow::concludes` the seat lane's answer
  that it concluded, and a new `RouteRow::waits` (default `None`) for a conclusion that waits on a row. A concluded
  eviction of the node key ends every binding of the key that does not have the eviction in its past: one concurrent
  with it is ended (CC 2.7.7), one with the eviction in its past is not reached. The key's own revocation of its
  occurrence retires its bindings with no count (CC 3.3.6.4). A waiting conclusion gives `Undecided` with the row it
  waits on, where it reaches a binding nothing replaces. Ruled 2026-11-30 on the two edges: a pinned seat's binding
  stands against every eviction (a serve seat is a node key with its own node identity, which no person's self-roster
  eviction reaches; it moves only by a later bundle or a counted re-bind, and only its own revocation ends it); a device
  occurrence re-added after its eviction binds again; **the genesis pair never again**: a new `RouteRow::genesis_pair()`
  (default `false`) marks an eviction whose `identity_key_id` equals its `occurrence_key_id`, and one signed by another
  key and concluded ends every binding of the key under the evicted genesis identity, those with it in their past
  included (CC 3.3.6.4: "an evicted genesis key is not re-established by a later assertion of the pair"), while the
  key's own revocation of its pair "evicts nothing" and a later binding counts. A new `RouteRow::identity()` (default
  `None`) gives a binding's `identity_key_id`: the final reach applies to a binding whose identity is the key or is not
  stated (fail closed; the store MUST fill it, ADOPTING.md and WIRE_MAP 7.14). A binding under another identity X (the
  same node key added as a device under X) is X's roster's to end (ruled 2026-11-30: the bar is of the pair (fedID,
  fedID)), so the pair's eviction reaches it by the ordinary rule: a concluded add under X with the eviction in its past
  binds (`genesis_pair_later_add_under_another_identity`). **Breaking for an exhaustive `match` on `route::Kind`** (a
  new variant); an implementor of `RouteRow` still compiles unchanged, but must fill the new accessors to be right. The derived-`Withdraws` presentation still gives the same
  answer (`tests/route.rs`, `an_eviction_presented_as_withdrawals`, a new conformance run). Reference `route_row.py`: 58
  cases (nineteen new); `check_route_row.py`: 22,200 histories of up to three rows (at most one eviction each; a
  binding's identity the key's, X's or not stated), with `derived_alike`, `waits_sound` and `never_again` (over the
  bindings under the pair's identity or none stated), 22 plants (ten new). Fixtures: no case and no history of 0.5.5
  moves; `route_row.json` gains the nineteen cases and its `row` note, `route_row_worlds.json` gains the histories
  holding an eviction or a binding with a stated identity. Eleven new crate plants.

### Limits that stay in 0.5.6

- **A binding under another identity concurrent with a genesis-pair eviction is ended.** That is more than the text,
  never less: by CC 3.3.6.4 one roster's eviction ends only the seats under its own identity. The other identity
  restores the route by a later concluded add (`genesis_pair_restored_under_another_identity`). A binding whose
  `RouteRow::identity()` is not stated is read as under the evicted identity (fail closed).
- **Every limit of 0.5.5 below still stands.**
- **Planted breaks.** The crate's planted-break run was not run for this release.

## [0.5.5]

**What 0.5.5 is.** A point release, needed before an agent joins a private room: an agent's voice is in no count
(it could vote on a private room's admissions and removals, and an admission it decided hands the joiner the room's
epoch keys), and a room every founder of which is an agent's key is refused. The Constitution pin stays
`v1.0-rc23-pre2`. One fixture answer moves (a 0.5.2 case that counted the agent).

- **Fixed: an agent's voice counts in a private room's counts** (the limit carried since 0.5.2, "an agent's voice
  counts as a voice in a count"; it failed open). The Constitution's ruling of 28 November for identity rooms, extended
  to private rooms 2026-11-30: counts are over persons and an agent's key is out before the key-to-person map. The room
  key of a voice whose founding row answers `SeatRow::agent_registration` is now an agent's key wherever the crate
  recognises one (`registered_agents`: a count's base and voices, the person map, the duty reading), so it is in no
  admission, removal, recall, election (as voter or candidate) or finality count, and the floor of two reads the
  reduced voices. It stays seated and speaks. One reading of the mark serves this and the 0.5.2 refusal of a further
  key. **Answers that change**: a count an agent's voice signed or was counted over. One fixture answer moves
  (`key_person.json`, the 0.5.2 case of a room whose second voice is an agent's: z is no longer admitted). Cases: a
  private room of two persons and an agent; a plant.
- **Fixed: a room an agent founds alone is founded.** The Constitution's answer of 2026-11-30 (CC 4.5.4: `moderate`
  is declared by every record, an agent holds a duty only with its owner's signature, a record leaving a declared duty
  unheld is refused): a community's founding record that no person signs, every signer an agent's key by the one
  recognition (an agent registration or an agent's voice), concludes nothing, in identity and private rooms alike.
  Before, it concluded with no duty holder (the agent's `moderate` fell for want of its owner) and, for an agent's
  voice, an empty base. Ruled sufficient: the owner requirement is on the DUTY, not the founding, so an agent beside
  any person founds, the person is the base and holds `moderate`, and the agent is a member with no duty. The rule's
  edge: in a private room an agent holds no duty by the founding record (no owner's room key is recognisable at
  founding; the in-room owner-binding is a row of the room and comes after, by design); it takes one later by a
  conferral once that binding stands. A room whose only remaining duty holder is an agent's key locks (cases for a
  voice and an identity room). No existing fixture answer moves; cases both ways; a plant.

### Limits that stay in 0.5.5

- **A founding record that leaves a declared duty with no holder who can hold it is not refused** (for instance
  `moderate` named only for an agent whose owner did not sign, beside a person named for nothing), nor is one several
  people sign that names no holder at all. Each founds a room locked from the start. To be added as the founding
  refusals `founding_duty_unheld` and `founding_duty_holders_unnamed`.
- **Every limit of 0.5.4 below still stands** but the agent's voice in a count.
- **Planted breaks.** The crate's planted-break run was not run for this release.

## [0.5.4]

**What 0.5.4 is.** A point release with two things the 62 wave needs. (1) Another node's route row gains a placement,
so routes replicate past the hello: an identity occurrence that states no scope follows its owner's bindings, as a
set of cohorts (`audience::place_occurrence`). (2) The seat lane's counts are brought to the text: an enact fraction
is met by STRICTLY MORE than the fraction (it was read as at least, in every 0.5.x before this), a counted community
admission or removal is counted under the room's declared protocol whatever word its row states, a roster merge
likewise, and the floor of two voices on a community's removal no longer depends on a table cell. The Constitution
pin stays `v1.0-rc23-pre2`. Rulings of 2026-11-30.

**Answers that move, all in the seat lane, and why.** Checked against a prediction before the fixtures were
regenerated. A majority admission that states `community_invite` now concludes (`seat.json` scenarios 39, 40, 159,
160, 161, 183, 517; `roster_change.json` case 12): three of five, where two thirds needed four. A record change by
two of three no longer concludes (strictly more than two thirds of three is three). A majority merge now concludes
(five `roster_merge.json` cases, restated so each still tests what it was written for). One made-up instance in
`tables.json` where one member removed another under a one-voice rule concludes nothing. No audience, key, consent,
content, window, route, epoch or root answer moves. **A store that kept answers computed by an earlier 0.5.x over a
room whose roster is a multiple of three, or over a community admission counted at two thirds, should re-read them.**

**A row built on a void change is void with it, unless rescued** (the head rules, ruled 2026-11-30: "A row built on a
void change is void with it. It is rescued where a voice of it never voiced a self-forked change, signed only one
side, and was a member at its heads"; "naming a void change as a head adopts nothing"). S'' (`void_changes`) kept a
row naming a void change as a head where it named the other line too (a merge of both lines); the reference's line
settle (`checkpoint.settle`) held such a row void unless it was a roster merge. The two now read one rule, the
rescue: a counted change naming a void change (or one built on it) is void with it unless a counted voice of it, a
member at its heads read without the void change (of the body the row counts), never voiced a self-forked change and
signed only one side of the fork; a rescued change counts without the void change. A roster merge is still judged
on each tip by its own count. Crate: `void_changes_in`'s built-on closure; reference: `seat.rescued_changes`,
`roster_rescued`, and `checkpoint.settle`'s exemption of the rescued.
- Answers: `seat.json` two scenarios (a reader's live seats, stale rows and tips: a change naming both lines with a
  rescuing voice counts, and the change built on it). No other fixture answer moves.
- Cases: two in `check_count_heads.py` (a change naming both lines signed only by voices of the self-forked change
  is void; with one rescuing voice it counts). Plants: `rescue_unread`, `rescue_by_merge`,
  `rescue_reads_void_seats` in the reference; two in the crate.

**Finality by acknowledgement takes no word** (CC 2.7.3, 2.7.5 "settled", 2.7.7 rule 6: "once n − t + 1 of the n
members there have given receipts, where t can cut it"; ruled 2026-11-30). `seat::final_by_ack` read t from the
policy the row STATES (`policy()`): a counted widening stating `community_invite` took two thirds' t, one stating
`cosigned_act` or nothing was never final, and a removal under `community_remove` never final. t is now the count
that can cut the act, read from the policy in force, the one its count reads (private `cut_threshold`, over
`policy_in_force`): the room's protocol for a counted roster change (majority of five: t = 3, final at three clean
receipts; unanimous of five: t = 5, final at one), a fraction strictly where it is strict, a quorum the record
declares its m, never fewer than two in a community; n is the members at the act's heads, less the key a recall or a
removal under the protocol removes. Never final, as before or now stated: a weighted count, a declared need a row
states itself, a duty holders', a lift's and a ranked count.
- Answers: none in the fixtures as restated. `check_key_view.py`'s x (four of seven under the room's majority) needs
  four clean receipts now (t = 4) where it needed three (t = 5, two thirds): the final cases carry a fourth receipt
  (E's), and each case where a receipt is not clean keeps that receipt deciding (three clean of the four needed).
- Plants: `final_reads_stated` in the reference (`check_key_view.py`); one in the crate.

**Enact is strictly more than the fraction** (CC 4.5.13: "Enact is met by strictly more than its fraction of the
base"; the table's `comparison` cell `more_than` on every row and its decider, `enact_votes = n * base // d + 1`,
which the 819 pinned vectors carry). `tables::law_from_tables` read a fraction n/d other than 1/2 as
`Policy::AtLeast(n, d)`: two thirds of three met by two, of six by four. It is now `Policy::Strict(n, d)` for n < d
(three of three, five of six); n/n stays `AtLeast(n, n)`, the whole set (the decider's `votes()` reads n >= d as the
base). The families: `default_content`, `default_standing`, `default_irreversible`, `community_invite` (2/3);
`affiliation_member_action` and `custodian_replace` (2/2) keep every member. The window lane already read the
comparison cell. `Policy::Strict` is never met over an empty base (as `AtLeast`), in `seat::met` and in a window's
strict thresholds (reference: `seat.met`, `window.py`).
- Answers (after the stated word is no input, above): `seat.json` one scenario (a change of the record by two of
  three under `cosigned_act&default_standing` no longer concludes, and what named it); no other fixture answer moves.
  `check_acts.py`: tips A1 restated (its change of the record, by two of three, concludes nothing now; G's admission
  naming it neither), and two cases added (four of six change nothing; five of six do).
- Plants: `enact_at_least` in the reference; one in the crate. The empty-base guard has no plant: in the seat lane
  the voices are members, so no case can tell it.

**A stated word is no input on a counted widening** (the rulings of 2026-11-30, CC 3.1.3.2 "The rule", CC 4.5.13). A
counted admission of a `member` or `agent` seat over a community (not a merge, no window landing) is counted under
`cosigned_act`, the room's declared protocol, whichever listed word it states: a stated `community_invite` no longer
counts it as two thirds of the roster. A word the act may not take still concludes nothing; with no acts table
(`SeatLaw::acts` `None`) the row's own word is read, as before.
- Answers (`count_shape_moves.py base` against the fixtures at bcb9a08): `seat.json` nine scenarios, `roster_change.json`
  two cases, `roster_merge.json` one; every one is an admission in a majority room that now concludes (three of five,
  four of seven), or a reader's fold that now seats the member it admits. In the reference's checks the cases that
  pinned the old reading are restated: `check_acts.py` (a stated `community_invite`, three of five, now admits),
  `check_count_heads.py` (an invitation counted by three of five now counts; the settled pair's act is by three of
  five, C's voice still needed; a new case, two of five, short), `check_key_person.py` (KP5: AG, m2, m3 are two of
  five), `check_roster_merge.py` and `check_roster_change.py` (the cheap tip: H is seated in a reader's fold before
  the merge).
- Plants: `stated_word_read` in the reference; one in the crate. `body_from_row`'s case is an accord's standing act
  now (the admission it used is read under the protocol, whose body `protocol_part` checks).

**A roster merge is counted under the room's protocol** (CC 3.1.3 `group:roster`: a roster version is "cosigned
under the group's consensus_protocol"; ruled 2026-11-30). A merge states no policy; each named tip counted it as
`community_invite` (at least two thirds of that tip's members) and now counts it as `cosigned_act`, the room's
declared protocol at that tip. An infrastructure room's merge is its founders' amendment, as before.
- Answers: five `roster_merge.json` cases read differently under a majority room (`check_roster_merge.py`): one
  side's merge of five of nine, a cheap faction of five of the honest tip's eight, and three tips each signed by five
  of eight now conclude. Their rows are rewritten so each case keeps what it pins (a side short of the protocol's
  count is refused: four of nine; four of eight), and three cases are added for the protocol's reading (the old rows,
  now concluding). No other fixture answer moves (`roster_change.json` reads only cases whose merges all sign).
- Plants: `merge_two_thirds` in the reference (caught), one in the crate.

**The floor of two on a community's removal, whatever the law states** (CC 4.5.13: "In a community the floor is
never fewer than two voices ... one voice never decides who is in a room, whatever the size"; CC 3.1.3.2: "A removal
has no such second voice, so one signature never removes"). A counted removal of a roster seat over a community
took `SeatLaw::removal_floor` voices besides the member removed, and a law with no such cell (`SeatLaw::default()`,
`tables::seat_law_text` alone, a hand-built law) read 0: one member alone removed the other from a room of two under
`majority` (the base less the member removed is one, and one of one is a majority). Now:
- the floor is `removal_floor`, never fewer than the new `seat::COMMUNITY_FLOOR` (2);
- new `seat::removal_floor_met(&GroupCount, floor)`: the floor the seat rule reads before the count `group_count`
  answers. A caller answering a community's removal from a resolved roster with `group_count` (persist) asks both;
  `group_count` alone is the count, not the floor (its contract says so now);
- with no acts table (`SeatLaw::acts` `None`), a removal of a roster seat over a community under a policy the row
  states takes the same floor (before: none; a removal stating a one-voice policy removed on one signature).
- A family has no floor, as before (ruled 2026-11-30): `founder_only` is a family's protocol, and what binds a
  family under every protocol is the other half, an admission is two consents (`founder_only` included).
- Answers: one fixture answer moves, `tables.json` `rosters[0]` (check_rosters' made-up instance, a room of three
  where C alone removes A under a one-voice rule: it concluded, and now concludes nothing). No other fixture answer
  moves (`count_shape_moves.py base` over every fixture it reads). With the law's cell at 2 (every fixture law,
  `tables::law_from_tables`) nothing changes for a bound law.
- Cases: seven `acts.json` `conclude` cases (three with no acts table; four read with `removal_floor` 0, which
  `tests/acts.rs` now applies per case). `check_rosters.py`'s made-up instance now violates the invariant only with
  the seat's floor switched off, and a second line records that the seat refuses it (`roster_expected.tsv`); its
  `no_floor` mutation switches the seat's floor off too. Plants: `removal_floor_cell_only`,
  `unbound_removal_floor_unread` in the reference; two in the crate.

**A community admission's word from its shape** (the ruling of 2026-11-30, CC 3.1.3.2 "The rule", CC 4.5.13: "counted
under its declared consensus_protocol and under no other fraction ... The count that enacts it is the protocol's"). The
acts table gives `admit member|agent community` the choice `row` over `cosigned_act|community_invite`; "row" is the
row's shape, and no store states a word. A counted admission of a `member` or `agent` seat over a community (not a
merge, no window landing) that states no word is now counted under `cosigned_act`, the room's declared protocol;
before, it concluded nothing. A row stating a listed word is read as before (a stated `community_invite` on a counted
row is still counted as two thirds of the roster, see the limits). An affiliation's `row` acts still state their word.
In the crate, `seat::policy_in_force` reads a private `shape_word`; in the reference, `seat.shape_word`.
- Answers: none of the fixtures' answers moves (no fixture states no word on a counted community admission that the
  protocol would conclude; `count_shape_moves.py` reads every one). Six cases are added to `acts.json` (`conclude`)
  from `check_acts.py`, and one planted break each in the reference (`row_word_required`) and the crate.
- Limits: the window path (a member's proposal, the invitee's acceptance, the 72-hour window, a `window:landed`) is
  not built, so no row takes `community_invite` by its shape. The Constitution has not settled one cell: the table
  gives `community_invite` an enact of 2/3 of the standing roster while CC 3.1.3.2 says the enacting count is the
  protocol's; it bites only on the window path's early landing, which is left as it is. The fixtures and models
  still state `community_invite` on counted offers (seat.json about 1358 rows); by the ruling they should state
  `cosigned_act`; that restatement is not made here (its answer moves are counted, not regenerated).

**Added: an identity occurrence follows its bindings** (CC 5.4.6, rc23 `part_5_transport_substrate.md:1115`: "An
identity occurrence is placed at the cohorts its owner's bindings are placed at. That is `self`, each group the owner
re-signed the binding at, ... and `federation` where the owner announced the node"; "A person's own occurrences are
placed wherever a binding of any node that person owns is placed"; "A seat in a room places no device there"; the
Constitution's rulings of 2026-11-30). 0.5.3 refused an occurrence that states no scope, so another node's route row
did not replicate past the hello. Additive: `place`, `audiences` and every existing answer are unchanged (the fixture's
members before this release are byte-for-byte the same; it gains `occurrence`).
- `audience::place_occurrence(owner, roster, person, joins)` (and `place_occurrence_in` over another table) returns
  `OccurrencePlaced`: `Unowned` (the commons) where the caller passes `OccurrenceOwner::Unowned`, a node KNOWN to have
  no owner; else `Cohorts { cohorts, left_out }`, the set of (placement, audience) the bindings passed give
  (`OccurrenceOwner::Bindings`: the live owner-binding rows, by the seat lane's owner reading), each placed by `place`
  under its stated scope. `OccurrencePlaced::served` is the union.
- A binding refused or undecided contributes nothing; it is listed in `left_out` with its own answer (what to fetch or
  decide) and never widens or blocks the set. An empty set is no placement known, served to no one, never the commons.
- An owner binding has no addressed placement (it states one of the seven cohort scopes and carries no `for_key_id`;
  the ownership cell is unchanged): a binding held only because it arrived sealed in a contact request or acceptance
  is carriage, placed nowhere for serving, and the caller does not pass it (ADOPTING).
- By whose occurrence it is, the caller chooses the bindings: a node's own occurrence (its route row), the bindings of
  that node key; a person's own occurrence, the bindings of every node the person owns. The copy rule does not carry
  an occurrence: a row naming it in a room would place a device there.

Reference: `audience.py` rule 7 (`place_occurrence`, `owner_self`, `occurrence_served`), fourteen cases
(`OCCURRENCE`, one over a synthetic table where the ownership cell is undecided, and `OWNER_SELF`) and six planted
breaks in `check_audience.py` (`occ_unowned_by_empty`, `occ_left_out_widens`, `occ_any_row`, `occ_owner_unread`,
`occ_owner_person_unread`, `occ_owner_nodes_unread`). Crate: `tests/audience.rs` `occurrence_follows_bindings`
(conformance run "an identity occurrence's placement over its bindings"), six plants.

- A binding at `self` is the OWNER's self (ruled 2026-11-30; CC 5.4.6, `part_5_transport_substrate.md:1123`: "It is
  the `self` cohort over the owner-binding graph that decides who reaches the unannounced remainder"). The node key
  signs the binding, but its party at `self` is its author, the owner. `AudienceRow::binding_owner` (new, default
  `None`) presents the owner's statement's key; `place_occurrence` takes `nodes` (the node keys a key owns, from
  `seat::nodes_of`) and widens a binding placed at `self` to `audience::owner_self`: the owner, its person's live
  keys, and every node any of them owns. Where no author is presented the binding keeps `place`'s audience
  (narrower). `place` is unchanged: for every other row at `self` the author is the signer, and the node set stays
  the store's composition (audiences ∘ person_keys ∘ nodes_of), which reaches the same keys; no existing answer
  moves (the earlier `occurrence` cases, which present no author, are byte-identical; the member gains `nodes` and
  four cases).

Limits: which bindings are live is the caller's (the seat lane's owner reading), and so are the node keys a key owns
(`nodes`); the model's cases pass binding rows and a node map directly and are not built from the seat model's owner
cases.

**Changed: a row's producer written as its person is outside the named-party check** (ruled 2026-11-30; closes the
0.5.3 limit). 0.5.3 took the signing key out of the check; a row that names its producer by that key's person (the
identity it counts as) was still held to it. In `place`, a targeted row's `named` keys are now held to the members at
its own head except its signer and the person the signer counts as (`PersonsOf::voice`, the seat model's one persons
function, which `place` already takes): no new parameter. A key of no person (two persons, an agent's, a revoked or
evicted key) has no person to exclude. What moves: a targeted row naming its signer's person, that person off the
roster at the row's head, was refused `named_outside_audience` and is now placed; no fixture case before this change
has such a row (the 91 cases and 945 generated answers of 0.5.3 and the `occurrence` member are byte-identical).
Reference: three cases (`PRODUCER_CASES`), the planted break `producer_person_checked`; one crate plant, and the two
plants on the check's line retargeted.

### Limits that stay in 0.5.4

- **The window path of an invitation still enacts at two thirds of the standing roster** (the `community_invite`
  row's own count). The Constitution has not resolved that cell against CC 3.1.3.2 ("the count that enacts it is the
  protocol's"); it bites only on the window path's early landing, which this release does not change.
- **A counted row's stated policy word is still read where the law carries no acts table.** The fixtures still state
  `community_invite` on counted offers; with the acts table on, the word is no input.
- **`seat::group_count` is the count alone, read after the floor**: a caller answering a community removal from a
  resolved roster asks `seat::removal_floor_met` too. Through `seat::conclude` the floor is applied.
- **A family is exempt from the floor of two** by the text (a founder removes alone under `founder_only`); what binds
  a family is that an admission is two consents.
- **A binding or occurrence held only from a contact envelope must not be passed to `place_occurrence`**: the crate
  cannot tell how a store came to hold a row.
- **Every limit of 0.5.3 below still stands** but the occurrence's placement, the producer written as its person,
  the admission word and the seat lane's two thirds.
- **Planted breaks.** The crate's planted-break run was not run for this release. Several of the slower Python model
  checks (their full plant and order sweeps) were not re-run either; their case answers reproduce in the fixtures.

## [0.5.3]

**What 0.5.3 is.** A point release that closes three gaps in `audience::place`, the first of which stopped any two
nodes from meshing: a `key:record` states no scope, was refused, and so no key record replicated. From the
Constitution's rulings of 2026-11-30 quoting the pinned text (`v1.0-rc23-pre2`, `13e13bf`); the pin, the pinned
table and its derivation are unchanged. Additive but for one reading (the named-party check, below): every new trait
method has a default, and with the defaults no fixture answer moves (`check_audience.py`'s `check_defaults`; the 72
cases and 945 generated answers of `audience.json` before this release are byte-for-byte the same).

**Changed: the named-party check does not read a row's producer** (CC 2.1, rc23 `part_2_the_grammar.md:87`: a
targeted row "names its own producer in `attested_key_id` and the party it is about in `subject_key_ids`"; `:89`:
"the keys a row lists in `subject_key_ids` are keys within the row's audience and no others"; ruled 2026-11-30). In
`place`, a targeted row's `named` keys are held to the members at its own head except its own signer, which is in
every audience already and need not be a member yet. What moves: a targeted row whose `named` holds its own signer,
the signer off the roster at the row's head, was refused `named_outside_audience` and is now placed (no fixture case
before this release has such a row). A room key's self-signed record ("travels with the room's rows, and the row that
seats the key names it", CC 3.1.3.2, `part_3_the_namespace.md:371`) is the case that needs it.

**Added: a key row placed by its record's `room`** (CC 3.1.3: "A key record is placed at federation scope, and a
room key's record is placed in its room", "A revocation is placed where the record of the key it revokes is placed";
the record's `room`, present "iff the key is a room key", CC 2.6.1.4). A key record states no `cohort_scope`, so
before this a store had to make one up or the row was refused `scope_unknown` and no key record replicated between
nodes. `AudienceRow::key_room` (new, default `None`) presents `audience::KeyRoom`: `Room(room)` where the record
carries `room`, `Absent` where it does not, and on a revocation the same of the revoked key's record, or
`RecordNotHeld`. On a key family (`audience::KEY_FAMILIES`: `key:record`, `key:revocation`) `place` reads it and not
`scope`: the selector is the presence of `room`, never a scope word. `Room` is a targeted room placement over that
room (served to the room's audience, as every targeted row), `Absent` the commons, and
`RecordNotHeld` is refused `follows_not_held` until the record is held (`place` has no needs-row answer but this
refusal). On a revocation the store reads every held record of the revoked key through
`audience::key_room_of_records` (ruled 2026-11-30): the narrower placement wins (`Room` where any record carries
`room`), and records naming two different rooms give `KeyRoom::TwoRooms`, refused `follows_ambiguous` (a room key
MUST NOT be used in a second room). `key_room` on any other family is not read. The copy rule reads the same room
(`carried`). A room key's record names only its own key, its producer, so it is placed in its room whether or not the
key is a member yet at the record's head (`room_key_record_of_a_non_member`; the change above).

Reference: `audience.py` rule 5 (`KEY_FAMILIES`, `key_room`, `placed_room`, `key_room_of_records`), twelve cases
(`KEY_CASES`), nine `KEY_RECORDS` and eight planted breaks in `check_audience.py` (`key_room_unread`,
`key_room_any_family`, `key_unheld_commons`, `key_room_from_row`, `key_room_default_absent`, `producer_checked`,
`key_records_widest`, `key_records_first_room`). Crate: `tests/audience.rs` reads `key_room` from the fixture and
checks `key_room_of_records` (`key_room_over_records`); eight plants in `tools/kernel_crate_plants.sh`.

**Added: a genesis bundle and the rows it cites are served to anyone** (CC 5.4.6: "The holders' key records and the
roster version that seats them are public rows of this set", the set a stranger carries; the accord's roster version
is its bundle, "Its head is the bundle in force", CC 3.2). A bundle (`ceg-genesis-bundle/2`) is a signed object, not
a row, with no family and no cell: `audience::bundle_placed` is its answer, the commons. A row any held bundle of the
lineage cites, the one in force or a superseded one (its `refs.also.cites`: the holders' and seats' key records, the named transparency services' key records, the
seats' bindings, CC 2.6.1.4's bundle table) is marked by the store through `AudienceRow::cited_by_bundle` (new,
default `false`), and `place` answers it the commons ahead of its family's cell, its scope and its `key_room`; a
family no pattern matches is still refused. A row cited by a superseded bundle stays public: a
verifier follows `prev` back to the first bundle and needs each predecessor and the records it cites (ruled
2026-11-30). Which bundles are held and of the lineage is the store's reading of the trust root: the audience lane
does not read it.

Reference: `audience.py` rule 6 (`bundle`), seven cases (`BUNDLE_CASES`), `check_bundle`, and three planted breaks
(`bundle_cite_unread`, `bundle_cite_after_cell`, `bundle_kept`); the fixture's new `bundle` member. Crate:
`tests/audience.rs` reads `bundle_cited` and checks `bundle_placed` (`bundle_is_commons`); three plants.

**Not built: an identity occurrence's placement** (CC 5.4.6, rc23 `part_5_transport_substrate.md:1115`: "An identity
occurrence is placed at the cohorts its owner's bindings are placed at ... A person's own occurrences are placed
wherever a binding of any node that person owns is placed"). The named limit: an `identity:occurrence` states no
`cohort_scope`, so `place` answers it `Refused(ScopeUnknown)` where the store presents none (and places it by a scope
the store presents, which the text does not state); another node's occurrence, and the route row read with it, is
not replicated by this lane until a 0.5.x reads the rule. The pinned cell's `follows` is empty (the table's gap, to
be fixed upstream). The design, as ruled 2026-11-30 (both readings, by whose occurrence it is):
- an occurrence of a NODE's own identity (the route row) is placed at the cohorts where the owner bindings of THAT
  node key are placed ("self, each group the owner re-signed the binding at, a contact it was addressed to, and
  `federation` where the owner announced the node"); a node with no owner: the commons;
- a PERSON's own occurrence (a device) is placed at the union over the bindings of EVERY node that person owns ("A
  person's own occurrences are placed wherever a binding of any node that person owns is placed"); "A seat in a room
  places no device there": only bindings place;
- the shape: a new function, additive, `place` unchanged, returning the SET of cohorts (one `Placed` per binding,
  each binding placed by its own scope through `place`), with the bindings found by key and resolved by the caller
  (`seat::Seats::owner` for a node key, `seat::nodes_of` over the person's keys for a person), as for `key_room`;
  `None` for an unowned node gives the commons. It stays apart from `FOLLOWS_REF`: the ownership family follows
  nothing (0.5.1) and `FollowsRef::OwnerBinding` stays removed.
Not built in this release, though the function is small: (a) the pinned ownership cell takes `self_collective |
targeted_family | targeted_room | commons` and not `addressed` (`audience_table.rs`), so "a contact it was addressed
to" would be refused `placement_not_allowed` by the table; (b) what a binding that is itself refused or undecided
contributes to the set (nothing, or the whole occurrence undecided) is not ruled; (c) which bindings are live (a
withdrawn or superseded binding) is the seat model's reading and needs cases against it.

### Limits that stay in 0.5.3

- **An identity occurrence's placement is not built** (above): a node's route row and a person's occurrence that
  state no scope are refused `ScopeUnknown`, so another node's route row is not replicated by placement. A node's own
  hello needs no placement answer.
- **A row that names its producer by its person's identity, not by the signing key,** is still held to the
  named-party check.
- **A counted community admission or removal must still be presented with its policy word** (`cosigned_act` for a
  counted row with no window landing, by the ruling of 2026-11-30 that the word is the row's shape); the crate does
  not yet resolve it. The crate's own fixtures state `community_invite` on counted offers and are to be corrected.
- **A concluded eviction of a node's occurrence key does not end its route** (`route::in_force`) unless the store
  presents a withdrawal of each binding: the crate's own reading is not built.
- **A receipt naming several acts is read as its first act in the seat and head lanes; a row with several scope
  tokens as its first in the seat lane and its last in the root lane.** A store cannot present either correctly to
  those lanes yet. A resignation over several roster tips needs no split: one withdrawal ends the stay at every tip
  (WIRE_MAP G9's wording is to be corrected).
- **Every limit of 0.5.2 below still stands**, the private-room limits among them (an agent's voice counts in a
  count; a voice resigns only under its first room key).
- **Planted breaks.** The crate's planted-break run was not run for this release.

## [0.5.2]

**What 0.5.2 is.** A point release for persist v62's door switch, so that persist keeps no rule over rows for these
answers. All additive: no trait method is required, no existing answer moves, the Constitution pin stays
`v1.0-rc23-pre2`. It adds: a named party's retraction of room content (`content::answers_named`); the route row in
force for a node key (`route`); the kind of a concluded roster change (`seat::roster_change`, `seat::room_removals`);
a room's content epochs with no MLS (`epoch`); and two fail-closed rules for a voice's room keys. The rules marked
"ruled 2026-11-30" are the Constitution's rulings for this release, their text owed.

**Added: a party a content row names retracts it** (CC 2.4.1.1 rule 2, "Between peers the person named
retracts"; the Constitution's `formal/standing/Standing.lean` `mayWithdraw` and `person_retracts_peer_speech`,
`formal/withdraws_admission`, at the pin `v1.0-rc23-pre2`, and its rulings for 0.5.2; additive).
`content::answers_named` and `content::changed_named` take a `content::Named` (`not_affiliation`: the key is not
an affiliation's, nor the room's count's, and an agent's key passes; `same_person`: two keys are one party's) and
read, beside the author's retraction, a retraction of the member's content row by the party a key in its
`subject_key_ids` belongs to (`ContentRow::subjects`, new, default empty). By person, as the author's: any live key
of that party retracts, and only an affiliation is barred (a keyed agent named in the row retracts it). Its
effect is the author's (`W.retracted`): read whenever it is signed, whether or not it counts or is kept, across the
author's seats and ends and whatever the party's own seat (one that left the room still retracts), in the
target's room; a retraction of it restores nothing; a key removal of the party's key cuts it as the member's own
cut the member's, so an evicted key does not retract. The proxy (rule 3) and delegate (rule 4, an owner for its
agent among them) paths are the caller's and not read. The kept list (capacity, detection, licensure, revocation,
duty-holder records, acts under a declared class), cosigned and counted rows, and rows not admitted are not given
as content rows: caller duties (ADOPTING). Where the past cannot tell whether the party's key removal cuts the
retraction, its target is `Undecided`. `content::answers` and `changed` are unchanged: they read no such
retraction. A `ContentRow` implementation compiles unchanged.

Reference: `conferral_content.py` rule 11 (`subject_retracted`, `key_cuts` read for a named party's keys,
`PARTY_OF`), 16 cases (`subject_*`) in `conferral_content.json`, and nine planted breaks in
`check_conferral_content.py` (the retraction unread; an unnamed co-member's read; an affiliation's read; only the
named key read, not by person; an evicted key of the party read; an agent barred; a cut one read; unread once the
room holds an end; a retraction of it restoring the row). The exhaustive histories build no row naming anyone, so
`conferral_content_worlds.json` is unchanged. Crate: `tests/content.rs` reads `subject_key_ids` and runs
`answers_named` over both fixtures, and `answers_reads_no_named_party` checks that `answers` differs from it only by
a named party's retraction; seven plants in `tools/kernel_crate_plants.sh`, and the plant "a retraction is read in
its own seat only" rewritten for the retracted map.

**Added: the route row in force for a node key** (`route`, additive; CC 3.3.6.2, CC 5.3.4). `route::in_force(rows,
key, key_state, pinned, past)` gives which of a node key's own `transport_destination` bindings is in force:
`InForce(id)`, `Contested(ids)`, `None`, `Pinned(id)` (a seat's binding in force, whatever else is held) or
`Undecided(id)` (the row to fetch). A row is presented through `route::RouteRow` (id, signer, `voices` every key
whose statement is on it, `of` the key it binds, `kind` `Route` / `Supersedes(target)` / `Withdraws(target)` /
`Other`, `names`, `expired`, `concludes`); the key's end through `route::KeyState` (`Live`, `Lapsed`, `Revoked`); the
past through `conferral::Past`. The rule is the Constitution's maintainer's statement of 2026-11-29, quoted in the
module's doc, with the Constitution's rulings of 2026-11-30 on the eight points it left open (ADOPTING.md, "The route
row in force for a node key", Q1 to Q8):
- a binding in the past of another binding of the key is replaced by it, as a supersession's target is, and no
  instant decides (Q2, CC 3.1.11); so a binding that names both rows of a contest settles it (Q1);
- a binding of K is read only where K's own statement is among its voices (Q4, CC 3.2): one signed alone by another
  occurrence of the same identity binds nothing for K;
- a key ended by its own revocation has no route, pinned or not; one whose records lapsed has none except a pinned
  seat (Q7);
- `pinned` is the binding the bundle in force cites, replaced by the newest `transport:canonical_rebind` concluded
  over that bundle's holders: the caller's duty, the crate reading the re-bind is on the 0.5.3 list (Q8);
- a withdrawal by a voice of the binding or one the caller says concludes takes it out (Q3); a withdrawn or ended
  supersession still replaces its target (Q5); a binding past its `valid_until` is not in force (Q6).

Reference `models/causal_kernel/route_row.py` (39 cases), checked by `check_route_row.py` over every history of up to
three rows, 4,651 (shape, foreign rows inert, the greatest binding in force, a binding naming all settles, no
revival, a pinned seat under each key state, an ended key, a past that cannot tell) with twelve plants in the
reference; fixtures `route_row.json` and `route_row_worlds.json`, replayed by `tests/route.rs` (four conformance runs);
thirteen crate plants. WIRE_MAP section 7.14 maps the wire fields (the eviction-as-withdrawal GUESSED).

- **Fixed: a voice's evicted room key is seated again.** The Constitution's ruling of 2026-11-30 (text owed): "A room
  key whose seat has ended is not seated again." An add of scope `key` over a voice with a concluded eviction of that
  key in its past concludes nothing; a person's self roster re-adds as before, and an add concurrent with the
  eviction is cut by it, as for `member`. `SeatLaw::final_scopes` is unchanged (`key` there would reach a self roster
  over a key object too). Cases in `key_person.json`; a plant.
- **Fixed: an agent's voice seats a further key.** The same ruling: "An agent's voice seats no further key by its own
  count." A voice whose founding row answers `SeatRow::agent_registration` concludes no add; the mark is read on the
  add only (agent recognition, the person map and every count are unchanged). Cases in `key_person.json`; a plant.

**Added: the kind of a concluded roster change** (persist: a removal mints, an admission wraps; additive).
`seat::roster_change(&seats, &room, &row)` gives a `seat::RosterChange` (`Admission`, `Removal`, `Resignation`,
`Both` for a roster version that seats and unseats, `Other`), `None` for a row not held or not concluded;
`seat::roster_changes` and `seat::roster_removals` read every row, and `seat::room_removals` adds the members'
evicted devices. Derived from the seat walk's own readings, no second rule: the roster over the row's concluded past against that past with the row, both without the rows the reading
holds void or out of force (`Seats::stale`, `Seats::dropped`), and a key reported unseated only where the reading holds
no live roster seat of it from the row's past. So the change is the row that completes it (an acceptance, a widening
naming its joiner's acceptance, a window's landing), and a removal the reading does not take (behind the reader's
line, contested, out of force, two landed evictions of each other) is `Other`. `seat.py`'s `roster_change`, checked by
`check_roster_change.py` (cases in three rooms, and every set of check_resignation.py's community rows: the changes
fold to the roster; two cases of a member's evicted device); `tests/roster_change.rs` replays `roster_change.json`. Plants: four.

**Added: a room's content epochs on day one, no MLS** (`epoch`; CC 2.7.8, CC 3.3.2, CC 4.4.3.10, CC 4.4.3.22, CC 5.1;
additive). `epoch::EpochGrant` (a `key_grant:epoch:v1` row's id, `community`, `minter`, `epoch`; the minter is a
DEVICE, the minting occurrence's key or a private room's room key: CC 3.3.2, "the sealer is the minter, which MUST be
an active member occurrence"), `epoch::Mint` and `mints` (the grant rows sharing the three), `next_epoch` (CC 2.7.8:
the count of the minter's own mints in the past given plus one, as `NextEpoch { epoch, regular }`; `regular` is false
where the epochs held are not exactly 1 to the count, a gap or a number past it, so the count and the greatest
disagree: the answer follows the count and the store reports the series), `mint_covers` (every removal in the past of
every row of the mint, over a `conferral::Past` oracle), `current` (the minter's own mint with the greatest epoch)
and `seal_under` (the writer's duty, CC 4.4.3.22: its own current mint where that covers every removal it holds, else
`None`: mint first; a writer never seals under another minter's key). The removals are `seat::room_removals`: the
room's `roster_removals` (a resignation among them) and the concluded removals of the self or voice roster of each key
on the room's roster ("A device revoked from a member who stays is a removal for this purpose"). **Limit:** only the
self and voice roster rows presented are read; for a member whose roster rows are not presented, a revoked device of a
staying member keeps reading until the member is removed or a writer rotates for another reason. Two mints under one
epoch number by one device are not seen (they read as one mint's rows). The 2-second coalescing, the wrap set and the
bytes stay the producer's. `epoch.py`, checked by `check_epoch.py` (cases, and two writers following the duty over
every history of six events: no write after a removal is sealed under a key the removed member was granted, the epoch
rotates on a removal only, each writer's series is regular, a writer seals under its own key); `tests/epoch.rs` replays
`epoch.json`. Plants: five, and one for `room_removals`.

### Limits that stay in 0.5.2

- **One "retracted" answer for a row of every family is not in 0.5.2** (0.5.3, with agreement tests against the
  consent, conferral, seat and window lanes). `content::answers_named` decides it for room content (`chat:*`,
  `file:*`). A store's serving cut has no crate decider for a retracted row of another family: such a row may still be
  served.
- **A named peer ends a consent grant only under the key the grant names.** The consent lane reads the named peer by
  key; the ruling is by person (any live key of the named peer). 0.5.3.
- **The proxy and delegate paths of a retraction (CC 2.4.1.1 rules 3 and 4) are the caller's to admit**, and only
  admitted, uncounted rows are given to `content::answers_named`.
- **A revoked device of a staying member keeps reading until the member is removed or a writer rotates for another
  reason**, wherever the store does not present that member's self or voice roster rows: `seat::room_removals` reads
  only the roster rows it is given.
- **Two mints under one number by one device are not told apart** (`epoch`): they read as one mint's rows.
- **A pinned route is the caller's input** (`route::in_force`'s `pinned`): the binding the bundle in force cites,
  replaced by the newest `transport:canonical_rebind` that concluded over that bundle's holders. The crate reads no
  re-bind. An eviction read as a route's withdrawal is the caller's marking (`RouteRow::concludes`).
- **Private rooms.** In a private room an agent's voice counts as a voice in a count (ruled: an agent's voice is
  seated and speaks, and is in no count; the person map does not yet read the agent mark on a voice's founding row).
  This fails open, an agent's key votes on admissions and removals, and is first in 0.5.3. A further room key cannot
  leave its voice by its own withdrawal of its record; the voice evicts it by its count. The crate maps no room key
  to its voice without the store's roster rows. 0.5.3.
- **Every limit of 0.5.1 below still stands**: the trust root's fold by holder identity (CIRISKernel#63, written,
  not in this release), recovery by identity (CIRISKernel#65), and the rest of "Limits that stay in 0.5.1".
- **Planted breaks.** The crate's planted-break run was not run for this release (the box is held for the 62 wave).
  Every new Python model check's planted breaks were run and caught; every crate plant's target text is present in
  its file.

## [0.5.1]

**What 0.5.1 is.** A point release for persist v62 and Edge 47. It fixes the window unit, the trust root's
comparisons, the owner binding and a voice's evicted first room key. It adds the whole seat law and the seat cut from
the crate, so a caller authors no rule table. It re-pins the Constitution at `v1.0-rc23-pre2`. No seat vector moves.

**BREAKING: a window's length is in the caller's instant units.** `window::spec_from_policy` takes a fifth argument,
`ticks_per_second`, and states `WindowSpec::secs` as the table's `window_secs` (seconds) times it, refused
`window_secs` `Unknown` where that overflows. Before, `secs` was the seconds themselves, and the rule compares it with
`WindowRow::at`, which is milliseconds on the wire: a 24-hour window was met after 86.4 s. **A caller that scaled
`WindowSpec::secs` itself must stop** and pass `1000` instead (persist's wrapper that multiplies by 1000 now gives
windows a thousand times too long, failing toward "not landed": its test must change with this). `WindowSpec::secs`
is documented "in the caller's instant units". `window.py`'s `spec_from_policy` takes the same argument (the model's
instants are seconds: 1). Tests: 86 400 at 1 000 gives 86 400 000, an overflow is refused, and a window over
`spec_from_policy` with millisecond instants is not closed by a landing 86 400 ms after its receipt and is closed by
one 86 400 000 ms after it; a plant drops the multiply.

**Added: the whole seat law and the seat cut from the crate** (persist's A4, A5: a caller authors no rule table;
additive). Build the law with `tables::law_from_tables` (all eleven cells) and pass `seat::SeatCut` as the cut spec
for seat and window rows; `trust_root()` and `key_view()` stay the caller's.
`tables::seat_law_text()` gives the eight cells the text states and no table carries (depth, duties, holds, confers,
ends, final scopes, roster seats, kinds), the values every fixture's law carries, and `tables::law_from_tables` now
builds the whole law on it. `seat::SeatCut` is the cut over seat and window rows (`CutSpec` for every `WindowRow`; its
slots `seat::SeatSlot`, its sayings `seat::SeatSay`), equal to the tests' `DictCut` over every row of `seat.json`,
`tables.json` and `window_bound.json` (the reference's own hand-built rows of no wire kind set apart). Plants: one per
law cell, one per cut method. An answer is on its opener's window slot, so a landing voids a concurrent answer under
the cut (`window.py`: the landing is a cut on the opener's slot); read both ways over every lone removal of
`check_agent_removal`, no conclusion, roster or window outcome differs, only that answer's cut status. **The
pinned-tables case**: `law_from_tables` and `spec_from_policy` over the vendored bytes (sha256 checked) give the
eight window tables, `accord_halt` refused `Local`.

**The Constitution re-pinned at `v1.0-rc23-pre2`** (`rc23` `13e13bf`). One cell moved: the ownership family's
placement is `self_collective | targeted_family | targeted_room | commons` and follows no row (the departure reason
that hung on it is gone). `data/family_model.json` sha256 `ac2716ae1de3b4e2e36c5f04000ea41fdcac90f53c4918b5ea25ec7a7ff3101f`
and `data/family_placement.json`, with `audience::FAMILIES`, re-derived (`tools/family_placement.py`). The policy table
(`8014d6cb`, pin 85750784), the acts table (`a81e7d5b`), `namespace_registry.json` (`29d541c8`) and
`refusal_tokens.tsv` (`f469708d`) are unchanged at the tag.

**A voice's evicted first room key is no voice of it** (review-48 r120, the wave owner's 0.5.1 fix). `seat::Persons::over`'s
founders (the genesis keys whose own roster evicted them, no voice of their person) are read over every self kind
(`is_self_kind`: a self roster and a voice's roster of room keys), not the self roster alone. So `Persons::voice` gives
no voice for a voice's first room key its roster evicted, and `person_keys` drops it, as it already did for a person's
evicted genesis key; the count's voices step reads it the same way. A later room key evicted, and every self roster,
are unchanged. `seat.founded_self` the same in the model. The key view's roster ends (`self_roster_ends`) stay
self-roster-only (a voice roster's eviction voids no rotation in 0.5.1). Cases in `check_key_person.py`; model plant
`voice_founder_unread`, one crate plant.

**The owner binding is the ownership row, recognised by its family alone** (the Constitution's ruling for 0.5.1).
`seat::owner_binding(family)` is true where the header family resolves to `ownership:{relation}:{target_kind}:{version}`
(`seat::OWNER_BINDING_FAMILY`); the 0.5.0 test (a `self:delegates_to` row carrying `delegation_purpose:
"owner_binding"`) is gone, and the purpose is the door's check. The ownership family leaves `audience::FOLLOWS_REF`
(and `FollowsRef::OwnerBinding` goes): an owner binding is placed by its own scope and follows nothing, so
`audience::audiences` no longer refuses one `follows_not_named` (the 0.5.0 defect). `AudienceRow::purpose` is read by
nothing. **Breaking:** `owner_binding` takes the family only; `FollowsRef` has no `OwnerBinding` arm. No seat reader
changes: `Seats::owner`, `nodes_of`, consent and standing read the row's shape (an `owner` offer over a key,
`Kind::Binding`), never its family.

**The trust root compares sets.** A bundle's holders, seats, recovery commitments and predecessors are compared as
sets (`root.rs` `same_set`, `root.py` `_same`), in `recovery_ok` and `bounded_settler`. A store that presents them in
another order (sorted, or map order) no longer loses a recovery whose new key does not sort into the old key's slot,
and no longer unbinds a settler. No existing answer moves (the earlier `root.json` cases are identical up to recovery
order).

**The root ceremony's cases, over a genesis shaped as the real one** (cases only, no rule change): a charter-only
successor by two of three holders, with and without the reader's acknowledgement; adding a holder with and without
its own statement; a recommit signed by the holder concerned; two sibling successors (the added duty is not in force
for a reader holding both); the successor that adds `sub_delegation`, under which a root grant's onward hop opens (it
is read under the charter at the reader's heads, not the bundle the grant names, so a grant issued on the genesis
keeps its seat and its hop opens once the reader acknowledges the successor); and the genesis's pre-signed halts (in
force on one holder's row, before and after the successor; refused for a key that is no holder, and for a holder
revoked with no bound).

**The self roster's founding row, as a store presents it** (`tests/founding_record.rs`; cases only). The genesis key's
first `key:record` presented as ONE row with both shapes (the key lane's record; the seat lane's founding offer), a
device added and revoked, one concluded set with each row by its lane's rule: the person map, `person_keys` and the key
view's counts agree. Concluded by the key rule alone, a renewal presented as a founding breaks the person and a failed
add seats its device: a store gives the person readings the seat lane's conclusions.

### Limits that stay in 0.5.1

- **The halt beside an unjoined rotation** ([CIRISKernel#63]): lifted in 0.5.2 (see [Unreleased]).
- **A halt reads no bound and no term.** A halt by a holder key revoked WITH a bound still fires (a stolen holder key is
  revoked with no bound), and the crate does not read a halt's `valid_until`: its term is the node's own reading at its
  own clock.
- **Root grants.** A grant naming an owned key seats nobody; a grant naming a person seats only where that person's
  genesis key signed the acceptance; a grant names one duty.
- **A resignation is matched by its signing key**: one signed by a device key ends nothing; resign under the genesis
  key.
- **`seat::person_at` reads no key view**: after a device's key-lane revocation it still answers the person. Pair it
  with the key view's `counts`.
- **A concurrent eviction of a room key** is not applied by a count's person map (it reads the counted row's own past):
  where a store holds one, it asks `seat::person_at` on the concluded row and re-presents.
- **A voice roster's eviction is no key-view end** (`self_roster_ends` stays self-roster-only), so it voids no rotation
  of a room key.
- **A node's re-binding is two rows** (the old owner's `withdraws`, then a new first binding cosigned by the node's
  key); an owner binding names no row.
- **Planted breaks.** The crate's planted breaks were not run to completion for 0.5.1 (about a day on the build box);
  each plant added in 0.5.1 was run alone against its own test target and caught (the window unit; the root set
  comparisons, 5; the owner binding, 3; the seat law, 8; the seat cut, 10; a voice's first room key). Of the first 48
  plants of a stopped run on `kernel-v0.5.0`, three were not caught: "a duty count counts a holder whose resignation
  is in its past" (an equivalent mutant: a resignation already ends the duty seats; to be retired); "two concurrent
  lone evictions of each other both land (r99 M1)" (the rule is guarded only in the model, its case never written to
  a fixture; a crate case comes in 0.5.2); "C5: concurrent receipts of different sets a say" (shadowed for one key by
  the self-fork rule; a case for one person's two keys comes in 0.5.2). Two plants that edit no `src/` file are
  suspect until the plant script restores a planted file by a copy with a fresh mtime (it restores with `mv`, so cargo
  can reuse the previous plant's build): "(4): a device label the row body states read as the signing key" and "a
  conformance run that never reports".

## [0.5.0]

**What 0.5.0 is.** The kernel now decides who holds what over a room, and how a row counts, from rows alone.
No stated instant decides a verdict, and the host clock decides none.

- **The seat model.** Every seat is two consents. A seat ends by ancestry, never by an instant. Counted acts name the
  newest counted changes in their own past (heads H1 to H8). Rule 5 holds on every counted act. Families,
  infrastructure communities (M of N), affiliations with officers, and lone duty acts (quarantine, slashing,
  takedown, reconsideration) are all read by one seat walk.
- **Persons.** Every count is a count of persons. A person is named by its self roster's genesis key, and its other
  live keys are its devices (`seat::Persons`). Officers are counted by person too.
- **The key view.** Every count's voices step reads the key view first: a dead key is out, and only then are the
  living keys mapped to persons (`CutSpec::key_view`, `key_end::counts_by`).
- **Windows from the policy table.** A window's rule is read from the pinned governance policy table
  (`window::spec_from_policy`). The table's cells decide the opener, the base, the count and the leaves.
- **The consent peer set.** A `consent:replication:v1` grant moves the classes it names to one peer, and nothing else
  (`consent::in_force`, `peer_set`, `may_send`, `replication_set`).
- **The election close.** An election closes on rows. Its seating is read by C1 to C5 at the reader's line
  (`seat::election_closed`).
- **The wire map and 70 vectors.** `WIRE_MAP.md` maps every row-view field to its `ceg-row/2` source. `VECTORS.md`
  states 70 neutral cases, each with its rows, its query and its expected answer, for Verify to mint.

**BREAKING for adopters.** "Adopting 0.5.0 from 0.2.2" below lists every change. In brief:

- New required trait methods: `SeatRow::word`, and `SeatRow::consensus_protocol` in practice (with `None`, no room
  has a protocol). There are new traits: `Dated`, `TrustRow`, `RootBundle`, `RootGrant`, `RootView`, `StandingRow`,
  `ConsentRow`, `AudienceRow`, `KeyView`.
- Enum changes an exhaustive `match` must add. `SeatKind` gains `Decline` and the four lone-act kinds; there is no
  `Countersign`, because a countersign is a voice on the act's own row. `Policy` and `RoomProtocol` lose
  `SelfAdmit`, since open admission is cut for 1.0.
- Struct changes: `SeatLaw` gains `acts`, `kinds` and `removal_floor`. `window::PolicyRow` gains the table's new
  cells. `head::Entry` gains `at`.
- Removed: `trust::honours`, `charter::read_licence`, `SeatRow::consent_one`, `SeatRow::merge_duties`.
- Keys: `seat::registered_ends` takes `rotated`, so a retired key's registered self-unseat is no end (review-48's
  r110, r114). `seat::Persons::over` takes the key view, so no person map silently misses a key-lane revocation
  (r108); `key_end::none()` names the view for an adopter with no key lane. `consent::Reading` is required.
- Owners come from concluded rows only (review-53's r116 K2 class): a holder's keys merge only through a concluded
  recovery or a concluded rotation its old key signs. A row that concludes nothing (a junk `rotates` or
  `recovers`) merges no keys, so it cannot capture another holder's seat.
- The device-stolen remedy is the self roster's two one-target acts: its eviction of the stolen key, and its void
  of the thief's rotation (removing the rotated-to key, citing the rotation). They may be signed together or in
  either order.
- Consent's withdrawer: any live device of the granting person may withdraw its grants (`consent::may_withdraw`),
  and the end of a device key as the person's (an eviction, or a `registered` revocation concurrent with the
  withdrawal) cuts a withdrawal standing on it.
- Presentation rules that change answers with no error: the heads H1 to H8, the reader's line (`for_reader`), the act
  binding, the closed protocol set, persons over keys, the key view, and real rows only.
- A row cites by `cites()` exactly one row (a reconsideration its notice, a lift its act). A quarantine release names
  its withhold by `target()`.

**Stated residuals.** Each is a case. No rule can close them, because the rows do not show them.

- **A defect of 0.5.0: a window's length is in seconds.** Every instant is POSIX milliseconds, but
  `window::spec_from_policy` returns `Spec::secs` as the table's bare SECONDS in the caller's instant type. A caller
  whose instants are milliseconds multiplies `Spec::secs` by its ticks per second (checked) immediately after
  `spec_from_policy`, in one place. Fixed in 0.5.1. Every other length (`head::Entry::length`, `key_end::well_formed`'s
  ceiling) is given by the caller in its own unit.

- **A limit of 0.5.0, not the rule: root seats.** A root grant to an owned key (an agent's or a node's) seats nobody,
  and a root grant accepted under a key other than the grantee person's genesis key seats nobody: the crate reads the
  root seat by the key that signed. This is contrary to CC 3.3.6.4 ("nothing is reserved to the genesis key"). Both
  are fixed in 0.5.1, where the seat's holder is the key the grant names and its voice is read through the persons
  map or the owner.

- **One or two keys.** A self roster's evicted key is no voice of its own eviction. So a roster whose only live key
  is its genesis key cannot evict that key, and a two-key roster evicts only by the lone path, when the other key
  is silent through the window. A person with one key whose key is stolen and then revoked has no other device to
  withdraw with.
- **The lone-add entrenchment** (CC 3.3.6.4, in the Constitution's words): "a holder of one key of three that adds a
  key while one other is silent holds half the roster, and no count or lone path removes it".
- **The unlinked-keys residual.** Two keys one person keeps unlinked, in no shared roster, are two persons to every
  rule. Persons are read in the act's own past: a binding written alongside the act or after it does not make an
  outside voice (an outside countersign included) the person's own.
- **A fresh reader holding rivals waits.** One self roster per identity is read by the reader's line. A reader whose
  line takes up neither rival founding, or both, reads no person through them and waits.
- **The election close.** A holder that lays a seat down twice, once stale and once current, with the election
  citing the stale one: a reader that acknowledged a head between them sees an empty seat until it acknowledges
  the election's seating, and then it converges.
- **One batch at one head** (counted acts). A reader at g, whose line holds only g or a change at g, reads the same
  voices' duty conferrals at g as one batch until it acknowledges anything newer than g or holds any later row by the
  signers.
- **One key's concurrent lone conferrals** (the Constitution's batch ruling of 2026-11-29: one key's concurrent lone
  conferrals over one group are one batch, for every seat a lone key may confer, none growth against another, each
  read at the head it names). In the Constitution's words: "a lone holder's concurrent conferrals are not judged
  against each other until the room's next counted change"; it is closed for a reader by that change once
  acknowledged, and for every reader holding a later row of the signer at a newer head.
- **A rotation beside a sibling (the trust root).** In the Constitution's words: "a routine rotation on one tip,
  beside a sibling that keeps the old key, is read as a cut: the siblings are contested and readers stay at the fork
  point, the holder under its old key, until a bundle names both; the fold of those tips names holders by key and
  would seat neither of the rotated holder's keys". Fixed first in 0.5.1 (CIRISVerify #371).
- **The FD1 split** (r103). The signer's own concurrent regrants, each naming one fork, settle nothing (the fold
  fails closed). The next regrant naming both does.

**Undecided cells.**

- Family placement: 189 families, 143 on the default and 46 pinned by the table, 0 undecided. The pin is final:
  CIRISConstitution `rc23` `bd4337d` (policy pin 85750784; `governance_policy.json` sha256 8014d6cb…ac29b;
  `family_model.json` sha256 9d49c2a7d197cb95310165ca8052732c6c274b27e09e61da3d43dae6dce66bcc; the acts table at 50
  rows). bd4337d's formal run passed, 18 of 18. origin/rc23 is now at e364439, bd4337d plus a workflow-trigger change;
  nothing vendored changed.
- The policy table (pin 85750784): four families carry `unstated` cells.
  - `custodian_replace`, `affiliation_member_action` and `cosigned_act` have an unstated counted voice; the first
    two also have an unstated `counted_at`.
  - `poll` has an unstated opener, `opener_says` and answer words.
  - The seat law (`tables::law_from_tables`) reads only a family's enact cell. So the three counted families take
    their counts from the table: `custodian_replace` and `affiliation_member_action` at least 2 of 2, and
    `cosigned_act` under the room's declared protocol. `poll` has no count (`NotACount`). The unstated voice cell is
    not read there, and no fallback is stated. A count reads voices by person through `seat::Persons`, not from
    this cell. `cosigned_act` and `affiliation_member_action` are read with the voices the Constitution's rulings
    give (the body's deciding seats under its protocol; one officer and one eligible outside key), pending those
    cells in the policy table; `custodian_replace` is held shut. The cells go into the table with the text after
    the tag.
  - `window::spec_from_policy` gives none of the four a window table. Each is refused by its kind (`not_a_window`:
    cosigned and tally rows give no window table even with every cell stated), and also on its unstated cells. So
    the unstated cells block nothing in the window path today. A poll is not in this tag, and the adopter holds it
    shut.
- Where the crate answers `Undecided`, re-ask once the row it names is held.

**Cost.** A chain of lone removals is read in polynomial time but heavily: about 13 s for a chain of 32 in release
(`tests/seat.rs`'s chain test; its wall-clock bound is skipped where `KERNEL_NO_TIME_BOUND` is set, as the planted
breaks set it). A memo for it (the cut, or `out_of_force` per removal, kept by the row and its past) is a 0.5.1 item.

**Planted breaks, stated honestly.** Every Python model check's planted breaks ran in `./check.sh` on this head and all were caught (630 of 630, over the 28 checks that plant breaks; TLC's 9 specs each with its plant caught; the Lean proofs' plant caught). The
crate's 775 planted breaks (`tools/kernel_crate_plants.sh`) were NOT run to completion on this head before the tag:
a full run is about a day on the build box. They run after the tag, and any plant not caught is reported and fixed in
0.5.1. In CI the planted breaks are a manual job (`crate.yml`): at 775 plants its six shards cannot finish, so the
full run is local, on the build box. Two new crate plants were each run alone and caught: "one_batch read as duty-only" (its unit test,
`seat::tests::one_keys_concurrent_lone_conferrals_are_one_batch`, fails with it) and "the gate memo kept without the
row's past" (its order test, `seat::tests::the_gate_memo_answers_per_past_in_either_order`, fails with it, and nothing else does).

**Retired planted breaks**, each with its reason stated where it was:
- `cut_keeps_voided` (`check_trust_rows.py`, and its crate twin): the lane's cut and the reader's Seats voids both
  read `Seats.stale`, and either alone refuses E6 (both planted, E6 is honoured), so no case decides the judged
  rows' void alone.
- `registered_unconcluded_counted` (`check_key_view.py`, and its crate twin): the seat lane's revocation is the key's
  lone act, and a lone unseat by the key of its own seat concludes on its word, so no unconcluded one is left to
  count.

### The changes in detail

**A retired key's revocation and a revoked key's rotation** (review-48's r110 and r114). `seat::registered_ends` takes
`rotated` (**BREAKING**): a registered self-unseat of a key of which a concluded rotation is held is no end (RK2), as a
key-lane revocation was not; `key_end::key_ends` reads it so. The one `seat::own_row` keeps no registered scan of its
own: its key-end cut is the caller's `ends_ok` (`key_end` passes `key_ends`; a reader with no key view,
`seat::seat_lane_ends_ok`). A rotation with its key's own revocation in its past concludes nothing (TR2):
`key_end::conclude_rule` reads the key-lane form, and the new `key_end::conclude_rule_with_seat` the seat lane's too.

**The person map's key view is required** (review-48's r108). **BREAKING**: `seat::Persons::over` takes the key
view as a fifth argument, so a caller can no longer build a person map that silently misses a key-lane revocation
(r106 PG1). `key_end::none()` (`key_end::NoKeyLane`) is the named view for an adopter with no key lane, and gives up
key-lane revocations; the seat counts pass their cut's key view, `none()` where the cut carries none.
**The re-count on growth, one function (the DRY item; r81 B2 generalised; attack-r's r95, r97).**
`seat::recount_on_growth` (both languages; `pub(crate)` in the crate) is the one re-count, read by the Seats build
and by `trust_rows`' licence and edge path (`recounted`). The growth helpers move from `trust_rows` into `seat`
(`body_change`, `growth_of`, `concurrent_growth`, `one_batch`, `with_growth`). An authority act concurrent with
growth of its body the reader holds is re-counted over its own past with that growth, at the newest counted
changes there:
- a lone conferral by the one gate (B2's arm);
- a counted conferral by its count, against the growth of its DECIDING body only: rows seating a key in the body
  it is counted over, never a change of the record, and not the same deciding voices' duty conferrals at the
  same heads, which are one batch;
- an edge by its owner's authority set.
Growth is seating changes and their acceptances; an end is no growth. An acceptance of a void offer, or of an offer
in the act's own past, is no growth. The grown body reads the ends the reader holds. A conferral that fails seats
nothing, and every row built on it is void with it. A change of the record, an election's seating and a lift are
read by their own counts. **The batch, as the Constitution ruled (r98):** a row from behind the act (its heads in
the act's own past, older than the act's: an acceptance of an offer in its past, or the same voices' new row at an
old head after their own later row) is no growth against it and is itself the one re-counted; a reader whose line
has passed the head reads such a row as behind its line. Rule 2 reads ANY held row the signers signed on the room after the head (a vote, an
admission, an acknowledgement, a message naming a later head), not only their counted changes. **Stated residual
(the Constitution's words):** a reader at g, whose line holds only g or a change AT g, reads the same voices' duty
conferrals at g as one batch until it acknowledges anything newer than g or holds any later row by the signers (a
row is behind an acknowledged change only where every head it names is strictly in the past of that change's own
heads, so a sibling at g is not). Plants: `counted_recount_unread`, `growth_ends_read`, `growth_any_body`,
`behind_grows`, `growth_ends_unread`, `batch_any_heads`, `lone_regrowth_unread`.

**Parity of `spec_from_policy` (review-53).** `window::Why` is ordered by its word and the cell it names
(`Why::word`, `Why::other`), so the crate's refusals are in `window.py`'s order, and `tests/policy_spec.rs` compares
them as returned. Both languages refuse a fraction with a number missing or a zero denominator, and a floor of
voices with no count, as `Unknown` on the rule; a ballot's words are exactly two, `for` and `against`. New
`window::rule_bound_why`, as `window::rule_why` for the bound path.

**The rulings of 2026-11-28.** The accord's halt: a table whose concluder is `local` concludes no receipt and no
landing (each node's own fuse); the halt fires and is no confirming voice. A counted row at the window stays open
(`at_window` is read for nothing). `moderation_action`'s `role_at` enact: a moderator's ballot `for` lands and
`against` refuses at once; **an answer changes:** two clauses one holder's act resolves over one named scope, met at
once with different outcomes, resolve nothing (a contested pair of moderator ballots), and the window runs on to the
members' count. The default rows' opener is `member` (policy pin 85750784, CIRISConstitution 0e80f21: `data/` re-copied,
`governance_policy.json` sha256 8014d6cb, `family_model.json` 9d49c2a7). **An answer changes:**
`accord_halt`'s seat count is a strict majority (`Policy::Strict(1, 2)`, its cancel cell: the act bound to it is the
halt's confirmation), not one voice (`law_from_tables`, and the model's `seat.POLICY`); the checks that read it as a
stand-in of one voice read `one_voice` (`seat.POLICY`, a stand-in no act takes).

**Policy pin 8ec76cce** (CIRISConstitution 67f7ec2; `data/governance_policy.json` sha256 f1b3f4b4..., and
`data/family_model.json`). **BREAKING**: `window::PolicyRow` carries the new cells (`concluder`, `opener`,
`opener_says`, `outcome_words`, `answer_words` as `window::Words`, `default_at_close`, `landed_means`,
`refused_means`, `comparison` as `window::Comparison`, `stated_census`); `spec_from_policy` takes a fourth argument,
`seat` (the seat of a count set of several, `self+key`), reads every new cell, gives the leaves `landed`/`refused` and
the answer words `assent`/`raised` (or a ballot's `for`/`against`), and returns its refusals sorted, once each; a new
`Why::Local`. `window::Families` takes the founding row's scope as a third argument. Four rows give a table:
`community_invite`, both self roster rows, and `moderation_overturn` (the members less the author, `landed` the lift,
`refused` the act standing); the default rows are refused on their `unstated` opener. The reference builds the self
roster's lone paths from the row (`roster.window_from_table`), which adds the proposer's withdrawal it left out.
**N5, ruled: a roster merge carries no duty seats; they fold.** A merge states its member roster (an infrastructure
room's founders among them, holding member by their founder seats) and nothing else: `SeatRow::merge_duties` is
removed (**BREAKING**). The duty seats after a merge, the founder and node seats among them, are the fold of the
conferral, withdrawal, resignation and election rows in its past over the roster it states, read by the seat walk as
any other: a duty conferred on one tip stands, one laid down on one tip is out, one on a member the merge drops falls
with that member's seat. The merge is checked against the derived member roster only; the infrastructure word check
reads the derived founders. Cases in `check_roster_merge.py`; plant `merge_ends_duties` in both languages.

### Adopting 0.5.0 from 0.2.2

For persist, which depends on `kernel-v0.2.2`. It covers every break from 0.2.2 to 0.5.0, the 0.3.0 and 0.4.0
ones included, and the lanes merged for 0.5.0 (root-fold, roster-merge, audience, charter, persist-gaps,
key-person, room-key-vectors, key-end-retained). A lane's name stands beside what it adds. The entries below it in
this changelog give each change in full.

**(1) The tag, the dependency and the MSRV.**

```toml
ciris-kernel = { git = "https://github.com/CIRISAI/CIRISKernel", tag = "kernel-v0.5.0", version = "0.5" }
```

`rust-version` stays 1.89 (persist pins 1.97.0). The crate stays `no_std`, `publish = false`, with no new
dependency.

**(2) Trait methods.** "Required" breaks the build until implemented; "defaulted" compiles, but the default is
right only for a store that does not carry the field. [`WIRE_MAP.md`](WIRE_MAP.md) gives the wire source of each.

| Trait | Required | Defaulted, new since 0.2.2 |
|---|---|---|
| `seat::SeatRow` | `word(s: &'static str) -> Self::Word` | `consensus_protocol` (MUST be implemented: with `None` no room has a protocol), `cohort_subkind`, `group_kind`, `protocol_entrenched`, `admission_quorum_basis`, `dissolves`, `bundle`, `role`, `regime`, `lifts`, `duty_holders`, `signing_key`, `private_room`; roster-merge: `merge`, `merge_members`; charter: `official`, `overseen_by`, `family_param`, `outcome`, `agent_registration`, `target_key`, `licence_classes`, `declared_cohort`. persist-gaps: `cites` (a reconsideration's notice, a lift's act: exactly one). **Removed:** `consent_one` (no flag waives an acceptance); `merge_duties` (N5: a roster merge carries no duty seats, they fold). |
| `Dated` (new, `lib.rs`) | `type Instant`, `asserted_at` | `valid_until` |
| `key_end::KeyEndRow` | | key-end-retained: `instant` (override it to give a seat row its signed instant), `roster_end`, `cosigned_by` |
| `key_end::KeyView` (new, key-end-retained) | `counts` | |
| `content::ContentRow` | | audience: `parents`, `room`, `removes`, `concludes` |
| `audience::AudienceRow` (new, audience) | `type Id`, `type Key`, `id`, `family`, `scope`, `room`, `signer`, `named`, `names`, `concluded` | `seat_act`, `obj`, `to` (they replace the lane's earlier `seats`), `follows`, `history_on_join` |
| `window::WindowRow` | | none new since 0.2.2 |
| `trust_rows::TrustRow` (new, charter) | | `is_delegates_to`, `bears`, `accepts_dst`, `on_behalf`, `trust_classes`, `trust_depth`, `licence_authority`, `licence_class` |
| `root::RootBundle` (new) | `type Id`, `type Key`, `type Word: AsRef<str>`, `id`, `family`, `version`, `prev`, `holders`, `seats`, `charter`, `duties`, `recovery`, `recovers`, `iat`, `statements` | `sub_delegation`, `names`, `settles` |
| `root::RootGrant` (new) | `type Word: AsRef<str>`, `is_grant`, `bundles`, `to`, `scope`, `signers`, `duty` | `attached_head`, `cosigns`, `halts` |
| `root::RootView` (new) | `recovery_grant` | `sub_delegation`; charter: `seat_grant` |
| `standing::StandingRow` (new) | `type Id`, `type Key`, `id`, `kind`, `signer`, `head`, `on` | `owner`, `target`, `lifts`, `via`, `sub_delegation` |
| `conferral::ConferralRow` | | `sub_delegation` |
| `cut::CutSpec` | | `trust_root` (give one to judge a stalled recovery); key-end-retained: `key_view` (a store with key records MUST give one: with `None` every voice counts) |
| `line::LineSpec` | | `acknowledges`; roster-merge: `own_heads_only` |
| `held::HeldSpec`, `held_view::Encode` (new) | `well_formed`, `conclude`; `encode`, `decode` | `seeded`, `root`, `keys`, `can_carry` |

**(3) Enum variants an exhaustive `match` must add.**

| Enum | Change |
|---|---|
| `seat::Policy` | `StrictFloor`, `Recall`, `Protocol`, `Lift` added; `SelfAdmit` removed (open admission is cut for 1.0) |
| `seat::SeatKind` | `Decline`; charter: `Quarantine`, `Slashing`, `TakedownNotice`, `Reconsideration` (no `Countersign`: a countersign is a voice among the act row's cosigners) |
| `seat::Conf` | charter: `Root` (the seat a root grant gives) |
| `seat::RoomProtocol` (new) | `FounderOnly`, `Unanimous`, `Majority`, `Quorum`, `Weighted` (`SelfAdmit` removed) |
| `seat::CommunityKind`, `seat::Act`, `seat::ScopeClass` (new) | `#[non_exhaustive]` words (`word()`, `from_word()`): a `match` needs a wildcard arm. `CommunityKind` names `Community`, `Infrastructure`, `Family`, `SelfRoster`, `Accord`, `Affiliation`, `Body`, `Custody`; charter adds `ScopeClass::TrustEdge`, `ScopeClass::License` and `Act::Accept` |
| `content::Kind` | audience: `Ack`, `KeyEnd` |
| `content::Rule` | audience: `KeyRemoved` |
| `conferral::Rule` | `Depth`, `NoSub` |
| `standing::Nobody` (new module) | nine variants, `TwoOwners` among them |
| `window::Base` | `Opener`, `Stated` |
| `window::How` | `MoreAtLeast`, `MoreOfVoted` |
| `audience::*`, `trust_rows::Unhonoured`, `held::Refused`, `held_view::{CheckpointError, DecodeError}`, `standing::{Answer, Kind}` | new enums |

**(4) Struct literals.**

| Struct | Change |
|---|---|
| `seat::SeatLaw` | new fields `acts: Option<Vec<ActRule>>` (the acts table; `None` binds no act to a policy), `kinds` (scope to `CommunityKind`), `removal_floor`. `community_floor` is removed (it existed only in 0.4.x and 0.5.0 drafts). Build with `..Default::default()` |
| `window::WindowSpec` | new field `opener` (`None` unless the opener's signer holds another scope than the counted one). `opener_says` and `target_votes` are as in 0.2.2 |
| `conferral::Standing` | new field `deputy_depth` (the cap, `conferral::DEPUTY_DEPTH`, 5) |
| `trust::Accepts` | charter: `classes` is `Option<Vec<C>>` (`None`: `trust_classes` absent, every declared class) |
| `head::Entry` | new field `at: Option<T>`; build with `Entry::new(..)` and `.with_at(t)` |
| `layers::Past` | its fields are private |

Removed functions (charter): `trust::honours`, `trust::EdgeIndex::honours` and `charter::read_licence` (with
`Untrusted`). Whether a reader honours a licence is `trust_rows::read_licence`, read from rows; no caller supplies
edges.

**(5) Presentation rules that change answers.** An adapter that presents rows as 0.2.2 did gets other answers, with
no error. Each rule has its entry below and its cases.

- **Heads, H1 to H8** (the heads ruling of 2026-11-26). A count names exactly the newest counted changes over its
  own object in its own past (H1); it is counted over its own object, and `over()` is not read (H2); every
  roster-changing row names those heads, a lone removal, a resignation, a lift and an election's seating included
  (H4); the line has no concurrency test (H5); a reader's own rows are its acknowledgements (H6); no head is
  synthesised by the caller (H8). H3 is retired with open admission, H7 by the tips ruling.
- **The reader's line and `for_reader`.** A reader's roster is built over the rows as they conclude for it:
  `seat::for_reader` then `Seats::for_reader` (ADOPTING.md, "A reader's roster").
- **The act binding.** `seat::act_of` and `seat::policy_for` give a counted row's act and the policies it may take
  under `SeatLaw::acts`; a stated policy the act may not take concludes nothing.
- **The closed protocol set.** `consensus_protocol` is a word of `seat::RoomProtocol::parse`; a word outside it,
  `open:self_admit` included, names no protocol.
- **Families.** A record with `group_kind` `family` is a family: founders in `duty_holders["founder"]`, no duty
  seats, a demotion and a removal both counted as removals.
- **Infrastructure communities, M of N.** Founded in scope `founder`, counted over the founders at the row's heads,
  live while its active founders number at least M + 1; a founder joins only by a founders' amendment.
- **Rule 5 on every counted act.** A voice of a key concurrent with a counted removal of that key is not in force
  from the removal's head, on any counted act.
- **Persons over keys** (key-person). Every count reads one voice and one member per person, through the self
  rosters among its rows (`seat::Persons`). Present the signing key as signer, never a pre-collapsed person.
- **The key view** (key-end-retained). Every count's voices step reads `CutSpec::key_view`: a voice counts by the
  end rule (`key_end::counts_by`). The key view comes first (dead keys out), then persons (living keys mapped).
- **Real rows only:** a seat is two consents (the joiner's own acceptance); a room key's seat is final in a private
  room once ended; one target per counted end.

**(6) What persist deletes, and the crate function that replaces it.**

| Persist today | The crate |
|---|---|
| the door's gates that refuse for what another row says (KERNEL_SEAMS §2.2) | `layers::kept`, then `layers::conclude` with the family's rule: a row naming an unheld row waits |
| `owner_of` | `seat::Seats::one("owner", key)`; a node's owner under a root grant: `standing::answers` |
| `consensus::evaluate`, `eligible`, `counted` | `seat::members_at`, `seat::voices`, `seat::met`, `seat::persons_of`, `ranked::ranked` |
| `trust_root_valid`, `check_federation` | `root::Root` (`in_force`, `grant`, `halt_in_force`), `trust_rows::read_licence`, `trust::reaches` |
| `check_delegation_cycle_admission` | `trust::reaches` (a cycle visited once) and the seat walk's depth (`Seats::stands`) |
| `is_roster_key_at`, `check_roster_act_fresh` | `seat::members_at` at the head the act names; `seat::person_at`; `window::rule`, `window::outcome` |
| `self_roster::execute_due`, `cosign::execute_due`, the pending-row sweeps | `window::outcome` on this node's clock; `seat::voices` |
| `held_head_verdict`'s fork refusal | `Seats::tips`, `tips_common`, `tips_fold`; `line::settle`, `line::void` |
| the `withdraws_admission_rule` stamp, `stamp_entitles` | `seat::seat_rule` on the withdrawal, at every evaluation |
| the roster-at-receipt reads | the members at the head a row names |
| `purge_finalize`'s choice of rows | `head::purge` over `head::Entry` rows |
| key liveness against `valid_until` | `key_end::counts_by` (counts), `key_end::live`, `ended`, `retained` (storage), `bytes_retained` (bytes) |
| placement and audience checks | `audience::place`, `audience::audiences`, `audience::history_of` |
| content after a member's end | `content::answers` |
| a lone duty holder's act in force | `seat::act_in_force` |

**(7) What stays persist's.** Bytes at rest, the codec and `RowId`, verification and the composite suite (the crate
holds none), KEM and the key plane, replication and quotas, first-held stamping, the effect executor, SQL and
paging, schema and migrations. Not in this tag, so the adopter holds these shut, or keeps only a causal fold; no
fold decides a verdict from a stated instant or the host clock:
- the fold default (CC 3.5.1, `precedence_winner`);
- a proposal's stated end (`expires_at`) and a poll (CC 4.5.13, CC 6.1.9);
- open admission (`open:self_admit`, cut for 1.0) and the `community_invite` window path;
- `admission:unit` (CC 2.7.11);
- classification of a raw row into a family, the table loader, transport and routing, effects and drafts.

**(8) Finality.** Only `head::purge` over `head::Entry` rows says what may become a stub. No seat, content or window
answer returns a "final" bit, so persist prunes nothing on its own judgement.

**(9) The wire map, and how to call.** [`WIRE_MAP.md`](WIRE_MAP.md) maps each field to its `ceg-row/2` source,
and [`VECTORS.md`](VECTORS.md) states the neutral cases its vectors are minted from. Present real rows: nothing
synthesised, no head the store made up, no stored verdict carried in as a row field. Where an answer is
`Undecided`, re-ask once the row it names is held.
**The consent peer set** (new module `consent`; CC 3.3.7, CC 5.2; for CIRISEdge's attestation-plane replication). A
`consent:replication:v1` grant is one signer's directed row to one peer naming the classes it moves, and it moves
those and nothing else. `consent::in_force`, `peer_set`, `may_send` and `replication_set`, read at a held row, over a
new `ConsentRow` trait (kind, peer, classes, `asserted_at`, `valid_until`, the grant a withdrawal names, a key's own
revocation, an announcement), with `consent::conclude_rule` for the door (a grant's classes a sorted set; at
federation scope only with both parties announced in its past; a withdrawal by the grant's signer, the peer it
names, or the signer's owner read at the withdrawal, which the caller gives). The fold is the default fold per
(signer, peer), causal first; a withdrawn or lapsed latest grant revives no earlier one. `consent::bilateral`: both
directions in force. A withdrawal is a cut: it ends the grant at every
row not in its own past, so a concurrent one ends it too. The term is half-open at the caller's instant (the caller's `now`:
nodes agree on a term only at the same `now`). A grant's voice is **the key view** (`key_end::KeyView`, the end rule
every count reads, from key-end-retained): its signer's signature counts only where the grant is in the past of each
of the key's ends, taken up on the reader's line, or under a final count, so no stated instant helps a grant
concurrent with a revocation or rotation (review-48's A1 to A3); every reading takes `kv` (`None`: no key lane). An
`at` that is not held reads nothing in both languages; a grant with no `asserted_at` ranks below one with one. The node's principals are the node
and its one owner, which the caller reads with **the one owner reading**, new `seat::Seats::owner(node)` (both
languages): `Seats::one` of scope `owner` with the re-binding rule of `standing::answers` (a binding that has an
earlier one in its past ends it); two owners is none. Consent reads the owner only through it (review-54's DRY
audit); `nodes_of` (key-person) is its inverse. The reference is
`models/causal_kernel/consent.py`, its cases `check_consent.py` (57 cases, 130 answers, every order of up to six
rows, 19 planted breaks), the fixture `tests/fixtures/consent.json` and the test `tests/consent.rs`.

**r97 and the withdrawers' rule** (review-48's r97; the Constitution on A3). `consent::Reading` is now REQUIRED
(the key view, the person map, the one owner reading; no default counts every voice), and `tests/consent.rs`
replays the case table end to end over `KeyReading`, `Persons` and `Seats::owner`. Who withdraws is ONE rule,
`consent::may_withdraw`: the grant's signer as a person (another live device of the granting person), a named
party (the peer, or a node the grant is for), or the owner of the grant's signer; an ownership's end cuts a
withdrawal standing on it (F1, F3), and so does the end of a device key as the person's: an eviction or a
`registered` revocation concurrent with it, and the key's own ends through the key view (r103 PE1, PR1;
`Reading::person` gains `inclusive`). Stated residual (r103 FD1): the signer's own concurrent regrants that name
neither settle nothing; the next regrant naming both does. r106 (K1r, PG1, U2): every key's ends are read through
`key_end::key_ends`, one set for both revocation lanes (the key lane's ends and a concluded registered self-unseat),
by the key view (every grant, announcement and withdrawal signature), own_row and the person map (`KeyView::revoked`);
`tests/consent.rs` concludes every lane once, as the model's one state does. Announcements are read through the key view (AN4). `derived::fold_default`: a
row beats every row something in its own past beat (CF1: a fork revives no beaten branch); a group where every row
is so beaten has no winner. `key_end::counts_for` (merged from key-end-retained): a reader's own row counts toward
its line only where the reader's key stands at it by the plain end rule (K1: a thief holding the reader's key cannot
vouch for its own grant). A grant permits and never obliges.

**The default fold is causal first** (the Constitution, reading CC 3.3.7 with CC 3.5.1). `derived::fold_default`:
of one signer's rows of the top kind on one target, a row that has another in its causal past is later, whatever
instant either states; the signed instant, then the lowest id, orders only rows concurrent with each other. **An
answer changes** only where one row of a signer names (through any chain) another of the same kind on the same
target and states an earlier instant: before, the earlier-named row won; now the row that names it does. No other
caller of the fold is in the crate, and no fixture answer changes.

**A key end is a cut** (the Constitution's ruling on r86 R1 and R2). `key_end::counts_for(c, i, k, reader, final_)`:
a row of `k` stands against each of `k`'s ends where it is in the end's past, or on the reader's own line from before
the reader held the end (taken up), or part of a count final by acknowledgement (`seat::final_by_ack`: n - t + 1
clean receipts; a final act is not reopened by a later cut). `KeyReading` carries the reader and the final counts;
`counts_by` is the reading with no reader. A revocation by a key of which any concluded rotation is held is no end;
two rotations are a fork of the key (both ends, no successor). An eviction from the person's self roster ends the key
as the person's, never its liveness (G33; read by the person map). The roster's counted removal of a rotated-to key
citing the rotation voids it (r92 T3: no end, no successor, the rotated-to key's rows cut; the old key no voice of
that count; `seat::self_roster_ends`, `SeatRow::rotates`, `KeyEndRow::roster_end` now the key a removal removes).
Finality's clean test reads every voice of the count, cosign rows' signers too (r92 T2), and a withdrawal of the act. Finality
counts only clean receipts (no end of a voice's key, no cut of the act in its past, its signer's key standing), and a
final count protects only voices valid when cast (r89). A `declared` need is never final; a recall's t is read at
its own base. Caller duty: an honest rotation
or revocation names the key's last rows. The cost: a thief's vote a reader took up before holding the end stands for
that reader, one in a final count for everyone; the remedy is a later count; readers may differ on a count not yet
final. Cases in `check_key_view.py` (35); plants `retired_key_revokes`, `roster_end_unread`, `taken_up_unread`,
`final_count_unread`, crate twins.

**The key view: every seat count reads a key's end at its voices step.** `CutSpec::key_view` (defaulted None),
`key_end::KeyView`, `key_end::KeyReading` and `key_end::counts_by` (new): `seat::voices_with`, the one place every
seat count reads its voices, keeps the signer's and each cosigner's signature on the counted row, and each named
cosign row's signer's, only where `counts_by` holds over one causal order of the key and seat lanes that the caller
builds (`KeyEndRow::instant`, defaulted, a seat row's signed instant). A store with key records must supply it; with
none every voice counts (a caller with no key lane). Cases in `check_key_view.py`, fixture `key_end_counts.json`
(replayed by `tests/key_view.rs`); plants `key_view_unread`, `cosigner_key_unchecked`, crate twins. Every lane that
counts a voter reads the same key view: a window's answers (`window`) and an election's ballots (`seat::election`) too
(plants `window_key_view_unread`, `ballot_key_view_unread`). Merged with the key-person map at the voices step, the
key view comes first (dead keys out), then persons (living keys mapped). The lift's objections, a lone removal's
single-key receipts and the lone act itself read it too (r86: plants `lift_key_view_unread`,
`receipt_key_view_unread`, `lone_key_view_unread`). A row stating no instant is judged by its past alone;
`KeyEndRow::instant` defaults to a statement's instant only (the model reads every row's `at` through `key_end.instant`,
as the test adapter does). The stub pin (K14): a stub keeping only its header, names, `at` and conclusion gives every
`counts_by` answer.

**An ended key's row counts by the end rule, never by a cite** (the Constitution's ruling: for counts, a removed or
ended key's late vote cited by a friendly member stays cut; only content may be anchored by others' rows).
`key_end::counts` (new): a statement of key `k` counts only where it is in the causal past of each of `k`'s own
ends: a self-revocation (and its own instant before the `revoked_after` `k` stated) and a rotation naming `k`'s
record (a rotated holder speaks under its new key). With no such end, a concluded statement counts: its instant
inside its record is the holder's word, bounded below by its own past (the licence term's residual and caller
duty). `retained` is for storage only and keeps every row a count reads, every rotation and revocation, and what a
live row names; nothing counts by it. Before this, `retained` was the only reading the crate offered for an ended
key's rows, and ADOPTING told persist to keep and so count a cited late row. The model's attestation score reads
`counts` (K12: eight facts; plant `ended_vote_retained_by_cite`, crate twin). An expired key's in-time rows
count, so their STUBS are kept for good (`retained`); their BYTES drop once settled (`bytes_retained`, new: what a
live row names, rows of keys not ended, revocations and rotations), as the purge keeps a settled act's stub (K13;
plant `stub_drops_counted`).
**Re-ask on the row a wait names.** Every answer persist asks tells "waits on row X" from "concludes nothing",
so a store holds a row and re-asks only when the named row arrives (ADOPTING.md, "Re-asking"). New, the old
functions kept as wrappers: `ciris_kernel::Wait<I>`; `seat::seat_rule_why` and `window::rule_why`
(`Result<bool, Wait<Id>>`); `seat::stalled_recovery_waits` (the grant a stalled widening names);
`root::Root::grant_waits` and `RootView::waits_on` (the grant, the reader's anchor, or a bundle the grant names,
where the root does not hold it; default none); `held::Held::lacks` (the ids a waiting row still lacks); and
`seat::infra_live` with `seat::Liveness` (`Live`, or `Stalled { active, m }`). A kept row's fold reads are final
(a later row is no row's ancestor), so the seat and window rules wait only on the trust root's rows. No answer
changes. Cases: `check_root.py` WAITS (five, each in up to twelve arrival orders, with the contract checked over
every order: a wait names only rows not held and holds until one of them is held; a true or false stays) and
`check_acts.py` INFRA_LIVE (nine, every arrival order); plants `waits_names_nothing`, `waits_on_grant`,
`waits_anchor_unread`, `lacks_first_only`, `live_at_m`, `live_at_founding`; replayed by `tests/root.rs`
(`waits_replay`, every answer after every arrival) and `tests/acts.rs` (`infra_live_replay`), with
`tests/held.rs` (`lacks_names_what_a_row_waits_on`).
**A group referenced by id alone never picks between founding rows** (the Constitution's ruling): `SeatRow::group_id`
(default none), `seat::group_of(rows, id) -> Result<Option<Obj>, Rivals<Id>>` (two or more founding rows held
under the id: `Rivals`, concluding nothing) and `seat::group_at` (a reference naming a row of one chain resolves
to it). The crate resolves no such reference itself; the caller calls it (ADOPTING.md). Seven cases in
`check_acts.py` GROUP_OF (two founding records under one id; a trust edge by that id concludes nothing; a row at
the head of one concludes on that chain), plant `group_first_founding`, replayed by `tests/acts.rs`
(`group_of_replay`).
**A window's table from its policy row.** `window::spec_from_policy(row, table, active)` builds a `WindowSpec` from
one row of the governance policy table, decoded by the caller unchanged into `window::PolicyRow` (with `RuleCell`,
`Cell`, `CountedCells`, `Stated`, and `PolicyTable` for `min_count` and `window_classes`; `Active` for the base
`active`). Every cell is read; where one stops the row the answer is each `PolicyRefusal { cell, why }`. Six
`two_path` rows give a table; the mirror, cosigned, ranked and tally rows are refused. `Clause` and `WindowSpec` now
derive `PartialEq` and `Eq`. ADOPTING.md lists each cell; `tests/policy_spec.rs` replays `window.py`'s
`spec_from_policy` (fixture `policy_spec.json`), and `check_policy_spec.py` compares it with the reference's tables. **The act binding for windows:** `window::rule_bound` and `window::outcome_bound` take an opener's table through
the acts table where the law binds acts (`WindowRow::proposes`, `window::bound_family`, a `Families` closure);
`window::rule` and `window::outcome` read the window name as before (fixture `window_bound.json`). **default_content
above k** (the Constitution's ruling of 2026-11-27): the reference's enact is strictly more than 2/3 of the base, as
the table's decider; it read at least 2/3 (six need five, three need three). **The seat law's table cells:** new module
`tables`, `law_from_tables(acts, families, protocols)` gives `SeatLaw`'s `policy`, `acts` and `removal_floor` from the
acts table's rows (`ActsRow`) and the policy table (`PolicyRow`, `ProtocolRow`), or every `LawRefusal`; `seat.py`'s
`law_from_tables` is the same reading (fixture `law_tables.json`). For the integrator: rc23-next's acts table has
rows the crate's words do not read yet (scope `license`, `trust_edge`; act `accept`; `quarantine`, `slash`, `takedown`
on `affiliation`), added by the charter and persist-gaps lanes; once those merge, re-vendor the acts table and re-run
`tools/kernel_fixtures.py` and `tests/policy_spec.rs`, so `law_from_tables` is checked against it.
**A bundle's refusal name and its detail, from the token table** (the Constitution's `manifests/refusal_tokens.tsv`
at rc23-next 0e80f21, CC 2.6.1.11). **BREAKING** within 0.5.0: `Root::counted` gives the refusal NAME;
`Root::refusal` gives (name, detail), and `root::detail_of` maps a detail to its refusal. A malformed bundle is
`genesis_bundle_malformed` with the detail `version_prev_mismatch`, `family_key_id_changed` (a family mismatch was
`version_prev_mismatch`), `recovery_commitments_not_holders` or `recovery_changes_other_seat`; a recovery's
statement that does not count is `genesis_bundle_count_unmet` with `recovery_commitment_mismatch` or
`recovery_commitment_spent`. `further_prev_not_newest` is a detail of the malformed bundle too, as CIRISVerify returns
it (the Constitution's commit after rc23-next 0e80f21; re-pin the table at the tag). `root.json` carries each bundle's
refusal; plant `detail_as_name`.

**A join revives nothing** (the Constitution's N1 ruling, review-53's r115): a later bundle, a join included, that
seats a holder at a key RETIRED by a counted recovery or LEFT by a routine rotation (`RootBundle::rotates`, default
none) on any branch it names is Invalid, `genesis_bundle_malformed` with the detail `holder_key_retired`; the holder
comes back only under a new key. One carrying a recovery commitment spent on any branch concludes nothing,
`genesis_bundle_count_unmet` with `recovery_commitment_spent`. Plants `retired_reseat_allowed`,
`spent_on_branch_unread`. `check_verify_join.py` replays CIRISVerify's `genesis_join_v1.json` (pinned by sha256) as a
differential, in `check.sh`: 41 of 46 cases agree, the other five of the wire alone.

**Every later bundle is signed by each holder it adds, and each holder whose recovery commitment it changes** (CC
2.6.1.11, "How a bundle is counted"; CIRISVerify enforces it). **An answer changes:** a later bundle adding a holder,
or changing a holder's commitment, without that holder's statement concludes nothing, `genesis_bundle_count_unmet`;
before, only a join needed them. `check_root.py`'s cases are re-signed mechanically (`resign`: each such holder signs
the bundle under the least key the rule allows; the cases about a holder that does not sign are left `bare`); plant
`added_signers_join_only`. **A predecessor not held** is the verdict Waiting, no longer `genesis_bundle_prev_not_valid`:
`Root::counted` gives `waiting` (no token in the table) and `Root::waits_on` names the predecessors.

**Owners from concluded rows only** (review-53's r116 K2, severe): a holder's keys are one voice only through a
CONCLUDED recovery or a CONCLUDED rotation its old key signs, read over a bundle's own past while it is counted (and
its own rotation where the old key signs it); afterwards, over every concluded bundle. A row that concludes nothing
(a junk `rotates` or `recovers`) merges no keys, so it cannot make one holder's signature satisfy another's
re-commitment and capture its seat. Cases K1, K2, K2', K2'' and K4 in `check_root.py`; plant `owner_any_row`, and a
crate plant. **A bounded settler adds nobody** (the Constitution's ruling): it states nothing of its own and names
which contested sibling stands, whose added holders consented by signing it, so the added-holder rule does not read
it; it needs exactly its own count, a strict majority of the contested head's holders with a say there. A settler
toward s0 by h3 alone, without X, settles; plant `settler_signs_for_added`, and a crate plant. `counted` requires
every predecessor counted (so a retired or left key, read over a predecessor's line, comes only from counted rows). A
rotation is read one way everywhere (K5): `rotates` counts only where its old key signs the bundle, for the owner map and
for the keys left alike, so a majority's removal that declares a rotation without the old key's statement leaves no
key, and the holder stays re-seatable. Case K5; plant `rotation_unsigned_leaves`, and a crate plant.

**Who else signs a join; behind exactly; a thumbprint anchor matching two** (CIRISVerify's per-bundle read, the
Constitution's readings 1 and 3), both languages. A join is counted only where, besides each predecessor's
majority, a holder no named predecessor seats signs it under its own key, and a holder whose recovery commitment in
the join differs from one a predecessor seating it carries signs it under a key some predecessor seats it at (not
a retired one): after a recovery on one branch, the join carries the recovered holder's voice
(`Root::join_signers`). A recovery is `recovery_behind_head` exactly where it is `behind` a bundle its holder signed:
a sibling on the same predecessor is a fork, both valid. Under a thumbprint anchor, two first bundles matching the
holders give neither (`Root::first`). **Answers change:** a join adding a holder, or changing a commitment, without
that holder's voice concludes nothing (`check_root.py`'s settling bundle now carries h3's voice, the two-recoveries
join h3b's); RJ0's recovery beside its holder's own b1 now concludes, a reader holding both lines is at b0 until a
join names both, and that join (jx) settles them. Cases for retired and left keys; plants `join_signers_unread`,
`recovery_behind_sibling`, `thumbs_pick_first`.

**One target per counted end** (the Constitution's ruling on review-54's multi-target hole). A counted removal naming
more than one target concludes nothing; the target is not counted over and is no voice, and the floor of two stands.
Several removals are several rows, each judged alone at its head. The same for a recall (one holder), a duty
withdrawal (one holder, one duty seat) and a demotion (one founder). Under `quorum:2/n` two voices remove any one
member: that is the declared protocol.

**Open admission cut** (Eric, for 1.0; the Constitution's rc23 at 76965eb, policy pin a304b485). **BREAKING**:
`seat::Policy::SelfAdmit`, `seat::RoomProtocol::SelfAdmit`, `RoomProtocol::states` and `SeatLaw::community_floor` are
removed. A public room is an ordinary invitation-only community anyone may read; membership comes only by
`community_invite`, whose base is now `standing` (a vouch counts the full roster). A record declaring
`open:self_admit` names no protocol (a word outside the set). With `unstated` gone from the sheet, the reading of
`&` where a protocol states no rule has no user and is gone: a change of the record meets the protocol in force and
`default_standing`, a family's under its founder_only part as before. A self-admission was the one head a single key
wrote, so the heads rules' H3 (no read-through of an authored head) is retired with it. And no key admits itself under
every count: a key an offer seats, a member re-seated in another role included, is no voice of it (both languages).
**CC 2.7.7 rule 5 reads every counted act** (ruling B of the superseded-version read, persist's item 13 (b), R2:
the Constitution reads rule 4 and the paragraph after it as about the removed key's rows, whatever the row does).
A voice of a key concurrent with a counted removal of that key is not in force from the head the removal names, on
any counted act over the group's voices (an admission, a conferral, a change of the record), not only on another
removal. The removals are read first, as before (each needing a voice the other ends: contested, neither counts;
one-sided: the dependent one falls); every other counted act is then read against the removals in force. Only a
removal that counts, is not void for the reader (the cut, S'', the line) and is not itself contested takes a voice
away; one that has the act in its past takes nothing (the voice counted before the end), nor does one at a newer
head than the act's (the key stood at the act's head). An election's seating (C1 to C5) and a lift (its own base)
are not read here. **An answer changes:** a counted act that needs the voice of a key removed concurrently, at or
after the act's head, no longer stands. **The edge:** a counted act and a concurrent removal of a voice it needs do
not both stand; the remedy is to sign the act again forward, by voices seated at the newer head. Cases in
`check_count_heads.py` (rule 5, every act; among them the settled pair: a count naming both rows of a contested pair
that removes one member judges an act counting on that member's voice like any removal, by its heads, and the
contested rows never reach the act) and one in `check_duty_seats.py` (the fold's own case, now that rule 5
reaches the old one); plants `contested_unseats_only` and `contested_takes_voice`, in both languages.

**The lift's base: the persons at both heads** (the lift follow-up, after the head rules). A lift (a re-seating
citing a moderator's lone removal of an agent's key) names the newest counted changes in its own past (H4, no
exemption) and is counted over the persons seated at BOTH the removal's head and its own heads, the removal's
author apart; the removed key still must have held its `agent` seat at the removal's head. **An answer changes:**
a member admitted after the removal is no voice of the lift and not counted over, so a room that grows after a
removal cannot pack its lift (a room of two that grew lifts nothing: its base is one person, under the floor of two;
the room's own count can admit the key again); a member removed since is out of it, and one removed and re-admitted
is in it. Seven cases in `check_agent_removal.py`; plants `lift_base_lift_head` and `lift_base_removal_head` in
both languages.

**One line across the models: the end of a conferral reads the sibling-safe line** (the ruling of 2026-11-27, ruling
A of the superseded-bundle read, persist's item 13). `conferral::answers`'s `end_void.line` now voids an end for a
reader only where the head the end names is strictly in the past of a head the acknowledged one extends, as the
seat model's line does. An end at the head an acknowledged version directly extends is its sibling and stands.
**An answer changes:** an end at G0, read by a reader that acknowledged G1 (G1 extending G0), was void for it and
now stands (`conferral_two.json`: "(d) reader at the later"; `conferral_end.json`: `end_sibling_for_reader`; the
strictly-behind case is now `end_old_fork_for_reader` with a third head). The TLA spec's end line drops its
acknowledgement clause (its two heads have no strictly-behind end). Plants `line_not_sibling_safe` (the reference)
and one in the crate.
**One agent recognition** (both languages). An AI agent's key is recognised by its agent seat over any room or by its
agent registration (a `registered` offer whose `agent_registration` says so), whatever scope it was admitted under,
through one reading (`seat.agent_keys` / `registered_agents`; Rust: `registered_agents`, read by Seats' duty reading,
the person map's agents and every count's base). A registered agent admitted as a member is no voice and in no
count's base. Cases in `check_key_person.py`; plants `agent_by_seat_only` (and two crate plants).

**The r75 attack's fixes** (review-58 on e9672d8), each a case and a plant, in both languages:
- An agent's owner: the owner seat is held only by the owner's own signature (the seat walk's live owner seat, as
  for a node's binding); the duty is TIED to the binding, which must be in the conferral's own past, so a new
  binding (a sock owner) revives no old conferral and the end of the one it stands on ends it for good; an agent is
  recognised by its agent registration (`SeatRow::agent_registration`, new, default `false`) or its agent seat, so
  one admitted as a member still needs its owner.
- No lone act lifts or reverses itself by its own target: the key withheld never releases its own withhold, and a
  content's author never reconsiders its takedown.
- `is_founder` reads at the newest counted changes in the row's own past, never at the heads it states.
- Targets are the room's: a takedown's content row is of the room it acts in, and a marker's or verdict's key is
  seated over the room at the act's heads.
- The countersign: the overseers are read in the act's own past (the crate now as the model), and by the end rule
  an overseer's lay-down or removal not having the countersign in its past cuts it.
- A root grant's seat is re-read at the reader: held only while the grant resolves in the reader's root view now.
- The lift at both heads (ported from the lift lane, 2f9b46f): counted over the members at both the act's head and
  the lift's, so members admitted after the act cannot carry it.

**Officers counted by person** (key-person merged; ruled on CIRISConstitution#224, as every count). An affiliation's
officers are read through `seat::Persons`: two keys of one person in the roster are one officer, so a one-officer body
stays one-officer whatever devices sign, and another key of the officer's own person on its act is the officer
itself, no countersign (even where the record names that key its official). Edge (c) of item 8 is closed for keys a
shared roster links; keys one person keeps unlinked are, as for every count, two persons.

**G15 native, and exactly one cite (r98).** A countersign is the outside key's own voice on the act's row, not a
separate row: `SeatKind::Countersign` is removed (**BREAKING**), and a one-officer affiliation's act is decided where
an eligible outside voice (the designated official, or a review holder of `overseen_by`, read in the act's own past)
is among its own signers, with no end of that voice's overseer seat concurrent with the act. An ineligible outside
voice on the act refuses it. The decision and its countersign are one row, so a later withdrawal naming the act has
both in its past. A reconsideration, a lift (and any row read by `cites`) names exactly one row: a row whose cites are
not exactly one names nothing, and `act_in_force` reads the same one cite the act's own rule validated.

**The Constitution's G23, G24: a reconsideration and a lift cite; G21: a release supersedes.** A reconsideration
names its takedown notice, and a lift the act it lifts (a lone act, or a lone removal), by `SeatRow::cites()` (new,
default none: the wire's `refs.also.cites`), replacing the provisional `of()` and a lift's `content()`. A quarantine
release is no citation (G21 as re-ruled): it is the withholding holder's `supersedes` of its own withhold, named by
`SeatRow::target()` (its key read from the withhold); only the holder that withheld releases it, and another holder's
release concludes nothing (its routes are the members' lift or a review). A release is an END of its withhold, not a standing act: it is read by the one end reading (an end, once in a row's past, is never revived; an end concurrent with it cuts it, rule 4), not by the E rules a standing lone act is read by, so it stands after its author's later lay-down and a concurrent lay-down cuts it (review-58's n1). A takedown notice still names its content
row by `of()`, and a reconsideration keeps its `outcome`.

**r81 B2 at the roster (the r87 attack): a lone conferral concurrent with the grown body's counted act is re-counted
in Seats.** A lone holder's own conferral of a duty, concurrent with a counted act of conf `group` over the room by the
grown body (or the acceptance completing one, or the countersign deciding one), is re-counted over its own past with
that growth and their pasts; where its signer is no more the lone holder there, it seats nothing, and every row built
on it is void with it (so a withdrawal resting on it removes nobody). A holder's own concurrent lone conferrals stay
one batch. The trust path may read this answer instead of its own re-count.

**Item 8, ruled by the Constitution: a one-officer affiliation's every counted act but an admission needs the
countersign.** While an affiliation has one officer, admitting a member is its only act that needs none. The four
acts against a member, an officer's appointment or removal, a change of the record (the official, `overseen_by`, the
protocol, the licence classes), a license seat's conferral or withdrawal, and a dissolution each conclude as a
proposal: until a countersign naming it counts, it seats, cuts and declares nothing for the reader, and a later row's
past reads the record without it. An officer's own lay-down needs none (the last one's dissolves the body). The
countersigner of a change of the official is the official it replaces (read in the change's own past) or a review
holder of `overseen_by`, so an official refusing its replacement is replaced only through the overseer. A countersign
in the past of an act's heads is read at those heads, so an appointment decided there seats its officer. Edges, each
a case: a one-officer body with no official and no `overseen_by` can admit and do nothing else; r75 c1 (the one
officer appoints a sock officer and the two remove a member) is refused, the appointment itself being a proposal.
`protocol_record`, `protocol_of` and `declared_count` take the law and the cut spec (a change's in-force reading asks
for the officers). Two officer keys one person keeps unlinked, in no shared roster, are seen by no rule (as for every
count); officers are counted by person (below). An onward trust edge (`delegates_to`) on behalf of
a one-officer affiliation is its counted act too: a countersign may name it (`SeatRow::edge_body`, new, default
`None`: the group a `delegates_to` row speaks for, or a `licensure` row's authority, so the body's own licence is such an act too), and `edges_of` walks it only where `seat::countersigned` (new, the
one reading trust_rows takes) holds: countersigned, with no concurrent withdrawal of it by its signer (rule 4) and no
overseer cut. An act naming no heads (an edge) has its officers read at the newest counted changes in its past.

**A delegation chain from a root grant** (the cross-object rest 5; the lead's shape). The seat a root grant gives is
an offer of `Conf::Root`, naming the grant (`SeatRow::bundle`), of the grant's duty, over the room the grant names,
to and signed by the key the grant names. It stands while the grant resolves at the reader of the root view
(`RootView::seat_grant`: its voices a strict majority of the holders in force, the scope in force carrying the duty):
a grant the holders' growth has let lapse ends it, and a reader the grant does not resolve for holds none. With no
root read it seats nothing. The onward gate of a chain from it reads the charter in force at that reader
(`RootView::sub_delegation`) and is closed with no root read; the row's own `sub` mark is not read for such a chain
(chains from any other seat keep it). **BREAKING**: `Conf::Root` (a new variant); `RootView::seat_grant` (new, with a
default); `RootGrant::Word` must be `AsRef<str>`. The root seat is read by THE ONE authority gate
(`authority_gate`, the charter lane's): a seat of a group's authority is its authority body's act, and the one
other path is a resolving root grant whose scope carries the duty. Ten cases in `check_delegation.py`
(ROOT_CASES; a declared duty among them, and the reader's monotone line: a grant on a bundle one reader's line holds
void seats nothing for it and seats for a reader whose line holds the bundle), in a new fixture `root_chains.json` replayed by `tests/root.rs`; plants
`root_gate_unread`, `root_seat_unchecked`, `root_seat_any_duty`, `root_through_lone_gate`, with crate twins.

**A duty holder's lone acts against a key or content, and their ways back** (CC 4.5.4 (iii), CC 4.5.5, CC 3.1.9.2,
CC 4.4.3.12; the Constitution's 2b, with its registered family names). Three acts: a quarantine marker
(`quarantine:{state}`: `withhold`, or `release` naming the withhold it lifts) of a KEY and a slashing verdict
(`slashing:{outcome}`: `proven_rogue` or `not_proven`) about a KEY, both under the `slash` duty (there is no
quarantine duty); a takedown notice (`takedown_notice:{basis}`, the legal basis an opaque word) of a CONTENT row
under `takedown`. The family parameter is the kind's suffix (`SeatRow::family_param`), never a separate field. In a community none
is counted: each is one duty holder's signature at the newest counted changes in its past, and in force by the end
rule (the lone removal's, read for the act's duty: the signer's standing live, or another holder's receipt keeping
it). One way back for all three: the members' lift (`moderation_overturn`, an offer of scope `act` naming the act and
the objections in the overturn window the act opens), counted over the members seated at both the act's head and the
lift's, the author apart, a strict majority, floor two. A takedown has a second: a concluded `reconsideration:{grounds}`
(grounds `new_evidence`, `procedural_error`, `quorum_compromise`) with the row member outcome `reversed` naming it, a
`review` holder's lone act; `partial` and `upheld` fell no notice on one content row. The member a release, a notice
and a reconsideration name their target by (`of`) is PROVISIONAL, read in one place. A withhold outranks a release whatever their instants:
only a release that names it lifts it; the marker plane never withholds itself. A verdict fires only on a proven
ground. In an affiliation each act is the body's, over its officers; with one officer it is decided only by a
countersign naming it. New: `seat::act_in_force`, `seat::lone_act_duty`. **BREAKING**: `SeatKind::Quarantine`,
`SeatKind::Slashing`, `SeatKind::TakedownNotice`, `SeatKind::Reconsideration` (new variants, the families);
`SeatRow::family_param`, `SeatRow::outcome` (a reconsideration's), `SeatRow::target_key` (new, default `None`). The table's affiliation rows for the three acts are
held in code (`PENDING_AFFILIATION_ACTS`) until rc23-next has them. 31 cases in `check_lone_acts.py`, in the `seat`
fixture (`in_force`); eight plants, with crate twins.

**An affiliation's officers** (CC 4.4.3.12, the Constitution's ruling on officers). An officer is a member whose seat
carries `role: officer` (`seat::OFFICER`, a canonical member role): the founding record's signers it lists with that
role (a `duty_holders` entry `officer`) are the first officers; after founding an officer is seated as a family's
founder is, by an appointment carrying the role (or a promotion, an offer of scope `officer`), counted by the
officers under the protocol, with the appointee's own acceptance. Taking the role away counts as a removal; an officer
lays it down by its own withdrawal naming the scope. An affiliation's BODY for every counted act is its officers
under its declared protocol (appointment, removal, record change, dissolution, license-seat conferral, an onward
trust edge); members with role `member` or none are subjects and no voice (a charter granting a vote: a gap, none
built). The one-seat rule of the countersign reads on officers. An affiliation with NO officer is DISSOLVED at that
point, not locked, and has no election: every seat over it ends. One source of the body rule: `Seats::authority_body`
and `Seats::protocol_body` (Python `seat.authority_body`, `seat.protocol_body`), read by `trust_rows`. **An answer
changes:** an affiliation's appointed member is no voice of its record change, its edge or its licence; an
affiliation founded with no officer is dissolved; the charter and trust-rows cases are restated over officers. Plants
`officer_from_founders`, `affiliation_body_members`, `no_officer_locks`, with crate twins; six crate plants retargeted.

**An agent's duty rests on its owner's signature** (CC 4.5.4, "An agent's key MAY hold a duty, by its own statement and
its owner's signature"; the cross-object rest (2)). A duty seat of an agent's key (a key holding an `agent` seat over
the room) stands only where the one live owner of that key (its `owner` seat over the key's own roster) signed the
seating, by an owner-binding in the signed row's past: carried either way (the Constitution's answer), the owner
cosigning the conferral row, or the owner cosigning the agent's own acceptance of it (a row that only cites the
binding is no signature; plant `owner_acceptance_unread`), and only while that binding stands for the reader: the
owner's revocation stops the seat (it has the binding in its past), and two owners are none (CC 3.2). **An answer
changes:** a duty conferred on an agent with no owner's signature seats nothing. Five cases in `check_agent_seat.py`,
and its worlds now carry the agent's owner-binding; plants `agent_duty_owner_unread` and `agent_owner_end_unread`,
and two crate plants (no owner asked; two owners read as one).

**The countersign of a one-seat affiliation's removal** (CC 4.4.3.12; the Constitution's
formal/affiliation/Affiliation.lean, its `admitted` and `validCountersign`, as the reference). A removal of a member of
an affiliation is no longer undecided. The deciding seats are its officers (below). The body's own signature is every
voice a deciding seat, at least one. With ONE deciding seat the removal concludes as a PROPOSAL (CC 4.5.5's
reconsideration path) and is in force only where a countersign naming it counts for the reader: a countersign row by
the designated official or by a review holder of the overseeing body (its `review` seat over that body), both read in
the removal's own past, outside the deciding seat. No window: it waits. The acting seat's withdrawal of the removal
clears it (rule 4: a countersign with the withdrawal in its past concludes nothing; a withdrawal concurrent with the
countersign counts at its own head and the countersign is out of force from there, so nothing is decided; a
withdrawal with the countersign in its past is a new act and undoes no decision). With two or more seats the removal decides on two
voices at least, the member removed apart (CC 4.5.13). "Outside the seat" is asked of keys: of persons once room-keys
gives key to person (a TODO). **BREAKING**: `SeatKind::Countersign` (a new variant); `SeatRow::official` and
`SeatRow::overseen_by` (new, default `None`; the record member `overseen_by`, the Constitution's ruled name: optional,
one group id, the overseeing body's community_key_id, changed like any record member; absent, only the designated
official countersigns); `seat::affiliation_removal` returns `bool` (the shape), no reason; `charter.json` has no `undecided`
cases. 14 cases in `check_charter.py` (COUNTERSIGN), in the `seat` fixture; plants `countersign_unread`,
`countersign_inside_seat`, `official_at_founding`, `overseers_unread`, `withdrawal_clears_unread`, `two_voices_unread`,
with crate twins; `affiliation_removal_passes` and its crate twin retired with the undecided reading.

**New: `seat::is_founder`** (persist's gap list). Who is a founder of a family or an infrastructure community at a
row, by the reading a count uses: the `founder` seats over the object at the heads the row names, or for a row naming
none at the newest counted changes over the object in its past (the founding row where there is none); persons only;
read with every withdrawal in the row's past, so a key whose own leaving is there is no founder, and a family's founder
role ends with any leaving. `false` for any other object and at the founding row itself (it has no past). Ten cases in
`check_acts.py` (FOUNDERS), recorded in the `seat` fixture (`founder`); plants `founder_at_tips` and
`founder_leavings_unread`, and a crate plant.

**review-54's DRY audit on the trust walk** (both languages): the trust path reads the seat model's own functions where
the copies disagreed on a verdict.
- A counted row's discounted voice is re-counted by `seat::still_met` (new; `count_met` with voices voided, the read
  `contested_out` already takes), so the count reads the seat model's voices path (`seat::voices`: its signatures and
  the cosign rows it names, the persons counted, the agents apart). A licence's quorum and an edge's authority set read
  `seat::voices` too.
- Ends are read through `seat::ended_seats` (new; the owned form of the seat rule's `ends_of`), and an unseat the
  reader's seats hold out of force or contested (`Seats::dropped`, new) ends nothing.
- Answers that moved: a removal rule 5 holds contested out no longer cuts a conferral beside it; a voice given by a
  cosign row is now a voice an end discounts.

**The r87 attack on the trust walk** (both languages): for a COUNTED row an end discounts the ended key's voice and
re-counts over the voices left, cutting the row only where the count then fails (as rule 5's contest drops voices); a
single key's own row (its own offer, an edge, its licence) is cut as before. A backdated resignation no longer voids
a counted act that holds without it. A one-officer affiliation's OWN licence (its quorum's) is a counted act of the
body and needs the countersign: `seat::countersigned`, read over the reader's rows (C2c).

**The r81 attack on the trust walk, closed** (both languages; every attack a case, each fix a plant):
- A key's loss of a standing is read over the judged rows with EVERY end of its seats over the object taken out, and
  every row that has one of them in its past: a second end of the same seat cannot cancel the first's cut, and a
  later re-seat does not mask the cut of a vote concurrent with the end (a vote after the re-seat stands).
- A lone conferral is batched only with the same signer's other lone conferrals, and re-counted against every other
  growth or counted act of the body the reader holds and it does not have in its past.
- What rests on a row this lane cuts is the seat model's to void (built on; a regrown lone conferral seats nothing,
  `regrown_fails`): the lane's own wider built-on cut is retired.

**The r80 attack on the trust walk, closed** (both languages; every attack a case, each fix a plant):
- A holder's own concurrent lone duty conferrals are one batch, as the tips fold reads them: they are not growth
  against each other, so neither voids the other, nor what is built on both (F4e, F4g).
- An end is keyed by every STANDING its key loses by it, whatever scope its target names: a resignation ends the
  duties a lone conferral gave, a withdrawn appointment the officer role it carried (F1, F2).
- Whether the key still holds a standing is read over the JUDGED rows (the judged row's past, the ends the reader holds
  and their pasts), not the end's own past: a seat gained beside a partial lay-down keeps the holder (F3).

**The r77 attack on the trust walk, closed** (both languages; every attack a case, each fix a plant):
- A licence's instant is bounded below by its OWN past alone: the reader's ends cut, and never set the lower bound
  (an unrelated late-dated row no longer voids it).
- Body growth is a counted change, not an end, and is read over the rows the reader HOLDS, as the tips fold re-counts
  a lone duty conferral: an authority act (an edge, a license or officer seat, an own licence) concurrent with a
  change of its body the reader holds is counted over the body at the newest changes the reader holds; an act the
  growth has in its past stands. The reader's acknowledged line is kept beside it (an act behind it concludes nothing
  for that reader). The residual narrows to a reader that holds none of the body's newer changes: it cannot know.
- Ends are keyed by (key, object, SCOPE): an end cuts only rows whose standing rests on the scope it ends, and only
  where the key holds that standing no more (a lay-down of `review` leaves the holder's `moderate` acts).
- Every edge carries a term (CC 4.4.3.12): an edge stating none is not walked. Edge terms are read only at the
  caller's `now`; with no `now` no edge is walked (never at the licence's own instant). `edges_of` and `standing`
  take the reader's key. **Caller duty:** pass `now`.

**The r73 attack on the trust walk, closed** (both languages; every attack a case in `check_trust_rows.py`, each fix a
plant):
- One gate (`seat.authority_gate`, the seat rule's `authority_gate`): a single key's offer (own or under a seat) of an
  officer, license or duty seat over a group is an act of its authority body, concluded only where its signer alone
  is that body, whether or not the founding row names holders. A locked or dissolved group signs nothing, and a
  founding signer's own offer no longer revives it.
- The end rule, one read for every path (the emitter, the quorum, the seat, the edge: `ended_for_reader`): an end
  cuts every row of what it ends that is not in its past. A licence's or an edge's existence is judged over its own
  past, every end there cutting the rows concurrent with it; then every end the reader holds (a key's eviction, an
  unseat, a lay-down and so the lock, an edge's withdrawal, an amendment of the record) is read over the reader's rows.
  A licence that stood and is cut so is `licensure_link_withdrawn` (`licensure_authority_locked` where the end locks
  its community). An amendment of the record cuts nothing: a licence that fails only under a concurrent amendment is
  judged under it, `licensure_delegator_not_authority`.
- Terms: a licence under a term-bearing seat that states no instant meets no term (`Seats::stands_within`, new); a
  licence stating an instant earlier than a row it cites is `licensure_instant_before_its_past`; an acceptance edge's
  own term (`asserted_at`, `valid_until`) is read at the caller's instant or the licence's (`trust_rows::edges_of`
  takes it). An edge or a license seat from before a lock stands until its term ends or it is withdrawn: a locked
  group signs no NEW edge, confers no new seat and issues no licence of its own.
- The gate reaches founding too: a founding record's first officers and holders are the founding signers' joint act
  only, and give no key a lone path later.
- **Named residual (the term):** within its term a licence's instant is its holder's word, bounded below by the
  latest instant in its own past. So a holder whose term has run can sign a licence dated inside the term, as long as
  nothing later-dated is in its past. **Caller duty beside it:** a node honours a licence under a term that has ended
  by its own clock only where the licence is in the past of a row the node already held when the term ended, or of a
  row by a key in its trust set that it held then. A licence first seen after the term's end with no such anchor is
  not honoured (ADOPTING).

**The reader's trust walk from rows, and the issuer's standing** (CC 4.4.3.34, CC 4.5.4, with the Constitution's
rulings (a) to (d) of 2026-11-27; `trust_rows.py`, `check_trust_rows.py`; fixture `trust_rows.json`). Whether a reader
honours a licence is read from rows alone: `trust_rows::read_licence` is the only public path, and no caller supplies
edges. **BREAKING**: `trust::honours`, `trust::EdgeIndex::honours` and `charter::read_licence` (with `Untrusted`) are
removed; `trust::reaches` and `EdgeIndex::reaches` stay as the walk. New: the module `trust_rows` (`TrustRow`,
`edges_of`, `refusal`, `standing`, `read_licence`, `Unhonoured`, `BEARS`, `DEPTH_OUT_OF_RANGE`, `NOT_AUTHORITY`,
`LINK_WITHDRAWN`), `seat::Act::Accept`, `seat::ScopeClass::TrustEdge`, `Seats::spec`.
- An acceptance edge is a `delegates_to` row bearing `trust:accepts:v1`, with `trust_classes` and `trust_depth`, its
  owner its signer or the authority it speaks for (`on_behalf`).
- (a) An edge is its owner's where its signatures are the owner's authority set over the edge's own past: for a person,
  the key or a live key of its roster; for a community, CC 4.5.4's `authority_set(C)`, counted as `duty_confer` (a
  strict majority of all its live duty holders, never fewer than two where there are two or more, or a lone holder),
  by the acts row `accept / trust_edge / community`, which the model holds in
  `seat.PENDING_ACTS` until rc23-next has it.
- (c) `trust_depth` absent reads as 0; 0 to 5 is admitted; any other is refused (`trust_accepts_depth_out_of_range`).
- The four readings ruled: a community's own licence is counted under its DECLARED `consensus_protocol`
  (`seat::declared_count`); there is no members' fallback, and a community with no live duty holder is locked
  (CC 4.5.4 (v): no onward edge, no license seat conferred, its quorum's licence `licensure_authority_locked`); any
  live key of a person's roster is the person; a license seat over a community is conferred and
  withdrawn by its duty holders' count (`seat_confer` / `seat_withdraw` of scope `license`, `ScopeClass::License`,
  rows held in `seat.PENDING_ACTS`), and its holder is no duty holder.
- A locked community's quorum licence concludes nothing in the fold, its reason `licensure_authority_locked` (never a
  refusal). A license seat conferred before the lock stands, and its holder keeps issuing while the seat's term (its
  seating offer's own instants) covers the licence's; after it, testimony. New: `Seats::stands_at_instant`. An
  affiliation is never locked; its license seat is its body's act under its declared protocol (`seat_confer` /
  `seat_withdraw` / `license` / `affiliation` -> `cosigned_act`, held in `seat.PENDING_ACTS`; the body its officers once
  that lands, its members until then).
- On the officer body (`Seats::authority_body`, `Seats::protocol_body`): an affiliation's onward edge is its
  officers' act under its declared protocol (`accept / trust_edge / affiliation -> cosigned_act`, held in
  `seat.PENDING_ACTS`); a dissolved authority's own edges end with its record, so no walk hops through it; and a
  licence whose authority is dissolved stands, its authority judged at issuance, and reads `lapsed` for every later
  use (`Unhonoured::Lapsed`; CC 4.4.3.12, "What stands after dissolution"). The issuance judgement comes first, over
  the licence's own past: one with no standing there stays testimony, and one of a class the record did not declare
  then never stood and reads `licence_class_not_trusted`.
- (b) A licence is the authority's act where, over its own past, its emitter's key is the authority, or holds a
  `license` seat over it (a delegation chain resolving to it), or, for a community, the licence is cosigned by its
  quorum under its declared protocol. Any other is testimony: `licensure_delegator_not_authority`.
- (d) By ancestry: a withdrawal of a link in the issuance's past stops it; one concurrent with it holds it out of force
  for a reader holding the withdrawal (`licensure_link_withdrawn`); one after it reaches nothing back. An edge is ended
  by a withdrawal its owner's authority set signs; the reader's own removal of its edge revokes at once.

**Charter coverage for licensing authorities** (CC 3.4.7; CC 4.4.3.12, 4.4.3.34, with the Constitution's answers of
2026-11-27), both languages, with cases and planted breaks (`charter.py`, `check_charter.py`; fixture
`charter.json`). Whether an authority's charter declares a class is read from rows, not asked of the caller.
**BREAKING**: `trust::Accepts::classes` is `Option<Vec<C>>` (`None`: `trust_classes` absent); the
walk's class bound is `Ord`. New: `trust::Charters` (per authority, the classes declared; `meet` intersects a charter
supplied from elsewhere, such as the trust root's scope), `trust::Accepts::refusal` and `trust::CLASSES_MALFORMED`,
the module `charter` (`declared`, `charters`, `CHARTER_KINDS`; each takes the caller's
instant, `R: Dated`), `seat::affiliation_removal`, `SeatRow::licence_classes` ((class, legal_weight) pairs) and
`SeatRow::declared_cohort` (defaults `None`), and `Seats::law`.
- An affiliation is a community record whose `declared_cohort` is `affiliations` (`CommunityKind::Affiliation`).
  Charter coverage reads `licence_classes` from any community record (a community, an infrastructure community, an
  affiliation); a family's is none. Each class carries its `legal_weight`.
- The charter is read over the rows the reader holds, never at a licence's own instant: a class a later amendment
  drops stops matching every licence of it.
- A version is a change of the record (the act `record_change`) that concludes under the record's protocol and counts
  for the reader; a change below the protocol leaves the charter as it was. A version is the whole record: one
  stating no classes declares none. Two version tips that differ declare the (class, legal_weight) pairs both list,
  until a version names both.
- An affiliation's acts are the acts table's (copied from the Constitution's `rc23-next` at `68eb8d1`): an
  appointment of a member (`cosigned_act`, the appointee's acceptance the second consent), a change of its record,
  its dissolution. A removal from an affiliation is undecided (`affiliation_remove_member_undecided`): the outside
  countersign of CC 4.4.3.12 is not read, so the seat rule concludes nothing for it.
- A dissolved group declares nothing (a concluded dissolution, or the lapse of its last seat); a record version's own
  stated end (`dissolves_at`, read as `Dated::valid_until`) is read against the caller's instant where one is given.
- `trust_classes` absent admits every declared class; a present list must be non-empty, sorted and name no class
  twice, else the edge is refused at admission (`trust_accepts_classes_malformed`) and the walk reads it as no edge.
- A licence of a class the charter does not declare is admitted as a row and honoured by no reader
  (`licence_class_not_trusted`); a class the reader's walk does not reach is `authority_not_reached`.

**The trust root's fork fold** (persist's item 15; CC 3.2 T6, CC 2.7.8), both languages: `root` (`models/trust_root`),
with cases and planted breaks, replayed by `tests/root.rs` from `root.json`.
- Rule 6 reaches every count at the head (the ruling of 2026-11-27): a double signer at a head has no say there for a
  reader, for a grant resolving (`Root::no_say`) or a rule-3 bundle settling it; a halt (`RootGrant::halts`,
  `Root::halt_in_force`) still halts; at a later head it counts as any holder.
  It follows that a double signer has no say in a halt's confirmation count either (a count at that head); the
  halt's own path is the Constitution's model and is not built here.
- A reader's acknowledgements are rows with their own pasts (r76 q4; BREAKING: `Reader::after`, None for one
  chain): each is judged over its own causal past, two concurrent rows (a person's two devices) each without the
  other, and the line is drawn over their union; a row closes nothing on the line a row concurrent with it
  settled onto. Two devices that disagree stall at the fork point (rules 5, 6 and 3 decide over what is held),
  never by depth.
- Considered and rejected (r78 q4): union voiding, a bundle behind ANY of the person's settled acknowledgements
  void whatever their concurrency (`models/trust_root/proto_union_voiding.py`, `root.UNION_VOIDING`, off). It
  decides by depth: one device at b2 and the other at the attacker's t (t1, t, one bundle deeper) puts the reader
  on t, the attacker's key in force.
- The bounded settler (the ruling on the genesis stall, r76 ST1; `RootBundle::settles`, defaulted;
  `Root::bounded_settler`): a settler at a head that names one contested sibling there as the one that stands, and
  states nothing of its own (its holders, seats, charter and recovery commitments are that sibling's), is counted over
  the head's holders who have a say there, rule 6's double signers out of the base for this one count, by strict
  majority of them. Each sibling it can choose was already signed by a strict majority, so the reduced base only
  decides which majority-signed bundle stands, and a holder cannot be made a double signer against its will. A
  settler stating anything else is counted over the full base, as any bundle is. Edges: every holder double-signed,
  an empty base, nothing settles and the reader re-roots; the holders with a say split evenly, nothing settles; a
  lone holder with a say settles alone, choosing only between majority-signed bundles. A settler is no head of its
  own: the reader is at the sibling it names.
- Settler equivocation (rule 6 read over settlers): a holder that signs two settlers at one head naming different
  siblings has no say in settling that head; both its settler signatures count for nothing.
- The fork-point residual (r81), stated: "At a fork point the honest line's removals are not yet in force, so the
  holders it removed keep a say there. With one turncoat (a double signer of the bare-majority step), they can force
  a split among those with a say, and hold a reader whose devices saw both sides at the fork point, where it reads
  them as holders and they can halt it. The exit is re-rooting, or one of them signing the honest settler." A
  bounded settler is closed by the reader's line exactly when the sibling it names is one that line holds void:
  it rescues a stalled reader (whose line holds both sides) and never overturns a reader that already settled past
  the contest.
- The per-device cost (r82), stated: "The settler's protection is per device, not per person: if one of a person's
  devices settled past a contest while another concurrently acknowledged the other side, the person is stalled at
  the fork point, and a say-majority there (which can include holders the honest line removed, plus one of its own
  signers turning) can decide it the other way, overturning the settled device."
- The halt residual, stated: holders a later line removed can halt a reader that has not yet settled onto that line.
- A root is the lineage of a genesis bundle (`RootBundle`, a signed object the store presents with its statements
  checked). The first bundle is counted over every holder it lists, a later one over a strict majority of its
  predecessor's live holders, a join (two predecessors) over those common to them. An iat that disagrees is Invalid
  on its own; a key revoked with no bound leaves the live holders and unmakes nothing (the first bundle's count
  stands); a statement after a key's bound does not count. A holder's own key recovery concludes on its recovery key
  alone, changing only its own seat; a spent commitment concludes nothing, and two recoveries of one seat, neither
  in the other's past, are contested (its causal form). Version and family are consistency checks, never ranked. S''
  and T apply to a forked bundle as to a roster change.
- Several tips' holders and seats are the guarded fold; tips whose charters differ (the whole charter, one value)
  do not fold, and the holders and seats are those common to them until a bundle names both. Two joins of the same
  tips under different charters are contested: neither stands, a reader keeps the tips they tried to join, and a
  bundle naming every one settles them, counted over those tips' common holders. Two successors of one bundle, and
  joins under one charter, fold as tips.
- The bundles in force are per reader (`Reader`: its anchor, else `genesis_bundle_not_anchored`, and its
  acknowledgements). A root grant (`RootGrant`, a row of the root's lane with the acceptance edges) exists where it
  is counted at a strict majority over the live holders of the bundles it names, under charters carrying its duty,
  naming the newest bundles in its signers' own past: the bundles named by rows in the grant's causal past (an
  acceptance edge's attached_head_digest, an earlier grant's bundles). It resolves for a reader only while every voice
  it holds (its issuance and the cosignatures of it held since, `RootGrant::cosigns`) is a strict majority of ALL
  the holders in force at that reader (same key, live: a voice under a retired key is no voice; a recovered holder
  cosigns again under its new key), and the scope in force there carries the duty. The cost: a grant lapses when its
  voices stop being a strict majority of the holders in force, whether by signers leaving or holders being added,
  and resolves again once enough present holders have cosigned it. `Root::sub_delegation` (and
  `RootView::sub_delegation`) answers whether the charter in force carries sub_delegation for the grant's duty. The reader's
  line is monotone: every bundle behind any bundle it acknowledged is void for it, an acknowledged one included,
  and every bundle built on one, a join included.
- A stalled recovery (`seat::recovery_verdict`) is judged against the root this node reads (`CutSpec::trust_root`,
  default none: undecided, as before; `root::RootReading` is the kernel's view, the store supplying only each key's
  identity type), by its six checks.
- The costs, stated: a recovery concurrent with an amend that changes the charter leaves the recovering holder no
  seat in force until a bundle names both tips (it gives a holder majority nothing it lacks: the same majority could
  remove that holder by an amend). **The residual, stated:** "a holder's statement over a sibling bundle is not ordered against its grant, so it is not read; a grant on one tip is judged by the rows in its own past". It can matter only where that holder's voice is the
  deciding one of an exact majority, and the statement over s2 and the grant on s1 are held evidence the other holders
  can cite when they name both tips.

**The lift's base: the persons at both heads** (the lift follow-up, after the head rules). A lift (a re-seating
citing a moderator's lone removal of an agent's key) names the newest counted changes in its own past (H4, no
exemption) and is counted over the persons seated at BOTH the removal's head and its own heads, the removal's
author apart; the removed key still must have held its `agent` seat at the removal's head. **An answer changes:**
a member admitted after the removal is no voice of the lift and not counted over, so a room that grows after a
removal cannot pack its lift (a room of two that grew lifts nothing: its base is one person, under the floor of two;
the room's own count can admit the key again); a member removed since is out of it, and one removed and re-admitted
is in it. Seven cases in `check_agent_removal.py`; plants `lift_base_lift_head` and `lift_base_removal_head` in
both languages.

**One line across the models: the end of a conferral reads the sibling-safe line** (the ruling of 2026-11-27, ruling
A of the superseded-bundle read, persist's item 13). `conferral::answers`'s `end_void.line` now voids an end for a
reader only where the head the end names is strictly in the past of a head the acknowledged one extends, as the
seat model's line does. An end at the head an acknowledged version directly extends is its sibling and stands.
**An answer changes:** an end at G0, read by a reader that acknowledged G1 (G1 extending G0), was void for it and
now stands (`conferral_two.json`: "(d) reader at the later"; `conferral_end.json`: `end_sibling_for_reader`; the
strictly-behind case is now `end_old_fork_for_reader` with a third head). The TLA spec's end line drops its
acknowledgement clause (its two heads have no strictly-behind end). Plants `line_not_sibling_safe` (the reference)
and one in the crate.
**The audience reads persons and owner bindings through the seat model** (review-54's DRY audit). The persons are
the seat model's one function: `audience::PersonsOf` (`voice`: `seat::Persons::voice`; `keys`: `seat::person_keys`),
Python `audience.Persons` / `persons_over` (`seat.rep_of`, `seat.person_keys`); the self row's audience, the copy
rule's same person (c.3) and narrower read it. **BREAKING** within the release: the audience functions take a
`&PersonsOf` for `person`. An owner binding is recognised by `seat::owner_binding(family, purpose)`, beside `Seats`,
which stays family-blind (a store's adapter presents the binding as an offer of scope `owner` over the key). No
answer moves; a key of two persons counts as no person (cases `self_row_of_a_key_of_no_person`,
`key_of_no_person_carries_nothing`).

**The family model pinned final at `rc23` `bd4337d`** (sha256 `9d49c2a7`): the Constitution's final commit. Every family
row is as at `d5d42bf`; only the manifest's `_meta` differs, so only the pin moves.

**The family model at `rc23-next` `d5d42bf`** (sha256 `94a6ac96`, provisional until `rc23`): all 189 placements are
from the text: 143 on the default, 46 pinned, none undecided; custody, duty, ownership and stream:head carry
`follows`. "Narrower" is over PERSONS (the Constitution's ruling): a row's audience is within the followed row's
where every person it holds is one the followed row holds (a duty at self by a member whose own device is off the
roster is within). `audience::place_in` places over another table, so the Undecided path stays tested over a
synthetic one. A follows row names the row it follows by its family's reference (the ruling G34,
`audience::FOLLOWS_REF`, `followed_of`): custody by `evidence_refs`, stream:head by its `sub`, ownership and duty by
`refs.also.cites`: `cites` is the general role, so the followed row is the one cited row of the right family (an
owner binding, `audience::OWNER_BINDING_FAMILIES`; a permission, `audience::PERMISSION_FAMILIES`, both derived from
the confers cells), read from the row set; none gives `follows_not_named`, several of that family
`follows_ambiguous`, and cited rows of other families are not read. **BREAKING** within the release:
`AudienceRow::follows` is gone; `evidence`, `stream` and `cites` replace it, and `follow` takes why a row names
none.

**`follows`, ready for the next family model** (both languages; inert at the pinned d103e60, which has no such
cell): a placement cell's `follows` marker (custody, duty and stream:head at the Constitution's 42eaa3f) is read by
the generator (`Same`, or `Narrower` where the cell says "or narrower"), and a row of such a family is placed at the
scope of the row it follows (`AudienceRow::follows`, a row it names): `audience::follow` keeps its own answer where
its placement and audience are the followed row's (`Same`) or within its audience (`Narrower`), else refuses
(`follows_not_named`, `follows_not_held`, `follows_unplaced`, `follows_mismatch`, `follows_wider`). Checked over
answers stated directly at every pin (FOLLOW), and by cases that go live with the marker.

**The audience after review r79** (both languages, cases from each finding, planted breaks and fixtures):
- The copy rule is the Constitution's proposal c (`audience::carried`, the one place it is stated): carriage is of
  rows; a room row is carried by a concluded room row of its room to that row's audience on the room's current
  roster; nothing reaches a key off the roster (an offered key that never accepted gets the offer alone, a removed
  key its removal alone); a self or addressed row is carried only by a concluded row of its own signer or person;
  the carrier's signer is already in the row's audience; a key grant is never carried, and is served per its
  placement, the content's scope, opened only by the key it names (CC 3.3.2): in a room the members see that a grant
  exists and to which key, never the key.
- `history_on_join` changes no audience: served is not readable. A later joiner is served the older room rows,
  sealed by keys it lacks; `full` acts only on a kept stream, the caller's (`audience::history_of`). **BREAKING**:
  `audience::Joins` keeps `history` and `at_head` only.
- `named_within` is read against the members at the row's own head (`audience::Joins::at_head`), so a later
  removal never unplaces an old row, and a row naming an outsider stays refused after the outsider joins. The
  current roster is read only for who is owed.
- The keys a seat row seats or removes are derived (`audience::seats_of`: an offer or unseat whose `obj` is its
  room, its `to`). **BREAKING**: `AudienceRow::seats` is gone; `seat_act`, `obj` and `to` replace it.
- Review r84: a key removal keeps every row in its past and every row of the member reachable along `prev` from
  a row it names (`ContentRow::tips` on a key removal; the walk an end's tips take), so an honest revocation naming
  its last trusted row keeps what lies behind it. A row any removal cuts stays cut, whatever a later removal names:
  otherwise a thief still holding the key could revoke it again naming its forgeries and keep them (the monotone
  choice). The walk stays in its room (a predecessor of another room is not read). Two residuals are stated, with
  EDGE cases: a forgery the honest device had chained onto stands (name last trusted rows whose prev chains hold no
  foreign row), and a removal that has another in its past inherits what that one names (never name, or build on,
  the thief's revocation). A seat of a duty over the room
  (`audience::DUTY_SEAT_FAMILIES`: the moderator's acceptance) seats only a member at the row's own head, never an
  outsider.
- Review r82, r83: only a ROOM seat family's offer or unseat seats keys within its audience
  (`audience::SEAT_FAMILIES`: group:roster, membership, ballot:moderator_acceptance, derived by the generator from the
  confers cells; the person-level families never do); the key grant exclusion reads the resolved family
  (`audience::KEY_GRANT`); `person` is the person's current, concluded key roster (a contract, stated).
- A key's own revocation that names nothing (the Constitution's ruling of review r82): the end rule stands, with
  the caller duty (an honest revocation names the key's last trusted rows) and the residual (a thief can revoke
  naming nothing and take the key's unnamed rows out for readers that had not taken them up). The only anchor is the
  reader's own taken-up line. A content anchor by another key's reply was built and removed after review r83: it
  cannot be told from a reply signed after the revocation, so one colluding or sock key revived every forged row,
  a forged retraction included; its cases stay as regression cases (`anchor_*`), and a plant re-enables it.
- An unknown `history_on_join` word is absent and falls through (the door refuses it), in `history_of`.
- Family patterns that tie on a name refuse (`Refusal::FamilyAmbiguous`, `audience::family_in`); the generator
  refuses to write a table with a tie.
- A key removal (`content`) is read only where it is the key's own revocation or concludes under the person's own
  key roster (`ContentRow::concludes`, the self-roster count), and it does not cut a row the reader took up before
  it held the removal. A reader applies only the removals it holds: a caller places a key removal at commons, or in
  every room the key sits in.

**Audience and placement, family by family** (new module `audience`, both languages). The family model's placement
cells (the Constitution's `manifests/family_model.json`, derived and pinned by `tools/family_placement.py` into
`data/family_placement.json` and `audience::FAMILIES`; pinned at `rc23` `d103e60`, sha256 `f5a38b47`, final): 189 families, 143 on the default, 34 pinned by the CC table, 12 whose cell is not table data (the
re-pin from `f73162c` added `regard:{subject_kind}` and stated ten families from the text: `act:ack`,
`admission:unit`, `contribution`, `identity:occurrence`, `identity:occurrence_revocation`, `key:record`,
`key:revocation`, `key_grant`, `location_proof`, `window`). `audience::place` gives a row's placement
from the cohort scope it states and its audience as KEYS (the room's roster, the signer's own keys, the keys it
names; everyone in the commons), or the refusal (`family_unknown`, `scope_unknown`, `placement_not_allowed`,
`named_outside_audience`, `no_room`), or `Placed::Undecided` naming the family where its cell is not table data;
`audience::audiences` applies the copy rule (CC 5.2). The keys a seat offer or unseat over the room seats or removes (`AudienceRow::seats`, its
`to`) are always within its audience, ahead of `named_outside_audience`: a pending admission names its joiner, a
removal its removed key; any other key off the roster is still refused. The roster is the roster as it stands (CC 5.2 as ruled: a member removed later is
owed nothing further), less the members admitted after the row unless its `history_on_join` is `full`: the row's own
(`AudienceRow::history_on_join`), else the room record's (`audience::Joins::history`), else `from_join` (CC 2.1, CC
4.4.3.16); a member admitted concurrently with the row (neither in the other's past) is owed it. **BREAKING** within this release: `audience::place` and `audiences` take `&audience::Joins`. `check_audience.py` (945 generated answers, 43 cases, nine
planted breaks), fixture `audience.json`, `tests/audience.rs`, seven crate plants.

**Room content: receipts, the reader's line, key removals, rooms** (`content`, both languages, with cases, planted
breaks and the run's `keys` histories). **BREAKING**: `content::Kind` has `Ack` and `KeyEnd`, and `content::Rule`
has `KeyRemoved` (`"K.key_removed"`); an exhaustive match must add them.
- A receipt of a content row is not read, the count's own included (`Kind::Other`): a choice, stated as one.
- The reader's line is the head rules' line, monotone (`line::own_line_with`, sibling-safe as `line::behind`): the
  roster versions, the ends and the rows adding tips are its counted acts; each acknowledgement (`Kind::Ack`)
  takes up the acts in its past not void for the line its earlier ones drew, so acknowledging never un-voids. An
  end behind the line ends nothing for that reader, a tips row behind it adds nothing. New:
  `ContentRow::parents` (a head's own heads); `ContentRow::head` is read on a tips row.
- A key removal (`Kind::KeyEnd`, `ContentRow::removes`) is the person's own key roster's act, signed by a key of
  the member: it cuts the member's rows under that key outside its past, in every room, and voids no end. One the
  room's count signs is not read: the room's count ends a seat in its room only.
- `ContentRow::room`: each room is judged by its own rows. A content row naming a held row that is not a roster
  version of its room has no seat (it was undecided).

**The wrap set is replayed by the crate** (`tests/resignation.rs`, fixture `resignation.json`): who may read a room,
`Seats::holders` over the fold of the tips less every member whose own end of its seat is held, with
`Seats::roster` and `Seats::dissolved`, for `check_resignation.py`'s 8 cases and every one of its 152 sets of rows,
in two rooms: a community whose members sit in scope `member` (the roster a store reads: there the roster is the
wrap set and `Seats::dissolved` is the check's own reading, in every set) and an accord's holders (scope `holder`, no
roster seat).
Crate plant: a held withdrawal unread (the reference's `wrap_by_roster`: a resigner stays wrapped until a count cites
it).

**Counts are over persons: one voice and one member per person** (ruled on CIRISConstitution#224: "one voice
however many live keys sign"). New: `seat::Persons`, the persons a count reads over a counted row's past, and
`seat::persons_of`. A person is named by its self roster's genesis key (the founding record's signer). A key of
exactly one self roster counts as its person, a key of none as itself. In a base, a key counts as that member,
so a person seated by two keys is one member. As a voice it counts for nobody where:
- it is a key of two persons, two rosters with different genesis keys (two rosters founded by one genesis key name
  one person);
- it revoked itself (its member seat stands);
- its person's genesis key revoked itself (its devices then speak for no one).
An AI agent's key is out before the map (CC 4.5.13: "an agent has no vote"): never its owner's voice whatever roster
lists it, and no voice of its own, since no count's base holds an agent (a clause one holder's act resolves still reads
an agent holder's act). The edge: a person who seats one of their own device keys as an agent loses that key as a
voting key. Agent registration is not modelled apart from the agent seat. The base and the voices map to persons
everywhere: the denominator, the numerator, the electorate and the floor of two (two keys of one person never meet
it).
Every count reads its base and its voices through it: the seat rule's count (the policy count, quorum, floor, the duty
count, the recall), the fold at tips, the lift (the remover's devices are the remover), the count's receipt of a lone
removal, the election's ballots and set (one ballot a person; two rankings say nothing; a member's device signs for
it), and a window's answers and bases (each answer read as its signer's person before the opener's withdrawal, a duty
holder's act and the moot are read). Voices are mapped first and then held to the voting base, so a device of an
excluded target or a voided member is no voice. A count over a self roster's own keys (or a key object) reads keys.
`GroupCount`'s contract states that its `voices` are persons. No existing answer changes. The reference:
`seat.rep_of`, `seat.as_persons`, `seat.persons_of`, `seat.person_for`; `check_key_person.py`, 42 cases (the review
r74's rows among them: a person seated by two keys, a revoked key and its devices, an agent's key, the lift's
author's device, a window over a self roster) and ten planted breaks; the window, ballot and r74 rows are in the seat
fixture; seven crate plants for it, four retargeted.

**N7: an owner's acceptance cites its binding, checked** (0.5.0; ruled after the text was found, CC Part 3 "The
owner's acceptance"). `standing::StandingRow::on` on an acceptance is the binding it cites (`refs.also.cites`); new
`StandingRow::cites` (every cited row) and `StandingRow::node` (a binding's key), both defaulted. New
`standing::owner_of`, the check: exactly one cited row, an owner binding its signer owns, of the grantee's key, live
at the acceptance; not held, it waits naming it. One refusal, the text's `acceptance_other_binding`, replaces `acceptance_names_no_binding` and
`not_the_owners_acceptance`. No
existing answer changes. The reference: `owner_of` in `check_conferral_two.py`, seven cases and a planted break;
`conferral_two.json` gains them; four crate plants (one retargeted).

**Counts by person through one function; the keys a row reaches** (0.5.0; the review r78k, and persist). New:
`seat::Persons::count`, the base and the voices by person with a named key set apart by person from both; every
count reads it (the seat rule's count and lift, the fold and its lift, the count's receipt, the infrastructure
quorum, the recall). The fold's lift and the count's receipt now take the author and the remover out by person
(KP-B, KP-C), and the recall's holder is apart by person: a person whose device holds a duty is no voice of its
recall (an answer moves only for a device-held duty). The opener's own withdrawal of a window reads its signer as the
opener is read, a key of no person as itself, with no voter needed. New: `seat::person_keys(c, law, spec, person)`
(a person's live keys, the inverse of `persons_of`) and `seat::nodes_of(c, law, spec, owner)` (the node keys whose
one live owner-binding names the owner), over the concluded set with no instant. Changed (r95, G33): a genesis key its own self roster evicted is no voice of its person (the person
is its identity; only a live key of its roster speaks for it), and its own rows read as a bare key's; a live device
still votes as the person. The key a self roster evicts is no voice of its own eviction (the one-key
residual cannot evict). One self roster per identity (r96 G1, ruled): a second founding of a self roster by an
identity whose roster is in the row's past concludes nothing, and two foundings neither in the other's past are
rivals no person is read through (a reader waits); a two-key roster evicts by the lone path when the other key is
silent through the window (CC 4.5.13), and an objection within it refuses; a landed lone-path eviction ends the target's seat as a
counted eviction does, a landed lone-path addition seats its consenting keys, and a landed window is a head of a
later count (new defaulted `SeatRow::landing`, `SeatRow::evicts`, `SeatRow::adds`); one self roster per identity is read by the READER'S LINE (ruled): a reader's roster for an identity is the founding
its line takes up, in the line's order (`seat::takes_up`: the earliest of the reader's own rows reaching a founding fix
it; a later row over a rival takes up nothing), a rival and everything built on it conclude nothing for that reader, and
neither or both taken up is a wait (new: `seat::for_reader` reads the reader's rivals); two concurrent landed lone
evictions of each other are contested (r99 M1); a cited binding must carry its node (r99 A4). Changed: `seat::person_at`
answers the person's identity key (`Obj::Key` of the genesis key), not the roster row, so two rosters of one genesis
key, or a genesis key with two key records, are one person (the text's ruling G5). Together: the node set = audiences ∘
person_keys ∘ nodes_of (ADOPTING.md). The reference: `seat.count_persons`, `seat.person_keys`, `seat.nodes_of`;
`check_key_person.py`, 71 cases, 20 planted breaks; seat.json gains six scenarios (none moved), `key_person.json` its
window, person-keys and nodes sections (`tests/key_person.rs`); ten crate plants, four retargeted.

**A key's person at a row, with no instant** (0.5.0; the rule ruled on CIRISConstitution#224). New:
`seat::person_at(c, at, law, spec, k)`, the person key `k` is at row `at` of a concluded set: the self roster (an
object of kind `self`: a person's own key roster, or a voice's room keys in a private room) where, in the row's own
past, `k` is the genesis key or was seated by a counted addition that landed (`self_roster_add`), no eviction of it
has landed (`self_roster_evict`), an eviction concurrent with the row following rule 4 (it counts at its own head and
is out of force from that head on); and the key's own revocation (an unseat of its `registered` seat by the key) is
not in the row's past (`seat::key_record_ended`). `None` for none, or for several (two persons is none). The key
record's stated end is the key's own instant on the key's own rows (`key_end`, the half-open end), not read here: no
foreign clock. No existing answer changes. The reference: `seat.person_of`, `seat.evicted_from`,
`seat.key_record_ended`; `check_key_person.py`, 18 cases in arrival orders, five planted breaks; fixture
`key_person.json`, replayed as listed and reversed (`tests/key_person.rs`); five crate plants. `key_end::live(c, k,
now)` is unchanged and still reads `now`; counts over persons do not read `person_at` yet.

**The batch merge's rulings (2026-11-27)**, both languages, with cases and planted breaks:
- Rule (2), no second end of a seat, reads only ends IN FORCE: a removal rule 5 holds contested out (or a lone
  removal out of force) ended nothing, and does not block a later end (the settling count, S4).
- A dissolution is a cut over every seat of its group for rule 5: a dissolution and a concurrent counted removal that
  each undo the other are contested, and neither counts (FA6). A dissolution at a head after the removal reads the
  removal in force.
- The founders' amendment wait reads through the reader's rows (C2): for a reader holding two concurrent founders'
  amendments, a founders' count whose own past holds only one of them reads the founders common to the two.
  **BREAKING**: `seat::for_reader` takes `Option<&Key>`; build every roster over the rows it returns.
- A lay-down (any withdrawal of a seat over a community) is a roster change under H4 and sits on the reader's line by
  the newest counted changes it names: one behind the reader's line is no vacancy end for that reader (the election).
- The election's electorate is the persons at every end of its vacancy, each end read over its own past: the
  leavings come only from the seating's named set (C1, F1, F2); `members_at`'s read of every withdrawal in a
  counting row's past is the roster's, not the election's.

**The moderator election, rebuilt on C1 to C5** (CC 4.5.13; CC 4.5.4 (v) and rule 2; CIRISConstitution#241, with
the rulings E1 to E3 and F1 to F4). The election is back in this tag. **BREAKING**: `SeatKind::Decline` (a new
variant; an exhaustive match must add it). New: `seat::election_closed`. The presentation changes:
- An election is named by its id row: the room's founding row, or a seating of the election before (closed, or
  stood with its holder's seat ended: E3). A ballot (`SeatKind::Ballot`, `ranking()` best first) and a decline
  (`SeatKind::Decline`) are a member's own rows, each naming its election by `of()`. The seating is a counted offer
  of `moderate` under `Policy::Ranked`, signed by the winner (its acceptance), `to()` the winner, `of()` its
  election, naming its set: the ballots, the voters' own withdrawals of them, the declines, the leavings it reads,
  and the end or ends of the seat it reads the electorate at. **`options()` is not read**; the seating's heads are
  placement only and are not read for the count. A receipt of a seating is a `SeatKind::Ack` whose `of()` is it.
- C1, F2: the electorate (persons) and the candidates are read at the vacancy the seating names: the ends of the
  id row's seat it names (the members at all of them); the founding row itself where it gives no seat. A member
  admitted after the vacancy neither votes nor stands. Different vacancies are different sets. An end is in a set
  only where a counted ballot of the set names it (a ballot names the end it votes on, beside the election's id):
  an end no such ballot names (a backdated lay-down) is part of no set. Honest concurrent ends: the voters name what
  they saw, and the union seating names both ends and reads the members at both.
- F1: every input to the count comes from the set: a withdrawal or a leaving counts only where the seating names it,
  so seatings over equal sets count alike (C4's "one seat" is sound). A named leaving strikes a key only in the
  election's window: one in the past of the vacancy end the seating reads is settled there (a member removed or
  gone and re-admitted before the vacancy votes and stands), and is no row of the set.
- C2: a seating concludes only where no person holds a duty over the room in the seats over its whole past, and no
  row of a later election is in its past.
- C3, E3: an id row's standing is read in the naming row's past; once its holder's seat has ended, a seating that
  stood and never closed names the next election, and a row of an election so superseded in its past concludes
  nothing.
- C4: CONTAINS replaces LARGER: a seating stands only where its set contains every other seating's set of its
  election (equal sets one seat: the holder's withdrawal of either ends it, and an election named by either is one
  election); sets not nested seat nobody until a seating over the union.
- C5, E1: the causal close: a strict majority of the electorate, the winner and the departed apart, receipting one
  seating that stood under C4 in each receipt's own past; one say per person read causally. One base per election
  for a reader: the intersection of the members at every end any seating of the election names (C1 read
  election-wide), over the rows held (each seating still counts its own electorate), less the departed and the
  forkers. The union is a plant (`close_base_union`): a backdated second end then widens the base past an honest
  close. The departed (left, or removed, not
  seated again) are read over the rows held, for every group alike, and a departed key's receipt counts for
  nothing, unless its leaving or removal holds that receipt: then the receipt counts and the key stays in the base
  (an honest leaving after the close does not reopen it). With everyone but the winner gone the seating closes
  itself. (ii), the rule and the backstop: where more than one group of an election meets its close over the rows
  held, none is closed; nothing is picked by order.
- The self-fork (replacing E2's "an equivocator reopens a close for all"): two rows by one key over ONE election,
  neither in the other's past, are that key saying two things. The election's own rows only, authored by the key:
  a ballot, a withdrawal of one, a decline, a receipt, a holder's own lay-down read as its vacancy (a counted
  unseat, others' act too, never forks its signer), a seating (a seating is its signer's say, like a receipt: a
  winner that receipts a rival has said two things). A row the key only cosigns is never part of a fork; rows in
  two rooms, or of two elections, are never a fork. The fork is per verified signing key: `SeatRow::signing_key`
  (new, default `None`) is the key whose signature verified the row, as checked by the door, never a value the row
  states; a voice's rows through two room keys are two keys' rows, one say per voice reading its duplicate
  ballots. With none, the signer is the key, so concurrent rows of one signer fork unless chained; a device label
  in the row body is never read. With a seating a say, no two seatings of one election both close over the rows
  held (the receipters are disjoint and both winners out), shown by the partition and a room of four. For a reader
  holding both rows the key is no voice (and no candidate) and out of that election's close base, as a leaver; the
  honest receipters keep their receipts, and a close that still holds a majority of the remaining base stands. It
  reaches no count already determined: a seating counts only its named set, and a key whose two forked rows are
  both in the set is no ballot there. It is not a roster rule: outside an election a fork is evidence and the
  reader's line, with no automatic effect. The edge: a minimal close on an odd base can still fail (three of five
  becomes two of four), and F3's cost then applies: it is rarer, not gone. There is no carve-out for an honest
  self-fork (a device restored from an old backup): that key is out of that election.
- No second end: an end of a seat that has any end of that seat in its own past is no end and concludes nothing,
  whoever signed either: a holder's lay-down with a counted recall of the seat in its past, a counted recall with
  the lay-down in its past, a second counted recall with the first, a second withdrawal. An end read so is a
  withdrawal of a row seating the key (its own, or the conferrer's of the offer) or an unseat, with no seating of
  the key in that scope after it in the row's past (a re-admitted member's second leaving is an end). A removal
  of an agent's key is not read as an earlier end (a moderator's lone one may be lifted or fall out of force); the
  cost: a second counted removal of an agent's key is not reached by (2). A row that ends several seats is no end
  only where every seat it ends was already ended.
  Plants `end_of_ended_seat` and `end_reseat_unread`, in both languages.
- A lay-down is a roster change: with the head rules (`heads`) it names the newest heads and is held to H4, and a
  lay-down behind a reader's line is no end for it; until then two cases wait on them (H2b and G3c with a reader
  that acknowledged the newcomers, D for both). The stated residual, no-acknowledgement reader: a backdated
  lay-down can shrink the close's base for a reader with no acknowledgement, and that reaches an honest close made
  before the attack.
- F3: a next election stands only while its id row stands, for the rows held: beating or un-standing a seating
  takes with it every election named on it (a late superset of election 1's set beats its seating, and election 2,
  named on it, falls).
- Carried over: a ballot ranking a key outside the electorate, a leaver or more than three (`ELECTION_RANKS`) is
  void, the whole ballot; a decline strikes its signer; the floor of two ballots; a tie for weakest seats nobody.
- Removed: the LARGER reading (sizes by persons and rows), the seating's options, and the test that no holder
  outside the election's seatings is live (C2 replaces it).
- A seating names the newest counted changes over the room as its heads, for its place on a reader's line only:
  a seating behind the reader's line does not stand for that reader and takes no part in C4 there (and an election
  named on it falls with it, F3). The head rules (`heads`) will hold a seating to H4; the old-head removal reaching
  an election (the third read's b5) is theirs, a case pending them.
- Two concurrent seatings of election 1 not nested, each line opening a next election: where both are held neither
  stands and both next elections fall (F3): nobody until a seating over the union.
- Rule for clients: each election row a key signs builds on that key's earlier rows of that election; a row that
  does not is the key saying two things, and the key is out of the election, a restored device included. Guidance
  (not a rule): build every other row a key signs on that key's own tips.
- The reference: `models/causal_kernel/check_election.py`, 111 cases, 22 of the close read directly
  (`seat::election_closed`), 3 of the line, 4 pending the head rules, every one in arrival orders and in the `seat`
  fixture; 41 planted breaks, each with a crate plant. The rule is `seat/election.rs`.

**A member who left and was re-admitted counts** (CIRISConstitution#218, pin list: a re-admitted member counts).

- `seat::left_in_past` read a key's own leaving and ignored a later admission, unlike `stay_ended_in_past`. So
  a member who resigned and was re-admitted stood as a member, but was in no count's base and no voice of any
  count, for ever. Now a key is out of a count by its leaving only while no seating of it in that scope after the
  leaving is in the counted row's past: no offer seating the key that has the leaving in its own past. The test
  is one function, `seated_after`, read by both `left_in_past` and `stay_ended_in_past` (the scope's own seat for
  the one, the roster's seat for the other). No public name changes.
- **Answers change** (0.4.0 answers), each where a member resigned and the room re-admitted it before the
  counted row:
  - the member's voice counts: of six, an admission signed by A, B, C (re-admitted) and D, 4 of 6, concludes;
    before it read 3 of 5 and did not;
  - the member is in the base: of four, an admission or removal signed by A and B alone, 2 of 4, does not
    conclude; before it read 2 of 3 and did;
  - a removal: of six, F removed by A, B, C and D concludes; before it did not.
  The same holds for every count that reads `left_in_past`: `count_members`, `group_count` callers that subtract
  it, and the duty counts.
- Not changed: a re-admission beside the counted row (not in its past) is not read by it; a leaving after the
  re-admission puts the key out again. A counted removal followed by re-admission was never affected, since the
  removal acts through `members_at` at the head. A window's clause reads no leaving and was never affected.
  Private rooms are not special-cased: room-key finality refuses the re-admission there.
- The reference: `models/causal_kernel/check_readmit.py`, 10 hand-written cases in every arrival order, all in
  the `seat` fixture, and one planted break. Two plants in the crate.

**The recall, and ranked choice** (CC 4.5.13; CIRISConstitution#241, split out of the election's PR, which does not
merge for this tag). Two public variants and a function are added. **BREAKING for an exhaustive match on
`seat::Policy`.**

- **The recall** is strictly more than two thirds, with a floor of two voices, over the roster less the holder
  it recalls ("A recall is one row cosigned by more than two thirds of the standing roster ... The floor is two
  voices"; #241 O5, C1).
  - `Policy::StrictFloor(num, den, least)` is a plain threshold: strictly more than `num / den` of the base, and
    never fewer than `least` voices. The member a removal names is a voice of it, as on any plain count.
  - `Policy::Recall(num, den, least)` uses the same comparison and floor (`seat::met` delegates to StrictFloor).
    It judges one holder: `count_of` counts it over the members less the key it removes, and that key is no
    voice. The exclusion keys on the variant.
  - The reference's table and the fixture law give `moderator_recall` as `Recall(2, 3, 2)`; the data's cell
    reads `2/3`, read before as at least. An adopter's table must do the same.
  - **Answers change** (holder A):
    - one or two members: no recall is possible;
    - three: both others recall;
    - four: all three others recall, and two of three do not;
    - five: three of four;
    - six: four of five;
    - seven: five of six.
  - One case shows the two counts side by side: of three, B and C do not remove A under StrictFloor(2, 3, 2).
  - `models/causal_kernel/check_recall.py` has 14 cases in every arrival order, in the `seat` fixture, with five
    planted breaks. Five plants in the crate.
- **Options holding no first choice are struck together**, in every round of every ranked count, before the
  weakest is sought (#241 E1). `ranked::ranked`'s answers change:
  - with a declared order no winner changes, only the rounds;
  - with none, a count that seated nobody on a tie at zero now reaches a winner, with four or more options.
  The `reexpress` fixture now holds 600 cases of four to six options beside its 480 of three, and no case of
  three options moves. Over the new cases:
  - with a declared order, the rounds change in 101 of 552;
  - without one, the rounds change in 96 of 528, and 11 counts that seated nobody now seat someone.
- **`ranked::runoff`** (new) is the runoff order: the one count repeated. The first is the count's winner, the
  next is the winner of the same count over the same ballots with those ahead of it struck, and so on; a step
  that ties ends the order there. Each step is `ranked`. Its reference is `reexpress.runoff`; the fixture
  carries each case's order, and `tests/lib_ops.rs` replays it. The seat rule does not use it in this tag.
- `models/causal_kernel/check_ranked.py` has eight hand-written cases and three planted breaks in `reexpress.py`.
  There are three plants in the crate.

**A moderator's lone removal: the four receipt items** (CIRISConstitution#218, pin list). New: one trait method,
`SeatRow::lifts` (default `false`), additive. Answers change only for rows no case had before:
- No cascade: a lone removal that is out of force ends no standing. A moderator's lone removal whose signer is an
  agent removed in turn by a lone removal out of force stays in force. The acts are decided after the lone
  removals of their signers' keys. Where two agent moderators remove each other at one head the two are decided
  together, each an end of the other's standing (CC 2.7.7 rule 5: "Two cuts by keys of equal standing that undo
  each other stay contested. A voice that the other cannot remove settles them"): each counts at its own head,
  neither is in force, and both agents stay seated and keep their duty, until a person holding the duty
  receipts one of them (or removes one), or the members' count does.
- A count's own receipt: a `SeatKind::Ack` naming the removal with `Conf::Group`, counted over the persons at its
  heads, keeps it in force where its count is met, beside a duty holder's receipt.
- A receipt by a key removed at the same time is void: a duty holder's receipt keeps nothing where a counted
  unseat of a seat that holder holds over the room does not have the receipt in its past (conferral's key_cut).
- A count end that lifts receipts (`lifts()`, conferral's word), in CC 2.4.1.1's three cases: (i) a counted unseat
  ending the moderator's standing may lift, and (iii) a conferrer ending its own offer (its withdrawal of an offer
  that seats the moderator, counted or not) may lift; then every receipt but the count's own keeps nothing.
  (ii) The holder's own end never lifts: the text refuses such a row at the door (`lifts_on_own_end`), and the
  kernel, handed one, reads no lift. A moderator's lone removal lifts nothing.
- A counted receipt that fails its count keeps nothing, and is not read as its signer's own receipt (confirmed).
- Fixes from the review of #48: the count's receipt is a count over the persons of the removal's room, at heads
  none older than the removal's, the remover no voice of it (before: any room, any head, any `counted` scope, so
  a remover alone, or an agent, could keep its own removal). The acts are decided one strongly connected
  component at a time, in rounds, against every act decided out of force before (before: an act outside a
  mutual pair was decided with it, and only an act's own waits were left out). An ordered pair is not mutual
  (its order is the review of #54's, below). A receipter's duty from a founding record is a seat a counted
  unseat ends, as one from an offer.
- Ruled: an agent's receipt is no receipt (CC 2.4.1.1: never the act's own signer's and never a node's; keeping
  another's act in force is a voice). For every lone removal, a mutual pair's included, the receipts that keep it
  are a person duty holder's other than the remover's, or the count's. One answer changes: an agent moderator's
  receipt kept a lone removal and now keeps nothing. A lone removal of a receipter no longer orders anything,
  since a receipter is a person and a lone removal removes only an agent.
- Ruled (R5): the count's own receipt is over the persons of the room at the removal's head or later, the remover
  apart in the base as in the voices (as the overturn and the lift). Four persons with the remover one: two of
  the other three keep the removal; one does not.
- Ruled: a ring of three or more concurrent lone removals, each undone by another, is read as the pair is (CC
  2.7.7 rule 5 read for a set): all out of force, all seats kept, until a person's receipt or the count's
  settles it.
- Fixes from the review of #54. The count's receipt is read under one fixed rule, the members' check of one
  member's act (the lift's own arithmetic): more than half of the persons of the room less the remover, never
  fewer than two, whatever `policy()` or `need()` the row states. Before, the row's own policy was read, so one
  person's ack under `accord_halt`, or the remover's or an agent's under a declared need of none, was the count's
  receipt, which no lift lifts. Changed answer: each of those rows now keeps nothing.
- No cascade through an earlier act: an act's verdict now waits for every lone removal that could end its
  remover's standing, the ones in its past included (before, an act was decided before an earlier act in its
  past, reading that act as an end, E4, before its own verdict was known). An ordered pair (y has x in its past,
  and each removes the other's remover) is decided x first, without y, and y then reads x's verdict: x in force
  ends y's standing; x out of force on its own (its remover lays the duty down) ends nothing, and y is in force.
  Changed answers: in those two shapes the later act was out of force and is now in force.
- Not built: the owner's statement on an agent's duty seat (CC 4.5.4).

The reference: `seat.receipts_of`, `lifts_receipts` and the ordering in `out_of_force`; thirteen cases and six
planted breaks in `check_removal_in_force.py`, each named for its row of the pin list. Six crate plants; the
review of #54 adds thirteen cases, three planted breaks in the reference and three crate plants.

**A duty is conferred by its holders, the founding record or an election** (CC 4.5.4; CIRISConstitution#241). This
follows #48. **Answers of 0.4.0 change.** **Breaking:** one required trait method (`SeatRow::word`, below).
- The gate, `seat::seat_rule`: a counted offer of a duty scope over a community concludes only where it is the duty
  holders' count or an election's acceptance (`Policy::Ranked`). The duty holders' count is over all the duty
  holders of the room it confers in: `SeatRow::counted` the duty holders' scope itself (`duty`; one duty's holders,
  `moderate` say, are not all of them), under `duty_confer`, and `SeatRow::over` absent or the room. A members'
  count under an admission-style policy (`community_invite`, counted `member`), a count under another policy
  (`accord_halt`, one of n), and a count over another room (one a key founded alone, say) confer no duty, whether
  or not a duty holder lives. A counted unseat of a duty scope over a community is likewise counted over that
  room (`over` absent or the room).
- The own-offer rule: a single key's own offer of a duty (`Conf::Own`, or one under its seat, `Conf::Seat`)
  concludes only where its signer is the lone person duty holder, with the new holder's acceptance ("or by the
  lone holder with the new holder's acceptance"), in every community, not only where the record seats duty
  holders.
- **The one-founder room** (CC 4.5.4: "A record one person signs MAY name none, and that person then holds every
  declared duty"). A community's founding row (scope `member`) whose `to` is one key, signed by that key alone,
  with no `duty_holders` map, seats that key as a member and as holder of `moderate` always, and of each duty its
  record declares (`SeatRow::duties`), not the law's other named duties. Such a room is one where the duty rules
  engage. A one-signer record with a map: the map decides, as before. Several signers and no map: members and no
  duty, as before. The older presentation, a lone founder's row of scope `duty` with no map, still holds the
  law's named duties through `holds["duty"]`; it is left as it is (three cases of `check_duty_seats.py`, two
  tests of `attacks.py` and one world of `window.py` use it; seven scenarios of the seat fixture).
- **Breaking:** `SeatRow::word(s: &'static str) -> Self::Word`, required, the caller's word for a scope the crate
  names itself (only `moderate`, for the one-founder room's seat). For a `String` word:
  `fn word(s: &'static str) -> String { s.into() }`; for a `&'a str` word: `fn word(s: &'static str) -> &'a str
  { s }`.
- **SUPERSEDED** by the heads ruling of 2026-11-26 (H1, H8, below): a version row is no head of a count, and a
  count names the newest counted changes over its own object. The entry as it was: a counted row (offer or unseat,
  `Conf::Group`) whose heads are not each of its own object's line concludes nothing: a head is of object `o`'s line where it is `o`'s founding row, a row whose `obj()` is `o`, a
  withdrawal (`target()`), acceptance or receipt (`of()`) of such a row, or a row of no object of its own that
  names one (a version of the roster, as persist's `consensus::ballot_rows` presents a ballot's head). A row
  whose `obj()` is another object is of that object's line. No answer of a case changes.
- A moderator's lone removal exists only over a community (CC 4.5.13: a room's moderator, an agent's key in
  that room). Over any other object (a key's own roster) a moderator's unseat of an agent's key is an ordinary
  counted unseat. The one test of a community, read by the duty gate, the duty-room rule, the one-founder rule
  and lone removal: an object that names a held offer whose object is itself (a founding row), whatever its
  scope.
- `moderate` is always a declared duty of a community ("a duty every community's record declares", CC 4.5.4),
  whatever `SeatLaw::duties` names: under a law that omits it, the one-founder room's founder still holds a
  duty.
- A record's declared duties (`SeatRow::duties`) are never a roster scope: an entry `member` or `agent` is
  ignored (before, several signers declaring `member` made every member a duty holder, and a lone founder
  declaring `agent` held an agent's seat).
- `window::outcome`: a withdrawal that names a scope departs its signer (its later answers are a departed key's)
  only where it ends the signer's stay as a member over the object, as `Seats` reads a stay's end: one naming a
  duty (a founder laying it down) leaves its roster seat and its voice; the older presentation's founding seat of
  scope `duty`, laid down by a withdrawal naming `duty`, ends the stay, and so departs it; one naming `member` of
  an offer that seats no member (an `author` seat) ends no stay, and departs no one (before 0.5.0 it did).
- Changed answers of 0.4.0, `check_duty_seats.py`: "the same conferral on a member seats it" (a member-only
  room's members' count of moderate on D) seated D and now seats nobody; the member-only cases that rested on it
  ("that member resigns", "re-admitted after that, nothing revives", "a counted removal from the roster ends the
  member's moderate seat") are rebuilt on a room whose one founding moderator has laid the duty down, where an
  election seats a member and the members' count seats none. One member-only case stays, stated as "handed
  one". "A member-only founding, handed one: a founder's own offer of moderate seats a member" seated D and now
  seats nobody (no lone holder there).
- Changed answers of 0.4.0, the one-founder room. Its founder holds `moderate`, so it removes an agent's key
  alone, at once (in 0.4.0 it held no duty there, and the removal took the room's count). Its own offer of a
  seat the duty holders place (any scope but the roster's, `author` included, as in a room whose record names its
  holders) concludes only while it is the lone person duty holder, and its withdrawal of such an offer no longer
  ends the seat (the holders are equals: the seat ends by its holder or a count). `author` is no duty: its holder
  is no duty holder. And the duty holders read off a room founded by one key with no map, in the seat fixture
  (four scenarios of `check_removal_in_force.py`'s reviewer rows over the room `h`, and one of `attacks.py` over a
  room `z`): that key now holds `moderate` there.
- `check_agent_removal.py` world A: its moderator was conferred `moderate` by the members' count; it is now the
  founding moderator's own count (`duty_confer`), the founder then laying its duty down. No answer of world A
  changes.
- `check_removal_in_force.py`: the two cases of a moderate seat hanging under another (Z's) were built on
  members' counts. Inside a community the chain cannot arise (a seat conferred under one's own seat is the lone
  person holder's, and an agent is none); they are removed, with the wait on the seats a standing hangs under
  and its plant. CC 2.4.1.1 (iii), a conferrer ending its own offer, is reachable: in a room whose record seats
  no duty holder, an elected moderator, then the lone person holder, confers `moderate` by its own offer, and its
  withdrawal of that offer ends the seat. Its cases are rebuilt on that room.
- `check_rosters.py`: the property "when no duty holder is left the members' count seats one (and one member
  does not)" is now "when no duty holder is left an election seats one, and the members' admission count none
  (and one ballot does not)".
Plants: `duty_gate_off`, `duty_gate_wrong_row`, `own_duty_ungated`, `lone_founder_unread`, `duty_over_unread`,
`gate_counted_any_duty`, `gate_policy_unread`, `declared_roster_kept`, `heads_any_object`, `lone_any_object` and
`window_scope_roster_only` in the reference, each with a crate plant; and the crate's `SeatRow::word` read as
another scope than `moderate`.

**The act-to-policy binding, steps 1 and 2** (the Constitution's `governance_policy_acts.tsv`). Nothing refuses yet:
no answer of any case changes.

- The policy data moves to the Constitution's rc23 (commit `f1773bf`, table pin `8d58a472`; `data/README.md`). It
  adds two rows, `duty_confer` and `duty_withdraw`, and changes the wording of `moderator_recall`'s base, a
  `moderator_election` floor rule, and two `self_roster_*` `at_window` cells. No rule reads the changed cells, and
  the fixture law is unchanged: `seat.py` already reads the two duty rows as the duty counts.
- `data/governance_policy_acts.tsv` is new (rc23 at `dd358a3`): which policy rows each counted act may take. `seat.py` loads it
  (`ACTS`), and the seat fixture's law carries it (`acts`). No rule reads it yet.
- New, read by no rule yet: `seat::Act`, `seat::ScopeClass`, `seat::CommunityKind`, `seat::Choice` (each
  `#[non_exhaustive]`, with `word()` and `from_word()`), `seat::ActRule`, `seat::kind_of`, `seat::act_of` and
  `seat::policy_for`. `act_of` decides a counted row's act from its kind, scope and object:
  - the lift: an offer naming a removal of the same seat; the table binds the agent's re-seating;
  - an admission or a removal: of a roster seat;
  - the holders' conferral or withdrawal of a detector seat: `detect:*` (CC 4.5.7);
  - a conferral: another duty;
  - a withdrawal or a recall: by `counted()`, the body the row counts (the duty holders, or the members).
  An accord's rows are standing acts; a self roster's rows admit or remove a key. Any other scope is no act.
  `policy_for(law, act, scope, kind)` is the store's query: the policy rows an act may take, and whether the row
  chooses.
- **The one act read from the stated policy**: an offer of a duty under the ranked count (`Policy::Ranked`) is the
  election's seating (the election is answered by C1 to C5: see its entry above).
- **BREAKING for an exhaustive struct literal of `SeatLaw`**: two new fields. `acts: Option<Vec<ActRule>>` is
  `None` where a law binds no act to a policy: the behaviour before, with the binding left to the caller.
  `kinds` maps a founding row's scope to an object's kind. The seat fixture's law carries `Some(acts)` and the
  kinds. A literal with `..Default::default()` is unaffected.
- Gap: the roster instances of `roster.py` (the `tables` fixture's `R:...` policy names) are not bound to acts
  yet; their law carries `None`. The windows' specs stay the caller's.
- The reference: `models/causal_kernel/check_acts.py`, with 23 cases and 15 queries, six planted breaks, and the
  `acts` fixture, which `tests/acts.rs` replays. Seven plants in the crate. Every existing scenario of every
  fixture is unchanged; the seat law gains `acts` and `kinds` only.

**A deputy under two standings** (CIRISConstitution#218, in no issue). New: `StandingRow::via` (default `None`)
and `StandingRow::sub_delegation` (default `false`), additive. `standing::answers` now judges a deputy's act:
- It stands on its deputy edge (`via`), the node's own act that names the owner's acceptance; it names no
  acceptance itself, and stands where its edges' root stands (or on no acceptance, for a cycle of edges).
- Both records read it with its edges through conferral's own deputy walk (E6.depth, E6.no_sub, E6.upstream);
  no second walk. It counts for the binding's owner where it and its edges count under the grant and under the
  binding, and is in force likewise.
- A re-binding of the node reaches the deputy's act as it reaches the edge: with the re-binding in its past it
  does not count for the old owner (E4 under the binding); concurrent with it, it counts and is not in force
  unless receipted under the binding by its owner. Because E6 passes both bits down, the act is in force only
  where its edge is too: a receipt of the act alone does not keep it.
- Two owners is none for the edge, and so for every act under it.
- The module header's "Not read here: a deputy edge under such an act" is gone.
- A root edge (an act standing directly on an acceptance, with no `via`) counts only where its signer is the
  grant's grantee (`Role::Grantee` under the grant's `role`); another key's root-shaped act counts for nobody:
  `Nobody::NotTheGrantee` (`"not_the_grantee"`), new. Without it a deputy skipped E6 by naming the acceptance
  itself. This is also the check that the node's own acts are the grantee's.
- A `via` naming a held row that is no act: `Nobody::EdgeNotAnAct` (`"edge_not_an_act"`), new (before: undecided on
  a row already held). A chain longer than the deputy depth by more than one hop: `Nobody::TooDeep`
  (`"too_deep"`), new; the walk to the root edge is at most `deputy_depth + 1` lookups in an index of the rows, so
  `answers` is O(acts · deputy_depth · log rows) for this walk. A cycle of edges stands on no acceptance.
- **Breaking:** `standing::Nobody` gains three variants.
- The reference: conferral_end.py's deputy walk is bounded as the crate's is (it hung on a cycle of `via`) and an
  edge not held is undecided there (it raised).
The reference: `chain_answers` in `check_conferral_two.py`, with fifteen cases (`DEPUTY_CASES`, in the
`conferral_two` fixture, read as listed and in reverse; the plants compare reasons as well as bits) and four
planted breaks; four crate plants (142 after merging main). `tests/conferral_two.rs` now withholds any row, a deputy edge among them, and
reads an undecided act as the fixture does.

**The moderation windows land by signed rows; the fallback's vote is a ballot** (CIRISConstitution#221). One
public enum gains a variant (`window::Base::Stated`: an exhaustive match breaks); five public functions; no name
changes.

- The ruling on #221: a member's vote on a moderation action where no moderator acts is a ballot of
  `ballot:moderation_action` (dimension `ballot:moderation_action:v1`), `for` or `against`. A contrary voice is a
  vote against. There is one ballot a person, folded as `ballot:moderator` is. The family is the caller's, so the
  name is in the reference's table (`WINDOWS["moderation_fallback"]["ballot"]`) and the fixtures, not in crate
  logic. The fallback's at-close clause reads `for` where it read `act`: **an answer changes** for a caller whose
  table still says `act` (an `act` answer is then no ballot). The reference's cases, `attacks.py` and
  `roomkey.py` now say `for`.
- New: `window::unwithdrawn`, `window::own_withdrawals` and `window::ballot_words`. A ballot is an answer that a
  `How::MoreOfVoted` clause reads (its value or its `against`). A ballot whose own signer withdrew it is no
  ballot. The withdrawal is a seat withdrawal naming the ballot. Another key's withdrawal withdraws nothing. A
  cosigner's withdrawal of the ballot does conclude (the seat rule reads every signer of the row it names); only
  the match on the ballot's own signer (`own_withdrawals`) refuses it. A case and a plant in each language cover
  it. The fold of what is left is `ops::one` per signer: agreeing ballots are
  one, and disagreeing ones say nothing. This is the rule `ranked.rs` writes inline for `ballot:moderator`. A
  withdrawal concurrent with a landing is recounted with it, as an answer is. **Answers change** only where a
  ballot is withdrawn: no case before this one had such a withdrawal. Only a ballot is read so (ruled): an
  objection or an approval its signer withdrew is still a voice.
- One landing family for every window (ruling W1): the receipt is `window:held` and the landing `window:landed`,
  which states the outcome. These are the caller's table entries. The crate reads a row's `WinKind`, never its
  family, and checks none. No code here reads them.
- Who signs (ruling W2): the fallback's landing by any member at the opener's head; the overturn's by any member
  but the act's author. New: `window::author_apart`. Where every counted clause of a table is over
  `Base::Others`, the opener's signer concludes no receipt and no landing of that window. **An answer changes:** an
  overturn's receipt or landing by the act's author concluded before. No earlier case had one. New cases show that
  a key with no seat at the head lands nothing.
- `halt_fuse` is the holders' confirmation of a halt, a count (CC 4.2.1.1); the halted node's own fuse, on its own clock with no landing, is the node's and is not read here (ruling W3, as corrected). A met confirmation count gives `confirmed` with no
  landing, and a concurrent `lapsed` landing does not undo it. The table's answers are unchanged, and it is
  marked so in `window.py`, `window.rs` and ADOPTING.md. The name `halt_fuse` is a misnomer, kept for now: the
  adversary table and the fixtures carry it.
- `head::View::window(now)` is a per-node reading that decides nothing that counts (ruling W5). This is in its doc
  comment only; the code is unchanged.
- W4, the overturn's landing binding the objections it was counted over, was tried and is withdrawn. Two rows of
  the adversary table break under it ("a majority's objections are not overridden by a landing"). Today's reading
  stands: an objection concurrent with the landing is recounted with it, and one that names the landing counts
  for nothing.
- New: `window::Base::Stated(n)`, the base `active` above the base law's `k`: the caller's stated count, the
  census's figure (CC 6.1.9), which the kernel takes and does not check. The voices are those of `Base::All`. The
  size counted over is `n` where `n` is larger than the members at the head, and never smaller. With it,
  `default_content`, `default_standing`, `default_irreversible` and `community_invite` are expressible above `k`
  as the self roster's lone path, by the same shape. Only `default_content` has a table and cases: the reference
  has `("stated", n)` and the spec `default_content@active` (a room of thirteen members counted over twenty), with
  five cases, one of them on the clamp. The crate also has a unit test of the size computation past `u32::MAX`.
- The count is read in `u128` on every target. New: `seat::met_wide`, which is `seat::met` over `u128` counts;
  `met` calls it. A window's thresholds read the members, the voices and a stated `u64` through it, so no cast
  truncates: a 32-bit target (wasm32, thumbv7em) reads a stated 2^32 as 2^32, not as 0. Two cases (a stated 2^32
  and 2^32 + 13, thirteen members, nine approvals: open) and a plant on a 32-bit cast cover it. The unit test
  that compares reading the scopes walked at once with reading each when asked now also draws clauses counted
  over those who voted, stated bases (some past 32 bits) and withdrawals.
- `window::author_apart` assumes that a table every counted clause of which is over `others` is a judgment of its
  opener's signer. That holds for the members' check, where the act opens its own window. Nothing ties the opener
  to an act. Two cases of a table built for it (`proposal@others`, whose opener proposes) show what the code gives:
  the proposer concludes nothing, and another member lands it. ADOPTING states the assumption.
- A table built to reach the path with no landing (`ballot@once`, a ballot count met at once) shows a ballot's
  withdrawal read there too. No policy row's table has such a clause.
- A withdrawn ballot stays withdrawn (ruling C2): a withdrawal of the withdrawal revives nothing, and the way back
  is a new ballot. Two cases (a withdrawal of a withdrawal; a withdrawal and then a new ballot) and a plant in
  each language cover it.
- A poll is outside the kernel (a tally whose rule and close its own opening row states). ADOPTING.md says so.
- OPEN: the door model (the Constitution's `door.py`, not in this repository).
- The reference: `window.unwithdrawn`, `window.ballot_words` and `window.author_apart`; 31 new rows of
  `window_adversary.tsv` (112 now, every earlier row unchanged); and `models/causal_kernel/check_window_rows.py`
  (those rows in arrival orders, eleven planted breaks, the OPEN list). Eleven new crate plants in
  `tools/kernel_crate_plants.sh`.
**The heads of a count, and the reader's line** (the heads ruling of 2026-11-26, H1 to H8). The mesh is
rebuilt fresh, so no old row has to keep concluding: many answers change, each listed here. Public API:
`seat::is_election` and `line::LineSpec::acknowledges` (a default method) are new; `line::settle_with` and
`line::void_with` take `never_behind` (the acts the line never holds behind); `cut::Cut::new_without` is new;
`Seats::cut()` is the reader's cut where `own` is set.

- **H1, the newest heads.** A count is read at the newest of the heads it names (`seat::counted_heads`: a named
  head in another named head's past is dropped). Each must be a counted change over the row's own object, or
  its founding row. They must be exactly the newest counted changes over that object in the row's own past
  (`newer_head_in_past`). A counted change is what the reader's line reads as a counted act (an offer or
  unseat with `Conf::Group` on the object, naming a head, of any scope), and no self-admission. Concurrent tips
  are intersected. **Answers change:** a counted row now concludes nothing where
  - it names a head older than a counted change in its own past;
  - it names an old head beside the newest: the named heads must be an antichain, and a named head in another
    named head's past is refused, not dropped (adding an older head would otherwise narrow the body counted over);
  - it names a head that is no counted change: an acceptance, a withdrawal, a note, a version row.

  Rows that were honest under the old rule are refused too: a counted change of any scope moves the head. A
  duty withdrawal written at the head before the conferral it ends is one. Such rows are signed again at the
  newer head.
- **H2, no `over`.** A counted row is counted over its own object, and one stating another object (`over`)
  concludes nothing. The duty-only checks of the field (`duty_over`, the duty gate's) and `on_object` are gone:
  this rule and H1 cover them.
- **H3, no read-through.** A self-admission is no head a count may name, and no counted change a count must
  name. `counted_heads` no longer reads an authored head through. **Answers change:** a count naming a
  self-admission concludes nothing.
- **H4, no exemption.** Every row that changes a roster names the newest counted changes over its object in its
  own past, or concludes nothing:
  - a moderator's lone removal, whose signer must hold `moderate` at those heads, read with the withdrawals in the
    removal's own past (its laying down there);
  - a self-admission;
  - a resignation or laying down: a withdrawal of a seat over a community, among the rows it names;
  - the members' lift. It names the newest counted changes in its own past (the removal, as a rule) and cites the
    removal. `lift_voices` no longer asks the lift to name the removal's head (the test `rem.head() == r.head()` is
    gone). Its count is still taken over the members at the lift's own heads; the base is roster-kinds' follow-up.

  **Answers change:** a lone removal at an old head, or after its signer laid `moderate` down, concludes
  nothing (it concluded and was held out of force); a lift at the removal's head concludes nothing.
- **H5, the text's line.** `line::settle`, `line::void` and `line::versions` have no test of concurrency, and
  the line is read before the cut (`Seats`, `Cut::new_without`). **Answers change** on roster_fork's set-aside
  worlds: more versions are void for a reader until they are signed again.
- **H6, a reader's own rows are its acknowledgements.** `own_line` reads, besides explicit acknowledgements,
  every concluded row the reader signed or cosigned over the object (`LineSpec::acknowledges`; `SeatLine` reads
  the row's object, its room, or the object of the row its `of` or `target` names). Each acknowledges the
  counted acts in its own past. **Answers change:** a member that wrote no acknowledgement holds a fork from an
  old past void, behind its own admission.
- **H7, narrow liveness** (retired by the tips ruling of 2026-11-27, below: the self-fork void subsumes it;
  `acked_behind` and its plant are gone).
- **H8, no caller-synthesised heads.** A row of no object, a note, or a cosignature naming itself is no head of a
  count. A store presents its real rows (the founding record and its counted changes) and names the newest
  counted changes. `examples/persist_paths.rs` presents a ballot so.
- **An election's seating** (`seat::is_election`: an offer, `Conf::Group`, policy `Policy::Ranked`) is a roster
  change. H4 applies: it names the newest counted changes over the room in its own past as its heads, or concludes
  nothing. It sits on the reader's line by those heads, by the ordinary rule. Only H1's reading of the count at the
  heads does not apply: its count is its election's (election2 fixes the electorate by the election's id and
  vacancy). Every later counted row must name it. Ballots, their withdrawals, declines and receipts change no
  roster and name no head.
- **What a counted change is.** A roster-changing row that concludes under the policy the room's record binds to
  its act, however many voices that policy needs (`seat::change`). Besides a `Conf::Group` offer or unseat naming a
  head: a duty holder's own conferral of a duty over the room (`Conf::Own` or `Conf::Seat`, the lone holder's, on
  one voice), and, with the acts table on, a self-admission concluded under the room's declared protocol. Each is a
  head that later rows name, and counts read its seat (with (a)). H3 is unchanged: a one-key row under a policy it
  states itself meets no bound policy. A seat placed by a row that is no counted change is read by no count until
  a counted change has it in its past.
- **A lone duty holder with an offer of a duty seat standing confers no other alone until that offer is accepted
  or withdrawn** (`lone_offer_stands`). The offer is of any duty scope, to a key that has neither signed nor
  accepted it, and no withdrawal ends it. It counts for the lone test only: the key offered holds nothing until it
  accepts. Two holders at once are conferred by one row naming both. The lone-offer rule binds the honest line: A
  cannot confer alone twice without forking its own line. The reader's line covers the fork for every reader that
  acknowledged the first holder's seat. The two rows are the evidence a later count of the room can cite. Outside
  an election a fork has no automatic effect.
- **The fold at tips reads acceptances.** A tip's line holds the acceptances concluded after the tip that complete
  an offer at it (`Seats::tips_fold`, `tips_common`), so a seat completed after a fork is not lost at the fold.
- **Acceptances: a seat is two consents** (the ruling of 2026-11-26, (a), confirmed by the Constitution). A count
  is taken of the members at the newest named heads, plus each seat placed by an offer in those heads' past whose
  holder's own acceptance of it is in the counted row's own past, less every leaving or laying down in the row's
  past. `members_at`, `members_in_scopes` and the standing `removal_in_force` reads at a lone removal's heads read
  those acceptances with the heads' rows (`completing`). The bounds, each with a case:
  1. the offer is in the heads' past (an offer outside it is not among the rows read, so no seat is created from
     outside the heads);
  2. the offer is not ended in the row's past: a withdrawal of it or of the acceptance, a counted removal of the
     key with the offer in its past, the key's own end of its stay with the offer in its past;
  3. in a private room, an acceptance by a key whose stay there ended completes nothing;
  4. the acceptance is the key's own row, never a cosignature.

  The withdrawals in a counted row's own past are read with its heads too (a withdrawal is no counted change, so
  no head is read through). This replaces the lone removal's own subtraction of a laying down. A leaving ends the
  one seat it withdraws: a second live seat of the key in that scope stands (`left_in_past`, `seated_otherwise`).
  A duty laid down and taken up again by the holder's own acceptance of the same offer, in a lone removal's past,
  is its standing there. **Answers change:** a newcomer whose acceptance a count has in its past is in the count's
  base (three of five where it was three of four).
- **T at the fork point** (the third attack; the Constitution: "where two changes at one fork point would each be
  void by voices that signed both chains, the chain stands that the members seated at the fork point who signed only
  one chain built on; where there are none, neither is void"). It replaces S''’s rescue and tie, under which the
  longer side won where the same voices signed both (HC4: three keys erased an admission below the removal
  threshold by writing two rows beside it; HC1, the honest form, lost the admission too). A self-forked change `q` is
  void only where, of the members seated at its heads (its fork point), those who signed only the other side (the
  rows without `q` in their past, after the fork point, on a line through a change `q` is behind) outnumber those
  who signed only `q`'s side (`q` and the rows built on it). Equal, none on either side included: neither is void,
  and the fold and the reader decide. Depth decides nothing. A key that signed both sides is in neither count; a
  packed key, not seated at the fork point, is in none; a member that has since left still counts by what it signed
  while seated. The beneficiary of a row is no evidence for its side: a key's own acceptance, and its yes on an offer
  seating it, count it for neither. A merge of both lines is on neither side, and is not void for being built on a
  void change: it reads its count without it, as any counting row does. **Answers change:** HC1, HC2 and HC4 keep the
  admission (a tie); honest merges naming a cheap tip or a packing chain beside the newest head conclude (they were
  cut by the closure); a room founded by one key whose founder admits alone from its founding head keeps the
  admission (residual (1)); two concurrent invitations by the same four both stand ((1′), honest concurrency); the
  cheap tip whose only other voices are the keys it seats is void, and the removal beside it concludes; the window
  row whose closer is concurrent with the siblings keeps them (C, D and E signed only their side). Plants
  `t_unread`, `fork_by_depth` (the S′ form) and `t_counts_beneficiary`, each with a crate plant; retired:
  `rescue_unread`, `tie_unread`, `rescuer_signed_both`. Cases: HC1, HC2, HC4, HC6, the packed keys on a long fork, a
  single-chain member that has since left, and the window's closers (wc).
- **What T counts** (the fourth attack; the Constitution's reading of T in the text's terms). T's count was
  stuffable: the siblings' beneficiaries counted for the siblings through a post or a cosignature on a withdrawal
  (reopening the window once the lone holder had signed a later change), and a change citing an honest concurrent
  post recruited its author. Now: (a) only counted changes count, through their counted voices (CC 2.7.7: a voice is
  a signature a counted row counts); posts, acknowledgements, content and acceptances count for nothing. (b) Only
  changes on a side: the competing line (the changes `q` is behind and those they name as heads, back to the fork
  point) and the changes built on it; what a row cites is its author's choice, and a member is not recruited by
  being named. (c) A member speaks for a chain only through a voice resting on a seat it held at the fork point (its
  member voice in a member count; a duty voice only for a duty it held before the split), or one granted by the
  other line's own non-forked change; a seat from the self-forked side, or from a sibling fork, is no standing.
  **Answers change:** the window row whose closer A signs with B (whose moderate seat is the first conferral's) is
  closed for every reader (moderate A, B and F; the siblings and the withdrawal void). Plants `t_counts_posts`,
  `t_counts_sided_seat` and `t_strict_standing`, each with a crate plant; the crate's `t_counts_beneficiary` plant is
  on the exclusion line itself. Cases: WT1 to WT4, RC0 to RC5, BN (a beneficiary that holds another duty at the fork
  point), RC7 and its guard.
- **Beside the residual, not part of it (RC7, the Constitution's ruling (i)).** "A counted change is void where every
  voice that made it has gone on to build without it and the members who built only on the other line outnumber
  those who built only on this one. Those voices could have removed what the change seated by their own count." What
  is lost: there is no removal row, so nothing to lift or contest; the evidence is the abandoning keys' two
  concurrent rows each. What is kinder: a void admission is no end of a stay, so in a private room the key it seated
  is not barred by finality. Its guard: where not every voice built without the change (one of them built on it),
  the change is not self-forked and stands.
- **The residual, stated** (as of the tips ruling below). ONE residual, in three shapes, each only for a reader with
  no row of its own over the room (a member is never such a reader, by H6):
  1. no member seated at the fork point signed exactly one chain (a room founded by one key; every founder
     colluding; a fork-point member that signed neither chain counts for neither): T is a tie, both chains are kept,
     and only a reader's acknowledgement decides;
  2. a silent colluder's packing chain under the same protocol (a fork whose voices never acknowledged the honest
     line, so nothing is self-forked): the fold seats the chain's admissions, and a long enough chain outvotes;
  3. a newcomer admitted on the fork, which acknowledges the fork and holds the honest rows behind its line: it takes
     the group's past from its admitter (CC 3.3.4: "A node new to the group, or one with no acknowledged head of its
     own, takes the group's past from a current member, who vouches for it under their own signature"). Read by
     itself, such a newcomer holds the honest admissions behind its line and reads the fork's roster alone, not the
     fold; on a fork S″ voids it reads the honest roster and its own seat is void.

  Stated beside it, not part of it: a count that omits a newcomer's acceptance its signers have seen, and needs the
  smaller base, concludes: it does nothing its signers could not do a moment before the acceptance arrived. And the
  lone holder's window: a lone holder that forks at the head of its own first conferral is one key that said two
  things; the sibling is behind no line until a reader acknowledges a change built on the first, and the two rows are
  the evidence a later count can cite. The window is closed for a reader by any later counted change that reader has
  acknowledged, and for every reader once the lone holder itself signs a later change; a change concurrent with the
  siblings closes nothing (and the siblings are then read by T, like any self-fork).
  "A sibling that meets its count is lawful" is weak where one key is the whole count (a lone holder, a room of one, a
  self-admission): there siblings cost nothing to write; the lone-offer rule covers the honest line, the fork is
  evidence, and the next counted change closes it.
- Cases: `models/causal_kernel/check_count_heads.py`, rewritten: 69 cases by rule, 7 of them EDGE, on
  acceptances, the lone offer, the self-fork and a room of one besides H1 to H8; three of roster versions; the line
  read directly; 23 planted breaks. Attack 35 reads them; the fixtures carry them, each with
  its reader. Existing cases rewritten so that every counted row and every seat's end names the newest counted
  changes (`seat.honest`): `check_agent_removal`, `check_duty_seats` (the version and self-`of` heads now hold
  nothing), `check_room_keys` (a merge is a counted change), `check_readmit`, `check_removal_in_force`, attack 6
  and the checkpoint price. `check_removal_in_force`: five rows now conclude nothing with the roster unchanged
  (their signer holds no `moderate` at the newest counted change they must name), listed in its `NOW_NOTHING`;
  the two no-cascade rows that have x in their past and not the laying down that puts x out of force conclude
  nothing (a row's standing is read from its own past), each with a sibling that has the laying down in its past
  and is in force.
  `check_room_keys` gains two acceptance cases (bounds 2 and 3). Crate: `tests/fold.rs` and `tests/policies.rs`
  name counted heads, and a unit test of the line in `line.rs`. The generators of `tests/fast_paths.rs` (`ballot`,
  `seat_world`) and `examples/persist_paths.rs` (`ballot`) present real rows: a founding record declaring a
  `consensus_protocol`, every other seat a counted admission under it or under `community_invite` (signed by the
  joiner, or completed by its own acceptance), and heads at the newest counted change, with no version rows;
  `group_count`'s comparison takes its members and voices from the generator, not from the rows. A crate plant
  for each rule above (`tools/kernel_crate_plants.sh`).

**The tips of a count, the self-fork void, and a sibling-safe line** (the ruling of 2026-11-27, after the review of
58b). The intersection of a count's heads and H7 are replaced.

- **The fold, not the intersection.** The members at several heads are the fold of their lines (`Seats::tips_fold`,
  the guarded fold of CC 2.7.8): `members_at` reads the seats over the union of the heads' pasts. One head reads its
  own line as before. **Answers change:** a count naming two concurrent admissions is taken over both newcomers (five
  of nine where it was five of seven); a merge row needs the newcomers' signatures.
- **The self-fork void (S'').** A counted change in a counting row's past is void for that row where every counted
  voice of it acknowledged, in that past, a counted change it is behind (`seat::void_changes`): it is no head of the
  row, need not be named, and adds nothing to the row's members. A change built on a void one is void. **Rescue:**
  the void does not reach a change that an honest continuation in the row's past extends, one with a counted voice
  that is no forker, was a member at the change's heads, and was not seated by the fork. **Tie:** two chains that
  would void each other, with no single-chain member on either side, are both kept. This is the ONLY automatic
  effect of a key signing two things outside an election, and it voids a change, never a key.
- **The regime of a protocol-change tip.** A tip that is itself a change of the record's protocol is read under its
  NEW protocol, so tips on either side of the change are two regimes and wait (the text's wait rule): a fork packed
  under the old protocol does not fold into a count under the new one.
- **The reader-line exclusion.** When a reader reads a counting row, the changes void for that reader by its line
  are left out of the row's fold and heads too. The reader's roster is read over the rows as they conclude for that
  reader (`seat::for_reader`, `Seats::for_reader`): a count that stands for its reader and not for a reader with no
  row is in that reader's roster, and one refused for it is not (CC 2.7.9: "A reader's own acknowledged head closes
  older heads for that reader only"). A counted row the reader signed does not acknowledge the changes void for it
  (a fork head it had to name).
- **One line, sibling-safe** (CC 2.7.8 as amended). A counted change is behind an acknowledged change c only where
  every head it names is strictly in the past of c's OWN heads, and it is not in c's past (`checkpoint.behind`,
  `line::settle`, `line::versions`, `head::View::behind`, `purge.View.behind`). A sibling at c's own head is behind
  no line. The same definition serves the reader's roster and the row's count. **Answers change:** a version or act
  at the same head as an acknowledged one is no longer void for that reader; a fork at the head of the reader's
  newest acknowledged change stands for it until it acknowledges a change built on that one. On roster_fork's rule
  M worlds (every set of up to three versions, every reader: 330,909 answers), against the line that voids only
  concurrent versions (the rule until 0.5.0): 116,420 answers differ; 116,020 hold FEWER versions void (siblings of
  the acknowledged version now count: 62,605 with the same tip roster, 53,235 not listing a member the narrower
  roster listed, as more tips wait, 580 listing a member a sibling admitted); 400 hold more void (versions written
  behind: every head they extend strictly in the past of the acknowledged version's own heads), all 400 with the
  same tip roster. Against the H5 line (no concurrency test, siblings void) 149,966 answers differ, every one
  holding fewer void.
- **A reader's roster reads S'' too** (the second review of 58b). The changes self-forked over the rows a reader
  holds, as if one row had them all in its past (`roster_void`), cut nothing and seat nothing in its roster: a void
  change neither adds nor removes members. **Answers change:** a self-forked removal at an old head no longer strips
  the members it names for a reader with no row; a packing chain's keys are not listed. Plant `void_cuts_in_roster`.
- **A self-fork is a row signed without the change in its past.** A voice of q forked against q where a row it
  signed WITHOUT q in its past acknowledges a change q is behind; a merge naming both lines is no fork.
- **The rescuer signed one chain only** (superseded by T at the fork point, above). A key that is a counted voice of
  q's makers (or of their chain back to the fork point) did not rescue q. Plant `rescuer_signed_both`, retired.
- **A founder's seating is a regime of its own.** A tip that changes the record's protocol OR its founder set (a
  founder's seating) splits regimes, so concurrent founders' seatings wait at their common members; a rename or other
  record change does not. Plant `regime_protocol_only`.
- **The versions form folds.** The roster of several roster-version tips is the text's fold (roster_fork's
  `fold.fold`), not their common members. On rule M's worlds, of the 53,235 answers that no longer listed a member
  under the common-members form, 52,530 are a sibling tip's removal (the removal arm) and 705 were the common-members
  form dropping a member a tip added in one regime; with the fold, those 705 list the member, and the class is the
  removal arm alone (52,530 not listing a member, 2,035 listing one a tip added, 61,855 the same roster).
- **The lone holder's window, stated.** A lone holder may add lone conferrals beside its first until the room's next
  counted change; each is a row by one key that said two things at one head, and the two rows are the evidence a recall
  cites (the members recall any duty holder, however seated, CC 4.5.13). The window is closed for a reader by any later
  counted change that reader has acknowledged, and for every reader once the lone holder itself signs a later change;
  a change concurrent with the siblings closes nothing.
- **Acknowledging never un-voids** (CC 2.7.9; `checkpoint.own_line`, `line::own_line_with`). A row the reader signed
  acknowledges the counted acts in its past that are not already void for the line its earlier rows (in its own past)
  drew, nor void for the row itself. Naming a change as a head adopts nothing. Plant `ack_unvoids`.
- Cases (`check_count_heads.py`): the round tables' rows (the H7 shapes, the strip, the room of one, the hostile
  signer, honest siblings, packing, the tightened protocol, L' and its variants, S'' against itself, the silent
  colluder for three readers). Plants: `self_fork_unread`, `rescue_unread`, `tie_unread`, `meet_tips`,
  `regime_before_change`, `reader_exclusion_unread`, `ack_reads_void`, `line_not_sibling_safe`, each with a crate
  plant. Retired: `ack_excuses_none` (H7) and `line_after_cut`.

**The act-to-policy binding, step 3: the refusal, and the room's declared protocol** (the Constitution's
`governance_policy_acts.tsv`).

- **The refusal.** With a law that carries the acts table (`SeatLaw::acts` `Some`), a counted row is counted
  under the policy its act may take, never one it states otherwise (`seat_rule`'s count and the fold at tips read
  it through one function). The act comes from `act_of`.
  - For a `fixed` act the row may state the one row or none, and is counted under that row.
  - For a `row` act it must state one of the rows listed.
  - A counted row over an object with a kind whose act has no row, or that states another policy, concludes
    nothing.
  - A law with `acts: None` leaves the binding to the caller, as before. The `tables` fixture's law is such a law:
    the roster instances (`roster.py`'s `R:...` names) are not bound to acts yet.
- **The room's declared protocol.**
  - New: `SeatRow::consensus_protocol()` (default `None`), the protocol a community's founding record declares
    (CC 3.3.4), read on the founding record only. New: `seat::protocol_of(get, obj)`, the one read of it, for the
    refusal and the room-key rules. The door refuses a record that declares none, or one outside the protocol
    table (`federation_community_consensus_protocol_violation`); handed one, the kernel concludes nothing under
    `cosigned_act`.
  - **BREAKING for an exhaustive match on `seat::Policy`**: `Policy::Protocol` is new. It is the policy table's
    protocol rows (`cosigned_act`, `community_remove`, `wa_adjudication`, whose enact cell reads `protocol`),
    counted under the founding record's protocol and never one a row states. Where the record declares none,
    they conclude nothing.
  - A counted admission or removal over a community therefore concludes only under `community_invite` (the
    two-path) or the room's declared protocol. The protocol words are policy words of the law (`majority`,
    `two_thirds`, `one`, `quorum` in the reference).
  - The reference's communities declare `two_thirds` on their founding records (the builders' default). Before,
    `seat.py` read `community_remove` as two thirds for every room.
- **Answers change:**
  - an admission or removal stating a policy its act may not take (`accord_halt`, say) concludes nothing;
  - a removal is counted under the room's own protocol: of four under `majority`, three remove and two do not;
  - a room whose record declares no protocol concludes no removal and no `cosigned_act` admission;
  - a counted row of a scope that is no act (a seat no act names) concludes nothing.
  `check_agent_removal.py`'s case of a non-member seat presents that seat as a detector seat (`detect:author`),
  the one such seat the table binds. Its answers are unchanged. `check_duty_seats.py`'s `gate_policy_unread` and
  the crate's "the duty gate reads no policy" are retired: with the table the refusal does that work first.
- **An infrastructure community** (the acts table at rc23 `4c165f8`):
  - New: `SeatRow::cohort_subkind()` (default `None`), on a community's founding record. `infrastructure` makes
    the object `CommunityKind::Infrastructure` (new); any other value, or none, makes it a community.
  - Its acts are the admission and removal of a founder's seat (`ScopeClass::Founder`) and of a node's seat
    (`ScopeClass::Node`), each under the group's declared protocol, fixed.
  - New: `seat::NODE` (`node`), a roster seat of its own. It is on the roster (`Seats::roster`), no voice, and
    in no base, as an agent's seat is.
  - A node's seat over a community is no act the table binds: it concludes nothing there. Whether a node's seat
    needs its own consent is the room-key lane's rule.
- Built in later steps: a change of a room's protocol and `SeatRow::regime()` (step 5), and the narrow gates
  (step 4).
- The reference: `check_acts.py`'s 16 refusal cases, each with the table and without, and four planted breaks in
  `seat.py` (the binding, the stated policy, the protocol, the cohort_subkind). `tests/acts.rs` replays them.
  Five plants in the crate.

**The act-to-policy binding, step 4: the dispatch reads the act.** Where the law binds acts, the count is no longer
told what act it is by the policy a row states.
- The members' lift is told by its act (`act_of`: an offer naming a removal of the same seat), in the count and in
  the fold at tips. With no acts table, or over an object with no kind, it is told by its policy, as before.
- The duty gate reads the policy in force, not the stated one. A duty conferral stating no policy is counted under
  its act's fixed row, `duty_confer`. **An answer changes**: before, the gate refused such a conferral.
- The recall is told by its act: an unseat of a duty counted over the members (`counted()`, the body the row
  counts), as against the duty holders' withdrawal. The exclusion of the recalled holder from its base and voices
  keys on `Act::Recall`, and `Policy::Recall` is only the threshold the fixed `moderator_recall` row maps to.
  Under the table the two always coincide, because the table fixes each act's policy: a duty holders' unseat
  stating `moderator_recall`, or a members' unseat stating another policy, concludes nothing. So no planted break
  can tell them apart; the keying matters for a law whose table maps the acts otherwise.
- Unchanged, and the one exception: the election's seating is still told by `Policy::Ranked` (see step 3).
- One case in `check_acts.py`, one planted break in `seat.py`, two in the crate. No other answer of any case
  changes.

**The act-to-policy binding, step 5: a change of the room's protocol, and the regime.**
- **A change of the record** is the act `record_change`: a counted offer of scope `record` over a community
  (`ScopeClass::Record`), counted under one of the table's listed paths. `cosigned_act` is the protocol in force
  in its own past. A change that states `consensus_protocol` changes the room's protocol.
- **The protocol in force** (`seat::protocol_of(p, obj)`, which now takes the row's past `p`): the newest change
  in the row's own past, or the founding record's. A row that names the change, or has it in its past, is
  counted under the new protocol; a row beside it is counted under the old one. Where the newest changes
  disagree (two concurrent changes naming different protocols), no protocol is in force, and the row concludes
  nothing under `cosigned_act` or `community_remove`. A seat outlasts a change of protocol (CC 4.5.4): no seat is
  judged again under the new one. The notice `hard_case:community_consensus_protocol_change` is the caller's to
  emit.
- **The regime** (the reading: the room's protocol in force in the row's past; the act's policy is already fixed
  by the table). A counted row's regime is the room's protocol in force in its past, once the binding reads it.
  Each act's own policy is fixed by the table, so it is no part of the room's regime.
  - Tips that differ in it wait at the fold: tips on either side of a change of protocol do not fold, and tips
    of an admission and a conferral do.
  - A stated `SeatRow::regime()` is a consistency check only: one other than the protocol in force concludes
    nothing.
  - With no acts table the stated regime is read as before.
- **Answers change**: a removal or a `cosigned_act` admission naming a change is counted under the changed
  protocol, and tips across a change wait.
- The reference: `check_acts.py` has seven protocol-change cases, two tip cases, four planted breaks, and an act
  case and a query for `record_change`; all are in the fixtures. Four plants in the crate.

**The act-to-policy binding: the independent read's fixes.** Fresh mesh: answers change, and the cases are rewritten.

- **The protocol set is closed** (the Constitution's `consensus_protocols.tsv`, copied into `data/` at rc23
  3670faa). A room's protocol is one of `founder_only`, `unanimous`, `majority`, `quorum:{m}/{n}` (`1 <= m <= n`,
  whole numbers of one to nine digits, no leading zero), `weighted:{rubric}` and `open:self_admit`: new
  `seat::RoomProtocol` (`parse`, `body`) and `seat::PROTOCOL_KINDS`. A word outside the set is no protocol: a
  protocol row counted under it concludes nothing, and a change of the record naming it (`accord_halt`, say)
  concludes nothing. The law's policy map no longer reads a protocol word. `two_thirds` and `one` are no protocols.
- **A quorum's number is the record's**: `quorum:{m}/{n}` counts `m` voices, read from the word; a weighted protocol
  reads the weights and the threshold of the record that declares it (`SeatRow::weights`, `SeatRow::need` on that
  record). A counted row's own `need()` is never read under the room's protocol (before, one key stating `need = 1`
  admitted or removed under `quorum`).
- **The body of a count under the protocol is the protocol's**: the members, or the founders for `founder_only`. A
  protocol row whose `counted()` (default `member`) is another body concludes nothing. `founder_only` states no
  removal, so a removal under it concludes nothing.
- **The body of a recall and a withdrawal is the act's** (CC 4.5.4 (iv), 4.5.13): an unseat of a duty counted over
  `duty` is the duty holders' withdrawal, one counted over `member` (or none) is the recall, and one counting any
  other body (`agent`, one duty's holders) is no act, so it concludes nothing where the binding is on. Before,
  three agents recalled a person moderator, and two of a duty's own holders withdrew it.
- **`kind_of` is total over founding rows**: a founding row whose scope the kinds map does not name founds a
  community (before, `club`, `founder` or `owner` gave no kind, and the binding was off in that room). `None` only
  for an object with no founding row.
- **A node's seat stands by scope and kind**: a counted seat of scope `node` over an infrastructure community
  needs no acceptance. Every other seat needs the seated key's own. `SeatRow::consent_one` is removed (it waived
  the acceptance for any offer): an adopter implementing it deletes the method.
- **The election seats `moderate` alone**: a ranked offer of another duty is that duty's conferral (and concludes
  nothing under the ranked policy, which the conferral's fixed row does not take). The reference's `act_of` answers
  no act for a counted row with no scope, as the crate does (it raised).
- **The protocol in force** (`seat::protocol_record`, new; `protocol_of` reads it): the order among changes of the
  record is read over the concluded rows of the row's past alone. A change naming only a row that did not conclude
  is concurrent with what that row names (before, the crate read the whole graph and the reference the concluded
  rows: the read found a removal one concluded and the other refused). Two newest changes agree when they state
  the same protocol with the same numbers.
- **The roster instances' binding is a parameter** (`roster.Spec.bound`, False for the five; `seat.binding`):
  importing `roster.py` no longer switches the binding off process-wide.
- **An infrastructure community** (CC 3.1.3.2 and 3.2 read through, the Constitution's final correction; it
  supersedes the P1 redo's computed M and the cap). The record states `quorum:{M}/{N}`, M an absolute count of founder
  voices, at least 2 (`RoomProtocol::parse_in(w, true)`). Every count there is over the `founder` seats at the row's
  heads (`counted()` `founder`; nodes in no base) and takes M voices. The record MUST be entrenched
  (`consensus_protocol_entrenched`): a founding without the flag concludes nothing.
  - **Founder seats are added only by a founders' amendment** (or the stalled recovery widening): a change of the
    record that seats the new key (`to()` the key, `role()` `founder`), is signed by it, and is counted at the present
    M. One that leaves the founders at or below the word's N keeps the word unchanged; one that would leave more
    names a new word in the same version, N the founders it leaves and M its strict majority (9 to 10 gives 6/10). A
    plain founder widening concludes nothing. The founding word states N = the founders the row seats.
  - **No weakening**: an amendment whose M is below the present M, or that moves `admission_quorum_basis` away from
    `founders` (`SeatRow::admission_quorum_basis`), concludes nothing; equal or stronger restatements conclude. (A
    family's entrenchment refuses any change of the protocol: the two readings are kept apart, by kind, in
    `entrenchment_allows`.) So the growth 2/3, 3/4, 3/5, 4/6 goes one founder at a time, each counted at the previous
    M; 2/3 to 3/5 at three founders is refused, and no room stalls itself by a record change. No version names a word
    whose M is below the present M, or is not its N's strict majority: a shrunk room does not restate downward (5/9
    at six: 4/6 refused). A room that lost founders refills its own seats while it is live, under the word in force
    (5/9 at six seats a seventh, an eighth and a ninth; a version naming 4/7 or 5/7 there is refused).
  - **Live** while the active founders number at least M + 1; otherwise **stalled**: the founders' count then admits
    and removes nothing (a founder, a node), and an amendment seating a founder, a widening by that count, is none.
    3/4 is live only at four founders, as 2/3 at three.
  - A founder's removal is an ordinary counted removal by M founders, and a resignation the founder's own; both leave
    the word as it is (its N documentary, its M binding). A lawful removal may leave the room stalled (3/4 down to
    three founders): the text's own consequence. 3/5 changed to 2/3 lowers M, refused stalled or live.
  - **Concurrent founders' amendments** (CC 2.7.8's wait, ruled): two concurrent amendments are concurrent versions of
    the record. Over a past holding both, no founders' count concludes (no removal, widening or node seating) until a
    version names both: a founders' amendment signed by every key the two seated, restating `quorum:{M}/{N}` for the
    founders it leaves (M not lowered), counted at the present M over the founders common to the two. The fold's
    roster at such tips is the kernel's usual fold (it is the counts that wait). Below N, two concurrent seatings
    each keep the word and together may exceed N: a reader holding both reads the founders common to them (pending
    the head rules' reader-dependent conclusion); each line alone acts (the residual).
  - An own offer of a `founder` seat over infrastructure seats nothing.
  - **Recovery when stalled**: the one row admitted without the founders' count (`SeatRow::bundle()`) is UNDECIDED:
    `seat::stalled_recovery` answers `stalled_recovery_needs_bundle`, with the checks listed for when the trust root's
    fold is in the kernel.
  - Not built: a key record that later adds `node` counted as a resignation; a founder's seat read at its seating
    row (no key record is a seat row here).
- **A removal under the room's protocol counts the other members** (the policy row `community_remove`: "the member
  being removed is not counted"; the protocol sheet's removal rules for quorum and weighted are the admission rule over
  the other members; `unanimous` reads its own): the key a removal names is neither counted over nor a voice, in every
  group (an infrastructure founder's removal too). In a room of seven, four others removing E are four of six; in a
  room of six, three others removing F are three of five, a strict majority (they were three of six). **Answers that
  move**: a removal by two of four (A and B removing D) under `majority` now concludes (two of the three others), and
  the cases are restated where they turned on it (the step-5 removals are read against a unanimous room; the community
  contested pair is two of three on each side; `check_readmit.py`'s removal reads a room of five). F3's self-only
  removal now follows from it. **The community floor applies to counted removals** (CC 4.5.13: "In a community the
  floor is never fewer than two voices, so one voice never decides who is in a room, whatever the size"): a removal
  takes two voices besides the member it removes, read from the policy table's `community_remove` floor cell (`2
  voices` at pin 6b7471d6, rc23 8c75ae7, where the Constitution corrected the cell's `none`): new `SeatLaw::removal_floor`
  (BREAKING, as `community_floor`), under any community protocol. So a room of two removes nobody by
  count (the edge; its members can leave), and in a room of three two remove the third. A family has no floor, and an
  infrastructure community's M is at least two.
- **A change of the record meets the protocol in force and the standing default together** (Q1: the table's
  `cosigned_act&default_standing`, fixed; policies joined by `&` are each met, the stricter decides). A row stating
  another policy (`default_content`, say) is refused: the `default_*` rows are classes of content change (the table's
  new `change` / `content` and `change` / `irreversible` rows), no choice for a record act. So a group weakens its
  protocol only by meeting its present one: A, B and C of a unanimous room of four do not change it.
- **No one-voice community protocol** (Q1, CC 4.5.13): a community's record may not declare `quorum:1/{n}`, nor a
  weighted record one of whose weights reaches its threshold, at founding or in a change
  (`seat::community_protocol`; `federation_community_consensus_protocol_violation`): nothing concludes under it.
- **`founder_only` is no community protocol** (Q3): a community naming it concludes nothing. It is a family's.
- **The family** (CC 3.3.4, 3.1.3.2, 4.5.12.5; the Constitution's family rulings and F1 to F5; the tables at rc23
  2b509c8, policy pin d9f0d0a9). New `SeatRow::group_kind()` (default `None`, a community): a founding record of group
  kind `family` founds a `CommunityKind::Family`, whatever its scope or `cohort_subkind`. A family is keyless: nothing
  signs as it (its `family_key_id` is no voice).
  - **Founders** are the members whose `founder` role stands at the row's heads, read as for any count: the founding
    record's roles (its `duty_holders` entry `founder`, the signers it names) and roles conferred later, less
    demotions and leavings. A member is admitted with the role, or promoted, by an offer of scope `founder` counted
    as an admission, which seats nobody without that member's own acceptance (F1); one row admits a member with the
    role (an admission of the member seat carrying `role: founder`, `SeatRow::role()`), seating both on acceptance. A demotion is an unseat of
    `founder` counted as a removal; a founder lays its own role down by its own row (a withdrawal naming `founder`).
    A resigned founder holds no authority.
  - **Acts** (the table's family rows: admit, remove, record_change, dissolve, each under `cosigned_act`): every
    protocol of the set, `founder_only` and `quorum:1/{n}` included, with no floor of two voices. Under `founder_only`
    each act takes one active founder (`counted()` `founder`): an admission with the joiner's acceptance; a removal
    (and a demotion) one other than the key it names, so two founders removing each other concurrently is CC 2.7.7
    rule 5's contested pair (both are out); a change of the record, its protocol included. A removal naming only its
    own signer, on that signature alone, concludes nothing (F3: the resignation is the leaving).
  - **No duty seats** (F4): a family record carrying a duty map (any entry but `founder`) concludes nothing
    (`duty_holders_on_family`), and no moderator arm applies (a lone founder holds no `moderate`).
  - **No last-founder refusal**: a resignation is never refused, nor a removal that leaves members and no founder.
    Under `founder_only` the family can then do nothing (its members can still leave, and it dissolves when the
    last has); the way out is a founder promoting another before leaving (F2).
- **The contested pair** (CC 2.7.7 rule 5; CC 2.6.1.9, 2.6.1.11; ruled): counted removals that each remove a voice the
  other needs, concurrently, are both out of force, and every seat stays: a voice concurrent with its own removal is
  no voice (`contested_out`, the well-founded fixed point over the end rule, carried into the readings of a line like
  the lone removals out of force). Two family founders removing or demoting each other stay; four infrastructure
  founders under 3 stay four. A stuck family is not reachable by two members acting in good faith at the same moment.
  The one-sided case is no pair: of five under 3, f1, f2, f3 removing f4 and f1, f2, f5 removing f3, the second needs
  nothing the first removes and stands, and the first falls. A contested pair of counted removals leaves the roster as
  it was, and a later count that names both decides (pending the head rules' reading of a past holding both). It
  governs every group (CC 2.7.7 is not scoped by kind; rules 4 and 5 together: "both in force" by the cut alone let
  each cut remove the voice that made the other count). A removed key's concurrent voice counts at its own head and
  is not in force from the removal's head on: a removal voids a voice of another only where that other counts from
  the removal's heads on, so a pair at one head is contested, and at different heads the earlier stands (a case). A
  moderator's lone removal is judged by the end rule and its receipts, not here. **Answers that change**: a
  self roster's two keys evicting each other (the stolen-key stalemate) is a stalemate by rule 5 as well as by the
  silence condition, until a key the thief cannot evict or the owner's recovery path settles it; and a forged
  counter-removal by a seated key with a removed key's old voice, at the head of that key's removal, no longer
  unlists the member it targets: the two removals contest each other, so for a reader with no acknowledgement the
  removed key is listed again until a count naming both, or a receipt by a voice neither removes, settles it. That
  suspension is the forgery's cost now (it was an unlisted honest member): the counter-removal only contests where it
  meets the room's count itself, so in a room of any size it takes a real share of the room to do it. A reader that
  acknowledged the honest head is not moved. Two agent moderators' lone removals of each other at one head are rule
  5's pair too (CC 4.5.13), judged by the receipts' path: neither in force and both agent seats kept, for a reader
  with an acknowledgement and one without; an agent's receipt is no receipt; a person's receipt settles it for the
  one it receipts.
- **A family founder's leaving ends its role** in a row with the leaving in its past, whatever head that row names;
  `role: founder` is read only on a counted admission of the member seat in a family (and on an infrastructure
  founders' amendment), never on an own or uncounted offer and never elsewhere (a row carrying it elsewhere
  concludes nothing).
- **Entrenchment** (F5, every group): new `SeatRow::protocol_entrenched()` (`consensus_protocol_entrenched`, an
  `Option<bool>`: a change that states none leaves the flag as it is). Under `weighted` the weights and threshold
  are the protocol: on an entrenched record restating either concludes nothing; where not entrenched, a restatement
  is a protocol change counted under the weights in force. On an
  entrenched record in force, a change of `consensus_protocol`, or of the flag, concludes nothing; every other
  amendment (a rename, a role, metadata) concludes under the protocol; admission and removal are unaffected.
- **Dissolution** (the act `dissolve`, family and community, with a record change's policy; read through the reader's
  line once the head rules give it: a stale-head dissolution is void for a reader that acknowledged a later change,
  pending): new
  `SeatRow::dissolves()` (`dissolved_at`). A dissolution is counted at the newest heads in its own past; once it is
  concluded every seat over the group ends and no row over it concludes (the text's `group_dissolved`).
  `Seats::dissolved(o)` also answers a dissolution with no signer: every member has an end of their seat.
- **Founders of an infrastructure community** (H5): the founding row's signers it seats (among its `to`), not every
  signer: a cosigner it does not name is no founder and seated in nothing. **A weighted record weighing a key twice**
  is refused at a change too (W1).
- **`open:self_admit` governs admissions alone** (the read's N1, Q2): an offer of the member seat. A change of the
  record is never counted as an admission under it (before, a non-member's own change of an open room's record to
  `quorum:1/1` concluded, and then one member removed another). The set states no removal under it, so a removal
  concludes nothing (before, two voices removed): an explicit exception, kept until Eric answers whether an open room
  may remove anyone.
- **The reading of `&`** (the Constitution's ruling): where the protocol in force states no rule for the act, read
  from the protocol sheet (`RoomProtocol::states`, seat.py `protocol_states`: an admission by its `rule` cell, a
  removal by its `removal_rule`, any other act by whether its count set is the members), the `cosigned_act` half of
  an `&` is no condition, and the other policy governs alone, never with fewer voices than the community floor
  (`SeatLaw::community_floor`, the policy table's `min_count.community`, two). So an open room changes its record
  under `default_standing`: two thirds of its members, never fewer than two. BREAKING: `SeatLaw` gains the public
  field `community_floor`; a struct literal without `..Default::default()` adds it.
- **The body an act counts is the act's own** (the read's N2), never the row's `counted()`: the members for an
  admission, a removal, the recall, the lift, the election and a change of the record; all the duty holders (`duty`)
  for a duty's or a detector seat's conferral and withdrawal; an infrastructure community's founders; an accord's
  holders; a self roster's own seat (a duty's conferral, withdrawal and recall keep their own gates: `duty`, the
  members, over the room). A row counting another body, or over another object (`over()`), concludes nothing where
  the binding is on (before, the one moderator alone admitted a key counting over
  `moderate`, and an accord holder counted over a scope it had given itself).
- **Weights** are compared as a set of pairs, and a record that weighs one key twice, or one key below zero, states
  no weights (a weighted count under it, or a change to it, concludes nothing; the crate's `u64` weight cannot be
  negative). An authored head (an outsider's own admission to an open room, read from a
  stated `open:self_admit` count) is read with the binding off only, as the reference reads none.
- **A change of the record names the record in force as its head** (Q4): it is a counted change, and the head rules
  (H1) ask it; built with `heads` (a pending case in `check_acts.py` until then).
- **The edge, stated** (ruled, P2): two concurrent changes of the protocol that disagree leave no protocol in force,
  so removals wait until a change names both tips under the protocol the common members had (the text's wait rule,
  CC 2.7.8, from the protocol side). No code.
- The reference: `check_acts.py` has 40 act cases, 139 refusal cases, 16 stand cases, 3 dissolution cases, 2
  undecided cases, 30 protocol words and 16 infrastructure words, the sheet's 18 answers, 57 planted breaks (42 new, one
  retired);
  four rows pending the head rules and `room-keys-fix` (A1: an old head's record change by removed members; A3 and
  P1-3: one founder's own offer; Q4: a change not naming the record in force). `check_room_keys.py`'s two-key count and
  `check_rosters.py`'s infrastructure instance (I1: the node in scope `node`, founding record `infrastructure`) are
  restated. Crate tests `protocol_set_replay` and `the_recall_is_told_by_its_act` (a law mapping `moderator_recall`
  to a plain threshold: the recall is told by its act). Fifty-one new plants in the crate, three retired (N read from the record, the cap, the recovery counted as a widening); those on changed text retargeted.

**One of each** (no public name changes; the fixtures and conformance runs are unchanged).

- `content` reads `conferral`'s three-way `any`, later-head test and stale-head test; its own copies are gone.
- `trust::reaches` and `EdgeIndex::reaches` are one walk over two sources of a key's edges.
- `window`'s thresholds are the seat's two comparisons (CC 4.5.13: strictly more than a fraction, at least a
  fraction), read by `seat::met`, each with a floor in voices and a choice of base. One answer changes in
  principle: `How::AtLeast` over an empty base is never met (before, a floor of zero was met by nobody). No
  case of the reference or the fixtures takes one. The fold's duty arm goes through the seat rule's count.
- `key_end::live` reads `covers_at`.
- `kernel/TEXT.md` was a copy of CC 2.7 at 1.0-rc19 and is a pointer to the Constitution's section.

**The end of a key record is outside it** (CC 2.6.2: "covers an instant t when its `asserted_at` <= t < its
`valid_until` ... an equal one covers nothing"; CC 2.4.1.1 on a rotation: "at or after its `asserted_at` and
before its `valid_until`"). Three answers change, all at the exact end; no generated world of the reference
reached one, so no earlier fixture answer moves.

- A rotation whose old-key instant equals the old record's end concluded and now does not (it names no
  successor). A row whose own instant equals the end of the record it names concluded and now does not.
- The door refuses a record whose end equals its own instant (`well_formed`: `from < until`; it was `<=`).
- One test, `covers_at`, for a key's liveness, a row's own instant and a rotation's; `key_end`'s closed test is
  gone. Reference: `key_end.covers`; five boundary worlds (`check_key_end.BOUNDARY`, in the `key_end` fixture),
  attack K11, plant `end_closed`; one crate plant on the door.

**The review of room-keys** (derived from CC 3.1.3.2, CC 3.2 and CC 4.5.13 on CIRISConstitution#224). Answers that
change, each with a case in `check_room_keys.py` and a plant in each language:

- F1: in a private room an ended stay in any roster seat bars every roster seat of that key (a room key is one
  presence in one room), after a removal as after a resignation. Before, a removed member could be admitted as an
  agent.
- F2: a scope that holds `member` (`founder`) is a roster seat for finality. Before, it was read as `registered`.
- F3: seats are compared by what they hold, not by name: a founder of scope `duty` admitted as a member too ends
  both by one withdrawal. Before, the two were two presences.
- F4: a key's own end of its stay voids its own consents that do not have the end in its past, a standing
  acceptance given earlier included, in every room. Before, a re-admission concurrent with a resignation that named
  the key's earlier standing acceptance seated it.
- F5: a withdrawal of an offer the key never consented to is a decline, and no end of a stay (`seat::stay_end`;
  a standing acceptance withdrawn before any offer named it, likewise). Before, declining an invitation, or an
  unsigned listed founding member withdrawing the founding record, barred the key for ever in a private room. The
  consent, and the offer that used a standing acceptance (of the same scope and object), are read from the
  withdrawal's own concluded past only (N1, N2 of the re-read): an offer that concludes nothing, or an acceptance
  written after the withdrawal, makes no decline an end. `stay_end` (crate-private) takes that past as an argument.
- RK1: a roster seat over a community needs the key's own consent under every protocol: an offer waiving it
  (`consent_one`) concludes nothing, except a node's seat over an infrastructure community (never a founder's).
  A node's seat is scope `node`, a roster seat (`seat.ROSTER_SEATS`), seated with no signature of its own, no voice
  and in no base. Until `kind_of` reads the founding record's `cohort_subkind` (the binding's batch), the call site
  is marked: the reference reads `cohort_subkind` there, and the crate, with no accessor yet, takes a group that is
  no community by its kind. `check_rosters.py`'s infrastructure node is seated in `node`; its plant now reads the
  node's seat as a member's with consent let through.
- RK2: over a group a member or agent seat is placed or removed only by a counted row, the founding record, the
  key's own end, or (an agent's key) a moderator's lone removal: one key's own row (`Conf::Own`) or a row under a
  seat (`Conf::Seat`) of such a seat concludes nothing, offer and unseat alike. A room of one still grows by its
  member's counted proposal and the newcomer's acceptance (a case), and in a room of two the founder alone can no
  longer remove the other (a count needs two voices and the removed member is a voice; the old `Conf::Own` route
  allowed it), which is right under RK2 and the same edge as "no lift in a room of two" (a case); an
  `open:self_admit` admission is a counted row
  and is unchanged (`tests/policies.rs`). Whether a counted row meets the room's DECLARED protocol is the binding's
  read (`act_of`), not this one.
- R-a: a counted row concludes whole or not at all: in a private room an admission naming several keys, one of whose
  stays has ended, concludes nothing for any of them (a case).
- Existing answers that move: `check_duty_seats.py`'s two lone-founder cases with an own offer of `member` (`ms`
  now concludes nothing; the first case's founder is no member after its withdrawal); `check_rosters.py`'s
  Inv_JoinerConsented mutation worlds (an admission with `consent` `one` over a community concludes nothing) and
  Inv_LeavingNotUndone, "leaving read as a withdrawal of the seat" (it now holds: the old standing acceptance is
  void; `roster_expected.tsv` updated in all three instances). The crate tests that seated roster seats by
  `Conf::Own` (`fast_paths.rs`'s ballot and seat world, `policies.rs`'s founders, `window.rs`'s and `seat.rs`'s
  generated groups) now seat them by the founding record or the room's counted admission (`community_invite`); the
  generators of `fast_paths.rs` are left as they were here, to be rewritten once on the `heads` lane.
- Not changed: the unreachable arm "a non-counted unseat is final" is gone (every roster unseat over a community that
  concludes is counted).

**A removed room key is not seated again** (CIRISConstitution#224, the steward's decision of 2026-11-25: "a removed
room key is not seated again. A person removed from a private room returns only under a new room key, by a new
admission", of any end of the seat, a resignation included; CC 3.1.3.2: "a member admitted again makes a fresh one").

- New: `SeatRow::private_room` (default false), the founding row's `membership` `private`. A founding row with no
  `membership` reads public.
- `SeatLaw::final_scopes` names `member` and `agent` as well as `registered` (the fixtures' law). A roster seat
  named there is final over a private room only, by an end that stands: a counted unseat of that seat (its count
  met over its own past, or not counted) with an offer seating the key in that scope in its past, or the key's own
  end of its stay (its withdrawal of the offer, of its acceptance, or of the founding row). The one mechanism,
  `revoked_before`, reads it; a scope that is no roster seat (`registered`) reads as before.
- **Answers that change**, over a private room only: an offer that seats such a key again in that seat with the
  end in its past concludes nothing (a re-admission after a counted removal of a person's or an agent's room key,
  after a resignation, after a founder's end of its stay); an acceptance of an offer seating the key with the end
  in its past concludes nothing (before, accepting the same offer again after withdrawing the acceptance re-seated
  the key). No existing case of the reference or the fixtures has a private room, so no existing answer changes.
- Unchanged: a public room's re-admission stands; a moderator's lone removal of an agent's key is never final (ruled
  on #224: finality is of a counted end or the holder's own end): the members' lift restores the same key and
  concludes, out of force the key is seated with no row, and a counted admission of the key under a lone removal in
  force and not lifted seats it; a duty laid down may be conferred again (a duty seat is not the room key's seat in
  the room: a reading).
- A row concurrent with the end concludes (the rule is by past). Beside a counted removal it does not seat: the cut
  voids it, a row naming both leaves the key out, and a later admission naming that row concludes nothing.
- Not built: the move of a room from private to public (no seat row carries it; whether a voice seated before the
  move keeps a final end is not stated); the voice's own key roster (#224: "a device key of a voice ended by the
  voice's own count is final for that device key"; a voice is a key object with no founding row, so no seat row
  says it is a private room's). The text's name for the refusal is `membership_room_key_ended`; the crate concludes
  nothing and names no refusal. A room is private or public by its founding row (a rule: no record change moves
  it), so no later version is read.
- **A key's own end voids its own concurrent voices**, in every room (ruled on #224: the rule a removed key's
  concurrent rows have, read for the key's own end). In `Seats`, a key's signature on an offer of a roster seat, or
  its acceptance of one, that is concurrent with its own end of its stay in that room (neither in the other's past)
  is no voice: the offer lacks that key's consent and seats nobody. The end is of one seat (the scope the withdrawal
  names, else its target's): the key's voices on its other roster seats are untouched, as are other keys' rows. **Answers that
  change**: a re-admission concurrent with the key's resignation concludes and seats nobody (before, it seated the
  key, also after a row naming both); a second acceptance of the same offer concurrent with the withdrawal of the
  first seats nobody (before, it seated: the key un-resigned by not naming its own withdrawal). The test is by past,
  never by what a row names. No existing case of the reference or the fixtures moves (every room was compared).

**A second seat row of one room key** (derived from CC 3.1.3.2 on CIRISConstitution#224). A second seat row of a key
already seated is a second basis for the same seat: one key, one voice, no refusal (as built). An end is the key's end
of its stay in that scope, not of a row: one resignation, like one counted removal, ends every seating of the key in
that scope in the end's past (`Seats`; the duty-seat reading of a resignation, read for the roster seat's own scope).
A seating concurrent with the key's own end is void by the rule above; one concurrent with a counted removal is cut,
as before; in a private room the end is final. **Answers that change**: a key seated by two rows that withdraws one
of them is out (before, the other kept it seated); a key that withdraws its acceptance and accepts the same offer
again seats nothing, in every room (the offer is in the end's past), and returns by a new admission (a public room)
or not at all under that key (a private room). A counted removal already cut every offer on the slot in its past. No
existing case of the reference or the fixtures moves (every room was compared).

**Two admissions of one person at once** (derived from CC 3.1.3.2 on CIRISConstitution#224, a residual): no answer
changes. Two admissions under two room keys at concurrent heads both seat, and each key is a voice in the room's count.
The kernel counts voices as presented; which keys are one person's is the binding, never a row, so the collapse is
the caller's until the voice's own key roster is built (ADOPTING.md).

A counted row concludes whole or not at all: in a private room an admission naming several keys, one of whose stays
has ended, concludes nothing for any of them.

The reference: `seat._revoked_before`, `seat.room_key_ended`, `seat.private_room` in `models/causal_kernel/seat.py`;
`check_room_keys.py` has 58 cases and no OPEN row in every arrival order (up to six rows, else 41 orders) and twenty-one
planted breaks; `roomkey.py` states the finding of re-admission under the same key for a public room and the refusal
for the same room declared private. Twenty-three plants in `tools/kernel_crate_plants.sh`.

## [0.4.0]

The first tag of the 0.4 line (`kernel-v0.4.0`), after `kernel-v0.3.0`. Several answers change, one public
enum gains a variant (`standing::Nobody::TwoOwners`: an exhaustive match breaks), and `SeatRow` gains
`duty_holders`. Known to be missing, each stated below where it belongs: the owner's statement on an agent's
duty seat is not read; four ruled readings of a receipt of a lone removal are not built; a counted window
clause over a duty that leaves an agent out has a case in the reference only (no policy table has such a
clause, so no fixture carries one).

**A founding record seats its listed members and its named duty holders** (CC 4.5.4: "A founding record seats
the duty holders it names, each by their own signature on it. ... The record names them in `duty_holders`, a
map from a duty to the set of members who hold it, each a listed member who signed the record.").

- New: `SeatRow::duty_holders` (default empty), a founding record's map from a duty to its holders, as
  `&[(Word, Vec<Key>)]`. A founding row (an offer whose object is its own id) with a non-empty map seats each
  key of `to` that signed it (signer or cosigner) in the row's own scope, `member` as presented, and each such
  key an entry names in that entry's duty. No count is taken, so no floor is asked and "no key admits itself"
  is not engaged: one, two or twelve founders run alike.
- A founding row seats by the signatures on it, with or without a map: a key of `to` that did not sign it is
  seated in nothing, and a later acceptance of the row does not seat it (CC 3.1.3.2's terminal reason
  `membership_founding_member_unsigned`); it joins by an ordinary admission. **An answer changes** for a founding
  row with no map: before, an unsigned key of `to` that accepted it later was seated. An entry naming a key that
  is not a listed signer seats nothing; the text refuses such a record at the door
  (`founding_duty_holder_not_signer`, CC 4.5.4), and the crate, handed one, seats nothing for that key.
- `SeatRow::scope` is now read on a withdrawal: a withdrawal of a founding record naming a scope ends that one
  seat of its signer's (a founder laying down a duty), and is no end of its stay. With no scope it ends every
  seat the row gives its signer, which is an end of its stay and ends the duty seats conferred on it in that
  withdrawal's past. A withdrawal naming a scope of an ordinary offer ends nothing unless the scope is the
  offer's. `seat::left_in_past` reads the withdrawal's scope where it names one.
- `seat::Live::scope` is the seat's scope. For an ordinary offer that is its scope as before; a founding record
  gives one `Live` per seat, with the same `offer`.
- The duty rules engage over a community whose founding row has a map naming a holder, as over a founding row
  of scope `duty`. A founding row of scope `duty` with no map is read as before.
- The chained founding presentation (one counted `member` row per founding holder; a lone founder's own
  `member` offer to itself) is withdrawn from ADOPTING.md, and with it the note that two founders had no
  presentation. Its cases in `check_duty_seats.py` that only showed that presentation are gone; the founding
  record's cases replace them.

The reference: `seat.found`, `seat.seat_scopes`, and `withdraw(..., scope=)` in `models/causal_kernel/seat.py`;
`check_duty_seats.py` has 58 cases (the founding record with one, two and three founders, a duty laid down, the
stay ended, a duty conferred after the founding, a counted removal, a counted duty withdrawal of a founding seat,
a founder with no entry, an unsigned listed member, an entry naming a key that is not listed) in every arrival
order, and ten planted breaks. Four new plants in `tools/kernel_crate_plants.sh`.

**The duty-seat rule reaches every room.** "Under the text a duty seat conferred by any path stands only while its
holder is a member." Before, the membership condition and the no-revival half engaged only over a community whose
founding row seats duty holders. Now, over any community (an object that is its own founding row), a seat whose
scope makes its holder a duty holder (`duty`, a duty the law names, one the record declares) is live only where
its holder holds the roster's seat (`member`, or `agent`) at the same reading, and a holder's own end of its stay
ends the duty seats conferred before it, as a counted removal does. `seat::stay_ended_in_past` reads every
community. Who may confer a duty is unchanged (the duty holders' count or the lone holder where the founding row
seats duty holders; the room's count otherwise, and "the members' count seats one" where no duty holder is
left). A node's detector seat is still not asked for membership. Answers that change: a room founded with
members only whose members' count confers `moderate` on a key that is no member seats nobody (the case of
`check_duty_seats.py` that said "not reached" now answers no); in `check_agent_removal.py` world A the moderator
is admitted before its conferral, so the roster there gains it, and no conclusion or window outcome of that world
changes. New cases: a member-only founding, a counted conferral of `moderate` on a non-member (nobody) and on a
member (seated), that member's resignation (the duty ends), its re-admission (nothing revives), and a counted
removal. Two plants in the crate.

**Two owners is none, in `standing::answers`** (CC 3.2: a key with two live owner-bindings naming different owners
has no owner; `seat::Seats::one` runs that rule). Where the rows hold a binding of the node to another owner than
the one the act's acceptance names, neither re-binding the other (one in the other's past without re-binding it is
still live), and no re-binding of that other binding in the act's past, the act counts for nobody: `Answer::Nobody(Nobody::TwoOwners)` (`"two_owners"`), new. Before,
the two bindings were read as two stints and the act counted under the one its acceptance names. Several live
bindings to the same owner are one owner, and a re-binding that names the binding before it is unchanged. A
binding is live at the act unless a re-binding of it is in the act's past, the reading `chain_answers` already
gives a stint's end; so an act whose past holds only the first owner's binding counts for nobody once the reader
holds a concurrent binding to another owner, and one whose past holds a re-binding of that other binding stands.
**Breaking:** `standing::Nobody` gains `TwoOwners`, so an exhaustive `match` on it must add the arm. The
reference: `chain_answers` in `check_conferral_two.py`, with six cases (`TWO_CASES`) in the `conferral_two`
fixture; two plants.

**Fixes from the review of 2026-11-25** (each with a case that failed before it and a plant):
- A moderator's lone removal concludes only where the key it removes holds an `agent` seat at the head the row
  names. Before, an unseat in scope `agent` of a person's key, signed by a moderator alone, concluded and cut the
  person's duty seats while its member seat stood. The lift's "restores" test is this same test now (a
  re-seating stands only on a lone removal), so the separate test in `Policy::Lift`'s count is gone.
- A counted unseat of a roster scope ends a key's duty seats only where an offer in its past seats the key in that
  scope: an unseat in scope `agent` of a person ends no stay and no duty. The same reading for an end of a
  moderator's standing.
- A withdrawal naming a roster scope is an end of the signer's stay only where its target gives the signer that
  seat (`seat::stay_ended_in_past` and `left_in_past` agree on it).
- `standing::answers`: two bindings to different owners where one is in the other's past without re-binding it
  are two live owners, so none (above).
- `window`: `Base::Scope(s)` leaves the agents at the opener's head out, as `Base::All` and `Base::Others` do and
  as `seat::count_members` does for every counted scope (ruled: "in no count" is out of the base and the voices
  for every scope a counted clause reads (a fraction, a floor). A clause one holder's act resolves
  (`How::One`) still reads an agent holder's act (ruled 2026-11-25): an agent holding `moderate` answers a
  moderation fallback, and the window closes as `answered`; and the moderators a window hears through
  `moderate` include it. A counted clause over `moderate` leaves it out of the base and the voices.
- E3 over seat rows: an end's head that is not held makes nothing later, in the reference and the crate alike.
- A chain of lone removals is read in polynomial time: `Seats::new` keeps the members at a head for the builds
  below it, and the seats that give a remover its standing at a head once per (head, object, remover) (PERF.md). The reference read a chain of six in 6.9 s; it reads twenty-four in 0.18 s.
- `Seats::holders("member", o)` may hold an agent that holds a seat whose `holds` include `member` (a duty of
  scope `duty` under such a table); a caller wanting persons applies `seat::persons` with the agents. Ruled: an
  agent's key may hold a duty and is no voice in any count, the duty's own included.
- The kernel does not read the owner's statement on an agent's duty seat yet (CC 4.5.4,
  `founding_duty_holder_agent_owner_unsigned`): the seat rows carry no owner of an agent's key. Until it does, a
  caller must not present an agent's duty seat without the owner's statement having been checked at the door.

**A moderator's lone removal is in force only while the end rule says so** (CC 4.5.13 with CC 2.4.1.1 and CC
4.5.5). Before, the seat walk asked only whether the removal concluded; nothing in `seat` read the end of the
moderator's standing. No signature changes.

Answers that change, in `seat::Seats` (`recs`, `stands`, `holders`, `roster`, and through them `members_at`,
`count_members` and `seat_rule`):
- A moderator's lone removal of an agent's key (a counted unseat of an `agent` seat that concludes on the
  moderator's one voice, and whose count is not met) is an act under its `moderate` standing. It is a live unseat
  only where the end rule of `conferral` (E2 to E8, `models/tla/CONFERRAL_END.md`), re-expressed over seat rows,
  gives it in force over the rows held. Out of force, it ends nothing, and the agent's key is seated again for that
  reader. The window it opens is unchanged.
- E7: the removal is in force where a seat that gave the moderator `moderate` at the head the removal names is
  live and has no end held. Nothing else keeps it standing (CC 2.4.1.1: "from the end's head on it is not in
  force"; "A receipt changes what is in force, never what counted, and it revives no act"): a seat taken up after
  the removal's head authorises nothing earlier, so neither the same offer accepted again nor a new conferral puts
  it back in force. A moderator seated again who still wants the key out signs the removal again. An end in the
  past of the head the removal names is not read (the seat was live there again).
- The ends read: the moderator's withdrawal of the offer that seats it in `moderate`, of its acceptance of it, or
  of its stay; the room's counted removal of it from the roster; the other holders' counted withdrawal of its
  duty. Each takes the removal out of force from the end's head on (E2), unless a receipt of it is held: a
  `SeatKind::Ack` whose `of` is the removal, by a duty holder at the head the removal names other than the
  moderator, without the end in its past (E8). A removal that has the end in its past (E4), or names a head that
  has the end's head in its past (E3), does not count. The end's head: the heads a counted end names; for a
  withdrawal, the newest counted acts on the room in its past.
- Before: a removal signed after the moderator's duty ended, naming the older head, removed the key for a reader
  holding the end; a removal made while it held the duty stayed in force after the duty ended. Now neither does,
  unless receipted.
- The three kinds of end, the moderator's own laying down, the counted removal and the counted withdrawal of its
  duty, answer alike: out of force unless receipted, for good. No seat row lifts receipts, so a co-holder's
  receipt keeps the removal in force after a counted end as after a self end.
- At tips each line reads a lone removal as the whole set judges it.

Not done: a count's own receipt (only duty holders' acks are read); a receipt by a key removed concurrently is not
voided; an end that is itself a lone removal out of force still counts as an end (no cascade).

The reference: `seat.removal_in_force`, `out_of_force`, `lone_act` and `count_met` (the group count, factored out of
`seat_rule`) in `seat.py`, which re-express the rule on seat rows rather than call `conferral_end.answers`; it reads
the rows' past only, so it is a function of the set. `check_removal_in_force.py` is new: 26 cases in arrival orders
and four planted breaks (the end not read; a receipt by the remover keeps it; a remover seated again revives
its removal; a removal the room's count carries read as the moderator's). Plants in
`tools/kernel_crate_plants.sh`. No earlier case changes its answer: no case before had a moderator's duty end
after its lone removal.

**An AI agent's key has a seat of its own kind: on the roster, in no count** (CC 4.5.13: an agent "acts under its
own key and has no vote"; "a recall and an election count its persons alone").

What a caller must change to compile:
- `SeatRow::removes_agent` is removed (it was added earlier in this Unreleased section and never released). An
  implementation that defines it deletes it.

New:
- `seat::AGENT` (`"agent"`): the scope of an agent's seat over a room. The reference's law names it a roster
  seat (`SeatLaw::roster_seats` is `["member", "agent"]` in the fixtures' law): a seat the room's persons place,
  not the duty holders.
- `Seats::roster(o)`: the room's whole roster, the keys holding `member` and the keys holding `agent`. Content,
  wraps and audience read it. `Seats::holders("member", o)` holds no agent.
- `seat::persons(m, agents)`: `m` less the agents' keys, public so that a caller counting over its own roster
  does the same.

Answers that change:
- `seat::count_members`, and through it `seat_rule`, `group_count`'s contract and `Seats::tips_fold`'s count:
  the members a count is taken of are the keys of the counted scope at the heads less the keys holding `agent`
  there. An agent's key is no voice and is not counted over in any count of the room (an admission, a removal,
  a duty conferral or withdrawal), whatever other seat it holds. A key in `member` is counted as before. A
  caller of `group_count` subtracts the agents itself.
- A duty seat conferred alone (`Conf::Own` or `Conf::Seat`) stands only if its signer is the one duty holder
  who is a person: an agent holding a duty is no holder that rule reads.
- `window::rule` and `window::outcome`: `Base::All` and `Base::Others` are the counted scope less the agents at
  the opener's head. The window's context no longer carries the keys an opener removes: the key a lone removal
  removes is an agent's and so in no count.
- A moderator's lone removal (above, CC 4.5.13) is a counted unseat of one key's `agent` seat; the seat's scope
  says the key is an agent's. Its lift's re-seating row is an offer of scope `agent`, and the "restores" test
  reads that scope at the head.
- The duty-seat rule asks for the roster's seat: for an agent that is its `agent` seat. An agent's withdrawal of
  its `agent` seat is an end of its stay (it ends the duty seats in its past), and a counted unseat of that seat
  ends them as a removal of a member's does. At tips the duty seat of an agent follows the folded `agent` seat.
- `content` reads no seat row, and is unchanged: the caller's `SeatAt` marks for an agent's rows come from its
  `agent` seat, and a host reads the audience from `Seats::roster`.

The reference: `seat.AGENT`, `Seats.roster`, `seat.counted_keys` and `agents_at` in `seat.py`; `window._base`
reads `counted_keys`. `check_agent_seat.py` is new: 28 cases in arrival orders and seven planted breaks (an
agent a voice; an agent counted over; a lone removal that reaches a person's seat; one that reaches a key with
no agent's seat; a roster cut of a scope the key does not hold; a withdrawal naming a roster scope its target
does not give; a window scope that keeps its agents). In `check_agent_removal.py`
every agent's key is admitted in scope `agent` and its removal is of that scope, and the case table reads
`Seats.roster`. One answer changed there: after the lift, an admission signed by one person and the agent (of
two persons) was counted over the agent and concluded, two voices of three; the agent is no voice and is not
counted over, so it is one of two and concludes nothing. A case beside it, the same admission signed by both
persons, concludes. The plants `seated_voice` and `removed_counted_over` of that file are the plants
`agent_voice` and `agent_counted_over` of `seat.py` now, since the rule they broke is the agent's being in no
count. In the crate the plants on the removed-key code are replaced by plants on the agents' subtraction (in a
count and in a window), on the lone-holder rule and on the roster; the fixture's seat answers carry the roster.

**A duty seat stands only on a member** (CC 4.5.4, "a non-member holds no duty"). Answers change; no signature
does, and one function is added (`seat::stay_ended_in_past`).

Reached: a community whose founding row is of scope `duty`, and there a seat that makes its holder a duty
holder (`duty`, a duty the law names, a duty the founding row declares). Not reached: any other community (now
reached: see "The duty-seat rule reaches every room" above); a seat the duty holders place that is no duty (a
node's detector seat); a count over a scope that is no duty.

- `seat::Seats::recs`, `stands`, `holders`, `holders_at`, `stands_at`, `one`, and through them
  `seat::members_at`, `members_in`, `count_members` and `seat_rule`: a duty seat conferred on a key that holds
  no roster seat over the community (a `member` seat, or the founding seat where it holds `member`) is not
  live. Before, `duty_confer` on a non-member seated it. When the key's widening lands the seat is live with no
  further row. Such a key is no duty holder, so it is not counted in, and is no voice of, a duty count.
- A holder's own withdrawal of a seat that holds `member` over the community (its member seat, its acceptance of
  one, or the founding row) ends the duty seats whose offers are in that withdrawal's past. Before, a member
  had to withdraw each offer. A counted removal from the roster ended them already and still does.
- Nothing revives: a later admission of the key does not make live a duty offer so ended. A conferral that is
  not in the end's past (made after it, or concurrent with it) is not ended by it: it waits for the next
  admission like any conferral on a non-member.
- At several tips a duty seat is live only where the folded roster (`tips_fold("member", ..)`) seats its
  holder.
- `seat::count_members` (and so `seat_rule`): a count over duty holders also leaves out a holder whose own end
  of its stay as a member is in the counted row's past with no admission of it after (`stay_ended_in_past`,
  new and public). A caller of `group_count` that subtracts `left_in_past` itself subtracts this too for a
  count over duty holders.
- A founding holder whose duty the others withdraw is no member afterwards (its membership was its founding
  seat, as before), so conferring its duty again now takes its admission first.

The reference: `models/causal_kernel/seat.py`, with `check_duty_seats.py` (37 hand-written cases, every arrival
order, five planted breaks). The cases are in the `seat` fixture with the standing each asks for, the cases of
persist's table (`HOLDS.duty = ("member",)`) under that table. Nine plants in `tools/kernel_crate_plants.sh`.
The worlds of `attacks.py`, `window.py` and `check_rosters.py` that conferred a duty on a key that was no
member now admit that key first, so the moderator of the two moderation windows is one of four members. With
the members' check counted over the members less the act's author (below), the overturn world's original answers
stand: two objections of the three other members lift, and the moderator's own objection is no voice. With the
duty holder a member, the overturn world no longer told the opener's scope from the counted one, so it gains a
case: a member who holds no duty opens the check, and nothing is opened. The fallback rows of four members that
conferred `moderate` on a key off the roster now admit it first; one keeps it off the roster to show that its
vote is no vote. `check_agent_removal.py` gains two cases in a community founded with scope `duty`: a moderator
conferred on a non-member removes nothing, and the same key admitted first removes an agent's key alone. Its
world A, founded with scope `member`, was not reached by this rule then; it is now, and its moderator is a member.

**Answers change in two windows; a moderator's lone removal of an AI agent's key and its lift (CC 4.5.13).**
Three public types change, and one trait gains a method.

What a caller must change to compile:
- `window::How` is no longer `Copy` (it is `Clone`), and gains `How::MoreOfVoted(num, den, least, against)`: an
  exhaustive `match` adds an arm, and code that copied a `How` clones it;
- an exhaustive `match` on `seat::Policy` adds `Policy::Lift`.
`window::Base`, `window::Clause` and `window::WindowSpec` are unchanged.

Answers that change:
- **The members' check (`moderation_overturn`) is counted over the members less the act's author.** The
  reference's clause is now `("object", ("more", 1, 2, 2), "others", "lifted")`; it was over `all`. This is the
  Constitution's rc22 text, ruled by Eric on 2026-11-25: "The act is lifted when a strict majority of the members
  seated at the head the act names, the act's author apart, has objected within the 48-hour window. ... The floor
  is two voices. The author's own objection is no voice, and the author is not among the members the majority is
  taken of. Where the author is one of two members no lift is possible." Where the moderator is not on the roster
  nothing changes. Where it is: its objection no longer counts, and the majority is of one member fewer. A room
  of three with the moderator a member lifts on both others (two of two) and not on one other with the moderator;
  a room of four lifts on two of the three others; a room of two cannot lift. This is table data: the crate's
  `Base::Others` already said it, and a caller's own `WindowSpec` for this window moves to `Base::Others`.
- **The moderation fallback (`moderation_fallback`) is a strict majority of the members who voted, floor two.**
  The reference's at-close clause is now `("act", ("voted", 1, 2, 2, "against"), "all", "fallback")`; it was a
  strict majority of all members. `act` is a vote for; the new answer word `against` is a vote against (the same
  row with the other polarity, not an objection); a silent member is not counted over. Ruled by the Constitution
  session on 2026-11-25; `data/governance_policy.tsv`, row `moderation_action`, already said it. Four members
  with two votes for and none against now fall back, where they did not; two for and two against do not; one
  vote for alone does not (the floor). In the crate this is `How::MoreOfVoted`.
- **`window::rule` and `window::outcome`: a duty holder's answer is what that key said.** A value that an
  at-once clause reads as `How::One` over a `Base::Scope`, said by a holder of that scope, is that key's voice,
  and any other answer of the same key is moot. Before, a moderator who was also a member and both answered and
  voted had said two things and so nothing. Tables with no such clause are read as before. A moderator's answer
  that names the fallback's landing changes nothing (a row of the table now says so).
- **`window::rule`: an opener that is also an offer or an unseat** (`win_kind() == Some(Open)` and
  `seat_kind()` `Offer` or `Unseat`) concludes only where `seat::seat_rule` concludes it too. Before, the
  opener's rule alone was read for such a row. A row that is only an opener is read as before.
- **`seat::seat_rule`: a counted row of a policy the table reads as `Policy::Lift`** concludes only as a
  re-seating (below). The reference's table reads `moderation_overturn` so; a counted row of that policy was a
  strict majority of the members before, and no fixture or check had one.

New:
- A counted unseat (`Conf::Group`) of one key's `agent` seat concludes on its signer's one voice where that
  signer holds `moderate` over the object at the head the row names, whatever the room's protocol and however
  many holders. An unseat of a person's seat, or one signed by a key that is no moderator there, is counted as
  any removal is and fails where it failed. (This entry first keyed the removal on a mark the caller set,
  `SeatRow::removes_agent`; the mark is removed before release, and the seat's scope says it: see "An AI
  agent's key" above.)
- That removal is the opener of a `moderation_overturn` window: the caller presents it with
  `win_kind() == Some(WinKind::Open)` and `window()` naming the table.
- `Policy::Lift` and `seat::lift_voices`: the lift's effect is a counted row. An offer of this policy that seats
  the key again, cites the removal (`SeatRow::content`), names the head the removal names and names objections,
  each presented as a cosignature whose `of` is the removal. Its voices are those objections' signers and no
  other key; the removal's author is no voice and is not counted over, and neither is the key seated (below).
  It concludes where those voices are more than half of the members at the head the removal names, the
  removal's author apart and the key removed apart, and never fewer than two; and only where the key seated
  held that seat at that head (it restores and does not admit). `lift_voices` returns the author and the
  voices; `GroupCount`'s contract says what `members` and `voices` are under this policy. `Seats::tips_fold`
  reads the same count over the members the fold seats.
- **The removed agent's key is apart from the lift of its own removal, on every path.** Ruled on 2026-11-25
  from the Constitution's sentence that an AI agent "acts under its own key and has no vote": the count is the
  members seated at the head the act names, the act's author apart and the removed key apart, so the count
  with no landing, a landing's own count, the recount and the re-seating row all read it so. A room of the
  moderator, the agent and two persons lifts on both persons (two of two) and not on one. This first rested on
  the mark (`removes_agent`) and a set of removed keys in the window's context; it now follows from the
  agent's seat, which is in no count of the room (see "An AI agent's key" above).
- No reading of the roster reads a window. Until that row is written the window reads `lifted` and the key is
  out. That gap is accepted.

Checked: `models/causal_kernel/check_agent_removal.py` (38 cases in 8,975 arrival orders, eight planted breaks
in the seat rule, five in the window tables), whose rows are in the seat fixture and run the crate's rules; the
adversary table is 81 rows and 71 checks over five windows (recount breaks none, the voiding rule twelve, the
contesting rule two); ten planted breaks in the crate, which CI's plants jobs run. A moderator whose duty ended
after the head the removal names is read by the end rule: see "A moderator's lone removal is in force" above.

Deputy chains in `conferral`, and a new module `standing`.

- `conferral::answers` reads two gates on a deputy's chain, both from the rows' `via` and nothing else. A row
  is a deputy edge exactly when another act's `via` names it, and an edge that itself has a `via` is an
  onward hop. An act whose edge is an onward hop counts only if the edge above that one carries
  sub-delegation: rule `E6.no_sub`. No act counts more than `Standing::deputy_depth` `via` hops from the
  grantee's own edge: rule `E6.depth`. The grantee's own edge needs no sub-delegation, and a deputy still
  ends with the seat (`E6.upstream`). No mark of an edge is read, so no presentation of the onward row passes
  a gate. The onward row itself is its signer's own act one hop higher and counts as that.
- **Source-breaking:** `conferral::Standing` gains the field `deputy_depth: usize`; a struct literal must
  state it. `conferral::DEPUTY_DEPTH` (5) is the text's cap. `conferral::Rule` gains `Depth` and `NoSub`; a
  `match` over it without a wildcard must name them.
- `ConferralRow` gains `sub_delegation()`, defaulting to false: a fact the edge row states. **An answer of
  0.3.0 changes** where a caller already presented a chain two edges deep: an act whose `via` names a row
  that has a `via` itself counted in 0.3.0, and now counts only if the row above carries `sub_delegation()`
  and the chain is within the cap. A chain one edge deep is unchanged at a cap of at least 1.
- `standing::answers`: one row that needs two standings, a root grant and an owner binding (CC 3.1.2.1). The
  act names its bundle version and the owner's acceptance of the grant; the acceptance names its binding; a
  re-binding ends the binding before it. The function runs `conferral::answers` under the grant and under the
  binding and joins the bits, and returns per act the binding and its owner, `counted`, `in_force` and the
  rule under each record (`Answer::Stands`), or why the act counts for nobody (`Answer::Nobody`), or the row to
  fetch (`Answer::Undecided`). It reads the causal past as the rows name it.
- Fixtures: `conferral_end.json` has 42 cases and 93 act answers (seven deputy-chain cases; each case states
  `deputy_depth`, and a row may state `sub_delegation`; rows no longer state `sub`, which marked a deputy
  edge and was read by nothing). `conferral_two.json` has 21 cases, each row states
  the fields a rule reads (`head`, `on`, `owner`), and each case states `reader_acks` and `why`.
  `tests/conferral_two.rs` replays it.
- Checked by cases only. The TLA+ spec has one deputy edge, where neither gate applies; TLC was not run for
  this change.

## [0.3.0]

The first tag of the 0.3 line (`kernel-v0.3.0`). It follows `kernel-v0.2.2`, which persist pins, and carries
everything below. Several answers change and three public types gain members.

### Adopting 0.3.0 from 0.2.2

Answers that change:
- `seat::Seats::stands`, `holders`, `holders_at`, `stands_at`: at several tips they read the fold of the tips'
  changes (`tips_fold`), not the members common to them. `tips_common` is unchanged.
- `window::outcome`: a met at-once count is the outcome with no landing row.
- `window::rule`: a receipt with a row of the target in its past, beyond the opener's own, is no receipt.
- `head::View::counts_at` (and `carried`, `Answers`, `HeldView`): a counting cut at an older head voids a
  concurrent act at a later head.
- `content::answers`: a content row naming an end of the member's seat as its head is `no_seat`, where it was
  undecided.

What a caller must change to compile:
- a `WindowSpec` literal adds `opener: None`;
- an exhaustive `match` on `window::How` adds `MoreAtLeast`, and on `window::Base` adds `Opener`.

New, and optional:
- `SeatRow::regime` (default `None`): the protocol and policy in force at a counted act;
- `seat::Seats::tips_fold`; `seat_rule`: a holder may end its own seat by a row under it, where
  `SeatLaw::ends` lists the scope for itself (an owner's revocation of a key);
- two windows in the reference's tables, `moderation_overturn` and `self_roster_add`.

Read `ADOPTING.md`, "Presenting rows: what the functions assume", before writing an adapter. `PERF.md` gives
the fold's cost: join tips before they are many.

### The changes

`seat::seat_rule`: the holder of a seat may end its own seat by a row of its own under that seat, where the
caller's `SeatLaw::ends` lists the seat's scope for itself. That is how an owner's revocation of a key is
presented (CC 2.4.1.1: it "ends the owner-binding's standing", and "only the key's own revocation ends its
liveness"): an Unseat of scope `owner`, `to` the owner, under the owner-binding, with `ends` =
`{owner: [owner]}`. It concludes only for the one live owner over the row's own past, as before. Additive: a
table that lists another scope (the reading until now, `{owner: [registered]}`, which ended the key itself) is
read as before, with `to` the object's key. The reference `seat.py` and `check_rosters.py`'s key instance move
to the text's reading: the owner's revocation ends the binding, the key stays registered, its rows count, and
it can take a new first binding. Eight scenarios in the seat fixture run the crate's rule; two planted breaks.
**A caller whose law table has `owner -> registered` ends keys by their owner's revocation, which the text does
not allow.**

**Answers change: at several tips `seat::Seats` reads the fold, not the common members.** `stands`, `holders`,
`holders_at` and `stands_at` now read `Seats::tips_fold` (CC 2.7.8 as the Constitution adopted it on a run,
2026-11-23; `models/roster_fork/fold.py`):
- a key every tip seats is in;
- a key some tip's line removed is out, unless a later addition of it has that removal in its past (so a key one
  tip admits and another removes is out);
- a key a tip adds is in where the counted offer that adds it meets its count on the voices of keys the fold
  seats, over the members at its heads that the fold seats: a least fixed point from the common keys;
- tips that differ in protocol or policy do not fold and give the common keys. The caller states that value per
  counted act through the new `SeatRow::regime` (default `None`: every tip equal).
`tips_common` is unchanged and still public. With one tip nothing changes.
- `members_at` and `members_in`: a head one key wrote (an `open:self_admit` admission signed by the key it
  seats) is read through to the heads it names, and only the newest counted heads are intersected, so such a
  head narrows no count. Unchanged where no head named is one.
- What moves for a caller: a member one tip admits is listed at once where its admission holds on the common
  members' voices; before, it waited for a version naming both tips. A member any tip removes is out, as before.
- The cost, stated in KERNEL.md section 7: where the one key common to two tips is an adversary's, what it
  signed on either tip folds in at once.
- Reference `seat.py` (`Seats.tips_fold`); `attacks.py` tests 3, 4, 7 and 34 and three measured facts restated;
  `check_rosters.py`'s tips property restated. `tests/fold.rs` (7 cases: self-admission, a head one key wrote,
  tips that differ in policy). `proofs/TipsFold.lean` (7 theorems: the fold's bounds). Five planted breaks.
**Answers change: `window::outcome` reads a met count with no landing; a proposer's withdrawal; a fifth window.**
For the Constitution's rewrite of CC 3.3.6.4 (the self roster's lone path as rows), each checked in `window.py`:
- **A count that is met needs no clock and no concluder.** Where no landing has concluded, `outcome` is the
  outcome an at-once clause gives over the answers held (`Outcome::Landed`), and `Open` only short of that.
  Before, it was `Open` until a landing concluded, a majority's approval included.
- **The proposer's withdrawal.** An answer `withdraw` by the opener's signer is read by a clause over the new
  `Base::Opener`. It never replaces what the proposer said by opening, so a strict majority that has approved
  still lands (a count once met is final), and the tables read the approval first. An approval that has the
  withdrawal in its past approves nothing.
- **`self_roster_add`**: the eviction's table without the target's silence.
- `window.py`'s elapsed test no longer assumes both instants are stated; the crate already did not.
- The adversary table is 57 rows and 47 checks over five windows: recount breaks none, the voiding rule eleven,
  the contesting rule two. Three planted breaks in the crate, and `landing_only` in the model.
- A caller matching `Base` exhaustively adds an arm for `Base::Opener`.

**An answer changes: `head::View::counts_at` reads a cut at an older head.** A counting cut at an earlier head
now voids an act at a later head that is concurrent with the cut (KERNEL.md section 6 rule 4, "rows on that slot
concurrent with it do not count from the head the cut names"; `CONFERRAL_END.md` E3). Before, only a cut at the
act's own head was read. `carried`, `Answers` and `HeldView` read `counts_at` and move with it.
- One say still applies: a cutter holding a clean receipt of the act concurrent with the cut has no say on it.
- The reader's line still applies: a reader that acknowledged the later head holds the older cut void.
- Unchanged: a cut at the act's own head, a cut at a later head (it only takes the act out of force), a cut at
  a concurrent head, and a cut the act has in its past.
- Purge: only an act's answer at its own head is stored as final. The digests of its clean receipts are kept,
  and a cut at an older head is read again.
- `purge.py` had the same gap and was fixed first: eleven histories (two new), and the plants `own_head_only`
  and `final_blocks_earlier`. `Settled.lean` gains `countsFrom` with six theorems; the existing ones are untouched.
- Three planted breaks in `head.rs`.
- Persist does not call `counts_at`, `carried`, `Answers` or `HeldView` (its own reading, 2026-11-23).

`seat::exercised_stands`, proposed with this change in PR #21, is not added: `conferral::answers` gives the
whole rule (E1 to E8) and is the one implementation.
**A fourth window, and two additions to the window table's types.** The members' check of CC 4.5.13
(`moderation_overturn`): a duty holder's act opens its own window; a strict majority of the roster at the head
the act names, never fewer than two voices, lifts it by objecting; short of that at the close it stands; the
duty holder has no say in the lift. It lands by a row and is read under recount like the other three, so two
nodes holding the same rows agree. Read by each node's own clock, as the text had it, two nodes holding the
same rows can differ for good.
- `WindowSpec` gains the field `opener: Option<String>`: the scope the opener's signer holds where it is not
  the counted one. **A caller that builds a `WindowSpec` literal adds `opener: None`.**
- `How` gains `MoreAtLeast(num, den, least)`: more than `num / den`, and never fewer than `least` voices.
- `window.py` has the window and eleven adversary rows; the table is now 38 rows and 29 checks. Recount breaks
  none, the voiding rule nine, the contesting rule two. Two planted breaks in the crate.

`window::rule`: a receipt that has a row of the target in its past, beyond what the opener has in its own, is
no receipt, and a landing naming it concludes nothing. "Inside the window" is what the landing has in its past
and the receipt has not, so such a receipt would put the target's row before the window and hide it from the
target's silence (a concluder could delay its receipt and name the target's rows in it). A receipt may name
other rows: in a private room every row names its signer's voice. The Constitution's wire shape for the
receipt (`window:held`, naming the proposal alone) is stricter. `window.py` and `attacks.py` test 12 carry the
case; one planted break. No row built as the model builds a receipt changes its answer.
`content::answers`: a counted removal is the member's end and also a version of the roster that later rows
name. A content row of the member that names an end of its seat as its head now names a head at which the
member is out: not counted, rule `no_seat`. Before, the row came back `Undecided` on that id, since no
`Kind::Head` row carried it, and a caller had to present the removal twice under two ids. A version built on
the removal that admits the member again is a `Kind::Head` marked `Admits`, as before. One new case
(`row_naming_the_removal_as_its_head`; the fixture has 56 cases, 131 answers) and one planted break. The
exhaustive histories of `check_conferral_content.py` do not build such a row; the case and the crate's test
of it are what cover the rule.

**An answer changes: on a plain count, the member removed is a voice of its own removal.** `seat::group_count`,
and so `seat_rule`'s group count, no longer drops the voice of a key the row removes under `quorum`,
`majority`, a declared threshold, `founder_only` or `weighted` (the Constitution's ruling of 2026-11-23 on
CC 2.7.5, rc22 `462260c`: "A member the row removes is a voice of its own removal, except where the group's
policy states otherwise"). A removal that failed by that
one voice now stands. Under `weighted` the removed member's weight counts.
- Unchanged: `unanimous`, `open:self_admit` and the duty withdrawal, whose own sentences exclude the member
  named; and every seating, where a key the row seats is still no voice.
- A caller counting an accord bundle no longer needs to pass an empty `to` for the removed holder.
- No proof changes: `proofs/SeatCount.lean` states the count over the voices given, and which keys are voices
  is the crate's reading, tested by cases (`tests/policies.rs`).

New function `derived::claims`: a signer's claim for a key, by what its rows name and by no instant (the
`holon:claim` family, CC 3.1.11 "How claims are read", rc22 `3f694e4`: "This family is read this way, and
not by the default of CC 3.5.1"). Rows are grouped by signer and a key the
caller gives. The one row of a group that no other row of the group has in its past is the claim
(`Claim::Stands`), or ends it (`Claim::Ended`, a `recants` or `withdraws`). Two such rows are `Claim::Split`:
the signer says two things and has no claim until one of its rows has both in its past. A row of another
signer never voids or replaces a claim. `derived::fold_default`, which breaks such a tie by the signer's own
instants (CC 3.5.1), is unchanged. Checked by cases only: 13 cases and every order of seven rows; four
planted breaks.

Held views, slice 4 (issue #4, `HELD.md`): the head layer held (`held_view::HeldView`), its checkpoint (ids
only, rows re-attached by id), foreign rows on `Held`, and `proofs/Held.lean`. No existing answer changes.

The modules `conferral` and `content`, released as 0.2.1 on the 0.2.x line (tag `kernel-v0.2.1`), are here too,
unchanged:

New module `conferral`: the causal end of a conferral (CC 2.4.1.1, CC 4.5.5; rules E1 to E8 of
`models/tla/CONFERRAL_END.md`).
- `conferral::answers(rows, &standing, &past)` gives, for every act among the rows, `Judged { counted,
  in_force, rule }`: whether it counts at the head it names, whether it is in force now, and the rule that
  decides. It covers any-standing, receipts, one say, `lifts`, a deputy's act, key removals and the reader's
  line on the end.
- The caller supplies rows through `ConferralRow`, who each key is to the standing through `Standing::role`,
  and the causal past as a function `in_past(a, b) -> Result<bool, Id>`. `Err(id)` means "cannot tell until
  this row is held", and the acts that need it come back `Answer::Undecided(id)`, never as a wrong bit. No
  lineage is materialised.
- One end per call. Two ends of one standing are outside the model, and `answers` refuses them
  (`Refused::SeveralEnds`).
- `tests/fixtures/conferral_end.json` (35 cases, 51 act answers) is the module's own test and an adopter's
  conformance fixture. `conferral_end.tsv` is the same table in plain text.
- Since 0.2.1 the fixture has one more case, `receipt_never_withdrawn`: a row withdrawing a receipt is refused
  at the door by the Constitution's text and read by nothing here (`Kind::Other`). The module is unchanged.

Which bit a caller reads: a tally at a head and an as-of answer read `counted`; anything done now on the act's
strength reads `in_force`; an act that authorises a further row passes both down.

New module `content`: room content after a member's seat ends, where the end names the rows it holds good
(CC 2.4.1.1; `models/tla/CONFERRAL_END.md` section I).
- `content::answers(rows, &seat, &past)` gives, for every content row of the member, `Judged { counted,
  in_force, rule }`, where `in_force` means "in the room's content now". It reads the tips of counted rows
  first (`count_first`), follows predecessors as a set among the member's own rows (by member, not by key),
  waits on nothing (an unheld tip or predecessor keeps nothing until it arrives), and applies the member's
  own retraction whenever it is signed.
- Seat by seat: a head says what it is to the member (`SeatAt::Sits`, `Admits`, `Out`). A member seated again
  has a new seat; each seat's content is judged by its own ends and tips, a re-admission restores nothing,
  and a row at a head where the member does not sit is `no_seat`. A caller that gives no `seat` gets one seat.
- `content::changed(rows, &arrived, &seat, &past)` gives the rows whose answer the arrival of one row changes,
  each with its new answer. Folding every arrival with it ends at `answers`. It is computed by reading the
  rows twice: linear in the member's rows in the room for each arrival. A form that visits only what can
  change is not written yet.
- The past is the same three-way function as `conferral`'s.
- `tests/fixtures/conferral_content.json` (55 cases, 128 answers) is the module's test and an adopter's
  fixture; `conferral_content_worlds.json` holds 22,700 histories with the reference's answers, a second seat and a co-member's rows among them.
- The rule is checked by an exhaustive run in Python (`check_conferral_content.py`), not by a TLA+ model. Not
  covered: receipts together with tips, the reader's line on an end, key removals.

### Adopting (from 0.3.0)

Checked against `git diff` of `src/` from 0.3.0. No public enum gained or lost a variant (`held::Refused` is
unchanged), so no exhaustive `match` changes. One public struct changed its fields:

| Type | Change | An adopter's code must become |
|---|---|---|
| `held::Admitted` | new public field `foreign: Vec<I>` | a literal adds `foreign: Vec::new()`, or is built with the new `Admitted::none(waiting, visited)`; a destructure adds `foreign` or `..` |

Behaviour, not signature:
- `head::View::new`, `void`, `answers` and `closed_for_me` no longer panic when the reader acknowledges a head
  the store does not hold (a reader's acknowledgement not naming its head). Such a head now has no past, so it
  makes nothing behind it or closed. Every store that did not panic answers as before.
- `head::View` is `Clone`. Its private indexes changed form (a sorted buffer, or a map in a held view); its
  answers and `View::new`'s cost did not (same allocations per call in `examples/persist_paths.rs head::`).

### Breaking (0.x)

- `held::Admitted` gains `foreign: Vec<I>`, so a struct literal of it no longer compiles.

### Added (slice 4)

- `held_view::HeldView<I, K, T>`, `Clone + PartialEq`: `new(store, own, reading, say)` (equal to
  `View::new(store, &[], ..)`), `empty`, `admit(Entry) -> Result<Admitted<I>, Refused>` (transactional: a
  refusal changes nothing), `admit_all`, `view() -> &View` (every `View` answer, unchanged), `len`, `is_empty`,
  `holds`, `waits`, `waiting`, `past_len`. `Admitted::dirty` is every held entry whose answers may have changed,
  ascending, each once; `Admitted::visited` counts the work.
- `held_view::conflict_key(&Entry) -> Option<&I>`: an entry's conflict key (its `of`); conflicts are found through
  the view's index by key, not by a scan of pairs.
- The checkpoint: `CHECKPOINT_VERSION = 1`; `HeldView::checkpoint() -> Vec<u8>` (canonical; ids, stub fields,
  conclusions, acknowledged heads, waiting ids; no row content); `HeldView::resume(bytes, rows: impl Fn(&I) ->
  Option<Entry>) -> Result<HeldView, CheckpointError<I>>`. `CheckpointError { Version(u16), NotCanonical,
  Truncated, Missing(I), Differs(I) }`: `Differs` is a supplied row that concludes otherwise than the checkpoint
  states. `Encode` (`encode`, `decode`), with `DecodeError { Truncated, Invalid }`, implemented for `[u8; N]`
  (fixed width), `u8`, `u16`, `u32`, `u64`, `i64` (big-endian) and `String` (`u32` length prefix).
- `held_view::differential(store, own, reading, say, order, nows) -> Result<(), Mismatch<I>>`: after every
  admission, the held view's answers equal `View::new` over the prefix, a refusal changes nothing, and every
  entry whose answers changed is dirty.
- Foreign rows: `Held::admit_foreign(&R)`, `Held::is_foreign(id)`; `Admitted::foreign`, the concluded foreign
  rows in the read sets of the dirty rows, ascending, each once. A foreign row is held and concluded as a
  member is, and is never in `dirty`. `held::differential_foreign(spec, order, pick)`.
- `proofs/Held.lean`: `admit_eq`, `admits_eq`, `admit_dirty_new`, `admit_derived`, `resume_eq`,
  `resume_concl`, `resume_admits_eq`.

### Held views

Held views, slices 1 to 3 (issue #4, `HELD.md`): the concluded layer held across admissions, its memory bounded,
and what persist's verdict choke point needs: answers read at a held row, read sets, and derived wake-ups. No
answer changes. The `now` forms remain; they are node-local readings (CC 2.7.9).

### Adopting 0.3.0 (from 0.2.0)

Checked against `git diff kernel-v0.2.0 -- crates/ciris-kernel/src`, not from memory. No public enum gained or
lost a variant, so no exhaustive `match` changes. Every public struct whose fields changed, and what a struct
literal or field access must change to:

| Type | Change | An adopter's code must become |
|---|---|---|
| `layers::Past` | fields `g`, `i`, `p` private; a private `log` added | `Past { g, i, p }` → `Past::new(g, i, p)`; `p.g` → `p.graph()`; `p.i` → `p.index()`; `p.p` → `p.ancestors()` (or `p.rows()` / `p.get(id)`, which a recording past logs) |
| `head::Entry` | new public field `at: Option<T>` | build with `Entry::new(..)` (sets `at: None`) and `.with_at(t)`; a struct literal must add `at: None` or `at: Some(t)`. Set it wherever `View::window_at` / `answers_at` read at that row |
| `held::Admitted` | new public field `wake: Vec<AnswerId>` (the type is new since 0.2.0) | a literal adds `wake: Vec::new()`; a destructure adds `wake` or `..` |
| `graph::Bits` | private field replaced (dense or compact form); `PartialEq` and `Hash` read the set, not the storage | no literal is possible from outside (the field was and is private). Code that compared two `Bits` made for different `n` now gets `true` when they hold the same indices |

Traits:
- `held::HeldSpec` gains `keys` and `can_carry`, both with defaults. Existing impls compile unchanged; an impl
  that declares a method of the same name must match the new signature.
- `Dated` is new. Implement it for a row type to use any `_at` answer.

Additions with no adopter change: `Graph::push`, `reserve`, `instant_of`, `past_bytes`, `past_counts`; `Clone`
for `Graph`, `Concluded` and `Held`; the `held` module (slices 1 to 3); the `_at` answers; `covers_at`.

### Breaking (0.x minor bump)

- `layers::Past`'s fields `g`, `i`, `p` are private. Build one with `Past::new(g, i, p)`; read through `row()`,
  `rows()`, `get(id)`, `past(a, b)`, `index()`, `graph()`, `ancestors()` and `reads()`. A rule that read `p.g`
  reads `p.graph()`, and `p.p` reads `p.ancestors()`.
- `held::Admitted` gains `wake: Vec<AnswerId>`, so a struct literal of it no longer compiles.
- `head::Entry` gains `at: Option<T>`, the instant its signer states. `Entry::new` sets `None`; `with_at(t)` sets
  it. A struct literal of it no longer compiles.
- `HeldSpec` gains `keys(&R) -> Vec<R::Key>` and `can_carry(&R::Key) -> bool`, both with defaults, so an
  existing impl compiles unchanged.

### Added (slice 3)

- `Dated: Row { type Instant; fn asserted_at(); fn valid_until() }` and `covers_at(from, until, t)`, half-open:
  a row's signed instants. `Graph::instant_of(id)`.
- Answers read at a held row, taking their instant from row `at`, never a clock. Each returns `None` when `at` is
  not held or states no instant:
  `Seats::holders_at(scope, obj, root, at)`, `Seats::stands_at(k, scope, obj, root, at)` (a seat counts only
  while its seating offer covers the instant); `key_end::live_at`, `ended_at`, `retained_at`;
  `head::View::window_at`, `answers_at`.
- `Past::recording(g, i, p, &RefCell<Recorded>)`: logs every row a rule reads through its methods. `Recorded {
  read, escaped }`.
- `held::Reads<I, K>`: ids and keys, sorted and each once. `Held::reads_of(id)`: the sound read set (the row and
  its concluded past). `Held::recorded_reads(id) -> Logged { reads, complete }`: what the rule actually read.
- `Held::register(reads) -> AnswerId`, `update`, `unregister`, `registered`, `wakes_for(&R)`; `Admitted::wake`:
  the registered answers whose reads a newly kept row touches (its id, an id it names, a key it carries).
- `Held::named_by(id)`: the by-name index. `Held::unwritable()`: registered keys no row can carry (a read with no
  possible writer).

### Added (slices 1 and 2)

- `held`: the kept and concluded layers held across admissions (issue #4, `HELD.md`). `Held::admit` keeps one row
  and whatever it releases, and concludes only those. `Admitted { kept, waiting, dirty, visited }`. A refusal
  (`Refused::Duplicate`, `NotWellFormed`) changes nothing. `Held` is `Clone`. `held::differential` checks a
  held view against `conclude(kept(..))` after every admission.
- `Graph::push`, `Graph::reserve`; `Clone` for `Graph` and `Concluded`.
- Benches `held::*` in `examples/persist_paths.rs`.
- `Held::set_past_window` / `past_window` and `held::PAST_WINDOW` (64): a held view keeps the pasts of its most
  recently used rows only (kept, or named by a row kept since), so its memory is about `w × n / 64` words, not `n² / 128` (256 MB → 512 KB at 64,000 rows). No
  answer depends on the window.
- `Held::past_counts` / `Graph::past_counts` → `graph::PastCounts { computed, recomputed, walked }`: the window's
  price, measured on the caller's rows.
- `Bits::compact`, `Bits::heap_bytes`, `Graph::past_bytes`. `Bits` has a compact form (runs of whole words and
  single words), used only for a held view's pasts.

### Changed (no answer changes)

- `Bits` equality and hashing read the set, not its storage: two sets with the same indices are equal whatever
  `n` they were made for. Before, `Bits::new(3) != Bits::new(200)`.

## [0.2.0]

Performance for CIRISPersist's adoption (PR #3). See `PERF.md` for the measurements and method.

### Breaking (0.x minor bump)

- `seat::group_count` returns `Option<bool>`; `None` only for a `Ranked` policy, so a misrouted ranked ballot is visible.
- `Seats` and `head::View` fields are private behind getters of the same names (`recs()`, `c()`, `cut()`, `stale()`, `rec()`, `v()`).
- `trust::Index` is renamed `trust::EdgeIndex`.

### Added

- `seat::group_count` / `GroupCount`: the `Conf::Group` count over a resolved roster, with a `# Contract`.
- `seat::count_members(p, law, spec)`: exactly the member set `seat_rule` counts over.
- `seat::members_in_scopes`; `trust::EdgeIndex`; `Graph::waiting(i)`.
- A members-at-head cache scoped to one `conclude`.

### Changed answers

- One deliberate change: a weighted total of 2^64 or more is summed in `u128`. It no longer wraps in release builds, as `SeatCount.weighted_mono` states.
- A row on a name cycle, or naming one, now waits (as `kept` already said) instead of making `Graph::new` / `View::new` run without end. No answer changes for rows closed under `kept`.

### Checks

- `check.sh` now fails unless every conformance run listed in `tools/kernel_conformance_runs.txt` reports exactly once.
