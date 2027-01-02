#!/usr/bin/env python3
"""
kernel_fixtures.py: write the Python models' own cases, with every answer the models give, as JSON fixtures for
the Rust crate's differential tests (crates/ciris-kernel/tests/).

    python3 -I tools/kernel_fixtures.py           write crates/ciris-kernel/tests/fixtures/*.json
    python3 -I tools/kernel_fixtures.py --check   regenerate in memory and exit 1 if any committed fixture differs; where KERNEL_FIXTURES_KEEP names a
                                                  directory, each file that differs is written there (GitHub's run hands them back: .github/workflows/crate.yml)
    ... --jobs=4                                  make up to four files at once, each in a process of its own; the log says what each file took
    ... --only=seat.json,mls.json                 make only these

Each fixture holds rows as the models build them and the answers the models compute over them. The Rust tests
rebuild the same rows, run the crate, and compare answer by answer. Nothing here changes a model; it imports them.

Sources (all under models/):
    lib       kernel_lib.py: the reducers and the interval over every small input (generated here)
    reexpress kernel_lib/reexpress.py: the six re-expressed decisions over small input spaces (generated here)
    causal    causal_kernel/check.py: every set of up to six rows of its two pools (its section 1 worlds)
    cut       causal_kernel/check_cut.py: its section 1 worlds, at its own bounds
    seat      causal_kernel/attacks.py (every scenario its 35 tests conclude, with the seat, window and route rules)
              and causal_kernel/window.py (the adversary table): conclusions, the cut, live seats, the reader's
              line, holders, tips and window outcomes; with the cases of check_delegation.py and
              check_agent_removal.py and check_readmit.py
    purge     causal_kernel/purge.py: every replay check_purge.py runs, under both readings
    retain    causal_kernel/check_retain.py: what a store may drop beneath its own checkpoint (K29)
    founding  causal_kernel/check_key_person.py FOUNDING_CASES: a founding stands only where a person signs it (CC 3.1.3.2, CC 3.2);
              a node's key is seated in no room but an infrastructure community. tests/founding.rs replays it.
    founding_refusal causal_kernel/check_duty_seats.py FOUNDING_CASES and HELD_CASES: a community's founding record refused whole
              or standing (CC 4.5.4 "What the five lines give"), with the reason, and whether it stands naming no moderator.
              tests/founding_refusal.rs replays it through seat::founding_reading; the later versions (VERSION_CASES) and the
              seats of every case are in the seat fixture.
    key_end   causal_kernel/check_key_end.py: every generated world at every instant
    conferral_end causal_kernel/conferral_end.py: the case table of the end of a conferral (CC 2.4.1.1, CC 4.5.5),
              with every act's `counted`, `in_force` and deciding `rule`. tests/conferral_end.rs replays it
              through conferral::answers, and an adopter may run it against its own code.
    conferral_content causal_kernel/conferral_content.py: room content after a member's seat ends, where the end
              names the rows held good: its case table, and (conferral_content_worlds) histories built row by
              row as check_conferral_content.py builds them. tests/content.rs replays both through content::answers.
    acts      causal_kernel/check_acts.py: the act each counted row is and the policy rows each act may take (the
              act-to-policy table). tests/acts.rs replays it through seat::act_of and seat::policy_for.
    conferral_two causal_kernel/check_conferral_two.py: one row that needs two standings (an owner binding and a
              root grant), and a later bundle version: its case table, per act and owner, with why.
              tests/conferral_two.rs replays it through standing::answers; it is also for Verify's standing
              walk and an adopter's own code.
    consent   causal_kernel/check_consent.py: the consent peer set (CC 3.3.7): each case's rows and every ask (a
              grant in force, a principal's peer set, whether a node may send a peer a row of a class) with the
              model's answer. tests/consent.rs replays it through consent::in_force, peer_set and may_send.
    withdraws causal_kernel/check_withdraws.py: who may withdraw a row (CC 2.4.1.1, rules 0 to 4): its case table and a
              sample of its bounded sweep. tests/withdraws.rs replays it through withdraws::admits.
    claims_withdrawn causal_kernel/check_claims.py: a claim's withdrawal by another key (the subject of a config row), through
              withdraws::admits. tests/claims.rs replays it through derived::claims_withdrawn.
    config    causal_kernel/check_config.py: a config key is a slot (CC 2.7.7): one value, contested or none; rule 5 by the removal
              test. tests/config.rs replays it through config::config_value.
    location  causal_kernel/check_location.py: location proofs and geographic admission (CC 3.3.3, CC 3.2): H3 containment, a
              proof in force, a roster version's admission by its members' cited proofs, the rooms containing a cell.
              tests/location.rs replays it through location::h3, in_force, admits_member and rooms_containing.
    mls       causal_kernel/check_mls.py: the leaves of a room's MLS group (CC 5.1, CC 5.4.4): the leaves at a roster head, the live
              vouches of a device, the delta between two heads. tests/mls.rs replays it through mls::members_at,
              mls::leaf_vouch_live and mls::delta.
    mls_commit causal_kernel/check_commit.py: the MLS Commit readings (kernel 0.6.11), read from the Constitution's
              formal/mls_commit model: the heads of a group's Commits (one, a fork, none, a wait), whether a Commit stands, the
              delta a Commit makes, whether a KeyPackage is spent. tests/mls_commit.rs replays it through mls::commit_head,
              mls::branch_standing, mls::commit_delta and mls::key_package_spent_by.
    mls_m2    causal_kernel/check_commit.py Part 6 (kernel 0.6.19): a room's MLS group and suite change (rulings M4, M5', M6): whether a
              Commit stands on its `mls`, the heads, a KeyPackage spent, a Welcome counted; a row's `call` is the 64 hex digits of its
              32 bytes. tests/mls_commit.rs replays it through mls::branch_standing, commit_head, key_package_spent_by and
              welcome_counts.
    mls_m11   causal_kernel/check_commit.py Part 7 (kernel 0.6.21): a vouch's end (its withdrawal, a replacing vouch) binds only the
              Commits it is in the past of (M11''), a last-resort KeyPackage is not spent (M12). tests/mls_commit.rs replays it
              (`the_end_of_a_vouch`) through mls::branch_standing, commit_head and key_package_spent_by.
    mls_m13   causal_kernel/check_commit.py Part 8 (kernel 0.6.21): a joiner reads from its Welcome's Commit (M13): a Welcome counts with no
              ancestry held, the starts it makes, and the `_from` readings (`me` a set of device keys). tests/mls_commit.rs replays it
              (`the_joiner_reads_from_its_welcome`) through mls::welcome_counts, branch_standing_from, commit_head_from and
              commit_delta_from. Part 9 (kernel 0.12.2 and 0.12.3, "decided against", DECIDED_AGAINST.md) is in the same file: "starts" holds the cases whose
              answer is the set `welcome_starts` returns (132 cases: the second form, a founder, a joiner, one person with devices, a private room, an agent, a resignation); "growth" holds the same question over 10, 100 and 400 Commits and 20 members, whose Commit reads tests/mls_commit.rs counts; its standing and heads cases are in "standing" and "heads".
    mls_ended causal_kernel/check_mls_ended.py (kernel 0.17.0): a Commit of a leaf that has ended (MLS_ENDED_LEAF.md). tests/mls_commit.rs replays it
              (`a_commit_of_a_leaf_that_has_ended`) through mls::branch_standing(_from), commit_head(_from), welcome_starts and key_package_spent_by.
    mls_door  causal_kernel/check_mls_door.py: the Welcome and Commit door (MLS_DOOR.md): the door of a leaf, of a Commit message, a device's duty and a
              committer's duty. tests/mls_door.rs replays it through mls::vouch_door, commit_door, device_duty and committer_duty.
    consent_state causal_kernel/check_consent_state.py: a party's stance toward a target, the per-party boundary fold (CC 3.3.1): granted,
              revoked, none, ended, and the rows each rests on. tests/consent_state.rs replays it through consent_state::stance_fold and stance_fold_with_basis; "joint" and "scopes": the joint reading (C1.1) and the scope rule (C1.3), consent_state::joint and scope_covers; "read": the consent read, a row's party is the person its signer speaks for at that row (C1.8), consent_state::consent_read.
    agent_consent causal_kernel/check_agent_consent.py: does an agent act in a room under its owner's trace consent (CC 4.5.4, CC 3.3.1): a row
              (acts_under: a grant that stands, revoked and answered, placed elsewhere or not stated, the exemptions by their exact families,
              the verbs by their targets, an unstated fact or a row not held waits) and a key at a roster head (may_act). tests/agent_consent.rs
              replays it through agent_consent::{acts_under, may_act} in the row orders the fixture lists.
    refused_peer_gather causal_kernel/check_refused_peer_gather.py: the gather for a refused peer (CC 3.4): every round of `prepare`, of each part of the
              known set and of the arriving row (the questions, the ids that answered, the unreadable ids, the past answers) and the final answer, for the cases of
              check_refused_peer.py and random worlds. tests/refused_peer_gather.rs replays it through refused_peer_gather::{prepare, known, step}. `refused_peer.json`
              carries each case's `trusted` (the host's trust set, line 5), which the model's own fixture does not write.
    signers   causal_kernel/check_signers.py: who may sign a row of a family (CC 3.1, the signer_rule column). tests/signers.rs
              replays it through signers::may_sign and signers::reads.
    revision  causal_kernel/check_revision.py: the head of a file's revision chain (prev), a fork contested, who may extend it
              (a person). tests/revision.rs replays it through content::revision_head.
    copy      causal_kernel/check_copy.py: what a node does with a row for a party (hold, offer, serve, park, discard), what the
              answer read, and the standing between two node keys (kernel 0.6): its case table and a sample of its
              sweep. tests/copy.rs replays it through copy::route and copy::between.
    manifest  causal_kernel/check_manifest.py: does a manifest row stand (kernel 0.9.0; CC 3.1.2.1): every named case (and CC's ten
              answers), the row asked about not held, a deterministic sample of the sweep worlds and every world of builds
              that compose, each with the whole answer. tests/manifest.rs replays it through manifest::stands.
    manifest_ends causal_kernel/check_manifest_ends.py (kernel 0.9.0): lines 8 and 16 of a manifest row read flat, over every small world of a
              row, its grant's end, its receipts and a re-binding. tests/manifest_ends.rs replays it through manifest::ends.
    manifest_rows causal_kernel/check_manifest_rows.py (kernel 0.9.0): does a manifest row stand, end to end from rows (bundles, grants,
              acceptances, bindings, declines, receipts, withdrawals), every fact from the model function that is its source.
              tests/manifest_rows.rs replays it through manifest::Held and stands_held.
    root_descent trust_root/check_root_descent.py (kernel 0.9.0): descent from a bundle (P3:85) and a counted withdrawal of a grant (CC 4.2.1 (3)),
              each case in every order its bundles arrive in. tests/root_descent.rs replays it through Root::descends and
              Root::withdrawal_counts.
    quarantine causal_kernel/check_quarantine.py (kernel 0.11.0, CC 3.1.9.2): what a standing quarantine withholds: a withhold of a subject in a group, the
              subject's issuer (a person's devices, not a node it owns), the record, roster rows and markers that are never withheld, a
              release, the marker's own end, a blob named by withheld and free rows, a placement that waits. tests/quarantine.rs replays it
              through quarantine::Reader and blob::may_offer_unwithheld.
    refused_peer causal_kernel/check_refused_peer.py (kernel 0.10.0, CC 3.4): does a node take a row from a peer it refuses: the refusals in force, a row from
              the peer (a device, a node it owns, a room key the host binds), the lines still taken, the two requests, bytes, a room key
              returned, a yes to be shown an address; each case with the orders to replay it in. tests/refused_peer.rs replays it through
              refused_peer::Reader.
    refused_peer_gather causal_kernel/check_refused_peer_gather.py (kernel 0.12.0): the gather of refused_peer: for each case of refused_peer and a few random worlds
              (some with a row held and not readable): the store's rows, the host's facts, and every round of prepare, of each part of the known
              set (Person, Contacts, Room, Trusted) and of the arriving row: the questions in order, the ids that answered each, the unreadable
              ids, the in_past answers, and the final answer. Persist's store and the crate replay it.
    public_rooms causal_kernel/check_public_rooms.py (CIRISConstitution#338, the eight answers): a public room: who reads its content and by asking whom,
              a record's declaration, the joiner rule, the live listings, an item and a reply, a viewer's link, a holding claim, the seat, the
              publisher, a leaving; each case as the model answers it (the function, its arguments, the answer). tests/public_rooms.rs replays it
              through public_rooms.
    onion     causal_kernel/check_onion.py (RELAYS.md): the relays of the Anonymous Tier: a hop key valid or its reused half, a node placed as a relay and what a seat is
              reported for, a node that relays now, the deal of a period (each case in every order of its rows), the walk's candidates, the guards, a cover packet's
              exit, the tier available, a transit identity's route, a node listed for referral, what the exit hands the store; each case as the model answers it (the
              function, its arguments, the answer). tests/onion.rs replays it through relay.
    file_bytes causal_kernel/check_file_bytes.py (CC 3.1.3.3, CC 3.1.3.4, CC 6.1.5.3; FILE_BYTES.md): whether a file row carries its bytes rightly, the node's own
              drop of a blob, the receipt this node signs for a held file row, and the held file rows it still owes a pull for; each case's rows,
              the facts of the host and the answer. tests/file_bytes.rs replays it through blob.
    key_plane causal_kernel/check_key_plane.py (KEY_PLANE.md): what a node hands and takes on the key plane: the identities a node requires, whether a key-plane row moves
              unasked, the signers that join, the first frame, the lists a store lacks, the rows that want a disclosure set; each case as the model answers
              it (the function, its arguments, the answer). tests/key_plane.rs replays it through key_plane.
    public_door causal_kernel/check_public_door.py (CIRISConstitution#338, answers 4 and 5; CC 4.4.3.6): where the seat rule asks public_rooms: the joiner rule
              at the admission door (the acceptance of a key on a node with a federation-scope owner-binding, the host's facts of the key), a
              founding record that states private seating and a public reading, a later version that states another subkind; each case's rows, the
              host's facts, the conclusion of each row, the keys of the room, the door's answers, the reading of the record. tests/public_door.rs
              replays it through seat_rule, widening_enabled and founding_reading.
    one_chat causal_kernel/check_one_chat.py (kernel 0.11.0, proofs/TwoRoom.lean): which of two persons' rooms of two is the chat: the full room founded last, then
              the greatest id; the rooms shown, the halves, the rooms still open and what each lacks (a voice, a date, two founding rows,
              a founding row not concluded). tests/one_chat.rs replays it through one_chat::chat.
    contact_end causal_kernel/check_contact_end.py (kernel 0.10.0, CC 2.6.8, CC 2.4.1.1): has a contact ended: a live owner-binding by A
              addressed to C, its withdrawal, the owner's key:revocation, an end that reaches the bindings in its past, and a binding
              voided by its statement key's own end. tests/contact_end.rs replays it through contact_end::contact.
    key_grant causal_kernel/check_key_grant.py (kernel 0.9.0, CC 3.3.2): does a key grant conclude: the legs, the signer's own end, a forward, the
              seat lane's out-of-force read. tests/key_grant.rs replays it through key_grant::concludes and key_grant::in_force_at.
    key_grant_heads causal_kernel/check_key_grant.py (several heads; kernel 0.13.0, CC 2.7.8, CC 3.3.2): a key grant that names several roster heads is read at
              their fold. tests/key_grant_heads.rs replays it in several arrival orders through key_grant::concludes and in_force_at.
    regime    causal_kernel/check_regime.py (kernel 0.13.0, CC 2.7.8): tips compared by the protocol, the entrenched flag, the record's policy and
              membership, a member the host does not read, two tips under one version. tests/regime.rs replays it through members_at_row.
    half_binding causal_kernel/check_half_binding.py (kernel 0.9.0, CC 3.2): a node with no binding in force has no standing of its own in a room, an
              audience or a count. tests/half_binding.rs replays it through the owner reads, copy::route and blob::may_receive.
    study     causal_kernel/check_study.py (kernel 0.9.0, CC 3.1.12): the study record read: a signer's group by (iss, dimension, record),
              its heads, its end, the door of a row from facts. tests/study.rs replays it through study::read and study::door.
    blob      causal_kernel/check_blob.py: no byte of a blob moves without a receipt at its source (CC 3.1.3.3, CC 5.3.2; kernel
              0.6.6): the offer's and the receive's gates over file rows and custody:ack:v1 rows, and the receipt's
              own held reading; and (0.9.0, CC 3.1.3.3) custody, audience containment, a blob kept by another row, and the offer's custody gate.
              tests/blob.rs replays it through blob::may_offer, may_offer_under, may_receive, held_here, custody_for and kept_by_other_row.
    revoke_all causal_kernel/check_revoke_all.py: a key's revocation with no revoked_after is revoke-all, several revocations
              bound at the least (kernel 0.6.10). tests/revoke_all.rs replays it through key_end.
    kept      causal_kernel/check_kept.py: the family model's kept cell (subject_may_withdraw) and the signer's kept copy (kernel
              0.6.10). tests/kept.rs replays it through withdraws::kept, read_cell and keeps_copy.
    moderation causal_kernel/check_moderation.py: moderation readings (CC 4.5.13, CC 4.5.5): a report's state at an instant, what
              a viewer is shown (view consent), the members' lift (standing, objections missing). tests/moderation.rs replays
              it through moderation::{report_state, held_for, lift_standing, objections_missing} (kernel 0.6.11).
    erasure   causal_kernel/check_erasure.py: may a row be erased: the family model's erasure route, a withdrawal, a takedown
              (bytes only), a steward purge, the legal-hold freeze (kernel 0.6.10). tests/erasure.rs replays it through
              erasure::may_erase; a steward purge's count is root.json's `purge`, replayed by tests/root.rs.
    offered_again causal_kernel/check_offered_again.py: a dropped row offered again: drop, keep without its bytes, or keep
              (CC 3.1.3.4, CC 2.7.10, CC 4.5.3; OFFERED_AGAIN.md): its case table and every order of up to four records.
              tests/erasure.rs replays it through erasure::offered_again.
    row_shape causal_kernel/check_row_shape.py: one row's shape by family (CC 2.6.6.1, CC 3.3.3, CC 3.4.5, CC 2.4.1.2;
              ROW_SHAPE.md): a location proof, a capacity score, the ownership family and a root's grant. tests/signers.rs
              replays it through signers::{location_door, score_door, ownership_door}.
    agent_keys causal_kernel/check_agent_keys_seat.py and check_agent_keys_rooms.py: an agent's added keys (AGENT_KEYS.md): whose a row of an added key is, which keys
               count as the agent at a row, and an added key in a duty seat, an acceptance, a removal, a count and a deputy's act. tests/agent_keys.rs replays it
               through seat::agent_counts, seat::agent_keys_at_row and the seat readings.
    session   causal_kernel/check_session.py: which occurrence holds a session (CC 3.1.3.1; SESSION_HOLDER.md): its case
              table, each read in both orders of the claims. tests/session.rs replays it through session::holder.
    owed      causal_kernel/check_owed.py: which epochs a live key is owed and what a person owes (EDGE_PATH.md B53, E52; OWED.md):
              its case tables, each read in both orders. tests/owed.rs replays it through epoch::grants_owed and owed::owed.
    reader_keys causal_kernel/check_reader_keys.py: which keys are a person's, read for a reader (CC 3.3.6.4; READER_KEYS.md): its cases. tests/key_person.rs replays it through seat::person_keys_for.
    route_place causal_kernel/route_place.py: which route is in force placement by placement, what a reader dials and what it may try (CC 3.3.6.2): its case table and every world of up to
              three rows in every held set. tests/route.rs replays it through route::in_force_at, route::candidates and route::may_try.
    route_row causal_kernel/route_row.py: the route row in force for a node key (CC 3.3.6.2, CC 5.3.4): its case
              table, and (route_row_worlds) every history of up to three rows check_route_row.py builds.
              tests/route.rs replays both through route::in_force.
    amendment causal_kernel/amendment.py: an agent's identity amendments and the profile chain they derive (CC 3.1.5,
              CC 2.7.11, CC 4.3): its case table, and (amendment_worlds) every history of up to two amendments
              check_amendment.py builds over its pool of responses. tests/amendment.rs replays both through
              amendment::profile.
    policy_spec causal_kernel/window.py spec_from_policy: every row of the governance policy table, read under each
              `active`, and every plant of check_policy_spec.py (one cell changed), with the window table each gives
              or the cells it refuses on. tests/policy_spec.rs replays it through window::spec_from_policy.
    charter   causal_kernel/check_charter.py: an affiliation's charter (the licence classes its record in force
              declares) and whether a reader honours a licence. tests/charter.rs replays it through
              charter::declared and charter::read_licence.
    trust_rows causal_kernel/check_trust_rows.py: the reader's walk from acceptance edge rows and the issuer's
              standing, under the pending rulings and a stand-in. tests/trust_rows.rs replays it through
              trust_rows::read_licence and trust_rows::refusal.
    root      trust_root/check_root.py: the trust root's lineage (the count, S'' and T, the fold, the bundles in
              force per reader, grants) and stalled recoveries judged against it. tests/root.rs replays both.
    age       causal_kernel/check_age.py: the age band and what reads it, each case as a scene (the entries and their withdrawals, the bindings and what
              each carries, the court attestations, the co-signatures) with the questions asked and the model's answers. tests/age.rs replays it through age.
    root_suites trust_root/check_root_suites.py: the suites in force per reader, the two bundle refusals and the
              door (CC 2.6.1.13). tests/root_suites.rs replays it.
"""
import base64
import hashlib
import itertools
import json
import os
import random
import sys
import tempfile
import time
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CK_DIR = os.path.join(ROOT, "models", "causal_kernel")
LIB_DIR = os.path.join(ROOT, "models", "kernel_lib")
OUT = os.path.join(ROOT, "crates", "ciris-kernel", "tests", "fixtures")
sys.path.insert(0, CK_DIR)
sys.path.insert(0, LIB_DIR)
sys.dont_write_bytecode = True
os.environ.setdefault("GATES_TMP", os.environ.get("TMPDIR", "/tmp"))

