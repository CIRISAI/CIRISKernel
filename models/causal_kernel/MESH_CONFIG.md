# Mesh configuration: emergency relief and lasting settings (rules page, draft 1: modelled, CIRISKernel #192)

Text: CIRISConstitution `rc26`, CC 4.2.1 ("Mesh-config authorship", rules (1) to (4), "Keys and values"), CC 4.2.1.4 (the node detects, the root relieves),
CC 3.1.9.2 and CC 2.6.1.4 (the row's members), CC 3.2 T3 (the acceptance edge), CC 2.6.1.11 (the count's floor), `constitution/mesh_config_keys.tsv` (the
closed key registry) and `constants.tsv` (`mesh_config_emergency_ttl_secs`).
Model: `mesh_config.py`, checked by `check_mesh_config.py` (53 cases, 19 planted breaks). It reuses `accord_halt.py` for the count of a strict majority of the
holders of a bundle in force (`accord_halt.majority`), as a halt's confirmation does.

The kernel reads no clock. The host hands in `now`, in the unit of `valid_until` (milliseconds), and the kernel answers for that instant.

## What the host hands in
- the rows held, each with its root (by its lineage's name), form (`durable` or `emergency`), key, integer `value`, `refs.head` bundles, `asserted_at`;
  a durable row with the keys whose statements are held and no author; an emergency row with its one signer (the `author` member) and its `valid_until`;
  each statement verified by the host;
- for each root, the bundles of its lineage (so that the holders in force and the bundles in force are read as for a halt), and whether an acceptance
  edge this node reads accepts the root now;
- the node owner's default for a key, where the owner set one (else the registry's);
- the keys this node holds a consumer processor for;
- the instant `now`.

## Rules
1. **M1 Closed registry.** A key outside the closed key registry is refused at admission. A registry key is kept. Rests on:
   > "A config key outside the closed registry MUST be refused at admission." (CC 4.2.1 rule (2))
2. **M2 No more flow than the owner's default.** A value stands at a node only where it lets no more flow than that node owner's default for the key.
   Whether a higher or a lower value lets more flow is a cell of the registry. A value equal to the default stands. Where no default is stated (the registry leaves
   it open for the two redundancy keys, and the owner set none) nothing can be compared and the value concludes nothing. Rests on:
   > "A `mesh_config` action MAY relieve or restrict and MUST NOT expand what flows." (CC 4.2.1 rule (1))

   > "A value stands at a node only where it lets no more flow than that node owner's default for the key." (CC 4.2.1, Keys and values)
3. **M3 Range.** A value outside the key's range in the registry concludes nothing. No value sets a ceiling to zero: the ranges of the ceilings start at 1.
   A flag at 0 is a pause and stands. Rests on:
   > "Each key's unit, range and owner default, and whether a higher or a lower value lets more flow, are data in the closed key registry" (CC 4.2.1)

   > "No value sets a ceiling to zero, since a ceiling of zero is a halt." (CC 4.2.1)
