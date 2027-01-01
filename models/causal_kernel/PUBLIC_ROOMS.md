# Public rooms (rules page)

Status: the model and its check are built (`public_rooms.py`, `check_public_rooms.py`, 38 planted breaks); the two invariants are checked in TLA+ (`../tla/PublicRooms.tla`). The crate has not started (section 6). This is step 4 of `ROADMAP.md` (section 7). It is derived from the text, and the Constitution's steward may overturn it.

A quotation is word for word from the Constitution's branch `rc26`, directory `constitution/`, with its CC number. Only the bold and italic marks of the source are left out. Where the text does not decide, the question is in section 4 ("Asked") and the model does not decide it: it answers `("undecided", token)`.

## 1. Why one page

The kernel reads how a roster is seated. It has never read whether a room is readable by everyone, so today every room's rows go to its roster only. The family table already has a cell for it (`data/family_placement.json`: `cohort_scope: community`, `public_room: true`), and nothing reads that flag. This page gives one reading for each question, and section 5 the crate functions that must learn it.

The model does not copy a private-room reading. It calls the one that answers: `seat.private_room` (how a room is seated, by its founding row alone), `audience.place` (where a row is placed, and its audience), `audience.receives` (whether a node is in an audience), `copy_row.route` (what a node does with a row for a peer), `key_grant.concludes` (whether a grant stands). A public room adds the rules below and nothing else.

## 2. The rules

Each rule has its words, its quotation, its CC number, and the model function with the planted breaks that must change a case.

**P1. The content is in the clear.** A public room's content rows are plaintext. It has no key for them.
- "Its crypto tier is the Commons: content at `cohort_scope: community` + `community_id` is plaintext, no DEK, the CC 4.4.3.4 `infrastructure` carve-out generalised." (CC 3.2, "Canonical `cohort_subkind: public`")
- "The only plaintext bodies at community scope are an authorized `infrastructure` community's and a `public` room's, decided by the community record and never by the writer" (CC 4.4.3.4)
- Model: none needed; the record decides who reads (`reads`), never the row. `reads` says `anyone` only where the founding record states `cohort_subkind: public`. Breaks: `reads_subkind_unread`, `reads_pair_defaulted`.

**P2. Anyone reads the content and the roster, by asking a member's node.** A reader who is not a member asks a node whose owner is on the roster. A node of a person who is not on the roster is not asked. The roster is public too.
- "A non-member reads the listing and may read the content and the roster by asking a member's node, and nothing is pushed to a node whose owner has not joined." (CC 3.2)
- "The roster is public. A non-member who reads a public room's rows can therefore tell who is in it, which no read of a private room's rows tells." (CC 3.2)
- "anyone on request: a non-member reads the content and the roster by asking a member's node" (CC 4.4.3.4, table)
- "A public room's roster is public and is read by asking a member's node; every other roster is never enumerable outside its cohort." (CC 3.2)
- Model: `may_read(rec, later, row, asker, serving, W)`. A row placed in the room by `audience.place` is read by anyone where the node asked is a member's; any other row, and every row of a private room, is read by its audience (`audience.receives`). Breaks: `read_ask_any_node`, `read_public_no_ask`, `read_every_row`.

**P3. Nothing is pushed to a node whose owner has not joined.** A public room's audience is the roster's claimed nodes. Asking is not a push and seats nobody.
- "Its audience is still the roster's claimed nodes under the audience rule (CC 5.2) — replicated on join, visible to everyone on request." (CC 3.2)
- "`community`, in a public room (CC 3.2) | the claimed nodes of the roster's members | the listing, the holding claims and, by asking a member's node, the content and the roster" (CC 5.2, table)
- "Reading a public room's content or roster seats nobody." (CC 3.2, "Admission")
- Model: `pushed_to` is `copy_row.route`'s answer, unchanged: `offer` for a member's node, `not_audience` for any other, attributed or a stranger's link. Break: `push_public_to_all`. TLA+: `Inv_NoServeToNonMember`.

**P4. Joining is by invitation.** Two consents, the group's and the joiner's; a public room admits by the ordinary paths and no other.
- "A public room admits by the ordinary paths and no other: the room's declared `consensus_protocol`, or the invitation path of the governance policy table (CC 4.5.13 `community_invite`). A member proposes, the invitee accepts, and the window runs." (CC 3.2, "Admission")
- "Admission to a `family` or `community` is two consents, never one: the group's, under its `consensus_protocol`, and the joiner's own." (CC 3.1.3.2)
- Model: the seat model's (`seat.py`), not this page's. The TLA+ world joins only by invitation and acceptance.