import kernel_lib as KL  # noqa: E402
import reexpress as RX   # noqa: E402
import causal_kernel as CK  # noqa: E402


# ---- encoding ----------------------------------------------------------------------------------------------
def enc(v):
    if v is None or isinstance(v, (bool, str)):
        return v
    if isinstance(v, int):
        return v
    if isinstance(v, float):
        raise ValueError("a float in a fixture: %r" % v)
    if isinstance(v, (tuple, list)):
        return [enc(x) for x in v]
    if isinstance(v, (set, frozenset)):
        return sorted((enc(x) for x in v), key=lambda x: json.dumps(x, sort_keys=True))
    if isinstance(v, dict):
        return {str(k) if not isinstance(k, tuple) else "|".join(map(str, k)): enc(x) for k, x in v.items()}
    raise TypeError(type(v))


NOTES = ("beside", "keep_head", "lockread")     # a case's notes to its own builder, no members of a row


def row_enc(r):
    return {k: enc(v) for k, v in r.items() if k not in NOTES}


# The lock and the early close a fixture group is MADE under, from its check modules' own statements (`LAW_LOCK[0] = "not_read"` at the top of
# a check about the count on a roster; else the text's reading), never from what the process happened to hold after importing the checks
# (CC 4.5.13). The group is generated with them in force, and the fixture states both (`lock`, `early_close`), which a replay reads and a
# guard (tests/lock_stated.rs) holds. A group of several checks that differ is made under not_read where any says so (its count worlds).
GROUP_CHECKS = {
    "cut.json": ['check_cut'],
    "retain.json": ['check_retain'],
    "tables.json": ['check_rosters'],
    "versions.json": ['check_count_heads'],
    "key_end.json": ['check_key_end'],
    "key_person.json": ['check_key_person', 'check_named_rows'],
    "target_assent.json": ['check_target_assent'],
    "lone_silence.json": ['check_lone_silence'],
    "removal_audience.json": ['check_removal_audience'],
    "window_person.json": ['check_window_person'],
    "family_lone_admit.json": ['check_family_lone_admit'],
    "author_device.json": ['check_author_device'],
    "agent_deputy.json": ['check_agent_deputy'],
    "reader_keys.json": ['check_reader_keys'],
    "agent_keys.json": ['check_agent_keys_seat', 'check_agent_keys_rooms', 'check_agent_owner_row'],
    "agent_holder.json": ['check_agent_holder'],
    "links.json": ['check_links'],
    "worlds.json": ['check_worlds'],
    "node_claims.json": ['check_node_claims'],
    "acts_person.json": ['check_acts_by_person'],
    "duty_seat_device.json": ['check_duty_seat_device'],
    "takedown_reach.json": ['check_takedown_reach'],
    "key_kind.json": ['check_key_kind'],
    "one_list.json": ['check_one_list'],
    "founding.json": ['check_key_person'],
    "founding_refusal.json": ['check_duty_seats'],
    "signer_links.json": ['check_key_person'],
    "device_list.json": ['check_device_list', 'check_key_person'],
    "next_names.json": ['check_next_names'],
    "owner_lane.json": ['check_owner_lane'],
    "key_grant.json": ['check_key_grant'],
    "key_grant_heads.json": ['check_key_grant'],
    "regime.json": ['check_regime'],
    "quarantine.json": ['check_quarantine'],
    "one_chat.json": ['check_one_chat'],
    "refused_peer.json": ['check_refused_peer'],
    "contact_end.json": ['check_contact_end'],
    "refused_peer_gather.json": ['check_refused_peer_gather'],
    "half_binding.json": ['check_half_binding'],
    "mls.json": ['check_mls'],
    "mls_commit.json": ['check_commit'],
    "mls_m2.json": ['check_commit'],
    "mls_m11.json": ['check_commit'],
    "mls_m13.json": ['check_commit'],
    "mls_ended.json": ['check_mls_ended'],
    "mls_door.json": ['check_mls_door'],
    "location.json": ['check_location'],
    "moderation.json": ['check_moderation', 'check_reports'],
    "accord_halt.json": ['check_accord_halt'],
    "mesh_config.json": ['check_mesh_config'],
    "public_rooms.json": ['check_public_rooms'],
    "onion.json": ['check_onion'],
    "link.json": ['check_link'],
    "file_bytes.json": ['check_file_bytes'],
    "key_plane.json": ['check_key_plane'],
    "mailbox.json": ['check_mailbox'],
    "public_door.json": ['check_public_door'],
    "key_end_counts.json": ['check_key_view'],
    "acts.json": ['check_acts'],
    "policy_spec.json": ['check_policy_spec'],
    "window_bound.json": ['check_acts', 'check_policy_spec'],
    "resignation.json": ['check_resignation'],
    "audience.json": ['check_audience'],
    "root_placement.json": ['check_root_placement'],
    "conferral_content_worlds.json": ['check_conferral_content'],
    "conferral_two.json": ['check_conferral_two'],
    "admission.json": ['check_admission'],
    "consent.json": ['check_consent'],
    "withdraws.json": ['check_withdraws'],
    "claims_withdrawn.json": ['check_claims'],
    "revision.json": ['check_revision'],
    "config.json": ['check_config'],
    "consent_state.json": ['check_consent_state'],
    "agent_consent.json": ['check_agent_consent'],
    "signers.json": ['check_signers'],
    "copy.json": ['check_copy'],
    "planes.json": ['check_planes'],
    "manifest.json": ['check_manifest'],
    "manifest_ends.json": ['check_manifest_ends'],
    "manifest_rows.json": ['check_manifest_rows'],
    "root_descent.json": ['check_root_descent'],
    "blind.json": ['check_blind'],
    "blob.json": ['check_blob'],
    "study.json": ['check_study'],
    "revoke_all.json": ['check_revoke_all'],
    "kept.json": ['check_kept'],
    "erasure.json": ['check_erasure'],
    "offered_again.json": ['check_offered_again'],
    "row_shape.json": ['check_row_shape'],
    "session.json": ['check_session'],
    "owed.json": ['check_owed'],
    "token_reasons.json": ['check_token_reasons'],
    "route_row.json": ['check_route_row'],
    "route_place.json": ['check_route_place'],
    "route_row_worlds.json": ['check_route_row'],
    "amendment_worlds.json": ['check_amendment'],
    "charter.json": ['check_charter'],
    "trust_rows.json": ['check_trust_rows'],
    "root.json": ['check_root'],
    "root_reader.json": ['check_root'],
    "root_suites.json": ['check_root_suites'],
    "roster_merge.json": ['check_roster_merge'],
    "roster_change.json": ['check_roster_change'],
    "self_line.json": ['check_self_line'],
    "election_now.json": ['check_election_now'],
    "epoch.json": ['check_epoch'],
    "room_keys.json": ['check_room_keys'],
}
ONLY = {n for a in sys.argv if a.startswith("--only=") for n in a.split("=", 1)[1].split(",")}


def stated_lock(module):
    import glob
    paths = glob.glob(os.path.join(ROOT, "models", "*", module + ".py"))
    assert len(paths) == 1, "the check module %s is not found once under models/" % module
    return "not_read" if 'LAW_LOCK[0] = "not_read"' in open(paths[0], encoding="utf-8").read() else "text"


def group_lock(name):
    return "not_read" if any(stated_lock(m) == "not_read" for m in GROUP_CHECKS.get(name, ())) else "text"


def group_adult(name):
    """`law.duty_adult` a group is made under (CC 4.5.4, "The holder's own statement"): `asked` where its check modules state `LAW_ADULT[0] = "asked"` (check_duty_adult.py), else `not_read`
    (this release does not read the rule: the kernel is pinned to rc25)."""
    import glob
    def stated(m):
        paths = glob.glob(os.path.join(ROOT, "models", "*", m + ".py"))
        assert len(paths) == 1, "the check module %s is not found once under models/" % m
        return 'LAW_ADULT[0] = "asked"' in open(paths[0], encoding="utf-8").read()
    mods = GROUP_CHECKS.get(name, ())
    return "asked" if mods and any(stated(m) for m in mods) else "not_read"


JOBS = max([int(a.split("=", 1)[1]) for a in sys.argv if a.startswith("--jobs=")] or [1])
RUNNING, TOOK, FAILED = {}, {}, []          # the files being made apart, by process; what each took; the ones whose maker failed


class Apart(str):
    """Where a file made in a process of its own (`--jobs=n`) leaves its text."""


def reap():
    """Wait for one of the processes that make a file."""
    pid, status = os.wait()
    name, path, since = RUNNING.pop(pid)
    TOOK[name] = os.path.getmtime(path) - since
    if status:
        FAILED.append(name)


