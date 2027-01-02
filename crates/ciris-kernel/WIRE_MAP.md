# The wire map: `ceg-row/2` to the crate's row views

**The moderator election changed in 0.13.0, and this map's older entries for it are superseded** (sections and tables below that name
an opening row, `ballot:moderator_opening`, `ElectionOpen`, `election_open`, a receipt of a seating or `seat::election_closed`: G12, G13, N1
and N4 where they speak of an election). Nothing signed opens an election; a ballot, a decline and an acceptance state the election's id.
Present these rows as [`ADOPTING.md`](ADOPTING.md), "The moderator election and the lock", says.

This note maps each field a crate row view reads to the signed wire statement it comes from. A store builds
exactly this map to present rows, and a minter reads it the other way, to turn a neutral case
([`VECTORS.md`](VECTORS.md)) into signed statements.

Sources read:

- The Constitution at `origin/rc23-next` `d5d42bf`: `manifests/signed_object_v2.cddl` (the row and object CDDL, the
  working schema CC 2.6.1.4 names; `ietf/signed_object.cddl` is the frozen schema of the published
  Internet-Draft -04, rebuilt byte for byte, so it lacks what came after, such as a join's `further_prev`), `manifests/family_payloads_v2.cddl`, `manifests/family_model.json`
  (columns `authorship`, `second_signers`, `count`, `names_head`, `standing_act`, `confers`, `body`), and the text
  of CC 2.4.1.1, CC 2.4.1.2, CC 2.6.1.1 to 2.6.1.11, CC 3.1.3.2, CC 3.1.4, CC 4.4.3.12, CC 4.5.4, CC 4.5.13.
- The crate at `release-0.5.0-wip` `11804e1` (root-fold merged), and the row fields the unmerged lanes add:
  `roster-merge` `23b26c1`, `audience` `3a37cd2`, `charter` `48b44ad` (which contains `persist-gaps` `9e791b3`),
  `key-person` `70af5e8`, `room-key-vectors` `d991aa5` (fixture only), `key-end-retained` `44c697c`. The tables
  below are the union.
- For section 6.4 (room keys at scope `key`) and G35 to G42: the Constitution at the kernel's pin `v1.0-rc23-pre2`
  (`13e13bf`), read from the tag with `git archive` (read-only), and the crate at `kernel-v0.5.1` (`7ef837c`). G35 to
  G42 were this map's readings, ruled by the Constitution on 2026-11-30 (G36, G37, G41, G42 with their text owed).
- The Constitution's readings at `d5d42bf` (family model sha256 `94a6ac96`) of every N and G below. Each is cited **TEXT** (the text says it, or it follows from the
  text), **RULED** (the Constitution's ruling where the text is silent or contradicts itself; the text change it
  names is to follow), or **PROVISIONAL** (ruled for now, the rule not yet in the text).
