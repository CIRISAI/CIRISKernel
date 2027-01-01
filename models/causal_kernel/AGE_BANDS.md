# The age band, and what reads it (rules page)

Status: the reference model of step 5 of `ROADMAP.md`. It is in `age.py` and `check_age.py`; there is no Rust yet. The kernel reads no age entry anywhere today.
The text quoted is the Constitution at rc26 (`6893045`, branch `rc26`). The kernel's tables are pinned to rc24. A quotation carries its CC number.
The marks of emphasis in the source (bold, italics) are left out of a quotation; every word is the source's. A link in the source is shown by its text.
Where the text does not decide, this page says so and decides nothing: section 6 ("Asked") holds the questions, with the sentences that pull each way.

## 1. Why one page

Until now the band rule existed only in two TLA+ models, `MinorSuspend` and `StandingProtection` (`models/tla/`). They read a person's band from age entries.
Everything that asks "is this person a minor" should ask one function. This page gives the rules, each with its sentence, and the one function for each question.
What the kernel already answers is not read again: whose key is whose person (`consent.person_over`, which is `seat.rep_of`), who a key's owner is and whether
an owner is a person (`seat.Seats.owner`, `seat.owner_qualifies`), who holds a seat (`seat.Seats.holders`, `.stands`). `age.py` calls them.

An age entry is a row. In the model it has: the person it is about, its level (`self`, `provider`, `government`), its band, its date (`asserted_at`), its signer.
A retraction is a row that names the entry it takes back.
Two facts are not rows, and a host passes them: which keys hold the duty `assure:age`, and which persons a node carries the occurrence of.

## 2. The rules

### 2a. The bands

**R1. There are four bands, ordered by age: under 13, 13 to 15, 16 to 17, adult.** The three below adult are the minor bands.
> "Autonomy MUST increase monotonically across bands; protections MUST NOT taper before 18." (CC 3.4.13, Q1)

> "Each finer band implies `minor`." (CC 3.4.13, Q1)

**R2. A row may also state the coarse token `minor`.** It is the token of a deployment that cannot tell the band.
> "`minor` is the coarse token a deployment that cannot resolve the band emits; the three sub-bands are finer and imply it." (CC 3.4.11)

(How it ranks against a sub-band is asked: Q8.)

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

**R7. An entry at the self level alone never gives adult.**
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

The model, from the two TLA+ models (section 5 says where they differ): each signer's newest entry stands (at one instant the lowest id); among the entries of the
highest level on record the later date stands (at one instant the younger band); a retraction takes its entry out; no entry ends by its own date.
The dates and the tie rules are asked: Q9 and Q10.

### 2c. Leaving the minor band

**R13. Leaving needs an assured entry.** A claim of adult must clear the provider level. A person's own declaration of adult never does it.
> "To exit is to claim adult to unlock adult capability / `content_class:adult`." (CC 3.4.13, Q3)

> "Self-declaration is insufficient: the claim MUST clear ≥ `age_assurance:provider:adult`." (CC 3.4.13, Q3)

> "A `self`-level `adult` row graduates nobody up a band and satisfies no verified-level requirement (CC 3.4.13)." (CC 3.4.11)

**R14. Entering needs nothing but the person's word, and the person is never sent to an assessor to be protected.**
> "A child MUST NEVER be forced through provider/government assurance merely to be protected." (CC 3.4.13, Q3)

> "This is a down-ratchet only: self-declaration MAY lower access / raise protection, never the reverse." (CC 3.4.13, Q3)

