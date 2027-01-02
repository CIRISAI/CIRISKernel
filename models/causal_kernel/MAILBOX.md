# The mailbox: who may hold a sealed envelope for a peer that is away, for how long, and from whom (rules page, draft 1)

Text: CIRISConstitution `rc26`, CC 5.4.6 ("Who carries what", "First contact through a forwarder", item 6 "Rendezvous", item 8), CC 5.4.6 "A node the bundle names
in `serve_nodes`", CC 3.3.7 ("Where the class is read"), CC 6.1.5.3 ("The class and the allow list"), `constitution/constants.tsv`
(`rendezvous_mailbox_retention_secs`) and `manifests/refusal_tokens.tsv` (`serve_seat_owner_unannounced`).
Model: `mailbox.py`, checked by `check_mailbox.py`. Crate: `mailbox.rs`, replayed from `tests/fixtures/mailbox.json` by `tests/mailbox.rs`.
The hosts' lines this page answers (`EDGE_PATH.md`, group G8): C31, C32, C33, C38.

The kernel has no clock, no store and no network. Every instant is a number the host states, in **seconds**. Every answer below is a pure function of the facts
the host hands in. Where a fact is itself a kernel answer, the host asks that function and hands in its answer; this page never works it out again:
`seat::live_owner` (a node's owner), `seat::nodes_of` (a person's nodes), `seat::live_holders` (a room's members), `consent::peer_set` (a room's replication
consent), `copy::between` (standing between two keys), and the bundle in force's `serve_nodes` (`root`).

## What the host hands in
- `seat(node)`: the node is named in `serve_nodes` of the bundle in force (the reading `copy::Ties.seat_of` takes).
- `announced_owner(node)`: the node's live owner, where a live owner-binding of it stands at `cohort_scope: federation` (`seat::live_owner`; the scope of the binding is the host's).
- `class(node)`: the `device_class` of the node's own `identity:occurrence` at `self`, or none where no such row is held.
- `members(room)`: the persons who are the room's live members.
- `nodes_of(person)`: the node keys the person owns.
- `placed(room, node)`: whether the room's own `consent:replication` grant naming the node is in force: `yes`, `no`, or `waits` where a row that grant needs is not yet held.
- the scope of the recipient: `federation`, or one room.
- the kind of the envelope (a flag the host states; the envelope is sealed and the kernel never opens it), the standing between the sender and the peer (`copy::between`), and whether a direct link to the recipient stands.
- for a hold's term: the envelope's own term in seconds, and the instant the envelope was received.

A **byte or count limit of a buffer** (per recipient, in total, recipients tracked) is a resource of the host. It is stated by the host and decided by the host. The kernel does not read it.

## Rules
1. **M1 A phone is never a mailbox.** A node whose class is `phone` is refused, for every scope, even where it is a serve seat. Rests on:
   > "A phone is never a mailbox and never a hop a reused route runs through; a route through a sleeping node is lost."
2. **M2 Federation scope: a serve seat.** For a recipient at federation scope, only a node named in `serve_nodes` of the bundle in force may hold. Any other node is refused. Rests on:
   > "For federation-scope targeted delivery the rendezvous node that holds the receiver's mailbox MUST be a serve seat."

   > "A seat also holds the mailbox of federation-scope targeted delivery"
3. **M3 A seat with no announced owner does not serve.** A serve seat with no live owner-binding at federation scope is refused `serve_seat_owner_unannounced`, as a mailbox as well. Rests on:
   > "While no such binding exists the node does not serve under the seat, refused `serve_seat_owner_unannounced`"
4. **M4 Room scope: a member-owned always-on node.** For a room, a node may hold only where a live member of the room owns it and its class is of the server class (`server`,
   `embedded`, `service`). A node with no `device_class` row is `server`. A `laptop` is not always-on. Rests on:
   > "two member-owned always-on nodes chosen by the room"

   > "It is `server` where no such row is held, since a server receives less."

   > "personal = `phone` | `laptop`; server class = `server` | `embedded` | `service`"
5. **M5 Room scope: placed by the room's consent.** A member-owned always-on node holds for the room only where the room's own replication consent names it (the grant is in
   force). One not named is refused. Where a row that grant needs is not yet held, the answer is a wait and not a no. Rests on:
   > "each holding the room's full row set for as long as the room does, placed by the room's own replication consent"
6. **M6 Room scope: two.** Where more than two always-on member-owned nodes are named by the room's consent, the text's "two ... chosen by the room" is not yet met: the answer for each is a
   wait, until the room's consent names no more than two. One or two named: each holds. As built, the text does not say how a room that names three is read. Rests on:
   > "two member-owned always-on nodes chosen by the room"
