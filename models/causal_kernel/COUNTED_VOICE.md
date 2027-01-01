# A member's withdrawal of a counted conferral

`seat.py` (`ender_parts`, `off_ended`: the one reading of whose withdrawal ends a seat) and `check_counted_voice.py`. Issue 79 of the kernel.
The text is the Constitution at `origin/rc26`, CC 2.7.5 ("Where a body places a duty") and CC 4.5.4 (iv). The paragraph reads the same at rc24
and at rc26; nothing here changes at the re-pin.

## The sentences

"Where a body places a duty, the body is one party, and its consent is a count of its members' signatures on the row. One voice is not a
count. A member is not the body's voice, so the bound voice that ends the relation alone is the body, never one of its members. A count once
met is final against its members: no member's later row lowers it, and only the holder's own withdrawal or a cut ends the duty." (CC 2.7.5.)

"A relation stands when every voice it binds has a concluded consent, one consent names the other, none is withdrawn by its own signer,
and no cut removes it." (CC 2.7.5.)

## The rules

R1. **A met count is final against its members.** A duty seat conferred by a count (`conf` group) ends by its holder's own withdrawal or by a
cut, and by no member's withdrawal of the row: a cosigner's withdrawal of the conferral row ends nothing, whether it comes before the
holder's acceptance, beside it (concurrent) or after it, and in every arrival order (cases V02, V03). Plant `counted_voice_withdraws`.

R2. **Two consents.** With no acceptance held the seat does not stand, whatever the members did (V04). The holder's own withdrawal ends the
seat (V05).

## What the text leaves open (the derived reading of 2026-12-01)

The issue carries a reading the Constitution's session gave, "fail-closed until text": "a member's withdrawal of a counted conferral that does
not have the met count in its past removes that member's voice; one that has the met count in its past lowers nothing." The model builds the
second half, which is the sentence above. It builds no first half, because no counted conferral of the model has a withdrawal that lacks the
met count in its past: the voices of a counted conferral are the cosigners of its one row, so a withdrawal that names the row has the row,
and the count it meets, in its own past. A member's voice given by a row of its own (a vote row) is a window's, and the window rules read a
withdrawn ballot already (`window.py`, "a withdrawal concurrent with a landing is recounted").

### Asked

1. Which row is "the met count" of a counted conferral: the conferral row that carries the cosignatures, or the row that first meets the count
   (for a conferral whose voices are rows of their own)? The model has voices on one row only.
2. Is there a counted conferral whose count is met by rows a member's withdrawal does not name, so that a withdrawal concurrent with the
   acceptance may lack the met count in its past? If so, give the row shape (the model cannot state a case without it).
