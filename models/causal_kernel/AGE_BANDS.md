# The age band, and what reads it (rules page)

Status: the reference model of step 5 of `ROADMAP.md`. It is in `age.py` and `check_age.py`; the crate has `age.rs` (section 9). The kernel's counts, locks and windows read no age entry.
The text quoted is the Constitution at rc26 (`4783cfd`, branch `rc26`). The kernel's tables are pinned to rc24. A quotation carries its CC number.
The marks of emphasis in the source (bold, italics) are left out of a quotation; every word is the source's. A link in the source is shown by its text.
The seventeen questions of the first version of this page are answered: the Constitution session's answer of 2027-01-01 on CIRISConstitution#338, and the steward's decision
of the same day for 1 and 3 (b), (c). Section 7 cites each answer, with the sentences it quotes. Those sentences have not all landed in `rc26` yet (section 7 says which have);
a sentence that is not in `rc26` is quoted from the comment of #338 and marked so. Where the text and the answers do not decide, this page says so and decides nothing:
section 6 ("Asked") holds the three points that stay open.
**The principle behind the answers: a band stays with its person.** Every age reading is made on the person's own node, and no node reads another person's age entry.
What other nodes read is the statements a row carries: the ward's, the guardian's, the acceptance's. Every function of `age.py` says on whose node it is asked.

## 1. Why one page

Until now the band rule existed only in two TLA+ models, `MinorSuspend` and `StandingProtection` (`models/tla/`). They read a person's band from age entries.
Everything that asks "is this person a minor" should ask one function. This page gives the rules, each with its sentence, and the one function for each question.
What the kernel already answers is not read again: whose key is whose person (`consent.person_over`, which is `seat.rep_of`), who a key's owner is and whether
an owner is a person (`seat.Seats.owner`, `seat.owner_qualifies`), who holds a seat (`seat.Seats.holders`, `.stands`). `age.py` calls them.

