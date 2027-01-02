# Which route is in force, placement by placement, and what a reader dials

Text: CIRISConstitution `v1.0-rc26`, CC 3.3.6.2 ("Which route is in force (normative)", "What a reader dials (normative)"), CC 5.4.6, CC 3.3.6.4, CC 2.6.1.11, CC 2.7.3. Model: `route_place.py` over
`route_row.scan` (the one walk of what replaces what), checked by `check_route_place.py`. Crate: `route::in_force_at`, `route::candidates`, `route::may_try` (`src/route.rs`).
Issue CIRISKernel#233. No clock and no arrival order: every answer is read from the rows held.

The text's own appendix says this was open for the kernel: "The reference kernel reads every route row of a key together, whatever its placement. So a second route row at another placement makes the route contested, and a node carries its route on one row only. No model in this repository checks the reading placement by placement. No reference implementation hands a dial more than one route for a node." `route::in_force` is that first reading and stays as it is, for hosts that call it and for rows already stored.

## The sentences

"A node's own occurrence rows are read placement by placement. A placement is a row's `cohort_scope` with its `community_id` or `family_id` and its `for_key_id` (CC 5.4.6)." R1.

"At one placement a row replaces each row of that occurrence there that it names, under `refs.head` as well, and each row those replace. The rows have one audience, so no reader is made to wait for a row it is not owed (CC 2.7.3)." R2.

"A route is in force there where exactly one unreplaced row carries one. Two unreplaced rows there that each carry a route are contested, and neither is in force until a row there names both or only one is left." R3.

"Where a reader holds an older row there and not the rows between it and the newest, the route there is undecided until it holds them." R4.

"Across placements a row replaces another only where it supersedes it by name, under `refs.target`, and naming it otherwise replaces nothing." R5.

"A row that is withdrawn or past its `valid_until` is gone, and what it replaced stays replaced. A revocation of the key ends its route at every placement. An eviction of the occurrence that has landed ends, at every placement, each route row of it that does not have the eviction in its past (CC 3.3.6.4)." R6.

"For every other node a reader's candidates are the routes in force at the placements whose rows it holds. Rows that state one destination and the same keys beside it are one candidate. Where candidates differ the reader tries each, and the handshake proves the key (CC 5.3.3.10). It tries first the one whose row states the latest instant. It MAY stop after four, and its next attempt then begins with those it has not tried. That order decides only which is tried first: the rows are one key's own, and no instant puts one row in force over another." R7.

"It has no route for a node only where none is in force at any of them. Where that is because a route there is undecided or contested, the reader MAY still dial the routes of the rows there that it does not know to be replaced, in that order and to that limit. It does not try a row that an eviction it holds may end. The handshake proves the key there too, and no route is put in force by it." R8.

"A seated serve node's route is read from the binding the bundle in force names and the re-binds counted on it, and from no placement (CC 5.3.4). No eviction ends it, and a revocation of the seat's key does." R9.

"A relay's transit pair and hop key are read from its row at `federation` alone, and a seat's from its binding, since a layer is sealed to them before any handshake. A node with no route in force there is no relay, and none is tried." R10.

"An occurrence that states no `cohort_scope` is placed nowhere, and it waits on a Valid bundle that names it as a seat's binding (CC 2.6.1.11)." R11.

## The answers

- **At one placement** (`route_place.at_placement`): `in_force(row)`, `contested(rows)`, `undecided(row)` (the row the reader lacks), or `none`. Never a bare yes or no.
- **A reader's candidates** (`candidates`): the routes in force at the placements whose rows are held, each candidate one destination and the same keys beside it (its rows listed), the latest stated instant first; ties by destination. A placement that is undecided or contested holds back no other. A seat gives one candidate, from its binding.
- **What may be tried** (`may_try`): only where `candidates` is empty and some placement is undecided or contested: the rows there not known to be replaced, under their own name, in the same order, leaving out every row a held eviction may end (a landing that waits, or a past the reader cannot tell). Never "in force".
- **The host's loop.** "Stop after four, then begin with those not tried" is the host's: it asks `candidates` (and `may_try`) for the whole list and keeps its own count of those tried.

## As built (where the text does not say; marked here and nowhere else; point 1 is the text's)

1. A row that states no `cohort_scope` is in no placement: `in_force_at`, `candidates` and `may_try` do not read it. The text says it: "An occurrence that states no `cohort_scope` is placed nowhere, and it waits on a Valid bundle that names it as a seat's binding (CC 2.6.1.11)" (CC 5.4.6). `route::in_force` still reads it with the others (the rows on the live mesh may state none).
2. **A name not held** at a placement is a row there the reader is owed, so the route there waits for it (R4), except a `refs.target` not held, which may be another placement's and is not waited for.
3. **A row replaces through rows of the placement only**: a name held at another placement, or a row that is no route row, is not walked through.
4. **A row held at another placement only settles a wait for it.** The answer at a placement with such a row held is the answer without it, or the answer without it waits on exactly that row.
5. **The relay's route leg** (`onion`): `onion` reads no route row and no placement; it is given the route answer. The host passes it the answer at `federation` (`in_force_at`), and for a seat the pinned one (R10).
