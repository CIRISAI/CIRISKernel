# Neutral case form

This is the form in which the kernel states a case for a signed test vector: who signs, what each row carries, in
what order the statements are minted and delivered, which crate function is asked and what it answers. It names
no bytes. A minter (CIRISVerify's `mint_cases.py`) reads a case forward, mints each statement under
[`WIRE_MAP.md`](WIRE_MAP.md), and carries the question and the expected answer through untouched. A store reads
the minted statements back through the same map and asks the crate.

The JSON schema is [`tests/vectors/schema.json`](tests/vectors/schema.json) (JSON Schema 2020-12). Every rule
below that the schema cannot state is marked **(prose)**; a minter checks it and refuses the case otherwise.

## A file

```json
{
  "form": "ciris-kernel-cases/1",
  "constitution": "CIRISConstitution rc24 e74fe24",
  "cases": [ ... ]
}
```

## A case

| Member | Required | What it is |
|---|---|---|
| `id` | yes | a unique id, dotted lower case (`seat.duty.conferral_on_non_member`) |
| `source` | yes | the model check and case it comes from: `{"check": "models/causal_kernel/check_duty_seats.py", "case": "<the case's own name>"}` |
| `keys` | yes | every key that signs, or that a row names, by local name (below) |
| `placement` | no | the groups the case names, by their founding inputs or a stated id (below) |
| `rows` | no | the rows, by local label (below) |
| `objects` | no | the signed objects that are not rows, by local label (below) |
| `statements` | yes | the statements in mint order (below) |
| `delivery_order` | no | the order the reader receives them, where it differs from mint order (below) |
| `reader` | yes | the identity or key that asks, and its anchor (below) |
| `questions` | yes | one or more questions, each with its expected answer (below) |

## Keys

A key is named once per case and used by name everywhere else.

```json
{"name": "A", "seed": 1, "identity": "A", "identity_type": ["user"], "kind": "genesis", "records": "minter_supplies"}
{"name": "A.phone", "seed": 11, "identity": "A", "identity_type": ["user"], "kind": "occurrence", "records": ["rec.A.phone"]}
{"name": "rk.a0", "seed": 21, "identity": "rk.a0", "identity_type": ["user"], "kind": "room", "room": "g", "records": ["rec.rk.a0"]}
```

| Member | What it is |
|---|---|
| `name` | the local name |
| `seed` | an integer `n` from 1 to 155. The convention (Verify's): key `n` has the ML-DSA-65 seed `[n; 32]` (the byte `n`, 32 times) and the Ed25519 seed `[n + 100; 32]`; its composite public key is the ML-DSA-65 public key (1952 bytes) then the Ed25519 public key (32 bytes). Two keys of one case never share a seed **(prose)**. |
| `identity` | the name of the key whose identity reference is this key's `iss`: the identity's genesis key; for a room key, the voice's first room key. A genesis key names itself. |
| `identity_type` | a set from `user`, `node`, `agent`, `accord_holder`, `pseudonym` (CC part 5's publication key; the pinned CDDL's `identity_type` is an open `[+ tstr]` set, so the value is on the wire). `user` or `accord_holder` never with `node` or `agent` (the text refuses the mix; a case testing that refusal is a door case, not a kernel case) |
| `kind` | how the key signs: `genesis` (as itself), `rotated` (a later key of the same identity, by a rotation record), `occurrence` (a device key bound by an `identity:occurrence`), `room` (a room key of a private room) |
| `room` | for `kind: room`, the group (a `placement` name) the key is made for |
| `scope` | the `cohort_scope` of the key's `key:record`, for Verify to copy verbatim onto the record it mints (`records: minter_supplies`): `federation` for a person, node, agent or accord-holder key; `community`, with `community_id` (`{"$group": room}`), for a room key (one with `room`). Absent only for a key the case's first genesis bundle names (a holder or a seat; the minted root's records stay unplaced, CC 2.6.1.11). A serve node's supplied binding occurrence (see `records`) is placed at `federation`. |
| `records` | the labels of the `key:record` rows (in `rows`) that make the key live, or `"minter_supplies"`: the minter mints one self-signed `key:record` with `asserted_at` `{"$ms": 0}` and, where the end rule requires `valid_until` (`node`, `agent`, not a room key), `valid_until` `{"$ms": 7776000000}` (90 days: a TEST CONSTANT of the vectors, not a rule; neither the text nor Verify sets a maximum term for a node or agent key record), or the key's `supplied_until` where it states one. Every row instant of a case falls inside the record of the key that signs it **(prose)**. A case whose answer reads a key's records lists them. A minter-supplied `key:record` carries `author` the key's identity reference and `sub` the key's own reference, and is signed by the key, `iss` its identity (Verify's minter convention). For an `accord_holder` key the supplied record carries MOCK custody (`attestation_evidence` under Verify's mock attestation root), and the reader's trust store is a case input (`reader.trust_store`). For a serve node a bundle seats, `minter_supplies` also covers its `identity:occurrence` binding (`identity_key_id` and `occurrence_key_id` the node, `device_class` `server`), and the minter fills the bundle's `refs.also.cites` with each supplied record and binding; a supplied serve-node binding carries the seat transport members Verify's genesis vectors use, and its `asserted_at` is 0 (Verify's minter convention). A `rotated` key's `records` lists its rotation record. |
| `supplied_until` | optional, `{"$ms": n}`: the `valid_until` of a minter-supplied record, in place of the 90-day constant |

## Placement

```json
"placement": {
  "groups": {
    "g": {"founding": {"group_kind": "community", "first_members": ["A", "B", "C"], "founded_at": {"$ms": 1000}, "nonce": {"$fill": {"byte": 7, "len": 32}}}},
    "h": {"id": "group-…"}
  }
}
```

A group is given by its founding inputs, from which the minter derives its id (`group-id-input`: `group_kind`,
`first_members` the identity references of the named keys as a set, `founded_at`, `nonce`), or by a stated `id`.
The founding inputs MUST equal the first `group:roster` version's members of the same names **(prose)**. A row
places itself by its own payload members (`cohort_scope`, `community_id`, `family_id`), written with
`{"$group": "g"}`.

**MLS on a roster version (0.6.20, CC M4).** Every `group:roster` version, the founding and each later one, carries `mls = {gen, suite}` in its payload; the neutral cases write `{"gen": 0, "suite": 77}` (the room's first group, the classical suite). The schema leaves payload members open, so it is unchanged.

**Placement (0.6.11).** Every row states `cohort_scope`, paired with its group id (`family_id` at `family`, `community_id`
at `community`), except an accord row (closed payload) and a row a genesis bundle names (the minted root's holder and seat
records and binding, which the minter supplies), and `kernel_vectors.py` asserts it. A `group:roster` is at its own group
(a family's at `family`, every other group's at `community`); a `key:record` at `federation`, a room key's record (it
carries `room`) at `community` in that room, a `key:revocation` as its key's record; an `act:ack` at the scope of the acts
it names; an `identity:occurrence` and its revocation where the rows its key signs must verify (`community` in a room,
`federation`, or `self` among the person's own devices); an owner binding at `self` (at `federation` only where a story
needs the node announced); a `key_grant:epoch` at `community` in its room; a `withdraws` as its target. A receipt placed
elsewhere than the act it names is kept and is no receipt of it (CC 2.7.5): the keyview case `key.view.final_by_ack_elsewhere`
presents it as no receipt, so x is final for no one.

## Rows

```json
"rows": {
  "md": {
    "row_type": "scores",
    "family": "membership:.stage",
    "dimension": "membership:widening:v1",
    "sub": {"$identity": "D"},
    "authorship": "counted",
    "payload": {
      "group_kind": "community",
      "group": {"$group": "g"},
      "member": {"$identity": "D"},
      "joined_at": {"$ms": 2000},
      "effective_at": {"$ms": 2000},
      "asserted_at": {"$ms": 2000}
    },
    "refs": {
      "head": {"label": "g", "id": "row"},
      "also": {"cites": [{"label": "acc.D", "id": "row"}]}
    }
  }
}
```

| Member | What it is |
|---|---|
| (the key) | the row's local label |
| `row_type` | `scores`, `delegates_to`, `supersedes`, `withdraws` or `recants` (label -70001) |
| `family` | the family id (label -70002), `.name` segments and all: `membership:.stage`, `key:record` |
| `dimension` | the full dimension string, leaf and version, where the family scores one; absent on a `withdraws`, a `recants`, a `group:roster`, a `key:record`. A segment naming a key or a group is written `{thumb:NAME}` (the bare thumbprint of key `NAME`) or `{group:NAME}`, which the minter fills. It MUST resolve to `family` **(prose)**. |
| (placeholders) | a text value or a map key may carry `{identity:NAME}` (the identity reference of key `NAME`), `{group:NAME}` (the group id of placement group `NAME`) or `{thumb:NAME}` (the bare thumbprint); the minter fills each. A charter's `recovery_commitments` is keyed `{identity:h1}`; a root grant's room is the scope token `{group:room}`, the bare group id (the token's spelling is not yet stated: G32) |
| `sub` | the CWT subject, one typed value: `{"$identity": "A"}`, `{"$key_ref": "A.phone"}`, `{"$group": "g"}`, or a text string (a lineage name, `canonical:sha256:…`) |
| `authorship` | `authored` or `counted`: which arm of the family's `authorship` cell the row is on |
| `author` | for `authored`, the key name whose identity is the payload's `author` (the minter writes `"author"` into the payload); absent for `counted` |
| `payload` | every payload member except `author`, `dimension` and `refs` (the minter writes those three from the members above and below), as typed values. `asserted_at` is required. A member the producer omits is absent, never null. |
| `refs` | the payload's `refs`, by role (below); absent where the row names nothing |

A row's statements are listed in `statements`; the row itself states no signer. A counted row has one statement
per voice; an authored row has the author's statement first and any second-consent statement after it.

### Typed values

JSON alone cannot tell bytes from text, an integer from a decimal, an instant from a count, or a set from a
sequence. Every payload value is one of:

| JSON | CBOR |
|---|---|
| a string | text |
| `true`, `false` | bool |
| an integer | an integer (a JSON number with a fraction or exponent is refused) |
| `{"$ms": n}` | an `ms-time`: POSIX milliseconds, an unsigned integer. Every instant is written so, and never "now". |
| `{"$bytes": "<hex>"}` | a byte string |
| `{"$fill": {"byte": b, "len": n}}` | `n` bytes each `b` (nonces, salts) |
| `{"$decimal": {"exponent": e, "mantissa": m}}` | tag 4, `[e, m]`, normalised (`e` negative, `m` not divisible by 10) |
| `{"$set": [ ... ]}` | an array the minter sorts by the bytewise order of each element's encoding, with no duplicate |
| `{"$seq": [ ... ]}` | an array in the order given |
| `{"$tuple": [ ... ]}` | an array whose positions the schema names, in the order given |
| a JSON object with no key beginning `$` | a map with text keys |
| `{"$identity": "A"}` | the identity reference (thumbprint URI) of key `A`'s identity |
| `{"$key_ref": "A.phone"}` | the identity reference of key `A.phone` itself |
| `{"$kid": "A.phone"}` | the 32-byte thumbprint of key `A.phone` |
| `{"$cose_key": "A.phone"}` | the composite public key of `A.phone`, as a `ceg-key` |
| `{"$group": "g"}` | the group id of placement group `g` |
| `{"$digest": {"label": "x", "id": "row"}}` | a `hash-digest` naming row or object `x` (`attached_head_digest`) |
| `{"$commitment": ["A.rec"]}` | a recovery commitment over the named keys |
| `{"$xwing_pubkey": {"seed": n}}` | the X-Wing public key (1216 bytes) of the 32-byte X-Wing secret key `[n; 32]`, by draft-connolly expansion (SHAKE-256 to the ML-KEM-768 and X25519 keys); Verify's minter convention (a room key's `kem_xwing_pubkey`, an occurrence's `room_binding_xwing_pubkey`) |
| `{"$seat_commitment": {"room": "g", "room_key": "rk.a0", "person": "A", "nonce": {"$fill": {"byte": 9, "len": 32}}}}` | the seat commitment over `["CEG-seat/2", room, room_key, person, nonce]`: the group, the room key's thumbprint, the person's identity reference, the nonce |

### refs

```json
"refs": {
  "head": {"label": "v2", "id": "row"},
  "further_heads": [{"label": "v2b", "id": "row"}],
  "prev": {"label": "m1", "id": "row"},
  "further_prev": [],
  "answers": {"label": "prop", "id": "row"},
  "target": {"label": "conf", "id": "row"},
  "trusted_through": [{"label": "m3", "id": "row"}],
  "also": {"ack": [], "cites": [], "under": [], "stands_on": [], "voice": []}
}
```

Each entry names a local label and which id is meant: `"row"` (the row id) or `"object"` (an object id).
`refs` never names a statement id. Each array is a set (the minter sorts it); `under`, `stands_on` and `voice`
hold exactly one; `trusted_through` at most 64; `ack` 1 to 256. An empty array or an empty `refs` is omitted,
never written.

## Objects

```json
"objects": {
  "b0": {
    "typ": "ceg-genesis-bundle/2",
    "author": null,
    "iat": 1,
    "payload": {
      "version": 1,
      "asserted_at": {"$ms": 1000},
      "family_key_id": "accord",
      "holders": {"$set": [{"$identity": "h1"}, {"$identity": "h2"}, {"$identity": "h3"}]},
      "serve_nodes": {"$set": [{"$identity": "n1"}]},
      "charter": {"recovery_commitments": {"…": "…"}, "scope": {"$set": ["infra:attest", "infra:serve"]}}
    },
    "refs": {"also": {"cites": [{"label": "rec.h1", "id": "row"}]}}
  }
}
```

| Member | What it is |
|---|---|
| `typ` | `ceg-genesis-bundle/2` or `ceg-revocation-snapshot/2` |
| `author` | `null`, or the key name whose identity is the payload's `author` (a snapshot) |
| `iat` | the seconds every statement's CWT `iat` carries; for a bundle, `floor(asserted_at / 1000)` unless an `iat_mismatch` fault says otherwise **(prose)** |
| `payload` | the members of the `typ`'s rule, `refs` apart |
| `refs` | as for a row (`prev` naming an object; `further_prev` on a join) |
| `sub` | optional, a snapshot's or a boot manifest's `sub`, written only where stated (a text string, or `{"$identity": "A"}`); never stated for a genesis bundle, whose `sub` the minter writes |

An object's signers are its statements in `statements`, one per holder. A genesis bundle's statements carry
the CWT claims `iss`, `sub`, the edition and `iat` (RULED by the Constitution from the signed trust root; the
`object-claims` rule of `manifests/signed_object_v2.cddl` and CC 2.6.1.11 are being amended to match, into -05):
the minter writes `sub` equal to the payload's `family_key_id`, and a mismatch is the verifier's refusal. The case
states no `sub` for a genesis bundle; the minter derives it.

**What Verify v23.7.0 checks on objects and receipts**, confirmed by the Constitution as TEXT.

| Object | Claims Verify checks |
|---|---|
| every object that is not a row | its CWT claims are a CLOSED set: `iss` (required), `-70003` = 2 (required), `iat` (optional, uint), `sub` (optional, text). Any other label is Invalid. TEXT |
| `ceg-genesis-bundle/2` | `sub` is required and MUST equal the payload's `family_key_id` (refusal `statement_sub_not_family`); TEXT |
| `ceg-revocation-snapshot/2`, `ceg-boot-manifest/2` | `sub` is admitted and unchecked. A snapshot SHOULD carry its author's identity reference, a boot manifest `build:<target>`: the minter writes the snapshot's author by default, and a boot manifest's only where the case states it (the object's `sub` member). TEXT |
| a COSE receipt (RFC 9942) | protected header `{1: alg, 395: vds = 1, 4: kid, 15: {1: iss, 2: sub, 6: iat}}`; `kid` the RFC 9679 thumbprint of the receipt key. The receipt's `sub` MUST equal the registered statement's own `sub` (both absent is equal). Its `iss` MUST be the charter's Transparency Service where receipts are counted for a head. `iat` is returned to the caller unchecked. TEXT |

No case of the first set carries a receipt, so the fault `receipt_sub_mismatch` is not yet in the closed list; it
is added with the first case that needs it. A `ceg-revocation-snapshot/2` is
mintable, but Verify has no verdict reader for it: its vectors check bytes and signatures only.

## Statements

The ordered list of statements, in mint order:

```json
"statements": [
  {"of": "g", "key": "A", "as": "self"},
  {"of": "g", "key": "B", "as": "self"},
  {"of": "md", "key": "A", "as": "self", "first_held_at": 5000},
  {"of": "md", "key": "B.phone", "as": "occurrence"},
  {"of": "b0", "key": "h1", "as": "self", "fault": {"kind": "bad_signature_half", "half": "ed25519"}}
]
```

| Member | What it is |
|---|---|
| `label` | optional; default `<of>/<key>`. Unique in the case. |
| `of` | the row or object label the statement signs |
| `key` | the signing key's name: its thumbprint is `kid`, its `identity`'s reference is `iss` |
| `as` | `self`, `rotated`, `occurrence` or `room`: the key's `kind` restated (`genesis` signs `as` `self`); a minter refuses a disagreement **(prose)** |
| `first_held_at` | optional, an integer ms: the instant the reader first held this statement. Absent: held from the start of the case. |
| `outside_record` | optional, `true`: the statement's instant lies outside every record of its key, as the case means it to; the minter skips the instant rule for it and carries the marker into its output, and the door answers that statement Waiting (no record covers it). Required where the statement lies outside every record; refused where it lies inside one **(prose)** |
| `fault` | optional, one deliberate fault from the closed list below |

**A rotation.** A rotation record (a `key:record` of the new key naming the old record under `refs.target`) has
two statements: the new key's (`as` its own kind, `rotated`) and the old key's (`as` the old key's own kind). The
new key's `records` lists the rotation record.

**Counted rows.** Each voice of a counted row (or object) is its own entry, all with the same `of`; they share
the payload and so the row id. The voices of a row are exactly its entries.

**Order.** The list is acyclic in list order: a row's or object's first statement comes after the first
statement of every label its `refs` (and its `$digest` values) name **(prose)**. Where a case tests out-of-order
arrival, `statements` is the mint order and `delivery_order` lists every statement label once, in the order the
reader receives them. With no `delivery_order`, delivery is mint order.

### Faults

Only these, each on one statement:

| `kind` | Members | What the minter does |
|---|---|---|
| `wrong_signer` | `key`: another key name | signs with that key's private key while `kid` and `iss` stay the statement's own key's; the row id and statement id are unchanged |
| `bad_signature_half` | `half`: `ml_dsa_65` or `ed25519` | signs correctly, then corrupts that half of the composite signature; the ids are unchanged |
| `missing_member` | `path`: a member path (`payload.dimension`, `payload.refs.head`) | mints the statement's payload without that member (the row id is then that of the reduced payload) |
| `unsorted_set` | `path`: a set's path (`payload.refs.also.cites`, `payload.trust_classes`) | writes that set in descending order instead of sorted |
| `second_encoding` | `path`, and `how`: `non_shortest_int`, `indefinite_length` or `unsorted_map_keys` | encodes that member a second way, so the bytes are not the deterministic encoding; the payload bytes change, so the row id is that of the altered bytes (as for `missing_member`) |
| `iat_mismatch` | `iat`: an integer | writes that CWT `iat` in place of `floor(asserted_at / 1000)` (on a row or an object statement) |

A faulted statement is one the door refuses or does not verify: the store presents no crate row (or no voice)
for it. The expected answer is the crate's over what remains.

## The reader

```json
"reader": {"identity": "A", "key": "A.phone", "anchor": {"bundle": {"label": "b0", "id": "object"}}}
"reader": {"identity": "N", "anchor": {"holders": ["h1", "h2", "h3"]}}
"reader": {"identity": null}
```

| Member | What it is |
|---|---|
| `identity` | the key name of the identity that asks (its own rows are its line), or `null` for a reader with no row of its own |
| `key` | optional: the key it asks under, where that matters |
| `anchor` | optional: a trust root anchor, by a bundle's object id (`bundle`) or by holder thumbprints (`holders`, key names) |
| (how a replay uses the anchor) | the anchor is a case input, never a row: a store's trust root is anchored out of band (CC 3.2 T4a). A replay gives the store, as the reader's root anchor, the object id the minter computed for the bundle `anchor.bundle` names (or the thumbprints of the keys `anchor.holders` names) BEFORE it offers the case's statements; the door then anchors that bundle and reads the others from it. A store that anchors only by configuration takes the anchor from the case, not from a statement |
| `trust_store` | optional: the attestation roots the reader trusts for a holder's custody (`{"attestation_roots": ["mock"]}` for Verify's mock root) |

A question may carry its own `reader`, which replaces the case's for that question.

## Questions

```json
"questions": [
  {
    "fn": "seat::Seats::holders",
    "subject": {"scope": "moderate", "obj": {"label": "g", "id": "row"}},
    "args": {"now": {"$ms": 9000}},
    "expected": ["A"]
  },
  {
    "fn": "seat::seat_rule",
    "subject": {"label": "cd", "id": "row"},
    "expected": {"undecided": {"names": {"label": "md", "id": "row"}}}
  }
]
```

| Member | What it is |
|---|---|
| `fn` | a public crate function or method, by its path under `ciris_kernel` (`seat::members_at`, `key_end::live`, `root::Root::in_force`) |
| `subject` | what it is asked of: a row or object (`label` and `id`), a key (`{"key": "D"}`), a statement (`{"statement": "md/A"}`), or the members the function takes (`scope`, `obj`, ...) with references in the same forms |
| `args` | further arguments, typed as payload values are (`now` is an `$ms`) |
| `reader` | optional: replaces the case's reader |
| `expected` | the expected answer, carried through untouched by the minter. Keys are written by key name, rows and objects by label. Where the answer is undecided, `{"undecided": {"names": <the row or object reference it waits on>}}`; where it is a refusal, `{"refused": "<reason token>"}`. |

## The first vector set

The cases the first set carries, one or more for each public function persist calls. Each comes from the named
model check and case; the vector restates its rows in the form above. The emitted files are listed below the table.

**What is emitted.** `tools/kernel_vectors.py` writes `tests/vectors/<set>.json`, and `--check` keeps each file from
drifting. For every case it takes the model check's own rows, writes them as wire rows by WIRE_MAP.md, reads the
neutral form alone back into the rows a store presents, and runs the model over them under every choice of a
counted row's presented signer (G2). The answer must equal the model's over the case's own rows, and the check's
stated expectation; a mismatch fails the tool. Every expected answer in a file is the model's, computed this way.

Before a file is written each case also passes the minter's prose rules, the instant rule, the founding inputs, and
the FAMILY check read from `data/family_model.json`, the one persist's door runs: each row's authorship is one its
family allows (a `withdraws` takes its target's family, so no authored `withdraws` of a counted `group:roster`), and on
an authored row every statement is under the author's identity (`iss` = `author`) or is the key of a second-signer
role the family names (an occurrence's `occurrence_key_id`, an owner binding's bound node `sub`, a rotation's
predecessor). A node or agent `key:record` states `valid_until` unless it carries `room`.

- `author` is an identity reference: a key of a person's self roster (a device, or a key the roster added) signs
  under the PERSON's identity, `iss` the person and `kid` the key, and a rotated key under its first key's identity.
  An occurrence's voices are the identity's own (the author and the counted keys of that identity's self roster)
  plus the occurrence key's own statement. An `identity:occurrence` (and its revocation) writes `occurrence_key_id`
  and `sub` as the device's OWN reference, `{"$key_ref": "k2"}` (`$identity` of a device is its person's); the
  occurrence key's statement over its own occurrence carries `iss` = its own key reference and is admitted by its
  role (possession; CC 2.6.1.7 way (a), CC 3.3.6.4), and the minter writes that `iss`. Only an occurrence naming the
  genesis key itself (the canonical-1 shape) writes `$identity` for both. A `key:revocation` writes its `sub` as
  the revoked key's OWN reference, `{"$key_ref": "p1b"}`, in every set (CC 2.4.1.1), and is signed by that key
  alone: `$identity` of a device or a further room key resolves to its person or voice, so it would revoke the
  person's key (the fault fixed in `persons.keys_device_revoked`, row `brv`; a pre-write check refuses it). The crate's signer of an authored row is the kid of the author's
  statement (the genesis key where it signs).
- A member leaves by `membership:resignation:v1`, signed by the leaving member alone and naming no target, a founder
  included (15, 16: `wc`); `refs.head` is the newest counted change it acts from. The store presents it as the
  withdrawal of the member's own acceptance of the stay standing there, or of the founding record for a founder.

| Set | Cases | Status |
|---|---|---|
| `seats` | 1, 2, 11, 12, 14, 15, 16 | emitted as the cases stand |
| `seats` | 3, 4, 5, 6, 7 | REPLACED (`seat.duty.r3_…` to `r7_…`): the cases are written over a founding row of scope `duty` with no `duty_holders` map, the older presentation, and a `group:roster` first version has no scope. Each replacement is the same situation over `check_duty_seats.py`'s F3 founding record (a `duty_holders` map). Its expected answers are the model's over those rows, and they equal the old cases' answers |
| `seats` | 8, 9, 10 | REPLACED (`seat.root.r8_grant_seats_grantee`, `r9_hop_not_accepted`, `r10_depth_cap`): the old cases stand the accord as a seat row of scope `holder` and are concluded by fiat. Each replacement is the same situation as a chain from a root grant (`check_delegation.py`'s `ROOT_CASES`), re-cut at 0.6.12 so that the seat lane reads a root grant's acceptance through the standing reading: the grant `gA` names a NODE key `nA` (`identity_type` node), `nA` has an owner-binding (`ownership:responsible_party:node:v1`, author `uA`, sub `nA`, `cohort_scope` `federation`), and the owner's `membership:acceptance:v1` (author `uA`, sub `nA`, `refs.answers` the grant, `refs.also.cites` the binding, `federation`) seats `nA`. Onward hops are signed by the seat holder `nA`; each case's questions ask `nA` where they asked `uA`, the answers unchanged. Two negative cases sit beside r8: `seat.root.r8_acceptance_by_grantee_not_seated` (the same grant, the acceptance authored by `nA` itself: `acceptance_by_grantee`, `nA` is not seated) and `seat.root.r8_person_grantee_not_seated` (a grant naming a bare person key, accepted by that key: `grantee_has_no_owner`, not seated) |
| `seats` | 13 | emitted (`seat.private.removed_room_key_not_reseated`) under the private-room rulings: each room key is a one-key voice, named by its first (and only) room key's identity reference; each voice's seat commitment names a distinct test person's identity reference, given in the case; no binding is exchanged, and no answer in this case reads one. Each room key's `key:record` (with `room`, `kem_xwing_pubkey` and `seat_commitment`) is a row of the case; the founding record carries `refs.also.voice` (the proposer's key record) and `refs.also.cites` (each founding key's record), and every later row its proposing voice's head |
| `keyview` | 31, 32, 35, 36, 71, 72 (two readers), 73 (and `final_by_ack_elsewhere`), 74 (N2a, N2b) | emitted; notes below |
| `keyview` | 33 | NOT EMITTED: P3b is a property over generated worlds (compaction keeps a dead key's row a live row names), with no single case to restate; it waits for a chosen instance |
| `keyview` | 34 | NOT EMITTED, STOPPED: T2 ("live when first held") is a candidate reading in `check_key_end.py`'s time section, not the model's rule; the crate's `key_end::live` reads `now` |
| `persons` | 26, 27, 30, 75 to 78 (75 with the revoke-all twin) | emitted; notes below |
| `persons` | 83, 84 (0.19.0) | emitted; notes below |
| `persons` | 28 | NOT EMITTED: a key seated in two self rosters has two persons, so persons(`kid`) is none and its statements have no `iss` the door accepts (G1); no faithful wire form |
| `persons` | 78, the one-row re-binding | WAITS ON CC: an owner binding's refs admit no `target`; restated in the two-row form above |
| `persons` | 29 | moved to the voices set |
| `voices` | 29, 79 (three cases), 80, 81, 82 (shape only) | emitted; notes below. Not emitted: `check_key_person.py`'s three 0.5.1 `COUNT_CASES` over a room seating three voices (they need a private room's widening of a room key: its proposal naming the room key, its acceptance under it, the binding held before the seat), the second 0.5.1 `CASES` entry (the same world as 80, whose questions already ask `person_at` of `v2`), and the `PERSON_KEYS_CASES` entry at scope `self` (a self roster, the persons set's shape) |
| — | 17 to 25, 37 to 70 | not yet emitted |

**The key-view set.** Each case's conclusion is the three passes of WIRE_MAP.md 8.1: pass 1 over the key lane, pass 2
(no key view) for the counts final by acknowledgement, pass 3 the seat lane with the key view. `seat::conclude` names
pass 3's answer for row `x`; `seat::final_by_ack` names pass 2's finals; `key_end::conclude_rule` and
`key_end::successor` (31, 32) are pass 1 alone. Instants are the model's times x 1000 ms. The model's receipts are
`act:ack:v1` rows. The model's cover record is not named on the wire: it is dropped, and no answer moved.

- `revoked_after`: the model's `ra = 0` (the thief's wipe, 71) is `revoked_after` `{"$ms": 0}`, and every revocation
  of this set states one (an absent member is revoke-all on the wire, never an end by past; `revocation_shape`
  refuses it). 71 is the only `0`.
- Voices (35, 36): `seat::voices_with` is asked with the admitted key's own voice left out. On the wire the joiner's
  consent is its `membership:acceptance:v1`, not a statement of the widening, so the joiner is a voice of the
  acceptance and not of `x`; both sides of the check leave it out.
- 31 (`key.end.rotation_at_old_end`): the old key's statement on the rotation sits at its record's end, outside it;
  that is the case, and the statement carries `"outside_record": true`.
- 32 is an instance of P5b: the boundary world "a rotation one instant before the old record's end" with the old
  key's statement left out. G.2's "a rotation under one iss" is 31b: B is a `rotated` key of identity A, both
  statements under A's `iss`, and `key_end::successor` of A is B.
- Self rosters (74): a founding Offer whose object is its own row id, scope `self` (the genesis key's `key:record`);
  adds are `identity:occurrence` rows, evictions `identity:occurrence_revocation` rows, both counted.
  The founding row's wire source is the genesis key's first `key:record`. A STORE presents the genesis key's first
  key:record as ONE crate row with both shapes; this tool's back-check splits it into two model rows only because the
  reference model has no one-row form; the one-row presentation is pinned by the crate's own case,
  tests/founding_record.rs (0.5.1). No answer of the set names the split's second id (`<label>#rec`).
- Instants: every wire row states one. A model row with no `at` is written `asserted_at` `{"$ms": 0}` and presented
  back with instant 0 (not as a row stating none); the answers are the same under that reading, which the check
  runs. A case whose answer needs a row that states NO instant (the crate's "judged by its past alone") has no wire
  form and is a crate-replay matter: no vector restates one.

**The persons set.** Pass 3's set (WIRE_MAP.md 8.2): the rows handed to `seat::person_at`, `person_keys`,
`nodes_of` and `Seats::owner` are the seat lane's. Every key of a case has its own `key:record` as a row of the case
(none is minter-supplied), so a store sees each record. The founding row of a self roster is the genesis key's FIRST
`key:record` (a key whose `iss` is its own identity, with no earlier record of that key in its past), for an
identity of type user; an agent's or node's first record is a `registered` Offer over the key, carrying its identity
type (what `seat::registered_agents` reads), and founds nothing. No `registered` Offer is presented for a user's
founding record; a renewal of the genesis key names that record and is a `registered` Offer.
A STORE presents the genesis key's first key:record as ONE crate row with both shapes; this tool's back-check splits
it into two model rows only because the reference model has no one-row form; the one-row presentation is pinned by
the crate's own case, tests/founding_record.rs (0.5.1). The persons set's back-check reads the seat lane alone, so it
presents only the founding Offer (no `<label>#rec` row), and no answer names a second id.

- Every genesis key's first record founds its roster, so the keys the model gives no roster (the asker `x`, the
  joiner `z`, the owners and nodes) have one on the wire. The questions ask about the world's own keys and persons,
  and every answer is the same over both (the back-check runs it).
- A device key's own `key:record` (its first, an occurrence key's) is a row the model's world lacks; it is presented
  as a `registered` Offer over the key, and no answer moves.
- The row asked at (`at`) is the asker's `act:ack:v1` of the rows the model's probe names, presented as Other.
- An `identity:occurrence` names the roster's newest head in `refs.head` (the genesis key's own record for the first
  addition), as the model's addition does; it carries `device_class`, which no reading takes, and no seat commitment
  (that is a room key's). Its statements are the counting keys' and the added device's.
- 77 (`persons.occurrence_of_itself`): the canonical-1 shape, an occurrence whose `occurrence_key_id` is its
  `identity_key_id`, one statement by that key, `refs.head` its own record. Presented as Other: it seats nothing,
  and `person_at` of the key is the key and `person_keys` the key alone, as without it.
- 76 (`persons.keys_agent_key_named`, `persons.keys_agent_key_unnamed`): an agent's key added to p1's roster, its own record `agrec` registering `agent`. They
  replace `persons.keys_agent_key`, which was out of date from 0.18.0. A key's kind on a list is read at the row that adds it (`KEY_KIND.md` 5c): the add that
  names the agent's record gives a machine's place, and the key is none of p1's live keys (three keys); the add that names none of it gives a person's place,
  whatever record of the key is held (four keys). An agent is its own identity (owned by a person through an owner binding), and a producer puts its key on nobody's
  list. Its key is minted kind `genesis` with itself as identity, and `agrec` is signed under its own `iss`. On the add (`aag`) its statement is the occurrence
  key's possession statement, admitted by role. `agrec` is PRESENTED as a `registered` Offer naming `agent` (an agent key's first record founds no self roster),
  and the add presents it among the rows it names.
- 83 (`persons.removed_by_a_list_that_never_had_it`): o1 owns the node n1, and beside that the list of another person, p3 with p3b, removes o1's key by its own count. "The
  roster that seats it revokes it by its count" (CC 2.4.1.1), and this list never had it, so n1 is o1's as before. Up to 0.18.0 the crate answered nobody.
- 84 (`persons.every_device_replaced`): p1 bound the node n1; then p1's list removes p1's first key, adds p1e, and removes p1b. p1e is the one key left, and n1 is p1's. Up to
  0.18.0 the crate answered nobody, since a key added after a removal was not among the keys the person ever had.
- 78: the owner binding of two statements (the node's and the owner's over one payload). Each asks `nodes_of` and
  `Seats::owner` of every bound node. A re-binding is not one row in 0.5.x (ruled): a node changes owner by a
  `withdraws` of the old binding by its owner, then a new first binding cosigned by the node's key, naming nothing.
  `persons.nodes_rebound_*` restate the model's one-row re-binding ("a re-binding of n1 to o2 … n1 is o2's", "and no
  longer o1's") in that two-row form, with the model's answers over it equal to the one-row case's: owner(n1) = o2,
  nodes_of(o2) = [n1], nodes_of(o1) = [n2]. The one-row re-binding itself waits on CC.
- Instants and revocations. Every row of a persons world carries a strictly later `asserted_at` than the row emitted
  before it (a running clock, 1000 ms a step, in the causal order the case lists its rows), except that a device's
  own `key:record` is emitted AFTER the `identity:occurrence` that admits the device and takes that occurrence's
  instant (the device signs the occurrence, so its record must already cover that statement; at the record's
  instant the door finds the key the person's). A key's self-ended
  `registered` unseat is a `key:revocation` whose `revoked_after` is its own `asserted_at`, after every row of its
  past: an end by PAST, as the model's unseat is. It must not omit `revoked_after`: on the wire an absent
  `revoked_after` is revoke-all (CC 2.4.1.1, "a claim signed by K is valid iff its `asserted_at` precedes
  `K.revoked_after`"), which voids every signature of the key, those in its past included. Before 0.6 this set wrote
  every instant 0 and no `revoked_after`, so a reader applying the rule voided p1b's statement on `a1c` in
  `persons.keys_device_revoked` and answered `[p1]`, not the model's `[p1, p1c]`.
- `persons.keys_device_revoked_all` (75) is the twin: the same rows with `brv` written with NO `revoked_after`, so
  p1b's statement on `a1c` is void and p1c's seat with it: `[p1]`. The person model's unseat is an end by past and
  cannot say revoke-all, so the expected answer is the key-view model's (`check_key_view.py`: `key_end.counts_by`
  over a key-lane `revoke` with `ra` 0 for the same row, every seat row given an instant after 0), computed in
  `ps_keyview_keys`; the back-check runs that reading over the world's rows and the presented rows. The crate's
  own `person_keys` over the seat lane alone answers `[p1, p1c]` for it (no key view): the case is the wire reader's.
  A pre-write check (`revocation_shape`) refuses a `key:revocation` with no `revoked_after` unless the case says
  revoke-all, and a by-past one whose `revoked_after` is 0, differs from its own `asserted_at`, or is not after
  every instant of a row of its past that the key signed.

**The voices set.** A voice's roster of room keys at scope `key` (WIRE_MAP.md 6.4; the crate's
`key_person.json` cases at scope `key`). Pass 3's set, as for the persons set; the back-check is the persons set's,
with `ps_present` reading a room key's first record (carrying `room`, the key its own identity) as its voice
roster's founding at scope `key`, and the occurrence and the eviction over it at scope `key`.

- Every key is a room key (`kind` `room`) of one private room, `room` (a placement group: a `group:roster` first
  version with `membership` `private`, founded by every voice's first key before any further key is added; its
  `refs.also.voice` the proposer's head and `refs.also.cites` each founding key's record). The model's worlds have no
  room; the tool adds it, and every answer is the same over both (the back-check runs it).
- A voice's first key's `key:record` founds its roster: `room`, `kem_xwing_pubkey` (`$xwing_pubkey`) and
  `seat_commitment` (`$seat_commitment`, the person `person.<voice>`, a minter-supplied genesis key that signs nothing),
  signed as itself. A further key's `key:record` carries the same three members, its commitment to the same person and
  a nonce of its own, `iss` the voice (its key's `identity` is the voice), and names no voice head (WIRE_MAP G36,
  ruled 2026-11-30, text owed). A store HOLDS it unpresented until the add that cites it concludes, then admits it:
  the back-check reads both states (records held, the adds presented without them among their names; and records
  admitted as `registered` Offers), and every answer is the same.
- An addition is an `identity:occurrence`: `author` and `identity_key_id` the voice, `occurrence_key_id` and `sub` the
  new key's own reference, `device_class` the device's own class (`phone` here; `agent` for an agent's key; G38,
  ruled), `cohort_scope` `community` and `community_id` the room (never `self`; G38, ruled); `refs.head` the roster
  head (the first key's record for the first addition), `refs.also.cites` the new key's held record (CC 3.1.3.2), and
  no `refs.also.voice` (G35, ruled). Its statements are the counting keys' (`iss` the voice) and the new key's own,
  admitted by its role (`iss` its own key reference, `kid` its thumbprint; G37, ruled 2026-11-30, text owed).
- 81 (`voices.room_resignation`): a room founded by two one-key voices, `v1` and `w1`; `v1`'s voice adds `v2`; then
  the voice resigns: `membership:resignation:v1` signed under its first room key `v1` (`author`, `member`, `sub` the
  voice), `refs.head` the room's founding record (the head the leaver read), `refs.also.voice` its voice head (`av2`),
  no target. Presented by G9's bridge as the withdrawal of the voice's founding seat; `Seats::holders` of `member` is
  `w1`. A resignation under the further key `v2` is NOT emitted: the 0.5.x crate and the model read it as concluding
  nothing (the withdrawing key must be one the target seats): limit L-RK5 of 0.5.2, fixed in 0.5.3 (WIRE_MAP.md 6.4).
- 82 (`voices.room_key_grant`): SHAPE ONLY (no crate view reads a key grant; the seat lane reads it as Other, and the
  questions only show it moves nothing): `key_grant:epoch:v1` signed by `v1`'s further room key `v2`, `author` the
  voice, `sub` the recipient room key `w1` (`$key_ref`), `minter` `v2`'s own reference, `community` the room, `epoch`
  1, `wrap_algorithm` `xwing_hpke_aes256_gcm_hkdf_sha256`, `wrapped_dek` `{"$room_wrap": {"seed": <the recipient's
  $xwing_pubkey seed>, "dek": 32 bytes, "eseed": 64 bytes}}` (Verify's minter makes the wrap); `refs.head` the
  room's roster head the minter held (CC 2.7.8: "each write and each mint names the head of the membership rows the
  writer held"; in an identity room `refs.head` alone) and `refs.also.voice` the minter's voice head, nothing else.
  `voice_door` checks both shapes before write. A content row (`chat:*`, `file:*`) names `refs.head` by the same
  sentence; no set holds one yet.
- No case here is an agent's voice, a node's room key, a key's own withdrawal or a re-seat after an end: the model
  answers each of those as the 0.5.1 crate does, not as the 2026-11-30 rulings (WIRE_MAP.md 6.4: L-RK1, L-RK2 and
  L-RK4 are limits of private rooms in 0.5.2, fixed in 0.5.3), so a case would pin the limit. In case 13 (`seats`) the agent's room key `AG` is now read back as the
  founding of a voice of one key (G40, ruled); no answer moves.
- An eviction is a counted `identity:occurrence_revocation` placed in the room, its proof under `refs.also.cites`
  (each signer's key record and, where the key is bound by an occurrence, the occurrence), and no `refs.also.voice`
  (`eviction-refs` is a closed map). The eviction of the first key is the pair (voice, voice) (G39).
- The row asked at (`at`) is the asker's `act:ack:v1` under a room key of its own one-key voice, a member of the room,
  naming under `refs.also.voice` its own record.
- `voice_door` checks, before write, the room's door on the rows alone: every statement under a room key of the room;
  a room key's record carrying `room`, `kem_xwing_pubkey` and `seat_commitment` and no `valid_until`; a voice-roster
  row naming its head in `refs.head`, and an occurrence citing its new key's record; every other row exactly one
  `refs.also.voice`.
- What the tool cannot mint: the X-Wing public keys, the seat commitments, the composite keys and every signature are
  markers the minter fills (`$xwing_pubkey`, `$seat_commitment`, `$cose_key`); no X-Wing or composite-signature code
  is in this repository, and no answer of the set reads those bytes.

Case 14 is `check_acts.py`'s `DISSOLVED` entry "a concluded dissolution" (a counted record version carrying
`dissolved_at`), of the three that `acts.json`'s `dissolved` list holds.

| # | Function | Case | From |
|---|---|---|---|
| 1 | `seat::Seats::holders`, `seat_rule` | three founders, a `duty_holders` map: each signer a member, the map's duties held | `check_duty_seats.py`: "three founders: each listed signer a member; A holds moderate and review, B moderate, C no duty" |
| 2 | `seat::Seats::holders` | one founder, no map: `member`, `moderate` and every declared duty | `check_duty_seats.py`: "one founder" |
| 3 | `seat::seat_rule` | a duty conferral on a key that is not a member seats nobody | `check_duty_seats.py`: "a conferral on a key that is not a member seats nobody" |
| 4 | `seat::seat_rule` (`delivery_order`) | the widening delivered after the conferral and its acceptance: the seat stands | `check_duty_seats.py`: "the widening lands after the conferral and its acceptance: the seat stands with no further row" |
| 5 | `seat::Seats::holders` | a resignation ends the member's duty seats | `check_duty_seats.py`: "a member's resignation ends its duty seats, with no withdrawal of each offer" |
| 6 | `seat::Seats::holders` | a counted removal ends them | `check_duty_seats.py`: "a counted removal from the roster ends them" |
| 7 | `seat::Seats::holders` | no revival after re-admission | `check_duty_seats.py`: "no revival: admitted again after its resignation, the key is a member and the old conferral does not seat it" |
| 8 | `seat::Seats::stands` | the counted grant seats its grantee | `check_delegation.py`: "the counted grant seats its grantee" |
| 9 | `seat::Seats::stands` | two consents: a hop the delegate has not accepted | `check_delegation.py`: "two consents: a hop the delegate has not accepted" |
| 10 | `seat::Seats::stands` | the depth cap | `check_delegation.py`: "depth: the link after the cap does not" |
| 11 | `seat::Seats::roster`, `count_members` | an agent seated: on the roster, no member | `check_agent_seat.py`: "an agent seated: on the roster, no member" |
| 12 | `seat::met` | an agent's signature is no voice | `check_agent_seat.py`: "three persons and an agent: one person and the agent sign an admission, one voice of three, and nothing is admitted" |
| 13 | `seat::seat_rule` | a private room's removed room key is not seated again | `check_room_keys.py`: "private: the room's count removes q, and an admission of the same room key with the removal in its past concludes …" |
| 14 | `seat::Seats::dissolved` | a dissolved group | `tests/fixtures/acts.json`, `dissolved` |
| 15 | `seat::members_at`, `met` | a re-admitted member is a voice | `check_readmit.py`: "a re-admitted member is a voice: of six, X admitted by A, B, C and D (4 of 6) is seated" |
| 16 | `seat::members_at`, `met` | a leaver is out of the base | `check_readmit.py`: "without the re-admission, the leaver is out of the base: of four, X admitted by A and B (2 of the 3 left) is seated" |
| 17 | `seat::seat_rule` (heads ruling) | a version beside the acknowledged one | `check_count_heads.py`: "a version extends the founding version with the acknowledged one in its past: a sibling of it, not behind …" |
| 18 | `seat::Seats::tips`, `tips_fold` | a leaving concurrent with a version: tips wait | `check_rosters.py`: "D's leaving concurrent with v2" |
| 19 | `seat::seat_rule` | a lone holder confers a declared duty alone | `check_rosters.py`: "one of two holders seats a declared duty alone" |
| 20 | `seat::seat_rule` (recall) | the recall's floor | `check_recall.py`: "three members: one other does not" |
| 21 | `seat::merge_concludes` (roster-merge) | a merge read for each side | `check_roster_merge.py`: "the halves met: R1 reads its own side (x2 void for it)" |
| 22 | `seat::merge_concludes` | a merge dropping a member never removed concludes nothing | `check_roster_merge.py`: "the content is fixed: a merge dropping L (never removed) concludes nothing" |
| 23 | `seat::seat_rule`, `seat::election_closed` | an election: three of five rank C first | `check_election.py`: "the count: three of five rank C first, C is seated" |
| 24 | `seat::seat_rule` | a seating with the seated moderator in its past | `check_election.py`: "C2: a seating with the seated moderator in its past concludes nothing …" |
| 25 | `ranked::ranked` | no majority, a tie for weakest | `check_ranked.py`: "A 5, B 3, C 1, D 1 of ten: no majority, and C and D, each holding a ballot, tie for weakest: nobody" |
| 26 | `seat::person_at` (key-person) | the first key of a self roster | `check_key_person.py`: "the first key of a self roster, at a row naming the roster" |
| 27 | `seat::person_at` | an evicted key: no person | `check_key_person.py`: "the third key evicted by the roster's count, at a row naming the eviction: no person" |
| 28 | `seat::person_at` | a key of two self rosters: none | `check_key_person.py`: "a key seated in two self rosters: two persons is none" |
| 29 | `seat::person_at`, `person_keys` | a room key's person is its voice (the voices set) | `check_key_person.py`: "a room key of a voice: the voice is its person" |
| 30 | `seat::persons_of`, `met` | a device key speaks for its person | `check_key_person.py`: "a person's device key speaks for its person: met" |
| 31 | `key_end::well_formed`, `conclude_rule` | a rotation at the old record's end | `check_key_end.py`: "a rotation whose old-key instant is the old record's end" |
| 32 | `key_end::conclude_rule` | a rotation without the old key's signature | `check_key_end.py`: "P5b a rotation without the old key's signature is not kept" |
| 33 | `key_end::retained` | a dead key's row a live row names | `check_key_end.py`: "P3b compacting keeps a dead key's row that a live row names" |
| 34 | `key_end::live` (`first_held_at`) | a renewal held before the record's end | `check_key_end.py`: "T2 live when first held: the renewal counts only if this node held it before the record's end" |
| 35 | `key_end::counts_by` (key-end-retained) | an expired key's in-time vote counts | `check_key_view.py`: "an expired key's in-time vote: E's record ends at 4, x signed at 3 under it (no end row): E counts" |
| 36 | `key_end::counts_by`, `seat::met` | a cosigner's self-revocation drops its voice | `check_key_view.py`: "a cosigned row: C, one cosigner, revoked itself after 2 (naming nothing); x signed at 3: C's voice drops, …" |
| 75 | `seat::person_keys` | a person's live keys: devices, an eviction, a revocation | `check_key_person.py` `PERSON_KEYS_CASES`: "a person with two live devices and one evicted …", "a device that revoked itself is no live key", "a person whose genesis key revoked itself in the seat lane keeps its devices" |
| 76 | `seat::person_keys` | an agent's key in a person's roster is none of its keys | built from `check_key_person.py`'s row builders (`PKW`, `add`, an agent registration) |
| 77 | `seat::person_at`, `person_keys` | an occurrence naming the genesis key itself seats nothing | built from `check_key_person.py`'s row builders (the canonical-1 shape) |
| 78 | `seat::nodes_of`, `Seats::owner` | two bound nodes; a change of owner (withdraws, then a new binding); two live owners | `check_key_person.py` `NODES_CASES`; the change of owner restated in two rows from its builders |
| 79 | `seat::person_keys` | a voice's roster at scope `key`: its first room key and two added; the first key evicted (no live key of it); a later key evicted | `check_key_person.py` `PERSON_KEYS_CASES`: the three "0.5.1 a voice's …" entries at scope `key` (the crate's `key_person.json` `person_keys`) |
| 80 | `seat::person_at`, `person_keys` | a voice's evicted first room key is no voice of it; its other keys speak for it | `check_key_person.py` `CASES`: "0.5.1 a voice's evicted first room key, at a row naming the eviction: no voice" |
| 81 | `seat::Seats::holders`, `person_keys` | a voice resigns from a private room under its first room key: the other voice is the room's member | built from `check_key_person.py`'s row builders and `seat.py`'s `withdraw` (the G9 bridge) |
| 82 | `seat::person_keys` (shape only) | a key grant (`key_grant:epoch:v1`) to a room key, sealed by a voice's further room key: moves nothing | built from `check_key_person.py`'s row builders; the grant is Other to the seat lane |
| 37 | `root::Root::grant` | a grant's count short | `check_root.py`: "the grant's count is short: h1 alone of three" |
| 38 | `root::Root::grant` | a grant by removed holders | `check_root.py`: "G4: a grant by removed holders h1 and h2 naming b0, the reader at b2: no voices in force, refused" |
| 39 | `root::Root::grant` | charters differ, both carrying the duty | `check_root.py`: "charters differ, both carrying the duty: h1, h2 and h4 on s1 resolve" |
| 40 | `root::Root::in_force`, `fold` | two successors with one charter fold | `tests/fixtures/root_reader.json`: "fold: two successors with the same charter fold: …" |
| 41 | `root::Root::in_force` | a forked join | `tests/fixtures/root_reader.json`: "join: a forked join: two joins of s1 and s2 under different charters are contested: …" |
| 42 | `root::Root::halt_in_force` | a halt counts nobody | `tests/fixtures/root.json`: "attack: a halt counts nobody: h1's halt at b0 still halts for that reader …" |
| 43 | `seat::recovery_verdict` | a stalled room's recovery, read over the founders | `check_root.py`: "stalled is read over the founders, whatever scope the widening states: live, counted `member`" |
| 44 | `trust_rows::read_licence` (charter) | the reader's own edge to a key authority | `check_trust_rows.py`: "the reader's own edge to a key authority, its licence signed by it" |
| 45 | `trust_rows::edges_of` | a roster key's seat not in the edge's past | `check_trust_rows.py`: "(a) the roster key's seat not in the edge's past: not the reader's" |
| 46 | `trust_rows::edges_of` (`unsorted_set` fault) | `trust_classes` not sorted | `check_trust_rows.py`: "trust_classes not sorted: refused" |
| 47 | `trust::reaches` | a cycle visited once | `check_trust_rows.py`: "a cycle is visited once and the walk goes on" |
| 48 | `trust_rows::edges_of` | a community with no duty holder signs no edge | `check_trust_rows.py`: "(a) a community with no duty holder: LOCKED, no edge, whatever the members sign" |
| 49 | `charter::declared` | a founding record's licence classes | `check_charter.py`: "the founding record declares its classes, each with its legal weight" |
| 50 | `charter::declared` | a change decided with the official's countersign | `check_charter.py`: "and with its designated official's countersign naming the change, decided: legal is added" |
| 51 | `audience::audiences`, `place` | a room row's audience | `check_audience.py`: `default_room` |
| 52 | `audience::place` | a row pinned to the commons | `check_audience.py`: `pinned_commons` |
| 53 | `audience::history_of` | a row stating `history_on_join` `full` | `check_audience.py`: `history_row_full` |
| 54 | `audience::seats_of` | a duty seat outside the room | `check_audience.py`: `duty_seat_outsider_refused` |
| 55 | `content::answers` | a removal naming the member's tip | `tests/fixtures/conferral_content.json`: `removal_names_tip` |
| 56 | `content::answers` | a removed member keeps posting | `tests/fixtures/conferral_content.json`: `removed_member_keeps_posting` |
| 57 | `content::answers` | a keeps row waits for its end | `tests/fixtures/conferral_content.json`: `adding_row_waits_for_its_end` |
| 58 | `window::outcome`, `unwithdrawn` | a ballot withdrawn beside a second vote | `window_adversary.tsv` (read by `check_window_rows.py`): "a member votes for and against and withdraws the vote against, beside a second vote for: the landing names the four" |
| 59 | `window::outcome` | a false landing that leaves objections unnamed | `window_adversary.tsv`: "false landing: the thief (one device of three) lands an eviction of the owner's device; …" |
| 60 | `seat::act_in_force` (charter) | a lone takedown in force | `check_lone_acts.py`: "a takedown by a takedown holder, alone, at the newest change: concluded and in force" |
| 61 | `seat::act_in_force` | its signer lays the duty down after it | `check_lone_acts.py`: "its signer lays the takedown duty down after it: counted at its own head, out of force from there (E2)" |
| 62 | `seat::seat_rule`, `lone_act_duty` | a release by a key with no slash duty | `check_lone_acts.py`: "a release by a key holding no slash duty concludes nothing" |
| 63 | `seat::act_in_force` | a lone removal with no end held | `check_removal_in_force.py`: "the removal with no end held: in force, the agent out" |
| 64 | `seat::act_in_force` | another holder's receipt keeps it | `check_removal_in_force.py`: "the same with a receipt by another holder: in force" |
| 65 | `conferral::answers` | an act at the end's head | `tests/fixtures/conferral_end.json`: `forward_at_end_head` |
| 66 | `standing::answers` | an act naming its bundle and its acceptance | `tests/fixtures/conferral_two.json`: `names_bundle_and_acceptance` |
| 67 | `standing::answers` | a backdated act after an act under the new owner | `tests/fixtures/conferral_two.json`: `backdated_after_an_act_under_the_new_owner` |
| 68 | `seat::seat_rule`, `Seats::holders` (the G9 bridge) | left and returned: two stays by two acceptances; a resignation naming the newest head ends only the current stay, and one naming a head where no stay stands concludes nothing | `check_readmit.py`: "a leaving after the re-admission puts the key out again: C leaves, is re-admitted, leaves; X by A and B is seated", restated with each stay seated by its own acceptance |
| 69 | `seat::seat_rule`, `Seats::tips_fold` (the G9 bridge) | seated on two tips by different acceptances; a resignation naming ONE tip ends the stay on both (a member's own end is person-level in the room, #224/F4) | `check_resignation.py` (audience `684baae`), `two_tips()`: "case 69: d seated on two tips by different acceptances", "case 69: d's resignation naming both tips ends the stay on each", "case 69 control: a resignation naming ONE tip ends d's stay at EVERY tip"; the fixture `resignation.json` is regenerated in a follow-up |
| 70 | `seat::group_of`, `seat::group_at` (undecided-ids), `seat::seat_rule` (the G4 bridge) | two founding records under one group id: a trust edge naming the group by id alone concludes nothing (`rivals`, naming both); a row naming one record's head concludes on that chain; controls with one record held | `check_acts.py` (undecided-ids `340cb06`), `GROUP_OF`: "a trust edge to the community by id G, two founding records held under it: the edge concludes nothing", "two founding records under G: a reference by G concludes nothing, naming both", "a row naming the head of one of them (an admission at ga) concludes on that chain"; replayed by `tests/acts.rs::group_of_replay` (`acts.json`, `group_of`) |

Four of these also carry a deliberate fault, so the minted set exercises each fault kind against a known
answer: case 15 with one voice `bad_signature_half` (the count is then short), case 46 (`unsorted_set`, as the
model states), case 8 with the grant's `missing_member` `payload.refs.head` (the grant then names no head), and
case 31 with the rotation's old-key statement `wrong_signer` (the rotation then carries no old-key signature).
Each faulted variant's expected answer is the crate's over the statements the door admits, and is written when
the vector is.

With the Constitution's rulings (WIRE_MAP.md, the findings and the guessed mappings), cases 43, 58 and 59 can be
minted: the recovery widening names its grant under `refs.also.stands_on` (N3), and a landing's outcome is derived
from its leaf (N6). The election cases (23, 24) mint with the ballots naming their election by `row-ref` and the
seating citing its set (G12, G13). Two rulings meet how the crate reads its rows:
- G9 is bridged: a resignation is minted as `membership:resignation` with no target, and the store presents it as a
  withdrawal of the member's own acceptance of the stay standing at the head it names (WIRE_MAP.md G9). Cases 5 and 7
  then mint; case 16 is a founder's withdrawal of the founding record (N2). Cases 68 and 69 pin the bridge.
- G15: case 50 mints the countersign as one more statement over the act's own payload (the official's), and the
  store presents the act row with that voice among its cosigners, nothing else (WIRE_MAP.md G15).

## Vendored: CIRISVerify's installer cases

`tests/vectors/verify_installer_standing_v1.json` is not generated by `tools/kernel_vectors.py` and `--check` does not read it. It is vendored unchanged from CIRISVerify
`dfdfafe556a8a2d40d074d339823386f9a98e2fc`, `src/ciris-verify-core/tests/vectors/edition2/installer/installer_standing_v1.json`: 18 cases of CC 3.1.2.1 "An installer", written independently of the kernel's
model, each with its verdict (`stands`, `refused:{token}`, `waits:{part}`) and the row the line fails on. Two replays read it: `check_manifest.py` (`verify_problems`) and `tests/manifest.rs`
(`verifys_installer_cases`, through `manifest::stands`). Two facts are supplied by the replays and not by the file: the blobs of the cited builds, and the descent (every head is the bundle in force). Re-vendor by copying the file again; never edit it here.

## Vendored: CIRISVerify's latch sequences

Two files, vendored unchanged from CIRISVerify tag `v27.4.1` (commit `6f30946882a14d326061d44d8bdebf8428284b21`), directory `src/ciris-verify-core/tests/vectors/accord_halt/`. Neither is generated by
`tools/kernel_vectors.py`, and `--check` does not read them.

| File here | Source path | SHA-256 |
|---|---|---|
| `tests/vectors/verify_accord_halt_v2.json` | `src/ciris-verify-core/tests/vectors/accord_halt/accord_halt_v2.json` | `a70536271ee3d19af4390c4c603e17a4cba54fa18449d6296d3696f6756e9581` |
| `tests/vectors/verify_accord_halt_latch_v3.json` | `src/ciris-verify-core/tests/vectors/accord_halt/accord_halt_latch_v3.json` | `fcd23f838b40e65bf43c0fdc5873730d2a83fe2eda11b06cf74b435df7666607` |

The v2 file holds the accord's rows (invocations and lifecycle rows, each with its verdict under a roster) and 13 latch sequences. The v3 file holds 17 latch sequences of the rule as it stands at `rc25`; its steps
name rows of the v2 file by case id, so both are read together. `tests/accord_halt.rs` (`verifys_latch_sequences`) drives each sequence through `accord_halt::Halts`, the test acting as the host (it keeps the elapsed
seconds, presents each row once and stores what `record` says). Seven steps of the v2 sequences have answers of the rule before `rc25`; the replay expects the answers of the rule now, as Verify's own replay does (the
table `MOVED`). The sequences or steps the kernel does not express, and why, are in the test's header and in the report of issue #194. Re-vendor by copying the files again; never edit them here.