def apart(name, make):
    """The file `name` made in a process forked here, where main() comes to it: it starts from what the one-process run holds at this point (the modules imported
    so far, in that order), less what the makers before it left behind."""
    while len(RUNNING) >= JOBS:
        reap()
    fd, path = tempfile.mkstemp(prefix="fixture.")
    sys.stdout.flush()
    sys.stderr.flush()
    pid = os.fork()
    if pid:
        os.close(fd)
        RUNNING[pid] = (name, path, time.time())
        return Apart(path)
    failed = 1
    try:
        with open(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(text_of(made(name, make)))
        failed = 0
    except BaseException:      # the child never returns into main(): whatever stops it is printed, and the parent reads the status
        traceback.print_exc()
    finally:
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(failed)


def under(name, make):
    """The fixture group `name`, made under the lock its checks state; `--only=a.json,b.json` makes only those (the others are None)."""
    if ONLY and name not in ONLY:
        return None
    if JOBS > 1:
        return apart(name, make)
    since = time.time()
    obj = made(name, make)
    TOOK[name] = time.time() - since
    return obj


def _unread_adult(o):
    """A scene file states `duty_adult` only where it is `asked`: a file that does not state it reads as not read (the default of this release)."""
    if isinstance(o, dict):
        return {k: _unread_adult(v) for k, v in o.items() if not (k == "duty_adult" and v == "not_read")}
    if isinstance(o, list):
        return [_unread_adult(v) for v in o]
    return o


def made(name, make):
    import seat as _ST
    lock = group_lock(name)
    _ST.LAW_LOCK.append(lock)
    _ST.LAW_EARLY.append("on")
    adult = group_adult(name)
    _ST.LAW_ADULT.append(adult)
    try:
        obj = make()
    finally:
        _ST.LAW_ADULT.pop()
        _ST.LAW_EARLY.pop()
        _ST.LAW_LOCK.pop()
    if isinstance(obj, dict) and not name.startswith(".."):
        obj = dict(obj, lock=lock, early_close="on", duty_adult=adult)
    return obj


def text_of(obj):
    return json.dumps(_unread_adult(obj), sort_keys=True, separators=(",", ":")) + "\n"


def dump(name, obj, out):
    if obj is None or (ONLY and name not in ONLY):
        return
    out[name] = obj if isinstance(obj, Apart) else text_of(obj)


def gathered(out):
    """`out` with the text of every file, once the ones made apart are done; says what the longest ones took."""
    while RUNNING:
        reap()
    for name, text in out.items():
        if isinstance(text, Apart):
            with open(text, encoding="utf-8") as f:
                out[name] = f.read()
            os.remove(text)
    for name in sorted(TOOK, key=TOOK.get, reverse=True)[:12]:
        print("%7.1f s  %s" % (TOOK[name], name))
    return out


# ---- lib: the reducers ---------------------------------------------------------------------------------------
def lib_cases():
    cases = []
    vals = (0, 1, 2)
    pool = [{"id": i, "v": v, "p": p, "t": 0} for i in ("x", "y", "z") for v in vals for p in ("a", "b")]
    for n in range(0, 4):
        for rows in itertools.combinations(pool, n):
            rows = list(rows)
            c = {"rows": [row_enc(r) for r in rows]}
            for how in ("least", "greatest"):
                try:
                    got = KL.group(rows, None, how, "v")
                    c[how] = None if got is None else row_enc(got)
                except KL.Tie:
                    c[how] = "Tie"
            for how in ("min", "max", "one", "count"):
                c[how] = KL.group(rows, None, how, "v")
            c["sum"] = KL.group(rows, None, "sum", "v", per="p")
            c["by_id_count"] = enc(KL.group(rows, "id", "count", "v"))
            cases.append(c)
    rng = (None, 0, 1, 2)
    intervals = [[x, lo, hi, KL.in_range(x, lo, hi)] for x in rng for lo in rng for hi in rng]
    return {"reduce": cases, "in_range": intervals}


# ---- reexpress: the six decisions over small input spaces -----------------------------------------------------
def reexpress_cases():
    out = {"takedown": [], "deletion": [], "owner_of": [], "guardianship": [], "ranked": [], "set_item": []}
    kinds = ("hold", "hold_lifted", "notice", "reversal", "lift")
    basis = {"imm": "immediate", "win": "windowed"}
    for n in range(0, 4):
        for combo in itertools.product(kinds, repeat=n):
            for ts in itertools.product((0, 3, 6), repeat=n):
                H = []
                for i, (k, t) in enumerate(zip(combo, ts)):
                    r = {"k": k, "t": t, "id": "r%d" % i}
                    if k == "notice":
                        r["basis"] = "imm" if i % 2 == 0 else "win"
                    H.append(r)
                for now in (2, 9):
                    for hw in (False, True):
                        out["takedown"].append({"H": H, "now": now, "W": 4, "hold_wins": hw,
                                                "got": RX.takedown(H, now, basis, 4, hw)})
    table = {"starts": {"start"}, "excuses": {"excuse"}}
    for n in range(0, 4):
        for combo in itertools.product(("start", "excuse", "other"), repeat=n):
            for ts in itertools.product((0, 2, 5), repeat=n):
                H = [{"k": k, "t": t} for k, t in zip(combo, ts)]
                for now in (1, 4, 8):
                    out["deletion"].append({"H": H, "now": now, "W": 3, "got": RX.deletion(H, now, table, 3)})
    rows_pool = [("bind", "A", True), ("bind", "B", True), ("bind", "A", False), ("withdraw", "A", None), ("withdraw", "B", None)]
    for n in range(0, 4):
        for combo in itertools.combinations(rows_pool, n):
            H = [{"k": k, "x": x, "cos": c, "t": 0} for k, x, c in combo]
            out["owner_of"].append({"H": [{k: v for k, v in r.items() if v is not None} for r in H], "got": RX.owner_of(H)})
    gk = ("order_named", "order_minor", "order_displaced", "step_down", "bind_named", "refusal", "act_displaced", "act_named")
    for n in range(0, 4):
        for combo in itertools.combinations(gk, n):
            H = [{"k": k, "t": 0} for k in combo]
            for band in ("under_13", None, "13_15", "16_17"):
                g = RX.guardianship(H, band)
                out["guardianship"].append({"H": H, "band": band, "got": enc(g)})
    opts = ["a", "b", "c"]
    rankings = [("a",), ("b",), ("c",), ("a", "b"), ("b", "a"), ("c", "a"), ("b", "c", "a")]
    for n in range(0, 4):
        for combo in itertools.combinations_with_replacement(range(len(rankings)), n):
            for dup in (False, True):
                rows = [("p%d" % i, list(rankings[j])) for i, j in enumerate(combo)]
                if dup and rows:
                    rows.append((rows[0][0], list(rankings[(combo[0] + 1) % len(rankings)])))
                for declared in (True, False):
                    w, rounds = RX.ranked([(p, tuple(r)) for p, r in rows], opts, 2, declared)
                    order = list(RX.runoff([(p, tuple(r)) for p, r in rows], opts, 2, declared))
                    out["ranked"].append({"rows": rows, "options": opts, "declared": declared, "winner": w, "rounds": rounds,
                                          "order": order})
    # four to six options (CIRISConstitution#241 E1): where options holding no first choice are struck together, and
    # where that changes a winner (no declared order) or the rounds (a declared order). A fixed seed
    import random
    rnd = random.Random(241)
    for _ in range(600):
        n_opt = rnd.randint(4, 6)
        o6 = [chr(ord("a") + i) for i in range(n_opt)]
        rows = []
        for i in range(rnd.randint(1, 9)):
            rows.append(("p%d" % i, rnd.sample(o6, rnd.randint(1, min(3, n_opt)))))
        if rows and rnd.random() < 0.2:
            rows.append((rows[0][0], rnd.sample(o6, 1)))
        declared = rnd.random() < 0.5
        w, rounds = RX.ranked([(p, tuple(r)) for p, r in rows], o6, 2, declared)
        order = list(RX.runoff([(p, tuple(r)) for p, r in rows], o6, 2, declared))
        out["ranked"].append({"rows": rows, "options": o6, "declared": declared, "winner": w, "rounds": rounds,
                              "order": order})
    hk = [("header", "i1", "d1", 0), ("header", "i1", "d2", 1), ("header", "i2", "d1", 5)]
    lk = [("leaf", "i1", "d1", 2), ("leaf", "i1", "d2", 3), ("leaf", "i2", "d1", 9)]
    for n in range(0, 4):
        for combo in itertools.combinations(hk + lk, n):
            H = [{"k": k, "item": it, "digest": d, "t": t, "n": "L"} for k, it, d, t in combo]
            for A in (0, 4):
                out["set_item"].append({"H": H, "leaf": "L", "A": A, "W": 3, "got": RX.set_item(H, "L", A, 3)})
    return out


# ---- causal: check.py's worlds ---------------------------------------------------------------------------------
def causal_cases():
    import check as BASE
    pools = {}
    for name, pool in BASE.POOLS.items():
        sets = []
        for idx in BASE.subsets(range(len(pool)), BASE.BOUND):
            rows = [pool[i] for i in idx]
            S = BASE.batch(rows)
            A = BASE.answers(S)
            sets.append({"idx": list(idx), "kept": [r["id"] for r in S.rows],
                         "c": [S.C[r["id"]] for r in S.rows], "a": enc(A)})
        pools[name] = {"rows": [row_enc(r) for r in pool], "sets": sets}
    return {"members": list(BASE.G["members"]), "readers": list(BASE.READERS), "depth": BASE.DEPTH, "pools": pools}


# ---- cut: check_cut.py's worlds ----------------------------------------------------------------------------------
def cut_cases():
    import check as BASE
    import check_cut as CC
    bounds = {"contest": 6, "votes_and_removal": 6, "slots_and_kinds": 5, "removal_reach_tally": 5}
    pools = {}
    for name, b in bounds.items():
        pool = CC.ALL_POOLS[name]
        sets = []
        for idx in BASE.subsets(range(len(pool)), b):
            rows = [pool[i] for i in idx]
            S = CK.concluded(CK.kept(rows), CC.rule, BASE.ROOT)
            A = CC.answers(S)
            sets.append({"idx": list(idx), "kept": [r["id"] for r in S.rows],
                         "c": [S.C[r["id"]] for r in S.rows], "a": enc(A)})
        pools[name] = {"rows": [row_enc(r) for r in pool], "sets": sets}
    return {"members": list(CC.G["members"]), "cutters": list(CC.CUTTERS), "pools": pools}


# ---- seat: every scenario attacks.py concludes, and the window adversary table --------------------------------------
KEYFIELDS = ("signer", "to", "cosigners", "subjects", "options", "ranking", "target")


def check_rows(rows, problems, where):
    """The Rust adapter types an `obj` as a row when the string is a row id of the scenario. Refuse a scenario
    where a key is spelled like a row id, and check the builders' slot fields are what the adapter derives."""
    ids = {r["id"] for r in rows}
    for r in rows:
        for f in KEYFIELDS:
            v = r.get(f)
            vs = [v] if isinstance(v, str) else list(v) if isinstance(v, (tuple, list)) else []
            # a withdrawal's target is a row, and so is a quarantine release's (its withhold, G21 as re-ruled)
            if r["kind"] in ("withdraw", "quarantine:release") and f == "target":
                continue
            for x in vs:
                if x in ids:
                    problems.append("%s: key %r of %s is also a row id" % (where, x, r["id"]))
        if r["kind"] in ("offer", "unseat"):
            o = r["id"] if r.get("obj") == "@" else r.get("obj")
            want = tuple(("seat", k, r["scope"], o) for k in r["to"])
            got = tuple(r.get("on", ())) if r["kind"] == "offer" else tuple(r.get("cuts", ()))
            if got != want:
                problems.append("%s: %s %s slots %r, builder gives %r" % (where, r["kind"], r["id"], got, want))


def seat_answers(S, ST, WN, CUT, CP, readers=()):
    C = CUT.Cut(S)
    # each acknowledgement's signer, and any reader a case names (a member whose own rows are its line, H6)
    readers = [None] + sorted({r["signer"] for r in S.rows if r["kind"] == "ack"} | set(readers))
    objs = sorted({r["obj"] for r in S.rows if r["kind"] in ("offer", "unseat") and isinstance(r.get("obj"), str)})
    out = {"kept": [r["id"] for r in S.rows], "c": [S.C[r["id"]] for r in S.rows],
           "cut": [C.status(r) for r in S.rows], "readers": {}}
    for own in readers:
        Q = ST.Seats(S, own=own)
        rd = {"recs": sorted([[r["offer"], r["k"], r["scope"], r["obj"], r["depth"],
                               r["root"] if isinstance(r["root"], str) else ["group", r["root"][1]]] for r in Q.recs]),
              "stale": sorted(Q.stale), "holders": {}, "tips": {}, "duty": {}, "roster": {}}
        for o in objs:
            rd["holders"][o] = sorted(Q.holders("member", o))
            rd["roster"][o] = sorted(Q.roster(o))
            rd["duty"][o] = sorted(Q.holders("duty", o))
            rd["tips"][o] = sorted(x["id"] for x in Q.tips(o))
        out["readers"]["-" if own is None else own] = rd
    wins = {}
    for p in [r for r in S.Cs if WN.is_opener(r)]:           # an `open` row, or an act that opens its own window
        if p.get("window") in WN.WINDOWS:
            wins[p["id"]] = WN.outcome(S, p["id"], "recount")
    out["windows"] = wins
    return out


REF_FIELDS = ("obj", "over", "room", "on_behalf_of")


def row_ref(i):
    """A row id in the signed object's form: [-16, digest], the digest written as hex here."""
    return [-16, hashlib.sha256(("row:" + i).encode()).hexdigest()]


def key_ref(k):
    """An identity reference: the thumbprint URN of a key, 43 base64url characters."""
    d = base64.urlsafe_b64encode(hashlib.sha256(("key:" + k).encode()).digest()).decode().rstrip("=")
    return "urn:ietf:params:oauth:ckt:sha-256:" + d


def with_refs(rows, table, fields=REF_FIELDS):
    """The rows with every object written as a reference, row or key by its form; `table` collects the names
    the references stand for, so the Rust side can turn a reference back into the model's own name. `fields`: the
    fields that hold an object (REF_FIELDS, and a fixture's own)."""
    import seat as _seat
    rows = _seat.present(rows)      # a widening and an owner binding carry the rows the admission and owner rules need
    ids = {r["id"] for r in rows}
    out = []
    for r in rows:
        e = row_enc(r)
        for f in fields:
            v = r.get(f)
            if isinstance(v, str):
                # an organisation named in `on_behalf_of`, and the group a proposal invites into, is a group, a row, whether or not its founding
                # record is held
                group = f == "on_behalf_of" or (f == "obj" and r["kind"] == "proposal")
                ref = row_ref(v) if v in ids or group else key_ref(v)
                table["|".join(map(str, ref)) if isinstance(ref, list) else ref] = v
                e[f] = ref
        out.append(e)
    return out


def seat_ids(rows, seat):
    """The ids of the seat rows as the replay reads them: `seat` (the model's own ids) and the rows `seat.present` adds
    to `rows` (a proposal and an acceptance, a `user` registration), which belong to the seat lane."""
    import seat as _seat
    have = {r["id"] for r in rows}
    return [r["id"] for r in _seat.present(rows) if r["id"] in seat or r["id"] not in have]


def K_sel(rows, kind):
    return [r for r in rows if r["kind"] == kind]


CHAIN = 32        # the lone removals in the seat fixture's chain


def keeps_scenarios():
    """check_keeps.py's cases as the seat scenarios record them: (name, rows as honest, the law, the keeps row's id, what check_keeps.py
    expects). The one list `seat_cases` records and `keeps_recorded` reads back."""
    import seat as ST
    import check_keeps as KPS
    out = []
    for name, rows, kid, want in KPS.CASES:
        out.append((name, ST.honest(list(rows)), {"lock": "not_read", "early_close": "on"}, kid, want))
    for name, rows, kid, want in KPS.LOCKED:
        out.append((name, ST.honest(list(rows)), {"lock": "text", "early_close": "on"}, kid, want))
    return out


def keeps_recorded():
    """What the fixture records for each keeps scenario: [(name, concluded, expected by check_keeps.py)], read by the same
    conclusion the generator runs over a scenario (the seat rule, the law's lock, the held rows). check_keeps.py compares the two."""
    import attacks as A
    import seat as ST
    import causal_kernel as CK
    out = []
    for name, rows, lw, kid, want in keeps_scenarios():
        rows = ST.present(rows)
        ST.LAW_LOCK.append(lw["lock"]); ST.LAW_EARLY.append(lw["early_close"]); ST.LAW_ADULT.append(lw.get("duty_adult", "not_read"))
        try:
            ST.forget_memos()
            with ST.holding_all(rows):
                S = CK.concluded(CK.kept(list(rows)), A.SEAT)
            out.append((name, bool(S.C[kid]), want))
        finally:
            ST.LAW_LOCK.pop(); ST.LAW_EARLY.pop(); ST.LAW_ADULT.pop()
    return out


def seat_cases():
    import inspect
    cur = {"law": None}

    def lawof(mod):
        """The law a check's worlds are read under: `not_read` where the module states it once at its top, else the text's."""
        src = inspect.getsource(mod)
        return {"lock": "not_read" if "LAW_LOCK[0] = \"not_read\"" in src else "text", "early_close": "on",
                "duty_adult": "asked" if "LAW_ADULT[0] = \"asked\"" in src else "not_read"}
    import attacks as A
    import seat as ST
    import window as WN
    import cut as CUT
    import checkpoint as CP
    import route as RT
    import election_worlds as EW      # the worlds written before the election as it is now, read with its set, head and window
    import election_fixtures as FX
    rules = {id(A.SEAT): "seat", id(A.WIN): "window", id(A.ROUTE): "route"}
    seen, scen, skipped = {}, [], {"rules": 0}

    def record(rows, rule, asks=None, table=None, readers=(), closed=None, founders=(), in_force=(), members=(), law=None, facts=None):
        """`asks`: (key, scope, object) the scenario also states `stands` for. `table`: read under another HOLDS
        (check_duty_seats.py's `persist`); the scenario then carries its own `holds`. `readers`: the readers it is
        also read for. `closed`: a seating whose
        election's close the scenario states (`closed`). `members`: (object, heads, scope, keys) the scenario also
        states the members at those heads for, asked of its row `at` (check_count_heads.py's MEMBERS)."""
        name = rules.get(id(rule))
        if name is None:
            skipped["rules"] += 1
            return
        rows = ST.present(rows)     # the rows the admission and owner rules need (seat.present)
        members = tuple((o, tuple(h), sc, tuple(sorted(w))) for o, h, sc, w in members)
        law = dict(law or cur["law"] or {"lock": "text", "early_close": "on"})
        law.setdefault("duty_adult", "not_read")         # the worlds about something else; check_duty_adult.py's cases say `asked`
        if any(r.get("lockread") for r in rows): law["lock"] = "text"
        key = (name, table, closed, tuple(founders), tuple(in_force), json.dumps([row_enc(r) for r in rows], sort_keys=True),
               json.dumps(law, sort_keys=True), json.dumps(enc(facts), sort_keys=True))
        if key not in seen:
            seen[key] = len(scen)
            scen.append((name, list(rows), list(asks or ()), table, tuple(readers), closed, tuple(founders),
                         tuple(in_force), members, law, facts))
        elif readers or members:                     # the same rows named again with a reader or a question: read it too
            n, r0, a0, t0, rd, cl, fo, inf, mem, lw, fc = scen[seen[key]]
            scen[seen[key]] = (n, r0, a0, t0, tuple(sorted(set(rd) | set(readers))), cl, fo, inf,
                               mem + tuple(m for m in members if m not in mem), lw, fc)

    cur["law"] = lawof(A)
    orig_conc = A.conc

    def conc(rows, rule):
        record(rows, rule)
        return orig_conc(rows, rule)

    def free(rows, rule, answer, cap=1000):
        return answer(conc(rows, rule)), 0
    A.conc, A.free = conc, free
    for n in sorted(x[0] for x in A.TESTS):
        A.run_one(n)
    A.conc, A.free = orig_conc, A.free
    for world in WN.WORLDS:
        title, cases = world()
        for name, rows, prop, need in cases:
            record(rows, A.WIN)
    # a delegation chain from a counted grant: check_delegation.py's cases, under the seat rule
    import check_delegation as DG
    cur["law"] = lawof(DG)
    for _name, rows, _asks in DG.CASES:
        record(rows, A.SEAT)
    # a duty seat stands only on a member: check_duty_seats.py's cases, under the seat rule, each with the standing
    # it asks for; the cases of persist's table carry that table
    import check_duty_seats as DS
    cur["law"] = lawof(DS)
    for _name, rows, asks, tab in DS.CASES:
        record(EW.opened(rows), A.SEAT, [(k, sc, DS.OBJ) for k, sc, _ in asks], tab)
    # a later version of a community's record that carries `duty_holders`: concluded or refused (CC 4.5.4)
    for _name, rows, _vid, _want in DS.VERSION_CASES:
        record(EW.opened(rows), A.SEAT)
    # whether a `membership:keeps` row counts (CC 3.1.3.2 "The tips", CC 4.5.13): check_keeps.py's cases, under the seat rule (the replay's
    # `other` answers a keeps row by seat::keeps_counts); the locked room's cases are read with the lock
    for _name, rows, lw, _kid, _want in keeps_scenarios():
        record(rows, A.SEAT, law=lw)
    # a member who left and was re-admitted counts: check_readmit.py's cases, under the seat rule
    import check_readmit as RA
    cur["law"] = lawof(RA)
    for _name, rows, asks, _item in RA.CASES:
        record(rows, A.SEAT, [(k, sc, RA.OBJ) for k, sc, _ in asks])
    # the act-to-policy binding: check_acts.py's refusal cases and its tips across a change of protocol
    import check_acts as ACT
    cur["law"] = lawof(ACT)
    for _name, rows, _rid, _wb, _wu in ACT.CONCLUDE:
        record(rows, A.SEAT)
    # the countersign of a one-seat affiliation's removal: check_charter.py's cases, under the seat rule
    import check_charter as CHC
    cur["law"] = lawof(CHC)
    for _name, rows, _concl, asks in CHC.COUNTERSIGN:
        record(rows, A.SEAT, [(k, "member", o) for k, o, _ in asks])
    # a duty holder's lone acts and their ways back: check_lone_acts.py's cases, under the window rule
    import check_lone_acts as LA
    cur["law"] = lawof(LA)
    for _name, rows, _concl, force in LA.CASES:
        record(rows, A.WIN, in_force=sorted(force))
    for _name, rows, asks in ACT.FOUNDERS:
        record(rows, A.SEAT, founders=[(k, ACT.OBJ, at) for k, at, _ in asks])
    for _name, rows, asks, *own in ACT.TIPS:
        record(rows, A.SEAT, [(k, sc, ACT.OBJ) for k, sc, _ in asks], readers=tuple(o for o in own if o))
    # the reader's line over a person's device list and a voice's list of room keys: check_self_line.py's cases, each
    # read by its reader, under the seat rule
    import check_self_line as SL
    cur["law"] = lawof(SL)
    for _name, rows, own, _want in SL.CASES + SL.VOICE_CASES + SL.ROOM_CASES:
        if any(r["kind"] == "revoke" for r in rows): continue      # the key lane: self_line.json, read with a key view
        record(EW.opened(rows), A.SEAT, readers=(own,) if own else ())
    # the members' recall of a duty holder: check_recall.py's cases, under the seat rule
    import check_recall as RC
    cur["law"] = lawof(RC)
    for _name, rows, asks in RC.CASES:
        record(rows, A.SEAT, [(k, sc, RC.OBJ) for k, sc, _ in asks])
    # the moderator election as CC 4.5.13 states it: check_election.py's and check_election_close.py's cases (each with the law it is
    # read under and the facts the caller states), the ordinary roster worlds read with the lock (check_lock_worlds.py)
    import check_election as EL
    import check_election_close as ELC
    import check_lock_worlds as LKW
    for mod in (EL, ELC):
        for cid, _name, rows, asks, _rule, fl in mod.CASES:
            if cid.startswith("L"): continue           # a private room's voices are keys that are also row ids: not a fixture shape
            lw = {"lock": "text", "early_close": fl.get("early", "off")}      # the cases read the lock as the text has it; text_lock: early off unless stated
            fc = {"election": True}      # the marker of an election or lock world: the scenario also dumps its standing and its rooms's locks
            record(FX.name_landings(rows), A.SEAT, [(k, sc, FX.OBJ) for k, sc, _ in asks if sc not in ("stands", "concludes")],
                   law=lw, facts=fc)
    for name, rows, asks in LKW.WORLDS:                                         # the same worlds with a moderator and with none
        if not rows or not ST.id_seats(rows[0]): continue
        record(rows, A.SEAT, [(k, sc, "g") for k, sc, _ in asks], law={"lock": "not_read", "early_close": "on"})
        record(rows, A.SEAT, [(k, sc, "g") for k, sc, _ in asks], law={"lock": "text", "early_close": "on"})
        mem = LKW.member_only(rows)
        if mem is not None: record(mem, A.SEAT, [(k, sc, "g") for k, sc, _ in asks], law={"lock": "text", "early_close": "on"})
    # the election read alike for every reader, and one side of a fork for the reader who acknowledged it (check_reader_alike.py)
    import check_reader_alike as CRA
    for _cid, _name, rows, rdrs, _want in CRA.CASES:
        record(FX.name_landings(rows), A.SEAT, [(k, "moderate", FX.OBJ) for k in "ABCD"], readers=tuple(r for r in rdrs if r),
               law={"lock": "text", "early_close": "on"}, facts={"election": True})
    # a conferral beside a newer counted change is void on the line: the lock's shortcut must not take its holder (check_lock_shortcut.py)
    import check_lock_shortcut as LSC
    record(LSC.CONCURRENT, A.SEAT, [(k, "moderate", "g") for k in "ABD"], law={"lock": "text", "early_close": "on"}, facts={"election": True})
    # a moderator's lone removal of an agent's key and the members' lift (CC 4.5.13): check_agent_removal.py's cases,
    # under the window rule (the removal is the opener of its own window; every other row goes to the seat rule)
    import check_agent_removal as AR
    cur["law"] = lawof(AR)
    for _name, rows, _concl, _roster, _wins in AR.CASES:
        record(rows, A.WIN)
    # an AI agent's key has a seat of its own kind, on the roster and in no count (CC 4.5.13): check_agent_seat.py's
    # cases, under the window rule, each with the standing it asks for
    import check_agent_seat as AS
    cur["law"] = lawof(AS)
    for _name, rows, _concl, _mem, _roster, asks, _wins in AS.CASES:
        record(rows, A.WIN, [(k, sc, AS.OBJ) for k, sc, _ in asks])
    # the end a duty seat's own row states closes by a held row and a landing (CC 4.5.13): check_seat_end.py's cases, under the seat rule
    import check_seat_end as SEC
    for _cid, _name, rows, asks, _rule, fl in SEC.CASES:
        record(FX.name_landings(rows), A.SEAT, [(k, sc, FX.OBJ) for k, sc, _ in asks if sc not in ("stands", "concludes")],
               law={"lock": "text", "early_close": fl.get("early", "off")}, facts={"election": True})
    # a person's acceptance of a conferred or elected duty seat states `adult` (CC 4.5.4): check_duty_adult.py's cases, under the seat rule and `law.duty_adult` asked, each with
    # the standing it asks for and the acceptances owed (`owed`: per room, the row, the duty, the person who must sign)
    import check_duty_adult as DUA
    for _cid, _name, rows, holds, _owed, _locked, lk in DUA.CASES:
        record(rows, A.SEAT, [(k, sc, "g") for k, sc, _ in holds], law={"lock": lk, "early_close": "off", "duty_adult": "asked"}, facts={"election": True, "adult": True})
    # a deputy's act counts under the seat it hangs from (CC 4.5.4): check_deputy_act.py's cases, under the window rule
    import check_deputy_act as DAC
    cur["law"] = lawof(DAC)
    for _cid, _name, rows, _asks, _rule, _fl in DAC.CASES:
        record(rows, A.WIN)
    # a second guardian's step-down (issue 229): check_stepdown.py's cases, under the seat rule
    import check_stepdown as SDC
    cur["law"] = lawof(SDC)
    # (the rows are check_age's, built for the age model. Its own fields are left out here: the seat rule reads none of them, and a key that no adapter
    # of the crate's seat test reads fails `tests/adapter_keys.rs`, rightly)
    age_own = ("band", "expires", "g_adult", "level", "subject", "supersedes", "w_says", "yes")
    for _cid, _name, rows, _sd, _gs in SDC.CASES:
        record([{k: v for k, v in r.items() if k not in age_own} for r in rows], A.SEAT)
    # a met count is final against its members (CC 2.7.5): check_counted_voice.py's cases, under the seat rule
    import check_counted_voice as CVC
    cur["law"] = lawof(CVC)
    for _cid, _name, rows, asks in CVC.CASES:
        record(rows, A.SEAT, [(k, sc, CVC.C.OBJ) for k, sc, _ in asks])
    # a window of the room that is no ballot window, grace or report fallback is stopped in a locked room (CC 4.5.13, the cell `window:{state}`):
    # check_lock_windows.py's cases, under the window rule
    import check_lock_windows as LWN
    cur["law"] = lawof(LWN)
    for _cid, _name, rows, _asks, _rule, _fl in LWN.CASES:
        record(rows, A.WIN)
    # the election's ballot window and a candidate's grace are read by the seat rule's lock class (`window_class`), which the window rule never asks
    # for them: the same cases under the seat rule (check_lock_windows.py R3: `lock_election_window_stopped`)
    for _cid, _name, rows, _asks, _rule, _fl in LWN.CASES:
        if _cid in ("W08", "W13"): record(rows, A.SEAT)
    # a count is read at the newest counted heads in its own past; one reader's line; the line before the cut:
    # check_count_heads.py's cases, under the seat rule (each reader an ack's signer)
    import check_count_heads as CH
    cur["law"] = lawof(CH)
    for _rule, _name, rows, own, *_ in CH.CASES:
        record(EW.opened(rows), A.SEAT, readers=(own,) if own else ())
    # its openings of a window at the newest head and at an older one, under the window rule
    for _name, heads, _want in CH.WINDOW:
        record(EW.opened(CH.window_rows(heads)), A.WIN)
    # its one-day requests over a device list at a head that landed by an assent, under the window rule
    for _name, rows, _out, _keys in CH.LIST_WINDOW:
        record(EW.opened(rows), A.WIN)
    # its direct readings of the members at named heads, each asked of the scenario's row `at`
    for _name, rows, names, obj, heads, scope, want in CH.MEMBERS:
        record(EW.opened(CH.members_rows(rows, names)), A.SEAT, members=[(obj, heads, scope, want)])
    # a moderator's lone removal is in force only while the end rule says so: check_removal_in_force.py's cases
    import check_removal_in_force as RF
    cur["law"] = lawof(RF)
    for case in RF.CASES:
        _name, rows, _concl, _roster, asks = case[:5]           # (a sixth element, the reader, is read by the check)
        record(EW.opened(rows), A.WIN, [(k, sc, RF.OBJ) for k, sc, _ in asks])
    # the membership plane of a private room (CIRISConstitution#224): check_room_keys.py's cases and its OPEN rows,
    # each with the answer as built
    import check_room_keys as RKC
    cur["law"] = lawof(RKC)
    for case in RKC.CASES + RKC.OPEN:
        record(case[2], A.WIN, [(k, sc, RKC.OBJ) for k, sc, _ in case[5]])
    # counts over persons (CIRISConstitution#224): check_key_person.py's window and ballot cases, a device key answering
    # a window and casting a ballot for its person (the window's outcome and the seating's conclusion are replayed)
    import check_key_person as KPC
    cur["law"] = lawof(KPC)
    KPC.apply_one_head()   # the expectations the one-head reading sets (2026-12-18), as the check's main does
    for _name, rows, _want in KPC.WINDOW_CASES:
        record(EW.opened(rows), A.WIN)
    for _name, rows, _rid, _want in KPC.BALLOT_CASES:
        record(EW.opened(rows), A.SEAT)
    # what a withdrawal ends by who signed the row it withdraws: check_cosigner_end.py's founding records and counted rows
    import check_cosigner_end as CEC
    cur["law"] = lawof(CEC)
    for _name, first, last, _members, _mods, _stand in CEC.CASES:
        record(EW.opened(CEC.BASE + first + last), A.SEAT)
    # the review r74's rows: a person seated by two keys, a revoked key and its devices, an agent's key of a person's
    # roster, the lift's author's device, a window over a self roster
    for _name, rows, _rid, _want, rule in KPC.R74_CASES:
        record(EW.opened(rows), A.WIN if rule is not KPC.RULE else A.SEAT)
    # a count reads a voice in its own row's past, and for a reader (READER_KEYS.md, Counts): pz's admission, election and window
    import check_reader_keys as RKS
    for rows, rule, readers in RKS.scenes():
        record(rows, A.SEAT if rule == "seat" else A.WIN, readers=readers)
    # the review r78k's rows: the fold's lift and the count's receipt by person (seat.count_persons), the roster pinned
    for _name, rows, _want in KPC.R78K_CASES:
        record(EW.opened(rows), A.WIN)
    # who a key is in a room (KEY_IN_ROOM.md): check_key_in_room.py's cases, each with the seats it asks for; a window's outcome is among every scenario's answers
    import check_key_in_room as KIR
    for _name, rows, _concl, asks in KIR.CASES:
        record(rows, A.WIN, [(k[0], k[1], "g") for k in asks if isinstance(k, tuple)])
    # a count that one person's key alone met (#226; PERSONS_AND_DEVICES.md R3d): check_single_act.py's cases, each read for every reader and the one it names
    import check_single_act as SGA
    for _name, rows, asks, own in SGA.CASES:
        # a held row and a landing state their instant as `asserted_at` too (the crate reads that, in the law's ticks), as check_family_lone_admit.py's fixture does
        rows = [dict(r, asserted_at=r["at"]) if r["kind"] in ("receipt", "landing") and "at" in r else r for r in rows]
        record(rows, A.WIN, [(a[1], a[2], a[3]) for a in asks if a[0] == "seat"], readers=(own,) if own else ())
    # the reader's line (one self roster per identity, ruled): each case's rows read for its reader (a fresh reader: none)
    for _name, rows, rd, _rid, _want in KPC.LINE_CASES:
        record(rows, A.SEAT, readers=(rd,) if rd is not None else ())
    # a key's revocation by its owner (CC 2.4.1.1): the owner's row ends the owner-binding's standing and nothing of
    # the key's. The worlds of check_rosters.py's key instance, under the seat rule, so the crate's `ender` is run.
    rec = ST.offer("rec", "KY", "KY", "registered", "KY", "self")
    ob = ST.offer("ob", "KY", "OW", "owner", "KY", "self", ("rec",), cosigners=("OW",))
    ov = ST.offer("ov", "KY", "OV", "owner", "KY", "self", ("rec",), cosigners=("OV",))
    orev = lambda i, who, under, names: ST.unseat(i, who, who, "owner", "KY", "seat", tuple(names), under=under)
    kills = lambda i, who, under, names: ST.unseat(i, who, "KY", "registered", "KY", "seat", tuple(names), under=under)
    for rows in (
        [rec, ob, orev("rv", "OW", "ob", ("ob",))],                                   # the owner revokes: the binding ends
        [rec, ob, kills("rv", "OW", "ob", ("ob",))],                                  # the owner cannot end the key itself
        [rec, ob, orev("rv", "TX", "ob", ("ob",))],                                   # a third key under the owner's binding
        [rec, ob, ST.withdraw("wb", "OW", "ob", ("ob",)), orev("rv", "OW", "ob", ("wb",))],   # a former owner
        [rec, ob, ov, orev("rv", "OW", "ob", ("ob", "ov"))],                          # one of two live owners
        [rec, ob, orev("rv", "OW", "ob", ("ob",)), ST.offer("ob2", "KY", "OV", "owner", "KY", "self", ("rv",), cosigners=("OV",))],
        [rec, ob, ST.unseat("rv", "KY", "KY", "registered", "KY", "self", ("ob",))],  # the key's own revocation
        [rec, ob, ST.unseat("rv", "OW", "OV", "owner", "KY", "seat", ("ob",), under="ob")],   # an owner's row names another key
    ):
        record(rows, A.SEAT)
    rulefn = {"seat": A.SEAT, "window": A.WIN, "route": A.ROUTE}
    problems, out = [], []
    for i, (name, rows, asks, tab, rdrs, closed, founders, in_force, members, lw, fc) in enumerate(scen):
        check_rows(rows, problems, "scenario %d" % i)
        # the law the scenario is read under (`law.lock`, `law.early_close`); the crate replays each under the same law
        ST.LAW_LOCK.append(lw["lock"]); ST.LAW_EARLY.append(lw["early_close"]); ST.LAW_ADULT.append(lw["duty_adult"])
        with DS.table(tab):
            ST.forget_memos()
            with ST.holding_all(rows):      # a keeps row reads the end it cites whether or not it counts (check_keeps.py reads so too)
                S = CK.concluded(CK.kept(list(rows)), rulefn[name])
            refs = {}
            e = {"rule": name, "rows": with_refs(rows, refs), "refs": refs, "law": dict(lw),
                 "a": enc(seat_answers(S, ST, WN, CUT, CP, rdrs))}
            if fc:
                e["standing"] = sorted(ST.election_standing(S.Cs, lambda a, b: a in S.anc[b]))
                e["locked"] = {o: ST.room_locked(list(S.Cs), o) for o in sorted({r["obj"] for r in S.Cs if isinstance(r.get("obj"), str)})}
                # the host's answer per room (crate `room_answer`): where the lock comes from, and the id its election has here
                pst = lambda a, b: a in S.anc[b]
                nm = lambda x: refs.get(x, x)
                e["lock_since"] = {o: (lambda v: None if v is None else [v[0]] + ([[nm(i) for i in v[1]]] if len(v) > 1 else []))(
                    ST.lock_since(list(S.Cs), pst, o)) for o in e["locked"]}
                if fc.get("adult"):
                    # the acceptances owed (CC 4.5.4, `Seats.acceptances_owed`): per room, (the conferral or election row, the duty, the person who must sign)
                    Qo = ST.Seats(S)
                    e["owed"] = {o: [[nm(i), sc, k] for i, sc, k in Qo.acceptances_owed(o)] for o in e["locked"]}
                e["election_tips"] = {o: (lambda v: None if v is None else [nm(i) for i in v[2]])(ST.election_id(list(S.Cs), pst, o))
                                      for o in e["locked"]}
            if asks:
                Q = ST.Seats(S)
                e["stands"] = [[k, sc, o, Q.stands(k, sc, o)] for k, sc, o in asks]
            if tab:
                e["holds"] = enc(ST.HOLDS)
            if founders:
                e["founder"] = [[k, o, at, ST.is_founder(S, k, o, at)] for k, o, at in founders]
            if in_force:
                e["in_force"] = [[a, ST.act_in_force(S, a)] for a in in_force]
            if members:
                e["members"] = []
                for o, heads, sc, want in members:
                    got = sorted(CH.members_read(S, o, heads, sc))
                    assert got == list(want), ("members at", heads, sc, got, want)
                    e["members"].append([CH.ASKER, o, list(heads), sc, got])
        ST.LAW_LOCK.pop(); ST.LAW_EARLY.pop(); ST.LAW_ADULT.pop()
        out.append(e)
    law = {"duties": list(ST.DUTIES), "holds": enc(ST.HOLDS), "confers": enc(ST.CONFERS), "ends": enc(ST.ENDS),
           "lock": ST.LAW_LOCK[-1], "early_close": ST.LAW_EARLY[-1], "duty_adult": ST.LAW_ADULT[-1], "final": list(ST.FINAL), "roster_seats": list(ST.ROSTER_SEATS), "depth": ST.DEPTH, "removal_floor": ST.REMOVAL_FLOOR,
           "policy": {k: list(v) for k, v in ST.POLICY.items()},
           "acts": [[a, sc, kd, list(pol), ch] for a, sc, kd, pol, ch in ST.ACTS], "kinds": dict(ST.KINDS),
           "lock_classes": {k: [v[0], list(ST.LOCK_FAMILY[k]) if k in ST.LOCK_FAMILY else None] for k, v in sorted(ST.LOCK_TABLE.items())},
           "lock_reason": "community_locked", "election_window_secs": ST.BALLOT_WINDOW_SECS, "grace_secs_default": ST.GRACE_SECS_DEFAULT}
    windows = {k: dict(enc(v), secs=WN.secs(k)) for k, v in WN.WINDOWS.items()}
    adversary = []
    for t in WN.adversary_table():
        adversary.append({"window": t["window"], "case": t["case"], "recount": t["outcome"]["recount"],
                          "landing_concluded": t["landing_concluded"]})
    # a chain of lone removals, each naming the one before (the review of 2026-11-25): read in polynomial time
    rows = [AS.G3] + AS.chain(CHAIN)
    S = CK.concluded(CK.kept(list(rows)), A.WIN)
    refs = {}
    chain = {"n": CHAIN, "rows": with_refs(rows, refs), "refs": refs, "c": [S.C[r["id"]] for r in S.rows],
             "roster": sorted(ST.Seats(S).roster(AS.OBJ))}
    # a chain of counted rows, a single voice on each, its key's end naming none of them (#226): every row is void, and the reading is polynomial in the chain. 30 is
    # read by the model (check_single_act.py); 300 is the cost case the crate reads once (an #[ignore]d test), its answer the same by the rule
    import check_single_act as SGA
    single_chains = []
    for n in (30, 300):
        rows = SGA.LIST + [SGA.FG] + SGA.chain(n) + [SGA.EV]
        ids = ["r%d" % i for i in range(1, n + 1)]
        if n == 30:
            Sn = CK.concluded(CK.kept(list(rows)), A.WIN)
            assert all(r in ST.Seats(Sn).stale for r in ids), "the chain of thirty is void in the model"
        refs = {}
        single_chains.append({"n": n, "rows": with_refs(rows, refs), "refs": refs, "void": ids})
    assert not problems, problems
    return {"law": law, "windows": windows, "scenarios": out, "adversary": adversary, "chain": chain, "single_chains": single_chains,
            "skipped_other_rules": skipped["rules"], "problems": problems}


# ---- tables: worlds whose conclusion rule is the instance's own --------------------------------------------------
def orders_of(rows):
    """The orders the Rust side replays: as written, reversed, and rotated by one."""
    rows = list(rows)
    out = [rows, list(reversed(rows))]
    if len(rows) > 2:
        out.append(rows[1:] + rows[:1])
    return out


def recorded(rows, rule):
    """The rule's verdict for every (row, concluded ancestors) the batch and the replayed orders ask, the kept
    set and the conclusions of the batch, and those of each replayed order."""
    import seat as _seat
    rows = _seat.present(rows)      # the replay reads the presented rows (with_refs), so the orders are of those
    table = {}

    def rec(r, P, past, *a):
        key = (r["id"], tuple(sorted(q["id"] for q in P)))
        if key not in table:
            table[key] = bool(rule(r, P, past))
        return table[key]
    S = CK.concluded(CK.kept(list(rows)), rec)
    arrivals = []
    for o in orders_of(rows):
        A = CK.arrive(o, rec)
        arrivals.append({"held": [r["id"] for r in A.rows], "c": [A.C[r["id"]] for r in A.rows]})
    return S, [[k[0], list(k[1]), v] for k, v in sorted(table.items())], arrivals


def derived_of(S, ST, WN, CUT):
    """The seat, the cut and the windows over a concluded set, as seat_answers reads them (reader none)."""
    C = CUT.Cut(S)
    Q = ST.Seats(S)
    objs = sorted({r["obj"] for r in S.rows if r["kind"] in ("offer", "unseat") and isinstance(r.get("obj"), str)})
    scopes = sorted({r["scope"] for r in S.rows if r["kind"] in ("offer", "unseat") and isinstance(r.get("scope"), str)} | {"member", "duty"})
    out = {"cut": [C.status(r) for r in S.rows], "holders": {}, "windows": {}}
    for o in objs:
        out["holders"][o] = {sc: sorted(Q.holders(sc, o)) for sc in scopes}
    for p in [r for r in S.Cs if WN.is_opener(r)]:           # an `open` row, or an act that opens its own window
        if p.get("window") in WN.WINDOWS:
            out["windows"][p["id"]] = WN.outcome(S, p["id"], "recount")
    return out


def table_cases():
    import witnesses as WIT
    import seat as ST
    import window as WN
    import cut as CUT
    out = {"witnesses": [], "rosters": [], "other_rules": []}
    for c in WIT.CASES:
        worlds = [("main", c["rows"])] + [("variant " + v[0], v[1]) for v in c["variants"]] + \
                 [(f"adversary {a[0]} {w}", rows) for a in c["adversaries"] for w, rows in (("base", a[1]), ("attacked", a[2]))]
        for name, rows in worlds:
            S, table, arr = recorded(rows, c["rule"])
            refs = {}
            out["witnesses"].append({"case": c["id"], "world": name, "rows": with_refs(rows, refs), "refs": refs, "table": table,
                                     "kept": [r["id"] for r in S.rows], "c": [S.C[r["id"]] for r in S.rows], "arrivals": arr})
    # the 35 attack tests: scenarios concluded under a rule other than the seat, window and route rules
    import attacks as A
    known = {id(A.SEAT), id(A.WIN), id(A.ROUTE)}
    seen, scen = set(), []
    orig_conc = A.conc

    def conc(rows, rule):
        if id(rule) not in known:
            key = json.dumps([row_enc(r) for r in rows], sort_keys=True)
            if key not in seen:
                seen.add(key); scen.append((rows, rule))
        return orig_conc(rows, rule)
    orig_free = A.free
    A.conc, A.free = conc, (lambda rows, rule, answer, cap=1000: (answer(conc(rows, rule)), 0))
    for n in sorted(x[0] for x in A.TESTS):
        A.run_one(n)
    A.conc, A.free = orig_conc, orig_free
    for rows, rule in scen:
        S, table, arr = recorded(rows, rule)
        refs = {}
        out["other_rules"].append({"rows": with_refs(rows, refs), "refs": refs, "table": table, "kept": [r["id"] for r in S.rows],
                                   "c": [S.C[r["id"]] for r in S.rows], "arrivals": arr, "d": enc(derived_of(S, ST, WN, CUT))})
    # check_rosters: every world its unmutated properties conclude (roster.py's rule, then its settle stage)
    import check_rosters as CR
    RS = CR.RS
    depth = {"n": 0}
    orig_mut = CR.mutated

    @__import__("contextlib").contextmanager
    def mutated(*a, **kw):
        depth["n"] += 1
        try:
            with orig_mut(*a, **kw):
                yield
        finally:
            depth["n"] -= 1
    worlds, wseen = [], set()
    orig_state = RS.state

    def state(rows):
        if depth["n"] == 0 and not RS.MUT and not RS.PARAMS:
            key = json.dumps([row_enc(r) for r in rows], sort_keys=True)
            if key not in wseen:
                wseen.add(key); worlds.append(list(rows))
        return orig_state(rows)
    orig_run = CR.run
    CR.mutated, RS.state = mutated, state
    CR.run = lambda spec, worlds_, pred, orders=True, windows=lambda rows: (): orig_run(spec, worlds_, pred, False, windows)
    for name in CR.TASKS:
        if name.startswith("fork_"):
            continue
        RS.MUT.clear(); RS.PARAMS.clear()
        CR.TASKS[name](RS.instances())
    CR.mutated, RS.state, CR.run = orig_mut, orig_state, orig_run
    RS.MUT.clear(); RS.PARAMS.clear()
    RS.instances()
    for rows in worlds:
        S, table, arr = recorded(rows, RS.rule)
        P = RS.settle(S)
        refs = {}
        out["rosters"].append({"rows": with_refs(rows, refs), "refs": refs, "table": table, "kept": [r["id"] for r in S.rows],
                               "c": [S.C[r["id"]] for r in S.rows], "c_settled": [P.C[r["id"]] for r in P.rows],
                               "arrivals": arr, "d": enc(derived_of(P, ST, WN, CUT))})
    out["law"] = {"duties": list(ST.DUTIES), "holds": enc(ST.HOLDS), "confers": enc(ST.CONFERS), "ends": enc(ST.ENDS),
                  "lock": ST.LAW_LOCK[-1], "early_close": ST.LAW_EARLY[-1], "duty_adult": ST.LAW_ADULT[-1], "final": list(ST.FINAL), "roster_seats": list(ST.ROSTER_SEATS), "depth": ST.DEPTH,
                  "policy": {k: list(v) for k, v in ST.POLICY.items()}}
    out["windows"] = windows_now(WN)
    return out


def windows_now(WN):
    out = {}
    for k, v in WN.WINDOWS.items():
        try:
            secs = WN.secs(k)
        except KeyError:
            secs = v.get("secs")
        e = enc(v)
        e["secs"] = secs
        out[k] = e
    return out


# ---- versions: the roster versions rule over roster_fork's worlds --------------------------------------------------
def versions_cases():
    sys.path.insert(0, os.path.join(ROOT, "models", "roster_fork"))
    import fork as FK
    import fork_check as FC
    import checkpoint as CP
    out = []
    for name, proto, n, r0, f, fo in FC.SETTINGS:
        W = FK.world("M0", n, FC.m(r0), FC.m(f), proto, FC.m(fo))
        cases = []
        for k, level in FK.enumerate_sets(W, 3):
            for S in sorted(level, key=sorted):
                for ack in [None] + sorted(S):
                    T, _ = CP.versions(sorted(S), {i: W.vs[i]["E"] for i in S}, {i: W.vs[i]["past"] for i in S}, W.valid, ack, False)
                    cases.append([sorted(S), ack, sorted(T)])
        vs = [{"E": list(v["E"]), "past": sorted(v["past"]), "valid": bool(W.valid(v["id"]))} for v in W.vs]
        out.append({"setting": name, "versions": vs, "cases": cases})
    # every call the attack tests make (their forged lines, the reader's acknowledged head), each with its world
    import attacks as A
    calls = []
    orig = A.cp_versions

    def cp_versions(W, S, ack=None, group=False):
        if not group:
            T, _ = CP.versions(sorted(S), {i: W.vs[i]["E"] for i in S}, {i: W.vs[i]["past"] for i in S}, W.valid, ack, False)
            calls.append({"setting": "attacks.py", "versions": [{"E": list(v["E"]), "past": sorted(v["past"]), "valid": bool(W.valid(v["id"]))} for v in W.vs],
                          "cases": [[sorted(S), ack, sorted(T)]]})
        return orig(W, S, ack, group)
    orig_free, orig_conc = A.free, A.conc
    A.cp_versions = cp_versions
    A.free = lambda rows, rule, answer, cap=1000: (answer(orig_conc(rows, rule)), 0)
    for n in sorted(x[0] for x in A.TESTS):
        A.run_one(n)
    A.cp_versions, A.free = orig, orig_free
    # roster versions on a world of roster_fork's set-aside rule M: check_count_heads.py's cases
    import check_count_heads as CH
    for name, E, past, R, ack, *_ in CH.VERSIONS:
        T = CH.version_answer(E, past, ack)
        calls.append({"setting": "check_count_heads.py: " + name,
                      "versions": [{"E": list(E[i]), "past": sorted(past[i]), "valid": True} for i in range(len(E))],
                      "cases": [[list(range(len(E))), ack, sorted(T)]]})
    return out + calls


# ---- purge: every replay check_purge.py runs ----------------------------------------------------------------------
def purge_cases():
    import purge as P
    out = []
    for reading in ("broad", "narrow"):
        for h in P.HISTORIES:
            own, nows = h["own"], h["nows"]
            base = P.full_store(h["rows"])
            first = P.purge(base, own, h["now"], reading)
            replays = []
            for X in P.extensions(h["pool"]):
                cases = [((), first)]
                for k in range(1, len(X)):
                    for X1 in itertools.combinations(X, k):
                        cases.append((X1, P.purge(dict(P.View(first, X1, own, reading).rec), own, h["now"], reading)))
                for X1, store in cases:
                    rest = [r for r in X if r["id"] not in store]
                    for now in nows:
                        want = P.View(base, X, own, reading).answers(now)
                        got = P.View(store, rest, own, reading).answers(now)
                        replays.append({"x": [r["id"] for r in X], "x1": [r["id"] for r in X1], "now": now,
                                        "want": enc(want), "got": enc(got)})
            whole, stub = P.measure(first)
            store = {i: {"stub": bool(s.get("stub")), "final": s.get("final"), "settled_stub": bool(s.get("settled_stub")),
                         "dropped": bool(s.get("dropped")), "ackers": enc(s.get("ackers", ())), "acks": enc(s.get("acks", ()))}
                     for i, s in first.items() if i != "ck"}
            out.append({"reading": reading, "name": h["name"], "own": own, "now": h["now"], "nows": list(nows),
                        "rows": [row_enc(r) for r in h["rows"]], "pool": [row_enc(r) for r in h["pool"]],
                        "first": store, "tips": sorted(first["ck"]["names"]), "whole": whole, "stubs": stub,
                        "replays": replays})
    return out


# ---- retain: what a store may drop beneath its own checkpoint (K29, check_retain.py) -------------------------------
def retain_cases():
    import check_retain as RT
    return [dict(c, rows=[row_enc(r) for r in c["rows"]]) for c in RT.fixture()]


# ---- the key view: the end rule at the voices step (check_key_view.py) -------------------------------------------------
def key_view_cases():
    import check_key_view as KV
    ST = KV.ST
    cases = []
    for c in KV.fixture():
        refs = {}
        cases.append(dict(c, rows=with_refs(c["rows"], refs), refs=refs, seat=seat_ids(c["rows"], set(c["seat"]))))
    law = {"duties": list(ST.DUTIES), "holds": enc(ST.HOLDS), "confers": enc(ST.CONFERS), "ends": enc(ST.ENDS),
           "lock": ST.LAW_LOCK[-1], "early_close": ST.LAW_EARLY[-1], "duty_adult": ST.LAW_ADULT[-1], "final": list(ST.FINAL), "roster_seats": list(ST.ROSTER_SEATS), "depth": ST.DEPTH, "removal_floor": ST.REMOVAL_FLOOR,
           "policy": {k: list(v) for k, v in ST.POLICY.items()},
           "acts": [[a, sc, kd, list(pol), ch] for a, sc, kd, pol, ch in ST.ACTS], "kinds": dict(ST.KINDS),
           "lock_classes": {k: [v[0], list(ST.LOCK_FAMILY[k]) if k in ST.LOCK_FAMILY else None] for k, v in sorted(ST.LOCK_TABLE.items())},
           "lock_reason": "community_locked", "election_window_secs": ST.BALLOT_WINDOW_SECS, "grace_secs_default": ST.GRACE_SECS_DEFAULT}
    direct = []
    for name, rows, rid, k, fin, want in KV.DIRECT:
        refs = {}
        direct.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "row": rid, "key": k,
                       "final": sorted(fin), "want": want})
    roster_direct = []
    for name, sr, kr, rid, k, reader, want in KV.ROSTER_DIRECT:
        refs = {}
        roster_direct.append({"name": name, "seat": seat_ids(list(sr) + list(kr), {r["id"] for r in sr}),
                              "rows": with_refs(list(sr) + list(kr), refs),
                              "refs": refs, "row": rid, "key": k, "reader": reader, "want": want})
    own_direct = []
    for name, rows, rid, k, reader, want in KV.OWN_DIRECT:
        refs = {}
        own_direct.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "row": rid, "key": k,
                           "reader": reader, "want": want})
    successor = []
    for name, sr, kr, k, want in KV.SUCCESSOR:
        refs = {}
        successor.append({"name": name, "seat": seat_ids(list(sr) + list(kr), {r["id"] for r in sr}),
                          "rows": with_refs(list(sr) + list(kr), refs),
                          "refs": refs, "key": k, "want": want})
    WN = KV.WN
    windows = {k: dict(enc(v), secs=WN.secs(k)) for k, v in WN.WINDOWS.items()}
    return {"about": "the key view (CutSpec::key_view): key_end::counts_by per (row, key), and the voices and conclusion of "
                     "x with the key view (view true) or without it (false), under the seat or the window rule",
            "law": law, "windows": windows, "cases": cases, "direct": direct, "roster_direct": roster_direct,
            "successor": successor, "own_direct": own_direct}