- The field lists the models and modules already state, checked against the tables below: `models/trust_root/root.py`
  (a bundle's holders, seats, charter, version, family, recovery, and `prev` as `refs.prev` then `refs.further_prev`
  for a join), `models/causal_kernel/key_end.py` (a record; a rotation's `succ_of`, both signatures and `at_old`; a
  revocation's `revoked_after`; a statement), `trust_rows.py` (an edge's `trust:accepts:v1`, destination,
  `trust_classes`, `trust_depth`, `on_behalf`; a licence's authority and class), `audience.rs`'s module doc (family,
  cohort scope, `history_on_join`, named keys), `window.rs` (`window:held`, `window:landed`) and `head::Entry`.
  ADOPTING.md's "Presenting rows" section gives the rules for presenting rows as prose; this note is the map by
  field.

Markers used below:

| Marker | Meaning |
|---|---|
| **D** | Derived by the store from wire members or other held rows; no single member carries it. The rule is stated. |
| **T** | Table data (`governance_policy.tsv`, `governance_policy_acts.tsv`, the window specs), not a row member. |
| **L** | Store-local: the store's own state (first-held instants, purge bookkeeping), never signed. |
| **NO WIRE FAMILY** | The crate reads a fact a signed row should carry, and no family, member or role carries it. Listed, with the Constitution's rulings, in [the findings](#the-no-wire-family-findings-ruled). |
| **[Gn]** | A mapping the text did not state plainly, now cited TEXT, RULED, PROVISIONAL or kernel's choice. Listed in [the guessed mappings](#guessed-mappings). |

## Lengths and units

Every instant on the wire is POSIX milliseconds. In 0.5.0 `window::spec_from_policy` returns `Spec::secs` as the
table's bare SECONDS, in the caller's instant type: a caller whose instants are milliseconds multiplies `Spec::secs`
by its ticks per second (checked) immediately after `spec_from_policy`, in one place. This is a defect of 0.5.0,
fixed in 0.5.1. Every other length (`head::Entry::length`, `key_end::well_formed`'s ceiling) is given by the caller
in its own unit.

## 1. The statement and its three ids

A row is one `COSE_Sign1` statement, or several over one payload (CC 2.6.1.1, 2.6.1.9).

| Wire element | Where | What the crate takes from it |
|---|---|---|
| `alg` | protected label 1 | Nothing. The constant `-70100`, the composite ML-DSA-65 with Ed25519. This is the only signature suite of a row; there is no other suite member on a row. (`suite` in an `mls:leaf_vouch` payload is the MLS ciphersuite, 77 or 61517 (0xF04D), and no crate view reads it; the `suite` of an `mls` member, below, is the same ciphersuite and the crate reads it.) |
| `cty` | protected label 3 | Nothing. The constant `application/vnd.ciris.row+cbor`. |
| `kid` | protected label 4 | The signing key: a 32-byte RFC 9679 thumbprint. Presented as the key's identity reference (`urn:ietf:params:oauth:ckt:sha-256:` + base64url of the 32 bytes). This is `Row::signer` on every view, the root lane's included [G1]. |
| `iss` | CWT label 1 | The signer's stable identity: its genesis key's identity reference; under a room key, the voice (the identity reference of the voice's first room key). Not `Row::signer` [G1]. A key that a live occurrence of an identity binds MUST sign as that identity: `iss` is the identity's reference and `kid` is the key's own (CC 2.6.1.7, CC 3.3.6.4; ruled 2026-12-14). It signs under its own reference on two rows only: its proof of possession on an `identity:occurrence` row (the first that adds the key and every later one: a renewal, a re-add, a moved route), which MUST be so signed (CC 3.3.6) and is presented among `RouteRow::voices` as the proof, never as a voice of the identity; and its own revocation of itself, which MAY be, and is then judged with no other row (CC 2.4.1.1). Any other statement such a key signs under its own reference is no voice of anyone, `seated_key_signs_as_itself` (concludes nothing); the row stands or not on its other statements. Seating is read in the row's own causal past, and a reading whose past is not held waits; it never defaults to a voice. The crate's answer is `seat::Persons::statement_voice(kid, iss, own_row)` (and `seat::statement_voice_at`), returning a `StatementVoice`. The root lane reads `kid` too (`RootBundle::statements`, `RootGrant::signer`, `RootGrant::signers`): its fold judges the key, and the holder a key speaks for is resolved from the bundle's `holders` and its cited key records [G1]. |
| `sub` | CWT label 2 | What the row is about: an identity reference (a key subject), a group id `group-…`, a lineage name, or other text. Read per family below. |
| `iat` | CWT label 6 | `floor(asserted_at / 1000)`, seconds. A verifier refuses disagreement, so the crate reads the payload's `asserted_at` (ms), never `iat`, except `RootBundle::iat` and `RootBundle::statements`. |
| `nbf`, `exp` | CWT labels 5, 4 | Derived from `valid_from`, `valid_until`. Not read. |
| edition | CWT label -70003 | The constant 2. Not read. |
| `typ` | protected label 16 | `ceg-row/2` for a row; a signed object that is not a row carries `ceg-genesis-bundle/2`, `ceg-revocation-snapshot/2` or `ceg-boot-manifest/2`. |
| row type | protected label -70001 | One of `scores`, `delegates_to`, `supersedes`, `withdraws`, `recants`. Feeds the kind (section 6). |
| family id | protected label -70002 | The family's registry prefix with each `{name}` written `.name` and each `*` written `.`: `membership:.stage`, `key:record`, `trust:.job:.version`. A `withdraws` or `recants` carries its target's family id, no `dimension`, and its target's `sub`. |
| payload | the `bstr .cbor attestation-envelope` | Every member below. |

**The key type.** `Row::Key` (and the `Key` of every view) is a key id. On the wire every party is named by
one spelling, the identity reference: `urn:ietf:params:oauth:ckt:sha-256:` followed by the unpadded base64url
(43 characters) of the key's 32-byte RFC 9679 thumbprint (CC 2.6.1.1). That text is the crate's key id:
`iss`, `author`, a key `sub`, `subject_key_ids`, `member`, `members[].key`, `holders[]`, `serve_nodes[]` and every
role party carry it as written. `kid` (protected label 4) is the same thumbprint as bare bytes: a store turns
it into an identity reference before presenting it. A dimension segment naming a key carries the bare
base64url thumbprint, the reference less its prefix. A store that keeps the 32 bytes as its key id instead does
so for every field alike; the crate compares keys only by equality and order.

**The suite.** The crate holds no suite and verifies nothing: signature verification, the composite algorithm
(`alg` -70100) and its halves are the caller's and Verify's. No view reads `alg`.

**The three ids.** Verify against this before anything else: it is the main trap.

| Id | Input | Names | Where the crate uses it |
|---|---|---|---|
| **row id** | `["CEG-row/2", type, family, sub, author or null, payload bytes]`, SHA-256, `[-16, digest]` | the row: the same for every voice of a counted row, and unchanged when a voice, a receipt or a disclosure is added | `Row::id`, `SeatRow` ids, `ContentRow::id`, `ConferralRow::id`, `StandingRow::id`, `AudienceRow::id`, `head::Entry::id`, every id inside `names()`, every id an accessor returns (`of`, `target`, `head`, `under`, ...) |
| **statement id** | `["CEG-statement-id/2", protected bytes, payload bytes]`, SHA-256 | one voice | Only where the crate takes one crate row per statement: a later cosignature of a root grant presented as its own `RootGrant` row (`RootGrant::cosigns`). Never inside `refs`. |
| **object id** | `["CEG-object/2", typ, author or null, payload bytes]`, SHA-256 | a signed object that is not a row (a genesis bundle, a revocation snapshot): the same for every voice of a counted object | `RootBundle::id`, `RootBundle::prev`, `RootGrant::bundles`, `RootGrant::attached_head`, `StandingRow::head` of an act under a root grant, and any `refs` entry naming a bundle |

A `row-ref` in `refs` is `[2, [-16, digest]]` and names a row id or an object id, never a statement id. A
store keys rows by row id, so the statements of one counted row land on one crate row.

**Counted and authored.** A family is authored or counted by its `authorship` cell in `family_model.json`, arm by
arm on its selector (CC 2.6.1.3). Read the arm from the row, never from a payload member:

- **Authored**: the payload carries `author`, the `iss` of the one who authors it, and the row id reads it. The
  author's statement is the row. A further statement over the same payload is accepted only in a role the
  family's `second_signers` cell names, its `iss` the party that role names: the delegate (`sub`) of a scoped
  `self:delegates_to` or `trust:confers`, the bound node (`sub`) of an owner-binding, the occurrence key
  (`occurrence_key_id`) of an `identity:occurrence`, the predecessor key (the record under `refs.target`) of a key
  rotation, a listed member (`members`) of a `group:roster` version. A voice of a count an authored family counts
  (an owner-binding an affiliation cosigns) is accepted too.
- **Counted**: no `author`; the row id takes null. The row is N statements over one payload, one per voice, all
  with one row id. `refs.head` (and `refs.further_heads`) is inside what every voice signs. The selector `act=group`
  of a family model cell means "several statements over one payload"; `act=own` means one statement by the author.

**What makes a row counted, for the crate.** A crate row is counted (`SeatRow::conf` is `Conf::Group`) when its
wire row is of a counted arm: several statements over one payload, no `author`, counted over the roster or bundle
`refs.head` names. The crate presentation is one crate row per row id:

| Accessor | Counted wire row |
|---|---|
| `Row::id` | the row id |
| `Row::signer` | the `kid` (as an identity reference) of one verified statement, the one with the least statement id bytewise [G2] |
| `SeatRow::cosigners` | the `kid` (as an identity reference) of every other verified statement over the payload, a set |
| `SeatRow::signing_key` | `None`: the signer is already the key that signed |
| `Row::names` | the payload's `refs`, the same for every voice |

When a later voice arrives the store presents the same crate row again with a longer `cosigners()`; its id does
not change. `SeatKind::Cosign` (a separate cosignature row naming its content) has no wire row in this form: a
voice is a further statement, never a row of its own (CC 2.6.1.4, "`cosignatures`, `quorum_signatures`: a further
statement over the same payload, counted; never a payload member"). A store does not present `Cosign` rows.

## 2. Where the scope word, family, sub, signing key and suite come from

| Fact | Wire source |
|---|---|
| family (registry pattern) | label -70002, the family id; respelled as the registry pattern by turning `.name` into `{name}` and `.` into `*` |
| the leaf and version | payload `dimension`: the full scored dimension, leaf and `:vN`, e.g. `membership:widening:v1`. The `{name}` segments of the family pattern take the leaf's segments; the last segment is the version. A row with no `dimension` (`group:roster`, `key:record`, a `withdraws`, a `recants`) has no leaf. |
| family parameter (`quarantine:{state}`, `slashing:{outcome}`, `takedown_notice:{basis}`, `reconsideration:{grounds}`, `licensure:{authority_id}`) | the `dimension` segment at the `{name}` position. A segment naming a key carries the bare thumbprint (the identity reference less its prefix, CC 2.6.1.1). |
| `sub` | CWT label 2 |
| the signer | protected `kid` (label 4), as an identity reference; its person (`iss`, the voice in a private room) is derived by the persons map [G1] |
| the signing key | protected `kid` (label 4) |
| the suite | protected `alg` (label 1), the constant -70100; no row chooses a suite |
| the scope word of a seat | per family (section 7.2, `SeatRow::scope`): `"member"` on a widening or removal, the payload `scope[]` token on a `delegates_to`, `"record"` on a later `group:roster` version, `"registered"` on a `key:record`, `"owner"` on an owner-binding |
| the cohort scope of a row (placement) | payload `cohort_scope`, with `community_id` or `family_id` (each a group id); `addressed` is a row whose signed `for_key_id` names its recipient (TEXT, CC 6.1.9); a row with no `cohort_scope` takes its family's placement rule (placed by another row) [G3] |

## 3. What a row names

`Row::names` is every row id or object id in the payload's `refs`, all roles flattened into one list:

| `refs` member | Shape | Meaning | Crate accessors fed |
|---|---|---|---|
| `head` | one `row-ref` | the roster head a counted row is counted over; the head an act is exercised at; the head an end acts from; a version's predecessor; the bundle a root-lane row is counted over (an object id) | `SeatRow::head`, `ContentRow::head`, `ConferralRow::head`, `StandingRow::head`, `RootGrant::bundles`, `head::Entry::head` |
| `further_heads` | a set | further tips beside `head` | `SeatRow::head` (with `head`), `ContentRow::parents` |
| `prev` | one `row-ref` | the predecessor in a signer's own series; a content row's predecessor; a bundle's predecessor (object id); a landing's held row | `ContentRow::prev`, `RootBundle::prev`, `WindowRow::receipt` |
| `further_prev` | a set | further content predecessors; a bundle join's further predecessors (CC 2.6.1.11 text) | `ContentRow::prev`, `RootBundle::prev` |
| `answers` | one `row-ref` | the proposal or grant a reply answers; the window or proposal an answer answers | `SeatRow::of` (a reply to a grant), window answers |
| `target` | one `row-ref` | the row withdrawn, superseded, recanted, cut or removed; a window step's opener; a rotation's old record | `SeatRow::target`, `ContentRow::retracts`, `Record::succ_of` |
| `trusted_through` | a set of at most 64 | a key revocation's last rows held good; an end's or a keeps row's held-good content tips | `ContentRow::tips` |
| `also.ack` | a set of 1 to 256 | the acts a receipt acknowledges; a snapshot's scope head | `SeatRow::of` on an `Ack`, `ConferralRow::of`, `StandingRow::on` of a receipt |
| `also.cites` | a set | a cited row: a widening's acceptance, a keeps row's end, a landing's counted rows, a bundle's key records and bindings, an eviction's voices' key records | `ContentRow::extends`; the standing acceptance a widening names |
| `also.under` | a set of exactly one | the edge a deputy's edge hangs from; on a node's row in a private room, the in-room owner-binding | `SeatRow::under`, `ConferralRow::via`, `StandingRow::via` |
| `also.stands_on` | a set of exactly one | the acceptance a row under a root grant stands on | `StandingRow::on` of an act |
| `also.voice` | a set of exactly one | the head of the key roster of the voice a room key signs for; on a `consent:state:*` row signed by a roster key of a self, and on `mls:commit`, `mls:key_package`, `mls:welcome` and `mls:leaf_vouch` rows signed by a self-roster key that is not the roster's genesis key (M10, 2026-12-04), the newest head of that self's key roster the signer holds in which the signing key is seated (the Constitution's rulings C2.2 and M10, 2026-12-04) | the private-room door (`roomkey.py`); a store reads it before presenting the row as its voice's. No accessor of its own: it is one of `Row::names`, and so puts the voice's roster in the row's past, where the person map reads it (section 6.4). A voice-roster row names its head in `head` instead [G35] |

**A `consent:state:*` row's `refs`** (the Constitution's ruling C2, 2026-12-04; read by `consent_state::consent_read`):
`head` names the owner-binding on an owner's row for a key it owns, and nothing on a key's own row; `also.voice` as
above (a key of no roster names none); `prev` names the party's latest earlier consent row for that key (grants,
revokes and their withdrawals; the series is the person's, not the key's; the first names none); `also.cites` names
the party's other standing revocations only where they are concurrent, so every one is in a grant's past. A
withdrawn revocation and its `withdraws` / `recants` are both presented as `Word::Revoked` (C1.9).

Two members name a bundle outside `refs` and still belong in `names()`, because the crate derives a row's causal
past from `names()` alone:

- `trust:accepts` payload `attached_head_digest` (a `hash-digest`, the bundle's object id). `RootGrant::attached_head`.
- None other. An election is its opening row (`ballot:moderator_opening:v1`), and the election's id is that row's id:
  a ballot, a decline and the seating name the opening under `refs.answers` (RULED [G12]), and the seating cites the
  ballots, withdrawals and declines it counts under `refs.also.cites` (TEXT [G13]). The registry's `election id` and
  `ballot set digest` members are the withdrawn close and are not presented (names ruled 2026-11-29; in the registry with the rc23 text; a store keeps the close shut until then).

## 4. Objects: rows, keys and groups

`seat::Obj` is `Row(id)` or `Key(k)`; `Obj::from_reference` types a reference by form: `[-16, digest]` is a row, an
identity reference is a key.

| Wire reference | `Obj` |
|---|---|
| a row id in `refs` | `Obj::Row(row id)` |
| an identity reference (`sub`, `member`, `members[].key`, `holders[]`) | `Obj::Key(identity reference)` |
| a group id `group-…` (payload `group`, `community_id`, `family_id`, `on_behalf_of`; a `sub` of a group's row) | the group object is the group id itself, never one chosen first version (TEXT [G4]): two first versions under one id can exist and wait as tips, so a store presents every first version whose `group` is that id, and both are tips. `Obj::from_reference` recognises neither form: a group id is no thumbprint URI and no digest pair. **The 0.5.0 bridge** (accepted): the crate's community test reads a group as the founding row whose object is itself (`Obj::Row(own id)`), so a store presents `Obj::Row(the first version's row id)` for a group with one first version. A reference naming a group BY ID ALONE (an acceptance edge's destination, a licence's authority, `overseen_by`, a root grant's room token, a listing's group) resolves through `seat::group_of` (undecided-ids lane) only where exactly one founding row is held under that id; with two it is `Undecided`, naming the rival, and concludes nothing. A row that names a HEAD is unaffected: the head puts it on one chain. **The residual, stated:** two first versions under one group id are read by the 0.5.0 crate as two groups (two objects), not as two tips of one: a founder that signs two founding records under one id makes two rooms that share an id, until the community test reads the id as the object (after the tag). |
| a lineage name (`family_key_id`, a `sub` naming it) | not an `Obj`: `RootBundle::family` |

**A group's id** is derived, never chosen: `"group-"` + base64url (unpadded) of SHA-256 over
`["CEG-group/2", group_kind, first_members (a set of identity references), founded_at (ms), nonce (32 bytes)]`,
taken from the first version. A case that founds a group gives those inputs; the minter derives the id.

**A self roster** (key-person; corrected at the tag): its object is its founding row, an `Offer` whose `obj()` is its
own row id, of scope `self`; each device key is seated by a counted `Offer` of scope `self` over that row
(`Conf::Group`, policy `self_roster_add`), and an eviction is the counted `Unseat` (`self_roster_evict`). Never
`Obj::Key(identity)` and never scope `key`: `key` is the VOICE roster's scope (a private room). Read from the code:
a founding row is `obj() == Obj::Row(id())` (`seat.rs` 2723); the self rosters are the founding offers whose kind is
a self roster, read through `SeatLaw::kinds` (5025-5040). On the wire the founding row is the first self-roster row,
the one the first bind names in `refs.head` (the genesis key's own record): that wire row is this map's reading, not
the code's.

## 5. Instants

Every instant on a row is a POSIX millisecond integer (`ms-time = uint`, no tag, never a float). The crate's
`T` and `Instant` types take them as given (persist's `Micros` is microseconds: multiply by 1000 or keep ms
throughout; never mix).

| Crate | Wire |
|---|---|
| `Dated::asserted_at`, `head::Entry::at`, `WindowRow::at`, `KeyEndRow::statement().0`, `KeyEndRow::instant` | payload `asserted_at` |
| `Dated::valid_until` | payload `valid_until`; where a family states `expires_at` instead (a proposal, a takedown notice), that member |
| `Record::from` | the key record's `asserted_at` |
| `Record::until` | the key record's `valid_until` |
| `Record::at_old` | the old key's statement over the rotation's payload: the same payload, so the same `asserted_at` [G6] |
| `KeyEndRow::revocation().1` | payload `revoked_after`; absent reads as revoke-all (negative infinity) |
| `RootBundle::iat`, `RootBundle::statements[].1` | seconds: the payload's `asserted_at` / 1000 rounded down, and each statement's CWT `iat` |
| `head::Entry::receipt`, a window's first-held instant | **L**: the instant this node first held the row (persist's `first_held_instant`). Not signed and not in any id. |

A first-held instant is the store's, per row and per node. In a vector it is per statement (`first_held_at`);
its absence means held from the start of the case.

## 6. Kinds

The crate's kinds are derived from the row type, the family, the dimension leaf, the arm (authored or counted)
and the shape of `refs`. One wire row can be read by several views; each view's kind is given.

### 6.1 Seat (`SeatKind`), window (`WinKind`), content (`content::Kind`), head (`head::Kind`)

| Wire row | `SeatKind` | `WinKind` | `content::Kind` | `head::Kind` |
|---|---|---|---|---|
| `group:roster`, first version (no `refs.head`, carries `nonce`; a cosigned `scores` row; every version row of a room also carries `mls = {gen: uint, suite: uint}`, the room's MLS group and suite, read as `mls::CommitRow::version_mls`). In a PRIVATE room it carries `refs`: `refs.also.voice`, exactly one, the proposing voice's head (at founding every voice is its first key, so that head is the proposer's own key record), and `refs.also.cites`, the key record of each founding room key; no `refs.head`. Its statements are read as a widening's are: the proposer's key at the named head, every further founding voice through step 8 and the key view. A public room's first version stays without `refs` (RULED; the table note follows from the Constitution after the tag) | `Offer`, `Conf::Own`, the founding row | | `Head` | `Seat` |
| `group:roster`, later version (a cosigned `scores` row naming its predecessor under `refs.head`, never `target`, never `prev`; TEXT; it too carries `mls = {gen, suite}`, the same member) | `Offer`, `Conf::Group`, scope `record` (a change of the record); with two or more heads, `merge()` | | `Head` | `Seat` |
| `membership:proposal:v1` (authored, names the roster head under `refs.head`) | `Proposal`: `to()` the one key it invites (`subject_key_ids`; none or several: it admits no one), `obj()` the group, `role()` the offered role, `head()` the roster head its emitter read, `expires()` its `expires_at` and `asserted()` its `asserted_at` (the same unit; both required, the end after the instant and at most 30 days later, in `SeatLaw::ticks_per_second` units: a proposal that is not so is `Invalid`); it seats no one: a widening reads it through the key's acceptance (0.6, G7) | | `Other` | `Other` |
| `membership:acceptance:v1` answering a proposal | `Accept`, `of()` `None`, `answers()` the proposal (`refs.answers`, its whole binding to it): the standing acceptance the widening names under `refs.also.cites`, which admits only through an admitted proposal (`seat::widening_enabled`, the seat rule's widening arm; 0.6, G7). A returning member's acceptance names the end of its own last stay (its resignation, or the removal) under `refs.also.cites`; `answers` stays the whole binding to the proposal, `cites` binds nothing, and a reply still names no head and no target. A returning member's acceptance without its end in its past is no consent to a new stay (RULED; a private room has no such case). An acceptance is spent by the widening that seats it | | `Other` | `Other` |
| `membership:acceptance:v1` answering a grant (`self:delegates_to`, `trust:confers`) | `Accept`, `of()` the grant (`refs.answers`) | | `Other` | `Other` |
| `membership:decline:v1` | `Decline`, `answers()` the proposal (`refs.answers`), for a proposal as for an election's opening (0.6: G8's withdrawal presentation is retired; a key that both accepted and declined one proposal is `membership_reply_conflict`) | | `Other` | `Other` |
| `membership:widening:v1` (counted) | `Offer`, `Conf::Group` | `Open` where its act's table row has a window **T** | `Head` | `Seat` or `Act` |
| `membership:removal:v1` (counted; one statement for a moderator's lone removal) | `Unseat`, `Conf::Group` | `Open` where its table row has a window **T** | `End`, and `Head` | `Seat` or `Act` |
| `membership:resignation:v1` (authored by the member; names no target) | `Withdraw` with `resigns()` true, `target()` `None`, `obj()` the group and `head()` the roster head it names: the crate derives the stays it ends (every `member` or `agent` seat of the signer over the group standing at that head) and concludes nothing where none stands (0.6, G9) | | `End` | `Other` |
| `membership:keeps:v1` (counted) | `Other`, `obj()` the room, `head()` the roster head it names, `to()` the member whose end it extends, `cites()` the rows it cites (`refs.also.cites`); whether it counts is `seat::keeps_counts` (answer it from the `other` callback of `seat_rule`) | | `Tips` | `Act` |
| `self:delegates_to`, `act=own` (one author, the delegate's second statement) | `Offer`, `Conf::Seat` (under a seat) or `Conf::Own` (over the signer's own key) | | `Other` | `Other` |
| `self:delegates_to`, `act=group` (counted): a duty conferral | `Offer`, `Conf::Group` | | `Head` | `Act` |
| `trust:{job}:{version}`, dimension `trust:confers:v1` (counted over a bundle) | the root lane (`RootGrant::is_grant`) | | | |
| the root seat: a `membership:acceptance:v1` answering the `trust:confers:v1` grant under `refs.answers`; no `group` or `group_kind`; names no head; authored by the owner of the key the grant names | Person grantee: presented as an Offer of the grant's duty over the grant's room token, the grant as its bundle (`Conf::Root`); in 0.5.0 it seats only where the person's genesis key signed (the crate compares the presented signer, the kid, to the grant's key: `seat.rs` `root_seat`). Owned-key grantee: waits on CC/0.5.1 | | | |
| `trust:{job}:{version}`, dimension `trust:accepts:v1` (authored) | `TrustRow::is_delegates_to`, `bears()` `trust:accepts:v1`; the root lane's acceptance edge where it carries `attached_head_digest` | | | |
| `ownership:{relation}:{target_kind}:{version}` (an owner-binding) | `Offer`, scope `owner`, `Conf::Own`, over `Obj::Key(sub)`, `author()` the payload's `author` (0.6.27: the owner every owner reading reports; the binding seats only where the party `to()` speaks for, read in the binding's own past, is the one `author()` names (the voice of `to()` is the author; a key that is its own author is asked the same), else it concludes nothing; a cosigner beside the node key's, the owner's and an affiliation count's voices is no voice of it), `to()` the kid of the owner's statement (the value also in `cosigners()`; `seat.rs` 3914, 5132); `standing::Kind::Binding`. One row with two statements over one payload, neither naming the other, one row id. The crate's signer (the object's key `Conf::Own` reads) is the statement whose `iss` equals the row's `sub`, the owned key under its own key; the statement whose `iss` equals the payload's `author` (any live key of the owner's roster) is the second consent, a cosigner. The row is presented only once both are held: without the owned key's statement it counts for nothing toward ownership, without the owner's it is no binding. A binding after a handover is cosigned the same way; in a private room the same, under room keys (TEXT, the Constitution's reading). A re-binding is not one row in 0.5.x: a node changes owner by a `withdraws` of the old binding by its owner, then a new first binding cosigned by the node's key [G28]. A node's genesis record carrying its binding (CC 2.7.5) has no row form here: waits on CC. **The binding names no row** (no `refs`): the owner's registration is never in its past, and it concludes on its two statements. **The owner must be a person** is the OWNER READING's gate (`Seats::owner`, `owner_binding`, `live_owner`, `live_binding(_at)`, `nodes_of`, consent and rule 5's owner at a head): the reading names the owner only where the owner key's own `user` registration is HELD in the set it reads (a registration arriving later makes the owner own; read at a head, the head's concluded past must hold it, else no owner: fail closed); for `owner_at_rows` and `one_owner` (the reading at a row's own past, T1) the person-registration gate is read from the concluded set a reader holds, beside each row's cut, while which owner (the binding, its withdrawal, every key end) is read in the row's own past: the gate moves a reading only from no owner to the one owner the binding names (Constitution, T1 clarification, 2026-12-04; CC 3.1.5 sentence owed), and that is `SeatRow::user_registration() = true` on one of two rows: the person's genesis `key:record` presented as the self-roster FOUNDING (Offer, `Conf::Own`, scope `self`, over its own row, `to` the key), or a later `registered` `key:record` of the owner typed `user`. Either is signed by the owner key itself | | | |
| `withdraws`, one statement by a party to the target (rules 1 to 4 of CC 2.4.1.1) | `Withdraw` | | `Other`; on a content row's target, a retraction (`Content`, `retracts()`): the author's under rule 1 (any key of the member), or under rule 2 any live key of the party a key in the target's `subject_key_ids` belongs to, no affiliation's (`content::answers_named`; rules 3 and 4 are not read) | `Other` |
| `withdraws`, counted (rule 0, or the holders' count) | `Unseat` of the target's seat (`to` the target's `sub`, scope and object the target's) [G10] | | `End` where it ends a member's seat | `Cut` |
| `recants` of a content row | | | `Content`, `retracts()` the target | |
| `supersedes` of a content row (an edit) | | | `Content`, `retracts()` `None` | |
| `act:ack:v1`, one voice | `Ack`, `of()` each act under `refs.also.ack` (one crate row per act named). An election's receipt names the seating under `refs.also.ack`, no head; its `of` is the seating; a key's receipts naming two seatings of one election make it no voice (names ruled 2026-11-29; in the registry with the rc23 text; a store keeps the close shut until then) | | `Other` | `Ack` |
| `act:ack:v1`, counted (a body's receipt, `sub` the body's group id) | `Ack`, `Conf::Group`, `obj()` the body | | `Other` | `Ack` |
| any row the reader signs over a room, naming `refs.head` | `Ack` with `room()` (the reader's acknowledgement) **D** [G11] | | `Ack` | `ReaderAck` |
| `ballot:moderator:v1` | `Ballot`, `of()` the opening (`refs.answers`) (names ruled 2026-11-29; in the registry with the rc23 text; a store keeps the close shut until then) | `Answer` where a ranked window reads it | `Other` | `Answer` |
| a ballot's withdrawal: a `withdraws` of the ballot (`refs.target`) | `Withdraw`, `target()` the ballot (names ruled 2026-11-29; in the registry with the rc23 text; a store keeps the close shut until then) | | `Other` | `Other` |
| `ballot:moderator_acceptance:v1` (the winner's seating, the winner's own row) | `Offer`, scope `moderate`, `Conf::Group`, policy `moderator_election` **D**; `of()` the opening (`refs.answers`); it cites under `refs.also.cites` each ballot, withdrawal and decline it counts (read through `names()`) (names ruled 2026-11-29; in the registry with the rc23 text; a store keeps the close shut until then) | | `Head` | `Act` |
| an election decline: `membership:decline:v1` by the key the count would seat, answering the opening | `Decline`, `of()` the opening under `refs.answers`; no head, no target (names ruled 2026-11-29; in the registry with the rc23 text; a store keeps the close shut until then) | | | |
| a report of an item (`content_class:reported`) and the row where its ballots landed | the report is read by its past (R9: a report after a release names the release it holds, under `refs.also.cites`); the landing: `ModerationRow::landing_of` the report it landed | | | |
| a withdrawal of a withhold (a `withdraws` of a `content_class:{class}` row) | `ModerationRow::flag_withdraws`; a keep only where it counts like the withhold (the end of its signer's seat not in its past, else a reader's own row) | | | |
| `ballot:moderation_action` that names no `refs.head`: a member's vote | `Other` | `Answer` (`says` `for` or `against`) | | `Answer` |
| `ballot:moderation_action`, `for`, that names a `refs.head`: a moderator's approve-to-keep (0.16.2; the row is ruled for the Constitution's next edition) | `Other`, `head()` the head it names; `ItemReport::keep_row`, and `Readings::keep` from `moderation::keep_counts` | none: never an `Answer`, also where it does not count as a keep, or a later report that names it could never be undefended | | `Other` |
| `objection:{state}` (`assent`, `raised`) | `Answer` (0.6.12): `signer()` the voting key, `answers()` the proposal (`refs.answers`, also in `names()`), `says()` the state leaf, `obj()` `Obj::Key` of `cohort_key_id` (cohort `self`, `cohort_scope` `self` for the self-roster door; CC 3.3.6.4) | `Answer`, `says` the state leaf | | `Answer` |
| `window:held:v1` | `Other` | `Receipt` | | `Other` |
| `window:landed:v1` | `Other` | `Landing` | | `Other` |
| `window:refused:v1` | `Other` | `Landing` stating refused [G14] | | `Other` |
| `quarantine:{state}` | `Quarantine` | | | |
| `slashing:{outcome}` | `Slashing` | | | |
| `takedown_notice:{basis}` | `TakedownNotice` | | | |
| `reconsideration:{grounds}` | `Reconsideration` | | | |
| a countersign: an eligible outside key's further statement over the act's own payload (same row id) | no row of its own: the act row is presented with all its voices as `cosigners()`, the outside voice included, and the crate reads the countersign from them [G15] | | | |
| the genesis key's FIRST `key:record` (a self roster's founding) | A person's self roster is founded by the genesis key's FIRST key:record (for an identity of type user; an agent's or node's first record is a `registered` Offer and founds nothing), presented as ONE crate row with both shapes (record() for the key lane; Offer, scope `self`, obj its own row id, Conf::Own, signer and `to` the genesis key for the seat lane); no `registered` Offer is presented for that key (its own revocation is read from the unseat alone, seat.rs:4884-4895); a renewal record of the genesis key is presented in the key lane only, or as a `registered` Offer over Obj::Key, never as a second founding (seat.rs:7602-7609). For a person (`identity_type` has `user`) this founding row is the one that carries `user_registration() = true`; it is the owner's person registration for an owner-binding. | | | |
| `key:record` | `Offer`, scope `registered`, over `Obj::Key(the key)`; `agent_registration()` where `identity_type` contains `agent`; `user_registration()` where it contains `user` (a later record of a person; the genesis record is the self-roster founding above) | | | |
| a voice's FIRST room key's own `key:record` (carries `room`, `iss` = `kid`, `identity_type` `user` or `agent`; an agent's voice is one key, G40) | the voice roster's founding: ONE crate row, `record()` and an `Offer` of scope `key` over its own row id, `Conf::Own`, signer and `to` the key; no `registered` Offer (section 6.4) | | | |
| a further room key's own `key:record` (`iss` the voice), held until its add concludes; a node's room key record | `Offer`, scope `registered`, over `Obj::Key(the key)`, once admitted; founds nothing (section 6.4, [G36], [G40]) | | | |
| `key:revocation` (no dimension) by the key itself | `Unseat` of its `registered` seat by the key itself (key-person `key_record_ended`) | | `KeyEnd` where it is one key of the member | |
| `key:revocation` (no dimension) by the key's OWNER (CC 2.4.1.1 "Who may revoke a key", ruled 2026-12-13; #114): `sub` the owned key, `refs.head` the owner-binding it ends, signed by any live key of the owner's person (read in the revocation's own past) | `revocation()` presented as for any revocation; no seat row. The crate tells the two apart by signer: a signer other than `sub` ends the one binding named in `refs.head` and nothing else (the owned key stays live, its statements stand, a `revoked_after` on it is ignored, the key MAY take a new first binding by its own signature); a signer that is neither the owner's person nor the key concludes nothing (`key_revocation_no_standing`). An adapter also implements `SeatRow::key_revocation` (the same `sub`) and `SeatRow::head` (`refs.head`) | | `key_end` reads it as no end of the key (it reads `signer == sub` only) | |
| `identity:occurrence` | `Offer` of scope `self` over the self roster's founding row, `Conf::Group` (policy `self_roster_add`), `to` the `occurrence_key_id` [G5]; over a voice's roster (its `refs.head` walks to a room key's founding record), scope `key` (section 6.4) | | | |
| `identity:occurrence_revocation` (counted for a user self) | `Unseat` of that seat, scope `self` (`key` over a voice's roster, section 6.4), `Conf::Group` (policy `self_roster_evict`) | `Open` (the eviction's window) **T** | `KeyEnd`, `removes()` the `occurrence_key_id` | |
| a content family (`room_content` true: `chat:*` message, reaction, ...) | `Other` | | `Content` | `Other` |
| anything else | `Other` | `None` | `Other` | `Other` |

### 6.2 Conferral (`conferral::Kind`) and standing (`standing::Kind`)

| Wire row | `conferral::Kind` | `standing::Kind` |
|---|---|---|
| a roster version (`group:roster`, the version that covers a change), a bundle, an owner-binding | `Head` | `Bundle` (a genesis bundle, by object id); `Binding` (an owner-binding) |
| a row signed in exercise of a standing, naming `refs.head` | `Act` | `Act` |
| a `withdraws` of the offer or the acceptance; a `membership:removal` of the holder; a `membership:resignation` | `End` | `GrantEnd`: the counted `withdraws` of a `trust:confers` grant (`refs.target` the grant, `refs.head` the bundle) |
| `act:ack:v1` | `Receipt` | `Receipt` |
| a counted `membership:removal` of another member (`sub` the member) | `Removal` | `Removal` [G16] |
| the grantee's own `membership:acceptance` again after its own withdrawal | `Accept` | |
| a `membership:acceptance` replying to a grant (its author the owner of the key the grant names) | | `Acceptance` |
| the body's end of the seat of the receipter an offer names (a removal of the `receipter` key) | `ReceipterEnd` **D** | |
| anything else | `Other` | `Other` |

A counted `membership:removal` is a `Removal` (of another member) or an `End` (of the standing's holder), never a
`Head` (RULED). The `Head` is a different wire row: the `group:roster` version that covers the removal. The removal
is a roster event that names the head it is counted over in `refs.head`; it is no version, and its `sub` is the
member. The edge: between a removal and the version that covers it, a voice of the removed member is judged by the
cut alone, and the stale-head rule does not move until the version is held.

Present one standing per call: its own room's rows, and only the Removals counted under that room's roster. The crate does not scope a Removal by room: it cuts by the key alone over the rows presented (conferral.rs, key_cut), so a Removal from another room in the same call would cut that key's rows here.

### 6.3 The root lane

| Wire | Crate |
|---|---|
| `ceg-genesis-bundle/2` object | `RootBundle` |
| `trust:confers:v1` (`delegates_to`, counted over the holders of the bundle `refs.head` names) | `RootGrant`, `is_grant()` true |
| `trust:accepts:v1` carrying `attached_head_digest` | `RootGrant`, `is_grant()` false, `attached_head()` |
| a later statement over a grant's payload, presented as its own row | `RootGrant`, `cosigns()` the grant's row id; `Row::id` the statement id |
| `accord:invoke:constitutional:{halt_id}` (one holder's statement) | `RootGrant`, `halts()` true |
| a counted `withdraws` of a grant | `standing::Kind::GrantEnd` |

### 6.4 Room keys at scope `key`

A private room seats **voices**; a voice is a small roster of **room keys**, kept as a self roster is kept, and not a
`group:roster` (CC 3.1.3.2, "A voice and its keys"). In the crate that roster is an object of kind
`CommunityKind::Voice`: a founding row of scope `key` (the law's `kinds` map `key` to `voice`, `tables.rs` 134;
`seat.rs` 781-783, 835), read by the self roster's door (`seat.rs` 1022-1033: an Offer of scope `key` is `admit`, an
Unseat `remove`) and by the person map alike (`is_self_kind`, `seat.rs` 5090-5094: `Persons::over`, `person_at`,
`person_keys`). The acts table names the families: `admit key voice self_roster_add identity:occurrence` and
`remove key voice self_roster_evict identity:occurrence_revocation` (the Constitution's
`governance_policy_acts.tsv` rows 77-78). Its object is its founding row, `Obj::Row(the founding row's id)`, never
`Obj::Key`: the same shape as the self roster's (section 4, [G5]); scope `key` is the voice roster's, scope `self` the
self roster's. The crate's cases: `tests/fixtures/key_person.json` `person_keys` (three at scope `key`, one at scope
`self`), `cases` and `counts`; the emitted wire form: `tests/vectors/voices.json` (VECTORS.md).

Sources: the Constitution at `v1.0-rc23-pre2` (`13e13bf`): CC 3.1.3.2 ("A private room seats voices", "A voice and
its keys", "An agent's voice and a node's room key", "A node's row in a private room", "The room's door on a row",
"The binding", "The wire of a private room"), CC 2.6.1.11 ("Room keys"), CC 3.3.6.4 (the self roster's door, the
head a self-roster row names, the genesis key's eviction), `manifests/signed_object_v2.cddl` (`cwt-claims` 1,
`key-record-members` `room`, `kem_xwing_pubkey`, `seat_commitment`, `seat-commitment-input`, `also-role`),
`manifests/family_payloads_v2.cddl` (`identity-occurrence`, `self-roster-refs`, `occurrence-revocation`,
`eviction-refs`, `eviction-proof`), `manifests/family_model.json` (authorship and count arms), and
`family_placement.tsv` (`identity:occurrence`, `key:record`: `targeted_room` allowed).

**What makes a key record a room key's.** A `key:record` that carries `room` (a group id, the one room the key is
made for). `room`, `kem_xwing_pubkey` (an X-Wing public key, 1216 bytes) and `seat_commitment` are present together
or not at all, refused `edition2_payload_invalid` otherwise (TEXT, CC 2.6.1.11). Nothing else on the wire marks it:
no key role, no `identity_type` value (a person's room key states `user`, an agent's `agent`, a node's `node`, as any
key's record does, CC 3.1.3.2), no family of its own. The record's end rule reads `room`: a node or agent record
states `valid_until` unless it carries `room` (`key-record-members`; `KeyEndRow::record().end`, section 7.5). The
commitment is SHA-256 over `["CEG-seat/2", room, room_key (the key's thumbprint), person (an identity reference),
nonce (32 bytes)]`, written `[-16, digest]`: the binding opens it; the crate reads neither it nor `kem_xwing_pubkey`
(no rule of standing reads a binding, CC 3.1.3.2 "The binding").

**Which record founds a voice.** "A voice is named by the identity reference of its first room key" and "a voice's
first key signs as itself" (CC 3.1.3.2, CC 2.6.1.11). So the founding row of a voice's roster is the FIRST room
key's own `key:record`: it carries `room`, its one statement has `iss` equal to its own `kid` (the identity reference
of that key), it has no `refs.target`, no earlier record of the same key is in its past, and its `identity_type`
contains `user` or `agent`. "For a voice of one key that head is the key's own record" (CC 2.6.1.11): the first
addition names it in `refs.head`, as the first bind of a self roster names the genesis key's own record (CC 3.3.6.4).
A room key record whose `iss` is NOT its own key (a further key's, below) founds nothing. By kind (G40, ruled): an
AGENT's room key founds a voice of ONE key, counted in the room, that can never add another ("an agent's voice seats
no further key by its own count", CC 3.1.3.2), so any add under it concludes nothing (in 0.5.2 a limit, L-RK2 below, fixed in 0.5.3); a NODE's
room key founds nothing ("neither a voice nor a member", owned by a member's room key through the in-room
owner-binding, never counted): its record is presented as a `registered` Offer over the key naming `node`.

**One wire row, one crate row, both lanes.** As for the self roster's founding record in 0.5.1
(`tests/founding_record.rs`), the first room key's record is presented as ONE crate row with two shapes: the key
lane's `KeyEndRow::record()` (key, `asserted_at`, no `valid_until`, its sigs) and the seat lane's founding `Offer`
(scope `key`, `obj()` its own row id, `Conf::Own`, signer and `to` the first room key). No `registered` Offer is
presented for that key; its own `key:revocation` is still presented as the `Unseat` of scope `registered` over
`Obj::Key` by the key itself (`seat.rs` 4925-4933, `revoked_itself`; `Persons::over` 5281-5290). It is read by pass 1
and pass 3 (section 8.1) and concludes only where both conclude it. The crate case is `key_person.json`'s row `V`
(`"scope":"key","conf":"self","obj":[-16,<its id>],"signer":"v1","to":["v1"]`).

| Founding record: wire | Crate accessor | Reading |
|---|---|---|
| row id of the `key:record` | `Row::id`, and `SeatRow::obj` = `Obj::Row(that id)` | TEXT (CC 2.6.1.11: the head is "the key's own record"); founding = `obj() == Obj::Row(id())` (`seat.rs` 2816) |
| family -70002 `key:record`, payload `room` present, `iss` = `kid` | `seat_kind` `Offer`; `scope` `"key"`; `conf` `Own` | TEXT for "first key signs as itself" (CC 2.6.1.11); scope `key` read from the code (`tables.rs` 134) |
| `kid` (label 4) | `Row::signer`; `SeatRow::to` = `[kid]`; `record().key` | [G1]; `sub` is the same key, its own reference |
| `asserted_at`, `valid_until` (absent for a user room key) | `record().from`, `record().until` | section 7.5 |
| the statement's `kid` | `record().sigs` | section 7.5 |
| `room`, `kem_xwing_pubkey`, `seat_commitment` | none | the door's and the binding's (CC 3.1.3.2, CC 2.6.1.11) |
| `refs` | `Row::names` (empty on a first record) | |

**A further room key: its record, and the occurrence that seats it.** "A further room key is seated by an
`identity:occurrence` placed in the room. That row names the voice in `identity_key_id` and the new key in
`occurrence_key_id`. It is counted over the voice's live keys under the policy row `self_roster_add`, and the new
key cosigns it" (CC 3.1.3.2). "The row that seats the key names [the key's record] under `refs.also.cites`" (CC
3.1.3.2; `self-roster-refs` `also`: "a seat's key record, under the role cites").

The further key's own `key:record` carries `room`, `kem_xwing_pubkey` and its own `seat_commitment` (to the same
person: a binding is made for each room key of a voice, CC 3.1.3.2), is signed by the new key (`kid`), and its `iss`
is the voice (CC 2.6.1.11: "on every row a voice's room key signs, `iss` is the voice"). It names NO voice head: the
door's missing-voice-head check does not apply to a `key:record` row [G36]. The ORDER (G36, ruled 2026-11-30, text
owed): the record is HELD and unpresented (self-signed, covering the instant); the occurrence that adds the key is
presented with the voice's counted statements and the new key's own statement by its role [G37], and WITHOUT the held
record among its `names()` (the occurrence cites it under `refs.also.cites`, but it is no row the add acts on, as an
eviction's proof records are not); the add concludes; only then is the record admitted, presented as a `registered`
Offer over `Obj::Key(the key)`, `Conf::Own`, and in the key lane as its `record()`, and the key is a key of the voice.
It founds nothing. The voices set's back-check reads both states: records held, and records admitted.

| `identity:occurrence` seating a room key: wire | Crate accessor (`SeatRow`) | Reading |
|---|---|---|
| family -70002 `identity:occurrence`, row type `scores`, authored (`author` the voice) | `seat_kind` `Offer`; `conf` `Group` | TEXT: authored by a live roster key's identity (`identity-occurrence` `author`; `family_model.json` authorship `*`); counted by its policy (CC 3.1.3.2) |
| `refs.head` (and `further_heads`) | `obj` = the voice's founding row, resolved by walking `refs.head` back to the founding record; `head` = `refs.head` then `refs.further_heads` | TEXT: "a row of the voice's own key roster names that head in `refs.head`, as a self-roster row does" (CC 2.6.1.11); the first addition names the first key's own record (CC 3.3.6.4) |
| (the roster the head walks to is a voice's: its founding record carries `room`) | `scope` `"key"`; `counted` `key` | read from the code (`seat.rs` 1029); a store tells `key` from `self` by the founding record, never by a member of the occurrence |
| payload `occurrence_key_id` (equal to `sub`, the new key's own reference) | `to` = `[occurrence_key_id]` | TEXT (`identity-occurrence`) |
| payload `identity_key_id` | none (the voice; it must be the founding record's key) | TEXT: "names the voice in `identity_key_id`" (CC 3.1.3.2) |
| the statements: each counting key's (`kid` a live key of the voice at the head, `iss` the voice) and the new key's own | `Row::signer` (the least statement id among the counting keys, [G2]), `cosigners` the others, the new key's `kid` among them | TEXT: "counted over the voice's live keys … and the new key cosigns it" (CC 3.1.3.2); the new key's statement is read by its role, possession [G37] |
| policy | `policy` `self_roster_add` **T** | TEXT (`governance_policy_acts.tsv` row 77) |
| `refs.also.cites`: the new key's held record; any other cited row | `Row::names`, LESS the held record of the key the row seats | TEXT (CC 3.1.3.2; `self-roster-refs`); the held record left out, RULED [G36] |
| `refs.also.voice` | none: the roster row carries none | RULED [G35]: "a row of the voice's own key roster names that head in `refs.head`, as a self-roster row does"; `also.voice` is for every OTHER row of the room |
| `device_class` | none | RULED [G38]: the device's own class from the closed set, `agent` for an agent's key |
| `cohort_scope` `community`, `community_id` the room | none (`AudienceRow::scope`, `room` where audience reads it) | RULED [G38]: the room's scope and group id ("placed in the room", CC 3.1.3.2), never `self` |
| `asserted_at` | `Dated::asserted_at`; `KeyEndRow::instant` | section 5 |

**Eviction and revocation.** "Its seat in the voice is ended by the voice's own count or by the key's own
withdrawal. Its liveness as a key ends only by its own revocation" (CC 3.1.3.2).

| Wire | Crate | Reading |
|---|---|---|
| `identity:occurrence_revocation`, counted (no `author`), `refs.head` the roster head the signers stood on, `refs.also.cites` the proof (each voice's key record and, where that key is bound by an occurrence, the occurrence) | `Unseat`, scope `"key"`, `obj` the voice's founding row, `conf` `Group`, `to` = `[occurrence_key_id]`, `head` = `refs.head`, policy `self_roster_evict` **T**; the proof rows stay in `names()` or are dropped (the key records of the voices are no row the eviction acts on; the persons set drops them); `KeyEndRow::roster_end` of the evicted key | TEXT: counted for a user self (`family_model.json` arm `identity=user`), `eviction-refs`, `eviction-proof` (a closed map: `cites` only, so no `also.voice` [G35]); `governance_policy_acts.tsv` row 78 |
| the same, evicting the voice's FIRST key: `identity_key_id` = `occurrence_key_id` = the voice | as above, `to` = `[the first key]`; the first key is then no voice of it and `person_keys(voice)` drops it (`seat.rs` 5306-5311, 0.5.1) | TEXT by analogy: the genesis key's eviction is a revocation of the pair (fedID, fedID) signed by another live roster key (CC 3.3.6.4), and a voice is kept as a self is (CC 3.1.3.2) [G39] |
| `key:revocation` by the room key itself | `Unseat` of scope `registered` over `Obj::Key(the key)` by the key (`revoked_itself`); in the key lane `revocation()` | section 6.1; it ends the key's liveness, so it is no voice of anything |
| the key's own end of its seat in the voice: a `withdraws` of its OWN `key:record` (`refs.target` that record; the target's family `key:record`, no dimension, the target's `sub`), or of the `identity:occurrence` that seats it, signed by that key alone | for a voice's FIRST key, a `Withdraw` whose `target()` is the founding row (the record itself): the end of that key's seat (the model: `person_keys` drops it). For a FURTHER key the record is a `registered` Offer over `Obj::Key`, and a `Withdraw` of it, or of the occurrence, ends the key's seat in the voice (L-RK4, read since the release of lane-leaves; before it only the occurrence's withdrawal did, in the seat and not in the host's list of ends). A first key that is the voice's only key leaves the voice with no live key; the room removes the empty voice by its own count (an ordinary counted removal) | RULED 2026-11-30, text owed [G41] |

**`iss` and `refs.also.voice` on the room's other rows.** On every row a voice's room key signs in the room, `iss` is
the voice and `kid` the room key; a content row's `author` is the voice (CC 3.1.3.2, CC 2.6.1.11; `cwt-claims` 1).
`Row::signer` stays the `kid` [G1]; the person map gives the voice (`Persons::voice`), so a count counts voices. Every
such row names, under `refs.also.voice`, exactly one row: the head of its signer's voice roster (for a voice of one
key, the key's own record; else the roster's newest row the signer stood on), refused
`room_row_voice_head_malformed` when missing or named twice (CC 3.1.3.2, "The room's door on a row"). The crate has no
accessor for it: it is one of `Row::names` (section 3), and that is what puts the voice's roster in the row's past,
where `Persons::over` and `person_at` read it. "A row concludes only if the room key that signed it is a live key of
the voice at that head" is the door's check (`roomkey.py`'s device check); the crate's own reading is that the
person map over the row's past gives the voice for the `kid`. A node's row in the room has `iss` = `kid` = the node's
own room key, names its in-room owner-binding under `refs.also.under` and the owning voice's roster head under
`refs.also.voice` (CC 3.1.3.2); it is never a voice and in no count. A private room's founding `group:roster`
version carries `refs.also.voice` (the proposer's head) and `refs.also.cites` (each founding room key's record),
section 6.1.

**A voice's resignation from the room.** `membership:resignation:v1`, authored: `author`, `member` and `sub` the voice,
signed by one of its room keys (`iss` the voice, `kid` the room key), placed in the room (`group_kind`, `group`,
`cohort_scope` `community`, `community_id`), `asserted_at`; `refs.head` the roster head the leaver read (every
resignation names it, CC 2.4.1.1) and `refs.also.voice` the leaver's voice head (CC 2.6.1.11: a private-room row
names its signer's voice head, the voice roster's own rows and a `key:record` excepted); no `refs.target`. No payload
rule states a resignation's members (`membership-change` covers widening and removal only): the members are this
map's, as for a resignation in a public room. Presented by G9's bridge, with the MEMBER read from the payload (the
voice) and the signer the `kid`: a `Withdraw` of the voice's own acceptance of the stay at the head named, for a
founding voice the room's founding record. The members are confirmed by the Constitution (2026-11-30).

**Limit L-RK5 (a limit of private rooms in 0.5.2, fixed in 0.5.3): a voice resigns only under its first room key; a
voice whose first key was evicted cannot resign, and the room removes it by its count.** The crate reads the
withdrawal only where the withdrawing key is one the target seats (`stay_end`, `seat.rs` 3060: `t.to().contains(k)`
with `k` the signer, the `kid`), and the roster seats a voice by its name, its first room key. So a resignation
signed under the first key ends the voice's stay (the voices set, case 81), and one signed under a FURTHER room key
concludes nothing (the model agrees: the same world with `v2` signing leaves the members `v1, w1`). The rule it
reaches in 0.5.3: a resignation signed by any live room key of the voice ends the voice's seat.

**A key grant to a room key.** `key_grant:epoch:v1`, authored by the sealer (`author` the voice; the statement under
the minting room key, `iss` the voice), `sub` the recipient room key's own reference; payload `axis` `epoch`,
`community` the room, `minter` the minting room key's own reference (the device's, not the voice's), `epoch`,
`wrap_algorithm` `xwing_hpke_aes256_gcm_hkdf_sha256` (a wrap to a room key carries no other), `wrapped_dek` the
X-Wing HPKE wrap to the recipient's record's `kem_xwing_pubkey` (CC 2.6.1.11 "A wrap to a room key";
`family_payloads_v2.cddl` `key-grant`); `refs.head` the room's roster head the minter held, and `refs.also.voice` the
minter's voice head, and no other ref (in an identity room, `refs.head` alone). TEXT: "Each write and each mint names
the head of the membership rows the writer held" (CC 2.7.8; the family model's `names_head` cell for `key_grant`,
`standing`). No crate view reads a key grant: it is `Other` to the seat lane (the voices set, case 82, shape only).
The same sentence covers every WRITE: a content row (`chat:*`, `file:*`) names the roster head in `refs.head`, beside
`prev`, a reply's `answers` and, in a private room, `refs.also.voice`. No emitted set holds a content row yet.

**Which rows to present for `person_keys`, `person_at` and `Persons` over a voice** (as section 8.2's persons row):
pass 3's set, holding each voice's founding record, every concluded `identity:occurrence` and
`identity:occurrence_revocation` over it, the further keys' own records once their adds concluded [G36], the keys'
own revocations and own withdrawals, and, for `person_at`, the row asked at, whose `refs.also.voice` names the roster
head.

**Limits of private rooms in 0.5.2, fixed in 0.5.3.** Three of the 2026-11-30 rulings are not yet read by the crate.
The Constitution sends each to 0.5.3, with its reason; none is a rule a store writes or enforces: a store presents
the rows as this section maps them and the crate's answer stands. Read from the crate at `kernel-v0.5.1` (unchanged
for these in 0.5.2) and checked against the Python model (`check_key_person.py`'s builders, short runs):

| Limit | The ruling | What the crate does | The Constitution's reason | The fix in 0.5.3 |
|---|---|---|---|---|
| L-RK1 (G42) | a room key whose seat in its voice ended is never seated again in that voice; scope `key` under a voice roster is final, a person's self roster (scope `self`) is not | `seat_law_text`'s `final_scopes` are `registered`, `member`, `agent`, `key` (`tables.rs`). An add of scope `key` is no roster seat (`seat_class` gives none for `key`), so `revoked_before` takes its no-roster-seat path, which refuses a FINAL scope after an end in the add's past: the re-add of an evicted, resigned, counted-out or own-withdrawn key concludes nothing (`membership_room_key_ended`), and `person_keys` does not list the key again; a row beside the end still concludes. The end by the key's own withdrawal is read by `voice_own_ends` (L-RK4) | READ as the text has it: a re-add of an ended room key concludes nothing. A stored re-add that follows a further key's own withdrawal read as concluding before L-RK4 and now reads as concluding nothing | `"key"` in `final_scopes` (`tables.rs` 127). It binds scope `key` only: that path compares the scope WORD, and a self roster's is `self` (the model with `key` final: the voice re-add concludes nothing, the self-roster re-add still concludes). A key ended by its own withdrawal is final too (`voice_own_ends`, L-RK4) |
| L-RK2 (G40) | an agent's room key founds a voice of ONE key; any add under it concludes nothing | a founding row of scope `key` is a voice whatever its key (`kind_of`, `seat.rs` 817-846; `is_self_kind` 5090-5094), and the seat rule's admit over a `Voice` (`seat.rs` 1022-1033) reads no agent: an add under an agent's voice concludes and seats the key (the model: `aa2` under `a1`'s voice, `a1` registered `agent`, concludes; `person_keys(a1)` is `a1, a2`). A voice's founding row carries no agent mark the crate reads (`agent_registration()` is read only on a `registered` Offer: `registered_agents`, `seat.rs` 5065-5081) | an add under an agent's one-key voice concludes; whoever holds that key already is the voice, so a second key gains persistence, not reach | read `agent_registration()` on a voice's founding row (presented from the record's `identity_type`), refuse an `Admit` over a `CommunityKind::Voice` whose founding row says so, and let `registered_agents` take such a founding |
| L-RK4 (G41) | a room key's own `withdraws` of its own `key:record`, or of the `identity:occurrence` that seats it, ends its seat in its voice | READ (lane-leaves, `KEY_IN_ROOM.md` section 12): a room key's `Withdraw` of the `registered` Offer over `Obj::Key` that it signed over itself (`own_record`, `own_record_seat`), with its seat in the voice in the withdrawal's past, ends that seat as the withdrawal of the occurrence that seats it does (`withdrawal_ends`, `off_ended`); a first key's withdrawal of the founding row is the same end. The end reaches a row that has the withdrawal in its past and no row beside it (by ancestry). It ends the seat and nothing else: "Its liveness as a key ends only by its own revocation" (CC 3.1.3.2). A key of a person's list that withdraws its own record keeps its seat (CC 3.3.6.4) | none for the seat. The host's list of ends a room's group owes names the key (`key_evicted_at` reads `key_list_ends_of`: the landed evictions and the own withdrawals), and a seating of the key after the withdrawal concludes nothing (`revoked_before`, `voice_own_ends`: "This holds of every end of the seat", CC 3.1.3.2). What the text leaves open: which row the key withdraws (asked in `KEY_IN_ROOM.md` 12d); the model and the crate read both | `KEY_IN_ROOM.md` 11 |

**A node's room key (L-RK3, G40): presentation, no limit.** A node's room key record is presented as a
`registered` Offer over `Obj::Key` naming `node`, never as a founding. The crate founds only an `Offer` whose `obj()`
is its own row id (`seat.rs` 2816) and does not read `identity_type` for it, so presented so it founds nothing, and a
key of no roster counts as itself (`Persons::voice`).

### 6.5 MLS rows (`mls`, 0.6.19)

| Wire row | Members the crate reads | View |
|---|---|---|
| `mls:commit:v1` (authored) | `refs.head` (the roster head version it realises), `refs.prev`, `refs.further_prev`, `refs.also.cites` (each KeyPackage it spends); payload `mls = {gen: uint, suite: uint}` always, and for a call group's Commit `call` (`bstr .size 32`, the call id the host minted). Its `evidence_refs` holds exactly the tree-blob digest: at most one entry, and only under suite 61517 (admission refuses anything else), so non-empty names the tree (`CommitRow::commit_names_tree`). `call` is NOT a ref: it is in no `Row::names` and nothing waits on it; absent is the room's chat group. The 32-byte `group` member is removed: the group is derived from `["CEG-mls-group/3", room, gen]`, a call group from `["CEG-mls-call-group/3", room, call, gen]`. | `mls::CommitRow`: `commit_mls`, `commit_call`, `commit_names_tree`, `commit_prev`, `commit_further_prev`, `commit_cites`, `commit_leaves` |
| KeyPackage | payload `suite` (77 or 61517), required (M9): a Commit stands only where every KeyPackage it cites states a `suite` equal to the Commit's `mls.suite` | `CommitRow::key_package_suite` |
| KeyPackage `last_resort` | payload `last_resort`, literal true, optional (M12, 0.6.21): the KeyPackage is never spent; several standing Commits may cite it. Absent or any other value: consume-once | `CommitRow::key_package_last_resort` (default false) |
| the `withdraws` of an `mls:leaf_vouch` | placed at the room's scope, one per room (M11'', 0.6.21); a Commit names it under `refs.also.cites`, so it is in the Commit's causal past. It ends the vouch only for the Commits that have it in their past (a Commit that names, in `prev`, a Commit with it in its past has it in its own); no `trusted_through`. A later vouch of the same device that replaces the vouch ends it the same way | `LeafVouchRow::vouch_withdraws`; read by `mls::members_for_commit` |
| `mls:welcome` | the Commit it cites, the joiner's key, and the row's signer | `mls::WelcomeRow`: `is_welcome`, `welcome_commit`, `welcome_joiner` |

`suite` is 77 or 61517 (0xF04D) and nothing else.

## 7. Each view, field by field

### 7.1 `Row` and `Dated` (lib.rs)

| Accessor | Wire source | Id |
|---|---|---|
| `Row::id` | computed | row id (statement id for a statement-level root-lane row) |
| `Row::names` | every `row-ref` in payload `refs`, flattened (section 3), plus `attached_head_digest` | row ids and object ids |
| `Row::signer` | `kid`, as an identity reference [G1] | |
| `Dated::asserted_at` | payload `asserted_at` (ms) | |
| `Dated::valid_until` | payload `valid_until`, or `expires_at` where the family states that | |

### 7.2 `seat::SeatRow`

| Accessor | Wire source | Notes |
|---|---|---|
| `seat_kind` | section 6.1 | **D** |
| `word` | none | the crate's own constructor for a scope word |
| `author` (0.6.27, **required**) | an owner-binding: payload `author`, the `iss` of the one who authors the row (CC 2.6.1.3: "An authored family's payload carries `author`, the `iss` of the one who authors the row"). `None` on any other row, and on a binding whose payload states none | identity reference. The OWNER every owner reading reports (`Seats::owner`, `owner_binding`, `live_owner`, `live_binding(_at)`, `owner_at_rows`, `one_owner`, `nodes_of`) is the author. A binding seats only where the voice of `to()`, the `kid` of its owner statement, read in the binding's OWN past, is the author: a key that is its own author is asked the same, so a later key of a person seated in that past, authoring as itself, seats nothing (CC 2.6.1.7: "A statement's key MUST be a key of its `iss`"); any other binding concludes nothing, and so does one with no author. The binding's voices are the node key (its signer), the owner (the author, a key of its person), and where an affiliation cosigns, that count's voices as the crate reads them; any other presented `cosigners()` is NO voice of it, and a withdrawal it signs ends nothing (`seat_rule`'s withdrawal arm and the seat lane's end). REQUIRED (no default): with a default `None` no binding would seat, with one that read the statement's key a binding would seat whatever key signed it |
| `to` | widening, removal: payload `member` (equal to `sub`). `group:roster` first version: `members[].key`. `delegates_to` (`self:delegates_to`, `trust:confers`): `sub`. Owner-binding: the `kid` of the OWNER's statement (the same value as in `cosigners()`), not `sub`; the owner an owner reading reports is the row's `author` (`SeatRow::author`), which this key must be or be a key of the person of (0.6.27). Election seating: the signer. `key:record`: the key. `identity:occurrence`: `occurrence_key_id`. A counted `withdraws` read as `Unseat`: the target's `to` | identity references |
| `scope` | widening, removal: `"member"`, or `"agent"` where the member's key record's `identity_type` contains `agent` [G17]. `group:roster` first version: `"member"`, or `"founder"` for an infrastructure community (`cohort_subkind` `infrastructure`). Later `group:roster` version: `"record"`. `self:delegates_to`: a token of payload `scope[]` other than `sub_delegation`; a set of several duty tokens is one crate row per token, and those rows share ONE fate: the same row id, so one withdrawal or unseat ends all of them, and they stand together as one seat in a duty count [G18]. Owner-binding: `"owner"`. `key:record`: `"registered"`. Acceptance: the payload `role`, else `"member"`. Withdraw: a lay-down is a `withdraws` targeting the seating conferral (the founding record for a founder's duty), carrying the duty it ends as its scope; absent, the whole stay (RULED [N2]; the payload member's name follows in the text) | |
| `obj` | widening, removal, acceptance, keeps: payload `group`. `self:delegates_to` over a room: payload `community_id` (or `family_id`). Founding version: its own row id. Owner-binding, `key:record`: `Obj::Key(sub)` | a group id resolves to the founding version's row id [G4] |
| `conf` | **D**: `Own` for a founding version and for a row over the signer's own key; `Seat` for an authored `delegates_to` under a seat (`refs.also.under` present, or the signer's own live seat); `Group` for every counted arm | |
| `under` | `refs.also.under`, its one element | row id |
| `cosigners` | the `kid` of every further verified statement over the payload (section 1); on an authored row, the second-consent roles | identity references |
| `subjects` | payload `subject_key_ids` | identity references (or `canonical:{hashalg}:{hex}` text) |
| `sub` | `"sub_delegation"` is a token of the `delegates_to` payload `scope[]` (CC 4.4.3.19) | |
| `head` | `refs.head` then `refs.further_heads`. On a body's counted receipt (`act:ack`, which names no head): **D**, each named act's own head (TEXT [N10]) | row ids |
| `consensus_protocol` | `group:roster` payload `consensus_protocol` | |
| `cohort_subkind` | `group:roster` payload `cohort_subkind` | |
| `group_kind` | `group:roster` payload `group_kind` | |
| `official` | the record's `designated_officials` key where it has exactly one entry; with several, none in 0.5.0 (ruled: every listed key that is not an officer is eligible; the accessor returning a set is a 0.5.x item). A payload member of the community record beside `consensus_protocol` (RULED [G19]) | a key |
| `overseen_by` | the record's payload member `overseen_by`, one group id, beside `consensus_protocol` (TEXT for the name, RULED for the place [G19]) | group id, resolved to its founding row [G4] |
| `family_param` | the `dimension` segment at the family's `{name}` position | text |
| `outcome` | `reconsideration:{grounds}` payload `outcome` (CC 4.5.5 prose; no CDDL rule); on `slashing:{outcome}`, the `{outcome}` segment | |
| `agent_registration` | `key:record` payload `identity_type` (a set) contains `agent`; on a voice's founding row (scope `key`), the room key's own record's `identity_type` contains `agent` (an agent's voice, which seats no further key: 0.5.2, ruled 2026-11-30) | |
| `target_kind` (0.15.1) | `SeatRow::target_kind() -> Option<MachineKind>`: on an owner-binding (`ownership:{relation}:{target_kind}:{version}`), the `{target_kind}` dimension of the family name, as `Some(MachineKind::Node)` for `node` and `Some(MachineKind::Agent)` for `agent`; `None` for any other word (`person`, a guardian's binding), for a binding that states none, and for any row that is no owner-binding. Only a binding the bound key itself signs types it (the row's `signer` equals the object key); one a stranger signs types nobody. It types the key live or ended (a withdrawal of the binding does not un-type it). Default `None`, which types nobody (CC 8.3.4). |
| `target_key` | `quarantine:{state}`, `slashing:{outcome}`: `sub` | identity reference |
| `protocol_entrenched` | `group:roster` `consensus_protocol_entrenched`; absent reads false on the wire, `None` here only where the version omits it | |
| `admission_quorum_basis` | `group:roster` `cohort_subkind_payload.infrastructure_constraint.admission_quorum_basis` | |
| `dissolves` | `group:roster` carries `dissolved_at` | |
| `bundle` | **D**: the widening carries `refs.also.stands_on` naming the counted grant (RULED [N3]); the bundle is the grant's `refs.head` | the grant's row id, then the bundle's object id |
| `role` | widening `role`; on a founders' amendment, `founder`: a counted `group:roster` version, scope `record`, role `founder`, `to()` every key it names with that role (`seat.rs` 2786-2795) | |
| `regime` | **D**: the protocol in force and the act's policy, as one value the store composes | |
| `lifts` | payload `lifts` (present only as `true`) | |
| `policy` | **T**: the act's policy row (`governance_policy_acts.tsv`, `act_of`, `policy_for`); `moderator_election` for a `ballot:moderator_acceptance` seating; `election_open` for an election's opening | |
| `counted` | **T** | |
| `over` | **T** | |
| `need` | **T** for a count; on a record declaring `weighted:{rubric}`, the record's payload member `need` beside `consensus_protocol` (RULED [G20]) | a whole number |
| `of` | `Accept` replying to a grant: `refs.answers`. `Ack`: one element of `refs.also.ack`. `Ballot`, an election's `Decline`, the seating: the election's opening row (`ElectionOpen`), under `refs.answers` (names ruled 2026-11-29; in the registry with the rc23 text; a store keeps the close shut until then). Any other `Decline`: the offer it answers, `refs.answers` (TEXT [N1]). `Quarantine` release: none here; it names its withhold by `target()` (below). `TakedownNotice`: the establishing attestation whose content `content_sha256` binds, the copy at the scope the notice's duty is over (TEXT [G22]). `Reconsideration`: none here; it names its notice by `cites()` (below), its ruling in `outcome`. (A countersign has no `of()`: it is a voice on the act's own row [G15].) | row ids |
| `target` | `withdraws` `refs.target`; a quarantine release (the same holder's `supersedes` of its own withhold): the withhold, `refs.target`; only that holder releases (TEXT [G21], Part 8's quarantine fold) | row id |
| `cites` (persist-gaps) | `refs.also.cites`: a reconsideration's takedown notice (its ruling in `outcome`, RULED [G23]), a lift's act it lifts (TEXT [G24]), an election's opening the seat end it is of (names ruled 2026-11-29); each EXACTLY ONE cite. A quarantine release is no citation (G21) | row ids |
| `content` | a cosignature's content (default the row's own id). A lift names the act it lifts by `cites()` (below), not here | row id |
| `duties` | `group:roster` `policy.duties` | |
| `duty_holders` | `group:roster` `duty_holders` (first version only) | map duty to a set of identity references |
| `duty_holders_carried` | whether the payload carries the `duty_holders` member at all, even empty (CC 4.5.4 "What the five lines give"): a founding record that carries it is judged whole, and a later version of a community's record that carries it is refused (`duty_holders_after_founding`). Required, no default: `true` where the member is in the payload, `false` where it is not for a row without the member | bool |
| `weights` | a `weighted:{rubric}` record's payload member `weights` (key to a whole number) beside `consensus_protocol` (RULED [G20]) | |
| `options` | **D**: an election's options are the members of the roster it names (RULED [N4]); a poll's options have no family yet | identity references |
| `ranking` | `ballot:moderator` `ranks`, up to three identity references in order (a sequence) | the family model's body cell for `ranks` is `type: unstated` |
| `signing_key` | `kid`, as an identity reference | |
| `room` | `Ack` read from a reader's row: the group of the head it names **D** | |
| `licence_classes` | the community record's payload member `licence_classes`, each with `legal_weight`, beside `consensus_protocol` (TEXT for the name, RULED for the place [G19]) | |
| `declared_cohort` | the community record's payload member `declared_cohort` beside `consensus_protocol` (TEXT for the name, RULED for the place [G19]) | |
| `private_room` | founding `group:roster` `membership` is `private` | |
| `merge` (roster-merge) | `true` exactly for a `group:roster` version naming two or more heads (`refs.head` and `refs.further_heads`), scope `member`; a one-head later version is `merge()` false (`seat.rs` 6506-6627) | |
| `merge_members` (roster-merge) | that version's member roster (`members[].key`), which must equal the fold of the tips | |
| `merge_duties` (roster-merge) | none: a merge carries no duty seats; they are the fold of the conferral, withdrawal, resignation and election rows over the folded roster (RULED [N5]). The accessor is removed (merge-duties-n5) | |

A person's self roster is founded by the genesis key's FIRST key:record (for an identity of type user; an agent's or node's first record is a `registered` Offer and founds nothing), presented as ONE crate row with both shapes (record() for the key lane; Offer, scope `self`, obj its own row id, Conf::Own, signer and `to` the genesis key for the seat lane); no `registered` Offer is presented for that key (its own revocation is read from the unseat alone, seat.rs:4884-4895); a renewal record of the genesis key is presented in the key lane only, or as a `registered` Offer over Obj::Key, never as a second founding (seat.rs:7602-7609).

### 7.3 `window::WindowRow`

| Accessor | Wire source | Notes |
|---|---|---|
| `win_kind` | section 6.1 | **D** |
| `window` | **T**: the window name of the opener's act's table row | |
| `target_key` | the opener's `sub`, where it is a key | identity reference |
| `says` | an answer: the `objection:{state}` leaf (`assent`, `raised`) or the ballot's word (`for`, `against`). A landing's outcome: **D** from the leaf: `window:landed` states the change lands, `window:refused` every other outcome the table gives at the window; a tally's direction is recomputed from the rows the landing cites (RULED [N6]) | |
| `receipt` | a landing's `refs.prev` (its signer's `window:held` row) | row id |
| `at` | payload `asserted_at` | ms |

A window row's opener is `refs.target` on `window:held` and `window:landed`; a landing's counted rows are
`refs.also.cites`. Both are in `names()`.

### 7.4 `trust_rows::TrustRow` (charter)

| Accessor | Wire source | Notes |
|---|---|---|
| `is_delegates_to` | row type `delegates_to` | |
| `bears` | payload `dimension` (`trust:accepts:v1` for an acceptance edge) | |
| `accepts_dst` | `trust:accepts` `sub`: an identity reference (`Obj::Key`) or a group id (`Obj::Row` of its founding version) | |
| `on_behalf` | payload `on_behalf_of` (a group id) | |
| `trust_classes` | payload `trust_classes` (a set; absent is `None`) | |
| `trust_depth` | payload `trust_depth` (0 to 5; absent is `None`) | |
| `licence_authority` | the `{authority_id}` segment of `licensure:{authority_id}` (a bare thumbprint, or a group id) | |
| `licence_class` | payload `class` (CC 2.4.1.1, "The row carries `class`") | |

### 7.5 `key_end::KeyEndRow`, `key_end::Record`, `key_end::KeyView` (key-end-retained)

Every row this view reads has `Row::signer` the signing key (`kid`), as every view does [G1]: a key ends, not a
person [G25].

| Accessor | Wire source | Notes |
|---|---|---|
| (the three shapes of a `key:record` row) | read by its RESOLVED `refs.target`: no target, a first record; the target's key equals this record's key, a renewal (`succ_of` none); the target's key differs, a rotation (`succ_of` that key, `at_old`, the old key's signature among `sigs`). A record whose target is not held is not presented | |
| `record().key` | `key:record` `sub` (the key's identity reference; the `key` member is the composite key whose thumbprint it is) | |
| `record().from` | `asserted_at` | ms |
| `record().until` | `valid_until` | ms |
| `record().succ_of` | a rotation: the key of the record under `refs.target` (the predecessor key, `second_signers` `predecessor_key`) | |
| `record().at_old` | the old key's statement over the rotation's payload [G6] | ms |
| `record().sigs` | the `kid` of every verified statement over the record's payload | |
| `record().end` | **D** from `identity_type` (a set): contains `user` or `accord_holder`: must not state an end; contains `node` or `agent`: must, unless the record carries `room`; otherwise: may | |
| `statement()` | `(asserted_at, the record that covers it)`; the cover is **D**: the key record of the statement's `kid` whose `asserted_at`..`valid_until` covers its `asserted_at`. No row names its cover [G26] | |
| `revocation()` | `key:revocation` (a family with no dimension): (`sub`, `revoked_after`), whoever signed it: the key's own ends its liveness (`signer == sub`); its owner's ends the binding named in `refs.head` only (CC 2.4.1.1, #114; `SeatRow::key_revocation` presents the same `sub` to the owner reading) | |
| `instant()` | payload `asserted_at` of any row, seat rows included | |
| `roster_end()` (key-end-retained) | a concluded eviction of the key by the person's self roster, under that roster's own count rule (`identity:occurrence_revocation`); never a row the successor signs. It ends the key AS A KEY OF THAT PERSON: no voice or standing of the person, and persons(`kid`) no longer gives that person, so a statement with `iss` that person and `kid` the evicted key is a door refusal. It does not end the key's liveness (only its own revocation does). `effective_at` and `revoked_at` are documentary, read by no rule (RULED [G33]) | |
| `cosigned_by()` (key-end-retained) | the `kid` of every further verified statement over the row's payload (as `SeatRow::cosigners`) | |
| `KeyView::counts` | **D** | |

### 7.6 `content::ContentRow` (audience adds `parents`, `room`, `removes`, `concludes`)

| Accessor | Wire source | Notes |
|---|---|---|
| `id`, `signer` | row id, `kid` [G1] | |
| `kind` | section 6.1 | **D** |
| `head` | `refs.head` | row id |
| `prev` | `refs.prev` then `refs.further_prev` | row ids of the author's own content rows in the same room |
| `tips` | `refs.trusted_through` (at most 64) | row ids |
| `retracts` | the `refs.target` of a `withdraws` or `recants` of a content row | row id |
| `extends` | on a `membership:keeps` row, the one row under `refs.also.cites` that is a removal or a resignation of the row's own `member`, compared by person; other citations (the places of the voices' room keys, other members' resignations) are read as on any counted row and are never the end; none, or two ends of that member: give `None`, the row adds nothing | row id |
| `seat` | **D**: what the roster version is to the member (`SeatAt`), from the version's `members` or the change's `member` | |
| `parents` | a roster version's `refs.head` and `refs.further_heads` | row ids |
| `room` | payload `community_id` or `family_id`; a roster change (a widening or removal) carries `group`: the room is that group resolved to the founding row's id, the id the seat lane presents as `Obj::Row` [G4] | founding row id |
| `removes` | `identity:occurrence_revocation`: `occurrence_key_id` (equal to `sub`). `key:revocation`: the revoked key (its `sub`, equal to the signer). The content lane reads a key's own revocation only where `removes()` equals the signer (`content.rs` 503: kind `KeyEnd`, a member's signer, and `removes() == Some(signer)` or `concludes()`); with `removes` absent the revocation is not read | |
| `concludes` | **D**: whether the eviction met the self roster's count | |
| `subjects` | payload `subject_key_ids`, on a content row (empty where absent) | identity references; the party is each key's person (or agent). A `canonical:{hashalg}:{hex}` element is never a retraction's signer and matches none (rule 3 is not read) |

Content notes:
- Present a content or audience row only once its room resolves to exactly one founding row (`seat::group_of`); an
  unresolved or rival room is no room and its rows wait (`content.rs` 164, 569-574; `audience.rs` 441).
- To `content::answers` for member m, another member's removal is a `Head` (`parents`, `SeatAt` for m) and another
  member's resignation is `Other`. A row is presented once: a reader's own `Content` row is `Content` alone, and is not
  read as its acknowledgement in 0.5.0 (`content.rs` 271, 332, 539-541).
- A takedown in force is the store's deletion duty over the bytes the hash binds at its scope; audience and content do
  not read it.

### 7.7 `audience::AudienceRow` (audience)

| Accessor | Wire source | Notes |
|---|---|---|
| `id`, `signer`, `names` | row id, `kid` [G1], `refs` | |
| `family` | label -70002, the family id, respelled as its registry pattern, for every row (TEXT [G27]) | |
| `scope` | `cohort_scope` where present; else `addressed` where a signed `for_key_id` names a recipient (TEXT [G3]); else the family's placement rule (`audience.rs` 88, 273). A row placed by another row is a follows row: give it the scope of the row `audience::followed_of` names; `audience::follow` checks it (`audience.rs` 426, 540, 594) | |
| `room` | payload `community_id` or `family_id` [G4] | founding row id |
| `named` | `sub` (the attested key), `subject_key_ids`, `for_key_id` | identity references. The named-party check of a targeted row (`named_within`) does not read the row's producer, written as its own signer or as the person that signer counts as (`PersonsOf::voice`; 0.5.4): a targeted row "names its own producer in `attested_key_id` and the party it is about in `subject_key_ids`", and "the keys a row lists in `subject_key_ids` are keys within the row's audience" (CC 2.1, rc23 `part_2_the_grammar.md:87`, `:89`; ruled 2026-11-30, 0.5.3). On a `key:record` `sub` is the key itself, its signer, so the check reaches nothing |
| `seat_act`, `obj`, `to` | as `SeatRow` (section 7.2) on a widening (`Offer`) or removal (`Unseat`) | |
| `concluded` | **D** | |
| `history_on_join` | payload `history_on_join` (`full`, `from_join`) | |
| `key_room` (0.5.3) | on a `key:record`: its payload `room`, present iff the key is a room key ("Its presence makes the record a room key's", CC 2.6.1.4's key record table, rc23 `part_2_the_grammar.md:724`): `Room(room)` where present, `Absent` where not. On a `key:revocation`: read over every held record of the key its `sub` revokes by `audience::key_room_of_records` (ruled 2026-11-30): the NARROWER wins, so `Room(room)` where any record carries `room`; `TwoRooms` where records name two different rooms (refused `follows_ambiguous`: a room key MUST NOT be used in a second room); `Absent` where none does; `RecordNotHeld` where no record is held. `None` (the default) on every other row. The crate places a key row by it and does not read `scope` there: "A key record is placed at federation scope, and a room key's record is placed in its room"; "A revocation is placed where the record of the key it revokes is placed" (CC 3.1.3, rc23 `part_3_the_namespace.md:204`, `:206`) | the room's derived id, as `room` |
| `cited_by_bundle` (0.5.3) | **D**: the row id is in the `refs.also.cites` of a `ceg-genesis-bundle/2` the store holds of the lineage, the one in force or any superseded one (a verifier follows `prev` back to the first bundle; ruled 2026-11-30) ("Every row the bundle names: each holder's and each seat's key record, each named transparency service's, and each seat's binding", CC 2.6.1.4's bundle table, rc23 `part_2_the_grammar.md:778`). The crate places such a row at the commons ahead of its cell: "The holders' key records and the roster version that seats them are public rows of this set" (CC 5.4.6, `part_5_transport_substrate.md:1175`). A bundle itself is no row and is never presented: its answer is `audience::bundle_placed` | bool; `false` by default |
| an `identity:occurrence` (0.5.4) | it states no `cohort_scope`; it is placed at the `cohort_scope` each of its owner's live bindings STATES (an `ownership` row: `self`, a family or group where re-signed, `federation` where announced; an owner binding has no addressed placement and carries no `for_key_id`): "An identity occurrence is placed at the cohorts its owner's bindings are placed at", "A seat in a room places no device there" (CC 5.4.6, rc23 `part_5_transport_substrate.md:1115`; ruled 2026-11-30). Read by `audience::place_occurrence` over the binding rows the store passes, never by `place` (0.6.12: deprecated; an identity occurrence is placed by `place` at the `cohort_scope` it states, CC ruling 2026-12-02, and the bindings sentence is the producer's duty) | the binding rows, or `OccurrenceOwner::Unowned` |
| `binding_owner` (0.5.4) | on an owner binding (the ownership family): the `kid` of the OWNER's statement, the row's second statement over the same payload (the first, the presented `signer`, is the node key's). At `self` the binding's party is its author, the owner: "It is the self cohort over the owner-binding graph that decides who reaches the unannounced remainder" (CC 5.4.6; ruled 2026-11-30). `None` on every other row | identity reference; `None` by default |
| `follows` (audience) | the row a following family names, by that family's existing role: `custody:{kind}` its content, `stream:head` its stream; else under `refs.also.cites`: `duty:{kind}` the permission it attaches to. A row with no such reference is `follows_not_named` (RULED [G34]). An owner binding (the ownership family, `seat::owner_binding`) follows nothing and is placed by its own scope (the Constitution's ruling for 0.5.1, rc23 `13e13bf`) | row id |

Audience notes:
- The owner binding is an `ownership:*` row, placed by its own scope, and follows nothing. In 0.5.0
  `audience::audiences` refuses it `follows_not_named` (`audience.rs` 578-614; `seat.rs` 3025-3033 recognises only
  `self:delegates_to` with a purpose): ask `audience::place` for it, not `audiences`, until 0.5.1.
- `history_on_join` changes no audience; in v62 `full` grants nothing further (`audience.rs` 467).
- Which key record names a node: the key's live record (`key_end::live`); several live records that disagree on
  `identity_type`: no node. Not decided by the code; a doc point with the Constitution.

### 7.8 `conferral::ConferralRow`

| Accessor | Wire source | Notes |
|---|---|---|
| `id`, `signer` | row id, `kid` [G1] | one crate row per act an `act:ack` names, each under the wire row's own id (ADOPTING, Receipts) |
| `kind` | section 6.2 | **D** |
| `head` | `refs.head` | row id |
| `of` | one element of `refs.also.ack` | row id |
| `target` | the removal's `sub` (`member`) | identity reference |
| `via` | `refs.also.under` | row id of the edge |
| `sub_delegation` | `"sub_delegation"` among the edge's `scope[]` tokens | |
| `lifts` | payload `lifts` | |

The offer's `receipter` (payload, an identity reference) names who receipts under it; it feeds `Standing::role`
and the `ReceipterEnd` kind, not a row accessor.

### 7.9 `standing::StandingRow`

| Accessor | Wire source | Notes |
|---|---|---|
| `id`, `signer` | row id (object id for a bundle), `kid` [G1] A bundle as a `StandingRow`: only `id()` and the causal past are read (`standing.rs` 422): any stable verified statement kid as signer; `head()` and `on()` `None`; the store's `Past` answers `in_past` over bundle ids through `prev` and `further_prev`. | |
| `kind` | section 6.2 | **D** |
| `head` | an act's `refs.head` (the bundle in force, an object id); a grant end's `refs.head` | object id |
| `on` | an act: `refs.also.stands_on`. A receipt: its act under `refs.also.ack`. An acceptance: the owner binding it CARRIES in `refs.also.cites`: exactly one live owner binding of the grantee's key, at federation scope. Not held: the acceptance waits; withdrawn: it ends (TEXT [N7]). A re-binding is not one row in 0.5.x: a node changes owner by a `withdraws` of the old binding by its owner, then a new first binding cosigned by the node's key (RULED [G28]) | |
| `owner` | an owner-binding's `author` | identity reference |
| `node` (key-person) | on an owner binding (`ownership:{relation}:{target_kind}:{version}`): the CWT `sub`, the key owned, an identity reference; that key's own statement over the same payload is the first-binding cosign (TEXT: `owner-binding` in `family_payloads_v2.cddl`, "The CWT sub is the key owned") | identity reference |
| `cites` (key-person) | on an acceptance (`membership:acceptance:v1` replying to a grant): every row id under its `refs.also.cites`, as the payload names them; exactly one may stand, two is refused (`Nobody::SeveralCites`; the text's `acceptance_other_binding`) (TEXT [N7]) | row ids |
| `target` | the removal's `sub` | |
| `lifts` | payload `lifts` | |
| `via` | `refs.also.under` | |
| `sub_delegation` | `"sub_delegation"` among the edge's `scope[]` tokens | |

### 7.10 `root::RootBundle`

| Accessor | Wire source | Notes |
|---|---|---|
| `id` | object id | |
| `family` | payload `family_key_id` (text) | |
| `version` | payload `version` | |
| `prev` | `refs.prev`, then `refs.further_prev` on a join | object ids. `genesis-refs` carries `further_prev` beside `prev` (`manifests/signed_object_v2.cddl`; CC 2.6.1.11) |
| `holders` | payload `holders` (a set), each holder presented as the key of the key record the bundle cites for it under `refs.also.cites` [G43] | one key per holder: its genesis key until a rotation or recovery seats another |
| `seats` | payload `serve_nodes` (a set) | identity references |
| `charter` | payload `charter`'s deterministic encoding WITHOUT `recovery_commitments` (those are `recovery`), compared whole. The crate compares `charter()` and `recovery()` separately (`root.rs` 565-566, 707-711, 1327), and the model's regime reads the charter alone | |
| `duties` | `charter.scope` (a set of tokens) | |
| `sub_delegation` | `"sub_delegation"` in `charter.scope` (CC 3.2: "the charter of the bundle the grant names carries `sub_delegation`"); the wire states it once for the charter, never per duty [G29] | |
| `names` | a settler's other contested siblings, under `refs.also.cites` (PROVISIONAL [N8]) | object ids |
| `recovery` | `charter.recovery_commitments`: holder to the commitment `[-16, SHA-256(["CEG-recovery/2", [key]])]`, not the key [G30]. The commitment is presented as an opaque key in a namespace of its own: it must never equal a holder, seat or statement key, because the root lane's owner map unions it with its holder (`root.rs` 264; the lower key is the class representative, 252). A recovery bundle's one statement is presented under the same string | |
| `settles` | the sibling that stands, under `refs.target` (PROVISIONAL [N9]) | object id |
| `recovers` | a recovery bundle (one statement, `iss` the holder, `kid` the recovery key): (the holder, by its identity reference `iss`; the key of the holder's new signing-key record under `refs.also.cites`) [G31] | |
| `rotates` | 0.6, API break: a SET of pairs (`&[(Key, Key)]`, default empty; it was `Option<(&Key, &Key)>`). One pair per holder the bundle rotates: (the key the predecessor cites for that holder's identity reference, the key this bundle cites for the same identity reference), where the two cited records differ and the bundle is no recovery [G43]. A bundle may rotate several holders (CC 2.6.1.11, "Which key a later bundle seats", said of each holder) | each pair is read alone, only where its old key signs and it has the shape of one (0.5.2): then no removal of that holder; a malformed pair links no keys and the others still count. Exported per bundle in `root.json` and `root_reader.json` as `rotates`, a list of `[old, new]` (empty where none) |
| `iat` | `floor(asserted_at / 1000)` | seconds |
| `statements` | each verified statement: (`kid` as an identity reference, its CWT `iat`). The holder it speaks for is resolved from `holders` and the key records under `refs.also.cites`: a holder's current key in the bundle in force, its first key being its identity's genesis key, a later one named by a recovery (`recovers`) or a routine rotation (`rotates`). A voice under a key a recovery retired is no voice; a holder is one voice across its keys [G1] | |

**`root::Revocation`** (a new row of the root lane). The holder key's OWN `key:revocation`, presented on every root-lane
call as `Revocation { key, bound }`. 0.6 (ruled 2026-11-30, Q20): `bound` comes from the revocation's `revoked_after`
ALONE (CC 2.4.1.1: an upper bound, absent = revoke-all). The store chooses it: the newest bundle of the lineage it
holds whose payload `iat` is not after `revoked_after`; `None` where the revocation states none. `refs.trusted_through`
bounds nothing today (the Constitution owes a rule for it), so a store that fed `bound` from it MUST stop. Several
revocations of one key: present each; the effective bound is the minimum (CC 2.4.1.1), which the crate reads as: a
statement counts only on a bundle at or before every bound presented (a bound naming a bundle not held is not at or
after anything: fail closed). A key revoked with no bound leaves the live holders and unmakes nothing, and no bound
ever unmakes the lineage's first bundle (CC 2.6.1.11, "The first bundle's count stands"). `Root::bound_of` is NOT
built: persist's "newest in one line" is gone with `trusted_through`; where the store's choice from `revoked_after` is
ambiguous across two lines it presents no bound for that key (revoke-all). With none presented every holder is live
(fail-open): a store presents them or holds the lineage. A reader with no acknowledgements: `Root::heads` returns
the reader's anchor, so persist builds `Reader { anchor, thumbs, acks: vec![], after: None }` from its trust edge and
never passes no Reader.

**`root::Root::pinned`, `root::Root::rebind_counts`** (0.6, persist P9). A seat's `transport:canonical_rebind` rows are
presented to `pinned` as `(id, refs.head, signers)`: the row's id, the bundle `refs.head` names, and the holders'
statements over it; with the binding the bundle in force cites, the reader (as above), the seat's node key, a
`renames` callback (**persist** presents it, like `genesis_pair()`: byte equality of two public key fields in decoded
payloads, the bundle's `transit_xwing_pubkey`/`onion_hop_xwing_pubkey` for the seat against those of the route row in
force; the crate sees no transit key) and the `Past` oracle over the re-bind ids. The answer is a `route::Pin` to hand
`route::in_force` (`.as_ref()`), or `Wait(id)`: the reader's anchor, a re-bind's head bundle, or the row the past
needs. A re-bind counts at the head it names over that bundle's holders (the grant's own count) where that bundle is on
the reader's line (Q18, derived: it need not be the bundle in force) and stands under every later bundle that seats
the node and names no new keys for it. Concurrent counted re-binds are contested; what was in force before the pair
stands, an earlier re-bind or the cited binding (Q19, derived); a re-bind naming both decides.

**`planes::plane`, `planes::plane_bytes`, `SHAPED_FRAME_BYTES`, `SHAPED_FILE_MAX_BYTES`, `SHAPED_LINK_BOUND`** (0.6, Edge
K9). `plane(family, whole_size, link) -> Result<Plane, Refusal>` is for a ROW: `whole_size` is its encoded length (a file row's
too: with its inline bytes when the file is at most 16 KiB, without when larger; the row of a large file rides a shaped
link as any row, CC 3.1.3.4, v1.0-rc23-pre10). `plane_bytes(size, link)` is for the FETCH of a file's bytes: `size` is the
file's declared whole size (`size`), never an encoded length. Edge supplies the `LinkShaping` of the link
(`None`: no shaping agreed, one link, `Plane::Single`; `Offering`: `Bulk` for the explicit `BULK_FAMILIES` list
(`chat:*`, `file:{version}`, `stream:head`, `delivery_ack:{stream_id}`; `bulk_family`, which persist reads rather than
keep a copy) and for anything over 64 KiB, `Row` for the rest; `ShapedOnly`, either end shaped-only: every row `Row`; `plane_bytes`
is `Refusal::TooLarge` for a fetch over 16 KiB by the file's declared size, the text's rule, and `Row` at or under it; a row
over the link's own `frame_limit` (`LinkShaping::ShapedOnly { frame_limit }`) is `Refusal::ShapedFrameLimit`, Edge's transport limit, not the text's). `stream:head` and
`delivery_ack:{stream_id}` are in the list as shipped (Edge's classes), the text silent. `plane_bytes` of an offering pair is `Bulk`, of no shaping `Single`. Edge retires `mesh::wire::shaper::plane_of`. The constants
are `constants.tsv` at v1.0-rc23-pre10 (dccf056): 1,400 (`shaped_frame_bytes`; or the link's channel MDU where smaller, which is the
caller's), 16,384 (`shaped_file_max_bytes`; `LARGE_ROW_BYTES` 65,536 is the offering threshold), 8 (`shaped_link_bound`, `seat` links outside the eight). The serving
order of feed classes is Edge's own and is not here.

### 7.11 `root::RootGrant`

| Accessor | Wire source | Notes |
|---|---|---|
| `id`, `names`, `signer` | row id (statement id for a `cosigns` row), `refs` plus `attached_head_digest`, `kid` [G1] | |
| `is_grant` | family `trust:.job:.version`, dimension `trust:confers:v1`, row type `delegates_to` | |
| `attached_head` | `trust:accepts` `attached_head_digest` | object id |
| `cosigns` | the grant's row id, on a later statement over its payload The wire has no later statement: every statement signs the same bytes. Statements held before the reader took up a newer bundle of the lineage are the grant row's `signers()`; each later-held statement is its own lane row (not a grant; `cosigns()` the grant's id; its id the statement's id; signer its verified kid; `names` may be empty; its head is not read). Existence counts the issuance signers only (`root.rs` 1434-1452); resolution counts both among the holders in force at the reader (1519-1547). | |
| `halts` | family `accord:invoke:constitutional:.halt_id` | |
| `bundles` | `refs.head` and `refs.further_heads` | object ids |
| `to` | `sub` | identity reference |
| `scope` | the room the grant seats in. A store splits payload `scope[]`: the room token becomes `scope()`, resolved through `seat::group_of` to the founding row's id, spelled as the seat lane's `Obj::Row` id; the duty token becomes `duty()`, one Word (`root.rs` 1640-1650, `seat.rs` 1453). A grant whose room does not resolve (rival founding rows included) is not presented; a root seat's `false` is re-read when the grant or its room lands (`seat_rule_why` gives `Ok(false)`, not a wait). TEXT, CC 3.2 T7 [G32]; the room token's wire spelling is not yet stated | founding row id |
| `signers` | the `kid` of every verified statement, each resolved to its holder as for `RootBundle::statements` [G1] | |
| `duty` | the duty token of payload `scope[]` (the token that is not the room's), one Word; a grant with several duty tokens is not presentable in 0.5.0 [G18] | |

### 7.12 `head::Entry`

| Field | Wire source |
|---|---|
| `id`, `names`, `signer` | row id, `refs`, `kid` [G1] |
| `kind` | section 6.1 (**D**) |
| `head` | `refs.head` |
| `of` | a receipt's act (`refs.also.ack`); a cut's `refs.target` |
| `members` | a roster version's `members[].key` |
| `q` | **T** / **D**: the count the version's `consensus_protocol` asks |
| `sigs` | a cut's statements' `kid` |
| `length` | **T** (the window spec) |
| `receipt` | **L**: first-held instant |
| `duty`, `delete`, `stub`, `concl`, `final_counts`, `settled_stub`, `ackers`, `acks`, `dropped` | **L**: purge state |
| `at` | payload `asserted_at` |

### 7.13 Specs and views the store supplies

`cut::CutSpec`, `held::HeldSpec`, `line::LineSpec`, `key_end::KeyView` (key-end-retained), `root::RootView`, the
`seat::SeatLaw` and `window::WindowSpec` tables: **D** and **T**. They carry no row member and are not mapped.

### 7.14 `route::RouteRow` (route, 0.5.2)

The rows of one node key's route (CC 3.3.6.2, CC 5.3.4). The store presents every held binding of the key, every
withdrawal naming one, and the rows the past walks between them; the answer reads no other family.

| Accessor | Wire source | Notes |
|---|---|---|
| `id`, `signer` | row id, `kid` [G1] | |
| `voices` | the `kid` of the row's statement and of every further verified statement over the same payload: on an `identity:occurrence`, the attesting key's and the occurrence key's own (its proof of possession, CC 3.3.6) | identity references. A binding of key K is read only where K is among them (ruled 2026-11-30, Q4: CC 3.2, "a remote party cannot sign a binding onto an unclaimed node's `key_id`") |
| `of` | on an `identity:occurrence` carrying `transport_destination`: payload `occurrence_key_id` (equal to `sub`). On a node's own binding and a seat's, `identity_key_id` is the same key (CC 2.6.1.11: a seat's binding is an occurrence "whose `identity_key_id` and `occurrence_key_id` are the seat's identity reference"). On an `identity:occurrence_revocation`: its `occurrence_key_id` (its `sub`), the occurrence key it evicts. `None` on any other row | identity reference |
| `kind` | `identity:occurrence` with `transport_destination` present: `Supersedes(refs.target)` where `refs.target` is present ("the occurrence this one supersedes", CC 2.6.1.4), else `Route`. A `withdraws` whose `refs.target` (`references_attestation_id`) is a binding: `Withdraws(target)`. An `identity:occurrence_revocation` (an eviction, CC 3.3.6 "Revocation"; its refs a closed map of `head`, `further_heads`, `also.cites`): `Evicts`, with `of` its `occurrence_key_id` (its `sub`); the crate reads which bindings it ends (0.5.6, the ruling of 2026-11-30), and the store derives no row. A `transport:canonical_rebind` (0.6): `Rebind`, with `of` its `sub`, the seat key. An owner-binding (an `ownership:{relation}:{target_kind}:{version}` row; 0.7.11): `OwnerBinding`, with `of` the node it binds (its `sub`); it is no route, and only `route::ever_bound` reads it. Anything else, an occurrence without `transport_destination` among them: `Other` | row ids |
| `names` | `refs`: `head`, `further_heads`, `target`, every `also` role | row ids. A supersession's or a withdrawal's target is among them |
| `expired` | **L**: payload `valid_until` at or before the store's present (CC 3.3.6.2 (3): "within `valid_until` at resolution time") | a node-local reading, never a verdict |
| `concludes` | **D**: on an eviction, the seat lane's answer that it concluded under the self roster's count (CC 3.3.6.4; CC 2.6.1.7: "an occurrence is evicted only by an eviction that has concluded"). On a withdrawal signed by a key that is no voice of the binding: it is admitted (CC 2.4.1.1 rules 0 to 4) | |
| `waits` | **D**: on an eviction whose conclusion the seat lane cannot tell yet, the row it waits on (that lane's `Wait`); `None` otherwise | row id |
| `genesis_pair` | on an `identity:occurrence_revocation`: payload `identity_key_id` equal to `occurrence_key_id`, the pair (fedID, fedID) (CC 3.3.6.4). `false` on any other row | signed by another key and concluded, final for the bindings under the evicted genesis identity (`identity` the key, or `None`): it ends them, later ones included (ruled 2026-11-30). A binding under another identity it ends by the ordinary rule: one with the eviction in its past stands; one concurrent with it is ended (a named limit, more than the text) |
| `identity` (0.5.6) | on an `identity:occurrence` carrying `transport_destination`: payload `identity_key_id`. `None` on any other row | identity reference. The store MUST fill it on every binding: read only against a genesis pair's eviction, and `None` (the default) is read as the evicted genesis identity (fail closed), so a binding under another identity X left `None` is ended by the pair's eviction though X's roster added it after (ruled 2026-11-30: that seat is X's roster's to end) |
| `self_scoped` (0.6.27, **required**) | on an `identity:occurrence` carrying `transport_destination`, and on an owner-binding (0.7.11): the row's scope member (`cohort_scope`) is `self`, the key's own roster. `false` on any other row | Read only by `route::ever_bound`, where a binding at scope `self` announces nothing and one at any other scope does. REQUIRED (no default): an adapter that leaves it unsaid would read every binding as announcing |

`in_force` takes beside the rows: `key_state` (**D**, from the key lane at the store's present: `Revoked` where the
key's own `key:revocation:v1` is held, else `Lapsed` where `key_end::live` is false, else `Live`; ruled 2026-11-30,
Q7), `pinned` (**D**, 0.6: a `route::Pin`, from `root::Root::pinned`: `Pin::Cited` the binding of the key's seat
that the bundle in force names under `refs.also.cites` (CC 2.6.1.11), or `Pin::Rebind` the `transport:canonical_rebind`
in force for that seat, which replaces it (ruled 2026-11-30, Q8; Q18 and Q19 derived readings); `None` where the key
holds no seat) and the `Past` oracle. A `transport:canonical_rebind` is presented as `Kind::Rebind` (its `of` the seat
key, its `sub`); it carries no statement by the node and binds nothing, so it is read only as the pin.

`route::ever_bound(rows, key)` takes the same rows and reads no other input: whether the caller holds any binding of the
key (read as `in_force` reads one: the key's own statement on it) at a scope that is not `self`, withdrawn, superseded,
ended or evicted included (CC 5.4.6 item 1, ruled 2026-12-13). An owner-binding of the key counts the same way (0.7.11;
CC 5.4.6 "An announcement is a binding", ruled 2026-12-17): present each held owner-binding of the key among the rows as
`Kind::OwnerBinding`; one that carries the key's own statement, at a scope that is not `self`, counts whether it is live,
withdrawn, re-bound or revoked, and whether or not its owner's statement concludes. The owner's key is not bound by it.
`route::linked_bound(rows, key, links)` adds `links`, the keys one step from a key: **D**, `seat::linked_keys` (section
7.2, "owner reading, ever"): its owners by an owner-binding, live or ended, the keys of a self roster it is or was seated
in, the keys of its person, and (0.7.11) the keys it owns or owned by an owner-binding. Each key is visited once and the
closure is followed to its end, so the rows handed in are the bindings and owner-bindings of every key the walk reaches.

### 7.15 `epoch::EpochGrant` (0.5.2)

A `key_grant:epoch:v1` row (`key-grant` in `manifests/family_payloads_v2.cddl`, the epoch axis; CC 3.3.2: the key's
identity on the epoch axis is `(community_key_id, minter_key_id, epoch)`). Present only rows of that dimension whose
`axis` is `epoch`; a `content` or `stream` grant is no `EpochGrant`.

| Field | Wire source |
|---|---|
| `id` | row id |
| `community` | payload `community` (a `group-ref`: the room whose epoch key is wrapped). The module only compares it among grant rows; the store passes the same room to `seat::roster_removals` as the seat lane names it (`seat::group_of` resolves a reference naming a group by its declared id) **D** |
| `minter` | payload `minter` (an `identity-ref`): the minting DEVICE, an occurrence (in a private room a room key): "On the epoch axis the sealer is the minter, which MUST be an active member occurrence at asserted_at" (CC 3.3.2); never a person or a voice |
| `epoch` | payload `epoch` (a `uint`) |

The recipient (the CWT `sub`, `attested_key_id`), `wrap_algorithm`, `wrapped_dek` and `asserted_at` are not read: which
recipients a mint wraps to, and the bytes, stay the producer's.

### 7.16 `amendment::AmendmentRow` (k057, unreleased)

The rows of one agent's profile (CC 3.1.5, CC 2.7.11, CC 4.3), read at the Constitution's pin 13e13bf with its
rulings of 2026-12-01. The store
presents every held `identity_amendment:v1` row about the agent and every `deferral:response:{outcome}:v1` row they
cite; any other row is `Kind::Other` and is not read.

| Accessor | Wire source | Notes |
|---|---|---|
| `id`, `signer` | row id, `kid` [G1] | on a response, its attester |
| `kind` | family `identity_amendment` (`v1`): `Amendment`; `deferral:response:approved` or `deferral:response:rejected` (`v1`): `Response`; any other: `Other` | |
| `subject` | the CWT `sub`: on an amendment the agent's identity key (part_3 line 503: "subject = the agent's identity key"); on a response the deferring party (part_3 line 777) | identity reference. For an agent, its identity key (ruled 2026-12-01); compared to the agent key the caller asks about |
| `digest` | payload `amendment_digest` (`hash-digest`): required on an amendment, present on an approval that authorises one (part_2 lines 80, 1130, 1151) | compared by equality; `None` where absent, which equals nothing |
| `authorized_by` | on an amendment: payload `authorized_by`, the response's `attestation_id`, "named in `refs`" (part_2 line 81; part_3 line 503), the `refs.also` cite | row id; `None` where absent: a schema fault at the door, unauthorised here (ruled 2026-12-01) |
| `prev` | on an amendment: `refs.prev` (part_3 line 503: "each row names the amendment it follows in `refs.prev`") | row id; `None` on the base link |
| `approved` | on a response: the family's `{outcome}` is `approved` | |
| `head` | on a response: `refs.head` (part_4 line 372: "names the head it is at in `refs.head`") | row id; the seat is read at it, no instant (ruled 2026-12-01). `None` is judged at no head: unseated, and the amendment unauthorised |
| `domain` | **D**: on a response, the `domain` of the `deferral:request` it answers (`references_attestation_id`), lowercased (CC 4.3, Domains) | `None` where the request names none |
| `unlicensed` | **D**: on a response whose seat ROW names a licensing authority (CC 2.4.1.3; a domain seat's, or the unscoped seat's where its row names one), that the attester holds no live licence from it at the head the response names (`trust_rows::read_licence`) | `false` where the store does not say; never read for the conferrer, who answers under no seat row (ruled 2026-12-01) |

`profile` takes beside the rows the agent's identity key and a `Seated`: the seat lane's reading at a response's head,
`seat::deferral_seat_at` over the store's concluded seat rows (the owner-binding, the `resolve_deferral` and
`resolve_deferral:{domain}` seat offers as the wire states them, `seat::DEFERRAL_SCOPE`, and their acceptances and
withdrawals; ruled 2026-12-01: the law's word, no translation). The expected profile digest is not computed:
the store hashes the deterministic encoding of `["CEG-profile/2", d0, ..., dn]` over `Profile::digests`.

### 7.17 `contact_end::ContactRow` and `refused_peer::RefusedPeerRow` (0.10.0)

The refused-peer and contact reads (CC 3.4, CC 2.6.8) read the seat and key-lane views of 7.2 and 7.5 (`seat_kind`, `to`, `scope`, `obj`, `author`,
`cosigners`, `subjects`, `head`, `target`, `room`, `private_room`, `key_revocation`, `record`, `revocation`) and these fields beyond them.

| Field | Wire source |
|---|---|
| `ContactRow::for_key` | on an owner-binding (`ownership:responsible_party:node:v1`): the signed `for_key_id` (an identity reference): the contact the binding is addressed to. `None` where the row states none: it is no contact of anyone. A request to a node's person is exactly an owner-binding whose `for_key_id` names that person |
| `RefusedPeerRow::family` (required) | the row's family name as the namespace states it: `config:refused_peer`, `config:admission`, `erasure`, `takedown_notice`, ...; any other family is read for nothing here. Required so that an adapter cannot leave a refusal row unnamed |
| `RefusedPeerRow::peers` | a `config:refused_peer` row: the body's `refused_peer` (one identity reference; a body that names none or several refuses nobody). A `config:admission` row: the `refused_peers` set (each an identity reference) |
| `RefusedPeerRow::commits` | the digests of the bytes a row commits to (`at_rest_sha256` of a file or a sealed row; every digest the row binds) |
| `RefusedPeerRow::row_room` (default) | `room()` (the row's group), else for a `membership:proposal:v1` the group it invites into (its `group_id`, as `obj`); a room row whose group is carried elsewhere (a key grant's `community`) overrides it |
| a refusal's subject | `subjects()`: the `config:refused_peer` row is about its node, which is its `attested_key_id`; the read takes it only where it is exactly the node asked about |
| a proposal's invitee | `to()` (`membership:proposal:v1`'s `subject_key_ids`, exactly one key; in a private room, a room key) |

Host facts that are not rows (`refused_peer::Facts`): `room_keys` (a room key's person, from a binding or an opened sealed invitation: never a row) and
`voices` (the voice of the node's person in each private room: the binding "this voice is this person", never a row).

### 7.18 `quarantine::Reader` (0.11.0)

Reads the seat and key-lane views of 7.2 and 7.5 and one reading of the host's.

| Field | Wire source |
|---|---|
| a marker | a `quarantine:withhold:v1` row: `SeatRow::seat_kind` `Quarantine`, `family_param` `withhold`; its subject is `SeatRow::target_key` (the `sub` the marker is about, a person or a key); its group is `placed(marker)`; its duty is read by `seat::act_in_force` (its `obj`, `head`, signer) |
| a release | a `quarantine:release:v1` row naming the withhold it lifts (`SeatRow::target`): read by `act_in_force`, never by this module |
| `QuarantineRow::issuer` (required) | the row's `iss` as the door proved it (the CWT/row issuer: a person's device states the person, a node itself). A row a key only cosigned has the signer's issuer |
| `placed(id)` (the host's) | the row's `audience::place` answer as a `quarantine::Group`: a targeted placement's room; none for the commons, `self` or addressed; a wait where the members at the head the row names are not held |

### 7.19 `one_chat::OneChatRow` (0.11.0)

Reads the seat views of 7.2 (`seat_kind`, `to`, `obj`, `scope`, `head`, `group_id`, `private_room`, `asserted`) and the key lane's of 7.5, and one more accessor.

| Field | Wire source |
|---|---|
| room of two | the FIRST version (the founding row) states `cohort_subkind: pair` (CC 3.2), read through `SeatRow::cohort_subkind`; another value is not a room of two |
| `OneChatRow::pair_before` (required) | the HOST'S BRIDGE, not the Constitution's reading: for a room founded before `cohort_subkind: pair` existed, whether the host's own record (the Server's invitation carried `pair_with`) says it is of two. Asked only where the founding row states no `cohort_subkind` at all |
| the date | the founding row's own `asserted_at` (`SeatRow::asserted`), as its signer states it; never the time a store admitted or received it |
| `Facts::voice(room, person, voice)` (the host's) | in a private room, the voice (its first room key) of each person: no row says which voice is whose |

### 7.20 `manifest::Kind::Installer` and `blob::FileRow::installer_bytes_of` (0.11.0)

| Field | Wire source |
|---|---|
| `Kind::Installer` | the family `agent_files:installer:{platform}`; its scope token `infra:attest:agent_files:installer`; `ManifestRow::target` is the platform |
| `ManifestRow::evidence_refs` | the row's `evidence_refs[]` IN ORDER: exactly two digests, the tree blob's then the installer's own (the SHA-256 the blob lists, or the digest of a version 1 chunk manifest) |
| `ManifestRow::cites` | `refs.also.cites`: at least one manifest row; none is `edition2_payload_invalid` |
| `Blob::Held::file_digest` | the SHA-256 the tree blob's one entry states for the file (installer only; `None`: not read) |
| `Blob::Held::files` | how many files the tree blob lists (its `files` array length); read for an installer only |
| `FileRow::installer_bytes_of(d)` | for `d` the installer's own digest or one chunk its chunk manifest lists: `InstallerBytes { entry }`, the size the tree blob's one entry states, `None` until that blob is held and checked |

## 8. Rows to present, per function

A function's answer is correct only over the right rows. The smallest correct set is **not** the judged row's causal
past. It is, in general:

1. every held row over the object the answer is about: concurrent cuts, contests, the tips and their fold, and held
   growth (a row concluded after the judged row that completes an offer at a tip);
2. the person and key rows of every signer and cosigner those rows carry: each key's `key:record` rows (renewals and
   rotations), its `key:revocation` rows, and its self roster (`identity:occurrence`, `identity:occurrence_revocation`,
   the genesis key's record; a voice's room keys);
3. the reader's own rows over the object: every row it signed or cosigned there (each is an acknowledgement: the kernel's ruling label H6, not yet a sentence of the text);
4. for a root answer, the lineage's bundles (every tip), the holder key revocations, and the root lane's rows
   (grants, their later statements, acceptance edges, halts);
5. for a licence, the acceptance edges the walk can reach and their ends, and the authority's record.

Below, **beyond** marks what a function reads outside that set: a table, a closure, an instant, a view the store
builds. A row left out of the set is not an error the crate can see: the answer is then the answer over fewer rows.

### 8.1 Which rule concludes a row, and in what order (A6)

One wire row can be read by several views (a counted removal is a seat row and may open a window; a key record is a
key-lane row and a seat row). A store concludes in three passes, each over the rows it presents to that pass, and a
row presented to two passes is concluded by each (read from the code: `tests/key_view.rs` 49-116 builds them so;
`tests/seat.rs` 24-25; `tests/key_person.rs` 95):

| Pass | Rows | Conclusion rule | Code |
|---|---|---|---|
| 1. The key lane | every `key:record`, `key:revocation`, self-roster row (`identity:occurrence`, its revocation), and every seat row whose signatures are judged, in ONE causal order | `key_end::conclude_rule_with_seat` (a first record, a renewal naming its own key's record, a rotation whose old-key instant the old record covers and with no self-unseat of the old key in its past; every other row concludes here, so the seat lane decides it): `layers::conclude(kept(rows), conclude_rule_with_seat, None)`; `key_end::conclude_rule` for a store with no seat lane | `key_end.rs` 113, 155; `tests/key_view.rs` 85, 142 |
| 2. The counts final by acknowledgement | the seat rows, concluded with NO key view | the pass-3 rule with a spec whose `key_view` is `None`; then `seat::final_by_ack` over that result gives `KeyReading::final_` | `seat.rs` 6147; `tests/key_view.rs` 100-102 |
| 3. The seat lane | the seat, window and content rows of the object | `window::rule_why` FIRST: `Some(..)` for a window row (an opener that is also an offer or an unseat is concluded by both the window's and the seat's rule inside it), `None` for any other row, which is then concluded by `seat::seat_rule_why` with the spec carrying the key view (`CutSpec::key_view` = a `KeyReading` over pass 1 with pass 2's `final_`) and the trust root (`CutSpec::trust_root`) where a root seat or a recovery widening is read; `seat::conclude` is the same with a members cache | `window.rs` 569-588; `seat.rs` 6648-6672, 6775; `tests/seat.rs` 24-25 |
| (separately) consent | the consent rows (grants, withdrawals, announcements) | `consent::conclude_rule` (a grant when well formed; a withdrawal when it names a concluded grant; every other row concludes here and the caller's own rule decides it) | `consent.rs` 145 |

Not decided by the code: which raw row goes to which pass (classification into a family is the caller's, section 6),
and how a store merges the passes' conclusions for a row read by two. A row a pass does not read concludes there
(`true`); reading a row as concluded only where every pass that reads it concludes it is this map's reading, not
the code's.

### 8.2 Rows to present, per function (A7)

Selectors are over (object `o`, the signer keys `K` of the rows selected, the reader `rd`, the family). "All of `o`"
means every held row whose object, `group`, `community_id` or `family_id` is `o`, its founding versions and every
later version, and every row they name, concurrent rows included. **Omission caught by** names the emitted vectors
(`tests/vectors/seats.json`) whose answer changes when every presented row of that class is left out (measured:
`tools/kernel_vectors.py`'s cases, each class removed in turn from the presented rows); "none" is a negative case to
add.

| Function (code) | (i) Rows to present | (ii) Concluded by | (iii) Re-ask when | Omission caught by |
|---|---|---|---|---|
| `seat::Seats::new`, `for_reader`, `holders`, `roster`, `one`, `stands`, `tips_fold`; `seat_rule_why` (`seat.rs` 3067, 3074, 6663) | all of `o` (group:roster versions, widenings, removals, resignations, acceptances and the proposals they answer, conferrals and their acceptances, withdrawals, receipts, election rows); for each key in `K`, its key-lane rows (pass 1); with `rd`, every row `rd` signed or cosigned over `o` (H6, the kernel's ruling label); a root seat or recovery widening adds the root lane (`Root::in_force` row below) | pass 3 (`seat_rule_why` through `window::rule_why`) over pass 1's key view | `seat_rule_why` returns `Err(Wait(x))`: when `x` is held; `Held::lacks(id)` lists the unheld names of a waiting row (`held.rs` 665); `Ok(false)` with all held re-reads only when a new row of the selector set arrives (a root seat's `false` is re-read when its grant or room lands) | group:roster: 1, 2, r3-r7, 11-16; widening: r4, r7, 11-13, 15, 16; acceptance: r4, r7, r8-r10, 11-13, 15, 16; proposal: r4, r7, 11-13, 15, 16; removal: r6, 13; resignation: r5, r7; self:delegates_to: r4-r6, r8, r10; trust:confers: r8-r10; key:record: 13 only; **owner binding: none** |
| the key view: `key_end::KeyReading`, `counts_by`, `counts_for`, `live`, `retained` (`key_end.rs` 222, 379, 477) | for each key in `K` (every signer and cosigner of the rows a count reads): every `key:record` (first, renewals, rotations, each by its resolved target), every `key:revocation`, the self-roster evictions; the seat rows whose signatures are judged; with `rd` its own rows; the receipts of every count (for `final_`) | pass 1; `final_` from pass 2 | a new key-lane row of a key in `K`; a statement with no covering record is not presented, and is re-asked when one lands (settled 2026-11-29) | key:record: 13 only (the seat set has no key-view case: the key-view set, next, is where these are pinned) |
| `seat::Persons`, `person_at`, `person_keys`, `persons_of`, `nodes_of` (`seat.rs` 5060, 5089, 5110, 5311) | the counted row's concluded past, with each signer's self-roster rows (`identity:occurrence`, its revocation, the genesis key's records) and owner bindings for `nodes_of` | pass 3: the rows handed in are pass 3's conclusions, the seat rows by `seat_rule_why`. Never pass 1's set: concluded by `conclude_rule_with_seat` alone, every seat row is held. A counted add that missed its count then seats its device, and a renewal record presented as a founding row concludes, so the identity has two foundings and no live key. A key-lane revocation reaches `Persons::over` through its `kv` argument (the `KeyReading` over pass 1), never as a row of the set. `person_at` takes no key view and reads only the seat-lane revocation: pair it with the key view's `counts`. A genesis key's first `key:record` presented as the founding row is read by passes 1 and 3, and concludes only where both conclude it. | `person_at` `None`: `seat_rule_why` on the row; else the self-roster rows seating the key and its key records; two persons is final until an eviction | none in the seat set (the persons set is planned) |
| `seat::Seats::owner`, `standing::answers` (`seat.rs` 3914; `standing.rs` 391) | every owner binding over the node (`ownership:…`, both statements) and their withdrawals (a change of owner is the old binding's `withdraws` by its owner, then a new first binding [G28]); for `standing::answers`, the bundle versions, the owners' acceptances (each citing its binding), the node's acts and deputy edges, the grant's end, receipts and key removals | pass 3 (an owner binding is an `Offer` of `owner`, `Conf::Own`); `standing::answers` reads a `Past` oracle the caller gives, over the ids it was handed | `Answer::Undecided` names the row to fetch | **none** (an owner binding removed changes no seat-set answer: a negative case to add) |
| `window::rule_why`, `rule`, `outcome`, `unwithdrawn` (`window.rs` 582, 722) | the opener; every answer naming it and every withdrawal of an answer; every `window:held` and `window:landed` and the rows each landing cites; the rows at the opener's head the bases read (roster versions, duty seats); every row of the target after the opener | pass 3 (`window::rule_why` first) | `rule_why` gives `Some(Err(Wait(x)))` only where an opener that is an offer or unseat waits by the seat's rule | none in the seat set (the windows set is planned) |
| `audience::place`, `audiences`, `carried` (`audience.rs` 399, 626, 490) | the row, every concluded row of its room naming it (the copy rule), the row a `follows` family's row follows; the room's roster as `Seats::roster` reads it (row above), the signer's person's keys (`person_keys`), `Joins` (the members at each row's own head) | not a conclusion rule: the caller gives `concluded()` per row from pass 3 | `Placed::Undecided` names the family; a new row naming a placed row | none in the seat set |
| `content::answers` (`content.rs` 562) | one member in one room: the roster versions (with their parents), the member's content rows, the ends of its seats, rows adding tips, its key ends, the reader's acknowledgements | not a conclusion rule: a `Past` oracle the caller gives | `Answer::Undecided` names the row to fetch | none in the seat set |
| `conferral::answers` (`conferral.rs` 472) | ONE standing per call: its heads, the acts under it, its end, receipts, the Removals counted under that room's roster only, the grantee's re-acceptance, the receipter's end | not a conclusion rule: a `Past` oracle | `Answer::Undecided` names the row to fetch; `Refused` for two ends | none in the seat set |
| consent: `in_force`, `peer_set`, `may_send`, `replication_set` (`consent.rs` 331, 360, 390, 410) | the principal's consent rows (grants, withdrawals, announcements) and the node's owner binding (`seat::live_binding_at`; the raw `Seats::owner` is not the owner to pass) | `consent::conclude_rule` | a new consent row of the principal | none (the consent set is planned) |
| `root::Root::in_force`, `grant_in_force`, `halt_in_force`; `RootReading` (`root.rs` 1301, 1519, 1550) | every held bundle of the lineage (every tip and join, in wire order), the revocations of holder keys, every root-lane row (grants, later statements over them, acceptance edges, halts); the reader (its anchor, its acknowledgement rows) | not a conclusion rule: `Root::new` reads the bundles and rows given | `RootReading::waits_on` names the lacking row (`root.rs` 589) | trust:confers: r8-r10; bundles: none (a bundle left out makes the grant resolve nowhere: the root set is planned) |
| `trust_rows::edges_of`, `standing`, `read_licence` (`trust_rows.rs` 617, 804) | the licence row; the authority's record (versions, duty holders' seats) or a key authority's self roster; the license-seat chain; every acceptance edge on the walk (the reader's own, then each authority's onward edges, depth 5) with their withdrawals and ends | pass 3 over those rows (`Seats` is built on them) | a new edge or record version on the walk | none in the seat set |
| `seat::election_closed` (`election.rs` 1077) | every concluded row of the election over the room: its opening and the end it cites, ballots, their withdrawals, declines, receipts, every seating, the roster at those heads  | pass 3 | any new row of the room's roster lane: an `Ack` of a seating of that election, an `ElectionOpen`, a withdrawal or unseat of `moderate`, any counted change over the room, the reader's own acks, key-lane rows and self-roster rows of the electorate's keys | none (the election is shut in 0.5.0) |
| `seat::act_in_force` (`seat.rs` 1642) | all of the act's room: the act, the actor's standing rows (its seat, its ends, the act's receipts), lifts and their counts, reconsiderations, releases, the act row's own outside voices (countersigns), the act's withdrawals | pass 3 | for a one-officer affiliation's act: any new signature or cosign over the act's own id, an end of an overseer's `review` seat, any lift, release or reconsideration naming the act, any end of the signer's duty seat; otherwise a new row of the room naming the act | none in the seat set |

**A key that becomes the person's (ruled).** A device's statement on its own `identity:occurrence` is read by its
ROLE, the occurrence key ("its own statement over the payload is the second voice"): it needs possession and coverage
only (a held, self-signed record of that key covering the instant), not proof that the key is the person's. Order for
a store: (1) the door admits the occurrence with both statements, the device's by role; the device's own `key:record`
stays held and unpresented; (2) the store presents the add and the crate concludes it; (3) on that conclusion the
device is a key of the person, and the held record and the device's later statements under the person's identity are
re-asked and admitted. The device's key must never count as a voice of the person before the roster counted its add.
The same for a successor key on its rotation record and a further room key on the occurrence that seats it in a
voice.

### 8.3 What each function reads beyond its rows

The tables, closures, instants and views a function takes besides the rows (**beyond**), with the earlier
selector wording; section 8.2 supersedes its row column.

| Function | Rows to present | Beyond |
|---|---|---|
| `layers::kept`, `layers::conclude` (and so every `Concluded` below) | every held row the answer's set needs; a row naming a row not given waits | the family's rule |
| `seat::seat_rule` | the set above (1 to 3) for the row's object: it reads through `Past::graph`, not only the row's ancestors (rule 5 over concurrent removals, the S'' void of self-forked changes, the act's withdrawal against its countersign) | `SeatLaw` (pinned tables); `CutSpec::key_view` at every voices step; `CutSpec::trust_root` for a recovery widening (`bundle()`) and a `Conf::Root` seat, which then needs (4) |
| `seat::Seats::new`, `Seats::for_reader`, `seat::for_reader` | (1) to (3) for every object asked of the roster; `for_reader` with the reader's own key, `Seats::new` with `own` `None` for a reader with no row | as `seat_rule`; `Seats::for_reader` takes the void set `seat::for_reader` returned |
| `Seats::holders`, `holders_at`, `roster`, `one`, `stands`, `tips`, `tips_fold`, `tips_common`, `dissolved` | the rows the `Seats` was built over | `holders_at`: the instant the row `at` states; `stands` with a delegation chain: every link's offer and acceptance; with a `Root`, (4) |
| `seat::members_at` | the rows in the past of the heads named, with the acceptances in the counted row's own past that complete offers at those heads | `SeatLaw`; the scope asked. The one seat answer read from a past alone |
| `seat::roster_change`, `roster_changes`, `roster_removals`, `room_removals` (0.5.2) | the rows the `Seats` was built over (1 to 3 for the room; for `room_removals`, (2) too: each member's self or voice roster rows); the answer for a row reads the row's concluded past and the reading's void rows and live seats | the `Seats` (for the reader, or for none): its law and spec |
| `epoch::next_epoch`, `mints`, `current`, `seal_under`, `mint_covers` (0.5.2), `seal_under_entitled`, `rotation_due` (0.16.1: the grant's `recipient_key`; 0.16.2: its signing key, and whether it concluded) | every held `key_grant:epoch:v1` row of the room (every row of each mint: a mint covers only where every row of it has the removals in its past), and the room's removals from `seat::room_removals` | the `Past` oracle over the grant rows and the removals |
| `seat::met` | none: numbers (`yes`, `n`, the policy, a declared threshold). The count itself (`count_met`) is internal to `seat_rule` | |
| `seat::Persons`, `persons_of`, `person_at`; `person_keys` (key-person, being built) | (2) for every key a count reads, over the counted row's concluded past: the self roster's founding record, its counted additions and evictions (with their windows' rows), and each key's own revocation | `SeatLaw::kinds` (a law with no kinds names no person) |
| the key view: `key_end::KeyReading`, `counts_by`, `counts_for`, `counts`, `live`, `ended`, `retained`, `bytes_retained` | each voice key's `key:record` rows (every renewal and rotation), its `key:revocation` rows, its roster ends, the seat rows whose signatures are judged, in one causal order with the key lane; for `counts_for`, the reader's own rows | the final counts (`final_`, from `seat::final_by_ack`: their receipts must be held); `live`, `ended`, `retained`, `bytes_retained` read `now` (a node-local reading, never a verdict) |
| `root::Root::new`, `RootReading`, `Root::in_force`, `grant`, `grant_in_force`, `halt_in_force`, `reader_line`, `fold` | (4): every held bundle of the lineage (every tip and every join), the revocations of holder keys, every root lane row (grants, later statements over them, acceptance edges, halts) | the reader (`Reader`: its anchor, a bundle's object id or the holders' thumbprints, and its own acknowledgement rows in causal order) |
| `trust_rows::edges_of`, `standing`, `read_licence` | (5) and (1) to (3) as the `Seats` is built: the licence row; the authority's record (a community's record versions and its duty holders' seats, or a key authority's self roster); the license-seat chain (offers, acceptances, withdrawals); every acceptance edge on the walk (the reader's own, then each authority's onward edges, to depth 5) with their withdrawals and ends | `now` (an edge's and a licence's term); the charters `supplied` from elsewhere (the trust root's scope) |
| `audience::place_occurrence` (0.5.4; deprecated 0.6.12, use `place`) | the live owner-binding rows of the occurrence (by `seat::live_owner` / `nodes_of`), or `OccurrenceOwner::Unowned` where the node is known to have none | as `place`: the `roster` and `person` closures, `Joins`; and `nodes`, the node keys a key owns (`seat::nodes_of`), for the owner's self of a binding at `self` |
| `audience::place`, `audiences` | the row (and, for `audiences`, every row of the room: the copy rule reads every concluded placed row naming a row, and a `follows` row reads the row it follows) | the `roster` closure (`Seats::roster` over the room's held rows, built as above); the `person` closure (the signer's person's keys); `Joins` (the members at each row's own head, and `history_on_join`) |
| `content::answers` | the rows that bear on one member in one room: the roster heads (with their parents), the member's content rows, the ends of its seats, rows adding tips (`membership:keeps`), its key ends, the reader's acknowledgements | `Seat` (the member, what each version is to it); the `Past` oracle, asked only of these ids. An `Undecided` names the row to fetch |
| `content::answers_named`, `changed_named` | as `content::answers`, and the retractions of the member's rows by the keys of the parties those rows name in `subject_key_ids`, with the key removals of those parties' keys | `withdraws::Parties` (was `content::Named`; `not_affiliation`: the key is no affiliation's, an agent's passing; `same_person`: two keys are one party's; and, 0.6, `same_author`, `proxy_live`, `delegate_live`, `competing`, `kept`, `owner_bindings`, `owner_recovery`) |
| `window::rule`, `window::outcome`, `unwithdrawn` | the opener; every answer naming it and every withdrawal of an answer; every receipt and landing and the rows each landing cites; the rows at the opener's head the counted bases read (roster heads, duty seats); any row of the target (a receipt with one in its past is no receipt) | `Tables` (the window specs); `SeatLaw`; for `outcome`, `cut_counts` (from `cut::Cut` over the same rows); the key view at the answers |
| `seat::act_in_force` | (1) to (3) for the act's room: the act, the actor's standing rows (its seat, ends of it, the receipts of the act), lifts and their counts, reconsiderations, releases, countersigns (the act row's own outside voices) and the act's withdrawals | `SeatLaw` (the affiliation acts) |
| `seat::election_closed` | every concluded row of the election over the room: its opening and the seat end it cites, ballots, their withdrawals, declines, receipts, every seating, the ends of the last holder's seat it reads, the roster at those heads | `SeatLaw` |
| `conferral::answers` | the rows that bear on one standing: its heads, the acts under it, its end if held, receipts, key removals, the grantee's re-acceptance, the receipter's end | `conferral::Standing` (who each key is to the standing, the reader's acknowledged heads, `deputy_depth`); the `Past` oracle over those ids |
| `standing::answers` | the rows that bear on one node's duty under one root grant: the bundle versions, the node's bindings and their withdrawals, the owners' acceptances of the grant, the node's acts and deputy edges, the grant's end if held, receipts, key removals | `conferral::Standing`; the `Past` oracle |
| `route::in_force` | the rows that bear on one node key's route: every held `identity:occurrence` of the key carrying `transport_destination` (each binding and supersession, whoever signed it, with its voices), every withdrawal naming one, every eviction of the key's occurrence (`identity:occurrence_revocation`, with its conclusion from the seat lane), and the rows between them the past walks | `key_state` (the key lane at the present: live, lapsed or revoked); `pinned` (a `Pin`: the bundle in force's cited binding for a seat, or the re-bind in force, `Root::pinned`); the `Past` oracle over those ids. An `Undecided` names the row to fetch |
| `route::ever_bound`, `route::linked_bound` | the rows of `route::in_force` (every held binding of the key, whoever signed it; read as it reads one) | `linked_bound` takes `links`, the keys one step from a key: `seat::linked_keys` over the concluded set, with the same law and cut as the seat reading (its owners by an owner-binding live or ended, the keys of a self roster it is or was seated in, the keys of its person, the keys it owns or owned). The rows include each reached key's owner-bindings, presented as `Kind::OwnerBinding`. No instant, no key state |
| `seat::owners_ever`, `seat::linked_keys` | the concluded rows of the set (owner-bindings, self roster rows with their counted answers, key records) | no end read: a withdrawn, re-bound or revoked binding, an eviction, a key's revocation links as before. A statement signed under two keys is no link |
| `amendment::profile` (k057) | every held `identity_amendment:v1` row about the agent and every `deferral:response` row they cite | the `Seated` reading: `seat::deferral_seat_at` over the agent's owner-binding and its `resolve_deferral` seat rows (offers, acceptances, withdrawals) up to each response's head; the licence reading behind `unlicensed`; the request's domain |
| `seat::deferral_seat_at`, `Seats::deferral_seat` (k057) | the agent's owner-binding rows and every `resolve_deferral` and `resolve_deferral:{domain}` seat row over the agent's key (offers, acceptances, withdrawals, sub-delegations), the agent registrations of the keys seated | `SeatLaw`; the head |
| `head::purge`, `head::View` | the whole store as `head::Entry` rows (stubs included) | this node's own key, `now`, the `Reading` |

**Caching.** Every answer is a pure function of what it is given, so a store may cache it. The key is the exact set
of presented row ids (and, for the root and the walk, object ids), the reader, the key view's inputs (the key-lane
rows and the final counts), `now` where the function reads one, and the table pins (`SeatLaw`, `Tables`, the family
model's sha256). The entry is dropped when any new row is held that would enter that set (by the rules above: a row
over the object, a signer's key or person row, a reader's row, a bundle or root-lane row, an edge on the walk). A
cached answer is never written back as a row field or a stored verdict, and never read as one: it is the answer
over that set, and only that set.

## The NO WIRE FAMILY findings, ruled

Each was a crate field with no wire source at `d5d42bf`. The Constitution ruled each; the tables above apply the
rulings.

| # | Crate field | Ruling | Status |
|---|---|---|---|
| N1 | `SeatKind::Decline` | a decline is `membership:decline:v1` (the `membership-reply` dimension), answering the offer under `refs.answers`, with no head and no target, for an invitation and an election alike; an election's decline is by the key the count would seat and answers the election's opening (names ruled 2026-11-29; in the registry with the rc23 text; a store keeps the close shut until then). The store reads it as `Decline` where it answers an opening, and as G8's withdrawal where it answers a proposal or a grant | TEXT |
| N2 | `SeatRow::scope` on a `Withdraw` | a lay-down is a `withdraws` targeting the seating conferral, carrying the duty it ends as its scope | RULED (the payload member's name, and rule 0's admission of a signer's own withdrawal on a counted record, follow in the text); checked twice |
| N3 | `SeatRow::bundle` | the recovery widening carries `refs.also.stands_on` naming the counted grant; the bundle is the grant's `refs.head`, so the field is **D** | RULED; checked twice |
| N4 | `SeatRow::options` | an election's options are the roster it names; a poll's opening row and options have no family yet | RULED (election); open for polls; checked twice |
| N5 | `SeatRow::merge_duties` | a merge carries no duty seats: they fold; the accessor is removed | RULED; the text's support: the shapes table (a version naming several heads is open on the wire) |
| N6 | `SeatRow::says` on a landing | derived from the leaf: `landed` lands the change, `refused` is every other outcome; a tally's direction is recomputed from the cited rows | RULED; checked twice |
| N7 | `StandingRow::on` on an acceptance | the owner binding the acceptance carries in `refs.also.cites` (exactly one live owner binding of the grantee's key, at federation); not held: wait; withdrawn: it ends. One that cites no owner-binding, or two, or a row that is no binding, or one ended, is refused `acceptance_other_binding`; one naming no key or another key than the grantee's, `owner_binding_other_key`; one whose owner is not the acceptance's signer, `acceptance_not_by_owner` (the last two were `acceptance_other_binding` before 0.9.0) | TEXT (corrected: an earlier reading had the acceptance name no binding) |
| N8 | `RootBundle::names` | a settler names its other contested siblings under `refs.also.cites` | PROVISIONAL; checked twice |
| N9 | `RootBundle::settles` | a settler names the sibling that stands under `refs.target` | PROVISIONAL; checked twice |
| N10 | `SeatRow::head` on a room count's receipt | the count is read at each named act's own head; the receipt names no head | TEXT (CC 2.7.5); checked twice |

Wire-side notes, as the Constitution read them:

- `trust:accepts` names its bundle in `attached_head_digest`, outside `refs`, by design (CC 3.2 T4a); a holder adds
  it to the named set. It is ONE thing: the object id of the bundle the edge attaches on (TEXT; CC 2.1's "byte
  string of the roster record" wording is the error).
- `takedown_notice` names its content by `content_sha256`, by design: the notice reaches the establishing
  attestation, at the scope whose duty it was issued under; a steward purge names a selection, not a row.
- `membership:proposal`, `membership:resignation` and the two ballot rows have members in prose and no payload rule
  yet; `ranks` is a sequence of up to three identity references (M5; checked twice).

## Guessed mappings

Each was a mapping the text did not state plainly. The Constitution read each against the text at `d5d42bf`: the
status column cites it as TEXT, RULED or PROVISIONAL, or as the **kernel's choice** where it is how the crate
presents a wire row and the text leaves it to the reader.

| # | Field | The reading taken | Status |
|---|---|---|---|
| G1 | `Row::signer` | `kid`, the key that signed, as an identity reference; `cosigners()` likewise. The person is derived by the persons map (`seat::Persons`, from the self roster: a device key to its genesis key, a room key to its voice). `iss` MUST name the person the persons map gives; a mismatch is a door refusal. Required by the key view (`seat::voices_with` calls `key_end::counts_by(row, signer)`, keyed by `kid`) and by key-person's persons map, which reads the signer as the device key. The root lane reads `kid` too (`RootGrant::signer`, `RootGrant::signers`, `RootBundle::statements`): the root fold judges the key (a voice under a key a recovery retired is no voice, a holder is one voice across its keys, retired and spent keys are tracked by key), and the holder is resolved from the bundle's `holders` and cited key records, a holder's current key in the bundle in force. One signer everywhere. ADOPTING.md's private-room sentence reads: the voice is the person the persons map gives for the signing key. | TEXT: `iss` is the signer's identity, `kid` the signing key, and step 8 (CC 2.6.1.7) ties them: persons(`kid`) MUST equal `iss`, a mismatch a door refusal. Only key-life rules read `kid` itself; who-signed rules (standing, counts by person, `author`, "any key of that member") read persons(`kid`). The edges: in a private room persons(`kid`) is the voice, not the person; a node's row there has `iss` = `kid` (the node's room key); a recovery statement has `kid` the recovery key and `iss` the holder |
| G2 | `Row::signer` of a counted row | the `kid` of the verified statement with the least statement id; the other voices' `kid`s are `cosigners()`. Rules that set one signer apart (a window table over `others`, `author_apart`) read whichever voice is chosen. | kernel's choice: a counted row has voices and no signer in the text (TEXT-silent); the least statement id is presentation, and no rule may read `signer()` apart from `cosigners()` on a counted row; checked twice |
| G3 | `AudienceRow::scope` `addressed` | `addressed` is a row carrying a signed `for_key_id`; a row with no `cohort_scope` takes its family's placement rule | TEXT, and the guess was wrong: `addressed` is a row carrying a signed `for_key_id` (CC 6.1.9); a row with no `cohort_scope` takes its family's placement |
| G4 | a group id | the group object is the group id. 0.5.0 bridge: with one first version, `Obj::Row(that row id)`; a by-id reference resolves through `seat::group_of` only where exactly one founding row is held under the id, else `Undecided` naming the rival; a row naming a head is unaffected | TEXT: two first versions under one id wait as tips (CC 3.3.4). Residual (accepted for 0.5.0): the crate reads them as two groups that share an id, until the community test reads the id as the object, after the tag. See section 4; checked twice |
| G5 | the self roster | its object is its founding row (an `Offer` whose `obj()` is its own row id, scope `self`); a device key is seated by a counted `Offer` of scope `self` over it (`Conf::Group`, `self_roster_add`), evicted by the counted `Unseat` (`self_roster_evict`); never `Obj::Key(identity)`, never scope `key` (the voice roster's) | Corrected at the tag, read from the code (`seat.rs` 2723, 5025-5040, 6233); the earlier `Obj::Key(identity_key_id)` reading is withdrawn |
| G6 | `Record::at_old` | the rotation's own `asserted_at`, since the old key's statement is over the same payload | TEXT (derivable): one payload, one `asserted_at` |
| G7 | an acceptance of a proposal | `Accept`, `of()` `None`, `answers()` the proposal (`refs.answers`), `scope` the `role` or `member`, `obj` the group, which the widening names under `refs.also.cites`. The proposal is presented as `SeatKind::Proposal` (0.6; it was `Other`). A widening seats a key not active in the group only through such an acceptance: CC 3.1.3.2 Admission (1) to (5), `seat::widening_enabled` | TEXT: the acceptance answers the proposal (`refs.answers`), the widening cites the acceptance (`also.cites`) |
| G8 | `membership:decline` | a `Withdraw` of the row it answers (the crate's "declining an invitation" is a withdrawal of an offer never consented to) | kernel's choice, outcome-equal to the text: a decline ends the proposal for seating; in the text it is the key's answer, and an acceptance concurrent with it is contested, not retired; checked twice |
| G9 | `membership:resignation` | `SeatRow::resigns()` on a `Withdraw` with no `target()` (0.6; before it a PRESENTATION the store wrote as a `withdraws` of the member's own acceptance, which is retired): the Constitution RULED that a resignation names no target (it ends the member's stay at the head it names). The crate derives the target itself: every `member` or `agent` seat of the signer over `obj()` standing at the resignation's `head()`. Where no stay of that member stands at the named head, the resignation concludes nothing: it never reaches back to an earlier stay. A member's own end is PERSON-LEVEL in the room (#224, F4). A store MUST NOT write a target into the row | RULED (no target); the native shape is built in 0.6 |
| G10 | a counted `withdraws` | an `Unseat` of the target's seat (the model's holders' withdrawal is `unseat ... duty_withdraw`) | TEXT (derivable): a counted `withdraws` ends what its target is; `Unseat` only where the target is a seat's conferral (a grant's end is `GrantEnd`; a roster version or a licence is retired, unseating nobody); the text's support: the family model's `withdraws` sentence |
| G11 | the reader's acknowledgement | every row the reader signs naming a roster head is an `Ack` with `room()` that head's group | RULED (the heads ruling, H6), not yet in the text: the text states no row form for a reader's acknowledgement; checked twice |
| G12 | an election's id row (`of()` of a ballot, a decline, a seating) | the election's opening row (`ElectionOpen`), under `refs.answers` | RULED: the opening's row id is the election's id; the registry's `election id` member is the withdrawn close and is not presented (names ruled 2026-11-29; in the registry with the rc23 text; a store keeps the close shut until then) |
| G13 | the set an election seating names | each ballot, withdrawal and decline it counts, under `refs.also.cites` | TEXT: Part 8's `ballot:moderator_acceptance` rule; the registry's `ballot set digest` is the withdrawn close and is not presented (names ruled 2026-11-29; in the registry with the rc23 text; a store keeps the close shut until then) |
| G14 | `window:refused:v1` | a landing stating refused | TEXT: a `window:refused` row is a landing |
| G15 | a countersign | an eligible outside key's own voice on the act's row: a further statement over the act's payload (same payload, same row id) by the designated official or a review holder of the body `overseen_by` names. Present the act row with ALL its voices as `cosigners()`: do not strip the outside voice, and emit no separate view. The crate reads the countersign from the act's own signers; `SeatKind::Countersign` is removed (persist-gaps `da015c0`) | RULED: a countersign is a voice on the act's own row; the text's support, the policy row `affiliation_member_action`, whose voices travel on cosign. Native in the crate for 0.5.0 |
| G16 | `standing::Kind::Removal` | a `membership:removal` whose `sub` is the key | TEXT: `member` equals `sub` |
| G17 | scope `agent` | read from the seated key's `key:record` `identity_type` (contains `agent`); the widening itself carries no scope | TEXT (derivable): the record read is the one covering the admission's instant; checked twice |
| G18 | a `scope[]` with several tokens | the SEAT lane: one crate row per token, sharing ONE fate (the same row id, so one withdrawal or unseat ends all of them, and they stand together as one seat). The ROOT lane: a grant names one duty, and one with several duty tokens is not presentable in 0.5.0 (`root.rs` 220-226 keys grants by id; `graph.rs` 349-370 keeps the first row of a duplicate id) | TEXT for the seat lane: one conferral row is one seat with several scopes. A founding record's seats are per duty (one per `duty_holders` entry) |
| G19 | `official`, `overseen_by` | members of the affiliation's record named in prose (CC 4.4.3.12); `official`'s member name is not stated | TEXT for the names (`overseen_by`, one group id; `declared_cohort`; `licence_classes`; `designated_officials`), RULED for the place: payload members of the community record beside `consensus_protocol`; checked twice |
| G20 | `weights`, `need` of a weighted record | `weights` and `need` are payload members of the record | RULED: `weights` and `need`, whole numbers, payload members of the record beside `consensus_protocol`; checked twice |
| G21 | a quarantine release's `of()` | the same holder's `supersedes` of its own withhold, the withhold under `refs.target`; only that holder releases. The crate reads it by `SeatRow::target` (persist-gaps `da015c0`) | TEXT (Part 8's quarantine fold); the earlier `also.cites` ruling is REVERSED, and this map's original reading restored |
| G22 | a takedown's `of()` | the content row whose bytes hash to `content_sha256`; the notice names no row | TEXT: the notice reaches the establishing attestation the hash binds, at the scope its duty is over; a steward purge names a selection |
| G23 | a reconsideration's `of()` | the notice, under `refs.also.cites`; the ruling in `outcome` | RULED: the reconsideration names the notice under `refs.also.cites`, exactly one cite, and carries its ruling in `outcome`; checked twice; the crate reads it by `SeatRow::cites` |
| G24 | a lift's `content()` | the removal, under `refs.also.cites` | TEXT: the lift cites the act it lifts under `refs.also.cites`, exactly one cite; the crate reads it by `SeatRow::cites` |
| G25 | the key end views' signer | the `kid` of the statement, as an identity reference: the same as every view under G1 | TEXT (derivable): liveness, cover and lapse are of the key that signed; checked twice |
| G26 | `KeyEndRow::statement().1` | the key record of the `kid` whose window covers the statement's `asserted_at`, found by the store | TEXT (derivable): any held record of the key covering the instant covers it; checked twice |
| G27 | `AudienceRow::family` | label -70002 respelled as its registry pattern, on every row; the `dimension` less its version is a leaf, not a pattern to match | TEXT; checked twice |
| G28 | a re-binding's `on()` | a re-binding is not one row in 0.5.x: a node changes owner by a `withdraws` of the old binding by its owner, then a new first binding cosigned by the node's key; an owner binding's refs admit no `target` (only a head, for an affiliation) | RULED (the Constitution, 2026-11-29; it replaces the earlier reading that a re-binding names the old binding under `refs.target`); a re-signing at another scope ends nothing; the one-row form waits on CC |
| G29 | `RootBundle::sub_delegation` | every duty of the charter where `charter.scope` holds `sub_delegation` | TEXT (derivable): `sub_delegation` in `charter.scope`, per charter; whether the grant must also carry it is not yet stated; checked twice |
| G30 | `RootBundle::recovery` | the second element is the commitment digest, compared by equality, not the recovery key | TEXT: compared by equality, in constant time |
| G31 | `RootBundle::recovers` | the new key is the key of the holder's new signing-key record cited under `refs.also.cites` | TEXT: the new key is the cited record that is not the `kid`'s |
| G32 | `RootGrant::scope` | the room token of the grant's `scope`, split from the duty token; resolved through `seat::group_of` to the founding row's id (the seat lane's `Obj::Row` id); a grant whose room does not resolve is not presented, and a root seat's `false` is re-read when the grant or its room lands | TEXT, and the guess was wrong: the room is a token of the grant's `scope` (CC 3.2 T7), not `community_id`; the token's wire spelling is not yet stated |
| G33 | `KeyEndRow::roster_end` | a concluded eviction by the person's self roster, under its own count rule; never signed by the successor | RULED: it ends the key as a key of that person (no voice or standing; persons(`kid`) no longer gives that person, so `iss` = that person with that `kid` is a door refusal), not its liveness; `effective_at` and `revoked_at` are documentary; checked twice |
| G34 | `AudienceRow::follows` | the family's existing role (`custody` its content, `stream:head` its stream), else `refs.also.cites` (`duty` the permission); the ownership family is the owner binding itself and follows nothing (0.5.1) | RULED; no such reference is `follows_not_named`; checked twice |
| G35 | the voice-roster head on a voice-roster row (6.4) | an `identity:occurrence` or `identity:occurrence_revocation` of a voice names its roster head in `refs.head` and carries no `refs.also.voice`; every OTHER row of the room names its signer's roster head under `refs.also.voice` | RULED (2026-11-30: correct as built): "a row of the voice's own key roster names that head in `refs.head`, as a self-roster row does" (CC 2.6.1.11); `eviction-refs` / `eviction-proof` are closed maps with no `voice` role. The crate reads neither role apart: both are in `names()` |
| G36 | a further room key's own `key:record` (6.4) | signed by the new key, `iss` the voice, carrying `room`, `kem_xwing_pubkey` and its own `seat_commitment` to the voice's person; names NO voice head (the door's missing-voice-head check does not apply to a `key:record` row); HELD and unpresented (self-signed, covering the instant) until the occurrence that adds the key concludes, then admitted (a `registered` Offer over the key, and its `record()` in the key lane), founding nothing; cited by the occurrence under `refs.also.cites`, and left out of the occurrence's presented `names()` | RULED 2026-11-30, text owed. It replaces this map's earlier reading (the record presented before the add) |
| G37 | the new key's statement over the occurrence that seats it (6.4) | admitted by its role, the occurrence key (`second_signers` `occurrence_key_id`), on possession and coverage: `iss` the new key's own key reference, `kid` its thumbprint | RULED 2026-11-30, text owed (as the device ruling, section 8.2) |
| G38 | the occurrence's other members and its placement (6.4) | `device_class` the device's own class from the closed set, `agent` for an agent's key (the vectors write `phone` for a person's device, read by nothing); none of `encryption_pubkeys`, `room_binding_xwing_pubkey`, `transport_destination`, `dial_hints`, `hardware_attestation`; placed at the room's scope and group id (`cohort_scope` `community`, `community_id` the room) on the occurrence and on its revocation, never `self`; a room key's `key:record` carries `room` | RULED (2026-11-30): "a further room key is seated by an `identity:occurrence` placed in the room" (CC 3.1.3.2); the absent members follow from "either would tie it to an identity in public" (CC 3.1.3.2) |
| G39 | the eviction of a voice's first room key (6.4) | an `identity:occurrence_revocation` whose `identity_key_id` and `occurrence_key_id` are both the first key (the pair (voice, voice)), counted over the voice's other live keys | RULED (2026-11-30): as CC 3.3.6.4 states the genesis key's eviction, a voice's keys being "kept as the key roster of a self is kept" (CC 3.1.3.2). The crate reads it as an Unseat with `to` the first key (0.5.1, `seat.rs` 5306-5311) |
| G40 | an agent's or a node's room key record (6.4) | BY KIND: an AGENT's room key founds a voice of ONE key, counted in the room, that can never add another (any add under it concludes nothing); a NODE's room key founds nothing (a `registered` Offer naming `node`; owned by a member's room key through the in-room owner-binding, never counted) | RULED (2026-11-30), CORRECTING this map's earlier reading (that an agent's room key founds nothing): "an agent's voice seats no further key by its own count", a node's room key is "neither a voice nor a member" (CC 3.1.3.2). 0.5.2 does not refuse an add under an agent's voice: L-RK2, fixed in 0.5.3 |
| G41 | a room key's own end of its seat in its voice (6.4) | its own `withdraws` of its own `key:record` (or of the occurrence that seats it), signed by that key; for a first key that is the voice's only key, the voice then has no live key, and the room removes the empty voice by its count | RULED 2026-11-30, text owed (derived). Read for a first key in 0.5.2, for a further key in the release of lane-leaves (`KEY_IN_ROOM.md` 12); CC 3.1.3.2 says "Its seat in the voice is ended by the voice's own count or by the key's own withdrawal" and names no row |
| G42 | re-seating an ended room key in its voice (6.4) | never: scope `key` under a VOICE roster is final ("a room key whose seat has ended is not seated again … The person returns only under a new room key", CC 3.1.3.2); not so for a person's self roster (scope `self`) | RULED 2026-11-30, text owed. 0.5.2 does not read it: L-RK1, fixed in 0.5.3 |
| G43 | `RootBundle::holders`, `RootBundle::rotates` | `holders` on the wire is a set of identity references and the key of each is its cited key record (CC 2.6.1.11, "What a bundle carries and names"); the crate reads one KEY per holder, so the store presents the cited record's key, and presents one `rotates` pair for each identity reference whose cited record moves between the predecessor and the bundle outside a recovery (CC 2.6.1.11, "Which key a later bundle seats": routine rotation, the holder's statement under its current key its consent). The crate cannot see the identity reference: a store that presents a removal and an addition as `rotates`, or the reverse, moves the fold (0.5.2) | TEXT (derivable); the kernel's reading for 0.5.2, checked once |
