# The root's fold beside a recovery (rules page, draft 1)

No rules page for the trust root existed beside `root.py` or under `models/` (the model's docstring and `check_root.py` carry its rules),
so this is a new file. Text: the Constitution at `origin/rc26` (read again there: every sentence below is the same as in rc25 unless said; CC 8.3.4 still lists the two places as OPEN), CC 8.3.4 "A recovery beside another successor", CC 3.2 T6 "Two successors of
one bundle" and "Successors that do not count", CC 2.6.1.11 "A recovery is the one exception to the count and its floor" and "The first
bundle's count stands", CC 2.4.1.1 `revoked_after`. The kernel still pins `v1.0-rc24`; what differs is said under each rule.
Model: `root.py` (`Root.fold`, `Root.holder_ident`, `Root.double_signers`); cases: `check_root.py` (the "recovery" and "recovery2" rules).
Issue: CIRISKernel#183. Related: #63 (built: the fold by identity for a signed rotation) and #65 (section 3 below).
Model change (this branch): section 1 is `Root.fold` with `holder_ident(recoveries=True)`; section 2 is `Root.counting_voices` read by `double_signers`.
One existing case changed its answer, "concurrent with an amend that changes the charter" (h1 h2 became h1 h2 h3b): it is the case section 1 describes.
Planted breaks: `recovered_holder_unread`, `revoked_statement_voiced`.
Status: the model is built and checked (`check_root.py`, 104 of 104 planted breaks caught); the crate follows it. Open points are under "Asked" at the end.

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

## 3. #65: the recovery by holder identity, and the retired key

**The issue** (#65): after a rotation the old key has left, "still a voice on its own branch, never re-seated"; after a recovery the old key is retired,
"no voice anywhere the recovery is held, so a halt under it does not take hold there". To build: the fold's holder identity read across a recovery, keeping the
retired-key rule; "the case of a recovery beside a charter-changing amend (today a stated cost)"; two recoveries of one seat stay contested; two rotations by the
holder's own key are not.

**The text** (rc26).

- "A key that a recovery retired is no voice." (CC 3.2 T6)
- "A holder that one tip recovered is common too, and its voice is the recovered key, since a recovery retires the key it replaces." (CC 3.2 T6)
- "Where the other tip rotated that holder, it is one voice under either new key until a join names the tips, and the replaced key is no voice (CC 2.6.1.11)." (CC 3.2 T6)
- "Two recoveries of one seat. Two recoveries of one holder on one bundle, neither in the other's past, are read by the live holders at that bundle that built on
  one of them alone. The recovery with fewer is void. At a tie neither replaces the seat, and the holder stays at the key its predecessor seats until a bundle
  names both." (CC 3.2 T6 "Successors that do not count")
- "A holder whose key two successors rotate to different keys has none either [no say]." (same place, "One say")
- "A holder so rotated is kept by the bundle, and is no holder removed and another added" (CC 2.6.1.11), against a recovery, which "removes the key it replaces" (T6 "One say").

**What the fold answers** (model, this branch).

(a) The holder identity across a recovery is `holder_ident(recoveries=True)`, asked where tips' regimes differ; the retired key is out of force there (section 1).
Where the regimes are equal the guarded fold already reads a recovery by its own rule and the existing case "recovery concurrent with an amend that keeps the
charter" gives h1 h2 h3b h4 (the retired h3 is out): nothing more to build for that reading, so Q8 of the earlier draft is answered by that case.
(b) Two recoveries of one seat: the text's count (the live holders that built on one alone, the fewer void, a tie contested) is in `Root.void`
(`recovery_t_unread`, case RS1). The earlier draft's question 6 was stale: the model had it. Nothing to add.
(c) Two rotations of one holder's key are no contest of two claimants: the holder is a double signer and loses its say (`double_rotation_say`); already a case.
(d) The recovery beside a charter-changing amend is section 1.
(e) Halt: see "Asked" 2.

## Decided by the text: the one existing case that read otherwise

Case "recovery: concurrent with an amend that changes the charter" expected holders {h1, h2} (h3b and h4 wait for a join). The text, CC 3.2 T6: "Where their
regimes differ the tips do not fold, and the reader acts on the holders and seats common to them. ... A holder that one tip recovered is common too, and its voice is the
recovered key, since a recovery retires the key it replaces." h3 is recovered to h3b on one tip and kept at h3 by the other, so h3 is common, and its voice is h3b. The case
now expects {h1, h2, h3b}; h4 (added by the amend only) is not common. The old answer was the model's own, stated as "the cost" in the model's docstring, and CC 8.3.4 names it as
the place the reference kernel is to follow the text.

## Answered (the Constitution session's answers of 2027-01-01 on CIRISConstitution#338)

- **A holder one tip recovered, the other rotated** (answer 10): "Where the other tip rotated that holder, it is one voice under either new key until a join names
  the tips, and the replaced key is no voice." (CC 3.2 T6, rc26; the same sentence is in the list above). Read as answered in the second round below.
- **A halt under a key a recovery retired** (answer "halt"): the halt TAKES HOLD. "A halt is no count, and 'a key that a recovery retired is no voice' is a rule of
  counts." (CC 4.2.1.1, ruled 2026-12-27.) Case H1. The sentence of issue #65 to change: "after a recovery the old key is **retired**: no voice anywhere the recovery
  is held, so a halt under it does not take hold there" (its second clause).
- **A statement under a revoked key, and the revocation's past** (answer 11): "Its voice on any other counted row stands only where the revocation has that row in its
  past, or a settled act was counted over it" (CC 2.4.1.1), whether or not the revocation states `revoked_after`; a bundle is a counted row. So a revocation row has a
  past (`revoke(..., past=)`; `Root.spared`): a statement under its key on a bundle in that past stands against it, bounded or not. Also: "A bound on a holder's key never
  unmakes the first bundle" (CC 2.6.1.11): already read (`first_bound_read`), case P4. Cases P1 to P3. The settled-act half: see "The settled act".
- **The bounded settler** (answer 12): leave it as it is. The text has no settler: CC 8.3.4 lists that no sentence names which contested sibling stands. A join that names
  both is a counted row, and the voice rule above reads it as any other. `settler_double_signers` keeps `voices`.

## Answered, second round (the Constitution session's answers of 2027-01-01 on CIRISConstitution#338, follow-ups 2 to 4)

- **A rotation does not keep the key, so a recovery counts beside it** (follow-up 2). CC 2.6.1.11: "A key that a routine rotation left". CC 3.2 T6 One say speaks of
  "another successor that keeps that key" (rc26 text read here; the session says one sentence is added to One say so that nobody has to infer this, not yet on rc26 when
  I read it). So a recovery and a signed rotation of the same holder are no cut (`Root._keeps(c, k, key_only)`, asked only where the bundle that removes k is a recovery
  of it); h3 is no double signer and both tips count. The holder is one voice under either new key until a join names the tips, the replaced key is no voice, and the
  cost is stated in CC 3.2 T6: "a key that a rotation seated for a thief speaks beside the recovered key, one voice between them, until that join." Three places read
  it: One say (`_keeps`), rule 5 (a recovery takes a holder's KEY, so the voice a sibling's own rotation asks of that holder is not one the recovery removes:
  `Root.contested`), and the grant count (`Root.majority` reads `holder_ident(recoveries=True)`: the two new keys are one voice). Case Q1; planted breaks
  `rotation_keeps_key`, `recovery_removes_rotator`, `majority_recovery_unread`.
- **What spares a voice on a bundle** (third round; CC 2.4.1.1 at `origin/rc26`), bounded or not: the revocation has the bundle in its past; a settled act was counted
  over it; or, for one reader, that reader acknowledged the act ("An act a reader acknowledged keeps all three for that reader"). **"Holding a counted row first spares
  no voice on it."** and, with no bound, "Absent member = revoke-all, whatever the reader held first." So the store's fact is `acknowledged_first` of a revocation: the
  bundles the reader acknowledged by a row of its own that has no such revocation in its own past (`Root.spared`; cases P5, P6; breaks `acknowledged_first_unread` and
  `held_first_spares`). The earlier `held_first` (bundles merely held before the revocation) is gone: it spared what the text says it does not. The settled act is read below ("The settled act").
- **What a spared voice does** (CC 2.4.1.1): "A voice that stands counts in that row's count, and its holder is among those the count is taken over." So a spared
  statement counts in its bundle's count and its holder is in that count's base, bounded or not (`Root.ended_at`, `live_at`, and `counting_voices` for rule 6: one function
  asked by both). The holder is out of the live holders for every count that is not spared (CC 3.2 T8 (viii)). Cases P7 (holders h1 h2 h3 at b0, c by h1 and h3, h3's
  revocation with c in its past: base h1 h2 h3, two voices, c counts), P8 (no past: base h1 h2, one voice, c does not), P9 (the reader acknowledged c: counts). Breaks
  `spared_voice_base_unread`, `revoked_statement_voiced`.
- **A recovery takes only the key** (confirmed): "A recovery removes a key and keeps its holder, so it removes no holder whose voice a rotation beside it needs." (CC 3.2,
  Contested, `origin/rc26`.) Rule 5 of `Root.contested`; case Q1; break `recovery_removes_rotator`.
- **A revocation that names no row** (follow-up 4): "has no row in its past and spares no voice by it". Three things stand all the same (CC 2.4.1.1): a row of a key roster,
  whatever a settled act was counted over, and the first bundle of a lineage (CC 2.6.1.11, `first_bound_read`, case P4). A later revocation restores nothing: each end cuts.
  Case P6 (nothing spared by an acknowledgement of another bundle): nothing spared.

## The settled act (rules; CC 2.4.1.1 and CC 2.7.5 at `origin/rc26`)

**The text.**
- "Its voice on any other counted row stands only where the revocation has that row in its past, or a settled act was counted over it." (CC 2.4.1.1)
- "An act is **settled** once receipts are held from n − t + 1 of the n members at its head, where t can cut it (CC 2.7.7 rule 6). Its n members are those the cut is counted over,
  and only their receipts count, so a member that cut would remove gives none toward it." (CC 2.7.5, *settled, and receipts*)
- "A **receipt** names each act it acknowledges and names no head. It has those acts in its past, and no cut of them by its own key. Its family is `act:ack`." and "A receipt signed
  by a node's key, or by the signer of an act it names, is kept and keeps nothing in force." (same place)
- "A body's counted receipt is counted over the members at the head that the act it names names." (same place)
- "Final by acknowledgement: whether an act counts at the head it names, once n − t + 1 of the n members there have given receipts". (CC 2.7.5 closing paragraph)

**What a receipt of a root act is on the wire today.** The root's lane rows of the model are bundles, grants, acceptance edges (`ack`), cosignatures and halts. None is an
`act:ack` receipt, and nothing states t. So the host states two facts, both rows of the lane, built in the model (`receipt`, `cut_t`), the crate (`RootGrant::acknowledges`,
`RootGrant::cut_threshold`) and the scene files:
- a **receipt**: its signer, and the acts (bundle or grant ids) it acknowledges. The kernel reads no more of it: its placement, its past and the cuts of its signer are the host's to hold.
- the **t of an act**: the number of voices that can cut it. No default: an act with no `t` is settled by nothing, which reads as before.

**The reading** (`Root.settled_over`, `Root.settled`). A settled act was counted over bundle b where a counted bundle is built on b, or a grant that exists names b, and it is settled at head b:
n is the number of holders b seats that are not ended (a holder revoked with no bound is out), receipts are counted by holder (owner class), only from those members, and not from a signer of the
act; n − t + 1 of them settle it (1 ≤ t ≤ n). A settled act spares every statement under a key revoked, bounded or not, on b **for every reader** (`voices(b, settled=True)`, `ended_at(k, b, settled=True)`),
where an acknowledgement spares it for one reader alone. It is read by rule 6's double signers (`counting_voices`) and not by b's own count: a settled act presupposes that b counted, so on the voices that stand
without it; asking it there would ask the count its own answer. Cases T1 to T10; breaks `settled_act_unread`, `settled_any_counted`, `receipts_short_by_one`, `receipt_of_ended_counted`,
`receipt_by_signer_counted`.

## Asked

1. **What is t for a root act?** CC 2.7.5: "where t can cut it (CC 2.7.7 rule 6)". Rule 6 speaks of a voice that acknowledged an act and voted to cut it; it gives no number. For a bundle or a grant of the
   root, is t the number of voices that can cut it: the members at its head less those whose cut it would not survive; the strict-majority threshold of the head's count; or the count of voices a concurrent sibling
   can carry? The kernel builds the reading over a host-stated t and guesses none.
2. **The n members "at its head" for a root act**: read as the holders the head bundle seats that are not revoked with no bound. Is a holder revoked with a BOUND a member (T7 reads so: only a key out of the
   live holders gives no receipt)? And does "a member that cut would remove gives none" remove a holder that a concurrent sibling removes?
3. **Which acts are "counted over" a bundle**: read as a counted bundle built on it (a join included, at each named predecessor) or a grant naming it. Is a cosignature, or an acceptance edge, an act?
4. The bound's comparison with a bundle's instant is not asked; the model keeps T8 (viii) as before.
