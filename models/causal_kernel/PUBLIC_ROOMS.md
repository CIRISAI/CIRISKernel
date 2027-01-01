# Public rooms (rules page)

Status: the model and its check are built (`public_rooms.py`, `check_public_rooms.py`, 47 planted breaks); the invariants are checked in TLA+ (`../tla/PublicRooms.tla`); the crate module is built (`crates/ciris-kernel/src/public_rooms.rs`, section 6). This is step 4 of `ROADMAP.md` (section 7). It is derived from the text and from the eight answers of the Constitution session (section 4), and the Constitution's steward may overturn them (#328).

A quotation is word for word from the Constitution's branch `rc26`, directory `constitution/`, with its CC number. Only the bold and italic marks of the source are left out. The sentences the eight answers add have not landed in `rc26` yet ("The sentences land in 1.0-rc26", the answers' own words); where an answer states one, it is quoted from the answer and says so. Where neither text nor answer decides, the question is in section 4 ("Open") and the model does not decide it.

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
- Every row placed in the room is read on ask, and a report filed privately with a duty holder is no row of the room (answer 8, section 4). A node that is not a member's serves no row of the room, whether it holds the row or not (answer 7).
- Model: `serves(rec, later, row, serving, W)` (the node asked), `may_read(rec, later, row, asker, serving, W)`. A row placed in the room by `audience.place` (`in_room`) is read by anyone where the node asked is a member's; any other row, and every row of a private room, is read by its audience (`audience.receives`). Breaks: `read_ask_any_node`, `serve_any_holder`, `read_public_no_ask`, `read_every_row`, `read_content_only`.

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
- What follows for a minor is stated in the text and is not read here: "A person a row on record places in a minor band has no such key, since no node carrying their occurrence carries a federation-scope owner-binding. They take part in a public room only through a guardian's seat (CC 3.4.13 Q5)." (CC 4.4.3.6). That is step 5. A person with no age entry takes no seat in a public room until an `adult` entry of the person is on record (answer 3): `public_seat`.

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
- Two live listings both stand, and a later listing that names both settles it (answer 6, section 4): "One live row per community" is the producer's duty, and a reader is shown each listing only through a regard for that very row.
- Model: `live_listings` (every live row), `listing_shown` (the live listings a reader is shown), asked in both orders of the rows. The trust set is the caller's (the trust walk's). Breaks: `listing_superseded_live`, `listing_withdrawn_live`, `listing_no_duty`, `listing_pick_one`, `regard_outside_trust`, `regard_stale`, `regard_not_federation`, `regard_negative`, `regard_withdrawn`, `regard_any_room`.

**P7. An item of the room.** A content row at the room's scope, by a member.
- "An item of a public room is a content row at `cohort_scope: community` with the room's `community_id`, authored by a member (CC 3.3.13)." (CC 3.2, "What a public room holds")
- Holding claims: the roster's nodes hold the bytes, and the holding claims are placed at federation scope and count only from a node whose owner is on the roster (answer 2, section 4): `holding`. Breaks: `holding_in_room`, `holding_any_node`.
- Model: `is_item`. It is the private reading: `content::answers` takes the content rows whose signer is a member. Breaks: `item_any_signer`, `item_any_scope`.

**P8. A non-member's reply holds no seat and is no item.** It is the writer's own federation-scope row naming the item. A reader is shown it only through trust.
- "A non-member answers an item of a public room by its own federation-scope row that names it: a `topical_relation:replies_to`, `comments_on` or `corrects` (CC 3.3.11). That row holds no seat and is no item of the room. A reader is shown it only where its author is in the reader's trust set (CC 4.4.3.34)."
- "A key enters a reader's view only through an edge of the reader's trust set or a seat in a room the reader reads. A flood of rows by other keys therefore shows a reader nothing, and costs a node no more than its receiver rates admit (CC 5.3.3.10). Removing an edge removes all that reached through it." (both CC 3.2, "The outside voice")
- Model: `is_item` (false for the reply), `reply_shown`. Breaks: `reply_shown_to_all`, `reply_trust_unread`.

