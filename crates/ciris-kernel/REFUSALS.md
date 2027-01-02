# Refusals of the kernel crate

Criterion 6 of the 1.0 freeze (ROADMAP.md section 9): every refusal a typed token. This is the inventory: every public function of `crates/ciris-kernel/src/` whose return type can say no (`bool`, `Option`, `Result`, or an enum with a negative arm), by module. No code changed for it.

Generated from the source on branch `lane-freeze`; line numbers are of that tree. Method: the signature of each public function (methods included) was read; the return type decides the shape; the tokens named in a function body are those of `"snake_case"` literals that the Constitution at `origin/rc26` also backticks (part number and line in the text, for example `part2:1421`).

Columns: **function**; **line**; **returns today**; **host can tell why?** (`yes, typed token`: an enum with an `as_str`; `yes, string token (untyped)`: a bare `&str`; `yes, a wait`: `Wait<id>` names the row that is missing; `typed, no token`: an enum arm but no served token; `no`: yes or no only; `n/a (lookup)`: the function finds a value and `None` is absence, not a refusal); **Constitution tokens in the body**.

## Typed refusals that serve a token

| module | type | tokens (those the Constitution names are marked) |
|---|---|---|
| amendment | Why | **identity_amendment_unauthorized** **amendment_digest_mismatch** **profile_contested** **profile_unanchored** |
| amendment | Answer | counted refused waits detached |
| amendment | State | anchored unanchored contested undecided |
| audience | Refusal | family_unknown scope_unknown placement_not_allowed **edition2_payload_invalid** named_outside_audience no_room family_ambiguous follows_not_named follows_not_held follows_unplaced follows_ambiguous follows_mismatch follows_wider |
| blind | Refusal | **blind_member_sealed** family_unknown |
| blob | Pending | **wait_row** **own_receipt_pending** **custody_not_for_audience** needs_consent wait_tree_blob |
| blob | Refusal | **bytes_in_row** **no_file_row** **unsolicited_blob** **bytes_not_held** **sender_no_receipt** too_large shaped_frame_limit |
| blob | FetchFailure | too_large over_ceiling digest_mismatch no_longer_admitted |
| conferral | Rule | key_removed no_end end_void.stale_head end_void.key_removed end_void.line |
| content | Rule | no_seat no_end |
| content | RevisionHead | head contested waits |
| copy | Reason | withdrawn taken_down lapsed not_audience no_consent unplaced refused_too_large refused_shaped_frame_limit |
| erasure | Reason | family_unknown route_none route_undecided descent_undecided kept_elsewhere not_admitted kept no_takedown plane_not_reached purge_not_counted |
| manifest | WaitPart | acceptance binding blob bound:answers bound:bindings bound:grants bound:receipts bound:slot bound:withdrawals cited grant grant_count grant_resolve grant_withdrawal head past row withdrawal |
| manifest | Token | **build_manifest_withdrawn** **build_manifest_superseded** **build_manifest_equivocation** **build_row_stands_on_nothing** **grant_other_grantee** **pipeline_grant_out_of_role** **build_manifest_scope_not_granted** **build_manifest_project_not_granted** **grant_withdrawn** **build_row_other_head** **grant_contested** **grant_declined** **acceptance_other_grant** **acceptance_other_grantee** **acceptance_by_grantee** **acceptance_not_by_owner** **acceptance_other_scope** **acceptance_withdrawn** **acceptance_other_binding** **owner_binding_other_key** **grantee_has_no_owner** **build_manifest_descriptor_mismatch** **edition2_payload_invalid** **file_manifest_empty_files** |
| manifest | OwnerOf | ok **acceptance_by_grantee** **acceptance_other_binding** **owner_binding_other_key** **acceptance_not_by_owner** **grantee_has_no_owner** binding_not_held |
| route | Answer | in_force contested none pinned undecided |
| seat | FoundingRefusal | **founding_duty_holder_not_signer** **founding_duty_holders_unnamed** **founding_duty_unheld** **duty_holders_after_founding** |
| seat | EntryDropped | **founding_duty_holder_node** **founding_duty_holder_agent_owner_unsigned** |
| seat | DeferralSeat | conferrer unscoped handed domain unseated |
| seat | StatementVoice | speaks_for **kid_not_of_iss** seated_key_signs_as_itself own_row no_voice |
| seat | Refusal | **membership_acceptance_unresolved** **membership_proposal_unresolved** **membership_declined** **membership_proposal_expired** **membership_acceptance_mismatch** **membership_reply_conflict** **membership_acceptance_withdrawn** membership_proposal_expiry_invalid |
| seat | ProposalState | waits not_a_proposal invalid withdrawn contested declined joined accepted expired pending |
| standing | Nobody | no_acceptance names_binding not_an_acceptance **acceptance_by_grantee** **acceptance_other_binding** **owner_binding_other_key** **acceptance_not_by_owner** not_the_grantee edge_not_an_act too_deep two_owners |
| study | Finding | study_record_not_json study_record_schema study_record_fails study_blob_not_the_rows |
| study | Door | study_row_family study_row_score study_row_record study_row_evidence |
| window | LoneReason | not_a_proposal invalid_expiry proposer_gone already_member no_acceptance not_concluder landing_not_standing |
| window | LoneAdmission | seats refused contested pending nothing waits |
| withdraws | Refusal | **federation_withdraws_not_admitted** wait kept |

Bold: backticked in the text at `origin/rc26`. Types without a backticked token in the text use the crate's own token; the text then names the refusal only in words.

## By module


### accord_halt

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| pauses | 94 | `bool` | no |  |
| state | 201 | `Option<HaltState>` | n/a (lookup) |  |

### audience

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| of_scope | 170 | `Option<Placement>` | n/a (lookup) |  |
| holds | 216 | `bool` | no |  |
| detail | 290 | `Option<&'static str>` | yes, string token (untyped) |  |
| from_word | 346 | `Option<History>` | n/a (lookup) | from_join (part2:44) |
| is_accord_row | 560 | `bool` | no |  |
| family_of | 657 | `Option<&'static (&'static str, FamilyPlacement)>` | yes, string token (untyped) |  |
| carried | 860 | `Option<Audience<R::Key>>` | n/a (lookup) |  |
| is_owner_binding | 992 | `bool` | no |  |
| receives | 1050 | `bool` | no |  |
| contains | 1063 | `bool` | no |  |
| followed_of | 1177 | `Result<&'r R::Id, Refusal>` | yes, typed token |  |

### blind

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| blinds | 96 | `Option<Blind>` | n/a (lookup) |  |
| admits | 103 | `Answer` | yes, typed token |  |

### blob

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| held_here | 196 | `Option<&'a C::Id>` | n/a (lookup) |  |
| is_kept | 605 | `bool` | no |  |
| may_offer | 695 | `Verdict<R::Id>` | yes, typed token |  |
| may_offer_under | 718 | `Verdict<R::Id>` | yes, typed token |  |
| may_receive | 870 | `Verdict<R::Id>` | yes, typed token |  |
| served | 939 | `Option<&'static str>` | yes, string token (untyped) |  |
| arrived_for | 953 | `Result<(), FetchFailure>` | yes, typed token |  |
| arrived | 1038 | `Result<(), FetchFailure>` | yes, typed token |  |

### charter

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| is_version | 56 | `bool` | no |  |
| declared | 91 | `Option<BTreeSet<(R::Word, bool)>>` | n/a (lookup) |  |

### conferral

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| answers | 472 | `Result<Answers<R::Id>, Refused<R::Id>>` | yes, typed token |  |

### config

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| names_no_head | 51 | `bool` | no |  |

### consent

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| well_formed | 182 | `bool` | no |  |
| conclude_rule | 193 | `bool` | no |  |
| covers_class | 207 | `bool` | no |  |
| covers | 223 | `bool` | no |  |
| voice | 241 | `bool` | no |  |
| placed | 294 | `bool` | no |  |
| may_withdraw | 387 | `bool` | no |  |
| withdrawn | 435 | `bool` | no |  |
| in_term | 450 | `bool` | no |  |
| winners | 460 | `Option<BTreeMap<(R::Key, R::Key), usize>>` | n/a (lookup) |  |
| in_force | 483 | `bool` | no |  |
| bilateral | 524 | `bool` | no |  |
| may_send | 579 | `Option<&'a R::Id>` | n/a (lookup) |  |

### consent_state

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| scope_covers | 210 | `bool` | no |  |
| joint | 223 | `Option<Vec<usize>>` | n/a (lookup) |  |
| consent_read | 286 | `Option<Vec<usize>>` | n/a (lookup) |  |
| consent_read_why | 305 | `Result<Vec<usize>, NotGranted>` | typed, no token |  |

### content

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| answers | 633 | `Answers<R::Id>` | yes, typed token |  |
| answers_named | 641 | `Answers<R::Id>` | yes, typed token |  |
| changed | 847 | `Answers<R::Id>` | yes, typed token |  |
| changed_named | 858 | `Answers<R::Id>` | yes, typed token |  |

### copy

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| withdrawn_by | 317 | `Result<Option<Gone<R::Id>>, Wait<R::Id>>` | yes, a wait (names the row) |  |
| is_stranger | 566 | `bool` | no |  |

### cut

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| counts | 332 | `bool` | no |  |

### derived

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| counts | 91 | `bool` | no |  |
| means | 157 | `bool` | no |  |

### epoch

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| mint_covers | 145 | `Result<bool, G::Id>` | yes, names the row |  |
| current | 171 | `Option<Mint<'g, G>>` | n/a (lookup) |  |
| seal_under | 180 | `Result<Option<Mint<'g, G>>, G::Id>` | yes, names the row |  |
| rotation_due | 201 | `bool` | no |  |
| seal_under_entitled | 210 | `Option<Mint<'g, G>>` | n/a (lookup) |  |

### erasure

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| route_of | 184 | `Option<Route>` | n/a (lookup) |  |
| descent_of | 190 | `Option<Descent>` | n/a (lookup) |  |
| purge_counted | 282 | `Result<(), &'static str>` | yes, string token (untyped) | genesis_bundle_not_anchored (part2:2120) |

### graph

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| has | 122 | `bool` | no |  |
| is_empty | 192 | `bool` | no |  |
| instant_of | 320 | `Option<R::Instant>` | n/a (lookup) |  |
| push | 519 | `Option<usize>` | n/a (lookup) |  |
| is_empty | 555 | `bool` | no |  |
| idx | 567 | `Option<usize>` | n/a (lookup) |  |
| waiting | 581 | `bool` | no |  |
| in_past | 646 | `bool` | no |  |
| id_in_past | 685 | `bool` | no |  |
| concurrent | 690 | `bool` | no |  |

### head

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| counts_at | 675 | `bool` | no |  |
| carried | 681 | `bool` | no |  |
| settled | 710 | `bool` | no |  |
| closed_for_me | 724 | `bool` | no |  |
| window_at | 751 | `Option<WindowState>` | n/a (lookup) |  |
| answers_at | 757 | `Option<Answers<I, K>>` | n/a (lookup) |  |
| answers | 783 | `Answers<I, K>` | n/a (lookup) |  |