(Whether the person's own later word, or a withdrawal of it, can leave the band is asked: Q3.)

### 2d. An owner must be an adult (issue #105)

**R15. An owner must be an adult, and a binding whose owner is placed in a minor band counts for nothing, at every scope.**
> "An owner MUST be an adult, and a minor's nodes are owned by a guardian." (CC 3.2, "Who may be an owner")

> "A binding whose owner a row on record places in a minor band counts for nothing." (CC 3.2, "Who may be an owner")

There is no carve-out by scope: the binding at `self` counts exactly when the binding at `federation` does.

**R16. An owner with no band on record counts.**
> "An owner with no band on record counts, as the fail-secure rule of CC 3.4.13 lets them announce" (CC 3.2, "Who may be an owner")

**R17. The reading of who an owner is stays the kernel's.** A person, registered as `user`, who is not steward-bound: the kernel's `owner_qualifies` asks that first; the band is asked after it.
> "a `federation_keys` identity with `user` in its `identity_type` that is not itself steward-bound." (CC 3.2, "Who may be an owner")


### 2e. A node that carries a minor is not announced at federation scope

**R18. A node that carries the occurrence of a person placed in a minor band never carries a federation-scope owner-binding, whoever owns it.**
> "A node that carries the occurrence of a `user` key a row on record places in a minor band never carries one at `federation`, whoever owns it." (CC 3.2, "Where the row is placed")

> "So a node that carries the occurrence of a `user` key a row on record places in a minor band MUST NOT carry a federation-scope owner-binding, whoever owns it." (CC 5.4.6)

> "Its node does not sign one, and a node that receives one keeps it and does not serve it at `federation` (CC 5.4.6)." (CC 3.2, "Where the row is placed")

**R19. Where one already stands when the entry arrives, the node withdraws it, and states no reason.** It is asked again at every arrival, so a retraction that lifts the band lets the node be announced again.
> "Where such a binding already stands at `federation` when the row arrives, the person's node withdraws it, and the withdrawal states no reason." (CC 5.4.6)

**R20. A person with no entry may be announced.** This is the one exception.
> "A person with no age assurance on record is not placed in a minor band, and their node MAY be announced, which is the one exception the fail-secure rule of CC 3.4.13 states." (CC 5.4.6)

> "So this floor binds only a person a row on record places in a minor band, and a minor with no row on record can be announced and found." (CC 5.4.6)

### 2f. Guardianship

**R21. Admission.** A guardian's binding over a person counts when the person is placed in a minor band (their own word is enough for that), and the guardian is an adult at a witness level, and signed it.
> "The ward's `minor` band may rest on `age_self_declared`." (CC 3.2, "User-target admission rule")

> "The steward's `adult` band MUST rest on `age_assurance:provider:adult` or higher, and the guardianship relationship to that child MUST be verified (CC 3.4.13 Q3)." (CC 3.2, "User-target admission rule")

> "A user-target binding where `S` is a minor, or where the agreeing signer is not the steward, concludes nothing." (CC 3.2, "User-target admission rule")

> "Adulthood alone is necessary but not sufficient: a verified stranger is not a guardian." (CC 3.4.13, Q3)

The guardian's binding is the kernel's owner-binding over the ward's key, the row the text says `is_steward_bound` folds. The model reads it with `seat.Seats`.
How the relationship is verified is not a row in the text (Q13). A ward with no entry is asked (Q10).

**R22. A person placed in a minor band must have a live guardian; one who has none must not operate.**
> "No `user` identity that a row on record places in a minor band operates without a live adult steward." (CC 3.2, "Guardianship rule")

> "A person with no band on record is governed by the fail-secure rule of CC 3.4.13." (CC 3.2, "Guardianship rule")

> "A minor left with no live steward-binding (each superseded-without-replacement or withdrawn) is steward-less and MUST NOT operate until re-stewarded — fail-secure, identical in posture to a steward-less `node`/`agent`." (CC 3.2, "Guardianship rule")

> "A guardian-less minor whose band is on record goes dark for general operation, fail-secure (guardianship clause, CC 3.2)." (CC 3.4.13, Q4)

> "So a person with no assurance on record uses their own and their family's scopes freely, and acts at community scope only with a guardian's co-sign or once a `provider`-rung row is on record." (CC 3.4.13, Q1)

The help and report path stays open for the guardian-less minor (CC 3.4.13 Q4); that is the hosts' and is not modelled.

**R23. Step-down.** The guardian's own withdrawal ends their binding.
> "a `withdraws` (CC 2.4.1.1) by the current steward (or by a subject with revocation authority over the binding) ends it." (CC 3.2, "Guardianship rule")

**R24. A change of guardian.** A new guardian's binding replaces the old one only by the old guardian's step-down or by a court's order that names the new guardian. The new guardian's signature alone displaces nobody, and adds nobody where the child has a guardian.
> "A new guardian's `delegates_to` carried as a `supersedes` (CC 2.4.1.1) replaces the prior binding only where the current steward has signed its own step-down or a court's order names the new guardian." (CC 3.2, "Guardianship rule")

> "A new guardian's signature alone displaces no one." (CC 3.2, "Guardianship rule")

> "Changing the guardian set is the highest bar: adding a guardian, or removing one who has not withdrawn, requires M-of-N authorisation plus verification of parental responsibility (per Q3; CC 2.7.5)." (CC 3.4.13, Q7)

**R25. A court's order.** It is attested by the people it binds, and which of them admit it turns on the child's band. The named guardian always attests with another. A node decides no custody.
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

**R27. While a contest stands the child is not cut off, and the powers freeze.**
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

**R31. An act of a person under 16 stands only with a live guardian's co-signature.** The band is read as in R8, so a person with no entry needs it too. A person of 16 or more acts alone; an adult needs none.
(R3 has the sentences.) The co-signature is the signature of a guardian who was live when they signed; a later step-down does not void it.

**R32. Its form is not in the text.** The model's own row (`gcosign`: the guardian's key, naming the act) stands in for it; it is asked (Q2).
> "Some rules the text states have no form in the rule tables" (CC 8.3.4)

