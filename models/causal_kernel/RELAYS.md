# The relays of the Anonymous Tier (CC 5.4.6, CC 3.3.6.2)

This page is the rules of `onion.py` and of `ciris_kernel::onion`. Each rule is a plain sentence with the sentence of the
text it comes from, quoted word for word (each quotation is checked to be at `rc26` of the Constitution by
`check_onion.py --quotes`; see "Checked" at the end). Where the text does not settle a point, the page says so,
the kernel concludes nothing or waits, the answer is marked **as built, the text does not say**, and the question is written
in section 6. Where the Constitution's session has answered, the answer is marked once, in section 6.

The kernel has no clock, no store, no network and no key material. It compares no bytes: where a rule is about two keys being
equal, the host states the equality as a named fact. Edge (the transport) and Persist (the store) ask and do what it says.

## 1. The rules

**R1. A hop key is valid unless a half of it equals a half of another key of the node.**
> A consumer that finds the hop key equal to any key on the identity's current occurrence treats the node as carrying no valid hop key.

> A half equal to either half of `transit_xwing_pubkey`, to either half of `encryption_pubkeys` on the same row, to the transport x25519 or ed25519, or to the signer's pinned keys is refused.

> The token is `onion_hop_ml_kem_768_reuse` for the first half and `onion_hop_x25519_reuse` for the second.