**P5. The joiner rule.** In a public room a joiner's acceptance counts only from a key on a node whose owner is known at federation scope.
- "In a public room (CC 3.2) a joiner's acceptance counts only from a key whose occurrence sits on a node with a live federation-scope owner-binding." (CC 4.4.3.6)
- "if new_member's accepting key has no occurrence on a node with a live federation-scope owner-binding: return false // the joiner's acceptance does not count" (CC 4.4.3.6, `evaluate_subkind_admission`)
- "The room's rows are served to strangers, and an unannounced joiner's rows could not be (CC 5.4.6)." (CC 4.4.3.6)
- Model: `acceptance_counts`. The binding's scope is read by `audience.place` (the commons is the federation); the binding's life is the caller's `owners` reading (`seat.live_owner`). A private room has no such rule. Breaks: `joiner_rule_private`, `joiner_any_node`, `joiner_self_binding`, `joiner_revoked`, `joiner_rule_unread`. TLA+: `Inv_JoinerAnnounced`.
- What follows for a minor is stated in the text and is not read here: "A person a row on record places in a minor band has no such key, since no node carrying their occurrence carries a federation-scope owner-binding. They take part in a public room only through a guardian's seat (CC 3.4.13 Q5)." (CC 4.4.3.6). That is step 5.

**P6. The listing.** One live row for each room. It is shown to a reader only where somebody the reader trusts regards the room.
- "Discovery is a federation-scoped `scores` row by a `moderate`-holder on `community:listing:v1` (CC 3.1.1)." (CC 3.2)
- "signed by a current `moderate`-holder of the community it names; one live row per community" (CC 3.1.1, `community:listing`)
- "A listing signed while its signer held the duty stands after that seat ends, until a later listing supersedes it or the room ends." (CC 3.2)
- "A rename or policy change is a `supersedes`; closing the room is a `withdraws`." (CC 3.1.1)
- "A node lists a room for a reader only where a key in that reader's trust set holds a positive `regard:room` row, placed at federation scope, on that room's listing (CC 3.1.9.3)." (CC 3.2)
- "a row by a key outside that set counts for nothing for that reader" (CC 3.2)
- "A `regard:room` row names the listing row it is about by that row's id. A listing that supersedes it, such as a rename, is a new row that no earlier `regard:room` row names, and it is listed for nobody until a key in that reader's trust set signs one for it." (CC 3.2)
- "A listing no such row names is reached by its link or its `community_key_id`, and is never listed." (CC 3.2)
- "It is the community's own row and names no roster." (CC 3.2)
- Model: `live_listing`, `listing_shown`, asked in both orders of the rows. The trust set is the caller's (the trust walk's). Breaks: `listing_superseded_live`, `listing_withdrawn_live`, `listing_no_duty`, `regard_outside_trust`, `regard_stale`, `regard_not_federation`, `regard_negative`, `regard_withdrawn`, `regard_any_room`.

**P7. An item of the room.** A content row at the room's scope, by a member.
- "An item of a public room is a content row at `cohort_scope: community` with the room's `community_id`, authored by a member (CC 3.3.13)." (CC 3.2, "What a public room holds")
- Model: `is_item`. It is the private reading: `content::answers` takes the content rows whose signer is a member. Breaks: `item_any_signer`, `item_any_scope`.

**P8. A non-member's reply holds no seat and is no item.** It is the writer's own federation-scope row naming the item. A reader is shown it only through trust.
- "A non-member answers an item of a public room by its own federation-scope row that names it: a `topical_relation:replies_to`, `comments_on` or `corrects` (CC 3.3.11). That row holds no seat and is no item of the room. A reader is shown it only where its author is in the reader's trust set (CC 4.4.3.34)."
- "A key enters a reader's view only through an edge of the reader's trust set or a seat in a room the reader reads. A flood of rows by other keys therefore shows a reader nothing, and costs a node no more than its receiver rates admit (CC 5.3.3.10). Removing an edge removes all that reached through it." (both CC 3.2, "The outside voice")
- Model: `is_item` (false for the reply), `reply_shown`. Breaks: `reply_shown_to_all`, `reply_trust_unread`.