4. **M4 A lasting setting is a majority.** A durable row stands where it is counted over a strict majority of the holders of the bundle in force (one voice a
   holder, the floor of two where the roster seats two, as for a halt's confirmation), over the bundles it names in `refs.head`, which are the ones in
   force here; at a fork a majority is asked at every one. A row that names a bundle not held waits; one that names bundles that are not in force is
   replaced, and the holders sign again. It has no end in time. Rests on:
   > "A durable `mesh_config` setting is a grant from that root. It is a row counted over a strict majority of the holders of the bundle in force, and it names that bundle in `refs.head`." (CC 4.2.1)

   > "A door admits and keeps a well-formed row, and a durable row concludes nothing until its count is met." (CC 4.2.1)
5. **M5 Emergency relief is one holder's row.** It stands where its signer is a holder of a bundle in force (of any of them at a fork, as for a halt), it names a
   bundle in force in `refs.head`, and it is well formed: a `valid_until` later than `asserted_at` and at most 72 hours (259,200,000 ms) after it. The floor of two never
   touches it. Rests on:
   > "Emergency relief is one holder's row, TTL ≤ 72 h." (CC 4.2.1 rule (3))

   > "Emergency relief names the bundle in force in `refs.head`, as the durable row does." (CC 4.2.1 rule (3))

   > "The floor never touches an act the text gives one holder: a halt's firing, emergency relief or a holder's own recovery." (CC 4.2.1)
6. **M6 It ends by itself.** A relief stands while `now` is before its `valid_until` and ends at that instant; no further row is needed. Rests on:
   > "An emergency relief ends at its `valid_until`, and no further row is needed to end it." (CC 4.2.1, Keys and values)
7. **M7 A holder's second relief.** A holder's relief on a key, while that holder's own earlier relief on the key was in force at the new one's `asserted_at`,
   concludes nothing. An earlier relief is in force when it concluded something (it stood in its time) and the new row's `asserted_at` is before its
   `valid_until`. A relief that itself concluded nothing is not in force. One holder is one holder under every key of theirs that a bundle in force seats. Another
   holder's relief, and another key's, are not touched. Rests on:
   > "A holder's relief on a key whose own earlier relief there was in force at the new one's `asserted_at` concludes nothing." (CC 4.2.1 rule (3))
8. **M8 Most restrictive across roots.** A root's row counts at a node only while an acceptance edge that node reads accepts the root. Of every row that stands
   for a key, across the roots and across durable and emergency forms, the one that lets least flow rules; where none stands, the owner's default. Rests on:
   > "Restrictions compose safely under plural authority and grants do not, so **most-restrictive-across-roots** is forced, not preferred." (CC 4.2.1 rule (1))

   > "A root's row counts at a node only while an acceptance edge that node reads accepts the root" (CC 4.2.1)
9. **M9 A key no processor consumes.** The row is kept and concludes nothing at that node: the answer is the owner's default, and it is not taken. Rests on:
   > "A registry key that a node holds no consumer processor for is kept there and concludes nothing, and that node MUST NOT report it as taken." (CC 4.2.1 rule (2))

The answer is `setting(key) = (value, taken)`; `taken` is true only where a row stands and the node consumes the key. Each row also has a state, for a gathering
screen: `stands`, `refused`, `unaccepted`, `out_of_range`, `expands`, `waits`, `replaced`, `short`, `not_holder`, `ill_formed`, `relieved_already`, `expired`.

## Asked (the text does not decide; the model has taken the plainest reading of each)
1. **The signer cell of `mesh_config:{key}`.** The kernel's table (`signers_table.rs`) has `SignerCell::Undecided`. Sentences pulling each way: CC 4.2.1 says the holders
   "sign it as the root's conferring roster, as the holders of any lineage sign a grant from theirs" (a durable row), and "Emergency relief is one holder's row"; the
   payload table of CC 2.6.1.4 gives the emergency row an `author` ("The holder whose relief the row is") and a durable row "carries no author"; CC 4.2.1.4 says a node "MUST NOT
   author a `mesh_config` value" and that the author is "the root: a strict majority of the holders of the bundle in force, or one holder for emergency relief"; the policy
   table names the signer of `attest` as `steward`, cosigned `accord_majority`; the lock table calls the family `free`. The question: is the signer of a `mesh_config:{key}` row
   (both forms) a seat of role `holder` of a root's bundle in force, as for `accord:*`, with the durable count over the holders' statements on top, and what is the
   `steward` of the policy table? The model reads the statements the host verified and does not read the signer cell.
2. **Ratifying an emergency.** "The root's own quorum MAY establish a durable setting directly (cold), or MAY ratify a held emergency's `payload_sha256` as a linked
   object." The model reads a durable row as standing by its own count and does not read the link. Does a ratified relief differ from a cold durable row in any answer?
3. **How a durable setting ends or is replaced.** The policy table gives `withdraw` (author, subject: `selfAct`) and `supersede` (author: `selfAct`) for a family whose durable row carries no author.
   No sentence says who withdraws a durable row or which of two durable rows of one root and key rules. The model composes every durable row that stands (most restrictive)
   and reads no withdrawal. What ends a durable setting?
4. **An emergency relief's `refs.head`.** The model requires that it name a bundle in force (any of them at a fork), as a durable row must. The text says the relief names "the
   bundle in force"; it does not say what a relief that names another bundle is. The model: it concludes nothing, `replaced`.
5. **Two reliefs of one holder asserted at one instant.** "Earlier" is read as strictly earlier `asserted_at`; at an equal instant neither is earlier and both stand. Is that meant?
6. **"In force" for an earlier relief that itself concluded nothing.** The model: it is not in force, so a holder whose second relief was voided by the first is not blocking a third.
7. **A value outside the registry's range.** The text says a door "admits and keeps a well-formed row" and names the range as registry data. The model reads an out-of-range value as concluding nothing, not as refused.
8. **Redundancy keys' defaults, and `onion.cap_factor`'s maximum.** The registry leaves these cells `unstated`. The model reads a missing default as "nothing can be compared: concludes nothing" and a missing maximum as no maximum.
9. **The node's own default.** Whether the owner's default can sit above the registry's range is not stated; the model takes the owner's default as given.