def consent_cases():
    """check_consent.py's cases, each with its model rows written with references (with_refs) for the end-to-end
    test, and the seat law they are read under."""
    import check_consent as CS
    ST = CS.ST
    fx = CS.fixture()
    for c in fx["cases"]:
        refs = {}
        c["model_rows"] = with_refs(c["model_rows"], refs)
        c["refs"] = refs
    fx["law"] = {"duties": list(ST.DUTIES), "holds": enc(ST.HOLDS), "confers": enc(ST.CONFERS), "ends": enc(ST.ENDS),
                 "lock": ST.LAW_LOCK[-1], "early_close": ST.LAW_EARLY[-1], "duty_adult": ST.LAW_ADULT[-1], "final": list(ST.FINAL), "roster_seats": list(ST.ROSTER_SEATS), "depth": ST.DEPTH,
                 "removal_floor": ST.REMOVAL_FLOOR, "policy": {k: list(v) for k, v in ST.POLICY.items()},
                 "acts": [[a, sc, kd, list(pol), ch] for a, sc, kd, pol, ch in ST.ACTS], "kinds": dict(ST.KINDS),
           "lock_classes": {k: [v[0], list(ST.LOCK_FAMILY[k]) if k in ST.LOCK_FAMILY else None] for k, v in sorted(ST.LOCK_TABLE.items())},
           "lock_reason": "community_locked", "election_window_secs": ST.BALLOT_WINDOW_SECS, "grace_secs_default": ST.GRACE_SECS_DEFAULT}
    return fx