**P9. A viewer of a stream needs no seat.** For a live stream of a public room the key is granted to any requester.
- "The exemption covers a `live_stream` of a `public` community (CC 3.2), and its viewers are not gated. A viewer needs no seat: grants are issued to any requester, with no admission ceremony." (CC 5.1, "Public-broadcast exemption")
- Model: `stream_grant`. Today `key_grant` refuses such a grant (`key_grant_recipient_not_seat`, leg 2). For axis `stream` in a public room that one leg is excused, and every other leg still stands (the signer is the sealer, and so on). The other axes are not excused. Breaks: `stream_viewer_needs_seat`, `stream_all_axes`, `stream_other_legs_unread`.

**P10. The publisher must be a member.**
- "The publisher of a stream there MUST be a member seated on the room's roster. A binding by a key that is not is refused, `av_binding_publisher_not_member` (CC 5.3.3.5), so a removed member publishes nothing further there." (CC 5.1)
- Model: `publisher_allowed`. Break: `publisher_any`.

**P11. A viewer who leaves forces no new key. A member removed does.**
- "Such a stream carries no confidentiality claim against departed viewers. Anyone, including the departed viewer, can re-subscribe and receive the current DEK on request. For such streams a viewer's leaving MUST NOT force rotation, since a viewer holds no leaf." (CC 5.1)
- "Rotation-on-removal remains MANDATORY for every gated roster. A roster is gated where viewing its stream needs a seat on it, which is every stream outside a `public` community." (CC 5.1)
- Model: `leave_forces_rotation`. Breaks: `viewer_leave_rotates`, `member_leave_free`.

**P12. A room is private or public by its founding record.** No later record moves it. Read by the founding row alone.
- "A room is private or public by its founding record, and no record change moves it between the two. A later version of its record that states another `membership` concludes nothing. A room that wants the other seating is founded anew." (CC 3.1.3.2)
- Model: `membership_of` (calls `seat.private_room`), `declaration_refused` ("concludes nothing"). Breaks: `membership_latest`, `decl_later_moves`. TLA+: `Inv_NeverPublic`. The same sentence is about how a roster is seated; who reads the content is Asked 4.

**P13. What a declaration may say, and what is refused.**
- "An `infrastructure` community and a designated body (CC 4.3) MUST declare `public`, since others read their rosters. One that declares `private` is refused, at its founding and at a later version, `membership_private_refused`." (CC 3.1.3.2)
- "A `self` room and a `family` carry no `membership` and are seated by identity keys. A record of either that carries it is refused, `membership_not_a_community`." (CC 3.1.3.2)
- "`membership` states how a roster is seated and nothing about who reads the content, which `cohort_subkind` states (CC 3.2)." (CC 3.1.3.2)
- Model: `declaration_refused`. Breaks: `decl_private_unread`, `decl_later_unread`, `decl_not_community_unread`.
- The roadmap's two refusals, "a private body that declares public, and the reverse", are in part these two sentences (the reverse: a public body that declares `private`). A private seating with a public reading has no sentence of its own: Asked 5.

**Not the kernel's.** "Posting into a `public` room is publication: the perceptual-hash tripwire of CC 1.13.3.4 runs on the post exactly as it runs on a promotion into the Commons, never inside a private cohort and never on the device." (CC 3.2, "Publication is the seam") It runs at a node, on bytes. It is part of the gate of step 4, and not read here. Nor is the rate at which a node takes strangers' rows ("costs a node no more than its receiver rates admit", CC 3.2).

## 3. The two invariants, checked