**P9. A viewer of a stream needs no seat, and is granted no key.** A viewer's link is its own request to a member's node, answered downstream only (answer 1, section 4).
- "The exemption covers a `live_stream` of a `public` community (CC 3.2), and its viewers are not gated. A viewer needs no seat: grants are issued to any requester, with no admission ceremony." (CC 5.1, "Public-broadcast exemption")
- "Bindings travel only on member-to-member legs: a node dials only the room's MLS members at their derived call addresses, a departed member's leg is removed at the roll before the new binding is sent, and an inbound link from a non-member is closed before any frame is read." (CC 5.3.3.5)
- The answer: "A public room's stream is signed by its publisher and is not sealed: a key that any requester is given is no secret (CC 3.2 says so of the room's content). So no grant is made to a viewer, and your refusal of a grant to a non-member stays right. The viewer's link is its own request to a member's node, answered downstream only: the viewer sends no media and is relayed to nobody." (answer 1, quoted from the answer; not yet in `rc26`). "No reference transport builds the viewer's leg yet, and the ledger says so."
- Model: `viewer_link(rec, later, serving_is_member, leg)` (`ask`, `send`, `relay`), and `stream_grant`, which is `key_grant.concludes` for every axis: a recipient with no seat is refused, `key_grant_recipient_not_seat`. Breaks: `viewer_ask_any_node`, `viewer_sends_media`, `viewer_relayed`, `stream_viewer_granted`.

**P10. The publisher must be a member.**
- "The publisher of a stream there MUST be a member seated on the room's roster. A binding by a key that is not is refused, `av_binding_publisher_not_member` (CC 5.3.3.5), so a removed member publishes nothing further there." (CC 5.1)
- Model: `publisher_allowed`. Break: `publisher_any`.

**P11. A viewer who leaves forces no new key. A member removed does.**
- "Such a stream carries no confidentiality claim against departed viewers. Anyone, including the departed viewer, can re-subscribe and receive the current DEK on request. For such streams a viewer's leaving MUST NOT force rotation, since a viewer holds no leaf." (CC 5.1)
- "Rotation-on-removal remains MANDATORY for every gated roster. A roster is gated where viewing its stream needs a seat on it, which is every stream outside a `public` community." (CC 5.1)
- Model: `leave_forces_rotation`. Breaks: `viewer_leave_rotates`, `member_leave_free`.

**P12. A room is private or public by its founding record.** No later record moves it. Read by the founding row alone.
- "A room is private or public by its founding record, and no record change moves it between the two. A later version of its record that states another `membership` concludes nothing. A room that wants the other seating is founded anew." (CC 3.1.3.2)
- Model: `membership_of` (calls `seat.private_room`), `declaration_refused` ("concludes nothing"). Breaks: `membership_latest`, `decl_later_moves`. TLA+: `Inv_NeverPublic`. The same sentence is about how a roster is seated; who reads the content is read from the first version only, for every subkind (answer 4, section 4): `reads`. Breaks: `reads_later_subkind`, `decl_later_subkind_moves`.

**P13. What a declaration may say, and what is refused.**
- "An `infrastructure` community and a designated body (CC 4.3) MUST declare `public`, since others read their rosters. One that declares `private` is refused, at its founding and at a later version, `membership_private_refused`." (CC 3.1.3.2)
- "A `self` room and a `family` carry no `membership` and are seated by identity keys. A record of either that carries it is refused, `membership_not_a_community`." (CC 3.1.3.2)
- "`membership` states how a roster is seated and nothing about who reads the content, which `cohort_subkind` states (CC 3.2)." (CC 3.1.3.2)
- Model: `declaration_refused`. Breaks: `decl_private_unread`, `decl_later_unread`, `decl_not_community_unread`.
- The roadmap's two refusals, "a private body that declares public, and the reverse", are in part these two sentences (the reverse: a public body that declares `private`). A private seating with a public reading is refused, `membership_private_refused` (answer 5, section 4): `declaration_refused`, `reads`. Breaks: `decl_pair_unread`, `reads_pair_defaulted`.

**Not the kernel's.** "Posting into a `public` room is publication: the perceptual-hash tripwire of CC 1.13.3.4 runs on the post exactly as it runs on a promotion into the Commons, never inside a private cohort and never on the device." (CC 3.2, "Publication is the seam") It runs at a node, on bytes. It is part of the gate of step 4, and not read here. Nor is the rate at which a node takes strangers' rows ("costs a node no more than its receiver rates admit", CC 3.2).

## 3. The two invariants, checked

