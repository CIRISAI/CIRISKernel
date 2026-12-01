# Lane E (k06-e-root): the pinned binding, the revocation bound, the planes

## Changelog paragraphs

- **A canonical re-bind replaces a seat's pinned binding (API break).** `route::in_force` takes `pinned:
  Option<Pin<&Id>>` instead of `Option<&Id>`. `Pin::Cited(id)` is the binding the bundle in force cites (it must bind
  the key, else `Answer::None`); `Pin::Rebind(id)` is a `transport:canonical_rebind` (a holders' counted row with no
  statement by the node), read as held and never asked of `binds()`. A new `route::Kind::Rebind` (its `RouteRow::of`
  the seat key, the row's `sub`); `Pin::as_ref()` hands a held `Pin<Id>` to `in_force`. Renames: none, but every
  caller of `in_force` that passed `Some(&id)` passes `Some(Pin::Cited(&id))`.
- **`root::Root::rebind_counts` and `root::Root::pinned`.** A re-bind counts at the head it names, over that bundle's
  holders (`counted_over`, the grant's own count, now one private function shared with `grant_row`). The head must be
  on the reader's line. `pinned` returns the binding in force for a seat: an in-play re-bind (counted, and standing
  under every later bundle on the line that still seats the node and names no new keys for it) or the cited binding.
- **A revocation's bound is the minimum, and never unmakes the first bundle.** `Revocation.bound` comes from
  `revoked_after` alone. Several revocations of one key: a statement counts only on a bundle at or before every
  bound (it was: before any one). The lineage's first bundle is never unmade by a bound (CC 2.6.1.11). No existing
  case moves; two new count cases and the two plants pin it.
- **`planes`.** `plane`, `plane_for`, `Plane { Row, Bulk }`, and `SHAPED_FRAME_BYTES` (1,400), `SHAPED_FILE_MAX_BYTES`
  (65,536), `SHAPED_LINK_BOUND` (8), from `constants.tsv` at pin 13e13bf.

## Derived readings (Eric's to overturn)

- **Q18 (derived, against CC 2.2 and CC 2.7.9: an act counts at the head it names).** A re-bind counted at the head it
  names stays in force under a later bundle that seats the same node and names no new transit keys for it. A later
  bundle that names keys for the seat supersedes it (CC 3.3.6.2). So `rebind_counts` counts at the head the re-bind
  names, not at the bundle in force; it needs that head on the reader's line.
- **Q19 (derived, CC 2.7.7 rules 2 and 3).** Two concurrent counted re-binds are contested; what stays in force is what
  was in force before the pair (an earlier re-bind in play, else the cited binding, whichever was last). A re-bind
  naming both decides. Built as: take the re-binds with no other in play after them; one is the answer; several are
  contested and are dropped, and the rest are read again. Never over a cycle (a malformed past): it ends at the cited
  binding.
- **Q20.** The Constitution owes a `key:revocation` payload table and a rule for `trusted_through` (it bounds nothing
  today).

## ADOPTING (what the store presents or calls)

- `route::in_force`: `pinned` is now an `Option<Pin<&Id>>`. Present a `transport:canonical_rebind` of the seat as a
  `RouteRow` with `kind() == Kind::Rebind` and `of()` the seat key (it may be held or not: held is all that is read).
- `Root::pinned(rd, seat_node_key, cited_binding_id, &[(rebind_id, refs.head, signers)], &renames, &past)`:
  `Result<Pin<Id>, Wait<Id>>`. `renames(bundle_id)` is the store's reading of whether that bundle names new
  `transit_xwing_pubkey`/`onion_hop_xwing_pubkey` for the seat (the crate sees no transit key). `past` is the usual
  `Past` over the re-bind ids. Note the argument order: `renames` before `past`. Then
  `in_force(rows, key, key_state, Some(pin.as_ref()), &past)`.
- `Root::rebind_counts(&head, &signers, &rd) -> Result<(), Reason>` reasons: `genesis_bundle_not_anchored`,
  `rebind_bundle_void`, `rebind_bundle_not_in_line`, `rebind_count_short`.
- **Revocations (Q20).** Persist must stop feeding `Revocation.bound` from `refs.trusted_through`. The bound comes
  from `revoked_after` alone: the newest lineage bundle whose payload `iat` is not after it, `None` where the
  revocation states none (revoke-all). `Root::bound_of` is NOT built; persist's "newest in one line" goes away.
  Where the choice is ambiguous across two lines, present no bound for that key (revoke-all, CC 2.4.1.1's
  absent-member reading). Present every revocation of a key; the crate reads the minimum.
- **Reader with an anchor.** With several bundles and no `ReaderAcks`, `Root::heads` returns the reader's anchor, so
  persist builds `Reader { anchor, thumbs, acks: vec![], after: None }` from its trust edge and never passes no
  Reader.
- **Planes.** `planes::plane(family, whole_size)` is the plane between two offering nodes; `plane_for(.., shaped_only)`
  where one end asks for shaping. I gave it its own module `planes.rs` (not `tables.rs`): `tables.rs` reads the acts
  and policy tables into the seat law, other lanes edit it, and these are two constants and one classification of the
  transport tier. The brief's signature lacks `shaped_only`; CC 5.4.3 has chat and files ride a shaped link when one
  end is shaped-only, so the two-argument form answers only the offering-pair case. FEED_CLASSES (a serving order) is
  Edge's own and is not taken.

## Plane rows read (CC 5.4.3)

`shaped_frame_bytes` 1,400 bytes before the E1 seal, or the link's channel MDU where smaller (C073);
`shaped_link_bound` 8 shaped links per node, `seat` links outside the eight (C076); `shaped_file_max_bytes` 64 KiB
(65,536 bytes) by the file's whole size (C078). Chat families are `chat:*`, files `file:{version}`.

## New names

Conformance: `a seat's pinned binding, the canonical re-bind, against check_root.py`, `the two planes (CC 5.4.3,
hand-written cases)`. Fixtures that change on regeneration: `route_row.json` (four `pinned_rebind*` cases; every case
gains `pin_kind`), `root.json` (`rebind` list, four new `cases` of the bound). Plants (crate): 12, named
"route: a re-bind pin ...", "root: a re-bind ...", "root: concurrent re-binds ...", "root: a bound ...",
"planes: ...". The existing plant "route: the bundle's row for a pinned seat is not read" and "route: an eviction ends a
pinned seat's binding" had their target text edited (the code moved).

## WIRE_MAP rows touched

`root::Revocation` paragraph (rewritten); new paragraphs `root::Root::pinned, root::Root::rebind_counts` and
`planes::plane ...`; the `kind` row of 7.x (the `transport:canonical_rebind` is `Rebind`), the `in_force takes ... pinned`
paragraph, and the `route::in_force` summary row.

## Open

- Q18 survival reads "names new keys" through the caller's `renames`; the crate cannot see a transit key. If the
  Constitution wants it in the bundle payload, `RootBundle` would gain an accessor.
- A re-bind's `refs.head` bundle not held makes `pinned` wait on it, even where that re-bind would not count.
- `rebind_counts` does not apply the grant's head rule or rule 6's double signers (the text names neither for a
  re-bind).