# ---- the ruled election close (check_election_close.py) -----------------------------------------------------------
def election_close_cases():
    """check_election_close.py's CASES: each world's seat rows and (where the case has `keys`) its key rows, the
    seating asked, the standing asked, the reader, and the answer (the ask's standing, the seating's election closed for
    the reader), read with the key view over the seat and key rows where the case has keys."""
    import seat as ST
    import check_election_close as CC
    cases = []
    for name, rows, sid, kw, want in CC.CASES:
        ask = kw.get("ask", ("C", "moderate"))
        if rows is None:
            ask = ("A", "moderate") if sid == "open_persons" else ("B", "moderate")
            rows = CC.person_world(sid == "open_persons"); sid = "eb"
        keys = kw.get("keys")
        assert CC.answer(rows, sid, ask, kw.get("reader"), keys) == want, name
        refs = {}
        cases.append({"name": name, "rows": with_refs(list(rows) + list(keys or ()), refs), "refs": refs,
                      "seat": seat_ids(list(rows) + list(keys or ()), {r["id"] for r in rows}),
                      "keys": keys is not None, "seating": sid,
                      "ask": [ask[0], ask[1], CC.OBJ], "reader": kw.get("reader"), "want": list(want)})
    law = {"duties": list(ST.DUTIES), "holds": enc(ST.HOLDS), "confers": enc(ST.CONFERS), "ends": enc(ST.ENDS),
           "lock": ST.LAW_LOCK[-1], "early_close": ST.LAW_EARLY[-1], "duty_adult": ST.LAW_ADULT[-1], "final": list(ST.FINAL), "roster_seats": list(ST.ROSTER_SEATS), "depth": ST.DEPTH,
           "removal_floor": ST.REMOVAL_FLOOR,
           "policy": {k: list(v) for k, v in ST.POLICY.items()},
           "acts": [[a, sc, kd, list(pol), ch] for a, sc, kd, pol, ch in ST.ACTS], "kinds": dict(ST.KINDS),
           "lock_classes": {k: [v[0], list(ST.LOCK_FAMILY[k]) if k in ST.LOCK_FAMILY else None] for k, v in sorted(ST.LOCK_TABLE.items())},
           "lock_reason": "community_locked", "election_window_secs": ST.BALLOT_WINDOW_SECS, "grace_secs_default": ST.GRACE_SECS_DEFAULT}
    return {"about": "the ruled election close (check_election_close.py): per case the ask's standing and the "
                     "seating's election closed for the reader, the key view read over the seat and key rows where "
                     "the case has keys", "law": law, "cases": cases}


# ---- key_end: every generated world at every instant ----------------------------------------------------------------
def target_assent_cases():
    """check_target_assent.py's cases, each stating its policy cell (`target_voice`): the quorum path's standing, the window
    twin's outcome under the table the cell gives, and the live keys after a proposer's own withdrawal."""
    import check_target_assent as TA
    import window as WN
    kp = key_person_cases()
    cases = []
    for name, cell, kind, rows, row, want in TA.fx_cases():
        refs = {}
        cases.append({"name": name, "cell": cell, "kind": kind, "rows": with_refs(rows, refs), "refs": refs, "row": row,
                      "want": want})
    tables = {c: {TA.POL: dict(enc(TA.built(c)), secs=WN.secs(TA.POL))} for c in ("no", "assent")}
    return {"law": kp["law"], "windows": kp["landed_windows"], "tables": tables, "cases": cases}


def lone_silence_cases():
    """check_lone_silence.py's cases: a lone removal's outcome under the window rule, the held row citing the rows of the
    target it holds (`cites`, wire refs.also.cites); the law and the window tables are key_person's."""
    import check_lone_silence as LS
    import window as WN
    kp = key_person_cases()
    cases = []
    for name, rows, want, *pid in LS.CASES:
        refs = {}
        assert LS.outcome(rows, *pid) == want, name
        cases.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "opener": pid[0] if pid else "op", "outcome": want})
    return {"law": kp["law"], "windows": kp["landed_windows"], "window_cases": cases}


 
def seat_law_json():
    """The seat law and the window tables a fixture of a window or a roster world carries (what key_person_cases carries, with no
    case of key_person read)."""
    import seat as ST
    import window as WN
    law = {"duties": list(ST.DUTIES), "holds": enc(ST.HOLDS), "confers": enc(ST.CONFERS), "ends": enc(ST.ENDS),
           "lock": ST.LAW_LOCK[-1], "early_close": ST.LAW_EARLY[-1], "duty_adult": ST.LAW_ADULT[-1], "final": list(ST.FINAL), "roster_seats": list(ST.ROSTER_SEATS), "depth": ST.DEPTH,
           "removal_floor": ST.REMOVAL_FLOOR,
           "policy": {k: list(v) for k, v in ST.POLICY.items()},
           "acts": [[a, sc, kd, list(pol), ch] for a, sc, kd, pol, ch in ST.ACTS], "kinds": dict(ST.KINDS),
           "lock_classes": {k: [v[0], list(ST.LOCK_FAMILY[k]) if k in ST.LOCK_FAMILY else None] for k, v in sorted(ST.LOCK_TABLE.items())},
           "lock_reason": "community_locked", "election_window_secs": ST.BALLOT_WINDOW_SECS, "grace_secs_default": ST.GRACE_SECS_DEFAULT}
    return {"law": law, "landed_windows": {k: dict(enc(v), secs=WN.secs(k)) for k, v in WN.WINDOWS.items()}}


def device_list_cases():
    """check_device_list.py's worlds: which rows of a person's device list a peer is owed (seat.device_list_owed). Each world
    gives the rows (the received ones among them), the person, and the ids owed."""
    import check_device_list as DL
    import check_key_person as KPC
    KPC.apply_one_head()   # the expectations the one-head reading sets (2026-12-18), as the check's main does
    import window as WN
    import seat as ST
    kp = seat_law_json()
    out = []

    def with_secs(rows):
        by = {r["id"]: r for r in rows}
        return [dict(r, window_secs=WN.secs(by[r["of"]]["window"])) if r["kind"] == "landing" and by.get(r.get("of"), {}).get("window") in WN.SELF_ROSTER_WINDOWS
                else r for r in rows]
    worlds = [(n, rows, received) for n, rows, received, _m, _n in DL.WORLDS] + [("cited private row", DL.CITED, [DL.note("nc", "k1", ("L",))])]
    for name, rows, received in worlds:
        allr = rows + received
        S = DL.world(allr)
        owed = sorted(ST.device_list_owed(S, "g1", [r["id"] for r in received]))
        refs = {}
        out.append({"name": name, "rows": with_refs(with_secs(allr), refs), "refs": refs, "person": "g1",
                    "received": [r["id"] for r in received], "owed": owed})
    return {"law": kp["law"], "windows": kp["landed_windows"], "cases": out}


def agent_deputy_cases():
    """check_agent_deputy.py's cases: an agent's key as a moderator's deputy, in an ordinary, a private and a public room."""
    import check_agent_deputy as AD
    assert not AD.consent_problems()
    out = AD.fixture(with_refs)
    out.update(seat_law_json())
    return out


def agent_keys_cases():
    """check_agent_keys_seat.py's cases (whose a row of an added key is, and which keys count as the agent at it) and check_agent_keys_rooms.py's (an added
    key in a duty seat, an acceptance, a removal, a count and a deputy's act), as rows the crate reads."""
    import check_agent_keys_seat as AKS
    import check_agent_keys_rooms as AKR
    import check_agent_owner_row as AOR
    out = {"source": "models/causal_kernel/check_agent_keys_seat.py, check_agent_keys_rooms.py and check_agent_owner_row.py",
           "flat": AKS.fixture(with_refs)["cases"], "rooms": AKR.fixture(with_refs)["cases"], "owner_rows": AOR.fixture(with_refs)["cases"]}
    out.update(seat_law_json())
    return out


def agent_holder_cases():
    """check_agent_holder.py's cases: an agent's key as a holder of a duty seat, in an ordinary, a private and a public room."""
    import check_agent_holder as AH
    out = AH.fixture(with_refs)
    out.update(seat_law_json())
    return out


def reader_keys_cases():
    """check_reader_keys.py's cases: which keys are a person's, read for a reader (seat.person_keys with `reader`)."""
    import check_reader_keys as RK
    out = RK.fixture(with_refs)
    out.update(seat_law_json())
    return out


def author_device_cases():
    """check_author_device.py's worlds: a landing by the author's second device, with and without the link held."""
    import check_author_device as AD
    import window as WN
    kp = key_person_cases()
    out = []
    for name, rows, outcome, in_force in (("no link held", AD.BASE, "stands", True), ("the link held", AD.BASE + AD.LINK, "contested", False)):
        refs = {}
        out.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "opener": "p", "landing": "L",
                    "outcome": outcome, "in_force": in_force})
    return {"law": kp["law"], "windows": {"moderation_overturn": dict(enc(WN.WINDOWS["moderation_overturn"]), secs=WN.secs("moderation_overturn"))},
            "cases": out}


def next_names_cases():
    """check_next_names.py's worlds: the rows the next change of a device list must name (seat.next_change_names): the heads
    and the cites, for an addition and, in the D14b worlds, for a removal of the keys named."""
    import check_next_names as NN
    import seat as ST
    kp = seat_law_json()
    out = []
    for name, rows, person, build in NN.worlds():
        S = build(rows)
        refs = {}
        heads, cites = ST.next_change_names(S, "S")
        out.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "obj": "S", "removing": [], "own": None, "heads": heads,
                    "cites": cites})
    for name, rows, removing, heads, cites in NN.D14B:
        refs = {}
        assert ST.next_change_names(NN.world(rows), "S", removing) == (heads, cites), name
        out.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "obj": "S", "removing": list(removing), "own": None,
                    "heads": heads, "cites": cites})
        # a list with a second first record (`R`) is asked by that record too, and names the same rows (KEY_KIND.md 5d): whichever
        # of the two is the list's head, one of the two asks is by the record that is not
        if any(r["id"] == "R" for r in rows):
            refs = {}
            assert ST.next_change_names(NN.world(rows), "R", removing) == (heads, cites), name
            out.append({"name": name + " (asked by the other first record)", "rows": with_refs(rows, refs), "refs": refs, "obj": "R",
                        "removing": list(removing), "own": None, "heads": heads, "cites": cites})
    for name, rows, removing, own, heads, cites, _after in NN.OWN:
        refs = {}
        assert ST.next_change_names(NN.world(rows), "S", removing, own) == (heads, cites), name
        out.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "obj": "S", "removing": list(removing), "own": own,
                    "heads": heads, "cites": cites})
    return {"law": kp["law"], "windows": kp["landed_windows"], "cases": out}


def removal_audience_cases():
    """check_removal_audience.py's cases: who a self roster's removal is owed to (audience.audiences, owed_over)."""
    import check_removal_audience as RA
    out = RA.fixture(with_refs)
    out["law"] = key_person_cases()["law"]
    return out


