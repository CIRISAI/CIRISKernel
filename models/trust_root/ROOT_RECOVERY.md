# The root's fold beside a recovery (rules page, draft 1)

No rules page for the trust root existed beside `root.py` or under `models/` (the model's docstring and `check_root.py` carry its rules),
so this is a new file. Text: the Constitution at `v1.0-rc25`, CC 8.3.4 "A recovery beside another successor", CC 3.2 T6 "Two successors of
one bundle" and "Successors that do not count", CC 2.6.1.11 "A recovery is the one exception to the count and its floor" and "The first
bundle's count stands", CC 2.4.1.1 `revoked_after`. The kernel still pins `v1.0-rc24`; what differs is said under each rule.
Model: `root.py` (`Root.fold`, `Root.holder_ident`, `Root.double_signers`); cases: `check_root.py` (the "recovery" and "recovery2" rules).
Issue: CIRISKernel#183. Related: #63 (built: the fold by identity for a signed rotation) and #65 (section 3 below).
Model change (this branch): section 1 is `Root.fold` with `holder_ident(recoveries=True)`; section 2 is `Root.counting_voices` read by `double_signers`.
One existing case changed its answer, "concurrent with an amend that changes the charter" (h1 h2 became h1 h2 h3b): it is the case section 1 describes.
Planted breaks: `recovered_holder_unread`, `revoked_statement_voiced`.
Status: for the Constitution's session to read before any crate work. Nothing here is run on the crate.

## 1. A holder one tip recovered, where the tips differ in regime

**The text** (rc25 unless said).

- CC 8.3.4 row, "A recovery beside another successor": "Where two tips differ in regime, the text holds a holder that one tip recovered in
  force under the recovered key. The reference kernel holds that holder in force under neither key until a bundle names both tips."
- CC 3.2 T6, "Two successors of one bundle": "Where their regimes differ the tips do not fold, and the reader acts on the holders and seats
  common to them. Holders are compared by identity reference, so a holder whose key one tip rotated is common to both. That holder is one
  voice under either key until a join names the tips. A holder that one tip recovered is common too, and its voice is the recovered key,
  since a recovery retires the key it replaces." (the sentence "A holder that one tip recovered is common too ..." is rc25 only)
- CC 3.2 T6, same paragraph: "A key that a recovery retired is no voice." (rc24 has it too)
- CC 3.2 T6, same paragraph: "A grant resolves for a reader only while its voices are a strict majority of the holders in force at that
  reader, and only within the scope in force there (CC 4.4.3.34)." (rc24 too)
- CC 2.6.1.11, recovery: "The holder is one voice under either of its keys." (rc24 too)

**What the fold should answer.** Two tips whose regimes differ, one of them a recovery of holder h (key k to key k'), the other a bundle that
seats h at k: h is common to the tips, and in force under k' alone. k is not in force there (it is retired), and so no voice for a count or a
grant. Where the other tip does not seat h at all (it removed h), h is not common and nothing changes.

**What `Root` answers today.** `fold` (`root.py:1140`) takes the common holders by identity from `holder_ident`, and `holder_ident`
(`root.py:477`) links keys only through signed routine rotations ("a recovery keeps its own reading in the fold"). The recovery tip seats
k' and not k; the other tip seats k and not k'. Neither key is in both, so neither is common, and the holder is in force under neither key
until a bundle names both tips (`root.py:1149` to `1153`, the `return (ch, cs)` of the differing-regime branch). A grant by the holder under
its recovered key then does not count at that reader (`majority`, `root.py:1250`), and the holder's own count is one voice short.

## 2. A statement under a key its own holder revoked with no bound, in a successor beside a recovery

**The text.**

- CC 8.3.4 row: "The text gives a holder no say only where its own statement counts in the other successor. The reference kernel reads a
  statement under a key revoked with no bound as voiced, so that holder's recovery beside the other successor does not count there." (rc25 only)
- CC 3.2 T6, "One say" (rc25 only): "A holder that voiced two successors of one bundle, one removing a holder the other keeps and neither built on
  the other, has no say in any count at that bundle (CC 2.7.7 rule 6). ... A recovery removes the key it replaces. So where a holder's own
  statement counts in another successor that keeps that key, its recovery beside it does not count, and the other successor is counted on
  the statements that remain. A successor that rotates a holder's key keeps that holder."
- CC 3.2 T6, same paragraph as the rule above, rc25 only: "A holder who signed both successors is visible in the rows, and nothing in the fold
  penalises it. Its say in a count is another matter, stated below." (rc24 ends: "...nothing in the fold penalises it.")
- CC 2.6.1.11, recovery, rc25 only: "Where that voice also counts in the other bundle, and that bundle keeps the replaced key, the holder has no
  say at their predecessor (CC 3.2 T6)."
- CC 2.6.1.11, "The first bundle's count stands" (the same in rc24): "A holder's key revoked with no bound takes that holder out of the live
  holders and unmakes nothing (CC 3.2 T8). For a count over live holders, a holder's key is revoked only by that key's own row (CC 2.4.1.1).
  A revocation of it signed by any other key takes nobody out of the live holders and sets no bound. Every later bundle is read by the bound: a
  statement over it that a holder's bound voids does not count (CC 2.4.1.1, CC 3.2 T8 (viii))."
- CC 2.4.1.1 `revoked_after`: "Absent member = revoke-all, whatever the reader held first."
- CC 3.2 T8 (viii): "The signer leaves the live holders from the bound onward." and "A holder's key revoked with no bound takes that holder out of
  the live holders and unmakes nothing of the first bundle."

**What the fold should answer.** In the one-say rule, "its own statement counts in the other successor" is read as the count reads it. A statement under
a key that its own holder revoked with no bound counts in no later bundle (it is a statement the bound voids, from every later bundle on). So
that holder has not voiced the other successor, is no double signer, and its recovery beside that successor counts. A revocation signed by any
other key sets no bound, so it changes nothing. A revocation with a bound voids the statement only on a bundle not at or before the bound; that
reading is already the model's and stays.

**What `Root` answers today.** `voices` (`root.py:372`) drops a statement only for a key's bounds, and a revocation with no bound has none. A key revoked with
no bound leaves the live holders (`live`, `root.py:368`, so it is no base of a later count), but its statement is still in `voices(c)`. `double_signers`
(`root.py:965`, `oc = {owner(k) for k in voices(c)}`) therefore reads the holder as having voiced the other successor, the recovery's holder is a
double signer, and `contested` (`root.py:1028`) takes the recovery out (`b.get("recovers") is not None and ks`).

## Questions for the Constitution's session

1. (Section 1) A holder that one tip recovered and the other tip rotated by a signed routine rotation (k to k2 on one, k to k3 by recovery on the other)
   has two successor keys. The text says its voice is "the recovered key" and also "one voice under either key" for a rotation. It does not say whether k2 stays
   in force beside k3. The model as built links all three keys into one holder, drops the retired k, and keeps both k2 and k3, counted as one voice; this is
   by construction, not by a sentence, and has no case.
2. (Section 1) The text says "common". The model reads it as: the other tip seats the holder at the recovered key or at a key identity-linked to it.
   A tip that removes the holder, and a tip that recovers the holder to a different key (two recoveries of one seat, T6 "Two recoveries of one seat"), are
   no case of this rule.
3. (Section 2) CC 2.4.1.1 says a row stands against an end "where that end has the row in its past, or where the reader held the row before it held the
   end", and also "Absent member = revoke-all, whatever the reader held first". The model has no past for a revocation: a revocation with no bound voids the
   key's statements on every later bundle. If a revocation that has the other successor in its own past spares that statement, the answer for that world
   differs; the model does not read it, and no sentence of T6 or CC 2.6.1.11 says it does.
4. (Section 2) The same reading of a statement over a bounded settler (`settler_double_signers`, `root.py:701`, which also builds `oc` from `voices`)
   is not in the issue. The text on rule 6 for settlers does not mention a revoked key. The model leaves it unchanged.
5. (Section 1, the halt) A halt is answered per tip (`halt_in_force`, ruled 2026-12-27): a halt under the retired key k still takes hold beside a tip that
   seats k. CC 3.2 T6 says "A key that a recovery retired is no voice". See section 3.

## 3. #65: the recovery by holder identity, and the retired key (rules page only, no model change)

**The issue** (#65): after a rotation the old key has left, "still a voice on its own branch, never re-seated"; after a recovery the old key is retired,
"no voice anywhere the recovery is held, so a halt under it does not take hold there". To build: the fold's holder identity read across a recovery, keeping the
retired-key rule; "the case of a recovery beside a charter-changing amend (today a stated cost)"; two recoveries of one seat stay contested; two rotations by the
holder's own key are not.

**The text** (rc25; rc24 where said).

- "A key that a recovery retired is no voice." (CC 3.2 T6, rc24 too)
- "A holder that one tip recovered is common too, and its voice is the recovered key, since a recovery retires the key it replaces." (CC 3.2 T6, rc25 only)
- "Two recoveries of one seat. Two recoveries of one holder on one bundle, neither in the other's past, are read by the live holders at that bundle that built on
  one of them alone. The recovery with fewer is void. At a tie neither replaces the seat, and the holder stays at the key its predecessor seats until a bundle
  names both." (CC 3.2 T6 "Successors that do not count", rc25 only)
- "Self-forked. ... Its voices are the holders at its predecessor whose statements count in it, each under any of its keys, and a recovery's one voice is the holder it
  recovers." (same place, rc25 only)
- "A key a holder cannot return to. A holder's retired set holds every key the lineage seated it at and it left, and every recovery key a counted recovery of it spent."
  (CC 2.6.1.11; read by `retired`/`left`, `root.py:416`, `root.py:439`)
- "A holder so rotated is kept by the bundle, and is no holder removed and another added" (CC 2.6.1.11 "Which key a later bundle seats", rc25 only), against a recovery,
  which "removes the key it replaces" (T6 "One say").

**What the fold should answer.** (a) The holder identity across a recovery is the one section 1 uses, with the retired key out of force. (b) Where the text says "no voice",
that includes a halt: this is the one place where the page and the model's halt rule (ruled 2026-12-27, any bundle in force) pull apart; see question 5 above and 7 below.
(c) The recovery beside a charter-changing amend is section 1 (the "stated cost" in `root.py`'s docstring, "the costs", is what section 1 removes).

**What `Root` answers today.** `holder_ident` (`root.py:477`): rotations only. `retired` (`root.py:416`) feeds a join's base and the reseat check. `halt_in_force` (`root.py:1332`):
a halt under k beside a tip that seats k takes hold. Two recoveries of one seat: `recovery_ok`/`contested` void both; the "built on one of them alone" count of the text is not in the model.

**Open questions for #65.**

6. The text on two recoveries counts "the live holders at that bundle that built on one of them alone" and voids the one with fewer; the model voids both at once (the
   existing case "two recoveries of one seat ... contested" has no builder, so it is a tie in both readings). A case with builders on one recovery is missing, and the
   model would answer differently. Outside #183; to model with #65.
7. A halt under a key that a recovery retired, at a reader beside a tip that still seats the key: takes hold (today, per tip) or not (#65, "no voice anywhere the recovery
   is held")? Both are rulings of the Constitution's session; one of them has to give.
8. Whether `holder_ident` should link keys through a recovery for every reading (counts of grants and joins at one tip or at tips of one regime too), or only where the
   regimes differ. Today the guarded fold of tips of one regime already reads the recovery by its own rule (CC 2.6.1.11, "changes only its own seat"); the model
   changes only the differing-regime branch.