`../tla/PublicRooms.tla`: two rooms, two persons who may join and one outsider, three row kinds (`content`, `roster`, `vote`), every order of founding, invitation, announcement, acceptance, removal, posting, push, ask, and a later record. The small run (`PublicRooms.cfg`) has 596,708 distinct states, diameter 25. The large run (`PublicRooms_large.cfg`) has three persons and one outsider and two row kinds (`content`, `vote`; the roster row is in the small run): 14,245,048 distinct states, diameter 30, a few minutes on this machine. Both end `No error has been found`.
- `Inv_NoServeToNonMember`: nothing of a room founded private is ever served to a person who was never on its roster; in a public room every row placed in it is served on ask (answer 8), and nothing is pushed. The tally of any serving that breaks it is read from the history of the roster and the founding record, never from the guard of the ask.
- `Inv_NeverPublic`: a room founded private is read as private after any later record, and a room founded public as public.
- `Inv_JoinerAnnounced`: in a public room every joiner's acceptance came from an announced key (P5).
- `Inv_PairRefused`: no room is founded by a record that seats by room keys and reads public (answer 5).
- Planted departures, each caught: `PublicRooms_plant.cfg` (a private room serves any asker who asks a member's node: `Inv_NoServeToNonMember`); `_plant_push` (a public room pushes to every person: `Inv_NoServeToNonMember`); `_plant_flip` (the newest record decides the reading: `Inv_NeverPublic`); `_plant_join` (an unannounced key's acceptance counts: `Inv_JoinerAnnounced`); `_plant_pair` (a record that seats by room keys and reads public is founded: `Inv_PairRefused`). Each is caught in both sizes.
- Run: `bash tools/tla_check.sh` (the spec is found by its name) or by hand, `java -cp tla2tools.jar tlc2.TLC -config models/tla/PublicRooms.cfg models/tla/PublicRooms.tla`.
- It proves nothing beyond the stated size, nothing about bytes, and nothing the text has not decided (section 4). It reads the reading of a room from its founding record, which is the text for how a roster is seated (P12) and, by answer 4, for who reads the content.

## 4. Answered: the eight questions