def key_person_cases():
    """check_key_person.py's cases: a key's person at a row (seat.person_of), each with the seat law it is read under."""
    import seat as ST
    import check_key_person as KP
    KP.apply_one_head()   # the expectations the one-head reading sets (2026-12-18), as the check's main does
    import check_named_rows      # appends its worlds to KP.PERSON_KEYS_CASES (rows as the wire carries them)
    out = []
    for name, rows, k, person in KP.CASES:
        refs = {}
        out.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "key": k, "person": person})
    # M10.5, M10.6: the party of an AUTHORED row (seat.author_person_at), each case's row asked at and its signer
    author = []
    for name, rows, rid, k, person in KP.AUTHOR_CASES:
        refs = {}
        author.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "row": rid, "key": k, "person": person})
    # the rows a removal names but the reader does not hold are not waited for (check_named_rows.py): the held ones
    import check_named_rows as NR
    for name, rows, rid, k, person in NR.CASES:
        if person == "absent":
            continue
        refs = {}
        author.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "row": rid, "key": k, "person": person})
    revoker = []
    for name, rows, rid, k, person in KP.REVOKER_CASES:
        refs = {}
        revoker.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "row": rid, "key": k, "person": person})
    statements = []
    for name, rows, rid, kid, iss, own, want in KP.SV_CASES:      # SV: what a statement speaks for (seat.statement_voice)
        refs = {}
        statements.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "row": rid, "kid": kid, "iss": iss,
                           "own_row": own, "tag": want[0], "party": want[1]})
    # a landed lone-path eviction read by every reading of a roster's ends, each under the window rule (the rows' landing)
    landed = []

    def with_secs(rows, name=""):
        """The landing rows state the window's real length (`window_secs`: the adapter's `spans_window`), except in a case
        whose adapter states none (the crate then reads the day from the count)."""
        if "(the adapter states no length)" in name:
            return rows
        by = {r["id"]: r for r in rows}
        return [dict(r, window_secs=KP.WN.secs(by[r["of"]]["window"])) if r["kind"] == "landing" and by.get(r.get("of"), {}).get("window") in KP.WN.SELF_ROSTER_WINDOWS
                else r for r in rows]
    for c in KP.LANDED_FX:
        name, rows, read, rid, key, iss, own, want = c
        refs = {}
        assert KP.landed_fx(c) == want, name
        landed.append({"name": name, "rows": with_refs(with_secs(rows, name), refs), "refs": refs, "read": read, "row": rid, "key": key,
                       "iss": iss, "own_row": own, "want": list(want) if isinstance(want, tuple) else want})
    for name, evict, rows in KP.landed_worlds():        # every small world of a lone-path window: the person's keys
        refs = {}
        keys, _ = KP.landed_world_read(evict, rows)
        landed.append({"name": name, "rows": with_refs(with_secs(rows), refs), "refs": refs, "read": "person_keys", "row": None,
                       "key": "g1", "iss": None, "own_row": False, "want": keys})
    counts = []
    for name, rows, rid, concludes in KP.COUNT_CASES:
        refs = {}
        counts.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "row": rid, "concludes": concludes})
    law = {"duties": list(ST.DUTIES), "holds": enc(ST.HOLDS), "confers": enc(ST.CONFERS), "ends": enc(ST.ENDS),
           "lock": ST.LAW_LOCK[-1], "early_close": ST.LAW_EARLY[-1], "duty_adult": ST.LAW_ADULT[-1], "final": list(ST.FINAL), "roster_seats": list(ST.ROSTER_SEATS), "depth": ST.DEPTH,
           "removal_floor": ST.REMOVAL_FLOOR,
           "policy": {k: list(v) for k, v in ST.POLICY.items()},
           "acts": [[a, sc, kd, list(pol), ch] for a, sc, kd, pol, ch in ST.ACTS], "kinds": dict(ST.KINDS),
           "lock_classes": {k: [v[0], list(ST.LOCK_FAMILY[k]) if k in ST.LOCK_FAMILY else None] for k, v in sorted(ST.LOCK_TABLE.items())},
           "lock_reason": "community_locked", "election_window_secs": ST.BALLOT_WINDOW_SECS, "grace_secs_default": ST.GRACE_SECS_DEFAULT}
    # the opener's own withdrawal (r78k, latent): a table entry of the case's own, its rows and the outcome
    import window as WN
    WN.WINDOWS[KP.LATENT] = KP.LATENT_SPEC
    try:
        windows = {KP.LATENT: dict(enc(KP.LATENT_SPEC), secs=WN.secs(KP.LATENT))}
    finally:
        WN.WINDOWS.pop(KP.LATENT, None)
    wcases = []
    for name, rows, outcome in KP.LATENT_CASES:
        refs = {}
        assert KP.latent_outcome(rows) == outcome
        wcases.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "opener": "op", "outcome": outcome})
    # the keys a row reaches (persist): a person's live keys and an owner's nodes, over the concluded set
    pkeys = []
    for name, rows, k, keys in KP.PERSON_KEYS_CASES:
        refs = {}
        pkeys.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "person": k, "keys": keys})
    # 0.6.12 (CC 3.3.6.4): a self roster's answers: the person's live keys read over the answers, and a proposal's
    # standing at the current reading (quorum_standing: landed / refused / open / nochange)
    for name, rows, k, keys in KP.ANSWER_KEYS_CASES:
        refs = {}
        pkeys.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "person": k, "keys": keys})
    answers = []
    for name, rows, rid, want in KP.ANSWER_CASES:
        refs = {}
        assert KP.stand_of(KP.answer_state(rows), rid) == want, name
        answers.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "row": rid, "standing": want})
    nodes = []
    for name, rows, k, ns in KP.NODES_CASES:
        refs = {}
        nodes.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "owner": k, "nodes": ns})
    # a node's reception (audience.receives): each world's rows, and for each key as a node the keys k with the node in
    # owner_self(k) (the composition, which check_key_person.py holds receives to); the cases name one audience each
    receives = []
    for name, rows in KP.RCV_WORLDS:
        refs = {}
        comp, got = KP.rcv_table(rows)
        assert comp == got, name
        receives.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "receives": comp})
    rcases = []
    for name, w, ks, node, want in KP.RCV_CASES:
        assert KP.rcv_case((name, w, ks, node, want)) == want, name
        rcases.append({"name": name, "world": w, "audience": ks, "node": node, "receives": want})
    # K1 on the person line: each case's rows, its reader, and the key view as a table of the (row, key) signatures it
    # does not count (null: no key view passed)
    kv_line = []
    for name, rows, rd, rid, want, kv in KP.KV_LINE_CASES:
        refs = {}
        kv_line.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "reader": rd, "row": rid,
                        "concludes": want,
                        "uncounted": None if kv is None else [list(x) for x in KP._KV_UNCOUNTED]})
    return {"law": law, "cases": out, "author": author, "revoker": revoker, "counts": counts, "statements": statements, "landed": landed, "landed_windows": {k: dict(enc(v), secs=WN.secs(k)) for k, v in WN.WINDOWS.items()}, "windows": windows, "window_cases": wcases,
            "line_key_view": kv_line,
            "person_keys": pkeys, "answers": answers, "nodes_of": nodes, "receives": receives,
            "receives_cases": rcases}


def key_end_cases():
    import check_key_end as CKE
    KE = CKE.KE
    worlds, pool, at = [], [], {}

    def ref(r):
        k = json.dumps(row_enc(r), sort_keys=True)
        if k not in at:
            at[k] = len(pool); pool.append(row_enc(r))
        return at[k]
    for args, rows in itertools.chain(CKE.worlds(), ((None, rows) for _, rows in CKE.BOUNDARY)):
        S = KE.state(rows)
        ans = []
        for now in CKE.NOWS:
            a = KE.answers(S, now, CKE.KEYS, CKE.PARTIES, CKE.SUBJECTS)
            assert all(c == bool(S.C.get(i)) for i, c, _ in a["rows"])        # "rows" repeats c; keep the retained ids
            ans.append({"live": "".join(sorted(a["live"])), "ended": "".join(sorted(a["ended"])),
                        "succ": [[k, s] for k, s in a["succ"] if s is not None],
                        "reach": [[p, "".join(sorted(r))] for p, r in a["reach"]],
                        "score": [[x, "".join(sorted(v))] for x, v in a["score"]],
                        "ret": sorted(i for i, _, _ in a["rows"]), "bytes": sorted(a["bytes"])})
        worlds.append({"rows": [ref(r) for r in rows], "kept": [r["id"] for r in S.rows],
                       "c": [S.C[r["id"]] for r in S.rows], "a": ans})
    # the stub pin (K14): the counted statements as stubs keeping only id, signer, names and at (kind `stub`, which
    # concludes as it did), and every counts_by answer over the full rows
    rows = [CKE.pX, KE.rec("pK", "K", 0, 9), KE.rec("pF", "F", 0, 9), KE.att("a0", "K", 2, "pK", about="X"),
            KE.att("a1", "K", 4, "pK", about="X"), KE.att("f1", "F", 5, "pF", about="Y", names=("a1",)),
            KE.revoke("vK", "K", 3, names=("a0",)), KE.rec("qF", "F2", 6, 9, names=("pF",), succ_of="F", at_old=6, typ="node")]
    S = KE.state(rows)
    assert all(S.C.get(r["id"]) for r in rows if r["kind"] == "att")
    stubs = [{"id": r["id"], "kind": "stub", "signer": r["signer"], "names": r["names"], "at": r["at"], "family": "stub"}
             if r["kind"] == "att" else r for r in rows]
    pin = {"rows": [row_enc(r) for r in rows], "stubs": [row_enc(r) for r in stubs],
           "answers": [[r["id"], k, KE.counts_by(S, r["id"], k)] for r in rows for k in ("K", "F", "X")]}
    return {"ceil": KE.CEIL, "keys": list(CKE.KEYS), "parties": list(CKE.PARTIES), "subjects": list(CKE.SUBJECTS),
            "nows": list(CKE.NOWS), "required": sorted(KE.END_REQUIRED), "forbidden": sorted(KE.END_FORBIDDEN),
            "pool": pool, "worlds": worlds, "pin": pin,
            "first_key": [{"name": n, "rows": [row_enc(r) for r in rows], "key": k, "roster": list(ro), "want": w}
                          for n, rows, k, ro, w in CKE.FK],
            "successor": [{"name": n, "rows": [row_enc(r) for r in rows], "key": k, "roster": list(ro), "want": w, "ends": e}
                          for n, rows, k, ro, w, e in CKE.SUCC]}


def undecided_cases(AC):
    out = []
    for name, rows, rid, want in AC.UNDECIDED:
        refs = {}
        out.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "row": rid, "reason": want})
    return out


def infra_live_cases(AC):
    out = []
    for name, rows, obj, at, want in AC.INFRA_LIVE:
        refs = {}
        out.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "obj": obj, "at": at,
                    "live": want if want is None or want == "live" else {"active": want[1], "m": want[2]}})
    return out


def group_of_cases(AC):
    out = []
    for name, rows, ref, want in AC.GROUP_OF:
        refs = {}
        gid = ref[1] if ref[0] == "id" else next((r.get("group") for r in rows if r["id"] == ref[1]), None)
        out.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "ref": ref[0],
                    "id": gid if ref[0] != "head" else ref[1],
                    "group": {"rivals": list(want[1])} if isinstance(want, tuple) else want})
    return out


def dissolved_cases(AC):
    out = []
    for name, rows, want in AC.DISSOLVED:
        refs = {}
        out.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "obj": AC.OBJ, "dissolved": want})
    return out


# ---- resignation: the wrap set over every set of check_resignation.py's rows ---------------------------------------
def resignation_cases():
    """check_resignation.py: who may read the room (the wrap set: Seats.holders over the fold, less the held ends of a
    seat), the whole roster and the dissolution, for each hand-written case and every set of rows the check reads, in
    its two rooms: `member` (a community; the roster) and `holder` (an accord's holders, no roster seat)."""
    import seat as ST
    import check_resignation as RS
    out = []
    for room in RS.ROOMS:
        RS.use(room)

        def one(name, rows):
            S = RS.state(rows)
            Q = ST.Seats(S)
            refs = {}
            out.append({"room": room, "scope": RS.SC, "name": name, "rows": with_refs(rows, refs), "refs": refs,
                        "c": [S.C[r["id"]] for r in S.rows], "wrap": sorted(RS.wrap(S)),
                        "roster": sorted(Q.roster(RS.OBJ)), "dissolved": Q.dissolved(RS.OBJ)})
        for name, rows, *_ in RS.CASES:
            one(name, rows)
        for rows in RS.sets():
            one("rows " + " ".join(r["id"] for r in rows), rows)
    RS.use("member")
    return {"obj": RS.OBJ, "cases": out}


def audience_cases():
    """check_audience.py's fixture, with the seat-model rows its persons are read over (`persons_world`), so the crate
    builds its PersonsOf from seat::Persons::voice and seat::person_keys over the same rows."""
    import check_audience as AUC
    fx = AUC.fixture()
    refs = {}
    fx["persons_world"] = {"rows": with_refs(AUC.persons_rows(), refs), "refs": refs}
    return fx


def root_placement_cases():
    """check_root_placement.py's fixture: `audience::placement_of` over every case of the rule and over the rows of
    RootPlacement's worlds (each row's genesis input and answer), and `audience::place` over a row stating none."""
    import check_root_placement as RPC
    return RPC.fixture()


def acts_cases():
    """check_acts.py: the act each counted row is (seat.act_of) and the policy rows each act may take (seat.policy_for),
    with the acts table and the kinds table they read."""
    import seat as ST
    import check_acts as AC
    cases = []
    for name, rows, rid, want in AC.CASES:
        refs = {}
        cases.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "row": rid,
                      "act": list(want) if want else None})
    queries = [{"ask": list(q), "policies": list(w[0]) if w else None, "choice": w[1] if w else None} for q, w in AC.QUERIES]
    conclude = []
    for name, rows, rid, wb, wu in AC.CONCLUDE:
        refs = {}
        conclude.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "row": rid, "bound": wb, "unbound": wu})
    # read with a law whose community_remove floor cell is missing (removal_floor 0): the text's floor of two stands
    for name, rows, rid, wb, wu in AC.CONCLUDE_FLOOR0:
        refs = {}
        conclude.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "row": rid, "bound": wb, "unbound": wu,
                         "removal_floor": 0})
    return {"acts": [[a, sc, kd, list(pol), ch] for a, sc, kd, pol, ch in ST.ACTS], "kinds": dict(ST.KINDS),
            "roster_seats": list(ST.ROSTER_SEATS), "duties": list(ST.DUTIES), "cases": cases, "queries": queries,
            "conclude": conclude, "protocol_kinds": list(ST.PROTOCOL_KINDS),
            "protocol_words": [[w, list(ST.protocol_rule(w)) if ST.protocol_rule(w) else None] for w, _ in AC.PROTOCOL_WORDS],
            "infrastructure_words": [[w, list(ST.infrastructure_rule(w)) if ST.infrastructure_rule(w) else None]
                                     for w, _ in AC.INFRA_WORDS],
            "undecided": undecided_cases(AC),
            "infra_live": infra_live_cases(AC),
            "group_of": group_of_cases(AC),
            "dissolved": dissolved_cases(AC)}


# ---- policy_spec: a window's table from its policy row ------------------------------------------------------------
def policy_spec_cases():
    import window as WN
    import check_policy_spec as PS
    pol = WN.policy_table()
    fams = {f["family"]: f for f in pol["families"]}
    cut = lambda t: {"min_count": t["min_count"], "window_classes": t["window_classes"]}
    within = lambda f: "within_k" if f["base"] == "active" and f["stated_census"] is None else None

    def case(name, row, table, active, seat):
        e = {"name": name, "row": row, "table": cut(table), "active": enc(active), "seat": seat, "spec": None,
             "refusals": None}
        try:
            e["spec"] = enc(WN.spec_from_policy(row, table, active, seat))
        except WN.PolicyRefusal as x:
            e["refusals"] = [list(r) for r in x.reasons]
        return e
    out = []
    for f in pol["families"]:
        out.append(case(f["family"], f, pol, within(f), PS.seat_of(f)))
    for fam in ("self_roster_add", "self_roster_evict"):
        out.append(case("%s, the seat key" % fam, fams[fam], pol, None, "key"))
        out.append(case("%s, no seat" % fam, fams[fam], pol, None, None))
        out.append(case("%s, a seat outside the count set" % fam, fams[fam], pol, None, "member"))
    for fam in ("default_content", "default_standing", "default_irreversible"):
        base = PS.plant_base(fam)
        out.append(case("%s, its opener as member" % fam, base, pol, "within_k", None))
        for n in (20, 5, 2 ** 32 + 13):
            out.append(case("%s, its opener as member, census %d" % (fam, n), base, pol, ("census", n), None))
        out.append(case("%s, its opener as member, no active" % fam, base, pol, None, None))
    out.append(case("community_invite, an active stated", fams["community_invite"], pol, ("census", 20), None))
    out.append(case("community_invite, a seat", fams["community_invite"], pol, None, "member"))
    for name, fam, cells, _ in PS.PARITY:
        row = PS.parity_row(fam, cells)
        out.append(case(name, row, pol, within(row), PS.seat_of(row)))
    for cell, fam, v, *act in PS.PLANTS:
        a = act[0] if act else None
        name = "plant %s = %s" % (cell, json.dumps(v))
        if fam is None:
            t = PS._set(pol, cell, v)
            for f in pol["families"]:
                out.append(case("%s: %s" % (name, f["family"]), f, t, within(f), PS.seat_of(f)))
        else:
            row = PS._set(PS.plant_base(fam), cell, v)
            out.append(case("%s: %s" % (name, fam), row, pol, a if a is not None else within(row), PS.seat_of(row)))
    return {"source": "data/governance_policy.json (CIRISConstitution manifests/governance_policy.json)",
            "policy_sha256": pol["_meta"]["policy_sha256"], "cases": out}


# ---- law_tables: the seat law's table cells from the acts and policy tables -----------------------------------------
# a plant shows nothing over tables the kernel refuses: the vendored tables themselves must give a law (law_tables_cases)
LAW_PLANTS = (
    # (table, row match, cell, new value): what the tables give must change
    ("acts", 0, "act", "admitt"),
    ("acts", 0, "scope", "membership"),
    ("acts", 0, "community_kind", "room"),
    ("acts", 0, "choice", "chosen"),
    ("acts", 0, "policy", "cosigned_act|community_invitation"),
    ("acts", 0, "policy", "community_invite"),
    ("acts", "dup", None, None),
    ("policy", "self_roster_add", "enact_rule", {"kind": "fraction", "num": 2, "den": 3}),
    ("policy", "community_invite", "enact_rule", {"kind": "fraction", "num": 1, "den": 2}),
    ("policy", "accord_majority", "enact_rule", {"kind": "one_of_n"}),
    ("policy", "accord_halt", "cancel_rule", {"kind": "none"}),
    ("policy", "cosigned_act", "enact_rule", {"kind": "ranked_irv", "choices": 3}),
    ("policy", "moderator_election", "enact_rule", {"kind": "strict_majority"}),
    ("policy", "moderator_recall", "floor_rule", {"kind": "voices", "count": 3}),
    ("policy", "moderator_recall", "floor_rule", {"kind": "none"}),
    ("policy", "moderator_recall", "enact_rule", {"kind": "fraction", "num": 3, "den": 4}),
    ("policy", "community_remove", "floor_rule", {"kind": "voices", "count": 3}),
    ("policy", "community_remove", "floor_rule", {"kind": "none"}),
    ("policy", "duty_confer", "family", "duty_conferral"),
    ("protocols", "majority", "rule", "more_than_half"),
    ("protocols", "unanimous", "rule", "strict_majority"),
    ("protocols", "quorum:{m}/{n}", "kind", "threshold:{m}/{n}"),
)


def law_tables_cases():
    import copy
    import seat as ST
    pol = json.load(open(os.path.join(ROOT, "data", "governance_policy.json"), encoding="utf-8"))
    acts = ST.acts_rows(os.path.join(ROOT, "data", "governance_policy_acts.tsv"))
    protos = lambda p: [{"kind": k["kind"], "rule": k["rule"]} for k in p["protocols"]["kinds"]]

    def case(name, acts, pol):
        e = {"name": name, "acts": acts, "families": pol["families"], "protocols": protos(pol), "law": None, "refusals": None}
        try:
            L = ST.law_from_tables(acts, pol)
            e["law"] = {"policy": {k: list(v) for k, v in L["policy"].items()},
                        "acts": [[a, sc, kd, list(ps), ch] for a, sc, kd, ps, ch in L["acts"]],
                        "removal_floor": L["removal_floor"]}
        except ST.LawRefusal as x:
            e["refusals"] = [list(r) for r in x.reasons]
        return e
    out = [case("data/ (the vendored tables)", acts, pol)]
    if out[0]["law"] is None:
        raise SystemExit("the vendored tables give no law: %s" % out[0]["refusals"])
    for table, at, cell, v in LAW_PLANTS:
        a, p = copy.deepcopy(acts), copy.deepcopy(pol)
        if table == "acts" and at == "dup":
            a.append(dict(a[0]))
        elif table == "acts":
            a[at][cell] = v
        elif table == "policy":
            next(f for f in p["families"] if f["family"] == at)[cell] = v
        else:
            next(k for k in p["protocols"]["kinds"] if k["kind"] == at)[cell] = v
        e = case("plant %s %s %s = %s" % (table, at, cell, json.dumps(v)), a, p)
        if (e["law"], e["refusals"]) == (out[0]["law"], out[0]["refusals"]):
            raise SystemExit("law plant not caught: %s" % e["name"])
        out.append(e)
    return {"source": "data/governance_policy_acts.tsv and data/governance_policy.json", "cases": out}


# ---- window_bound: an opener's table through the act binding ------------------------------------------------------
def window_bound_cases():
    import seat as ST
    import check_policy_spec as PS
    with ST.binding(True):
        law = {"duties": list(ST.DUTIES), "holds": enc(ST.HOLDS), "confers": enc(ST.CONFERS), "ends": enc(ST.ENDS),
               "lock": ST.LAW_LOCK[-1], "early_close": ST.LAW_EARLY[-1], "duty_adult": ST.LAW_ADULT[-1], "final": list(ST.FINAL), "roster_seats": list(ST.ROSTER_SEATS), "depth": ST.DEPTH,
               "removal_floor": ST.REMOVAL_FLOOR, "policy": {k: list(v) for k, v in ST.POLICY.items()},
               "acts": [[a, sc, kd, list(pol), ch] for a, sc, kd, pol, ch in ST.ACTS], "kinds": dict(ST.KINDS),
           "lock_classes": {k: [v[0], list(ST.LOCK_FAMILY[k]) if k in ST.LOCK_FAMILY else None] for k, v in sorted(ST.LOCK_TABLE.items())},
           "lock_reason": "community_locked", "election_window_secs": ST.BALLOT_WINDOW_SECS, "grace_secs_default": ST.GRACE_SECS_DEFAULT}
        cases = []
        for name, rows, _, _ in PS.bound_cases():
            c, o = PS.run_bound(rows)
            refs = {}
            cases.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "c": [c[r["id"]] for r in rows if r["id"] in c],
                          "kept": [i for i in c], "outcome": o})
        # a wait on the bound path: a stalled infrastructure room's recovery widening (an offer) that opens a window,
        # under a law that binds no act (its table by name): the seat rule waits on the grant it names (B1), with no
        # trust root read, and the window rule passes the wait on (check_acts: undecided, stalled_recovery_needs_bundle)
        import check_acts as AC
        wrows = [AC.GI, AC.W3, dict(AC.RECOVER(heads=("g",), cites=("w3",)), window="stall")]
        S = CK.concluded(CK.kept(list(wrows)), ST.seat_rule)
        refs = {}
        wait = {"rows": with_refs(wrows, refs), "refs": refs, "row": "rv", "wait_on": "B1", "concluded": bool(S.C["rv"]),
                "window": "stall", "spec": {"counted": "founder", "concluder": "founder", "opener_says": None, "at_once": [],
                                            "silent": None, "at_close": [], "default": "refused", "target_votes": False,
                                            "secs": 1}}
    return {"law": law, "families": PS.POL["families"],
            "table": {"min_count": PS.POL["min_count"], "window_classes": PS.POL["window_classes"]}, "cases": cases,
            "wait": wait}