7. **M7 A room with no always-on member: a serve seat, as last resort.** Where no member of the room owns a node of the server class, a serve seat (with its announced owner, M3) may hold, and the
   answer says it is the last resort, so that the client says "delivery then needs both ends awake within two hours". Where the room has such a member-owned node, a seat is no
   last resort and is refused (a node not member-owned). Rests on:
   > "A room with no always-on member gets a seat as last resort and the client says delivery then needs both ends awake within two hours."
8. **M8 Until when.** A held envelope is held for the shorter of the envelope's own term and `rendezvous_mailbox_retention_secs`, 7,200 seconds. A number in, a number out. It is held until
   the instant received plus that, and it is held at an instant before that one and no longer at it. Rests on:
   > "bounded in retention to the hour scale of the rendezvous mailbox below, ciphertext throughout."

   > `constants.tsv`: "rendezvous_mailbox_retention_secs 7,200 s (two hours) of ciphertext, read from item 6's delivery statement; the text states only 'hour-scale'"
9. **M9 What a stranger hands in.** From a stranger (no shared room, no consent contact, not a serve seat: `copy::between` answers `Stranger`), a node takes only the sealed asks and
   answers by which a consent is reached: a device-join request, a contact request, a contact acceptance, an invitation, an invitation's answer, a group key wrap. A scoped body, a room body and a
   live stream's chunk are refused from a stranger. Rests on:
   > "the sealed asks and answers by which a consent is reached, which are a device-join request, a contact request and its acceptance, an invitation and its answer and a group key wrap"

   > "A scoped body, a room body and a live stream's chunks included, crosses a forwarder only one that has said yes, a consented contact or, as last resort, a serve seat; a stranger is offered none."
10. **M10 What a peer that has said yes hands in.** From a peer that is not a stranger (a room both receive, a consent contact, a serve seat) any kind is taken: a sealed ask or a scoped body. Rests on:
    > "as a carrier that has said yes, which is a contact that offers relay, a serve seat, or a relay in the Anonymous Tier that has not opted out"
11. **M11 To which peers a sender hands an envelope to hold.** A peer is one the sender may hand an envelope to hold exactly where it may hold for the recipient (M1 to M7) and the
    sender's standing with it lets that kind cross (M9, M10: a stranger is handed no scoped body). While a direct link to the recipient stands, no scoped body is handed to a forwarder. Rests on:
    > "MUST NOT route a scoped body through a forwarder while such a link stands."

The answers are: for a node, `hold` (with `last_resort` where M7), `wait` (M5, M6) or `no` (M1 to M5, M7), and the reason. A wait is a row not yet held or a choice not yet made. A no is final
for the facts as they stand. For a number, a number. For a kind, `yes` or `no`.

## What the kernel does not decide, and who does
- The bytes and counts a buffer holds, the rate of a link, and what happens when a buffer is full (Edge's resources).
- Whether a node is awake, a link is up, or an envelope was delivered or collected (Edge's).
- A hop count: the text does not state one. Edge's rule that a stranger's envelope has travelled no hops is the host's.
- What a seat's key record or route states, and whether the node key has ended (the route and key-end answers).
- Whether a stranger's public rows, key exchange, cover and the accord's rows cross: they are not sealed envelopes to be held, and the mailbox does not take them.
- Which of several qualifying nodes sends first, and any retry.

## As built, the text does not say (questions for the Constitution, word for word)
1. "CC 5.4.6 says a room's mailbox is two member-owned always-on nodes chosen by the room. If the room's replication consent names three or more always-on member-owned nodes, which two hold?" As built: none is chosen; each answer is a wait.
2. "CC 5.4.6 says a room with no always-on member gets a seat as last resort. Does a room whose always-on member nodes are not yet named by its replication consent have no always-on member for this rule?" As built: no; the seat is refused while such a member-owned node exists.
3. "CC 3.3.7 lists `agent` among the device classes but names it in neither the personal class nor the server class. Is an `agent` node always-on?" As built: it is not.
4. "CC 5.4.6 says a phone is never a mailbox. Is a `laptop` that is a serve seat a mailbox at federation scope?" As built: yes; only the class `phone` is refused there.
5. "CC 5.4.6 bounds a held envelope to the hour scale and `constants.tsv` gives 7,200 s from item 6's two-hour statement while the text says only hour-scale: is 7,200 s the rule, and does an envelope end at the instant received plus 7,200 s or after it?" As built: 7,200 s, and it is gone at that instant.
6. "CC 5.4.6 lists what a stranger carries, and public self-authenticating rows and the accord's rows are in the list. Does a mailbox hold them for a peer that is away?" As built: no; only sealed envelopes are held.
7. "CC 5.4.6 says a scoped body crosses, as last resort, a serve seat. Is a consented contact preferred to a serve seat as the forwarder of a scoped body?" As built: the answer names every peer that may, and the order is the host's.
8. "CC 5.4.6 says a node in `serve_nodes` needs an announced owner. May a serve seat whose owner-binding is at a narrower scope than federation hold a mailbox?" As built: no; only a live owner-binding at federation scope counts.