The page asked eight questions where the text was silent. Each is answered by the Constitution session's answer of 2027-01-01 on CIRISConstitution#338 ("Public rooms: the eight answers", "Derived from the text and the steward's rulings of 2026-11-27 on public rooms. The steward may overturn them (#328). The sentences land in 1.0-rc26."). Each answer is a rule now, with the sentences it quotes. A sentence of `rc26` is checked word for word against `constitution/` of `rc26` (as of this page); a sentence only the answer states is marked "the answer's".

**1. By what link does a non-member receive a public room's live stream?** By asking a member's node, as for every other read of the room (the Constitution session's answer of 2027-01-01 on CIRISConstitution#338). The viewer gets no grant; its link is its own request to a member's node, answered downstream only: it sends no media and is relayed to nobody. The publisher is a seated member, and a removal in force ends their publishing.
- "An inbound link from a non-member is closed" (CC 5.3.3.5) is said of the members' call legs, and stays.
- "A viewer needs no seat: grants are issued to any requester, with no admission ceremony." (CC 5.1) is read with the answer's: "a key that any requester is given is no secret (CC 3.2 says so of the room's content)", and "A room whose content and roster anyone may read has no confidentiality claim against the public." (CC 3.2)
- Model: `viewer_link`, `stream_grant` (P9). No reference transport builds the viewer's leg yet.

**2. Who keeps a public room's items, and where is the holding claim placed?** The roster's nodes hold the bytes, and the holding claims are placed at federation scope (the Constitution session's answer of 2027-01-01 on CIRISConstitution#338). A holding claim counts only from a node whose owner is on the roster.
- "`custody:ack:v1` at federation scope; a `community:listing:v1` row" (CC 4.4.3.4, table, row "Public room"); "`community`, in a public room (CC 3.2) | the claimed nodes of the roster's members | the listing, the holding claims and, by asking a member's node, the content and the roster" (CC 5.2, table).
- "There is no non-member holder of community bytes (CC 6.1.5.3)" (CC 4.4.3.4) stands for a public room too. The sentence "The content's holding claims are placed at the community's scope and reach its members only (CC 3.1.3.3)" is said of every other community, and the answer corrects it to say so.
- Model: `holding`.

**3. What seat does a person with no age entry take in a public room?** None until an `adult` entry of the person is on record, and their own declaration is enough (the Constitution session's answer of 2027-01-01 on CIRISConstitution#338, with "the answer to 12 of the minors"). This is answered on the asking node for its own person.
- "treat-as-child-unless-assured" (CC 3.4.13, Q5) and "A person a row on record places in a minor band has no such key ... They take part in a public room only through a guardian's seat" (CC 4.4.3.6).
- How a guardian speaks there for a ward with several guardians stays open; it belongs to the minors step, and no adult is held up by it.
- Model: `public_seat`.

**4. Can a room's record ever change who reads its content?** No (the Constitution session's answer of 2027-01-01 on CIRISConstitution#338). `cohort_subkind` is read from the first version only, for every subkind, as the text says of `pair`: "A room of two is a community whose first version states `cohort_subkind: pair`. It is read from the first version only." (CC 3.2). A later version that states another concludes nothing.
- Model: `reads`, `declaration_refused` (P12, P13). TLA+: `Inv_NeverPublic`.

**5. What is a record that seats by private room keys and states `cohort_subkind: public`?** Refused, `membership_private_refused` (the Constitution session's answer of 2027-01-01 on CIRISConstitution#338). "Joining a public room is therefore a public act" (CC 3.2); "A community whose `membership` is `public` seats identity keys" (CC 3.1.3.2); and a joiner's acceptance counts only from an announced key (CC 4.4.3.6), which no room key is, so such a record could seat nobody after its founders.
- Model: `declaration_refused`, `reads`. TLA+: `Inv_PairRefused`.

**6. Which of two live listings of one room is the live one?** Both stand, and a later listing that names both settles it (the Constitution session's answer of 2027-01-01 on CIRISConstitution#338). "A reader is shown each only through a regard for that very row (CC 3.2), so nothing has to pick." "One live row per community" (CC 3.1.1) is the producer's duty: a holder supersedes the listing it holds.
- Model: `live_listings`, `listing_shown` (P6).

**7. May a node that is not a member's serve a public room's rows?** No (the Constitution session's answer of 2027-01-01 on CIRISConstitution#338). "Being in an audience permits serving a row" (CC 2.7.5), and the audience is the roster's nodes. A reader outside keeps what it read for its own reading. Whoever comes next asks a member's node, so that a removal and a takedown are read as the room has them.
- Model: `serves`, `may_read` (P2).

**8. Which other rows of a public room does anyone read by asking?** Every row placed in the room (the Constitution session's answer of 2027-01-01 on CIRISConstitution#338). "The only plaintext bodies at community scope are an authorized `infrastructure` community's and a `public` room's, decided by the community record and never by the writer" (CC 4.4.3.4): the tier is the room's, for every row at its scope. "The content and the roster" names what a reader comes for. A report filed privately with a duty holder is no row of the room and is not read. The TLA+ world follows: it serves every row placed in a public room on ask.
- Model: `in_room`, `may_read` (P2).

### Open (what neither the text nor the answers settle)

- What token does the refusal of a joiner's acceptance from an unannounced key carry? The text names none; the model and the crate use `acceptance_not_counted` (the module's).
- What token does a later version of a record that states another `cohort_subkind` carry? The text says only that it "concludes nothing"; the crate's `FoundingRefusal::SubkindAfterFounding` and the model use `cohort_subkind_after_founding`.
- On which nodes does a joiner's key have an occurrence? The rows of the seat rule do not say which node a key is on, so the host states it (`joiner_nodes`); the text's "a key whose occurrence sits on a node" names no row that holds it.
- Is the founders' own signature on a public room's founding record a joiner's consent that needs an announced key? Built: no; the joiner rule is asked of admissions after the founding.
- Is an agent's key a joiner for the joiner rule? Built: the door asks every acceptance of a proposal, whatever seat it is for.
- May the other refusals of `public_rooms::declaration` (an `infrastructure` community or a designated body that declares `private`, and `membership_not_a_community`) be read by `founding_refusal`? The text decides them (CC 3.1.3.2), but reading them changes the answer for rooms that are not public; not built.

- How does a guardian speak in a public room for a ward who has several guardians? (The answers: "stays open. It belongs to the minors step".) Not read here.
- What token does the refusal of a seat to a person with no `adult` entry carry? The answers name none; the model and the crate use `public_seat_no_adult_entry`, and the crate's `not_a_member_node`, `acceptance_not_counted` and `not_placed` are also this page's own words for refusals the text does not name.
- A person with an `adult` entry and a `minor` entry both on record: which counts for the seat? Answer 3 says "no seat until an `adult` entry is on record"; the model reads any `adult` entry as enough and does not read a later `minor` one. The minors step may say otherwise.

## 5. What the model calls

| Question | Function here | Calls (the private answer) |
|---|---|---|
| how the roster is seated | `membership_of` | `seat.private_room` |
| who reads | `reads` | (the subkind of the founding record, read from the first version only) |
| may a node serve a row | `serves` | (the owners and the roster) |
| may this asker read the row | `may_read`, `in_room` | `audience.place`, `audience.receives` |
| to whom a row is pushed | `pushed_to` | `copy_row.route` |
| does an acceptance count | `acceptance_counts` | `audience.place`, `audience.is_owner_binding` |
| which listings are live, which are shown | `live_listings`, `listing_shown` | `audience.place` (the scope of a regard row) |
| is a row an item; is a reply shown | `is_item`, `reply_shown` | `audience.place` |
| what is a viewer's link; does a stream grant stand | `viewer_link`, `stream_grant` | `key_grant.concludes` |
| where is a holding claim placed, does it count | `holding` | `audience.place` |
| may a person take a seat | `public_seat` | |
| may this key publish; does a leaving force a key | `publisher_allowed`, `leave_forces_rotation` | |
| is a declaration refused | `declaration_refused` | |

`python3 -I check_public_rooms.py` prints `RESULT: ok: N cases, K of K planted breaks caught` and exits 1 otherwise. It is not yet a step of `check.sh`.

## 6. The crate

`crates/ciris-kernel/src/public_rooms.rs` has one function for each question above, each with a doc that names its model function ("The reference is `public_rooms.function`") and the rule; a refusal is an enum with an `as_str` token. `tests/public_rooms.rs` replays `tests/fixtures/public_rooms.json` (made by `tools/kernel_fixtures.py` from the check's cases and the sweep) and prints `conformance public rooms (check_public_rooms.py): N cases, 0 disagreements`. The planted breaks are in `tools/kernel_crate_plants.sh`, each named after the model's break it follows. The facts a host passes are in `crates/ciris-kernel/ADOPTING.md`, "Public rooms".

| Crate function | Change |
|---|---|
| `audience::place`, `audience::receives`, `copy::route`, `key_grant::concludes`, `content::answers` | None. By the answers, a public room's audience is still the roster's claimed nodes, nothing is pushed to a node whose owner has not joined, a viewer is granted no key, and a non-member's reply is no item. |
| `audience::AudienceRow` | Two new methods with defaults that read as before: `declared_membership`, `declared_subkind`. |
| `public_rooms` (new) | `reads`, `seating_of`, `declaration`, `serves`, `may_read`, `in_room`, `acceptance_counts`, `live_listings`, `listing_shown`, `is_item`, `reply_shown`, `viewer_link`, `holding`, `public_seat`, `publisher_allowed`, `leave_forces_rotation`. |

What is left to the host or to another step: the viewer's leg of a transport; a guardian's voice for a ward with several guardians (the minors step). Until a host passes the room's reading, a public room reads as its roster's (`Roster`), which is the fail-closed answer.

### The seat rule asks the module

Two places of the seat rule ask `public_rooms`, in the model (`check_public_door.py`, scene file `public_door.json`) and in the crate (`tests/public_door.rs`). Neither copies the reading.
- **The joiner rule at the admission door.** `seat.public_consent` / `seat::public_consent` is the one place that asks `acceptance_counts`, of the room's FIRST record. It is read where an acceptance is judged (`seat.admission`, `admission_over`: refusal `acceptance_not_counted`) and where the joiner's signature on an admission is read (`Seats.accepted`). The facts about the key's node are the host's: `seat.JOINER_NODES`, and in the crate the defaulted `CutSpec::joiner_nodes` (a `JoinerNode` for each node the key has an occurrence on). With none stated, no key is known in a public room (fail closed). A room whose first record does not declare it public never asks.
- **The founding refusals.** `seat.founding_refusal` / `seat::founding_refusal` asks `declaration_refused` / `declaration` (`public_declaration`): a founding record with `membership: private` and `cohort_subkind: public` is refused, `membership_private_refused`; a later version of a community's record (scope `record`) that states another `cohort_subkind` concludes nothing (`cohort_subkind_after_founding`, our word).

Built where the text and the answers do not say, each is a question below: the founders' own signatures are not asked; the door asks every acceptance (a member's and an agent's); a later version's other subkind concludes nothing in every room, public or not (answer 4: "for every subkind").