def owner_lane_cases():
    """check_owner_lane.py's cases (kernel 0.6, lane A): the owner binding row, an owner's conferral of a scope, the
    members at a row's own head, a seat under an authored conferral, live holders, a key record's life."""
    import check_owner_lane as OL
    assert not OL.problems()
    out = OL.fixture(with_refs, None)
    out["law"] = key_person_cases()["law"]
    return out


def key_grant_cases():
    """check_key_grant.py's cases (kernel 0.9.0, CC 3.3.2): does a key grant conclude, the signer's own end by the end rule, a
    forward, and the seat lane's out-of-force read."""
    import check_key_grant as KGC
    assert not KGC.problems_of_cases()
    out = KGC.fixture(with_refs)
    out["law"] = key_person_cases()["law"]
    return out


def key_grant_heads_cases():
    """check_key_grant.py's several-heads cases (CC 2.7.8, CC 3.3.2): a key grant that names several roster heads is read at their fold:
    the legs read at the fold of the tips named, a tip left out, a tip not held, a forward, a device of the minter's person, and the seat
    lane's read of a removal left out. tests/key_grant_heads.rs replays them in several arrival orders."""
    import check_key_grant as KGC
    assert not KGC.head_problems() and not KGC.union_problems()
    out = KGC.heads_fixture(with_refs)
    out["law"] = key_person_cases()["law"]
    return out


def regime_cases():
    """check_regime.py's cases (CC 2.7.8): tips compared by the protocol, the entrenched flag, the record's policy and membership in force at
    each; a member the host does not read; two tips under one version. tests/regime.rs reads the roster at a row naming the tips."""
    import check_regime as RGC
    assert not RGC.problems()
    out = RGC.fixture(with_refs)
    out["law"] = key_person_cases()["law"]
    return out


def mls_cases():
    """check_mls.py's cases (CC 5.1, CC 5.4.4): the leaves at a roster head, the live vouches of a device, the delta."""
    import check_mls as MLC
    assert not MLC.problems()
    out = MLC.fixture(with_refs)
    out["law"] = key_person_cases()["law"]
    return out


def mls_commit_cases():
    """check_commit.py's cases (kernel 0.6.11): the heads of a group's Commits, whether a Commit stands, its delta, a
    KeyPackage spent."""
    import check_commit as MCC
    assert not MCC.problems()
    out = MCC.fixture(with_refs)
    out["law"] = key_person_cases()["law"]
    return out


def mls_m2_cases():
    """check_commit.py Part 6's cases (kernel 0.6.19): a room's MLS group and suite change: whether a Commit stands on its
    `mls`, the heads, a KeyPackage spent, a Welcome counted. A `call` is the 64 hex digits of its 32 bytes."""
    import check_commit as MCC
    assert not MCC.m2_problems()
    out = MCC.fixture_m2(with_refs)
    out["law"] = key_person_cases()["law"]
    return out


def mls_m11_cases():
    """check_commit.py Part 7's cases (kernel 0.6.21): a vouch's end binds only the Commits it is in the past of (M11''), a
    last-resort KeyPackage is not spent (M12)."""
    import check_commit as MCC
    assert not MCC.m11_problems()
    out = MCC.fixture_m11(with_refs)
    out["law"] = key_person_cases()["law"]
    return out


def mls_m13_cases():
    """check_commit.py Part 8's cases (kernel 0.6.21): a joiner reads from its Welcome's Commit (M13): welcome_counts with no
    ancestry, the starts, `branch_standing_from`, `commit_head_from`, `commit_delta_from`; `me` is a list of device keys."""
    import check_commit as MCC
    assert not MCC.m13_problems()
    assert not MCC.da_problems()
    import mls_ended
    out = MCC.fixture_m13(with_refs, mls_ended)
    out["law"] = key_person_cases()["law"]
    return out


def mls_ended_cases():
    """check_mls_ended.py's cases (kernel 0.17.0, MLS_ENDED_LEAF.md): a Commit of a leaf that has ended. Per Commit its verdict; the head, the tips of
    the lines that wait with their ends, the reader's starts, what each KeyPackage is spent by."""
    import check_mls_ended as MCE
    assert not MCE.over_rows()
    return {"cases": MCE.fixture(with_refs), "law": key_person_cases()["law"]}


def mls_door_cases():
    """check_mls_door.py's cases (MLS_DOOR.md, EDGE_PATH.md row G2): the door of a leaf, of a Commit message, a device's duty and a committer's duty."""
    import check_mls_door as MCD
    assert not MCD.over_cases()
    out = MCD.fixture(with_refs)
    out["law"] = key_person_cases()["law"]
    return out


def window_person_cases():
    """check_window_person.py's cases: a finished decision read over persons, a device's later removal read at the past of
    the row its voice is on (the link from device to person is read from every row held)."""
    import check_window_person as WPC
    import window as WN
    out = {"law": key_person_cases()["law"], "cases": []}
    # the table of every window an opener of these cases names (a case whose window has no table here is read by the crate as no window at all)
    named = {r["window"] for _n, rows, _w in WPC.CASES for r in rows if r.get("window")} | {"moderation_fallback", "halt_fuse"}
    out["windows"] = {n: dict(enc(WN.WINDOWS[n]), secs=WN.secs(n)) for n in sorted(named)}
    for name, rows, want in WPC.CASES:
        allrows = WPC.ROOT + rows
        refs = {}
        out["cases"].append({"name": name, "rows": with_refs(allrows, refs), "refs": refs, "opener": "pz", "want": want})
    # the ballots that stand, each taken back by its person from any live device (window.unwithdrawn; window::unwithdrawn_in)
    import check_key_in_room as KIR
    out["standing"] = []
    for who in (None, "m1", "m1b", "AG", "m2"):
        rows = KIR.ballots(who)
        S, _ = KIR.read(rows)
        votes = [q for q in S.Cs if q["kind"] == "answer" and q.get("of") == "pz"]
        refs = {}
        out["standing"].append({"name": "m1's ballot taken back by %s" % who, "rows": with_refs(rows, refs), "refs": refs, "opener": "pz",
                                "want": sorted(a["id"] for a in WN.unwithdrawn(WN.WINDOWS["moderation_fallback"], votes, list(S.Cs)))})
    return out


def family_lone_admit_cases():
    """check_family_lone_admit.py's cases: a family's lone admission of a member by its window (CC 3.3.4), the answer for
    each proposal and the members afterwards, at a reader that holds every row."""
    import check_family_lone_admit as FL
    out = FL.fixture(with_refs)
    # the law the cases are read under (the acts table lists `family_lone_admit` for `admit member family`), instants in seconds
    out["law"] = seat_law_json()["law"]
    return out


def links_cases():
    """check_links.py's cases and some of its random rooms, the links held in stages: what concludes where a rule reads the
    link from a device to its person from everything held (seat.concluded_linked)."""
    import check_links as LKC
    out = {"law": key_person_cases()["law"], "cases": []}
    def case(name, rows):
        refs = {}
        c = LKC.concluded(rows)
        out["cases"].append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "asked": sorted(r["id"] for r in rows),
                             "concluded": sorted(r["id"] for r in rows if c.C.get(r["id"]))})
    for name, room, links, rows, _ in LKC.NAMED:
        case(name, LKC.rows_of(room, links, rows))
    for n in list(range(60)) + [1943, 2692]:
        room, rows = LKC.world(n)
        for links in LKC.STAGES:
            case("room %d, links %s" % (n, "+".join(links) or "none"), LKC.rows_of(room, links, rows))
    return out


def node_claims_cases():
    """check_node_claims.py's cases: a person's nodes across their devices (R1 to R3, CC 2.4.1.1, CC 3.2): the claim, its end by
    the node key's revocation, its withdrawal, a removed device, and a voice's nodes in a private room."""
    import check_node_claims as NCC
    assert not NCC.problems()
    out = NCC.fixture(with_refs)
    out["law"] = key_person_cases()["law"]
    return out


def signer_links_cases():
    """Who is presented as a counted row's signer changes no answer (G2), read the way an adopter reads (the window rule first,
    the seat rule for the rest, the device links of a first pass): a first key A removed by B and H at H's own addition, which
    landed by B's answer, either of them presented as the signer; A's later withdrawal of its own post is no one's."""
    import check_key_person as K
    K.apply_one_head()   # the expectations the one-head reading sets (2026-12-18), as the check's main does
    ST = K.ST
    L = [K.found("S", "A"), K.add("b", "S", "B", ("A",), ("S",)), dict(K.add("h", "S", "H", ("A",), ("b",)), window="self_roster_add"),
         K.ans("y", "B", "h", "assent"), K.R("post", "note", "A", ("S",), family="chat:message")]
    out = []
    for sg in (("B", "H"), ("H", "B")):
        x = dict(K.nm(K.evict("x", "S", "A", sg, ("h",)), "y"), window="self_roster_evict")
        rows = L + [x, ST.withdraw("wp", "A", "post", ("post", "x"))]
        S_ = ST.concluded_linked(K.CK.kept(list(rows)), K.RULE_W)
        assert S_.C.get("x") and ST.author_person_at(S_, "wp", "A") is None, sg
        refs = {}
        out.append({"name": "the first key removed by B and H at H's own addition, %s presented as the signer" % sg[0],
                    "rows": with_refs(rows, refs), "refs": refs, "row": "wp", "key": "A", "want": None, "removal": "x"})
    sl = seat_law_json()
    return {"cases": out, "law": sl["law"], "windows": sl["landed_windows"]}


def founding_cases():
    """check_key_person.py's FOUNDING_CASES (the Constitution's reading of 2026-12-18: CC 3.1.3.2 "A node gives no acceptance"
    and "A node at founding"; CC 3.2 "Infrastructure does not vote" and Trust + serve): a founding stands only where a person
    signs it, in any room kind; a node's key is seated in no room but an infrastructure community. Each case: its rows, the
    key records the reader holds beside them (`held`), and what is asked (a row concluded, or the holders of a seat over a
    room) with the model's answer. tests/founding.rs replays it in three arrival orders."""
    import check_key_person as K
    K.apply_one_head()   # the expectations the one-head reading sets (2026-12-18), as the check's main does
    assert not K.founding_problems()
    out = []
    for name, rows, held, probes in K.FOUNDING_CASES:
        refs = {}
        out.append({"name": name, "rows": with_refs(rows, refs), "held": with_refs(list(held), refs), "refs": refs,
                    "probes": [{"ask": pr[0], "row": pr[1] if pr[0] == "c" else None, "scope": pr[1] if pr[0] == "h" else None,
                                "room": pr[2] if pr[0] == "h" else None, "want": want} for pr, want in probes]})
    return {"cases": out, "law": key_person_cases()["law"]}


def founding_refusal_cases():
    """check_duty_seats.py's FOUNDING_CASES and HELD_CASES (CC 4.5.4 "What the five lines give"): a community's founding record
    refused whole or standing. Each case: its rows, the record's id, and the reading `want`: the refusal's token, `stands`, or
    `stands_no_moderator` (the record stands, carries no `duty_holders` member and is no lone founder's: its listed signers are
    members and nobody holds `moderate` through it). The record's past is the rows it names: a HELD_CASES record is written
    naming the rows of its past (a key's kind is asked of the record's own past, KEY_KIND.md 5f; `held` stays in the fixture,
    empty, for the replay's shape). tests/founding_refusal.rs replays it through seat::founding_reading."""
    import check_duty_seats as DS
    ST = DS.ST

    def reading(g, P):
        how, why = ST.founding_reading(g, P)
        return why if how == ST.REFUSED_FOUNDING else how
    out = []
    for name, rows, _want, _asks in DS.FOUNDING_CASES:
        g = next(r for r in rows if r["id"] == "g")
        P = [q for q in rows if q["id"] in g["names"]]
        refs = {}
        out.append({"name": name, "rows": with_refs(rows, refs), "held": [], "refs": refs, "record": "g", "want": reading(g, P)})
    for name, past, g, _want in DS.HELD_CASES:
        refs = {}
        g2 = dict(g, names=tuple(g["names"]) + tuple(q["id"] for q in past if q["id"] not in g["names"]))
        out.append({"name": name, "rows": with_refs(list(past) + [g2], refs), "held": [], "refs": refs,
                    "record": g2["id"], "want": reading(g2, list(past))})
    return {"cases": out, "law": key_person_cases()["law"]}


def key_kind_cases():
    """check_key_kind.py's cases: a key's kind, by its place (KEY_KIND.md draft 3): what a key's own word is (`words`), the places (`cases`: rows
    and probes, each read in one pass and, where marked, with the passes) and a record's term (`terms`). tests/key_kind.rs replays it in three
    arrival orders."""
    import check_key_kind as KK
    assert not KK.problems()
    out = KK.fixture(with_refs)
    out["law"] = key_person_cases()["law"]
    return out


def one_list_cases():
    """check_one_list.py's cases (ONE_LIST.md): a key's person and a person's keys read in a place, a count in a private room, and who is given a room's key."""
    import check_one_list as OL
    assert not OL.all_problems()
    out = OL.fixture(with_refs)
    out["law"] = key_person_cases()["law"]
    return out


def takedown_reach_cases():
    """check_takedown_reach.py's cases (CC 4.5.3, #190): which rows a takedown notice reaches, and what its basis requires."""
    import check_takedown_reach as TR
    assert not TR.misses()
    out = TR.fixture(with_refs)
    out["law"] = key_person_cases()["law"]
    return out


def acts_person_cases():
    """check_acts_by_person.py's cases (R1, R3, R3a): any live device acts for its person; a removed one does not."""
    import check_acts_by_person as AP
    assert not AP.misses()
    out = AP.fixture(with_refs)
    out["law"] = key_person_cases()["law"]
    return out


def duty_seat_device_cases():
    """check_duty_seat_device.py's cases (CC 4.5.4, "A seat that names a further key of a person's list"): a duty seat that names a person's device is the person's."""
    import check_duty_seat_device as DD
    assert not DD.check()
    out = DD.fixture(with_refs)
    out["law"] = key_person_cases()["law"]
    return out


def location_cases():
    """check_location.py's cases (CC 3.3.3, CC 3.2): H3 containment, a proof in force, geographic admission, the rooms."""
    import check_location as LC
    assert not LC.problems()
    return LC.fixture(with_refs)


def moderation_cases():
    """check_moderation.py's cases (CC 4.5.13, CC 4.5.5): a report's state, held for a viewer, the members' lift."""
    import check_moderation as MDC
    assert not MDC.problems()
    out = MDC.fixture(with_refs)
    out["reports"] = reports_cases()
    out["keeps"] = keeps_cases()
    out["releases"] = releases_cases()
    out["item_answers"] = item_answers_cases()
    import check_act_in_force as AIF
    assert not AIF.misses()
    out["in_force"] = AIF.fixture(with_refs)["cases"]
    return out


def reports_cases():
    """check_reports.py's cases (REPORTS.md R1 to R10): the item's state at one reader over a report's rows, each report with its window's
    opening instant, vote, keep and the rows (landing, keep) a report in its past is a new matter of. The rows concluded are the model's."""
    import check_reports as CR
    out = []
    for name, rows, reports, now, own, item, word in CR.CASES:
        refs = {}
        S = CR.conclude(rows)
        out.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "concluded": sorted(r["id"] for r in rows if S.C.get(r["id"])),
                    "reports": [{"id": rid, "opened": r.get("opened"), "vote": r.get("vote", "none"), "keep": bool(r.get("keep")),
                                 "landings": list(r.get("landings") or []), "keep_rows": list(r.get("keep_rows") or [])} for rid, r in reports],
                    "secs": CR.SECS, "now": CR.NOW[now], "own": own, "cannot_say": name in CR.CANNOT, "want_item": item, "want_word": word, "item_room": CR.ROOM,
                    # what each flag on the item is by itself (seat.content_withhold): no | stands | lifted | out
                    "withholds": {r["id"]: CR.ST.content_withhold(S, r["id"], own) for r in S.Cs if r["kind"].startswith("content_class:")}})
    return out


def item_answers_cases():
    """check_reports.py's ANSWERS: the item and what each report makes of it, with the members' lifts the host counted (moderation.item_answer)."""
    import check_reports as CR
    out = []
    for case in CR.ANSWERS:
        name, rows, reports, now, own, lifted, item, each = case
        assert CR.answer_of(case) == (item, each), name
        refs = {}
        S = CR.conclude(rows)
        out.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "concluded": sorted(r["id"] for r in rows if S.C.get(r["id"])),
                    "reports": [{"id": rid, "opened": r.get("opened"), "vote": r.get("vote", "none"), "keep": bool(r.get("keep")),
                                 "taken_down": bool(r.get("taken_down")), "landings": list(r.get("landings") or []), "keep_rows": list(r.get("keep_rows") or [])} for rid, r in reports],
                    "secs": CR.SECS, "now": CR.NOW[now], "own": own, "item_room": CR.ROOM, "lifted": {f: list(by) for f, by in lifted.items()},
                    "want_item": item, "want_each": each, "want_withheld": CR.M.removal_withheld(item)})
    return out


def releases_cases():
    """check_reports.py's RELEASES (#180): does the objection `o2` have a counting withdrawal of the withhold `f1` in its own past."""
    import check_reports as CR
    out = []
    for name, rows, own, want in CR.RELEASES:
        refs = {}
        S = CR.conclude(rows)
        assert CR.M.objection_after_release(S, "f1", "o2", own) == want, name
        out.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "concluded": sorted(r["id"] for r in rows if S.C.get(r["id"])),
                    "own": own, "want": want})
    return out


def keeps_cases():
    """check_reports.py's keep cases (REPORTS.md R11): does a moderator's approve-to-keep `k1` count at the reader."""
    import check_reports as CR
    out = []
    for name, rows, own, want, room in CR.KEEPS:
        refs = {}
        S = CR.conclude(rows)
        assert CR.M.keep_counts(S, "k1", room, own) == want, name
        out.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "concluded": sorted(r["id"] for r in rows if S.C.get(r["id"])),
                    "own": own, "want": want, "item_room": room})
    return out


def agent_consent_cases():
    """check_agent_consent.py's cases (CC 4.5.4, CC 3.3.1), every row written as the crate reads it: the rooms and the placements of the
    rows are references (`with_refs`), a room not held among them (a row the case says waits on its founding row), and the cases in
    other row orders (the answer is the same in each). `raw`: the rows are read as held with a parent that is not."""
    import check_agent_consent as ACC
    ACC.AC.MUT.clear()

    def read(rows, refs):
        rows = ACC.BASE + list(rows)
        out = with_refs(rows, refs)
        ids = {r["id"] for r in out}
        room = {r["id"]: r.get("room") for r in rows}
        for e in out:
            v = room.get(e["id"])
            if isinstance(v, str) and v not in ids:       # a room is a row, held or not: never a key
                ref = row_ref(v)
                refs["|".join(map(str, ref))] = v
                e["room"] = ref
        rnd = random.Random(len(ids) * 5 + 3)
        order = [r["id"] for r in out]
        ords = [list(order), list(order)[::-1], list(order[2:]) + list(order[:2])]
        for _ in range(2):
            x = list(order)
            rnd.shuffle(x)
            ords.append(x)
        return out, ords

    cases, may = [], []
    for name, rows, want, raw in ACC.CASES:
        refs = {}
        rs, ords = read(rows, refs)
        cases.append({"name": name, "rows": rs, "refs": refs, "orders": ords, "raw": raw, "want": enc(want)})
    for name, rows, k, room, heads, want, raw in ACC.MAY:
        refs = {}
        rs, ords = read(rows, refs)
        may.append({"name": name, "rows": rs, "refs": refs, "orders": ords, "raw": raw, "key": k, "room": room, "heads": list(heads),
                    "want": enc(want)})
    return {"source": "models/causal_kernel/check_agent_consent.py", "cases": cases, "may_act": may}