`../tla/PublicRooms.tla`: two rooms, two persons who may join and one outsider, three row kinds (`content`, `roster`, `vote`), every order of founding, invitation, announcement, acceptance, removal, posting, push, ask, and a later record. The small run (`PublicRooms.cfg`) has 596,708 distinct states, diameter 25. The large run (`PublicRooms_large.cfg`) has three persons and one outsider and two row kinds (`content`, `vote`; the roster row is in the small run): 14,245,048 distinct states, diameter 30, a few minutes on this machine. Both end `No error has been found`.
- `Inv_NoServeToNonMember`: nothing of a room founded private is ever served to a person who was never on its roster; in a public room only the content and the roster are served on ask, and nothing is pushed. The tally of any serving that breaks it is read from the history of the roster and the founding record, never from the guard of the ask.
- `Inv_NeverPublic`: a room founded private is read as private after any later record, and a room founded public as public.
- `Inv_JoinerAnnounced`: in a public room every joiner's acceptance came from an announced key (P5).
- Planted departures, each caught: `PublicRooms_plant.cfg` (a private room serves any asker who asks a member's node: `Inv_NoServeToNonMember`); `_plant_push` (a public room pushes to every person: `Inv_NoServeToNonMember`); `_plant_flip` (the newest record decides the reading: `Inv_NeverPublic`); `_plant_join` (an unannounced key's acceptance counts: `Inv_JoinerAnnounced`).
- Run: `bash tools/tla_check.sh` (the spec is found by its name) or by hand, `java -cp tla2tools.jar tlc2.TLC -config models/tla/PublicRooms.cfg models/tla/PublicRooms.tla`.
- It proves nothing beyond the stated size, nothing about bytes, and nothing the text has not decided (section 4). It reads the reading of a room from its founding record, which is the text for how a roster is seated (P12); it does not say that a later record cannot change who reads the content, because no sentence says so (Asked 4).

## 4. Asked: what the text has not settled

The model does not decide any of these. Each is the exact question, then the sentences that pull each way.

**Asked 1. By what link does a non-member receive a public room's live stream?**
The question: a viewer with no seat is granted the stream's key on request. Over what link do the stream's chunks reach that viewer, given that the room's streams travel between members only?
- For a link that a non-member may use:
  - "A viewer needs no seat: grants are issued to any requester, with no admission ceremony." (CC 5.1)
  - "Anyone may view a public room's live stream, and only a member publishes one (CC 5.1)." (CC 3.2)
  - "Anyone, including the departed viewer, can re-subscribe and receive the current DEK on request." (CC 5.1)
- For none:
  - "Bindings travel only on member-to-member legs: a node dials only the room's MLS members at their derived call addresses, a departed member's leg is removed at the roll before the new binding is sent, and an inbound link from a non-member is closed before any frame is read." (CC 5.3.3.5)
  - The text's own table: "A non-member's view of a public room's live stream (CC 5.1, CC 5.3.3.5, CC 5.3.3.7) | OPEN. CC 5.1 states that a viewer of a public room's live stream needs no seat, and that the stream's key is granted to any requester. CC 5.3.3.5 closes an inbound link from a non-member. No sentence states the link by which a non-member receives the stream's chunks." (CC 8.3.4)

**Asked 2. Who keeps a public room's items, and where is the holding claim placed?**
The question: is a holding claim (`custody:ack:v1`) for an item of a public room placed at the room's scope and reaches the roster's nodes only, or at federation scope and reaches everyone; and may a node that is not a member's hold and serve the item's bytes?
- For the federation scope:
  - "`custody:ack:v1` at federation scope; a `community:listing:v1` row" (CC 4.4.3.4, table, row "Public room")
  - "A report is placed at the `cohort_scope` of the blob it is about: `self`, `family`, `community` or `affiliations` for a bounded cohort, `federation` for Commons and `public` content." (CC 3.1.3.3, rule 1)
  - "`community`, in a public room (CC 3.2) | the claimed nodes of the roster's members | the listing, the holding claims and, by asking a member's node, the content and the roster" (CC 5.2, table: a node outside learns the holding claims)
- For the room's scope, members only:
  - "The content's holding claims are placed at the community's scope and reach its members only (CC 3.1.3.3), and there is no non-member holder of community bytes (CC 6.1.5.3)." (CC 4.4.3.4)
  - "Both reach the audience CC 5.2 gives that scope and no one else." (CC 6.1.5.3, "Holding claims at every tier, bounded to the cohort")
  - "Its audience is still the roster's claimed nodes under the audience rule (CC 5.2)" (CC 3.2)