### held

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| reads_id | 123 | `bool` | no |  |
| reads_key | 127 | `bool` | no |  |
| is_empty | 131 | `bool` | no |  |
| admit | 368 | `Result<Admitted<R::Id>, Refused>` | typed, no token |  |
| admit_foreign | 378 | `Result<Admitted<R::Id>, Refused>` | typed, no token |  |
| is_foreign | 383 | `bool` | no |  |
| reads_of | 521 | `Option<Reads<R::Id, R::Key>>` | n/a (lookup) |  |
| recorded_reads | 534 | `Option<Logged<R::Id, R::Key>>` | n/a (lookup) |  |
| register | 553 | `AnswerId` | n/a (lookup) |  |
| update | 561 | `bool` | no |  |
| unregister | 571 | `Option<Reads<R::Id, R::Key>>` | n/a (lookup) |  |
| registered | 592 | `Option<&Reads<R::Id, R::Key>>` | n/a (lookup) |  |
| is_empty | 651 | `bool` | no |  |
| holds | 655 | `bool` | no |  |
| waits | 659 | `bool` | no |  |
| concluded_id | 677 | `bool` | no |  |
| differential | 703 | `Result<(), Mismatch<R::Id>>` | typed, no token |  |
| differential_foreign | 711 | `Result<(), Mismatch<R::Id>>` | typed, no token |  |

### held_view

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| conflict_key | 148 | `Option<&I>` | n/a (lookup) |  |
| is_empty | 273 | `bool` | no |  |
| holds | 277 | `bool` | no |  |
| waits | 281 | `bool` | no |  |
| past_len | 290 | `Option<usize>` | n/a (lookup) |  |
| admit | 302 | `Result<Admitted<I>, Refused>` | typed, no token |  |
| resume | 565 | `Result<Self, CheckpointError<I>>` | typed, no token |  |
| differential | 703 | `Result<(), Mismatch<I>>` | typed, no token |  |

### key_end

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| well_formed | 99 | `bool` | no |  |
| conclude_rule | 120 | `bool` | no |  |
| conclude_rule_with_seat | 162 | `bool` | no |  |
| live | 202 | `bool` | no |  |
| ended | 211 | `bool` | no |  |
| counts | 225 | `bool` | no |  |
| counts_by | 238 | `bool` | no |  |
| voided | 247 | `bool` | no |  |
| revocation_stands | 300 | `bool` | no |  |
| revoked_at | 392 | `bool` | no |  |
| revoked_in | 408 | `bool` | no |  |
| counts_for | 451 | `bool` | no |  |
| own_row | 506 | `bool` | no |  |
| live_at | 703 | `Option<bool>` | no |  |
| ended_at | 712 | `Option<bool>` | no |  |
| retained_at | 721 | `Option<BTreeSet<usize>>` | n/a (lookup) |  |
| successor | 731 | `Option<R::Key>` | n/a (lookup) |  |
| first_key | 764 | `Option<R::Key>` | n/a (lookup) |  |
| record_in_force | 803 | `bool` | no |  |
| revocation_in_force | 814 | `bool` | no |  |
| greatest_end | 825 | `Option<R::T>` | n/a (lookup) |  |

### key_grant

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| in_force_at | 432 | `bool` | no |  |

### layers

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| concluded | 124 | `bool` | no |  |
| concluded_id | 128 | `bool` | no |  |
| get | 231 | `Option<&'a R>` | n/a (lookup) |  |
| past | 242 | `bool` | no |  |
| conclude | 256 | `Concluded<'a, R>` | n/a (lookup) |  |
| arrive | 287 | `Concluded<'a, R>` | n/a (lookup) |  |

### lib

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| covers_at | 175 | `bool` | no |  |

### location

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| resolution | 47 | `Option<u8>` | n/a (lookup) |  |
| parent | 67 | `Option<u64>` | n/a (lookup) |  |
| contains | 78 | `Option<bool>` | no |  |
| in_force | 207 | `Result<bool, Wait<R::Id>>` | yes, a wait (names the row) |  |
| admits_member | 222 | `Result<bool, Wait<R::Id>>` | yes, a wait (names the row) |  |

### manifest

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| count_of | 321 | `Option<Count>` | n/a (lookup) | genesis_bundle_not_anchored (part2:2120) |
| owner_of_from | 486 | `Result<OwnerOf, crate::standing::Nobody>` | yes, typed token |  |
| ends | 593 | `Result<RowEnds<R::Id>, crate::conferral::Refused<R::Id>>` | yes, typed token |  |
| stands | 1294 | `Answer<Id<V>>` | yes, typed token |  |
| stands_held | 1664 | `Answer<RId<R>>` | yes, typed token |  |

### mls

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| seated_before | 308 | `Result<Seated<R::Key>, Wait<R::Id>>` | yes, a wait (names the row) |  |
| members_at | 457 | `Result<BTreeSet<R::Key>, Wait<R::Id>>` | yes, a wait (names the row) |  |
| members_for_commit | 493 | `Result<BTreeSet<R::Key>, Wait<R::Id>>` | yes, a wait (names the row) |  |
| vouches_for_commit | 514 | `Result<BTreeMap<R::Key, BTreeSet<R::Id>>, Wait<R::Id>>` | yes, a wait (names the row) |  |
| delta | 539 | `Result<Delta<R::Key>, Wait<R::Id>>` | yes, a wait (names the row) |  |
| branch_standing | 918 | `Result<bool, Wait<R::Id>>` | yes, a wait (names the row) |  |
| commit_delta | 1001 | `Result<Delta<R::Key>, Wait<R::Id>>` | yes, a wait (names the row) |  |
| key_package_served | 1066 | `bool` | no |  |
| key_package_spent | 1104 | `bool` | no |  |
| welcome_counts | 1131 | `Result<bool, Wait<R::Id>>` | yes, a wait (names the row) |  |
| commit_stands_alone | 1211 | `Result<bool, Wait<R::Id>>` | yes, a wait (names the row) |  |
| branch_standing_from | 1764 | `Result<bool, Wait<R::Id>>` | yes, a wait (names the row) |  |
| commit_delta_from | 1804 | `Result<Delta<R::Key>, Wait<R::Id>>` | yes, a wait (names the row) |  |

### moderation

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| consented | 315 | `bool` | no |  |
| held_for | 336 | `Viewer` | n/a (a word) |  |
| withhold_reading | 628 | `Option<(ReportWord, Vec<usize>)>` | n/a (lookup) |  |
| keep_counts | 690 | `bool` | no |  |
| word_of | 714 | `ReportWord` | n/a (a word) |  |
| report_word | 760 | `ReportWord` | n/a (a word) |  |
| item_held_for | 945 | `Viewer` | n/a (a word) |  |

### ops

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| sel | 23 | `bool,` | no |  |
| sel_before | 31 | `bool,` | no |  |
| least | 77 | `Result<Option<&'a T>, Tie>` | typed, no token |  |
| greatest | 82 | `Result<Option<&'a T>, Tie>` | typed, no token |  |
| min_of | 87 | `Option<V>` | n/a (lookup) |  |
| max_of | 92 | `Option<V>` | n/a (lookup) |  |
| one | 97 | `Option<V>` | n/a (lookup) |  |
| in_range | 123 | `bool` | no |  |
| rule | 131 | `Option<&'a V>` | n/a (lookup) |  |

### planes

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| bulk_family | 141 | `bool` | no |  |
| file_family | 146 | `bool` | no |  |
| blob_family | 165 | `bool` | no |  |
| custody_family | 178 | `bool` | no |  |
| approval_family | 184 | `bool` | no |  |
| installer_family | 191 | `bool` | no |  |
| sized_family | 199 | `bool` | no |  |
| plane | 225 | `Result<Plane, Refusal>` | yes, typed token |  |
| plane_bytes | 241 | `Result<Plane, Refusal>` | yes, typed token |  |

### poll

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| count | 90 | `Option<O>` | n/a (lookup) |  |

### quarantine

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| any | 136 | `bool` | no |  |
| withholders | 170 | `Result<Vec<R::Id>, R::Id>` | yes, names the row |  |

### refused_peer

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| knows | 955 | `bool` | no |  |

### refused_peer_gather

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| has | 244 | `bool` | no |  |
| named | 262 | `Option<bool>` | no |  |
| touched_by | 1166 | `bool` | no |  |
| touched_by_part | 1193 | `bool` | no |  |

### root

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| detail_of | 319 | `Option<Reason>` | yes, string token (untyped) | family_key_id_changed (part2:2137), further_prev_not_newest (part2:2090), genesis_bundle_count_unmet (part2:2123), genesis_bundle_malformed (part2:2119), holder_key_retired (part2:2110), recovery_changes_other_seat (part2:2098), recovery_commitment_mismatch (part2:2100), recovery_commitment_spent (part2:2101), recovery_commitments_not_holders (part2:2132), version_prev_mismatch (part2:2090) |
| counted | 821 | `Result<(), Reason>` | yes, string token (untyped) |  |
| refusal | 835 | `Option<(Reason, Option<Reason>)>` | yes, string token (untyped) |  |
| bounded_settler | 944 | `bool` | no |  |
| void_reason | 1033 | `Option<Reason>` | yes, string token (untyped) | genesis_join_contested (part3:1535) |
| first | 1238 | `Option<B::Id>` | n/a (lookup) |  |
| heads | 1350 | `Option<Vec<B::Id>>` | n/a (lookup) |  |
| in_force | 1605 | `Option<(BTreeSet<B::Key>, BTreeSet<B::Key>)>` | n/a (lookup) |  |
| grant_row | 1763 | `bool` | no |  |
| sub_delegation | 1831 | `Option<bool>` | no |  |
| grant_in_force | 1878 | `Result<(), Reason>` | yes, string token (untyped) | genesis_bundle_not_anchored (part2:2120) |
| halt_in_force | 1957 | `Result<(), Reason>` | yes, string token (untyped) | genesis_bundle_not_anchored (part2:2120) |
| grant_waits | 1986 | `Option<B::Id>` | n/a (lookup) |  |
| grant | 2001 | `Option<&'a G>` | n/a (lookup) |  |
| rebind_counts | 2130 | `Result<(), Reason>` | yes, string token (untyped) | genesis_bundle_not_anchored (part2:2120) |
| pinned | 2177 | `Result<Pin<B::Id>, Wait<B::Id>>` | yes, a wait (names the row) |  |

### route

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| ever_bound | 299 | `bool` | no |  |
| linked_bound | 315 | `bool` | no |  |
| in_force | 341 | `Answer<R::Id>` | yes, typed token |  |