def poll_cases():
    """The count of a choice, free of any row family (models/causal_kernel/poll_count.py): random polls, each with its ballots, its
    tally, its winner under the rule, and the tally of two parts that sum to it."""
    import random
    import poll_count as PC
    rnd = random.Random(13)
    out = []
    for n in range(300):
        opts = ["a", "b", "c", "d"][: rnd.randint(2, 4)]
        rule = rnd.choice(["majority", "ranked"])
        people = ["p%d" % i for i in range(rnd.randint(0, 8))]
        ballots = []
        for p in people:
            for _ in range(rnd.choice([1, 1, 1, 2])):          # a person's second ballot: agreeing or not
                k = 1 if rule == "majority" else rnd.randint(1, 4)
                ballots.append([p, rnd.sample(opts, min(k, len(opts)))])
        cut = rnd.randint(0, len(ballots))
        while 0 < cut < len(ballots) and ballots[cut - 1][0] == ballots[cut][0]: cut += 1      # a person's ballots stay in one part
        b = [(p, tuple(c)) for p, c in ballots]
        t = PC.tally(b, opts, rule)
        parts = [PC.tally(b[:cut], opts, rule), PC.tally(b[cut:], opts, rule)]
        enc_t = lambda t: sorted([list(k), v] for k, v in t.items())
        out.append({"options": opts, "rule": rule, "ranks": PC.DEFAULT_RANKS, "floor": PC.FLOOR, "ballots": ballots,
                    "tally": enc_t(t), "winner": PC.count(t, opts, rule), "parts": [enc_t(x) for x in parts],
                    "parts_winner": PC.count(PC.add(*parts), opts, rule)})
    return {"cases": out}


def admission_cases():
    """Admission of a member, the owner a person, a resignation's target, two first key records (kernel 0.6, lane C)."""
    import check_admission as ADM
    ADM.ST.PRESENT.append(False)       # its cases state their own proposals, or their absence
    ADM.ST.LAW_LOCK.append("text")     # its rooms have a moderator and are read with the lock (the check reads it so, alone)
    try:
        adm = ADM.fixture(with_refs)
        adm["lock"], adm["early_close"], adm["duty_adult"] = "text", "on", "not_read"      # the lock the cases were made under: the replay reads the same
        # a proposal's stated end (CC 3.1.3.2: "`expires_at` is REQUIRED on a proposal, after its `asserted_at` and at most 30
        # days later"): check_admission.py's expiry cases, in the same shapes (the model's instants are seconds: the replay's
        # law states one tick per second), and its states
        for name, rows, ok, _door, _reason in ADM.expiry_cases():
            refs = {}
            ans = ADM.case_answer(rows)
            S = ADM.state(rows)
            adm["cases"].append({"kind": "admission", "name": name, "rows": with_refs(rows, refs), "refs": refs, "c": ans["c"],
                                 "members": ans["members"], "want": ok, "ids": [r["id"] for r in S.rows]})
            P = list(S.Cs)
            for r in S.rows:
                if r["kind"] == "accept" and r.get("answers") is not None:
                    adm["door"].append({"case": name, "acceptance": r["id"], "signer": r["signer"],
                                        "refusal": ADM.ST.widening_enabled(P, lambda a, b, S=S: a in S.anc.get(b, ()), r["id"], r["signer"])})
        for name, rows, pid, now, tok in ADM.expiry_state_cases():
            refs = {}
            got, who = ADM.state_answer(rows, pid, now)
            assert got == tok, name
            adm["states"].append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "proposal": pid, "now": now,
                                  "state": tok, "id": who})
        # one key, several owner bindings: a person's and a room key's (OWNERS.md; the Constitution's answer of 2026-12-24): the
        # general owner of node N, the owner in each room (`room` null: the voices stating no room), and which owners N is among the
        # nodes of. The rooms are written as the rows write them (a key object, no room row being held)
        adm["owner_classes"] = []
        for name, rows, gen, rm in ADM.OWNER_CLASS_CASES:
            refs = {}
            S = ADM.state(rows)
            adm["owner_classes"].append({
                "name": name, "rows": with_refs(rows, refs), "refs": refs, "general": gen,
                "rooms": [{"room": r, "owner": o} for r, o in sorted(rm.items(), key=lambda kv: str(kv[0]))],
                "nodes": {k: ("N" in ADM.ST.nodes_of(S, k)) for k in ("o1", "p1r", "p1s", "p2r", "p3r", "pu", "pv")}})
        return adm
    finally:
        ADM.ST.LAW_LOCK.pop()
        ADM.ST.PRESENT.pop()


def root_chain_cases():
    """A delegation chain from a root grant (check_delegation.py's ROOT_CASES): the seats under a root view."""
    import check_delegation as CD
    import check_root as CR
    chains = []
    for case in CD.ROOT_CASES:
        name, bs, rd, rows, asks = case[:5]
        grants = case[5] if len(case) > 5 else (CD.GA,)
        refs = {}
        got = CD.root_answers(case)
        chains.append({"name": name, "rows": with_refs(rows, refs), "refs": refs,
                       # the bundles as the model reads them: every later bundle signed by the holders it adds
                       "bundles": [CR.benc(b) for b in CR.resign(bs)] if bs is not None else None,
                       "grants": [CR.genc(g) for g in grants],
                       "reader": CR.renc(rd), "stands": [[k, sc, w] for (k, sc, _), w in zip(asks, got)],
                       # the registered outcome of each root seat the case names (None: it seats)
                       "why": CD.root_why(case) if len(case) > 6 else None})
    reread = []
    for case in CD.REREAD:
        name, at, now, asks = case
        refs = {}
        got = CD.reread_answers(case)
        reread.append({"name": name, "rows": with_refs(CD.REREAD_ROWS, refs), "refs": refs,
                       "at": {"bundles": [CR.benc(b) for b in CR.resign(at[0])], "reader": CR.renc(at[1])},
                       "now": {"bundles": [CR.benc(b) for b in CR.resign(now[0])], "reader": CR.renc(now[1])},
                       "grants": [CR.genc(CD.GA)], "stands": [[k, sc, w] for (k, sc, _), w in zip(asks, got)]})
    return {"about": "check_delegation.py's root chains: the seat a root grant gives, and the onward gate read from the charter in force",
            "cases": chains, "reread": reread, "lock": "text", "early_close": "on", "duty_adult": "not_read"}


def main():
    out = {}
    dump("lib.json", under("lib.json", lambda: lib_cases()), out)
    dump("reexpress.json", under("reexpress.json", lambda: reexpress_cases()), out)
    dump("causal.json", under("causal.json", lambda: causal_cases()), out)
    dump("cut.json", under("cut.json", lambda: cut_cases()), out)
    dump("seat.json", under("seat.json", lambda: seat_cases()), out)
    dump("poll_count.json", under("poll_count.json", lambda: poll_cases()), out)
    dump("purge.json", under("purge.json", lambda: purge_cases()), out)
    dump("retain.json", under("retain.json", lambda: retain_cases()), out)
    import seat as _ST
    with _ST.binding(False):   # the roster instances are not bound to acts (Spec.bound): this law carries no acts table
        dump("tables.json", under("tables.json", lambda: table_cases()), out)
    dump("versions.json", under("versions.json", lambda: versions_cases()), out)
    dump("key_end.json", under("key_end.json", lambda: key_end_cases()), out)
    dump("key_person.json", under("key_person.json", lambda: key_person_cases()), out)
    dump("target_assent.json", under("target_assent.json", lambda: target_assent_cases()), out)
    dump("lone_silence.json", under("lone_silence.json", lambda: lone_silence_cases()), out)
    dump("removal_audience.json", under("removal_audience.json", lambda: removal_audience_cases()), out)
    dump("window_person.json", under("window_person.json", lambda: window_person_cases()), out)
    dump("family_lone_admit.json", under("family_lone_admit.json", lambda: family_lone_admit_cases()), out)
    dump("author_device.json", under("author_device.json", lambda: author_device_cases()), out)
    dump("agent_deputy.json", under("agent_deputy.json", lambda: agent_deputy_cases()), out)
    dump("reader_keys.json", under("reader_keys.json", lambda: reader_keys_cases()), out)
    dump("agent_keys.json", under("agent_keys.json", lambda: agent_keys_cases()), out)
    dump("agent_holder.json", under("agent_holder.json", lambda: agent_holder_cases()), out)
    dump("links.json", under("links.json", lambda: links_cases()), out)
    import check_worlds as WLC
    dump("worlds.json", under("worlds.json", lambda: WLC.fixture(with_refs)), out)
    dump("node_claims.json", under("node_claims.json", lambda: node_claims_cases()), out)
    dump("acts_person.json", under("acts_person.json", lambda: acts_person_cases()), out)
    dump("duty_seat_device.json", under("duty_seat_device.json", lambda: duty_seat_device_cases()), out)
    dump("takedown_reach.json", under("takedown_reach.json", lambda: takedown_reach_cases()), out)
    dump("key_kind.json", under("key_kind.json", lambda: key_kind_cases()), out)
    dump("one_list.json", under("one_list.json", lambda: one_list_cases()), out)
    dump("founding.json", under("founding.json", lambda: founding_cases()), out)
    dump("founding_refusal.json", under("founding_refusal.json", lambda: founding_refusal_cases()), out)
    dump("signer_links.json", under("signer_links.json", lambda: signer_links_cases()), out)
    dump("device_list.json", under("device_list.json", lambda: device_list_cases()), out)
    dump("next_names.json", under("next_names.json", lambda: next_names_cases()), out)
    dump("owner_lane.json", under("owner_lane.json", lambda: owner_lane_cases()), out)
    dump("key_grant.json", under("key_grant.json", lambda: key_grant_cases()), out)
    dump("key_grant_heads.json", under("key_grant_heads.json", lambda: key_grant_heads_cases()), out)
    dump("regime.json", under("regime.json", lambda: regime_cases()), out)
    import check_quarantine as QUC
    dump("quarantine.json", under("quarantine.json", lambda: QUC.fixture(with_refs)), out)
    import check_one_chat as OCC
    dump("one_chat.json", under("one_chat.json", lambda: OCC.fixture(with_refs)), out)
    import check_refused_peer as RPC
    import check_contact_end as CEC
    import check_refused_peer_gather as RGC
    def refused_peer_fixture():
        rp = RPC.fixture(lambda rows, table: with_refs(RGC.with_groups(rows), table))      # each row states its roster's name, as the gather asks it
        for case, c in zip(rp["cases"], RPC.CASES):
            case["trusted"] = sorted(c["facts"].get("trusted") or ())      # the host's own trust set (line 5): the model's fixture writes none
        return rp
    dump("refused_peer.json", under("refused_peer.json", refused_peer_fixture), out)
    dump("contact_end.json", under("contact_end.json", lambda: CEC.fixture(with_refs)), out)
    dump("refused_peer_gather.json", under("refused_peer_gather.json", lambda: RGC.fixture(with_refs)), out)
    import check_half_binding as HBC
    dump("half_binding.json", under("half_binding.json", lambda: HBC.fixture(with_refs)), out)
    dump("mls.json", under("mls.json", lambda: mls_cases()), out)
    dump("mls_commit.json", under("mls_commit.json", lambda: mls_commit_cases()), out)
    dump("mls_m2.json", under("mls_m2.json", lambda: mls_m2_cases()), out)
    dump("mls_m11.json", under("mls_m11.json", lambda: mls_m11_cases()), out)
    dump("mls_m13.json", under("mls_m13.json", lambda: mls_m13_cases()), out)
    dump("mls_ended.json", under("mls_ended.json", lambda: mls_ended_cases()), out)
    dump("mls_door.json", under("mls_door.json", lambda: mls_door_cases()), out)


    dump("location.json", under("location.json", lambda: location_cases()), out)
    dump("moderation.json", under("moderation.json", lambda: moderation_cases()), out)
    dump("key_end_counts.json", under("key_end_counts.json", lambda: key_view_cases()), out)
    dump("acts.json", under("acts.json", lambda: acts_cases()), out)
    dump("policy_spec.json", under("policy_spec.json", lambda: policy_spec_cases()), out)
    dump("law_tables.json", under("law_tables.json", lambda: law_tables_cases()), out)
    dump("window_bound.json", under("window_bound.json", lambda: window_bound_cases()), out)
    import check_policy_spec as PS
    dump("../vectors/policy_dump.json", under("../vectors/policy_dump.json", lambda: PS.dump()), out)
    dump("resignation.json", under("resignation.json", lambda: resignation_cases()), out)
    dump("audience.json", under("audience.json", lambda: audience_cases()), out)
    dump("root_placement.json", under("root_placement.json", lambda: root_placement_cases()), out)
    import conferral_end as CE
    dump("conferral_end.json", under("conferral_end.json", lambda: CE.fixture()), out)
    if not ONLY or ONLY & {"conferral_end.json", "conferral_end.tsv"}:
        out["conferral_end.tsv"] = CE.table()      # the same cases as a plain table, for the Constitution
    import conferral_content as CN
    dump("conferral_content.json", under("conferral_content.json", lambda: CN.fixture()), out)
    import check_conferral_content as CK
    dump("conferral_content_worlds.json", under("conferral_content_worlds.json", lambda: CK.worlds_fixture()), out)
    import check_conferral_two as C2
    dump("conferral_two.json", under("conferral_two.json", lambda: C2.fixture()), out)
    import check_admission  # noqa: F401  (here, in its place among the imports)
    dump("admission.json", under("admission.json", lambda: admission_cases()), out)
    dump("consent.json", under("consent.json", lambda: consent_cases()), out)
    import check_withdraws as WDC
    dump("withdraws.json", under("withdraws.json", lambda: WDC.fixture()), out)
    import check_claims as CLC
    dump("claims_withdrawn.json", under("claims_withdrawn.json", lambda: CLC.fixture()), out)
    import check_revision as RVC
    dump("revision.json", under("revision.json", lambda: RVC.fixture()), out)
    import check_config as CFC
    dump("config.json", under("config.json", lambda: CFC.fixture()), out)
    import check_consent_state as CSC
    dump("consent_state.json", under("consent_state.json", lambda: CSC.fixture()), out)
    dump("agent_consent.json", under("agent_consent.json", lambda: agent_consent_cases()), out)
    import check_signers as SGC
    dump("signers.json", under("signers.json", lambda: SGC.fixture()), out)
    import check_copy as CPC
    dump("copy.json", under("copy.json", lambda: CPC.fixture()), out)
    import check_planes as PLC
    dump("planes.json", under("planes.json", lambda: PLC.fixture()), out)
    import check_manifest as MFC
    dump("manifest.json", under("manifest.json", lambda: MFC.fixture()), out)
    import check_manifest_ends as MFE
    dump("manifest_ends.json", under("manifest_ends.json", lambda: MFE.fixture()), out)
    import check_manifest_rows as MFR
    dump("manifest_rows.json", under("manifest_rows.json", lambda: MFR.fixture()), out)
    import check_root_descent as CRD
    dump("root_descent.json", under("root_descent.json", lambda: CRD.fixture()), out)
    import check_blind as BLC
    dump("blind.json", under("blind.json", lambda: BLC.fixture()), out)
    import check_blob as BBC
    dump("blob.json", under("blob.json", lambda: BBC.fixture()), out)
    import check_study as STC
    dump("study.json", under("study.json", lambda: STC.fixture()), out)
    import check_revoke_all as RAC
    dump("revoke_all.json", under("revoke_all.json", lambda: RAC.fixture()), out)
    import check_kept as KPC
    dump("kept.json", under("kept.json", lambda: KPC.fixture()), out)
    import check_erasure as ERC
    dump("erasure.json", under("erasure.json", lambda: ERC.fixture()), out)
    import check_offered_again as OAC
    dump("offered_again.json", under("offered_again.json", lambda: OAC.fixture()), out)
    import check_row_shape as RSC
    dump("row_shape.json", under("row_shape.json", lambda: RSC.fixture()), out)
    import check_session as SSC
    dump("session.json", under("session.json", lambda: SSC.fixture()), out)
    import check_owed as OWC
    dump("owed.json", under("owed.json", lambda: OWC.fixture()), out)
    import check_token_reasons as TRC
    dump("token_reasons.json", under("token_reasons.json", lambda: TRC.fixture()), out)
    import check_route_row as RRC
    import route_row as RRM
    import check_route_place as RPC
    dump("route_place.json", under("route_place.json", lambda: RPC.fixture()), out)
    dump("route_row.json", under("route_row.json", lambda: RRM.fixture()), out)
    dump("route_row_worlds.json", under("route_row_worlds.json", lambda: RRC.worlds_fixture(3)), out)
    import amendment as AMM
    import check_amendment as AMC
    dump("amendment.json", under("amendment.json", lambda: AMM.fixture()), out)
    dump("amendment_worlds.json", under("amendment_worlds.json", lambda: AMC.worlds_fixture(2)), out)
    import check_accord_halt as CAH
    dump("accord_halt.json", under("accord_halt.json", lambda: CAH.fixture()), out)
    import check_mesh_config as CMC
    dump("mesh_config.json", under("mesh_config.json", lambda: CMC.fixture()), out)
    import check_public_rooms as CPR
    dump("public_rooms.json", under("public_rooms.json", lambda: CPR.fixture()), out)
    import check_onion as CRL
    dump("onion.json", under("onion.json", lambda: CRL.fixture()), out)
    import check_file_bytes as CFB
    dump("file_bytes.json", under("file_bytes.json", lambda: CFB.fixture()), out)
    import check_mailbox as CMB
    dump("mailbox.json", under("mailbox.json", lambda: CMB.fixture()), out)
    import check_age as CAG
    dump("age.json", under("age.json", lambda: CAG.fixture()), out)
    import check_link as CLK
    dump("link.json", under("link.json", lambda: CLK.fixture()), out)
    import check_key_plane as CKP
    dump("key_plane.json", under("key_plane.json", lambda: CKP.fixture()), out)
    import check_public_door as CPD
    dump("public_door.json", under("public_door.json", lambda: dict(CPD.fixture(with_refs), law=key_person_cases()["law"])), out)
    import check_charter as CHC
    dump("charter.json", under("charter.json", lambda: CHC.fixture(with_refs)), out)
    import check_trust_rows as CTR
    dump("trust_rows.json", under("trust_rows.json", lambda: CTR.fixture(lambda rows, refs: with_refs(rows, refs, REF_FIELDS + CTR.REF_FIELDS))), out)
    sys.path.insert(0, os.path.join(ROOT, "models", "trust_root"))
    import check_root as CR
    dump("root.json", under("root.json", lambda: CR.fixture(with_refs)), out)
    dump("root_reader.json", under("root_reader.json", lambda: CR.reader_vectors()), out)
    import check_root_suites as CRS
    dump("root_suites.json", under("root_suites.json", lambda: CRS.fixture()), out)
    import check_roster_merge as RM
    dump("roster_merge.json", under("roster_merge.json", lambda: RM.fixture(with_refs)), out)
    # the kind of a concluded roster change (0.5.2): check_roster_change.py's cases and every set of its community rows
    import check_roster_change as RCH
    dump("roster_change.json", under("roster_change.json", lambda: RCH.fixture(with_refs)), out)
    # who a reader holds a person's device list to seat (0.16.2): check_self_line.py's cases, the key lane's revocations among them
    import check_self_line as CSL
    dump("self_line.json", under("self_line.json", lambda: CSL.fixture(with_refs)), out)
    # the election as it stands, for a member's node (0.16.2): check_election_now.py's worlds
    import check_election_now as CEN
    dump("election_now.json", under("election_now.json", lambda: CEN.fixture(with_refs)), out)
    # a room's content epochs (0.5.2): check_epoch.py's cases
    import check_epoch as CEP
    dump("epoch.json", under("epoch.json", lambda: CEP.fixture()), out)
    # a private room's row door for a verifier (CIRISConstitution#224): the cases of room_key_vectors.py, each with its
    # row, the key records, the voice's roster view the kernel folds and the verdict
    import room_key_vectors as RKV
    dump("room_keys.json", under("room_keys.json", lambda: enc(RKV.fixture())), out)
    import check_delegation  # noqa: F401  (here, in its place among the imports)
    dump("root_chains.json", under("root_chains.json", lambda: root_chain_cases()), out)
    out = gathered(out)
    if FAILED or ONLY - set(out):
        print("kernel_fixtures: not made: %s" % ", ".join(sorted(set(FAILED) | (ONLY - set(out)))))
        return 1
    if "--check" in sys.argv:
        bad, keep = 0, os.environ.get("KERNEL_FIXTURES_KEEP")
        for name, text in out.items():
            path = os.path.join(OUT, name)
            have = open(path, encoding="utf-8").read() if os.path.exists(path) else None
            if have != text:
                print("fixture out of date: %s" % name)
                bad += 1
                if keep:
                    to = os.path.join(keep, os.path.relpath(os.path.normpath(path), os.path.normpath(os.path.join(OUT, ".."))))
                    os.makedirs(os.path.dirname(to), exist_ok=True)
                    with open(to, "w", encoding="utf-8", newline="\n") as f:
                        f.write(text)
        print("kernel_fixtures: %d fixtures, %d out of date" % (len(out), bad))
        return 1 if bad else 0
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(os.path.join(OUT, "..", "vectors"), exist_ok=True)
    for name, text in out.items():
        with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        print("%-16s %9d bytes" % (name, len(text)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