**Asked 3. What seat does a person with no age entry take in a public room?**
The question: does a person with no age row on record accept a public room's seat alone, and how does a guardian speak there for a ward who has several guardians?
- The text's table: "A public room's seat for a person with no age row, and a ward with several guardians (CC 3.4.13) | OPEN. No sentence says whether a person with no age row on record accepts a public room's seat alone. No row carries the co-sign of Q7 for a guardian who speaks there for a ward." (CC 8.3.4)
- For a seat alone: the joiner rule asks only for a live federation-scope owner-binding ("a joiner's acceptance counts only from a key whose occurrence sits on a node with a live federation-scope owner-binding", CC 4.4.3.6), and a person with no row is in no minor band.
- For no seat alone: "treat-as-child-unless-assured" (CC 3.4.13, Q5, "Age assurance"), and "A person a row on record places in a minor band has no such key ... They take part in a public room only through a guardian's seat" (CC 4.4.3.6).

**Asked 4. Can a room's record ever change who reads its content?**
The question: a later version of a room's record states another `cohort_subkind` (public to another, or another to public). Does the room's reading of who reads its content change, or does the founding record alone decide it, as it does for how the roster is seated?
- For the founding record alone:
  - "A room is private or public by its founding record, and no record change moves it between the two." (CC 3.1.3.2), said of `membership`, which "states how a roster is seated and nothing about who reads the content".
  - "A room of two is a community whose first version states `cohort_subkind: pair`. It is read from the first version only." (CC 3.2), said of the subkind `pair`.
- For a later record:
  - "`membership` states how a roster is seated and nothing about who reads the content, which `cohort_subkind` states (CC 3.2)." (CC 3.1.3.2): the content's reading is the subkind's, and no sentence says the subkind is final.
  - "The only plaintext bodies at community scope are an authorized `infrastructure` community's and a `public` room's, decided by the community record and never by the writer" (CC 4.4.3.4): "the community record", not "the founding record".
- The model answers `("undecided", "subkind_in_later_version")` where a later version states another subkind, and reads a later `membership` as moving nothing (the text).

**Asked 5. What is a record that seats by private room keys and states `cohort_subkind: public`?**
The question: is a community whose founding record states `membership: private` and `cohort_subkind: public` refused, or does it stand, and under which token?
- For refused: "A community whose `membership` is `public` seats identity keys, as this entry states above." (CC 3.1.3.2); the public subkind's roster is identity keys ("The roster is public.", CC 3.2), and a private room's voices are room keys "which sign nothing outside it" (CC 3.1.3.2). The roadmap lists "a private body that declares public" as a refusal.
- For it stands: "`membership` states how a roster is seated and nothing about who reads the content, which `cohort_subkind` states (CC 3.2)." (CC 3.1.3.2); and the refusals the text names are two: `membership_private_refused` (for an `infrastructure` community and a designated body) and `membership_not_a_community` (for a `self` room and a `family`); neither names this pair.
- The model answers `("undecided", "pair_private_seat_public_read")`.

**Asked 6. Which of two live listings of one room is the live one?**
The question: two listing rows of one room, each signed by a holder of the duty and neither superseding the other, stand at once (two holders sign a rename at the same time). Which is live?
- For one: "signed by a current `moderate`-holder of the community it names; one live row per community" (CC 3.1.1).
- For none: no sentence says how two concurrent rows are told apart, and "A rename or policy change is a `supersedes`" (CC 3.1.1) names no tie.
- The model answers `("two_live", ids)`.

**Asked 7. May a node that is not a member's serve a public room's rows?**
The question: the text says a reader asks "a member's node". If a reader that is not a member has fetched the room's rows and holds them, may it serve them to the next reader, and does its own holding of them matter to the room?
- For members' nodes only: "may read the content and the roster by asking a member's node" (CC 3.2); "Its audience is still the roster's claimed nodes under the audience rule (CC 5.2)" (CC 3.2).
- For any holder: "What a node holds at federation scope is public (CC 5.2), so serving it once the binding arrives discloses nothing." (CC 5.4.6, of public rows of a key), and "A node MAY hold any other row a stranger offers" (CC 5.2, "What a node holds from a stranger"), which is said of federation-scope rows, not of a room's.
- The model reads only the member's node (`may_read` is false at a node of an outsider).

**Asked 8. Which other rows of a public room does anyone read by asking?**
The question: the text names "the content and the roster". Are the room's votes, acknowledgements, removals, and the rows that carry its moderation read on ask too?
- For the two only: "may read the content and the roster by asking a member's node" (CC 3.2); "by asking a member's node, the content and the roster" (CC 5.2, table).
- For all: "A room whose content and roster anyone may read has no confidentiality claim against the public" (CC 3.2), and a reader "proves a post only with the rows that seat its author" (CC 3.2), which are roster rows.
- The model reads a row as the room's if `audience.place` places it in the room (`targeted_room`), which takes in every kind of row that is placed there; the TLA+ world serves `content` and `roster` only, and the row kind `vote` to members. The two are not the same decision, and neither is the text's.

