# A key grant that names several roster heads

Reference: `key_grant.py`, `check_key_grant.py` (section "a grant that names several roster heads"). Text: CC 2.7.8 (the fold at
several tips), CC 2.6.1.9 (`refs.further_heads`), CC 2.4.1.1 ("An act names its head", "An older head"), CC 3.3.2 (the sealer is
proven through the roster). Pinned at kernel 0.12.0 and Constitution `ee66f836`.

## The rule

A key grant whose signer held several tips of a roster names one in `refs.head` and the others in `refs.further_heads`. The model's
rows carry all of them in `head`. The signer and the recipient are read as members of the fold of the tips the grant names
(CC 2.7.8). A grant that names one head is read at that head, as before.

Four consequences, each checked below:

- The grant is read at the tips it names, never at the tips its signer held. A tip left out is not read (CC 2.4.1.1: an act that names an
  older head counts at the head it names).
- A tip that is behind another named tip adds nothing; the order of the names adds nothing; a name that repeats is refused on the wire
  (a set holds no repeat, CC 2.6.1.2) and adds nothing in the model.
- A named tip that is not held makes the grant wait, as one head not held does today.
- The recipient, the signer and the minter are each read in that fold; the person link is still read in the grant's own causal past.

## Does the crate already read it so

By reading, yes, and the model agrees. `seat::members_at_row` (seat.rs:9707) reads every entry of `SeatRow::head()` and gives it to
`members_at`, which folds several heads by `Seats::tips_fold`; `key_grant.rs:203` is where the grant reads it. Two conditions sit outside the
crate: the adapter's `SeatRow::head()` must return `refs.head` and `refs.further_heads` together (its default is empty, seat.rs:244), and
`further_heads` must be a registered member of the key grant row. No row of `crates/ciris-kernel/tests/fixtures/key_grant.json` names two heads, and no test in `crates/ciris-kernel/tests` mentions `further_heads`.
(Not run here: no cargo; the crate's answers are read, not executed.)

## The cases

Each answer was written from the sentence beside it before the model was run. Every case is run in six arrival orders (as written,
reversed, four seeded shuffles); the answer is the same in all. Room `f` holds `a`, `d`, `e` (two voices of three decide); `addb`,
`addc`, `addh` each admit one key at head `f`, concurrently; `rb`, `rc`, `ra` remove `b`, `c`, `a`; `am` changes the protocol.
| Case | Answer | The sentence it rests on |
|---|---|---|
| 0 two tips: naming both concludes | concludes | CC 3.3.2 'the signing key ... seated at the roster heads the row names'; CC 2.7.8 'a member a tip adds is in where that addition meets its count ... starting from the members common to the tips': b and c are both in the fold |
| 0 two tips: the other order of the names | concludes | refs.further_heads is a set (CC 2.6.1.9, 2.6.1.2): its order is no part of the reading |
| 0 two tips: naming the recipient's tip alone | concludes nothing, `key_grant_signer_not_sealer` | one head is read at that head: b is no member at addc, so the minter is not seated (leg 4) |
| 0 two tips: naming the signer's tip alone | concludes nothing, `key_grant_recipient_not_seat` | one head is read at that head: c is no member at addb, so the voice is not seated (leg 2, which is read before leg 4) |
| 1 removed on one tip, carried on the other: a grant to them | concludes nothing, `key_grant_recipient_not_seat` | CC 2.7.8 'a member one tip admits and another removes is out' and 'a member is out where a version of some tip's line removed them and no later addition of them has that removal in its past' |
| 1 removed on one tip, carried on the other: a grant from them | concludes nothing, `key_grant_signer_not_sealer` | the same: e is out of the fold, so e is no minter seated |
| 1 removed on one tip, carried on the other: the others are unmoved | concludes | CC 2.7.8 'and the rest folds': b (added by addb) and a (common) are in |
| 1 the tip that carries them, alone | concludes | one head is read at that head: e is a member at addb (control: the fold, not the tip, puts e out) |
| 1 admitted on one tip and again admitted and removed on the other | concludes nothing, `key_grant_recipient_not_seat` | CC 2.7.8 'a member is out where a version of some tip's line removed them and no later addition of them has that removal in its past': the admission on the first tip is not later than the removal on the second |
| 1 admitted on one tip, and removed on the other: the first tip alone | concludes | one head is read at that head: x is a member at px1 (control) |
| 1 removed on one tip and added again after the removal on its own line | concludes | CC 2.7.8 'unless a later addition of them has that removal in its past': e is in |
| 2 tips of two protocols: a grant to the member one tip adds | concludes nothing, `key_grant_signer_not_sealer` | CC 2.7.8 'Tips that differ in protocol or policy wait: the roster is then the members common to them': b is not common, so b is no minter seated |
| 2 tips of two protocols: a grant to the added member | concludes nothing, `key_grant_recipient_not_seat` | the same: b is not in the roster, the voice is not seated |
| 2 tips of two protocols: members common to both | concludes | the roster is the members common to the tips: a and d are common, so a grant between them concludes |
| 2 tips that state the same protocol fold | concludes | CC 2.7.8 'compared by equality': the protocol stated is the protocol in force, so the tips do not differ and fold |
| 3 left out: the removal of the signer, in the grant's past: the grant stands at the heads it names | concludes | CC 2.4.1.1 'An act that names an older head than its signer holds is not refused for it, and it counts at the head it names' |
| 3 left out: the removal of the signer, in the grant's past: no eviction is concurrent, so it is in force | in force | rule 4 reads an eviction CONCURRENT with the grant; one in its past is not |
| 3 left out: the removal of the signer, concurrent with the grant | concludes | the seat is read in the row's own causal past and the removal is not in it (CC 3.3.2) |
| 3 left out: the removal of the signer, concurrent: out of force at a row that has both | out of force | rule 4 (key_grant.py in_force_at): out of force from the head of an eviction of the signer that is concurrent with it |
| 3 left out: the removal of the signer, concurrent: in force at a row that has only the grant | in force | the same rule: only a row that holds the eviction reads it |
| 3 the removal of the signer named too: the fold puts the signer out | concludes nothing, `key_grant_signer_not_sealer` | CC 2.7.8: b is removed on one line and added on no other line: b is out of the fold |
| 3 the removal of the signer named with the tip it follows: the older name is read under the newer | concludes nothing, `key_grant_signer_not_sealer` | CC 2.7.8 'newest counted versions among the heads it names': addb is behind rb |
| 3 left out: the removal of the recipient: the grant stands | concludes | counts at the heads it names (CC 2.4.1.1) |
| 3 left out: the removal of the recipient: in force (the recipient's eviction ends nothing) | in force | rule 4 reads an eviction of the signer only: no row evicts the signing key, so the caller passes none |
| 3 the removal of the recipient named too | concludes nothing, `key_grant_recipient_not_seat` | CC 2.7.8: c is out of the fold, the voice is not seated |
| 3 left out: the removal of the one who admitted them: the grant stands | concludes | counts at the heads it names: b and c are in at addb and addc |
| 3 the removal of the one who admitted them, named too: their admissions no longer meet the count | concludes nothing, `key_grant_recipient_not_seat` | (leg 2 is read before leg 4, so the token is the recipient's) CC 2.7.8 'meets its count on the voices of members the fold seats': a is out, the count of addb (a and d of three) is one voice of two |
| 3 left out: the removal of the admitter: in force (no eviction of the signer) | in force | rule 4 reads an eviction of the signer only: no row evicts the signing key, so the caller passes none |
| 3 left out: a change of protocol: the grant stands at the tips it names | concludes | counts at the heads it names; the tips it names do not differ |
| 3 the change of protocol named too: the tips wait at their common members | concludes nothing, `key_grant_recipient_not_seat` | (leg 2 before leg 4: the token is the recipient's) CC 2.7.8 'Tips that differ in protocol or policy wait: the roster is then the members common to them' |
| 3 one head, the removal left out (as today) | concludes | CC 2.4.1.1: a grant naming one head is read at that head, a newer removal left out |
| 4 a named tip not held: the grant waits on it | waits on `g` | CC 2.7.3 a row that names a row not held waits; it neither concludes nor falls. The row asked for again is the grant itself, as for one head not held today (case 'the roster's head is not held') |
| 4 a named tip not held: waits, not held with the other tips present | waits on `g` | the same |
| 4 a named tip that waits itself | waits on `g` | the tip is held but concludes nothing yet: the grant waits (the row to ask for again is the grant itself) |
| 5 three tips: all named | concludes | CC 2.7.8: the fold of every tip's changes |
| 5 three tips: the other order | concludes | refs.further_heads is a set: no order |
| 5 three tips: one rotated | concludes | the same |
| 5 three tips: the recipient's tip left out | concludes nothing, `key_grant_recipient_not_seat` | h is no member at the fold of addb and addc |
| 5 three tips: the signer and the recipient's tips | concludes | b and h are the members of the fold of addb and addh |
| 5 a tip named twice: read as named once | concludes | a set holds no repeat (CC 2.6.1.2): on the wire this row is refused (set_order); in the model a repeat adds no tip |
| 5 a named tip that is an ancestor of another named tip | concludes | CC 2.7.8 'the newest counted versions among the heads it names': addb is behind addb2 and adds nothing |
| 5 a named ancestor and the tip's recipient | concludes | h is admitted at addb2, in the fold |
| 5 a named id that is no roster row: read as the heads that are | concludes | NOT STATED in the text: derived from 'the fold of every tip's changes': a row that changes no roster adds no change |
| 5 a named id that is no roster row: it adds no member | concludes nothing, `key_grant_recipient_not_seat` | the same: c is admitted at addc, which the grant does not name |
| 5 a named id that is no roster row, with a real tip beside | concludes | the same: the two real tips fold |
| 6 the entitling grant names both tips, the forward one | concludes (forward of `g1`) | CC 3.3.2 'It concludes where the entitling grant concludes in the forward's own causal past and recipient_key is a key of the author's own voice seated at the head named': g1 concludes at its heads; k1 is seated at addk |
| 6 the entitling grant names both tips, the forward both | concludes (forward of `g1`) | the same |
| 6 the entitling grant names one tip, the forward both: the grant is not read by the forward's heads | concludes nothing, `key_grant_signer_not_sealer` | the entitling grant concludes at ITS OWN head (it names only addk, where b is no member): the forward has no grant to stand on |
| 6 the entitling grant names both tips, the forward one tip that does not seat the voice | concludes nothing, `key_grant_recipient_not_seat` | leg 2 of the forward: the voice k1 is no member at addb |
| 6 the entitling grant itself, naming one tip | concludes nothing, `key_grant_signer_not_sealer` | one head is read at that head |
| 7 a device of the minter's person signs, two tips | concludes | CC 3.3.2 'the signing key is a key of the minter's voice seated at the roster heads the row names': k1 is in at addk, c at addc |
| 7 a device of the minter's person signs, the recipient's tip alone | concludes nothing, `key_grant_signer_not_sealer` | one head: the minter k1 is no member at addc |
| 7 a device of the minter's person signs, the minter's tip alone | concludes nothing, `key_grant_recipient_not_seat` | one head: the voice c is no member at addk |
| 7 a key that is not the minter's person's signs, two tips | concludes nothing, `key_grant_signer_not_sealer` | the signer is no key of the minter's voice (leg 4) |
| 7 the signing device removed from its person's list before the grant, two tips | concludes nothing, `key_grant_signer_not_sealer` | the person is read in the row's own causal past (CC 3.3.2): k2 is no key of k1 there |
| 7 the signing device removed concurrently with the grant: it stands | concludes | the seat is read in the row's own causal past, so a removal that is not in it leaves the grant standing (CC 3.3.2) |

Two of my own expectations were wrong in detail, not in substance, and are corrected in the file as noted there: the token of a grant
that concludes nothing is the recipient's (`key_grant_recipient_not_seat`) whenever leg 2 fails, since leg 2 is read before leg 4; and a
grant that waits on a head not held names the grant itself as the row to ask for again, because a row that names a row not held is not
kept (the existing case "the roster's head is not held" says the same).

## Where the text and the model differ

| Case | Text | Model | Note |
|---|---|---|---|
| two tips that differ in `consensus_protocol_entrenched` alone, grant from `b` to `a` | concludes nothing, `key_grant_signer_not_sealer` (CC 2.7.8: protocol, entrenched flag, `policy` and `membership` "compared by equality"; `b` is not common) | concludes | `seat.rs:6203-6217` compares the protocol and a founder seating only; the model's `regime_of` the same. Pinned in `TEXT_DIFFERS`. `policy` and `membership` differences cannot be written in the model's rows at all. |

## What a signer gains by leaving a tip out

Written exactly, since "gains no seat it lacks" is true in one sense and false in another.

- True: the roster at the named tips is within the union of the rosters at each named tip alone (checked by `union_problems` over 178
  head sets). Naming a set of tips gives no seat that naming one of them would not give.
- False, against the fold of every tip the signer held: a tip left out that removes the signer, the recipient, or the one who admitted
  them, or that changes the protocol, is not read, so the signer is seated at the named tips where the fold of all of them would not seat it.
  This is the same as one older head today and it is the text (CC 2.4.1.1). Rows 3 above show each.
- Where a left-out removal of the signer is concurrent with the grant, `in_force_at` takes the grant out of force at any row that holds
  both. Where the removal is in the grant's past (it holds the row but the grant does not name it as a head), nothing takes it out:
  rule 4 reads concurrent evictions only, and the seat is read at the head named. That is today's reading of one older head.
- A left-out removal of the recipient, or of the one who admitted them, moves nothing in `in_force_at` (it reads evictions of the
  signer only).

A sentence for the rules page that is true: "A grant is read at the tips it names, never at the tips its signer held; a tip left
out gives the signer no seat that none of the tips it names gives."

## The survey: other acts that read the head a row names

"Fold" means the roster is `seat::members_at` / `members_at_with` / `members_at_row` over every entry of `head()`, and so the CC 2.7.8
fold. "Newest" means the act must also name every newest counted change in its own past (`newer_head_in_past`, seat.rs:13807), so a
tip left out makes it conclude nothing; a key grant does not, since it is an authored act (CC 2.4.1.1).

| Act | Where | Several named heads | Model |
|---|---|---|---|
| Key grant | key_grant.rs:203 (`members`), seat.rs:9707-9725 | Fold. Older head allowed. | `key_grant._roster`, `seat.members_at_row` |
| Where a row is placed and who it may name (any targeted family) | audience.rs:363, 793; copy.rs:278, 450-456 (`Joins::at_head` is `members_at_row`) | Fold. A head not held: the placement waits. | `audience.place(joins)` |
| MLS: the leaves at an Add's head, a Commit's tree, a Welcome's joiner | mls.rs:356, 412, 1024 | Fold for the members. | `mls.members_at`, `members_for_commit`, `vouches_for_commit`, `welcome_counts` |
| MLS: the group generation and suite a Commit stands under | mls.rs:688-695 (`group_and_suite`), 668-681 (`version_below`) | Read another way: the first head that states an MLS version; else the version below, followed only through a chain of single-head membership rows. Two heads that state different versions: the first in the row's `head()` order is read. | `mls.py` M2 (rulings M4 to M6) |
| An agent acts under its owner's trace consent | agent_consent.rs:506 (`agent_seat`), 725 | Fold (agent seat, or member seat for a registered agent). | `agent_consent.agent_seat` |
| A node takes a row from a refused peer: "a row of a room both are in" | refused_peer.rs:772 | Fold. | `refused_peer.line_room` |
| Duty holders' lone acts: quarantine marker, slashing verdict, takedown notice | seat.rs:2089-2160 (heads 2140, newest 2141, member of a marker's key 2147, holder 2160) | Fold, and newest. | `seat.lone_act_rule`, `lone_holder` |
| A review holder's reconsideration | seat.rs:2267-2290 (newest 2285) | Fold, and newest. | `seat.reconsideration_rule` |
| A moderator's lone removal of an agent's key | seat.rs:11577-11608 | Fold. The newest heads are read for the signer's standing (11605). | `seat.lone_removal` |
| A moderator's content withhold | seat.rs:2448-2466 | Fold at `r.head()`. No newest check in this function. | `seat.content_withhold` |
| A resignation | seat.rs:4419-4445 (newest 4432, seat 4442) | Fold, and newest. | `seat.resignation_concludes` |
| Contact end (a key revocation names the owner binding) | contact_end.rs:274 | Not a roster read: the binding must be among the heads named (`head().contains`). | `contact_end.py` |
| Content rows, content ends, tips rows | content.rs:161, 333, 696 (`seat_of`) | Not allowed by type: one head (`Option`), read in the content module's own seat model, not `members_at`. A second head is not read. | `conferral_content.py` |
| Acts under a conferral and ends of a standing | conferral.rs:93, 303 (`stale_head`) | Not allowed by type: one head. | `conferral_end.py` |
| A withdrawal's head | withdraws.rs:209 | Not allowed by type: one head, default none. | `withdraws.py` |
| A deferral response (the attester's seat) | amendment.rs:115, 258 | Not allowed by type: one head, read by the caller's `seats.seat(head, ..)`. | `amendment.py` |
| A build manifest, an act under a root grant | manifest.rs:685, 1146; standing.rs:107 | Not a roster: the head is a bundle; "descent from any one bundle the grant names is enough". | `manifest.py`; standing: `models/tla/CONFERRAL_END.md` section J |
| Counts and windows (not asked, listed for completeness): counted offers and unseats, acknowledgements, window openers and concluders, moderation readings, the accord halt confirmation | seat.rs:11798-11830 (`final_by_ack`), 12498-12510, 12761-12780, 2249-2262; window.rs:410-443, 997, 1039; moderation.rs:392 | Fold, and newest. | `seat.py`, `window.py`, `moderation.py` |

Reading: one general sentence is true for every act that reads a roster seat: "The roster an act is read at is the fold of the heads it
names (CC 2.7.8)." It must not be said of the acts in the last six rows, which name one head by type, or of the MLS version read, or
of contact end. A second sentence is needed apart from it and is a different rule: counted and lone acts must name the newest tips
(`newer_head_in_past`), authored acts such as a key grant need not.

## What this page does not cover

- A merge version that names the two tips (the roster "until a version names them"), read as a head of a grant.
- A difference of `policy` or `membership` (not representable) and the entrenched flag (a pinned difference, above).
- A named head that is a roster row of another room, or a `further_heads` entry that repeats `refs.head` (the text says each array is a
  set, and says nothing of the two together).
- Whether `further_heads` is registered for a `key_grant` row on the wire: CC 2.6.1.9 states it for counted rows. The Rust adapter
  fills `SeatRow::head()` from whatever the host gives it.
- The crate's own answers (no cargo run; nothing under `tests/` or `tests/fixtures` was touched).
