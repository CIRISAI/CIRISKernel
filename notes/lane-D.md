# Lane D (kernel 0.6): copy, what a node does with a row for a party

Branch `k06-d-copy`, from `release-0.6.0` (21466d2). Written, not built: the coordinator builds once.

## CHANGELOG paragraph

**What a node does with a row for a party (`copy`, Edge's asks K1, K2 and C).** A new module `copy`:
`route(row, party, link, readings) -> (Route, Reads)` answers, for a row and `Party::Me | Party::Peer(k)`, one of
`Hold(Keep::Bound | Keep::Evictable)`, `Offer`, `Serve`, `Park(Wait)` or `Discard(Reason)` (`Withdrawn` and `TakenDown` carry every notice in force, none picked, `Refused(planes::Refusal)`,
`Lapsed`, `NotAudience`, `NoConsent`, `Unplaced`, `Refused`). The gates, in order: the row is gone (a withdrawal in
force, read as `withdraws::admits` reads it; a takedown in force; a lapse), a row it names is not held (park), it has no
placement, then for me the audience (`audience::place`, `audience::receives` over `seat::live_owner`) or a required
row, for a peer the audience on an attributed link and only CC 5's stranger set on any other, then the plane (a file
over 64 KiB on a shaped-only link), then consent for a replication-class row, then `Serve` where the peer asks for a
file's bytes, else `Offer`. A stranger's commons row that no trusted row names is `Keep::Evictable` (CC 5, "What a
node holds from a stranger": it MAY be evicted at any time, never a refusal). `between(ties, a, b) -> (Standing,
Reads)` is "not a stranger": `SharedRoom(room row)`, `Seat(binding row)`, `Stranger`; `Contact(grant rows)` is produced where both directions hold a chat grant (AS SHIPPED). `owner_confers_reads` is `seat::owner_confers` with what it read. `withdrawn_by` finds the
withdrawals in force against a row (all admitted, each with its rule; a waiting delegation row parks the row instead of reading it as
none). Every answer carries `Reads` (K2): the ids and keys it depended on. No existing answer moves.

## ADOPTING text

### Edge: what you pass in `LinkFacts`, per link and request

The crate derives no wire or key fact; you give it these (`copy::LinkFacts<K>`):

* `attributed: Option<K>`: the node key the peer proved in the handshake on this link; `None` on a stranger link. A
  link attributed to another key than the peer asked about is a stranger link for that peer.
* `key_matches_row: bool`: the peer's presented transit key equals the one its route row names (`check_pinned`). False
  makes the link a stranger link whatever it says it is.
* `announced: bool`: carried for the relay tier; `route` does not read it in 0.6.
* `shaping: planes::LinkShaping` (`None | Offering | ShapedOnly`): the plane rule is `planes::plane`; `route` asks it
  and maps its `Err` to `Reason::Refused(planes::Refusal)` (`TooLarge`, `ShapedFrameLimit`). Nothing is re-derived in
  `copy`; the serve test uses `planes::file_family`, made `pub` for it (the one `pub` change outside `copy`).
* `wants: Want` (`Row | Bytes`) and `whole_size: u64`: the request. `Bytes` of a `file:{version}` row is `Serve`;
  `Bytes` of any other row is `Offer`. `whole_size` is the file's, not a chunk's.

Not inputs in 0.6, deliberately: liveness counts (a relay that answered this period, a guard that answers, a peer
linked now) and device state (class, wifi and charging, anonymous mode). They belong to the relay tier, which is not in
0.6.

Edge or persist builds `copy::Readings` once over its held concluded set, as closures:

* `roster` is `seat::live_holders(c, law, spec, "member", &room)`; `joins.at_head` is `seat::members_at_row`;
  `person` is the one `audience::PersonsOf`; `owner_of` is `seat::live_owner`.
* `withdrawn` is `copy::withdrawn_by` over the held withdrawals naming the row (it returns the row to wait on when a
  delegation row is not placed); `taken_down` is `withdraws::taken_down`; `lapsed` is "not in `key_end::retained(c,
  now)`".
* `lacks` is `Held::lacks` (or the `Wait` of `members_at_row`); `trusted` / `named_by_trusted` are the trust walk;
  `required` is the consent-free set of CC 5.4.6 and the rows of the cohorts the node belongs to.
* `stranger_public` marks the stranger-set rows the crate cannot name by family: the routes of unowned nodes, a
  sender's allegiance rows, the sealed asks and answers by which a consent is reached. The crate names the rest
  (`copy::STRANGER_CARRIES`: key records and revocations, occurrences and their revocations, the accord's rows).
* `sending` is `consent::may_send` over the node's principals for a replication-class row (`Granted(grant row)` or
  `NotGranted`), and `NotReplicated` for any other row. Which families are replication-class is Edge's class list.

### Edge and persist: using `Reads` (K2) in place of "re-ask on any Identity- or Membership-class row"

`route`, `between` and `owner_confers_reads` return `(answer, Reads)`. Register the reads with `Held::register`, keep
the `AnswerId` beside the cached answer, and re-ask only the answers `Admitted::wake` names (or `Held::wakes_for(row)`
before keeping a row). A row wakes an answer when it is, or names, an id the answer read, or carries a key it read (the
spec's `HeldSpec::keys`). What is read: the row, the rows it names, its room, the peer's key, the node's key, a
withdrawal, a takedown, a grant, a row waited on, a room read for a roster, a key read for a person or an owner. No
version counter is added: the `Held` generation is it. Two limits: a lapse moves with the clock, not a row, so re-ask
`Discard(Lapsed)` and the rows near a lapse on the retention tick; and the roster of a room is woken by the rows that
name the room, which seat rows do. `HeldSpec::keys` must list the keys a row carries (a binding row: node and owner;
a grant: principal and peer) for the key reads to wake anything.

### Edge C: `between` for a direct link, a call's media link and `may_show_address`

Give `copy::Ties` (`grant_to`: `consent::may_send` with class `chat:`; `rooms_of`: candidate rooms of a key, `members`: `seat::live_holders` of each, `person`,
`owner_of`, `seat_of`: a serve seat's binding row from the bundle in force). `Standing::Stranger` is false for
`SharedRoom` and `Seat`. A shared room names the room rows (all of them, as a set: no pick by id); `Seat` the seat binding rows.
Take `Seat` for carriage and a guard of last resort only (D1 below).

### Deferred, named

* `Relay{custody}` (K5, K12): no variant; `Route` is `#[non_exhaustive]`, so adding it is not a break.
* Liveness and device state: not inputs.
* The `required` set and the stranger-set rows by sealed ask are the caller's readings; the crate does not derive them.