## 5. What the model calls

| Question | Function here | Calls (the private answer) |
|---|---|---|
| how the roster is seated | `membership_of` | `seat.private_room` |
| who reads | `reads` | (the subkind of the founding record) |
| may this asker read the row | `may_read` | `audience.place`, `audience.receives` |
| to whom a row is pushed | `pushed_to` | `copy_row.route` |
| does an acceptance count | `acceptance_counts` | `audience.place`, `audience.is_owner_binding` |
| is the room listed for a reader | `live_listing`, `listing_shown` | `audience.place` (the scope of a regard row) |
| is a row an item; is a reply shown | `is_item`, `reply_shown` | `audience.place` |
| does a stream grant to a viewer stand | `stream_grant` | `key_grant.concludes` |
| may this key publish; does a leaving force a key | `publisher_allowed`, `leave_forces_rotation` | |
| is a declaration refused | `declaration_refused` | |

`python3 -I check_public_rooms.py` prints `RESULT: ok: N cases, K of K planted breaks caught` and exits 1 otherwise. It is not yet a step of `check.sh`.

## 6. A note for the crate (no Rust yet)

The crate has the private reading only. These functions must learn the public tier, in this order, each against this model's cases.

| Crate function | What changes | New fact a host passes |
|---|---|---|
| `audience_table` / `audience::place` | The table's cell `community`, `public_room: true` is read: a row placed in a room is, for a public room, also read by anyone on ask. The placement and the audience do not change (the roster's claimed nodes). | The room's reading: `Public`, `Roster` or undecided, from the founding record's `cohort_subkind` and `membership` and the later versions that state them (`public_rooms.reads`). |
| `audience::receives` | No change for a push. A new question beside it, `may_read`, for a reader who asks a member's node. | Whether the node asked is a member's node (the owners and the roster the caller already reads). |
| `copy::route` | No change to `offer` and `not_audience` for a peer. A new answer for a row asked for and served to a non-member (an outcome beside `serve`), where the room reads public and the node is a member's. | The room's reading; the link's `asked` fact (the peer asked, and was not pushed to). |
| `key_grant::concludes` | Legs 2 and 3 (`key_grant_recipient_not_seat`, `key_grant_key_not_of_voice`) are excused for axis `stream` where the room reads public. Legs 4 and after stand. Other axes are not excused. | The room's reading; the axis. |
| a stream's publisher check | `av_binding_publisher_not_member` (CC 5.3.3.5) is Edge's today; a kernel function for "the publisher is on the roster" serves it, and a viewer's leaving forces no rotation (`epoch`). | The roster at the binding's head; who leaves, a viewer or a member. |
| `content::answers` | No change: it takes the content rows of members, so a non-member's reply is no item. What is new is that a reply of a non-member reaches the reader's view only through `trust`. | The reader's trust set (the trust walk's). |
| `trust` / `ranked` | A new reading: `listing_shown` (the live listing row of a room, and a regard row of a trusted key on it). | The listing rows, the regard rows, the reader's trust set. |
| `seat` (the admission door, `seat::founding_refusal`) | The joiner rule: an acceptance into a public room counts only from a key with a live federation-scope owner-binding. The refusals `membership_private_refused` and `membership_not_a_community`. A later record that states another `membership` concludes nothing (it does, as `regime_fields`). | For each joiner key: the nodes it has an occurrence on, each node's owner-binding row, and whether it is live (`seat.live_owner`). |
| `tables` | The listing family and the regard family are in the family table already (`community:listing`, `regard:{subject_kind}`); the stream key grant axis is a known axis. | |

What each host must ask the kernel for, with no stand-in: the room's reading, the node asked, the reader's trust set, the joiner's nodes and bindings, the viewer's role in a stream. Until the host passes them, a public room reads as a private one (`Roster`), which is the fail-closed answer.

`seat.py`, `seat.rs`, `window.py` and `window.rs` are changed by another writer and are not edited by this page's files.
