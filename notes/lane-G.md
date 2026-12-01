# Lane G: a room key's person in `receives` (kernel 0.6)

## Finding
`Persons::voice` and `person_keys` already map a room key to its VOICE: a room key is seated at scope `key` under a
voice's roster, a self kind (`is_self_kind`), and the voice is named by the roster's founding signer (the first room
key, CC 3.1.3.2). `receives` therefore already answers yes for a room key of the voice, for the in-room owned node room
key of one of its keys (an owner-binding is a row), and no for a room key whose seat ended or an agent's key (its own
voice). No crate code changes.

It does NOT map to the PERSON behind the voice, and cannot. CC 3.1.3.2 ("The binding"): "The statement that a voice is
a given person's is the binding. It is never a row, and nobody signs it." The room key's `key:record` carries only a
commitment to the person; no rule of standing reads a binding. A key record's `author` is the voice (CC 3.1.3.2:
"a content row's author is the voice"), not the person, so persist's `author` stand-in names the voice, and no row
holds the person. A person's device node key (the peer node of the question) appears in no row of the room, so
`receives` says no for it. A store that wants "the node of the person behind a room key" must hold the binding itself
(the addressee's own fact, sealed), which is outside the kernel.

## Changelog paragraph
`audience::receives` over a private room's wrap set (room keys): proven end to end, through `Persons::voice` and
`person_keys`, with no change of the crate. A room key reaches the room keys of its voice (not an ended one, not an
evicted first key's voice) and the node room keys those keys own in the room; an agent's room key is its own person;
a device node key no row of the room names reaches no one (the binding is never a row, CC 3.1.3.2). New cases in
`key_person.json` `receives` (two worlds) and `receives_cases` (19), checked by `check_key_person.py`.

## ADOPTING text
For a private room, present for the audience's room keys: each room key's own `key:record` (its founding row if first,
else the `registered` Offer once its add concluded) and its seat in the voice's roster (the voice roster's rows, scope
`key`), and the in-room owner-bindings of node room keys; all in the concluded set. `PersonsOf.voice` of a room key is
then its voice and `PersonsOf.keys` of the voice its live room keys. Read nothing from the record's `author` (it is the
voice; persist's `author` stand-in goes). The person behind a voice is not derivable from rows: do not ask the kernel.

## Plants
Model: `room_key_no_person` (seat.py `kind_of`: a voice's roster read as a community). Crate: "persons: a room key maps
to no person" (`is_self_kind` without `Voice`).

## Open
Whether a peer node should receive a private room's rows through a binding the node holds is the Constitution's and
the store's; the kernel answers by rows only (fail closed: no).