## Open questions, defaults built (all unruled)

* **Q14 (confirmed as shipped).** `Serve` is an answer apart from `Offer` (the row and the file's bytes are two things the peer asks for).
  Default built: separate. Pending the Constitution's ruling.
* **Q15 (confirmed as shipped).** A replication-class row must also pass `consent::may_send`; audience alone means "may be served" (CC 5,
  "What moves to a peer"). Default built: both. The stranger set is consent-free ("every road to a consent runs on
  strangers alone"). Shipped.
* **Q16 (AS SHIPPED; the text is silent, CC 5.4.6 uses the term).** A consented contact is a live, non-withdrawn,
  unexpired `consent:replication:v1` grant covering `chat:` from each side (Server v0.5.255 `contacts_chat.rs`); one
  side's grant alone is only a request. `between` produces `Standing::Contact(both grant rows)`; `Ties::grant_to(from,
  to)` is `consent::may_send` with class `chat:`, which reads the grants through the consent fold.
* **D1.** CC 5 has a serve seat carry a scoped body as a carrier that has said yes and be a node's guard of last
  resort; it states no standing between a seat and another node. Default built: `Standing::Seat` is produced (a seat
  is not a stranger for carriage); Edge should not open a call's media link or show an address on it alone. Pending.
* **D2.** The stranger set by family is read from the text: key records and revocations, occurrences and their
  revocations, the accord's halt, notify, drill and lifecycle rows. The accord's seated-holder signature check is the
  caller's. Default built as stated; the roster's confirmation, resumption and decisions are read as `accord:lifecycle`
  rows. Pending.
* **D3.** Attribution: a link counts as the peer's only when it is attributed to that key and the transit key
  matches the route row; otherwise the peer is a stranger on that link (fail closed).

## What the coordinator should expect on regeneration

* New fixture `tests/fixtures/copy.json` (from `check_copy.py`). No existing fixture changes.
* The model is `models/causal_kernel/copy_row.py`, not `copy.py`: the checkers insert their directory into the
  import path, and a module named `copy` would shadow the standard library's.
* New conformance names: `what a node does with a row for a party (check_copy.py case table)`, `standing between two
  node keys (check_copy.py ties)`, `a conferral's reads (owner_lane.json confers)`, `a withdrawal in force against a
  row (copy::withdrawn_by, hand-written cases)`; 26 crate plants (`copy:` in `tools/kernel_crate_plants.sh`).
* Built-but-unrun risks to look at first: `copy.rs` compile under clippy (`type_complexity` is allowed crate-wide); the
  recording closures borrow one `RefCell`, and `Reads::add_id` and `add_key` need `Ord` (they have it).