### seat

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| is_identity_reference | 96 | `bool` | no |  |
| from_reference | 105 | `Option<Self>` | n/a (lookup) |  |
| parse | 863 | `Option<RoomProtocol>` | n/a (lookup) | founder_only (part3:336) |
| parse_in | 885 | `Option<RoomProtocol>` | n/a (lookup) |  |
| proposal_expiry_valid | 1020 | `bool` | no |  |
| from_word | 1049 | `Option<Self>` | n/a (lookup) |  |
| kind_of | 1214 | `Option<CommunityKind>` | n/a (lookup) |  |
| liftable_basis | 1276 | `bool` | no |  |
| act_of | 1312 | `Option<(Act, ScopeClass, CommunityKind)>` | n/a (lookup) |  |
| protocol_record | 1511 | `Option<&'a R>` | n/a (lookup) |  |
| protocol_of | 1540 | `Option<&'a R::Word>` | n/a (lookup) |  |
| counted_body | 1596 | `Option<&'a str>` | n/a (lookup) |  |
| community_protocol | 1650 | `Option<RoomProtocol>` | n/a (lookup) |  |
| stalled_recovery | 2027 | `Option<&'static str>` | yes, string token (untyped) |  |
| stalled_recovery_waits | 2037 | `Option<crate::Wait<R::Id>>` | yes, names the row |  |
| declared_count | 2065 | `bool` | no |  |
| keeps_counts | 2137 | `bool` | no |  |
| affiliation_removal | 2235 | `bool` | no |  |
| root_reading | 2300 | `Result<(), &'static str>` | yes, string token (untyped) | acceptance_other_grantee (part3:151) |
| lone_act_duty | 2377 | `Option<&'static str>` | yes, string token (untyped) |  |
| act_in_force | 2754 | `bool` | no |  |
| lone_act_in_force | 2772 | `bool` | no | proven_rogue (part3:867) |
| same_person | 2973 | `bool` | no |  |
| row_counts | 3070 | `bool` | no |  |
| affiliation_path_at | 3197 | `bool` | no |  |
| countersigned | 3726 | `bool` | no |  |
| recovery_verdict | 3892 | `Result<(), &'static str>` | yes, string token (untyped) |  |
| policy_for | 4064 | `Option<(&[String], Choice)>` | n/a (lookup) |  |
| covers | 4074 | `bool` | no |  |
| owner_binding | 5325 | `bool` | no |  |
| stands | 6601 | `bool` | no |  |
| dissolved | 6626 | `bool` | no |  |
| kinds_of | 6676 | `(bool, bool)` | no |  |
| one | 6721 | `Option<R::Key>` | n/a (lookup) |  |
| owner | 6744 | `Option<R::Key>` | n/a (lookup) |  |
| owner_in | 6752 | `Option<R::Key>` | n/a (lookup) |  |
| owner_in_unstated | 6759 | `Option<R::Key>` | n/a (lookup) |  |
| owner_binding | 6768 | `Option<(R::Key, BTreeSet<R::Id>)>` | n/a (lookup) |  |
| tips_common | 7134 | `Option<BTreeSet<R::Key>>` | n/a (lookup) |  |
| tips_fold | 7216 | `Option<BTreeSet<R::Key>>` | n/a (lookup) |  |
| holders_at | 7435 | `Option<BTreeSet<R::Key>>` | n/a (lookup) |  |
| stands_at | 7453 | `Option<bool>` | no |  |
| stands_within | 7468 | `bool` | no |  |
| stands_at_instant | 7490 | `bool` | no |  |
| answers | 7525 | `bool` | no |  |
| approves | 7530 | `bool` | no |  |
| deferral_seat_at | 7548 | `Option<DeferralSeat>` | n/a (lookup) |  |
| is_election | 8183 | `bool` | no |  |
| key_record_ended | 8217 | `bool` | no |  |
| own_row | 8742 | `bool` | no |  |
| seat_lane_ends_ok | 8760 | `bool + 'c` | no |  |
| registered_self_unseat | 8767 | `bool` | no |  |
| word_of | 8868 | `Option<(R::Key, bool, bool)>` | n/a (lookup) |  |
| place_reading | 8923 | `Option<(bool, bool)>` | n/a (lookup) |  |
| kinds_at | 8997 | `(bool, bool)` | no |  |
| kinds_at_in | 9009 | `(bool, bool)` | no |  |
| statement_voice_at | 9374 | `Option<StatementVoice<R::Key>>` | n/a (lookup) |  |
| person_at | 9401 | `Option<ObjOf<R>>` | n/a (lookup) |  |
| author_person_at | 9490 | `Option<R::Key>` | n/a (lookup) |  |
| author_revoker_at | 9761 | `Option<R::Key>` | n/a (lookup) |  |
| withdrawal_by_author | 9904 | `bool` | no |  |
| withdrawal_by_author_kept | 9944 | `bool` | no |  |
| key_evicted | 10072 | `bool` | no |  |
| key_evicted_at | 10084 | `bool` | no |  |
| live_owner | 10872 | `Option<R::Key>` | n/a (lookup) |  |
| live_owner_in | 10887 | `Option<R::Key>` | n/a (lookup) |  |
| live_owner_in_unstated | 10899 | `Option<R::Key>` | n/a (lookup) |  |
| live_binding_in | 10910 | `Option<(R::Key, BTreeSet<R::Id>)>` | n/a (lookup) |  |
| live_binding | 10927 | `Option<(R::Key, BTreeSet<R::Id>)>` | n/a (lookup) |  |
| one_owner | 11107 | `Result<R::Key, OwnerSplit<R::Key>>` | typed, no token |  |
| live_binding_at | 11132 | `Option<(R::Key, BTreeSet<R::Id>)>` | n/a (lookup) |  |
| owner_confers | 11229 | `Option<Conferral<R::Key, R::Id>>` | n/a (lookup) |  |
| members_at_row | 11279 | `Result<BTreeSet<R::Key>, crate::Wait<R::Id>>` | yes, a wait (names the row) |  |
| keys | 11791 | `bool` | no |  |
| voice | 11800 | `Option<R::Key>` | n/a (lookup) |  |
| machine_seated_in | 11963 | `bool` | no |  |
| stands | 13712 | `bool` | no |  |
| lift_voices | 14230 | `Option<(R::Key, BTreeSet<R::Key>)>` | n/a (lookup) |  |
| final_by_ack | 14401 | `bool` | no |  |
| met | 14502 | `bool` | no |  |
| met_wide | 14509 | `bool` | no |  |
| merge_concludes | 14765 | `bool` | no |  |
| seat_rule | 14898 | `bool` | no |  |
| seat_rule_why | 14913 | `Result<bool, crate::Wait<R::Id>>` | yes, a wait (names the row) |  |
| group_of | 14942 | `Result<Option<ObjOf<R>>, Rivals<R::Id>>` | typed, no token |  |
| group_at | 14962 | `Option<ObjOf<R>>` | n/a (lookup) |  |
| widening_enabled | 15242 | `Result<(), Refusal>` | yes, typed token |  |
| infra_live | 15900 | `Option<Liveness>` | typed, no token |  |
| conclude | 15940 | `Concluded<'a, R>` | n/a (lookup) |  |
| is_founder | 16528 | `bool` | no |  |
| still_met | 16891 | `bool` | no |  |
| group_count | 17661 | `Option<bool>` | no |  |
| removal_floor_met | 17675 | `bool` | no |  |
| authority_gate_at | 17874 | `bool` | no |  |
| unseats | 18050 | `bool` | no |  |
| roster_change | 18123 | `Option<RosterChange<R::Key>>` | n/a (lookup) |  |

### seat::vote

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| room_answer | 477 | `Result<RoomAnswer<R::Id, R::Key>, RoomWait<R::Id>>` | typed, no token |  |
| election_counts | 571 | `bool` | no |  |
| election_now | 658 | `Result<ElectionNow<R::Id, R::Key>, NoElection>` | typed, no token |  |
| election_view_stop | 687 | `Option<ViewStop>` | n/a (lookup) |  |
| room_locked_in | 702 | `bool` | no |  |
| room_locked_in_full | 872 | `bool` | no |  |

### signers

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| may_sign | 139 | `Answer` | typed, no token |  |
| reads | 154 | `Answer` | typed, no token |  |

### standing

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| owner_of | 346 | `Result<Result<&'a R, Nobody>, R::Id>` | yes, typed token |  |
| answers | 509 | `Outcome<R::Id, R::Key>` | yes, typed token |  |
| detail | 617 | `Option<&'static str>` | yes, string token (untyped) |  |

### study

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| door | 144 | `Option<Door>` | yes, typed token |  |

### suites

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| well_formed | 79 | `bool` | no |  |
| door | 148 | `Result<(), SuiteRefused>` | typed, no token |  |

### tables

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| law_from_tables | 172 | `Result<SeatLaw, Vec<LawRefusal>>` | typed, no token | accord_halt (part4:2247), community_remove (part3:336), moderator_recall (part4:2160) |

### trust

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| declares | 51 | `bool` | no |  |
| classes | 55 | `Option<&BTreeSet<C>>` | n/a (lookup) |  |
| refusal | 86 | `Option<&'static str>` | yes, string token (untyped) |  |
| admits | 95 | `bool` | no |  |
| reaches | 107 | `bool` | no |  |
| reaches | 165 | `bool` | no |  |

### trust_rows

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| refusal | 608 | `Option<&'static str>` | yes, string token (untyped) |  |
| standing | 739 | `Option<&'static str>` | yes, string token (untyped) |  |
| read_licence | 813 | `Result<(), Unhonoured>` | typed, no token |  |

### window

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| is_parent_of | 137 | `bool` | no | self_roster_evict (part3:2415) |
| bound_family | 279 | `Option<&'r str>` | n/a (lookup) |  |
| author_apart | 926 | `bool` | no |  |
| rule | 1097 | `Option<bool>` | no |  |
| rule_why | 1110 | `Option<Result<bool, crate::Wait<R::Id>>>` | yes, a wait (names the row) |  |
| rule_bound | 1122 | `Option<bool>` | no |  |
| rule_bound_why | 1135 | `Option<Result<bool, crate::Wait<R::Id>>>` | yes, a wait (names the row) |  |
| outcome | 1303 | `Outcome` | yes, typed token |  |
| landing_stands | 1451 | `bool` | no |  |
| self_roster_stands | 1508 | `bool` | no | self_roster_add (part3:429), self_roster_evict (part3:2415) |
| outcome_bound | 1567 | `Outcome` | yes, typed token |  |
| family_lone_stands | 1984 | `bool` | no |  |
| reason | 2198 | `Option<&'static str>` | yes, string token (untyped) |  |
| other | 2545 | `Option<&'static str>` | yes, string token (untyped) |  |
| spec_from_policy | 2608 | `Result<WindowSpec<T>, Vec<PolicyRefusal>>` | typed, no token | cancel_over (part4:2281) |

### withdraws

| function | line | returns today | host can tell why? | Constitution tokens in the body |
|---|---|---|---|---|
| read_cell | 139 | `bool` | no |  |
| kept | 162 | `bool` | no |  |
| keeps_copy | 171 | `bool` | no |  |
| admits | 345 | `Result<Admitted<R::Id>, Refusal<R::Id>>` | yes, typed token |  |

## Where a host today cannot tell WHY the answer is no