The two halves are the ML-KEM-768 half (the first 1184 bytes) and the X25519 half (the last 32). The host states, for each half,
whether it equals a half of another key of the node (the transit pair's halves, the row's `encryption_pubkeys`, the transport
x25519 and ed25519, the signer's pinned keys). The kernel compares nothing.

**R2. A node with no valid hop key cannot relay; a node with no hop key and no marker is simply not placed.**
> A node with no valid hop key cannot relay onion traffic.

> A node with no hop key and no marker is not yet capable of relaying and is simply not placed.

**R3. A relay for a period has a live, announced route, a valid hop key and no marker, and is owner-bound under an accepted lineage.**
> whose current signed `transport_destination` row is live and announced, carries a valid hop key and no opt-out marker,

> and whose identity is owner-bound under a lineage its owner has accepted, the shipped bundle's by default, which any owner MAY change

> The bundle is the same at every node that pins it, so every such node reaches the same answer, and an unowned fresh device is never a relay.

"A route live" is the route row in force for the node key (`route::in_force`): the kernel asks that function and does not read
the rows again. "Announced" is a fact of the row in force (its scope is not `self`). The owner is `seat::live_owner`'s answer.
That the owner's lineage is the one the owner accepted is a fact the host states.

**R4. A node in anonymous mode is not a relay.**
> a relay for a period is a node whose route is live and announced (item 4), because the hops before and after it have to reach it.

> An anonymous node's route is held by no one; it uses the tier and carries nothing for it.

**R5. A serve seat is always a relay, and may not opt out.** A seat is a node whose route is pinned (`route::Answer::Pinned`).
> A serve node MUST NOT opt out: a seat carrying the marker is out of conformance as `seat_opted_out`, and a seat without a valid hop key as `seat_without_hop_key`.

> A node that holds no serve seat MAY opt out of relaying by publishing the opt-out marker

The two reports are independent: a seat with the marker and no valid hop key gets both. A seat is no relay without a valid hop key.

A seat does not stand in place of an owner-binding (derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it (#328)). It is a node like any other here and is owner-bound under an accepted lineage: item 1 asks it of "every announced node", and an unowned fresh device is never a relay. `onion::placed` asks the owner-binding and the accepted lineage of a seat as of any node, and answers `unowned` or `lineage_not_accepted` where it lacks them. The result seldom differs (a seat is owned in practice); the reason does. Cases whose answer changed: a seat with no owner, and a seat whose owner's lineage is not the accepted one, are not relays (they were). A seat's relaying now (R7) is unchanged: it reads neither the owner's setting nor the device.

**R6. The marker takes the node out of the deal.**
> The marker takes the node out of the layer deal, and the absent key makes a stale route through it impossible.

**R7. Does this node relay packets now: the hop key first, then a seat always, else the owner's setting and the device.**
> Every announced node that runs the substrate and is owner-bound under a lineage its owner has accepted, the shipped bundle's by default (item 4), relays onion traffic for others by default, whether or not anyone on it uses the tier.

> a phone-class node relays by default only on Wi-Fi while charging, and not on battery or on a metered connection.

> The user MAY override the policy either way, and the client states the cost of each setting.

> relays while charging on Wi-Fi that is not metered, reports no capacity otherwise; default, the owner MAY override either way

> Servers and home nodes relay by default without qualification.

The owner's setting (default, on, opted out) and the device (fixed; a phone with its Wi-Fi, charging and metered facts) are
facts the host states. The kernel decides the order in which they are read and that a seat reads neither.

**R8. A route is three hops, one from each of three layers.**
> A route has exactly three hops, one from each of three layers.

The guard is the hop of the layer it is dealt to, the two other hops come one from each of the two other layers, and no relay is two hops of one route (derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it (#328)). `onion::guards` says, for each candidate, the layer it is dealt to. `onion::walk`, asked with the guard of the route, answers the guard alone for the guard's layer and the candidates of the two other layers for the other two hops; asked with no guard it answers the candidates of each layer as before. A guard dealt to no layer leaves no hop to draw: all three layers are empty. A relay is dealt to one layer, so two hops of different layers are two relays. Cases whose answer changed: each `guards` answer now carries the layer with each node (`[node, layer]`).

**R9. Who is dealt: a relay for the period, at most one per owner, never a steward's cap.**
> They are also filtered by owner age read from the receipted head, or from the head where no services are named, and by at most one relay per owner.

> there is no steward cap on who relays, because a cap tied to conferral starves the tier and seats every route.

> Every rule here is a pure function of the fold, never of arrival order, so no coordinator assigns the layers and two nodes holding the same rows deal the same layers.

The period is `floor(unix_seconds / 3600)` (`onion::period_of`, the one place): 3,600 s, counted from 1970-01-01T00:00:00Z. The
host states each relay's rank for the period; the kernel hashes nothing. The rank is made so: SHA-256 over the 25 bytes of
`ciris:onion:layer-deal:v1` (`onion::LAYER_DEAL_TAG`), then the key id as its UTF-8 bytes, then the period as eight bytes,
big-endian; the rank is the first eight bytes of the digest read as a big-endian number (section 6, Q1). The deal ranks the
placed relays, lowest first (equal ranks by key), and gives them to the three layers in turn (`onion::layer_of`, the one place).
Of two relays of one owner, the one with the lowest rank for the period stays (`onion::owner_keeps`, the one place; section 6, Q3),
equal ranks by key; the others are listed as withheld. As the rank depends on the period, an owner's relays take turns.

**R10. The walk's other hops: the dealt relays of the layer, never the sender, of an aged owner, that answer.**
> are drawn from the fold over the standing links.

> They are filtered by the sender's own delivery probes, which stay local and never become a shared row.

> a relay counts as answering when it completed a shaped handshake, answered a route request, forwarded a packet the next hop acknowledged, or returned a self-addressed probe within the period.

What answers is the sender's own probing: a fact the host states for each relay. Whether an owner is aged is a fact the host
states (section 6, Q2): no least age is set, so until `constants.tsv` has a row for one the host states every owner as aged, and
the walk never stops for want of an age. The kernel gives the set; the host draws uniformly.

**R11. Hop one is a guard from the sender's own consented contacts that offer relay, outside any room the route serves; with none, a serve seat.**
> chosen from the sender's own consented contacts that offer relay, two of them for reach, and outside any room the route serves.

> A sender with no such contact uses a serve seat as its guard of last resort

Which contacts are consented, and which are in a room the route serves, are facts the host states. Keeping the guard and
drawing two are the sender's.

**R12. A cover packet's exit is never the guard.**
> Its exit is drawn uniformly from the exits its routes reach for the period, and is never the guard.

**R13. The tier is available at a node when the floor holds and three answer per layer.**
> fewer than three relays dealt to any layer makes the tier unavailable for that period; the tier never runs thin.

> The tier is available at a node when the floor holds on the deal (else `onion_tier_unavailable_floor`) and at least three relays per layer are answering (else `onion_tier_unavailable_liveness`).

The floor is read before the liveness. The counts are returned, as the client shows them.

**R14. Transit identity (A55) and relay referral (E47) are the route in force, asked once.**
> it carries the routes of up to three announced nodes that offer relay and report a free shaped slot.

A node is listed for referral when its route is in force and announced. Its owner, its device, its marker and its seat narrow
nothing there: a referral is a hint (CC 5.4.3), not the onion relay of R3. That the node offers relay and reports a free slot
are live facts of Edge's. A route is the route of a row when `route::in_force` answers that row. Both are asked of the one
reading of R3's route leg (`onion::route_state`).

**R15. What the exit may hand the store.**
> a key plane refuses a rendezvous key offered as an identity with `federation_rendezvous_key_not_an_identity`.

> of `identity_type` `pseudonym`, with no occurrence and no standing, refused as an identity by the key plane exactly as a rendezvous key is

> A route whose `rendezvous_node_key_id` names a key holding no serve seat is not used, since a seat stands only by the consents that place it.

> It writes nothing to a store, answers nothing and forwards nothing, and counts the packet as `onion_cover_dropped`.

A key record of type `rendezvous` or `pseudonym` offered as an identity is refused with
`federation_rendezvous_key_not_an_identity` (as built for the pseudonym: the text says "exactly as", Q7). A `rendezvous:route`
row whose node holds no serve seat is not used. A cover packet hands the store nothing. The seat is a fact the host states.

## 2. The questions the kernel answers

| function | question |
|---|---|
| `onion::hop_key_valid` | is this hop key valid, or which half is reused (R1, R2) |
| `onion::placed` | may this node be a relay for the period, and what a seat is reported for (R3 to R6) |
| `onion::relays_now` | does this node relay packets now (R7) |
| `onion::deal` | the relays dealt to each layer for the period, one per owner (R8, R9) |
| `onion::walk` | the candidates of each layer for a sender's route (R10) |
| `onion::guards` | the candidates for hop one (R11) |
| `onion::cover_exit` | the exits a cover packet may take (R12) |
| `onion::availability` | may anonymous mode be enabled (R13) |
| `onion::route_state` | the route leg of R3, R14: in force and announced, or not, or waits |
| `onion::transit_route` | is the node a transit identity whose route is this row (A55) |
| `onion::referral_listed` | is the node listed as a relay candidate for referral (E47) |
| `onion::exit_accepts` | what the exit may hand the store (R15) |

## 3. The facts a host states

* For a hop key: whether it is carried; whether its ML-KEM-768 half equals a half of another key of the node; whether its
  X25519 half does (`onion_hop_ml_kem_768_reuse`, `onion_hop_x25519_reuse`).
* For a node: the answer of `route::in_force` (with the pin, for a seat); whether the row in force is announced; the opt-out
  marker of the row; whether the node is in anonymous mode; its live owner (`seat::live_owner`); whether the owner's lineage is
  the one the owner accepted.
* For the node itself: the owner's relay setting; the device (fixed, or a phone with Wi-Fi, charging, metered).
* For a relay: its rank for the period (made as in R9); whether its owner is old enough (every owner, until a least age is a row of
  `constants.tsv`); whether it answers (the sender's probes).
* For the guard: the sender's consented contacts; the nodes in a room the route serves.
* For the exit: the key record's identity type and whether it is offered as an identity; whether a node holds a serve seat.
* The period, as a number: `onion::period_of` of the instant.

## 4. What the kernel does not decide

The bytes of a key (the host compares); the hash that ranks a relay (the host hashes, Q1); owner age (Q2); which of
the relays the sender draws (randomness is not a kernel input) and which guard it keeps; the battery and the radio; what a
probe is; the packet (length, keys, slots, the replay tag, the cover counter, `onion_cover_not_final` is a wire check);
whether a node is placed in a seat (the bundle's counts); the shaped links.

## 5. Where Edge 47.11.1 and the text differ (findings; nothing here changes an existing answer)

* `OnionConfig.cap_factor` and the deal's cap: the text says "there is no steward cap on who relays". (`onion.cap_factor`
  is also a key of the mesh-config register at `rc26`.) Answered, 2027-01-02 (CIRISConstitution#338; the steward may overturn it, #328): `onion.cap_factor` is a dead key. The kernel's onion functions read it nowhere (`onion::deal` has no cap, and no function of `onion` takes a factor); it stands only as an entry of the mesh-config register (`mesh_config::REGISTRY`), a mirror of the Constitution's closed list of keys, and nothing reads its value for who relays.
* `is_relay` reads the owner's age as a leg of who is a relay; the text puts owner age among the filters of the other hops.
* A set that names two dealable relays of one owner is refused whole by Edge; the text filters ("at most one relay per owner").
* A seat is reported by Edge as the marker or the missing key, one of them; the text names two independent reports.
* Edge draws hop one uniformly from layer 0; the text draws it from the sender's consented relay contacts, a seat last.
* A conferred relay standing (`relay_standing`, "seat-like") has no sentence in the text.
* Hop key reuse: Edge checks the transit key alone; the text names the row's `encryption_pubkeys`, the transport x25519 and
  ed25519 and the signer's pinned keys too (the host's facts here state all of them).

## 6. What the text does not settle (questions for the Constitution, word for word)

* **Q1.** Derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it (#328). The period
  is `floor(unix_seconds / 3600)`: 3,600 s from 1970-01-01T00:00:00Z. The text does not name the hash of item 4; the one that ran
  is the transport's: SHA-256 over the 25 bytes of `ciris:onion:layer-deal:v1`, then the key id as UTF-8 bytes, then the period as
  eight bytes, big-endian. The host hashes and states the rank. That the rank is the first eight bytes of the digest, as a
  number, is the kernel's own reading, for a rank that is a 64-bit number. The layers are dealt in turn by rank (as built).
* **Q2.** Derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it (#328). The text
  names no least age and `constants.tsv` has no row for one, so the filter removes nobody today: every owner is old enough. The
  kernel does not conclude nothing for want of an age. When a value is set it is a row of `constants.tsv`, in seconds as every
  bound there is, measured from the receipted head, or from the head where no services are named. The filter is of the walk's
  other hops only.
* **Q3.** Derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it (#328). The deal
  takes only one relay of an owner: the relay of that owner with the lowest rank for the period; equal ranks, the lower key. The
  deal reads rows only, and the rank is the one order the deal already has, so an owner's relays take turns by period.
* **Q4.** "Is a serve seat that carries the opt-out marker and a valid hop key a relay for the period?" Answered as built, 2027-01-02 (CIRISConstitution#338; the steward may overturn it, #328): as built, it is not, and it is reported `seat_opted_out`.
* **Q5.** "Must a serve seat be owner-bound under an accepted lineage to be a relay, or does its seat stand in place of the owner-binding?" Answered (R5): the seat does not stand in place; see R5 above.
* **Q6.** "When both halves of a hop key equal a key of the node, is the token `onion_hop_ml_kem_768_reuse`, `onion_hop_x25519_reuse`, or both?" Answered as built, 2027-01-02 (CIRISConstitution#338; the steward may overturn it, #328): as built, the first half's.
* **Q7.** "Does a pseudonym key offered as an identity give `federation_rendezvous_key_not_an_identity` or a token of its own?" Answered as built, 2027-01-02 (CIRISConstitution#338; the steward may overturn it, #328): as built, that token.
* **Q8.** "In which layer is a guard, and may a relay be two hops of one route?" Answered (R8): the layer it is dealt to, and no; see R8 above.
* **Q9.** Settled by `constants.tsv`, row `phone_relay_default`: a phone on a metered connection is not a relay by default.
* **Q10.** "Does the owner's setting to relay or not, stated without the marker, take a node out of the deal, or only the marker does?" Answered as built, 2027-01-02 (CIRISConstitution#338; the steward may overturn it, #328): as built, the setting decides only whether this node relays now (R7); the deal reads the marker.
* **Q11.** "Is a node listed for referral (CC 5.4.3) any announced node with a route in force, or a relay of item 4?" Answered as built, 2027-01-02 (CIRISConstitution#338; the steward may overturn it, #328): as built, the former.
* **Q12.** "What does the exit do with a `rendezvous:route` row whose scope is `self`?" Answered as built, 2027-01-02 (CIRISConstitution#338; the steward may overturn it, #328): as built, the kernel answers nothing for it; the row is federation-scope by the text.

## 7. Checked

Each quotation above was checked with `git -C <constitution> grep -c -F "<quote>" origin/rc26 -- constitution`. The check for
this page is `python3 -I -B models/causal_kernel/check_onion.py --quotes <constitution>`, which reads each quotation in the constitution files and the refusal tokens at `rc26`.