An age entry is a row. In the model it has: the person it is about, its level (`self`, `provider`, `government`), its band, its date (`asserted_at`), its signer.
A retraction is a row that names the entry it takes back.
Two facts are not rows, and a host passes them: which keys hold the duty `assure:age`, and which persons a node carries the occurrence of.
A guardian's binding is the kernel's owner-binding over the ward's key; in the model it carries four statements (`age.statements`): `ward` (the ward's own key states that it is placed in a minor band),
`adult` (the guardian's own key states that it is an adult at the provider level), `yes` (the standing guardians of its past who state they agree) and `supersedes` (the binding it replaces).
An acceptance of a duty seat carries one member: that its signer is an adult.

## 2. The rules

### 2a. The bands

**R1. There are four bands, ordered by age: under 13, 13 to 15, 16 to 17, adult.** The three below adult are the minor bands.
> "Autonomy MUST increase monotonically across bands; protections MUST NOT taper before 18." (CC 3.4.13, Q1)

> "Each finer band implies `minor`." (CC 3.4.13, Q1)

**R2. A row may also state the coarse token `minor`.** It is the token of a deployment that cannot tell the band.
> "`minor` is the coarse token a deployment that cannot resolve the band emits; the three sub-bands are finer and imply it." (CC 3.4.11)

(It is read as under 13 wherever a rule reads a sub-band: answer 8 (a).)

**R3. Under 13 and 13 to 15 need a guardian's co-signature for any action at community scope; 16 to 17 may act alone.**
> "Under-13 and 13–15 MUST require guardian co-sign for any community-scope action." (CC 3.4.13, Q1)

> "Band 16–17 MAY act solo at community scope." (CC 3.4.13, Q1)

**R4. The age is never estimated by the node.**
> "A node MUST NOT estimate a person's age from what they read, write or do." (CC 3.4.13, Q1)

### 2b. Several entries of one person: how they resolve

**R5. All the entries of a person are read together; the highest level on record decides, and an entry of a witness outranks the person's own.**
> "A consumer resolving an identity's age-assurance MUST union both prefixes and take the highest level on record." (CC 3.4.11)

> "A witness-emitted `age_assurance:*` (provider/government) OUTRANKS a subject `age_self_declared:*`, with one exception." (CC 3.4.11)

The levels rise: self, then provider, then government. A government entry outranks a provider entry whatever the dates.

**R6. The one exception: the person's own declaration of a lower band lowers the reading, and never raises it.**
> "A subject's declaration of a lower band lowers the reading and never raises it (CC 3.4.13)." (CC 3.4.11)

**R7. An entry at the self level alone never reaches a verified level, and opens no gate that asks one.** (The text still says "graduates nobody"; the steward's ruling of 2026-12-11 is that a person's own `adult` is enough for community scope for now. Answer 3 and section 7, "The two earlier rulings".)
> "A `self`-level row MUST NOT graduate a user up a band, because `self` is unfalsifiable (CC 3.4.11)." (CC 3.4.13, Q1)

> "Graduating up requires a witness-reserved `age_assurance:*` row." (CC 3.4.13, Q1)

**R8. No entry at all reads as the youngest band where a band is needed to decide what a person may see or do.**
> "Absence of any row resolves to None, which MUST be treated as the most-protective band, `under_13` (CC 3.4.13 fail-secure) — see the gate." (CC 3.4.11)

> "Absence, "declined to state" and unknown assurance MUST resolve to the most-protective band (under-13, co-sign)." (CC 3.4.13, Q1)

**R9. But a person with no entry is not "placed in a minor band".** That one reading is for the node's announcement, the owner, and the guardianship rule (R16, R17, R20).
> "A person with no age assurance on record is not placed in a minor band (CC 3.4.13)." (CC 3.2)

**R10. Who may sign which entry.** An entry at the provider or government level is signed by an age assessor who is not the subject; the person's own entry is signed by a key that acts for them.
> "A subject MUST NOT emit on `age_assurance:`; a row by any other signer concludes nothing at admission, a consumer re-checks, and a producer MUST NOT emit." (CC 3.4.11)

> "Admitted iff the signer acts for the subject (the subject's own occurrence or an admitted occurrence of it)." (CC 3.4.11)

> "`self` is not a value of `{level}` and a producer MUST NOT emit `age_assurance:self:*`; a consumer MUST reject it as malformed rather than reading it as a self-declaration." (CC 3.4.11)

**R11. An entry is the person's, not a device's.** Any key of the person's own list reads it.
> "An age-assurance row names the identity, never a device." (CC 3.4.13, Q1)

**R12. A declared band stays with its person.** It is held on the person's own nodes, and nobody is told it.
> "An `age_self_declared` row is placed at `cohort_scope: self`, and no wider." (CC 3.4.11)

> "A surface that gates on age is answered yes or no for its own rule by the node that holds the row, and is never told the band." (CC 3.4.11)

> "A row is on record at a node that holds it, so the floor is kept by the nodes that hold the row, and no other node is told the band." (CC 5.4.6)

The model, in the answers' words: each signer's newest entry stands, and at one instant the younger band stands, also between two entries of one signer (answer 4);
among the entries of the highest level on record the later date stands, and at one instant the younger band (answer 9); a withdrawal takes its entry out (answers 5, 17); no entry ends by its own date (answer 7).

### 2c. Leaving the minor band

**R13. Leaving a band the witnesses set needs an assured entry.** A claim of adult that a witness's entry contradicts must clear the provider level; the person's own `adult` never lowers a witness's band up. Where no witness's entry stands and no guardian's binding stands, a person's own newest entry decides (answer 3 (b), (c)).
> "To exit is to claim adult to unlock adult capability / `content_class:adult`." (CC 3.4.13, Q3)

> "Self-declaration is insufficient: the claim MUST clear ≥ `age_assurance:provider:adult`." (CC 3.4.13, Q3)

> "A `self`-level `adult` row graduates nobody up a band and satisfies no verified-level requirement (CC 3.4.13)." (CC 3.4.11)

**R14. Entering needs nothing but the person's word, and the person is never sent to an assessor to be protected.**
> "A child MUST NEVER be forced through provider/government assurance merely to be protected." (CC 3.4.13, Q3)

> "This is a down-ratchet only: self-declaration MAY lower access / raise protection, never the reverse." (CC 3.4.13, Q3)

(The person's own later word, or a withdrawal of it, leaves the band where no witness's entry and no guardian's binding says otherwise: answer 3, the steward's decision.)

### 2d. An owner must be an adult (issue #105)

**R15. An owner must be an adult, and a binding whose owner is placed in a minor band counts for nothing, at every scope; it is read on the owner's own node.** On another node the owner's band is not read: the owner's own key cosigns the binding, and the owner's node signs it only where no row on record places its person in a minor band (answer 10's principle).
> "An owner MUST be an adult, and a minor's nodes are owned by a guardian." (CC 3.2, "Who may be an owner")

> "A binding whose owner a row on record places in a minor band counts for nothing." (CC 3.2, "Who may be an owner")

There is no carve-out by scope: the binding at `self` counts exactly when the binding at `federation` does.

**R16. An owner with no band on record counts.**
> "An owner with no band on record counts, as the fail-secure rule of CC 3.4.13 lets them announce" (CC 3.2, "Who may be an owner")

**R17. The reading of who an owner is stays the kernel's.** A person, registered as `user`, who is not steward-bound: the kernel's `owner_qualifies` asks that first; the band is asked after it, on the owner's own node (`owner_qualifies_own`).
What issue #105 left open: a retracted minor row places nobody (the band reads over the rows that stand: R5 to R14), and a binding whose owner's band becomes minor after it stops counting, and counts again if the row is withdrawn (it is a standing reading of the rows held). The refusal's name is not in the text.
> "a `federation_keys` identity with `user` in its `identity_type` that is not itself steward-bound." (CC 3.2, "Who may be an owner")


### 2e. A node that carries a minor is not announced at federation scope

**R18. A node that carries the occurrence of a person placed in a minor band never carries a federation-scope owner-binding, whoever owns it.** The node is the person's own, and reads its own persons' bands; the owner's band is not read.
> "A node that carries the occurrence of a `user` key a row on record places in a minor band never carries one at `federation`, whoever owns it." (CC 3.2, "Where the row is placed")

> "So a node that carries the occurrence of a `user` key a row on record places in a minor band MUST NOT carry a federation-scope owner-binding, whoever owns it." (CC 5.4.6)

> "Its node does not sign one, and a node that receives one keeps it and does not serve it at `federation` (CC 5.4.6)." (CC 3.2, "Where the row is placed")

**R19. Where one already stands when the entry arrives, the node withdraws it, and states no reason.** It is asked again at every arrival, so a retraction that lifts the band lets the node be announced again.
> "Where such a binding already stands at `federation` when the row arrives, the person's node withdraws it, and the withdrawal states no reason." (CC 5.4.6)

**R20. A person with no entry may be announced.** This is the one exception.
> "A person with no age assurance on record is not placed in a minor band, and their node MAY be announced, which is the one exception the fail-secure rule of CC 3.4.13 states." (CC 5.4.6)

> "So this floor binds only a person a row on record places in a minor band, and a minor with no row on record can be announced and found." (CC 5.4.6)

### 2f. Guardianship

**R21. Admission.** A guardian's binding over a person counts by the statements it carries, and no node reads an age entry of another person: the ward's own key states that its person is placed in a minor band (its node does so only where a row on record places the person so; their own word is enough for that), and the guardian's own key states that it is an adult at the provider level (its node does so only where the guardian's band reads adult at that level; at the government level for a high-impact power).
> "The ward's `minor` band may rest on `age_self_declared`." (CC 3.2, "User-target admission rule")

> "The steward's `adult` band MUST rest on `age_assurance:provider:adult` or higher, and the guardianship relationship to that child MUST be verified (CC 3.4.13 Q3)." (CC 3.2, "User-target admission rule")

> "A user-target binding where `S` is a minor, or where the agreeing signer is not the steward, concludes nothing." (CC 3.2, "User-target admission rule")

> "Adulthood alone is necessary but not sufficient: a verified stranger is not a guardian." (CC 3.4.13, Q3)

The guardian's binding is the kernel's owner-binding over the ward's key, the row the text says `is_steward_bound` folds. The model reads it with `seat.Seats`.
The relationship to the child is shown by the statements the binding carries, and by no further row (answer 13). A ward with no entry declares first: their own node states "minor" only where a row places them (answer 10).

**R22. A person placed in a minor band must have a live guardian; one who has none must not operate.**
> "No `user` identity that a row on record places in a minor band operates without a live adult steward." (CC 3.2, "Guardianship rule")

> "A person with no band on record is governed by the fail-secure rule of CC 3.4.13." (CC 3.2, "Guardianship rule")

> "A minor left with no live steward-binding (each superseded-without-replacement or withdrawn) is steward-less and MUST NOT operate until re-stewarded — fail-secure, identical in posture to a steward-less `node`/`agent`." (CC 3.2, "Guardianship rule")

> "A guardian-less minor whose band is on record goes dark for general operation, fail-secure (guardianship clause, CC 3.2)." (CC 3.4.13, Q4)

> "So a person with no assurance on record uses their own and their family's scopes freely, and acts at community scope only with a guardian's co-sign or once a `provider`-rung row is on record." (CC 3.4.13, Q1)

The help and report path stays open for the guardian-less minor (CC 3.4.13 Q4); that is the hosts' and is not modelled.

**R23. Step-down.** The guardian's own withdrawal ends their binding.
> "a `withdraws` (CC 2.4.1.1) by the current steward (or by a subject with revocation authority over the binding) ends it." (CC 3.2, "Guardianship rule")

**R24. A change of guardian.** A new guardian's binding replaces the old one only by the old guardian's step-down (held, whether or not the new binding has it in its past: answer 15) or by a court's order that names the new guardian. The new guardian's signature alone displaces nobody, and adds nobody where the child has a guardian: a binding beside a standing guardian counts with the statement of every such guardian (answer 14).
> "A new guardian's `delegates_to` carried as a `supersedes` (CC 2.4.1.1) replaces the prior binding only where the current steward has signed its own step-down or a court's order names the new guardian." (CC 3.2, "Guardianship rule")

> "A new guardian's signature alone displaces no one." (CC 3.2, "Guardianship rule")

> "Changing the guardian set is the highest bar: adding a guardian, or removing one who has not withdrawn, requires M-of-N authorisation plus verification of parental responsibility (per Q3; CC 2.7.5)." (CC 3.4.13, Q7)

**R25. A court's order.** It is attested by the people it binds, and which of them admit it turns on the child's band, read on the child's own node. The named guardian always attests with another. A node decides no custody. An order displaces the guardian it names as displaced, on that guardian's attestation with the named guardian's; the other guardians stay (answer 16). Which band a node other than the child's own reads for the table is open (section 6).
> "A court's order is attested by people it binds, under their own keys; which of them admit it turns on the minor's band (the table below)." (CC 3.2, "Guardianship rule")

> "the named guardian and the guardian it displaces. The minor's word opens the contest and does not count toward the order" (CC 3.2, table, band `under_13`, or none)

> "the named guardian and either the minor or the guardian it displaces" (CC 3.2, table, band `13_15`)

> "the named guardian and the minor; or the named guardian and the guardian it displaces, unless the minor has attested a refusal" (CC 3.2, table, band `16_17`)

> "A node estimates no age: where no band is on record the minor is treated as the youngest." (CC 3.2, "A contested guardianship")

> "A child's word may be pressed from them by either adult, so it never admits an order alone." (CC 3.2, "A contested guardianship")

**R26. A contested guardianship.** It stands while an attestation of an order is held, the order is not admitted, and the current guardian has not stepped down. The child is heard at any age.
> "A guardianship is contested while a node holds an attestation of a court's order by a person the order binds, the order is not yet admitted, and the current guardian has not stepped down." (CC 3.2, "A contested guardianship")

> "A minor's own attestation opens a contest, whatever band is on record and where none is." (CC 3.2, "A contested guardianship")

> "A contest ends when the current guardian steps down, when the order is admitted, or when every attestation that opened it is withdrawn." (CC 3.2, "A contested guardianship")

**R27. While a contest stands the child is not cut off, and the powers freeze.** A guardian's co-signature of the child's act within the floor still counts; no co-signature of a widening does (answer 2).
> "While the contest stands the minor keeps operating under the floor of CC 3.4.13." (CC 3.2, "A contested guardianship")

> "While the contest stands no new act of either guardian over the minor is admitted: no new delegation, no new grant of the minor's content to a guardian, no change to a group the minor is in." (CC 3.2, "A contested guardianship")

> "Opening a contest raises the safeguarding report of CC 3.4.13 to the mandated-report endpoint." (CC 3.2, "A contested guardianship")

**R28. Two guardians.** Each has a binding of their own; one live guardian binds the child; a child with a guardian left is never orphaned.
> "A minor may have more than one guardian, each by a binding of their own (CC 3.4.13 Q7)." (CC 3.2, "Stewardship by kind of key, and the guardianship of a minor")

> "`is_steward_bound` reads a minor's guardian bindings as a set, so one live guardian binding binds the minor (CC 3.4.13 Q7)." (CC 3.2, "Stewardship by kind of key, and the guardianship of a minor")

> "The minor is never orphaned while ≥1 live adult guardian remains." (CC 3.4.13, Q7)

**R29. With two guardians, one may tighten alone; loosening needs all.**
> "Protective actions are unilateral: any single live guardian MAY immediately tighten scope, narrow capabilities, or revoke exposure back to the strict floor." (CC 3.4.13, Q7)

> "Exposure-increasing actions require consensus: scope-widening / capability-grant requires the full configured M-of-N co-sign (default: all live guardians; never fewer than 2 where N≥2; CC 2.7.5)." (CC 3.4.13, Q7)

> "Revocation by one of N: when a guardian withdraws their own binding (`withdraws`), that withdrawal is also their tightening under rule 1, and it lowers no count already met (CC 2.7.5)." (CC 3.4.13, Q7)

> "A contested party MUST NOT mint co-guardians to manufacture a quorum or dilute a pending protective veto." (CC 3.4.13, Q7)

**R30. Guardian powers fail closed.**
> "Guardian grants are revocable and re-attested via `supersedes`/`withdraws`." (CC 3.4.13, Q3)

> "On any verification failure or ambiguity, guardian powers fail closed and the child's protective floor remains in force." (CC 3.4.13, Q3)

### 2g. Under 16: the guardian's co-signature

**R31. An act of a person under 16 stands only with a live guardian's co-signature.** The band is read as in R8, so a person with no entry needs it too. A person of 16 or more acts alone; an adult needs none, and a person's own `adult` counts as one where no witness's entry and no guardian's binding says otherwise.
(R3 has the sentences.) The co-signature is the signature of a guardian who was live when they signed; a later step-down does not void it.

**R32. Its form: a further statement over the act's own payload (CC 2.6.1.9), by a live key of a guardian, naming that guardian's binding under `refs.also.under`** (answer 2). One standing guardian's is enough for an act within the floor; a widening takes all of them (R29). The minor's own node reads it before it places the act at community scope. The model's row is `gcosign` (`of`: the act, `under`: the binding).
> "Some rules the text states have no form in the rule tables" (CC 8.3.4)

(CC 8.3.4 lists this form open; the answer gives it. The source sentence runs on: "Some rules the text states have no form in the rule tables, among them the reversal or lift that spares a takedown's withheld bytes, a stalled roster's recovery widening, a self-declared lower age band, and an occurrence's build check.")

> "No row carries the co-sign of Q7 for a guardian who speaks there for a ward." (CC 8.3.4, table, "A public room's seat for a person with no age row, and a ward with several guardians")

**R33. Co-signature is not the end of care: it is paired with the safeguarding path.**
> "Guardian co-sign MUST be paired with the WBD safeguarding path (Q4/Q7) for safeguarding-sensitive actions." (CC 3.4.13, Q1)

(The path is the hosts'; not modelled.)

### 2h. A minor in a public room

**R34. A person placed in a minor band takes part in a public room only through a guardian's seat. Their own key is never on the roster, and their own acceptance never counts at the door. A person with no entry takes no seat either: their own node signs no acceptance of a public room's seat until an `adult` entry is on record, and their own declaration is enough for that (answer 12). It is asked on the asking node's own person.**
> "A person a row on record places in a minor band takes part in a public room (CC 3.2 `public`) only through a guardian's seat." (CC 3.4.13, Q5)

> "The guardian holds the seat and is the one on the room's public roster." (CC 3.4.13, Q5)

> "The minor's own key is never on a public room's roster." (CC 3.4.13, Q5)

> "The minor's own acceptance never counts at a public room's door." (CC 3.4.13, Q5)

> "This binds every minor band." (CC 3.4.13, Q5)

> "In a public room (CC 3.2) a joiner's acceptance counts only from a key whose occurrence sits on a node with a live federation-scope owner-binding." (CC 4.4.3.6)

**R35. What the minor says there is a row the guardian's key signs.**
> "What the minor says there is a row the guardian's key signs, and the guardian answers for it." (CC 3.4.13, Q5)

> "A teen in `16_17` who acts solo at community scope speaks in a public room only by the guardian's signature." (CC 3.4.13, Q5)

**R36. A row the room serves names neither the minor's key nor the band.**
> "A row the room serves MUST NOT name the minor's key or carry the minor's age band." (CC 3.4.13, Q5)

(How a guardian speaks there for a ward with several guardians stays open: section 6.)

### 2i. The gate on adult content

**R37. General content is seen by everyone; adult content only by a reader whose band is adult at a verified level.**
> "`general`-class content is visible to everyone (protective ≠ prudish)." (CC 3.4.11)

> "`adult`-class content is visible ONLY to a viewer whose band is `adult`." (CC 3.4.11)

> "The band opens this gate only at a verified level, `provider` or `government` (CC 3.4.13 Q3)." (CC 3.4.11)

**R38. A minor band, a declined answer, an unknown assurance and an absent one are all blocked.**
> "A `minor` band, a "declined to state", and an "unknown"/absent assurance ALL resolve to the protective `minor` default and are BLOCKED." (CC 3.4.11)

**R39. The person's own word does not open a gate that asks a verified level; a sensitive space needs one.** It opens community scope (the ruling of 2026-12-11) and nothing that asks `provider` or `government`.
> "A sensitive space MUST require a verified level (`provider`/`government`); bare `self` does NOT satisfy it." (CC 3.4.11)

> "`self` is the `age_self_declared` rung and opens no verified gate, and a `provider` or `government` rung carries no further qualifier (CC 3.4.11)." (CC 4.4.3.36)

A rating may ask a higher level than the provider's (the function takes the level asked).

**R40. The gate decides visibility only. It tells no band, and it never slashes.**
> "The gate decides visibility only; it MUST NOT fire `slashing:*` on a mismatch." (CC 3.4.11)

> "A misdeclared age NEVER fires `slashing:*` alone." (CC 3.4.11)

### 2j. What the text rules, and must stay

**R41. No count and no lock reads an age entry.** (`check_age.py` reads the model's `seat.py`, `window.py`, `consent.py` and `key_end.py` for it; the crate's test reads the source of the counts the same way.)
> "No count and no lock reads an age row, since two nodes that hold different age rows would then seat different holders (CC 4.5.13)." (CC 3.2, "A minor is a ward")

> "It reads no age row: a minor's bar is their own node's (A minor is a ward, below)" (CC 3.2, "Three readings of the row")

**R42. A moderator seat a minor took counts until the members recall it.**
> "So a duty seat taken through a client that ignores the bar counts on every node until the members recall it (CC 4.5.13, modified clients)." (CC 3.2, "A minor is a ward")

> "A member a row places in a minor band takes no duty seat at their own node (CC 3.2)." (CC 4.5.13, "Modified clients")

> "Where a client ignores that bar, the seat counts on every node until the members recall it." (CC 4.5.13, "Modified clients")

**R43. The person's own node bars a duty seat for them.** It bars where it holds a minor-band entry about them (assured or their own, live, retracted or replaced) and holds no assured adult entry that stands; it also bars while the person's band reads minor (answers 4, 11). Their own declaration of adult lifts nothing. The bar is read over the entries held, with the band as a second reason.
> "A node bars a duty seat for its own person where both of the following hold:" (CC 3.2, "A minor is a ward")

> "it holds a `minor`-band age row about that person, assured or `age_self_declared`, live or retracted;" (CC 3.2, "A minor is a ward")

> "it holds no assured `adult` age row about that person (the `age_assurance:*` rung, CC 3.3.12)." (CC 3.2, "A minor is a ward")

> "A node so barred signs no acceptance of a duty seat for that person, a conferral's or an election's, and a self-declared `adult` lifts nothing." (CC 3.2, "A minor is a ward")

> "A declared band is held on its person's own nodes alone (CC 3.4.11), so the bar is kept there and nowhere else." (CC 3.2, "A minor is a ward")

> "A user with no age row takes ordinary `delegates_to` admission." (CC 3.2, "A minor is a ward")

**R44. Seating reads no age entry; the acceptance states the holder is an adult.** Whoever accepts a conferred or elected duty seat states that they are an adult: one member of the acceptance, and no band. An acceptance without it takes no seat. A founding record is no acceptance and states nothing. A count reads the member in the row, so it still reads no age row (answer 1, and the steward's decision). The member's name and the refusal's name come with the `rc26` text.
> "Seating does not require the holder's age declaration, and that is listed open (CC 8.3.4)." (CC 4.5.13, "Modified clients"), which the answer closes
> "The remedy under design is a member of the acceptance that the one seated states. An acceptance without it would conclude nothing, and a false one would be a signed false statement the members can act on." (CC 8.3.4, "Modified clients: a duty seat taken by a minor")

## 3. The functions of the model

Every function says on whose node it is asked (the first line of its doc; `age.NODE` names the one parameter it may read an age entry of). No function reads the age entry of another person.

| Question | Function in `age.py` | Asked on | Rules | Reads of the kernel |
|---|---|---|---|---|
| The band of a person over the rows held | `band_of(S, own, assessors, at_row, t)`; `reading(band)`; `placed_minor`; `assured_level` | `own`'s own node | R1 to R14 | `consent.person_over` for who signs for whom |
| Whether an owner qualifies (#105) | `owner_qualifies(S, owner)`; `owner_qualifies_own(S, owner, assessors, scope)` | any node (kernel's reading only); the owner's own node | R15 to R17 | `seat.owner_qualifies` first |
| Whether a node may be announced at federation scope | `announce_ok(S, carried, ...)`; `must_withdraw` | the node that carries `carried` | R18 to R20 | none: the host passes `carried` |
| Whether a binding's statements admit a guardian | `guardian_admitted(S, ward, guardian)` | any node: no age entry is read | R21 | the binding's own fields |
| Whether a key states "adult" on a binding | `guardian_states_adult(S, own, assessors, high_impact)` | the guardian's own node | R21 | none |
| Who a person's guardians are | `guardians_of(S, ward, assessors, at_row, band)`; `guardian_required`; `may_operate` | any node by the statements; the ward's band is read only for a court order's table, on the ward's node (`band=OWN`) or as given | R21 to R24, R28 | `seat.Seats.holders("owner", ward)` |
| Whether a guardianship counts | `guardianship_counts(S, ward)` | the ward's own node | R21 (answer 6) | none |
| A court's order, a contest, the freeze | `order_admitted`; `contested`; `power_admitted` | as `guardians_of` | R25 to R27 | the same |
| Whether an act of a person under 16 has its guardian's statement | `cosigned(S, act, ward, assessors, widening, at_row, band)`; `protective_ok` | the ward's own node | R3, R29, R31, R32 | `guardians_of` |
| Whether the asking node's person may take a public seat | `public_seat_ok(S, own)`; `public_speech_ok`; `served_row_ok` | the asking node's own person; the minor's node; any node | R34 to R36 | `guardians_of` |
| Whether content is gated for a reader | `gate_open(S, reader, class, required, assessors)` | the reader's own node | R37 to R40 | none |
| The person's own node bars a duty seat | `bars_duty_seat(S, own)` | `own`'s own node | R43 | none |
| An acceptance of a duty seat takes a seat | `acceptance_takes_seat(row, how)` | any node: it reads the member in the row | R44 | none |
| No count reads an age entry | `duty_seat_counts` (the seat's own answer) | any node | R41, R42 | `seat.Seats.stands` |

A function takes a state `S` (the concluded rows), and where it matters `at_row`, the row whose past is read. It answers `True`, `False` or a band. No function answers "asked" any more.

## 4. What the check holds

`check_age.py`: 217 cases. Each is read in every arrival order (all orders where the case has five rows or fewer; else 32 orders, including the two ends). A row that names a row not yet
held waits for it, as the kernel's `kept` says, so a retraction that comes first has no effect until its entry comes.
86 planted breaks (names in `age.MUT`), each run over a sample of the arrival orders (12 orders where a case has five rows or fewer, else 7, the two ends among them); each fails some case.
Every answer of section 7 has a case and a planted break. 2 cases carry a point of section 6 (they show what the model takes while the text is silent).
Two source checks: (1) `age.py`'s syntax tree is read, and a function that reads an age entry of a person other than the one whose node asks it (`age.NODE`) fails the check, as does a function with no
entry in `age.NODE` or with a doc that does not begin "Asked on"; (2) the model's `seat.py`, `window.py`, `consent.py` and `key_end.py` are read, and the check fails if any reads an age entry (R41).

The cases of the guardian situations the roadmap's gate names:

| Situation | Cases (by their start) |
|---|---|
| Admission | "admission: a binding that carries the ward's statement and the guardian's"; "answer 13" (the guardian's own node states adult: provider, government, own declaration, minor); a binding without the guardian's statement; "answer 10" (a ward with no entry, a self-declared band, an adult) |
| Step-down | "step-down: the guardian's own withdrawal ends it"; "answer 15" (a binding that carries a `supersedes`) |
| A change of guardian | a binding beside a guardian with no statement, with it, with the statement of a key that is no guardian; a third that needs both; a replacement by its own signature; a replacement with the statement only |
| A court's order | "13_15: the named guardian and the ward admit the order", "...and the displaced guardian", "...alone"; under_13; no band on record; 16_17 with and without the ward's refusal; "answer 16" (three guardians, two orders, an order that removes one of two) |
| A contested one | the contest opens (the ward's word, at under_13 and at none); it ends (step-down; every attestation withdrawn; the order admitted); a stranger's attestation opens none; the powers freeze |
| Two guardians | two bindings; an ordinary act with one co-signature; a widening with one co-signature and with both; one tightens alone; one steps down |
| Co-signature | every band; a stranger's co-signature; a co-signature that names no binding or another guardian's; a guardian who stepped down before and after signing; during a contest |

## 5. Where the model and the two TLA+ models differ

The two TLA+ models are `MinorSuspend.tla` and `StandingProtection.tla` (`models/tla/`). Where they and the answers differ, the model follows the answer.

1. **The self rung has one signer: the person.** The TLA+ models give the self rung one signer (`T`, signer 0). So do the model's. `age.py` means the *person*: a declaration signed by any device of the person's list is the person's, and the newest of them stands (CC 3.4.13, Q1: "An age-assurance row names the identity, never a device."; answer 8 (b)). The plant `self_per_key` reads it per key.
2. **A withdrawal is read by its signer.** The TLA+ models give a withdrawal no signer. The model counts it where the entry's author signed it, or its subject (the table of the two ladders: "withdraw: author, subject"); but nothing the subject signs raises the reading (answer 5). A recant is read as its author's withdrawal (answer 17), which the TLA+ models do not have.
3. **A withdrawal names its entry.** In TLA+ a withdrawal may be held before its entry. In the kernel's causal layer a row that names a row waits for it; the end state is the same.
4. **The coarse token `minor`.** The TLA+ rows carry the three sub-bands only. The model reads `minor` as `under_13` (answer 8 (a)).
5. **At one instant the younger band stands, also between two entries of one signer (answer 4).** The TLA+ models take the lowest id between two entries of one signer at one instant (`CurrentAt`: CC 3.5.1 rule 3). The model follows the answer: among the entries of one signer at one instant the younger band stands (an older one at the same band: the lowest id, only so that the pick repeats). The plant `tie_lowest_id` is the TLA+ reading.
6. **A person's own `adult`.** The TLA+ models never let the person's own row raise the band. The model follows the ruling of 2026-12-11 and answer 3 (b): the person's newest entry stands, so their own `adult` replaces their own older minor band, and with no witness entry the band reads `adult` at the self level. It opens no gate that asks a verified level, and while a guardian's binding stands it raises nothing.
7. **What ends a guardianship.** `StandingProtection` P11: it ends only when the band reads adult, which needs an assured (witness) current row. The model follows it (answer 6): `guardianship_counts` is false where the ward's band reads `adult` at a verified level, on the ward's own node; a step-down, a `withdraws` and an admitted order end it by the kernel's own readings.
8. **The void and the suspension are gone.** `MinorSuspend` (rc21) decided whether a duty seat counts; the text now rules no count reads an age row (R41). The model keeps `band_of(..., t)` (the reading at an instant) for the date rules and for nothing else. The own-node bar (R43) reads the entries held, and the band as a second reason (answer 11). The void of the vendored copy of `MinorSuspend` (`VoidAt`) is not read.
9. **The Lean model** (`formal/age_assurance/AgeBand.lean` in the Constitution) took, among the entries of the top level, the most protective, with no date. The model follows the TLA+ models and answer 9 (the Constitution session rewrites the Lean file to agree).
10. **Expiry.** The TLA+ models read no end date ("expires_at never changes the band"). The model is the same; answer 7.
11. **Not built:** the reading of a person's nodes other than the one given (no node reads another person's entry, so there is none to build).

## 6. Asked

Three points stay open. The answers list them at the end; they are CC 8.3.4's too. Each is worded as the Constitution session worded it, and the model decides none of them:

1. "which band a node other than the minor's own reads for a court order's table"
2. "the guardian's statement in a private room, where a roster seats voices"
3. "with several guardians, whose word a guardian needs to speak for the ward in a public room"

Where the model has to take something to go on: for 1, `order_admitted`, `guardians_of`, `contested`, `power_admitted`, `cosigned` and `public_speech_ok` take the band as an argument (`band=`); asked on the minor's own node it is `OWN`, the reading of the minor's own band; on any other node the host gives one, and the model does not say which (a case passes each of two bands to show it is read). For 2 the model has no function: nothing reads a guardian's statement in a private room. For 3 `public_speech_ok` takes any one live guardian's signature (a case marks it); the answers leave open whose word is needed.

## 7. The answers

Each answer is cited as "the Constitution session's answer of 2027-01-01 on CIRISConstitution#338" (the comment "Minors: the seventeen answers"), and as "the steward's decision" where the steward decided (1, and 3 (b) and (c): "The steward's decisions on the two points put to him, 2027-01-01"). They were derived from the text, the steward's earlier rulings and the models, and "the steward may overturn them (#328)". The sentences they quote are given below. Each is checked against the `rc26` text (branch `rc26`, commit `4783cfd`, 1.0-rc26): where it is in `rc26` it is quoted from there with its CC number; where it is not (the answer says "The sentences of CC 3.4.11, 3.4.13 and 3.2 follow in 1.0-rc26"), it is quoted from the comment and marked "not in `rc26` yet".

**The two earlier rulings the first page did not have.**
- *2026-12-11, the steward's own:* "a person's own `adult` declaration is enough for community scope for now, until blind age verification is widely available. It opens no gate that asks a verified level. It never reached the text, which still says that a `self`-level `adult` 'graduates nobody'. The text is wrong there, and rc26 corrects it." (the answer of 2027-01-01, not in `rc26` yet). The `rc26` text still says: "A `self`-level `adult` row graduates nobody up a band and satisfies no verified-level requirement (CC 3.4.13)." (CC 3.4.11). Built: `band_of` reads the person's own `adult` as `adult` at the self level where no witness entry stands and no guardian's binding stands; `cosigned` takes it as an adult's; `gate_open` and `guardian_states_adult` ask the verified level and it does not pass; `public_seat_ok` takes it. Plants `self_adult_never`, `gate_self_adult_opens`, `public_self_adult_unread`.
- *2026-11-20, on which age entry stands:* "these are the rules your two TLA+ models carry. They are the text's, and rc26 states them." (the answer; `rc26` at `4783cfd` has the model `formal/age_assurance/age_band.py` with them, and not the sentences). Built as answers 4 and 9.

**The principle.** "A band stays with its person (CC 3.4.11). So every age leg is read on the person's own node, and no node reads another person's age entry. What other nodes read is the statements a row carries. That is why no count reads an age row, and it is the answer to questions 1, 2, 10, 12 and 13." In `rc26`: "A declared band stays with its person (normative). An `age_self_declared` row is placed at `cohort_scope: self`, and no wider. Only the person's own session on their own node reads it, and no route serves a band by another's key." (CC 3.4.11). Built: `age.NODE`, the source check of section 4.

**1. The age statement on a seat's acceptance.** The steward's decision: "Minors 1: whoever accepts a duty seat states that they are an adult." The Constitution session's answer of 2027-01-01: "Yes. The acceptance of a conferred or elected duty seat states that its signer is an adult: one member, and no band. An acceptance without it takes no seat. A count reads the member in the row, so it still reads no age row. A founding record is no acceptance and states nothing. The member's name and the refusal's name come with the text." (not in `rc26` yet; `rc26` has the open row: "The remedy under design is a member of the acceptance that the one seated states. An acceptance without it would conclude nothing, and a false one would be a signed false statement the members can act on." CC 8.3.4). Rule R44. Built: `acceptance_takes_seat(row, how)` (the member is `adult_stated`, a stand-in name). Plants `acceptance_unstated_takes`, `founding_needs_statement`. **What the seat rule has to ask** (the crate's seat rule is not changed here): for an acceptance of a conferred or elected duty seat (not a founding record, not a membership acceptance): does the row carry the member that states its signer is an adult (a bool, true)? If not, the acceptance concludes nothing and takes no seat. No age row is read, and no count reads an age row. The name of the member and of the refusal come with the `rc26` text.

**2. The form of a guardian's co-signature.** Answer: "A further statement over the act's own payload (CC 2.6.1.9), by a live key of a guardian. The act names that guardian's binding under `refs.also.under`. One standing guardian is enough for an act within the floor, and a widening takes all of them (Q7 rule 2): as your model has it. The minor's own node reads it before it places the act at community scope. While a contest stands, the co-sign of an act within the floor still counts, or the child would be cut off. No widening does." (not in `rc26` yet). In `rc26`: "While the contest stands no new act of either guardian over the minor is admitted: no new delegation, no new grant of the minor's content to a guardian, no change to a group the minor is in." (CC 3.2, "A contested guardianship"). Rules R27, R29, R32. Built: `gcosign(id, signer, of, under)`; `cosigned` reads it on the ward's node. Plants `cosign_without_under`, `cosign_all`, `cosign_frozen_in_contest`, `widening_in_contest`.

**3. A self-declared lower band, and a person's own way out.** Answer: "(a) Yes, it stands until the person replaces or withdraws it. (b) Yes: the person's newest entry stands, so their own `adult` replaces their own earlier minor band, and with no witness entry it reads `adult` at the self level. (c) Yes, the author's withdrawal restores. One exception to (b) and (c): while a guardian's binding stands, the person's own `adult` raises nothing. A ward does not leave a guardian by their own word." The steward's decision for (b) and (c): "somebody who said 'I am a minor' may later say 'I am an adult', unless a guardian's binding stands or a witness's entry says otherwise." (neither in `rc26` yet). Rules R6, R13, R14. Built in `band_of` (the ward flag comes from the binding's statements). Plants `self_adult_never`, `ward_adult_raises`, `retract_unread`, `self_raises`.

**4. An entry that was replaced.** Answer: "By its date, with no `supersedes` edge needed: each signer's newest entry stands. At one instant the younger band stands, also between two entries of one signer. That last point differs from your TLA+ models, which take the lowest id. A replaced minor entry still counts for the bar on a duty seat." (not in `rc26` yet). Section 5, difference 5: **the model follows the answer and not the TLA+ models at this one point.** Built in `_current`, `bars_duty_seat`. Plants `tie_lowest_id`, `tie_highest_id`, `oldest_row_stands`, `bar_live_only`.

**5. Who may withdraw an age entry.** Answer: "Yes, the subject may withdraw an assessor's entry (CC 2.4.1.1 rule 2: the family is not on the kept list). But nothing the subject signs raises the reading. So a withdrawn `adult` entry is gone, and a withdrawn minor-band entry still lowers. The author's own withdrawal restores." (not in `rc26` yet). In `rc26`: "a key `T` names in `subject_key_ids` | `T`'s family is not on the kept list" (CC 2.4.1.1, rule 2). Built in `_retracted`. Plants `subject_withdraw_raises`, `subject_withdraw_unread`, `retract_any_signer`.

**6. What ends a guardianship at 18.** Answer: "It stops counting where the ward's band reads `adult` at a verified level, and counts again if that entry is withdrawn: it is a standing reading of the rows held (the ruling of 2026-11-20). A step-down, a `withdraws` and an admitted order end it too. The ward's own `adult` never does." (not in `rc26` yet). Built: `guardianship_counts`, asked on the ward's own node. Plants `guardianship_never_ends`, `guardianship_ends_self_adult`.

**7. Does an age entry end by its own date?** Answer: "No. An entry stands until its signer replaces or withdraws it, and `expires_at` is not read for it." (not in `rc26` yet). Built: unchanged. Plant `expiry_read`.

**8. The coarse token `minor`, and several devices.** Answer: "(a) `minor` is read as `under_13` wherever a rule reads a sub-band. (b) One signer, the person." (not in `rc26` yet). Built: `_fine`; the person as the signer of the self rung. Plants `coarse_kept`, `coarse_token_unread`, `self_per_key`.

**9. Ties between assured entries.** Answer: "The TLA+ rule: the highest level decides, whatever the dates. At one level the later entry decides, and at one instant the younger band. The Lean file is rewritten to agree." (not in `rc26` yet). Built: `_witness_row`. Plants `protective_top`, `levels_merged`, `tie_band_first_held`.

**10. A person with no entry, and a guardian's binding.** Answer: "No. The ward's own key cosigns a guardian's binding, as a node's key cosigns its owner's ('The row and the gate are the same', CC 3.2). Its node does so only where a row on record places its person in a minor band. So a person with no entry declares first, and a self-declared minor band is enough. On every other node the binding counts by its statements." In `rc26`: "The row and the gate are the same as for a node or an agent: a `user → key` steward-binding that `is_steward_bound` folds." (CC 3.2). Built: `placed_minor` on the ward's own node is the statement; `guardian_admitted` reads the binding's statements and no age entry. Plants `ward_statement_unread`, `guardian_admitted_reads_entry`.

**11. Does a retracted assured adult entry lift the node's bar?** Answer: "No. Only an assured `adult` entry that stands lifts the bar. The bar also holds while the person's band reads minor." (not in `rc26` yet). Built: `bars_duty_seat`. Plants `bar_retracted_adult_lifts`, `bar_now_unread`, `bar_self_adult_lifts`.

**12. A person with no entry, and a public seat.** Answer: "No. Their own node signs no acceptance of a public room's seat until an `adult` entry is on record. Their own declaration is enough for that." (not in `rc26` yet). Built: `public_seat_ok`, for the asking node's own person. Plants `public_none_ok`, `public_self_adult_unread`, `public_minor_seat`.

**13. Who signs for an assured age.** Answer: "The text governs: the signer holds `assure:age` under a root the reader trusts and is not the subject. The card's cell is corrected. The subject may withdraw, as in 5. The relationship to the child is shown by the statements the binding carries (10 and 14), and by no further row. The guardian's adulthood is read on the guardian's own node, at the provider level. High-impact powers are the four that CC 3.4.13 Q3 names, and the guardian's own node asks the government level for them." In `rc26`, CC 3.4.13 Q3: "Verification is risk-proportional and MUST escalate toward `age_assurance:government:*` for high-impact guardian powers (export of the child's data, irreversible/financial actions, consenting on the child's behalf, unlocking A3/A4 capabilities)." Built: `_counts` (unchanged), `guardian_states_adult(S, own, assessors, high_impact)`. Plants `assessor_is_subject_ok`, `assessor_unchecked`, `guardian_adult_unstated`, `high_impact_provider_ok`.

**14. Two bindings that do not know of each other.** Answer: "Both, where each binding carries the ward's own statement. Without it, neither. A binding that has a standing guardian in its own past counts only with that guardian's statement, and with every such guardian's." (not in `rc26` yet). Built: `guardians_of`. Plants `ward_statement_unread`, `prior_unread`, `addition_unchecked`.

**15. A step-down beside a new binding.** Answer: "Yes. It replaces once the step-down is held, whether or not the binding has it in its past." (not in `rc26` yet). Built: a binding that carries a `supersedes`. Plants `replace_alone`, `replace_needs_past`.

**16. An order and two guardians.** Answer: "Each binding by itself. The order displaces the guardian it names as displaced, on that guardian's attestation with the named guardian's, as the band's row says. The other guardian stays. An order that only removes one of two names the one who stays." (not in `rc26` yet). Built: `guardians_of`, `order_admitted`. Plants `order_displaces_both`, `order_displaces_unread`, `order_unnamed`.

**17. `recants`.** Answer: "It is read as its author's withdrawal, so the entry no longer stands. It also says that the entry was false (CC 2.4.1.1, 'Only the signer recants')." In `rc26`: "A `recants` row says `T` was false, and only `T`'s signer may say so." (CC 2.4.1.1). Built: `recant`, read in `_retracted` as the author's withdrawal. Plants `recant_unread`, `recant_any_signer`. (That the entry was false changes no band, and no function reads it.)


## 8. Against the Constitution's own model

The Constitution's model of the answers is `formal/age_assurance/age_band.py` on `rc26` (commit `4783cfd`): 28 written band answers, 13 written readings, 14 guardian sets and 6 acts, every set of up to four entries, every set of up to three
bindings, and 23 planted readings. `compare_age_band.py` runs both models on the same sets and prints every difference with the smallest set that shows it
(`python3 -I compare_age_band.py [PATH]`; the path defaults to the Constitution checked out beside this repository). It decides nothing.

**What was read.** (1) Their written answers through this model: 61 of them (28 bands, 13 readings, 14 guardian sets, 6 acts), 0 differences. (2) Every set of up to four entries, as their `run_all` builds them (ten entries: four of the person's own, six of three witnesses at the provider and government levels, each taken back by
nobody, its author, or its subject): 20,686 sets, each read with and without a standing guardian's binding, on the band and its level, the reading, whether the person is placed in a minor band, whether they act alone at community scope (a co-signature needed at 16 or over), whether the verified gate
opens, whether the person's own node bars a duty seat, and whether a guardianship counts: **0 differences in 41,372 readings.** (3) Every set of up to three bindings with any step-downs, as their `run_guardians` builds them (three guardians, with and without the ward's statement, the statements of the others, and
what each binding has in its past): 30,624 sets, asked who the guardians are. (4) The same sets of up to two bindings with every way of co-signing, for an ordinary act and for a widening: 23,808 readings.

**Every difference.** One kind, in (3) and (4): 3,696 sets of (3) and 336 of (4), and in every one of them a guardian whose binding has another guardian's binding in its own past has stepped down.

1. **A step-down of a binding that names an earlier binding concludes nothing in the seat model, so the guardian stays.** The smallest set (3 rows): a first binding by `a` that carries the ward's statement; a second binding by `b` that carries `a`'s statement and has the first in its past; a step-down by `b`.
   The Constitution's model: the guardian is `a`. This model: `a` and `b`. (Co-signature, the same three rows: `b`'s co-signature of an ordinary act counts here and not there, since `b` stays a guardian here; `a`'s co-signature of a widening is enough there, where `a` is the only guardian,
   and short of `b`'s here.) The same step-down of a binding that names no other binding ends it, in both models.
   *Which answer decides it:* none. Answers 14 and 15 say who is added and who is replaced, and not how a guardian's own step-down ends their own binding. The text does: "a `withdraws` (CC 2.4.1.1) by the current steward (or by a subject with revocation authority over the binding) ends it." (CC 3.2) and "Revocation by one of N: when a guardian
   withdraws their own binding (`withdraws`), that withdrawal is also their tightening under rule 1, and it lowers no count already met (CC 2.7.5)." (CC 3.4.13, Q7 rule 3). By that wording the Constitution's model is right and this one is not.
   *Where it comes from:* `seat.py`, the model of the kernel's seat, which `guardians_of` reads for the live owner-bindings (`seat.Seats.holders("owner", ward)`); it concludes no `unseat` of an owner-binding whose row names another owner-binding. It is not traced further here, and `seat.py` is not changed in this lane. It is not mended by guessing in `age.py`
   either: a guardian's step-down that the seat reading does not conclude stays a guardian, and the crate's `age.rs` reads the live guardians the host's seat reading gives it. **It is for the lane that owns the seat model, and the crate's seat reading has to be asked the same question.**

Nothing else differs. In particular the two models agree on every reading of the band of a person (the newest entry of each signer, at one instant the younger band, the highest level, the later date, withdrawals by the subject and by the author, the coarse token, the person's own `adult`, a ward's own `adult`), on the bar on a duty seat, on the gate and on who counts as placed in a minor band.
This model goes further than theirs in five places, none a difference of answer: the co-signature is read as it was signed (a later step-down does not void it); a contest; a court's order with the band as the table's argument; the statement of the guardian's own node (provider level, government level for a high-impact power); and the acceptance's statement.

## 9. The crate

`crates/ciris-kernel/src/age.rs`: one function for each question of the model, each doc naming the model function ("The reference is `age.function`") and the rule, and saying on whose node it is asked. The refusals are typed (`Refusal`, with `as_str`).
The host passes what no row states as `age::Facts` (the keys that hold `assure:age`, whose person a key is, whether a guardian's binding stands over a person), each with a default that reads as before, and the rows as `Entry`, `Withdrawal`, `Binding` and `Attest`; `ADOPTING.md`, "Age bands and guardians", lists them.
Issue #105 (`owner_qualifies`): the crate's `seat` reads an owner as a registered, un-steward-bound person; it now also asks a new fact of the registration row, `SeatRow::registrant_in_minor_band` (default `false`): a host states it on the person's own node only, and an owner whose registration says so counts for nothing (R15).
The crate's counts, locks and windows do not call the module, and `tests/age.rs` reads the source to hold it.

**What the seat rule has to ask for answer 1** (not built in the crate: it changes how stored rows read, and the coordinator does it with the re-pin of the tables): for an acceptance of a conferred or elected duty seat, does the row carry the member that states its signer is an adult? If not, the acceptance concludes nothing and takes no seat. A founding record is not asked. No age row is read by it or by any count. The name of the member and the name of the refusal come with the `rc26` text; `age::acceptance_takes_seat` and `Refusal::AcceptanceAdultUnstated` hold the place (the names are provisional). The model has it as `acceptance_takes_seat(row, how)` with cases and two planted breaks.

**Facts a host has to pass:**
- The keys that hold `assure:age` under a root the reader trusts (no row says it): `Facts::is_assessor`.
- Whose person a key is: `Facts::person_of` (the one person map).
- Whether a guardian's binding stands over a person: `Facts::ward_stands`, or `age::binding_stands` over the bindings it holds.
- The persons whose occurrences a node carries (for `announce_ok`), and whether a federation-scope binding stands now.
- The bindings over a ward with what each carries (the ward's statement, the guardian's, the guardians' who agree, a `supersedes`) and the guardians the seat reading holds live in each one's own past and now.
- The court's attestations, and for a co-signature the guardians standing as it was signed.
- For a node that is not the minor's own: the band the court order's table is read at (open: section 6).
- For the gate: the level a content rating asks.
- `SeatRow::registrant_in_minor_band` on a person's registration row, on the person's own node.