Each line is a function whose no carries no reason, or a reason with no token. A host that wants the reason today has to call a second function or work it out from the rows. Where a sibling that gives the reason exists it is named. Left out of this list: parsers, finders and structural tests on a graph or a held set (`is_empty`, `in_past`, `concurrent`, `idx`, `from_word` and the like), whose no is absence and not a refusal of a row; the by-module table still shows them. The judgement of which bool is a refusal is the coordinator is to judge.


**accord_halt**

- `pauses` (line 94, `bool`): The agents are paused by it.

**audience**

- `receives` (line 1050, `bool`): Whether peer node `node` receives the rows of audience `a` (persist's question; 0.5.7). [`Audience::Everyone`]

**consent**

- `conclude_rule` (line 193, `bool`): The conclusion rule for the consent rows: a grant concludes when [`well_formed`]; a withdrawal when it names a
- `covers_class` (line 207, `bool`): Whether the classes cover `class`: the replication-class vocabulary's rule. An entry ending in `:` is a namesp
- `covers` (line 223, `bool`): no doc line
- `voice` (line 241, `bool`): Whether grant `g`'s signer's signature counts by the key view.
- `placed` (line 294, `bool`): Whether grant `g` is placed at `at` ([`federation_of`] is [`Federation::Placed`]).
- `may_withdraw` (line 387, `bool`): Who may withdraw grant `g` by withdrawal `w`, ONE RULE (the Constitution, A3), over `w`'s past: the grant's
- `withdrawn` (line 435, `bool`): Whether a held withdrawal that counts ends grant `g` at `at` (`None`: at every held row): one that `at` is not
- `in_term` (line 450, `bool`): Whether grant `g` is inside its term at the caller's instant `now`.
- `in_force` (line 483, `bool`): Whether grant `g` (an id) is in force at `at` (`None`: over every held row), at the caller's instant `now`.
- `bilateral` (line 524, `bool`): A bilateral peering at `at`: `a`'s grant to `b` and `b`'s grant to `a`, both in force (CC 3.3.7: each

**consent_state**

- `scope_covers` (line 210, `bool`): Whether a consent `scope` token held covers the scope wanted: the consent-scope vocabulary's covers rule
- `consent_read_why` (line 305, `Result<Vec<usize>, NotGranted>`): typed but no token: consent_state::NotGranted, an enum with no as_str

**copy**

- `is_stranger` (line 566, `bool`): Whether they are strangers.

**cut**

- `counts` (line 332, `bool`): Whether row `i` counts.

**derived**

- `counts` (line 91, `bool`): Removal by causal past (`Causal.counts`): row `i` counts iff it concluded and it is in the past of every
- `means` (line 157, `bool`): Whether row `i` means something to the reader: it concluded and its signer is in the reader's reach.

**epoch**

- `rotation_due` (line 201, `bool`): Whether a rotation of `mint` is due (CC 4.4.3.10: "when its current epoch key was wrapped to a device that is 

**erasure**

- `purge_counted` (line 282, `Result<(), &'static str>`): token is a bare string, not an enum arm

**graph**

- `waiting` (line 581, `bool`): Whether row `i` is on a cycle of names, or names a row that is: a row no kept set holds, which

**head**

- `counts_at` (line 675, `bool`): Whether act `a` counts at the head it names: no counted cut of it concurrent with it at that head or at
- `settled` (line 710, `bool`): Whether act `a` is settled: clean receipts from n − t + 1 of the n members at its head.
- `closed_for_me` (line 724, `bool`): Whether act `a`'s count at its head is final for this node: its head is strictly in the past of the own

**held**

- `admit` (line 368, `Result<Admitted<R::Id>, Refused>`): typed but no token: held::Refused {Duplicate, NotWellFormed}, no as_str
- `admit_foreign` (line 378, `Result<Admitted<R::Id>, Refused>`): typed but no token: held::Refused, no as_str
- `differential` (line 703, `Result<(), Mismatch<R::Id>>`): typed but no token: held::Mismatch, no as_str
- `differential_foreign` (line 711, `Result<(), Mismatch<R::Id>>`): typed but no token: held::Mismatch, no as_str

**held_view**

- `admit` (line 302, `Result<Admitted<I>, Refused>`): typed but no token: held::Refused, no as_str
- `resume` (line 565, `Result<Self, CheckpointError<I>>`): typed but no token: CheckpointError, no as_str
- `differential` (line 703, `Result<(), Mismatch<I>>`): typed but no token: held::Mismatch, no as_str

**key_end**

- `conclude_rule` (line 120, `bool`): The conclusion rule: a first record concludes; a renewal concludes when it names its own key's record;
- `conclude_rule_with_seat` (line 162, `bool`): [`conclude_rule`] for a store that holds the seat lane too: a rotation of `k` with `k`'s registered self-unsea
- `live` (line 202, `bool`): Whether key `k` is live at `now`: one of its own concluded records covers now, and it has not revoked
- `ended` (line 211, `bool`): Whether key `k` has ended at `now`: no record of it states an end after now, or it revoked itself by now.
- `counts` (line 225, `bool`): Whether concluded row `i` counts, by THE END RULE every count reads: a statement of key `k` counts only where 
- `counts_by` (line 238, `bool`): THE END RULE for key `k`'s signature on concluded row `i` (a statement, or a seat row `k` signed or cosigned, 
- `voided` (line 247, `bool`): Whether rotation `rot` (a concluded record rotating a key) is VOIDED by the person's self roster (T3): an id o
- `revocation_stands` (line 300, `bool`): Whether a revocation of key `k` (either form) is an end of `k` against `k`'s unvoided rotations `rots` (the
- `revoked_at` (line 392, `bool`): THE ONE READING OF "key `k` has revoked itself" over the concluded set `c`, in either lane (the revocations am
- `revoked_in` (line 408, `bool`): Whether key `k` has revoked itself in either lane among the concluded rows `rows` of `c` (read over those rows
- `counts_for` (line 451, `bool`): THE END RULE read for a reader (A KEY END IS A CUT, CC 2.4.1.1): key `k`'s signature on concluded row `i` coun
- `own_row` (line 506, `bool`): THE READER'S OWN ROW, one definition for every reader's line (limb (b) of [`counts_for`], and the line
- `live_at` (line 703, `Option<bool>`): [`live`] **at a held row** (0.3): at the instant row `at` states ([`crate::Dated`]), never a clock. `None`
- `ended_at` (line 712, `Option<bool>`): [`ended`] at the instant row `at` states; `None` when `at` is not held or states no instant.
- `record_in_force` (line 803, `bool`): Whether the key record `id` is in force at `now` (a key's record life, CC 2.4.1.1 "A key's own end": "A key is
- `revocation_in_force` (line 814, `bool`): Whether the revocation row `id` is in force: it is concluded and it is a revocation SIGNED BY THE KEY IT REVOK

**key_grant**

- `in_force_at` (line 432, `bool`): Whether the concluded grant `gid` is in force for an act standing at row `at` (the seat lane, CC 3.3.2 rule 4)

**lib**

- `covers_at` (line 175, `bool`): Whether a row stated from `from` until `until` covers `t`: `from <= t < until`, half-open; a missing bound

**mls**

- `key_package_served` (line 1066, `bool`): Whether a store serves the KeyPackage `package` (M12): it is held and a KeyPackage ([`CommitRow::is_key_packag
- `key_package_spent` (line 1104, `bool`): Whether the KeyPackage `package` is spent: [`key_package_spent_by`] names a Commit.

**moderation**

- `consented` (line 315, `bool`): Whether `viewer` has a live view-consent for `item` answering the flag `class`: a concluded `view_consent` who
- `keep_counts` (line 690, `bool`): Whether a moderator's approve-to-keep, the row `keep`, counts at this reader (CC 4.5.13; `REPORTS.md` R11): it

**ops**

- `least` (line 77, `Result<Option<&'a T>, Tie>`): typed but no token: ops::Tie
- `greatest` (line 82, `Result<Option<&'a T>, Tie>`): typed but no token: ops::Tie

**refused_peer**

- `knows` (line 955, `bool`): The keys the node knows, over the rows held: a key of its person ([`Reader::known_person`]), a device of a liv

**refused_peer_gather**

- `named` (line 262, `Option<bool>`): The answer given to `IsNamed(id)`.
- `touched_by` (line 1166, `bool`): May row `r`, landing or erased, change the answer to the question `q`. The store drops a kept answer by it: it
- `touched_by_part` (line 1193, `bool`): May row `r`, landing or erased, change this part of the known set (`Trusted` is the caller's own: never).

**root**

- `bounded_settler` (line 944, `bool`): A settler at a head that names one contested sibling there ([`RootBundle::settles`]) as the one that stands
- `grant_row` (line 1763, `bool`): A grant EXISTS: counted at a strict majority over the live holders of the bundles it names (one: its
- `sub_delegation` (line 1831, `Option<bool>`): Whether the scope in force at the reader carries sub_delegation for the grant's duty (what every bundle in

**route**

- `ever_bound` (line 299, `bool`): Whether `key` was ever bound (CC 5.4.6 item 1: an identity is anonymous "from its first run or never ... no la
- `linked_bound` (line 315, `bool`): Whether some key other than `key`, in the closure from `key` under `links`, was ever bound ([`ever_bound`]; CC

**seat**

- `proposal_expiry_valid` (line 1020, `bool`): Whether proposal `pr` states a valid end (CC 3.1.3.2: "`expires_at` is REQUIRED on a proposal, after its
- `liftable_basis` (line 1276, `bool`): Whether the members' lift reaches lone act `r` by its basis (CC 4.5.13 "What no lift reaches"): a takedown not
- `declared_count` (line 2065, `bool`): Whether the keys `voices` meet community `obj`'s DECLARED `consensus_protocol` in force in past `p`
- `keeps_counts` (line 2137, `bool`): Whether the `membership:keeps` row `p.row()` counts (CC 3.1.3.2, "The tips": "A counted `membership:keeps` row
- `affiliation_removal` (line 2235, `bool`): A counted removal of a member of an affiliation (the acts row `remove / member / affiliation`:
- `root_reading` (line 2300, `Result<(), &'static str>`): token is a bare string, not an enum arm
- `act_in_force` (line 2754, `bool`): Whether act `act` (a quarantine marker, a slashing verdict or a takedown notice; any other row: whether it
- `lone_act_in_force` (line 2772, `bool`): [`act_in_force`] for a lone act read under the duty `duty`, whatever the row's kind: the end rule (E1 to E8), 
- `same_person` (line 2973, `bool`): Keys `a` and `b` are one person in `pp` ([`persons_over`]): by the list, as a base reads them ([`Persons::memb
- `row_counts` (line 3070, `bool`): Whether row `x` (index) COUNTS, read for the seat of `key` (the one the act stands on, [`seat_key`]: for a wit
- `affiliation_path_at` (line 3197, `bool`): `affiliation_path` for row `i` of the set `seats` is built on, read over that row's own past.
- `countersigned` (line 3726, `bool`): The one reading of the countersign a caller takes (trust_rows' onward edges): row `i` of the set `seats` is bu
- `recovery_verdict` (line 3892, `Result<(), &'static str>`): token is a bare string, not an enum arm
- `covers` (line 4074, `bool`): Whether a scope held covers the scope wanted: equal, or the wanted one narrower by a `:` segment. This is also
- `owner_binding` (line 5325, `bool`): The one recogniser of an owner binding on the wire (CC 3.2, "Who owns a key"), BY ITS FAMILY ALONE (the
- `stands` (line 6601, `bool`): Whether key `k` stands in scope `s` over `o` (rooted at `root`, when given). With several tips, a key
- `dissolved` (line 6626, `bool`): Group `o` is dissolved: a concluded dissolution of it is held ([`SeatRow::dissolves`]), or, with no signer,
- `kinds_of` (line 6676, `(bool, bool)`): The kinds key `k` is a machine's by in its seat of scope `s` over `o`, `(node, agent)`: asked of the row that 
- `stands_at` (line 7453, `Option<bool>`): Whether key `k` stands in scope `s` over `o` at the instant row `at` states; `None` when `at` is not
- `stands_within` (line 7468, `bool`): Whether key `k` stands in scope `s` over `o` within a seat's term at the instant `t` a row states: at `t`,
- `stands_at_instant` (line 7490, `bool`): Whether key `k` stands in scope `s` over `o` at instant `t`: [`Seats::stands_at`] at an instant the caller
- `answers` (line 7525, `bool`): A response it signs is admitted (CC 4.3, Admission): every seat but [`DeferralSeat::Unseated`].
- `approves` (line 7530, `bool`): An approval it signs may authorise an identity amendment (CC 4.3: "it is signed by the conferrer or by the
- `is_election` (line 8183, `bool`): An election's seating: an offer conferred by a count ([`Conf::Group`]) whose policy reads as
- `key_record_ended` (line 8217, `bool`): The key's own end in a row's past, for its person (ruled on CIRISConstitution#224): the key's own revocation
- `own_row` (line 8742, `bool`): THE READER'S OWN ROW, the one definition for every reader's line (`key_end`'s limb (b) and [`takes_up`]): row
- `seat_lane_ends_ok` (line 8760, `bool + 'c`): The key-end cut with no key lane: row `a` is in the PAST of each of `own`'s [`registered_ends`] (a row concurr
- `registered_self_unseat` (line 8767, `bool`): Row `q` is key `k`'s revocation in the seat lane: an unseat of `k`'s `registered` seat over `k`, by `k` itself
- `kinds_at` (line 8997, `(bool, bool)`): THE ONE READING of a key's kind (`KEY_KIND.md` 1): the kinds key `k` is a machine's by IN THE PLACE that row `
- `kinds_at_in` (line 9009, `(bool, bool)`): [`kinds_at`] where only rows are at hand: the kinds key `k` is a machine's by in the place row `row` gives it,
- `withdrawal_by_author` (line 9904, `bool`): Whether the withdrawal on row `w` is by the author of the row it names, read over everything the reader HOLDS:
- `withdrawal_by_author_kept` (line 9944, `bool`): [`withdrawal_by_author`] for a target whose own past the reader no longer holds (it dropped that past, or hold
- `key_evicted` (line 10072, `bool`): Whether `c` holds a concluded, landed eviction of `k` from a self roster (an end of `k`'s voice, whatever row 
- `key_evicted_at` (line 10084, `bool`): Whether the key `k` is ended for the row `at` it signed (CC 3.3.6.4 "A device added back": "Where it keeps its
- `one_owner` (line 11107, `Result<R::Key, OwnerSplit<R::Key>>`): typed but no token: seat::OwnerSplit, no as_str
- `keys` (line 11791, `bool`): Whether this count reads keys, not persons (a self roster's own count).
- `machine_seated_in` (line 11963, `bool`): Whether a row among `rows` HAS seated `key` in room `room` as a machine: an `agent` seat, or a seat that the k
- `stands` (line 13712, `bool`): Whether row `i` of `c` concluded and, where it is a self roster's counted change, stands at the current readin
- `final_by_ack` (line 14401, `bool`): Counted act `i` of `c` is FINAL BY ACKNOWLEDGEMENT: it concluded as a count (its own count met: not a lone act
- `met` (line 14502, `bool`): Whether a count is met: `yes` voices of `n`, under `policy`.
- `met_wide` (line 14509, `bool`): [`met`] over counts wider than a `usize`: a base a caller states as a `u64` (`window::Base::Stated`) is
- `merge_concludes` (line 14765, `bool`): A roster merge concludes where (the Constitution's ruling): it names two or more tips of its room, none in ano
- `seat_rule` (line 14898, `bool`): The conclusion rule of the seat: was an offer, unseat, acceptance or withdrawal validly made, at the Sibling: seat_rule_why (a wait).
- `group_of` (line 14942, `Result<Option<ObjOf<R>>, Rivals<R::Id>>`): typed but no token: seat::Rivals, no as_str
- `infra_live` (line 15900, `Option<Liveness>`): typed but no token: Liveness
- `is_founder` (line 16528, `bool`): Whether `key` is a founder of `obj` at row `at` (a row of `c`), for a family or an infrastructure community
- `still_met` (line 16891, `bool`): Counted row `p.row()`'s count is still met over `p` with the voices `void` taken out: the one re-count for a v
- `group_count` (line 17661, `Option<bool>`): Whether a group's count is met: [`seat_rule`]'s `Conf::Group` arm after the members and voices are read,
- `removal_floor_met` (line 17675, `bool`): The community's floor on a removal (CC 4.5.13: "In a community the floor is never fewer than two voices"; CC
- `authority_gate_at` (line 17874, `bool`): `authority_gate` for the row a past is of: the one gate read again over another past than the one the row
- `unseats` (line 18050, `bool`): The row unseats a key: [`RosterChange::Removal`], [`RosterChange::Resignation`] or [`RosterChange::Both`].

**seat::vote**

- `room_answer` (line 477, `Result<RoomAnswer<R::Id, R::Key>, RoomWait<R::Id>>`): typed but no token: vote::RoomWait, no as_str
- `election_counts` (line 571, `bool`): Whether acceptance `ai` of a moderator election concludes over its own concluded causal past `p` (`CutSpec::el
- `election_now` (line 658, `Result<ElectionNow<R::Id, R::Key>, NoElection>`): typed but no token: vote::NoElection, no as_str
- `room_locked_in` (line 702, `bool`): Whether community `obj` is locked over the concluded rows of `c` (`CutSpec::room_locked`'s answer, for an adop
- `room_locked_in_full` (line 872, `bool`): [`room_locked_in`] with no shortcut: the seats are read whatever the past holds. A test holds it equal to [`ro

**signers**

- `may_sign` (line 139, `Answer`): typed but no token: signers::Answer / Refusal, no as_str
- `reads` (line 154, `Answer`): typed but no token: signers::Answer / Refusal, no as_str

**suites**

- `door` (line 148, `Result<(), SuiteRefused>`): typed but no token: suites::SuiteRefused, no as_str

**tables**

- `law_from_tables` (line 172, `Result<SeatLaw, Vec<LawRefusal>>`): typed but no token: Vec<LawRefusal>, no as_str

**trust**

- `admits` (line 95, `bool`): An admitted edge admits a class when it lists it, or when its list is absent (an empty list is read only if

**trust_rows**

- `read_licence` (line 813, `Result<(), Unhonoured>`): typed but no token: trust_rows::Unhonoured, no as_str

**window**

- `author_apart` (line 926, `bool`): Whether no clause of `w` counts the opener's signer: every counted clause (one not over [`Base::Opener`]) is
- `rule_bound` (line 1122, `Option<bool>`): [`rule`], with each opener's table taken through the act binding where the law carries one (`law.acts`): the Sibling: rule_bound_why (a wait).
- `landing_stands` (line 1451, `bool`): Whether landing `l` of window `pid` STANDS (CC 3.3.6.4, "Recount" and "The outcome"): the window's outcome und
- `self_roster_stands` (line 1508, `bool`): Whether landing `l` of a self roster's lone-path window (`self_roster_evict`, `self_roster_add`: CC 3.3.6.4) s
- `family_lone_stands` (line 1984, `bool`): Whether landing `l` of a family's lone admission STANDS (CC 3.3.4, CC 3.3.6.4 "Recount" and "The outcome"; CC 
- `spec_from_policy` (line 2608, `Result<WindowSpec<T>, Vec<PolicyRefusal>>`): typed but no token: Vec<PolicyRefusal>, no as_str

## The text's tokens, the renames owed and the names owed by the text

Criterion 6 as a table: `evidence/refusal_tokens.tsv` has one row for every token of the Constitution's own list (`manifests/refusal_tokens.tsv` at `rc26`), written by `tools/refusal_tokens.py` and held by `python3 -I tools/refusal_tokens.py --check` (a step of `./check.sh`, in the `models_a` shard). Its columns: `token`, `kind`, `section` (the list's); `whose` (who decides it: `kernel`, `transport`, `storage`, `app`, `text-only`, `undetermined`); `served_by` (for a kernel token: the enum and variant whose accessor gives exactly this token; `string <fn>` where a function returns it as a bare string; `untyped <fn>` where a function decides it and says yes or no only; `missing` where no function of the crate decides it); `model` (where `models/` gives it); `note`. `served_by` and `model` are read from the source each time; `whose` and the `untyped` function are judged by hand in `evidence/refusal_judgments.tsv`. A token the list gives twice (`federation_set_semantics_unsorted`, `seat_opted_out`) is one row with its two kinds and sections joined by `|`.

Counts at this tree: whose: app 23, kernel 261, storage 2, text-only 74, transport 52, undetermined 1. kernel served_by: enum 81, missing 165, string 4, untyped 11.

Every token the crate serves that is not in the list is named in `evidence/crate_own_tokens.tsv`, by token, by type or by function, with a class and the reason: `vocab` (a state, an answer or a class word: not a refusal), `message` (a sentence for a person), `crate-only` (a refusal of the crate's own store, checkpoint or tests, with no counterpart in the text), `rename` (the same refusal as a token of the text, under another name) and `name-owed` (the refusal is a refusal, and the text states it in words only). `--check` fails when the crate serves a token that is in neither, and when an entry names nothing the crate serves.

### Renames owed

A token the crate serves whose name is not the text's, although the text names the same refusal. The rename is not done here (it changes what a host reads and what a fixture holds); the crate may serve both until the fixtures move.

| the crate's token | where | the text's token | why it is the same refusal |
|---|---|---|---|
| `acceptance_adult_unstated` | `age::Refusal::AcceptanceAdultUnstated` | `duty_acceptance_adult_unstated` | 4.5.4: an acceptance by a person that does not state it is adult takes no duty seat: the same refusal |
| `family_unknown` | `audience::Refusal::FamilyUnknown`, `blind::Refusal::FamilyUnknown`, `erasure::Reason::FamilyUnknown`, `signers::Refusal::FamilyUnknown` | `namespace_family_unregistered` | 3.1.7: a family with no registry row is refused: the same refusal, read from the family table (audience, blind and erasure serve it) |
| `named_outside_audience` | `audience::Refusal::NamedOutsideAudience` | `subject_outside_audience` | 2.1: "A row naming a key outside its audience concludes nothing": the same refusal (audience::Refusal::NamedOutsideAudience) |
| `not_placed` | `public_rooms::NotRead::NotPlaced` | `public_room_row_not_placed` | 3.2: the same refusal of a request for a row that is not placed in the public room |
| `recovery_changes_more` | `seat::RecoveryWhy::ChangesMore` | `recovery_changes_other_seat` | 2.6.1.11: a recovery changes more than its holder's key-record citation and commitment: the same detail |

### Names owed by the text

A refusal the crate serves and the text states in words only. Each row is a question for the Constitution: the token the text gives (or the text's own words to add) for that refusal.

| the crate's token | where | question |
|---|---|---|
| `already_member` | `window::LoneReason::AlreadyMember` | What is the Constitution's token for this refusal: the person is a member in the landing's past? |
| `anonymous` | `onion::Why::Anonymous` | What is the Constitution's token for this refusal: The node is in anonymous mode? |
| `authority_not_reached` | `trust_rows::Unhonoured::Standing#word`, `trust_rows::Unhonoured::NotReached#word` | What is the Constitution's token for this refusal: The licence is not its authority's act in force ([NOT_AUTHORITY], [LINK_WITHDRAWN])? |
| `cited_binding_not_held` | `seat::RootReadingWhy::CitedBindingNotHeld` | What is the Constitution's token for this refusal: a binding the acceptance cites is not held: a wait? |
| `cohort_subkind_after_founding` | `seat::FoundingRefusal::SubkindAfterFounding#token` | What is the Constitution's token for this refusal: a later version of a community's record (scope record) states another cohort_subkind than the first version's, and concludes nothing (answer 4: who reads a room is fixed by its first version)? |
| `cosign_missing` | `age::Refusal::CosignMissing` | What is the Constitution's token for this refusal: An act of a person under 16 has no standing guardian's co-signature? |
| `count_not_met` | `seat::KeepsWhy::CountNotMet` | What is the Constitution's token for this refusal: the count a removal of the member takes in that room is not met? |
| `deputy_key_unannounced` | `seat::DeputyKey::Unannounced` | What is the Constitution's token for this refusal: In a public room a deputy's act counts only from a key whose occurrence sits on a node with a live federation-scope owner-binding (the reason CC 4.4.3.6 gives for a joiner holds of every key that signs a row the room serves; the answer D8 of the Constitution's session, 2027-01-02, derived)? |
| `descent_undecided` | `erasure::Reason::DescentUndecided` | What is the Constitution's token for this refusal: The family's descends_on_withdrawal cell is undecided: a withdrawal drops nothing? |
| `device_policy` | `onion::NotNow::DevicePolicy` | What is the Constitution's token for this refusal: A phone by default, not on Wi-Fi while charging on a connection that is not metered? |
| `digest_mismatch` | `blob::FetchFailure::DigestMismatch` | What is the Constitution's token for this refusal: The bytes arrived whole and their digest is not the one the row cites? |
| `direct_link_stands` | `mailbox::Refusal::DirectLinkStands` | What is the Constitution's token for this refusal: A scoped body, while a direct link to the recipient stands? |
| `edge_not_an_act` | `standing::Nobody::EdgeNotAnAct` | What is the Constitution's token for this refusal: The deputy edge it names (via) is a held row that is no act? |
| `ended` | `consent_state::NotGranted::Ended` | What is the Constitution's token for this refusal: The target ended (any party's fold is [Stance::Ended])? |
| `family_ambiguous` | `audience::Refusal::FamilyAmbiguous` | What is the Constitution's token for this refusal: Two family patterns tie on the row's family? |
| `follows_ambiguous` | `audience::Refusal::FollowsAmbiguous` | What is the Constitution's token for this refusal: It cites several rows, so names no one row it follows? |
| `follows_mismatch` | `audience::Refusal::FollowsMismatch` | What is the Constitution's token for this refusal: It is not at the placement of the row it follows? |
| `follows_not_held` | `audience::Refusal::FollowsNotHeld` | What is the Constitution's token for this refusal: The row it follows is not held? |
| `follows_not_named` | `audience::Refusal::FollowsNotNamed` | What is the Constitution's token for this refusal: A row of a follows family names no row it follows? |
| `follows_unplaced` | `audience::Refusal::FollowsUnplaced` | What is the Constitution's token for this refusal: The row it follows is refused or undecided? |
| `follows_wider` | `audience::Refusal::FollowsWider` | What is the Constitution's token for this refusal: Its audience is wider than the row it follows (its signer or a key it names is outside it)? |
| `gate_closed` | `age::Refusal::GateClosed` | What is the Constitution's token for this refusal: Adult content is behind a gate the reader's own node answers no? |
| `grant_bundle_void` | `root::Why::GrantBundleVoid` | What is the Constitution's token for this refusal: grant_bundle_void? |
| `grant_bundles_not_antichain` | `root::Why::GrantBundlesNotAntichain` | What is the Constitution's token for this refusal: grant_bundles_not_antichain? |
| `grant_count_short` | `root::Why::GrantCountShort` | What is the Constitution's token for this refusal: grant_count_short? |
| `grant_duty_not_this_seat` | `root::Why::GrantDutyNotThisSeat` | What is the Constitution's token for this refusal: grant_duty_not_this_seat? |
| `grant_identity_not_user` | `root::Why::GrantIdentityNotUser` | What is the Constitution's token for this refusal: grant_identity_not_user? |
| `grant_not_federation` | `signers::ShapeRefusal::GrantNotFederation` | What is the Constitution's token for this refusal: A root's grant placed at a scope other than federation? |
| `grant_scope_not_in_force` | `root::Why::GrantScopeNotInForce` | What is the Constitution's token for this refusal: grant_scope_not_in_force? |
| `grant_scope_not_this_room` | `root::Why::GrantScopeNotThisRoom` | What is the Constitution's token for this refusal: grant_scope_not_this_room? |
| `grant_unknown` | `root::Why::GrantUnknown` | What is the Constitution's token for this refusal: grant_unknown? |
| `grant_unplaced` | `signers::ShapeRefusal::GrantUnplaced` | What is the Constitution's token for this refusal: A root's grant with no cohort_scope? |
| `grant_voices_not_in_force` | `root::Why::GrantVoicesNotInForce` | What is the Constitution's token for this refusal: grant_voices_not_in_force? |
| `guardian_adult_unstated` | `age::Refusal::GuardianAdultUnstated` | What is the Constitution's token for this refusal: A guardian's binding that carries no statement of the guardian's own key that it is an adult at the provider level? |
| `halt_signer_not_in_force` | `root::Why::HaltSignerNotInForce` | What is the Constitution's token for this refusal: halt_signer_not_in_force? |
| `halt_unknown` | `root::Why::HaltUnknown` | What is the Constitution's token for this refusal: halt_unknown? |
| `head_not_newest` | `seat::KeepsWhy::HeadNotNewest` | What is the Constitution's token for this refusal: it does not name the newest heads in its own past (H1)? |
| `hop_key_reused` | `onion::Why::HopKeyReused` | What is the Constitution's token for this refusal: A half of the hop key is reused? |
| `invalid_expiry` | `window::LoneReason::InvalidExpiry` | What is the Constitution's token for this refusal: the proposal states no valid end ([seat::proposal_expiry_valid])? |
| `kept_elsewhere` | `erasure::Reason::KeptElsewhere` | What is the Constitution's token for this refusal: Another section keeps the record (CC 2.7.10): the erasure would drop what it keeps? |
| `landing_not_standing` | `window::LoneReason::LandingNotStanding` | What is the Constitution's token for this refusal: a landing states landed and the window does not give it? |
| `lapsed` | `copy::Reason::Lapsed`, `trust_rows::Unhonoured::Lapsed#word` | What is the Constitution's token for this refusal: It has lapsed (not retained), the caller's reading? |
| `licensure_instant_before_its_past` | `trust_rows::NotInForce::InstantBeforeItsPast` | What is the Constitution's token for this refusal: [INSTANT_BEFORE_PAST]: the licence states an instant earlier than a row it cites? |
| `licensure_link_withdrawn` | `trust_rows::NotInForce::LinkWithdrawn` | What is the Constitution's token for this refusal: [LINK_WITHDRAWN]: a withdrawal the reader holds, concurrent with the licence, holds it out of force? |
| `lineage_not_accepted` | `onion::Why::LineageNotAccepted` | What is the Constitution's token for this refusal: The owner's accepted lineage is not the one the node is bound under? |
| `location_cell_malformed` | `signers::ShapeRefusal::LocationCellMalformed` | What is the Constitution's token for this refusal: A cell_id that is not 15 lower-case hexadecimal characters, or is no H3 cell? |
| `location_not_subjects_own` | `signers::ShapeRefusal::LocationNotSubjectsOwn` | What is the Constitution's token for this refusal: The attester, the author and the subject of a location_proof are not one name? |
| `location_resolution_above_bound` | `signers::ShapeRefusal::LocationResolutionAboveBound` | What is the Constitution's token for this refusal: A cell_resolution above 7 (CC 2.6.6.1): the text's hard_case:location_proof_resolution_violation? |
| `location_resolution_absent` | `signers::ShapeRefusal::LocationResolutionAbsent` | What is the Constitution's token for this refusal: A location_proof with no cell_resolution? |
| `location_resolution_mismatch` | `signers::ShapeRefusal::LocationResolutionMismatch` | What is the Constitution's token for this refusal: A cell_resolution that is not the resolution decoded from the cell_id (CC 3.3.3)? |
| `mailbox_node_not_placed` | `mailbox::Refusal::NotPlaced` | What is the Constitution's token for this refusal: A room, and its replication consent does not name the node? |
| `membership_proposal_expiry_invalid` | `seat::Refusal::ProposalExpiryInvalid#token` | What is the Constitution's token for this refusal: the proposal states no valid end ([proposal_expiry_valid]: no expires_at, no asserted_at, an end not after it, or more than 30 days after it)? |
| `mls_commit_add_not_cited` | `mls::CommitRefusal::AddNotCited` | What is the Constitution's token for this refusal: An Add in a Commit's `message` carries a KeyPackage that is not byte for byte one of the `mls:key_package` rows the Commit cites (CC 5.1: "a Commit with any other Add does not stand")? |
| `mls_commit_external` | `mls::CommitRefusal::External` | What is the Constitution's token for this refusal: A Commit message is an external Commit (CC 5.1: "No family carries a GroupInfo, so no member rejoins by an external commit")? |
| `mls_commit_group_not_the_rows` | `mls::CommitRefusal::GroupNotTheRows` | What is the Constitution's token for this refusal: The group id inside a Commit's `message` is not the id derived from the row's room, `mls.gen` and `call`? |
| `mls_commit_suite_not_the_rows` | `mls::CommitRefusal::SuiteNotTheRows` | What is the Constitution's token for this refusal: The suite of a Commit's `message` is not the row's `mls.suite`? |
| `mls_commit_tree_not_the_rows` | `mls::CommitRefusal::TreeNotTheRows` | What is the Constitution's token for this report: The tree inside a Commit's `message` is not the tree the row states (no refusal at a door: the member does not apply the Commit)? |
| `names_binding` | `standing::Nobody::NamesBinding` | What is the Constitution's token for this refusal: It names a binding row itself? |
| `needs_consent` | `blob::Pending::NeedsConsent` | What is the Constitution's token for this refusal: Every row that serves names the blob as its own content that goes only under a consent naming the peer ([DigestKind::Consent]): ask the consent, and ask again when it is given? |
| `no_acceptance` | `standing::Nobody::NoAcceptance`, `window::LoneReason::NoAcceptance` | What is the Constitution's token for this refusal: It names the bundle alone? |
| `no_adult_on_record` | `age::Refusal::NoAdultOnRecord` | What is the Constitution's token for this refusal: The asking node's person has no adult entry on record, so it signs no acceptance of a public room's seat (answer 12)? |
| `no_consent` | `copy::Reason::NoConsent` | What is the Constitution's token for this refusal: The row has no consent grant to this peer (Q15)? |
| `no_hop_key` | `onion::Why::NoHopKey` | What is the Constitution's token for this refusal: No hop key is carried? |
| `no_longer_admitted` | `blob::FetchFailure::NoLongerAdmitted` | What is the Constitution's token for this refusal: The bytes arrived whole and the row no longer admits them: asked again at arrival ([arrived_for]), the kernel's receive answer is not Go (the row is withdrawn, taken down, lapsed, or no longer for thi ? |
| `no_owner` | `seat::OwnerSplit::NoOwner` | What is the Constitution's token for this refusal: The first row (in the order given; its graph index) whose own causal past reads no owner? |
| `no_protocol` | `seat::KeepsWhy::NoProtocol` | What is the Constitution's token for this refusal: the room's record states no protocol this count reads? |
| `no_room` | `audience::Refusal::NoRoom`, `seat::KeepsWhy::NoRoom` | What is the Constitution's token for this refusal: A targeted row names no room? |
| `no_root_read` | `root::Why::NoRootRead`, `seat::RootReadingWhy::NoRootRead` | What is the Constitution's token for this refusal: no_root_read? |
| `no_route` | `onion::Why::NoRoute` | What is the Constitution's token for this refusal: No route row is in force? |
| `no_rows` | `seat::OwnerSplit::NoRows` | What is the Constitution's token for this refusal: No rows were given? |
| `no_takedown` | `erasure::Reason::NoTakedown` | What is the Constitution's token for this refusal: No takedown notice is in force? |
| `no_valid_hop_key` | `onion::NotNow::NoValidHopKey` | What is the Constitution's token for this refusal: No valid hop key? |
| `not_a_community` | `seat::KeepsWhy::NotACommunity` | What is the Constitution's token for this refusal: the room is not a community? |
| `not_a_guardian` | `age::Refusal::NotAGuardian` | What is the Constitution's token for this refusal: The signer is not a standing guardian of the ward? |
| `not_a_recovery` | `seat::RecoveryWhy::NotARecovery` | What is the Constitution's token for this refusal: the row is not a stalled room's recovery widening? |
| `not_admitted` | `erasure::Reason::NotAdmitted` | What is the Constitution's token for this refusal: No rule admits the withdrawal? |
| `not_an_acceptance` | `standing::Nobody::NotAnAcceptance` | What is the Constitution's token for this refusal: The row it names is neither an acceptance nor a binding? |
| `not_audience` | `copy::Reason::NotAudience`, `public_rooms::NotRead::NotAudience` | What is the Constitution's token for this refusal: The party is not in its audience (nor is it required for the node)? |
| `not_concluder` | `window::LoneReason::NotConcluder` | What is the Constitution's token for this refusal: a landing or held row that is not the proposer's, or whose held row is not its signer's own? |
| `not_covered` | `consent_state::NotGranted::NotCovered` | What is the Constitution's token for this refusal: No party blocks, some person fold is [Stance::Granted], but no basis row's scope covers want? |
| `not_granted` | `consent_state::NotGranted::None` | What is the Constitution's token for this refusal: No party blocks and no person fold is [Stance::Granted]: unspecified? |
| `not_held` | `trust_rows::Unhonoured::NotHeld#word` | What is the Constitution's token for this refusal: The licence row is not held? |
| `not_member_owned_always_on` | `mailbox::Refusal::NotMemberOwnedAlwaysOn` | What is the Constitution's token for this refusal: A room, and no member of it owns this always-on node? |
| `not_read` | `seat::KeepsWhy::NotRead` | What is the Constitution's token for this refusal: an affiliation and any other room are not read by this row? |
| `not_serve_seat` | `mailbox::Refusal::NotServeSeat` | What is the Constitution's token for this refusal: Federation scope, and the node is no serve seat? |
| `not_signed_by_named_key` | `seat::RecoveryWhy::NotSignedByNamedKey` | What is the Constitution's token for this refusal: the widening is not signed by the key the grant names? |
| `not_stalled` | `seat::RecoveryWhy::NotStalled` | What is the Constitution's token for this refusal: the room's founders number more than M: it is live? |
| `not_the_grantee` | `standing::Nobody::NotTheGrantee` | What is the Constitution's token for this refusal: An act standing directly on an acceptance (a root edge) signed by a key that is not the grant's grantee ([Role::Grantee] under the grant's role): a deputy that names the acceptance itself? |
| `not_the_signer` | `signers::Refusal::NotTheSigner` | What is the Constitution's token for this refusal: No word of the cell admits the signer, and no delegation does? |
| `opted_out` | `onion::Why::OptedOut`, `onion::NotNow::OptedOut` | What is the Constitution's token for this refusal: The row carries the opt-out marker? |
| `over_ceiling` | `blob::FetchFailure::OverCeiling` | What is the Constitution's token for this refusal: A blob no row declares a size for went over the receiver's own ceiling on the octets it buffers (CC 5.3.2.11, CC 2.6.1.6)? |
| `owner_binding_outside_family` | `signers::ShapeRefusal::OwnerBindingOutsideFamily` | What is the Constitution's token for this refusal: owner_binding under a family that is not the ownership family? |
| `owner_in_minor_band` | `age::Refusal::OwnerInMinorBand` | What is the Constitution's token for this refusal: An owner a row on record places in a minor band counts for nothing (R15, issue #105)? |
| `ownership_purpose_not_owner_binding` | `signers::ShapeRefusal::OwnershipPurposeNotOwnerBinding` | What is the Constitution's token for this refusal: A delegates_to of the ownership family whose purpose is not owner_binding? |
| `ownership_row_type_not_allowed` | `signers::ShapeRefusal::OwnershipRowTypeNotAllowed` | What is the Constitution's token for this refusal: A row of the ownership family whose type its verbs do not allow? |
| `placement_not_allowed` | `audience::Refusal::PlacementNotAllowed` | What is the Constitution's token for this refusal: The family's cell does not take this placement? |
| `plane_not_reached` | `erasure::Reason::PlaneNotReached` | What is the Constitution's token for this refusal: A takedown reaches the bytes plane only? |
| `proposer_gone` | `window::LoneReason::ProposerGone` | What is the Constitution's token for this refusal: the proposer's seat ended by a counted removal or a resignation in the landing's past, or a counted removal of the proposer is beside the landing at the reader that holds it? |
| `purge_head_not_in_force` | `erasure::PurgeWhy::HeadNotInForce` | What is the Constitution's token for this refusal: the bundle its refs.head names is not one of the reader's bundles in force? |
| `purge_not_counted` | `erasure::Reason::PurgeNotCounted` | What is the Constitution's token for this refusal: The steward purge is not counted: the root's reason? |
| `rebind_bundle_not_in_line` | `root::Why::RebindBundleNotInLine` | What is the Constitution's token for this refusal: rebind_bundle_not_in_line? |
| `rebind_bundle_void` | `root::Why::RebindBundleVoid` | What is the Constitution's token for this refusal: rebind_bundle_void? |
| `rebind_count_short` | `root::Why::RebindCountShort` | What is the Constitution's token for this refusal: rebind_count_short? |
| `refused_shaped_frame_limit` | `copy::Reason::Refused` | What is the Constitution's token for this refusal: The link's plane refuses it ([planes::plane])? |
| `refused_too_large` | `copy::Reason::Refused` | What is the Constitution's token for this refusal: The link's plane refuses it ([planes::plane])? |
| `revoked` | `consent_state::NotGranted::Revoked` | What is the Constitution's token for this refusal: Some party's fold is [Stance::Revoked] (an unresolved party's included)? |
| `rivals` | `seat::Rivals::as_str` | What is the Constitution's token for this refusal: The token? |
| `room_chose_more_than_two` | `mailbox::Wait::RoomChoseMoreThanTwo` | What is the Constitution's token for this refusal: The room's consent names more than two always-on nodes (or a grant not yet held may): the text's "two ? |
| `room_consent_not_held` | `mailbox::Wait::RoomConsentNotHeld` | What is the Constitution's token for this refusal: A row the room's replication consent needs is not yet held? |
| `route_none` | `erasure::Reason::RouteNone` | What is the Constitution's token for this refusal: The family's route is none? |
| `route_undecided` | `erasure::Reason::RouteUndecided` | What is the Constitution's token for this refusal: The family's route is undecided? |
| `scope_unknown` | `audience::Refusal::ScopeUnknown` | What is the Constitution's token for this refusal: The row states no cohort scope the table knows? |
| `score_no_grant_named` | `signers::ShapeRefusal::ScoreNoGrantNamed` | What is the Constitution's token for this refusal: A capacity score that names no grant in refs.also.cites (CC 3.4.5)? |
| `score_self` | `signers::ShapeRefusal::ScoreSelf` | What is the Constitution's token for this refusal: A capacity score whose signer is one of its subjects (CC 3.4.5)? |
| `shaped_frame_limit` | `blob::Refusal::Plane` | What is the Constitution's token for this refusal: The link's plane refuses it? |
| `signer_is_subject` | `signers::Refusal::SignerIsSubject` | What is the Constitution's token for this refusal: The family's cell has not_subject and the signer is the subject? |
| `stalled_recovery_needs_bundle` | `seat::RecoveryWhy::NeedsBundle` | What is the Constitution's token for this refusal: no trust root is read, so the widening is undecided (it concludes nothing)? |
| `standing_guardian_unstated` | `age::Refusal::StandingGuardianUnstated` | What is the Constitution's token for this refusal: A binding beside a standing guardian that lacks that guardian's statement? |
| `stranger_scoped_body` | `mailbox::Refusal::StrangerScopedBody` | What is the Constitution's token for this refusal: A scoped body offered by a stranger? |
| `study_blob_not_the_rows` | `study::Finding::BlobNotTheRows` | What is the Constitution's token for this refusal: study_blob_not_the_rows? |
| `study_record_fails` | `study::Finding::RecordFails` | What is the Constitution's token for this refusal: study_record_fails? |
| `study_record_not_json` | `study::Finding::RecordNotJson` | What is the Constitution's token for this refusal: study_record_not_json? |
| `study_record_schema` | `study::Finding::RecordSchema` | What is the Constitution's token for this refusal: study_record_schema? |
| `study_row_evidence` | `study::Door::Evidence` | What is the Constitution's token for this refusal: study_row_evidence? |
| `study_row_family` | `study::Door::Family` | What is the Constitution's token for this refusal: study_row_family? |
| `study_row_record` | `study::Door::Record` | What is the Constitution's token for this refusal: study_row_record? |
| `study_row_score` | `study::Door::Score` | What is the Constitution's token for this refusal: study_row_score? |
| `taken_down` | `copy::Reason::TakenDown` | What is the Constitution's token for this refusal: The takedown notices in force that name it: all of them, none picked? |
| `too_deep` | `standing::Nobody::TooDeep` | What is the Constitution's token for this refusal: Its chain of deputy edges is longer than the deputy depth allows, by more than one hop? |
| `too_large` | `blob::Refusal::Route`, `blob::Refusal::Plane`, `blob::FetchFailure::TooLarge` | What is the Constitution's token for this refusal: The deciding file row's route discards it, with [copy::Reason::as_str]'s word? |
| `two_owners` | `seat::OwnerSplit::Two`, `standing::Nobody::TwoOwners` | What is the Constitution's token for this refusal: The first two distinct owners met, in the order of the rows given: a count spanning an owner change? |
| `unannounced` | `onion::Why::Unannounced` | What is the Constitution's token for this refusal: The route row in force is not announced? |
| `unowned` | `onion::Why::Unowned` | What is the Constitution's token for this refusal: No one owner is bound to the node? |
| `unplaced` | `copy::Reason::Unplaced` | What is the Constitution's token for this refusal: The row has no placement: the family or scope is unknown or undecided; the word is [audience::Refusal::as_str] or undecided? |
| `wait_tree_blob` | `blob::Pending::TreeBlob` | What is the Constitution's token for this refusal: The bytes are an installer's own (or a chunk of them) and the size its tree blob's entry states is not known: the tree blob is not held and checked yet (CC 3.1.2.1)? |
| `ward_statement_missing` | `age::Refusal::WardStatementMissing` | What is the Constitution's token for this refusal: A first guardian's binding that carries no statement of the ward's own key that it is placed in a minor band? |
| `widening_in_contest` | `age::Refusal::WideningInContest` | What is the Constitution's token for this refusal: While a contest stands no widening counts? |
| `widening_needs_all` | `age::Refusal::WideningNeedsAll` | What is the Constitution's token for this refusal: A widening needs every standing guardian's co-signature? |
| `withdrawal_bundle_void` | `root::Why::WithdrawalBundleVoid` | What is the Constitution's token for this refusal: withdrawal_bundle_void? |
| `withdrawal_count_not_met` | `root::Why::WithdrawalCountNotMet` | What is the Constitution's token for this refusal: withdrawal_count_not_met? |
| `withdrawal_count_short` | `root::Why::WithdrawalCountShort` | What is the Constitution's token for this refusal: withdrawal_count_short? |
| `withdrawal_head_not_held` | `root::Why::WithdrawalHeadNotHeld` | What is the Constitution's token for this refusal: withdrawal_head_not_held? |
| `withdrawal_not_from_grant_bundle` | `root::Why::WithdrawalNotFromGrantBundle` | What is the Constitution's token for this refusal: withdrawal_not_from_grant_bundle? |
| `withdrawal_not_in_line` | `root::Why::WithdrawalNotInLine` | What is the Constitution's token for this refusal: withdrawal_not_in_line? |

## The yes-or-no functions, sorted

Of the 162 public functions that answer yes or no only, **31 are refusals** (the "no" says a row, an act or a request is refused, or concludes nothing) and **131 are predicates** (the "no" is an answer to a question: whether a key is in an audience, whether a row is in the past of another, whether a key is live; nothing is refused). A predicate needs no token. The sorting is a reading of each function's doc line and its name; `graph::in_past` and `key_end::revoked_at` are predicates, `seat::seat_rule` and `key_end::well_formed` are refusals.

### Refusals: which have a typed reason beside them

A `*_why` function returns the typed reason and the yes-or-no one calls it (one reading, two shapes). It was written only where the function already computes the reason and drops it, and the text's token is in its body, its doc or its Python twin. **Owed** means giving the reason needs a reason at each place the function says no (new logic), or a ruling on which token the text gives; it is not written. The section is the first the function's own doc cites.

| function | returns | reason | section of the text |
|---|---|---|---|
| `config::names_no_head` | `bool` | typed beside: `config::names_no_head_why` | 2.4.1.1 |
| `consent::well_formed` | `bool` | **owed** | 3.3.7, 2.7.5, 5.2 (the module's doc) |
| `consent::conclude_rule` | `bool` | **owed** | 3.3.7, 2.7.5, 5.2 (the module's doc) |
| `consent::may_withdraw` | `bool` | **owed** | 2.4.1.1 |
| `cut::counts` | `bool` | **owed** | 2.7.7 (the module's doc) |
| `derived::counts` | `bool` | **owed** | 2.7.5 (the module's doc) |
| `head::counts_at` | `bool` | **owed** | 2.7.3, 2.7.8, 2.7.10 (the module's doc) |
| `key_end::well_formed` | `bool` | **owed** | 2.6.2 |
| `key_end::conclude_rule` | `bool` | **owed** | 2.7.5 (the module's doc) |
| `key_end::conclude_rule_with_seat` | `bool` | **owed** | 2.7.5 (the module's doc) |
| `key_end::counts` | `bool` | **owed** | 2.7.5 (the module's doc) |
| `key_end::counts_by` | `bool` | **owed** | 2.7.5 (the module's doc) |
| `key_end::counts_for` | `bool` | **owed** | 2.4.1.1, 2.7.8 |
| `moderation::keep_counts` | `bool` | **owed** | 4.5.13 |
| `seat::proposal_expiry_valid` | `bool` | typed beside: `seat::proposal_expiry_why` | 3.1.3.2 |
| `seat::keeps_counts` | `bool` | typed beside: `seat::keeps_counts_why` | 3.1.3.2, 4.5.13 |
| `seat::act_in_force` | `bool` | **owed** | 2.7.5, 4.5.4 (the module's doc) |
| `seat::lone_act_in_force` | `bool` | **owed** | 4.5.13 |
| `seat::row_counts` | `bool` | **owed** | 4.5.13 |
| `seat::withdrawal_by_author` | `bool` | **owed** | 2.4.1.1, 2.6.1.7 |
| `seat::withdrawal_by_author_kept` | `bool` | **owed** | 2.7.5, 4.5.4 (the module's doc) |
| `seat::merge_concludes` | `bool` | **owed** | 2.7.5, 4.5.4 (the module's doc) |
| `seat::seat_rule` | `bool` | **owed** | 2.7.5, 4.5.4 (the module's doc) |
| `seat::removal_floor_met` | `bool` | **owed** | 4.5.13, 3.1.3.2 |
| `seat::vote::election_counts` | `bool` | **owed** | 4.5.13, 4.5.4 (the module's doc) |
| `suites::well_formed` | `bool` | typed beside: `suites::Suites::schema_why` | 2.6.1.11, 2.6.1.13 |
| `window::rule` | `Option<bool>` | **owed** | 3.3.6.4 |
| `window::rule_bound` | `Option<bool>` | **owed** | 2.7.5 (the module's doc) |
| `window::landing_stands` | `bool` | **owed** | 3.3.6.4 |
| `window::self_roster_stands` | `bool` | **owed** | 3.3.6.4, 3.1.3.2 |
| `window::family_lone_stands` | `bool` | **owed** | 3.3.4, 3.3.6.4, 4.5.13 |

### Predicates

No token is owed for these.

`accord_halt::pauses`, `audience::holds`, `audience::is_accord_row`, `audience::is_owner_binding`, `audience::receives`, `audience::contains`, `blob::is_kept`, `charter::is_version`, `consent::covers_class`, `consent::covers`, `consent::voice`, `consent::placed`, `consent::withdrawn`, `consent::in_term`, `consent::in_force`, `consent::bilateral`, `consent_state::scope_covers`, `copy::is_stranger`, `derived::means`, `epoch::rotation_due`, `graph::has`, `graph::is_empty`, `graph::is_empty`, `graph::waiting`, `graph::in_past`, `graph::id_in_past`, `graph::concurrent`, `head::carried`, `head::settled`, `head::closed_for_me`, `held::reads_id`, `held::reads_key`, `held::is_empty`, `held::is_foreign`, `held::update`, `held::is_empty`, `held::holds`, `held::waits`, `held::concluded_id`, `held_view::is_empty`, `held_view::holds`, `held_view::waits`, `key_end::live`, `key_end::ended`, `key_end::voided`, `key_end::revocation_stands`, `key_end::revoked_at`, `key_end::revoked_in`, `key_end::own_row`, `key_end::live_at`, `key_end::ended_at`, `key_end::record_in_force`, `key_end::revocation_in_force`, `key_grant::in_force_at`, `layers::concluded`, `layers::concluded_id`, `layers::past`, `lib::covers_at`, `location::contains`, `mls::key_package_served`, `mls::key_package_spent`, `moderation::consented`, `ops::sel`, `ops::sel_before`, `ops::in_range`, `planes::bulk_family`, `planes::file_family`, `planes::blob_family`, `planes::custody_family`, `planes::approval_family`, `planes::installer_family`, `planes::sized_family`, `quarantine::any`, `refused_peer::knows`, `refused_peer_gather::has`, `refused_peer_gather::named`, `refused_peer_gather::touched_by`, `refused_peer_gather::touched_by_part`, `root::bounded_settler`, `root::grant_row`, `root::sub_delegation`, `route::ever_bound`, `route::linked_bound`, `seat::is_identity_reference`, `seat::liftable_basis`, `seat::declared_count`, `seat::affiliation_removal`, `seat::same_person`, `seat::affiliation_path_at`, `seat::countersigned`, `seat::covers`, `seat::owner_binding`, `seat::stands`, `seat::dissolved`, `seat::kinds_of`, `seat::stands_at`, `seat::stands_within`, `seat::stands_at_instant`, `seat::answers`, `seat::approves`, `seat::is_election`, `seat::key_record_ended`, `seat::own_row`, `seat::seat_lane_ends_ok`, `seat::registered_self_unseat`, `seat::kinds_at`, `seat::kinds_at_in`, `seat::key_evicted`, `seat::key_evicted_at`, `seat::keys`, `seat::machine_seated_in`, `seat::stands`, `seat::final_by_ack`, `seat::met`, `seat::met_wide`, `seat::is_founder`, `seat::still_met`, `seat::group_count`, `seat::authority_gate_at`, `seat::unseats`, `seat::vote::room_locked_in`, `seat::vote::room_locked_in_full`, `trust::declares`, `trust::admits`, `trust::reaches`, `trust::reaches`, `window::is_parent_of`, `window::author_apart`, `withdraws::read_cell`, `withdraws::kept`, `withdraws::keeps_copy`