(The source sentence runs on: "Some rules the text states have no form in the rule tables, among them the reversal or lift that spares a takedown's withheld bytes, a stalled roster's recovery widening, a self-declared lower age band, and an occurrence's build check.")

> "No row carries the co-sign of Q7 for a guardian who speaks there for a ward." (CC 8.3.4, table, "A public room's seat for a person with no age row, and a ward with several guardians")

**R33. Co-signature is not the end of care: it is paired with the safeguarding path.**
> "Guardian co-sign MUST be paired with the WBD safeguarding path (Q4/Q7) for safeguarding-sensitive actions." (CC 3.4.13, Q1)

(The path is the hosts'; not modelled.)

### 2h. A minor in a public room

**R34. A person placed in a minor band takes part in a public room only through a guardian's seat. Their own key is never on the roster, and their own acceptance never counts at the door.**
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

(For a person with no entry the text lists the seat open: Q12.)

### 2i. The gate on adult content

**R37. General content is seen by everyone; adult content only by a reader whose band is adult at a verified level.**
> "`general`-class content is visible to everyone (protective ≠ prudish)." (CC 3.4.11)

> "`adult`-class content is visible ONLY to a viewer whose band is `adult`." (CC 3.4.11)

> "The band opens this gate only at a verified level, `provider` or `government` (CC 3.4.13 Q3)." (CC 3.4.11)

**R38. A minor band, a declined answer, an unknown assurance and an absent one are all blocked.**
> "A `minor` band, a "declined to state", and an "unknown"/absent assurance ALL resolve to the protective `minor` default and are BLOCKED." (CC 3.4.11)

**R39. The person's own word does not open the gate; a sensitive space needs a verified level.**
> "A sensitive space MUST require a verified level (`provider`/`government`); bare `self` does NOT satisfy it." (CC 3.4.11)

> "`self` is the `age_self_declared` rung and opens no verified gate, and a `provider` or `government` rung carries no further qualifier (CC 3.4.11)." (CC 4.4.3.36)

A rating may ask a higher level than the provider's (the function takes the level asked).

**R40. The gate decides visibility only. It tells no band, and it never slashes.**
> "The gate decides visibility only; it MUST NOT fire `slashing:*` on a mismatch." (CC 3.4.11)

> "A misdeclared age NEVER fires `slashing:*` alone." (CC 3.4.11)

### 2j. What the text rules, and must stay

**R41. No count and no lock reads an age entry.**
> "No count and no lock reads an age row, since two nodes that hold different age rows would then seat different holders (CC 4.5.13)." (CC 3.2, "A minor is a ward")

> "It reads no age row: a minor's bar is their own node's (A minor is a ward, below)" (CC 3.2, "Three readings of the row")

**R42. A moderator seat a minor took counts until the members recall it.**
> "So a duty seat taken through a client that ignores the bar counts on every node until the members recall it (CC 4.5.13, modified clients)." (CC 3.2, "A minor is a ward")

> "A member a row places in a minor band takes no duty seat at their own node (CC 3.2)." (CC 4.5.13, "Modified clients")

> "Where a client ignores that bar, the seat counts on every node until the members recall it." (CC 4.5.13, "Modified clients")

**R43. The person's own node bars a duty seat for them.** It bars where it holds a minor-band entry about them (assured or their own, live or retracted) and holds no assured adult entry. Their own declaration of adult lifts nothing. This is read over the entries held, not over the band of R5 to R8.
> "A node bars a duty seat for its own person where both of the following hold:" (CC 3.2, "A minor is a ward")

> "it holds a `minor`-band age row about that person, assured or `age_self_declared`, live or retracted;" (CC 3.2, "A minor is a ward")

> "it holds no assured `adult` age row about that person (the `age_assurance:*` rung, CC 3.3.12)." (CC 3.2, "A minor is a ward")

> "A node so barred signs no acceptance of a duty seat for that person, a conferral's or an election's, and a self-declared `adult` lifts nothing." (CC 3.2, "A minor is a ward")

> "A declared band is held on its person's own nodes alone (CC 3.4.11), so the bar is kept there and nowhere else." (CC 3.2, "A minor is a ward")

> "A user with no age row takes ordinary `delegates_to` admission." (CC 3.2, "A minor is a ward")

**R44. Seating does not ask the holder's age.**
> "Seating does not require the holder's age declaration, and that is listed open (CC 8.3.4)." (CC 4.5.13, "Modified clients")

## 3. The functions of the model

| Question | Function in `age.py` | Rules | Reads of the kernel |
|---|---|---|---|
| The band of a person over the rows held | `band_of(S, person, assessors, at_row, t)`; `reading(band)`; `placed_minor`; `assured_level` | R1 to R14 | `consent.person_over` for who signs for whom |
| Whether an owner qualifies (#105) | `owner_qualifies(S, owner, assessors, scope)` | R15 to R17 | `seat.owner_qualifies` first |
| Whether a node may be announced at federation scope | `announce_ok(S, carried, ...)`; `must_withdraw` | R18 to R20 | none: the host passes `carried` |
| Who a person's guardians are | `guardians_of(S, ward, assessors)`; `guardian_admitted`; `guardian_required`; `may_operate` | R21 to R24, R28 | `seat.Seats.holders("owner", ward)` for the bindings |
| A court's order, a contest, the freeze | `order_admitted`; `contested`; `power_admitted` | R25 to R27 | the same |
| Whether an act of a person under 16 has its guardian's co-signature | `cosigned(S, act, ward, assessors, widening)`; `protective_ok` | R3, R29, R31 | `guardians_of` |
| Whether a minor may hold a seat in a public room | `public_seat_ok`; `public_speech_ok`; `served_row_ok` | R34 to R36 | `guardians_of` |
| Whether content is gated for a reader | `gate_open(S, reader, class, required, assessors)` | R37 to R40 | none |
| The person's own node bars a duty seat | `bars_duty_seat` | R43 | none |
| No count reads an age entry | `duty_seat_counts` (the seat's own answer) | R41, R42 | `seat.Seats.stands` |

A function takes a state `S` (the concluded rows), and where it matters `at_row`, the row whose past is read. It answers `True`, `False`, a band, or `ASKED`: the text does not decide and the model will not.

## 4. What the check holds

`check_age.py`: 151 cases. Each is read in every arrival order (all orders where the case has five rows or fewer; else 32 orders, including the two ends). A row that names a row not yet
held waits for it, as the kernel's `kept` says, so a retraction that comes first has no effect until its entry comes.
62 planted breaks (names in `age.MUT`), each run over a sample of the arrival orders (12 orders where a case has five rows or fewer, else 7, the two ends among them); each fails some case, and the two that depend on the order rows were held (`tie_first_held`, `tie_band_first_held`) fail in that sample. 11 cases carry a question of section 6; their expected answer is the model's, stated there.
It also reads the source of `seat.py`, `window.py`, `consent.py` and `key_end.py` and fails if any reads an age entry (R41).

The cases of the guardian situations the roadmap's gate names:

| Situation | Cases (by their start) |
|---|---|
| Admission | "admission: an assured adult's owner-binding"; a key with no assured adult row; one whose only row is its own adult word; a guardian who is a minor; a ward with no entry (asked); an adult ward |
| Step-down | "step-down: the guardian's own withdrawal ends it"; "a change of guardian by step-down" |
| A change of guardian | a new binding that names the old one with no step-down and no co-signature; the same with the co-signature; the co-signature of a key that is no guardian |
| A court's order | "13_15: the named guardian and the ward admit the order", "...and the displaced guardian", "...alone"; under_13; no band on record; 16_17 with and without the ward's refusal |
| A contested one | the contest opens (the ward's word, at under_13 and at none); it ends (step-down; every attestation withdrawn; the order admitted); a stranger's attestation opens none; the powers freeze |
| Two guardians | two bindings; a widening with one co-signature and with both; one tightens alone; one steps down |
| Co-signature | every band; a stranger's co-signature; a guardian who stepped down before and after signing |

## 5. Where the model and the two TLA+ models differ

1. **The self rung has one signer: the person.** The TLA+ models give the self rung one signer (`T`, signer 0). So do the model's. But `age.py` means the *person*: a declaration signed by any device of the person's list is the person's, and the newest of them stands (CC 3.4.13, Q1: "An age-assurance row names the identity, never a device."; asked: Q8). The plant `self_per_key` reads it per key.
2. **A retraction is read by its signer.** The TLA+ models give a retraction no signer. The model counts it where the entry's author or its subject signed it (the table of the two ladders: "withdraw: author, subject"). Asked: Q5.
3. **A retraction names its entry.** In TLA+ a retraction may be held before its entry. In the kernel's causal layer a row that names a row waits for it; the end state is the same.
4. **The coarse token `minor`.** The TLA+ rows carry the three sub-bands only. The model ranks `minor` with under 13 (the most protective); asked: Q8.
5. **No band, and the guardianship.** `StandingProtection` keeps the guardianship live while the band does not read adult, so also for a person with no entry (its `GuardLive`). The model says a guardian is *required* only where a row places the person in a minor band (R22, "No `user` identity that a row on record places in a minor band operates without a live adult steward"). A ward with no entry is asked (Q10). `StandingProtection` P13 ("guard or own, never neither") is kept in the one way the text allows: a person with no entry counts as an owner (R16) and needs a co-signature at community scope (R8).
6. **What ends a guardianship.** `StandingProtection` P11: it ends only when the band reads adult. The model ends a binding only by what the text names: a step-down, an admitted order (R23, R24). Whether a live binding ends when the ward's band reads adult is asked: Q6.
7. **The void and the suspension are gone.** `MinorSuspend` (rc21) decided whether a duty seat counts; the text now rules no count reads an age row (R41). The model keeps `band_of(..., t)` (the reading at an instant) for the date rules and for nothing else. The model's own-node bar (R43) reads the entries held, not the band. The void of the vendored copy of `MinorSuspend` (`VoidAt`) is not read; its "no un-retracted assured adult proof" is the model's reading of "holds no assured `adult` age row" (Q11).
8. **The Lean model** (`formal/age_assurance/AgeBand.lean` in the Constitution) differs from both: it takes, among the entries of the top level, the most protective, with no date. The model follows the TLA+ models and says so here. The two tie rules are asked: Q9.
9. **Expiry.** The TLA+ models read no end date ("expires_at never changes the band"). The model is the same; asked: Q7.
10. **Not built:** `recants` (CC 3.5.1 rule 1 says it outranks a withdrawal; the table of the self rung has a `recant` transition), and the reading of a person's nodes other than the one given.

## 6. Asked

The text does not settle these. Each is put as a question, with the sentences that pull each way. The model decides none; where a function must answer, it answers as the TLA+ models do (or in the way named) and the case is marked.

**Q1. The age statement on a seat's acceptance.** Does an acceptance of a duty seat state the holder's age (or that they are not placed in a minor band)? And if it does, does an acceptance without it conclude nothing?
- For: "The remedy under design is a member of the acceptance that the one seated states. An acceptance without it would conclude nothing, and a false one would be a signed false statement the members can act on." (CC 8.3.4, "Modified clients: a duty seat taken by a minor")
- Against: "Seating does not require the holder's age declaration, and that is listed open (CC 8.3.4)." (CC 4.5.13); "No count and no lock reads an age row, since two nodes that hold different age rows would then seat different holders (CC 4.5.13)." (CC 3.2)

**Q2. The form of a guardian's co-signature.** What row is it, what does it name, and how many guardians must sign an ordinary act of a child with two?
- "No row carries the co-sign of Q7 for a guardian who speaks there for a ward." (CC 8.3.4)
- "Under-13 and 13–15 MUST require guardian co-sign for any community-scope action." (CC 3.4.13, Q1). It does not say how many of two guardians.
- "Protective actions are unilateral: any single live guardian MAY immediately tighten scope, narrow capabilities, or revoke exposure back to the strict floor." (CC 3.4.13, Q7) and "Exposure-increasing actions require consensus: scope-widening / capability-grant requires the full configured M-of-N co-sign (default: all live guardians; never fewer than 2 where N≥2; CC 2.7.5)." (CC 3.4.13, Q7). An ordinary act is named by neither. The model takes one live guardian for an ordinary act and all for a widening.
- A second part: while a contest stands, does a guardian's co-signature of the child's act at community scope count as a "new act of either guardian"? "While the contest stands no new act of either guardian over the minor is admitted: no new delegation, no new grant of the minor's content to a guardian, no change to a group the minor is in." and "While the contest stands the minor keeps operating under the floor of CC 3.4.13." (both CC 3.2, "A contested guardianship"). The model freezes the three named acts only.

**Q3. A self-declared lower band, and a person's own way out.** Three parts.
- (a) Does a person's own lower declaration, made after an assured adult entry, stand until the person's own signer replaces or withdraws it? The TLA+ models: "the subject's own younger self-declaration lowers the band whenever it is made". The text: "A subject's declaration of a lower band lowers the reading and never raises it (CC 3.4.13)." (CC 3.4.11). And CC 8.3.4 lists "a self-declared lower age band" among the rules that "have no form in the rule tables". The model follows the TLA+ models.
- (b) Can a person's own newer declaration of adult replace their own older declaration of a minor band? In the TLA+ models the newest entry of a signer stands, so the band then reads none and the person is no longer placed in a minor band (owner, announcement). For: "Self-declaration is insufficient: the claim MUST clear ≥ `age_assurance:provider:adult`." (CC 3.4.13, Q3) and "A `self`-level `adult` row graduates nobody up a band and satisfies no verified-level requirement (CC 3.4.13)." (CC 3.4.11). Against, or silent: "This is a down-ratchet only: self-declaration MAY lower access / raise protection, never the reverse." (CC 3.4.13, Q3) says the reverse is not allowed, but the sentences on who is "placed in a minor band" (R9) and the none reading (R8) speak of rows on record. The model follows the TLA+ models: the band reads none, so the co-signature and the gate still hold (R8), but the owner and announcement rules no longer see a minor.
- (c) Can a person withdraw their own minor declaration where no assured entry exists, and so leave the band? Same sentences; StandingProtection P15 says a withdrawal restores. The model follows it (cases marked).

**Q4. An entry that was replaced.** Does the newest entry of one signer replace the older by its date, or by a `supersedes` edge? And does a replaced entry still count for the bar of R43?
- The table of each ladder has a `supersede | author` transition and a `withdraw | author, subject` transition (CC 8.10). CC 3.5.1 ranks "the composer with the largest `asserted_at`" among "same-type concurrent emissions by the same attester" on "the same `references_attestation_id`" (rule 2), and the lowest `attestation_id` at one date (rule 3): it is about racing composers of one target, and two age entries of one signer are two entries, not two composers of one.
- "it holds a `minor`-band age row about that person, assured or `age_self_declared`, live or retracted;" (CC 3.2, "A minor is a ward"): a replaced entry is neither named.
- The TLA+ models read "per signer the newest row stands". The model does, for the band, and reads every entry held, replaced or not, for the bar.

**Q5. Who may withdraw an age entry.** The table says "author, subject". So a person may withdraw an assessor's entry about them. Is that meant? A withdrawal of an assessor's minor entry raises the reading; a withdrawal of an assessor's adult entry lowers it.
- "The data subject controls their own assurance level" (CC 3.4.11, "Misdeclaration is adjudicated, never slashed")
- "Graduating up requires a witness-reserved `age_assurance:*` row." (CC 3.4.13, Q1)
- The model follows the table.

**Q6. What ends a guardianship at 18.** Does a live guardian binding end when the ward's band reads adult, or only by a step-down, a `withdraws`, or an order? No sentence says.
- "An under-18 `user` identity MUST have a live steward-binding — a non-superseded, non-withdrawn `delegates_to(adult-user → minor-user)` (CC 2.4.1) — from an adult (18 or older) `user` identity at all times." (CC 3.2). It binds the under-18; it does not say the binding ends at 18.
- "A user-target binding where `T` is an adult concludes nothing except under the adjudicated-incapacity basis of CC 3.4.12" (CC 3.2, "User-target admission rule"). That is about admission, not about an existing binding.
- StandingProtection P11: "the guardianship ends only when the band reads adult, which needs an assured (witness) current row". The model does not end a binding by the band.

**Q7. Does an age entry end by its own date?** A row may state `expires_at`. For the age ladders the TLA+ models rule "no expiry: an age row stands until its own signer supersedes or retracts it". The field is `expires_at`, whose default in the table of the envelope is "absent (no expiry)" (CC 8.11.9). "Guardian grants are revocable and re-attested via `supersedes`/`withdraws`." (CC 3.4.13, Q3). No sentence says an age entry has an end, or that it has none. The model reads none.

**Q8. The coarse token `minor`, and the bands of the self rung from several devices.**
- (a) How does `minor` rank against a sub-band, and what co-signature does it take? "A `minor` band, a "declined to state", and an "unknown"/absent assurance ALL resolve to the protective `minor` default and are BLOCKED. A "declined to state" and an "unknown"/absent assurance are further read as `under_13` (CC 3.4.13)." (CC 3.4.11) reads a `minor` token as blocked, and does not say it is read as `under_13`; "Under-13 and 13–15 MUST require guardian co-sign for any community-scope action." (CC 3.4.13, Q1) names sub-bands. The model ranks it with under 13 as the only direction that keeps the fail-secure rule, and marks it.
- (b) Several devices of one person, each declaring: one signer (the person) or one per key? "An age-assurance row names the identity, never a device." (CC 3.4.13, Q1) and "Assurance is the person's (normative)." (same). The model reads one signer, the person.

**Q9. The ties between assured entries.** The text says "take the highest level on record" and stops. The TLA+ models add: among the entries of the top level, the later date stands, and at one instant the younger band ("one comparison, as the Constitution accepted it"); one signer's newest entry stands, and at one date the lowest id. The Lean model takes the most protective of the top level with no dates. Which?
- "A consumer resolving an identity's age-assurance MUST union both prefixes and take the highest level on record." (CC 3.4.11)
- "All ambiguity resolves to the most-protective band (the fail-secure rule above; CC 3.4.11)." (CC 3.4.13, Q3)
- "the composer with the largest `asserted_at` (CC 2.6.2) wins" and "the composer whose row's `attestation_id` is lowest, compared bytewise, wins" (CC 3.5.1, rules 2 and 3), which are about composers of one target.
- The cases: two providers at one instant (younger stands in TLA+); a 13_15 at 15 by one provider and an adult at 19 by another (the later stands); the same two with the dates the other way.

**Q10. A person with no entry, and a guardian's binding.** May a guardian bind a person with no band on record?
- The predicate: "require age_band(T) == minor (< 18)" (CC 3.2, "User-target admission rule", the code block; the source spaces it wider). "Absence of any row resolves to None, which MUST be treated as the most-protective band, `under_13`" (CC 3.4.11).
- "A person with no band on record is governed by the fail-secure rule of CC 3.4.13." (CC 3.2, "Guardianship rule"); "A person with no age assurance on record is not placed in a minor band (CC 3.4.13)." (CC 3.2, "Where the row is placed").
- The model answers `ASKED` for `guardian_admitted` of such a ward. It does not bar a guardian's binding that exists; `guardians_of` reads the binding.

**Q11. Does a retracted assured adult entry lift the node's bar?** "it holds a `minor`-band age row about that person, assured or `age_self_declared`, live or retracted;" says "live or retracted" of the first; the second: "it holds no assured `adult` age row about that person (the `age_assurance:*` rung, CC 3.3.12)." (both CC 3.2, "A minor is a ward") says nothing. The vendored copy of `MinorSuspend` in the Constitution (`formal/vendor/kernel/`) has a `VoidAt` that reads "no un-retracted assured adult proof dated before t"; the kernel's copy no longer has it. The model reads a live one.

**Q12. A person with no entry, and a public seat.** "No sentence says whether a person with no age row on record accepts a public room's seat alone." (CC 8.3.4). For a joiner: "In a public room (CC 3.2) a joiner's acceptance counts only from a key whose occurrence sits on a node with a live federation-scope owner-binding." (CC 4.4.3.6), and a person with no entry may be announced (R20). The model answers `ASKED`.

**Q13. Who signs for an assured age: the text and its own table disagree.**
- The text: "The signer holds `assure:age` under a root the reader trusts and is not the subject (CC 3.4.7)." (CC 3.4.11), and "an age assessor who is not the subject" holds `assure:age` (CC 3.4.7, table of reserved families). "A person or an institution holds these two, and neither is an `infra:*` scope." (CC 3.4.7)
- The table of the family (CC 8.10, `age_assurance:{level}:{band}:{version}`): `attest | attest`, and `withdraw | author, subject`. The signer column names `attest`, not `assure:age`; and it lets the subject withdraw.
- Which duty names the signer, and may the subject withdraw? A second part: how the guardian's adulthood and "the guardianship relationship to that specific child" are verified; the text has no row ("MUST be verified", CC 3.4.13, Q3 and CC 3.2). And which guardian powers are "high-impact" and need the government level ("MUST escalate toward `age_assurance:government:*` for high-impact guardian powers"): the model asks only for an adult at a witness level.

**Q14. Two bindings that do not know of each other.** The child has no guardian; two adults each bind, neither having the other in the past. Both guardians, or neither until one co-signs?
- "A minor may have more than one guardian, each by a binding of their own (CC 3.4.13 Q7)." (CC 3.2)
- "Changing the guardian set is the highest bar: adding a guardian, or removing one who has not withdrawn, requires M-of-N authorisation plus verification of parental responsibility (per Q3; CC 2.7.5)." (CC 3.4.13, Q7)
- The model counts a binding as the first where no live guardian is in its own past: both stand.

**Q15. A step-down beside a new binding.** A new guardian's binding names the old one; the old guardian's step-down is not in its past. Is it a replacement?
- "A new guardian's `delegates_to` carried as a `supersedes` (CC 2.4.1.1) replaces the prior binding only where the current steward has signed its own step-down or a court's order names the new guardian." (CC 3.2). No sentence says the step-down must be in the new binding's past. The model counts a prior guardian who has stepped down, anywhere in the rows held.

**Q16. An order and two guardians.** The table says "the guardian it displaces": one. With two guardians, whose attestation does it need, and is the other still a guardian?

**Q17. `recants`.** The table of the self rung has `recant | author`, and CC 3.5.1 rule 1 says "`recants` outranks `withdraws` outranks `supersedes`". What does a recant of an age entry do to the band? The model has no `recant`.

## 7. A note for the crate

No Rust is written. This is what the crate would get, what a host would pass, and what has to ask the band.

**Functions** (in a new `age.rs` of `ciris-kernel`, no dependencies, `no_std` + `alloc`):
1. `band_of(rows, person, assessors) -> Band` where `Band` is `None`, `Minor` (coarse), `Under13`, `B13to15`, `B16to17`, `Adult`; `reading(Band) -> Band` (None to `Under13`); `placed_minor`; `assured_level`.
2. `owner_qualifies_aged(...)`: the crate's existing `owner_qualifies_in` asked first, then not `placed_minor(owner)`.
3. `announce_ok(rows, carried) -> bool`; `must_withdraw(rows, carried, standing) -> bool`.
4. `guardians_of(rows, ward) -> Vec<Key>`; `guardian_admitted(rows, ward, guardian) -> Yes | No | Asked`; `guardian_required`; `may_operate`.
5. `order_admitted`, `contested`, `power_admitted`.
6. `cosigned(rows, act, ward, widening) -> bool`; `protective_ok`.
7. `public_seat_ok(rows, key) -> Yes | No | Asked`; `public_speech_ok`; `served_row_ok`.
8. `gate_open(rows, reader, class, required) -> bool`.
9. `bars_duty_seat(rows, person) -> bool`.

The answers `Asked` are a third value, not a bool, until the text decides (section 6).

**Facts a host has to pass:**
- The keys that hold `assure:age` under a root the reader trusts (no row says it).
- The persons whose occurrences a node carries (for `announce_ok`), and whether a federation-scope binding stands now.
- The rows it holds, with the person's own declarations present only on the person's own nodes (R12).
- For the gate: the level a content rating asks.
- For a guardian: whether the relationship to the child was verified (Q13): the kernel has no row for it.

**Existing functions that must ask the band:**
- `seat::owner_qualifies` / `owner_qualifies_in` (and every caller that reads an owner: `Seats::owner`'s filter, the duty seat of an agent's owner, `owner_class`): an owner placed in a minor band counts for nothing (R15). This is issue #105. It has to ask at every scope.
- The node's federation-scope owner-binding: whoever signs or serves one at `federation` asks `announce_ok` for each occurrence the node carries (R18), and withdraws on arrival of a minor entry (R19). Persist stages it.
- The admission of an owner-binding over a person (a guardian's): `guardian_admitted`.
- The act of a person under 16 at community scope: `cosigned`. The host asks; no count in the kernel changes.
- A public room's door and roster: `public_seat_ok`; what the minor says: `public_speech_ok`; the rows served: `served_row_ok`.
- The content gate: `gate_open`.
- A node's own acceptance of a duty seat: `bars_duty_seat` (R43). It is the node's own bar, read on the person's own nodes; **no count reads it** (R41). The crate's counts, locks and windows must stay as they are: `seat.rs`, `window.rs`, `consent.rs` and the key lane must not call any of the functions above. `check_age.py` holds this for the model by reading its source; the crate should hold it the same way (a build check, as the one for "whose key is this").
