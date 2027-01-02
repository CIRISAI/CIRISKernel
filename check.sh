#!/usr/bin/env bash
# One command: compile every proof in proofs/, run every model check in models/, and build and test the Rust
# crate crates/ciris-kernel against the models' own cases.
# Prints one line per step and a summary. Exits 1 if any step fails. Full logs go to a temporary
# directory, kept and named on failure. Needs Lean 4.14.0 on PATH (see README.md), Python 3.12 and cargo
# (the crate has no dependencies, so cargo runs with --offline), and Java 11 or later for TLC (tools/tla_check.sh
# fetches the pinned tla2tools v1.7.4 once, or reads $TLA2TOOLS_JAR).
# The checks run one after another; some use three worker processes and the calling one.
#
# SHARDS. Every step belongs to exactly one named shard (the table below the steps' helpers). With nothing set,
# ./check.sh runs every step, as always. CI sets CHECK_SHARD=<name> so that one job runs one shard (ci.yml has a job
# for each): the run then prints a "skip" line for each step of another shard and exits 1 if a step of its own shard fails.
#   ./check.sh --list   print each step with its shard (tab separated), then the count per shard; runs nothing; exits 1
#                       if a step has no shard, a step is named twice in the table, or the table names a step that is not here
#   ./check.sh --plan   print what this run would run (with CHECK_SHARD, only that shard's steps); runs nothing
# The shards are named, not k of n, on purpose: a modulo split moves every step when one is added, and these shards are
# balanced by the time each step took on the CI runner (see the table), which a modulo cannot know. A step added below
# without a line in the table fails the run (an unsharded one too) and --list: it cannot fall out of CI quietly.
#
# CHECK_LOGS=<dir> keeps the run there instead of a temporary directory: one <name>.log per step, steps.tsv (a row a step:
# its label, log, command, seconds, peak memory in KB where GNU time is there to measure it, exit code and last line),
# versions.txt (the tools that ran and the tree they ran on), and proofs/ (proofs/build.sh's own logs, PROOF_LOGS). The
# paths of this checkout and of the home directory are written as <repo> and <home> in what is kept.
set -u
mode=run
case "${1:-}" in
  "") ;;
  --list) mode=list ;;
  --plan) mode=plan ;;
  *) echo "usage: ./check.sh [--list | --plan]   (CHECK_SHARD=<name> runs only that shard)"; exit 2 ;;
esac
shard="${CHECK_SHARD:-}"
shard_names="key_person seat_table heads models_a models_b models_c worlds"
if [ -n "$shard" ]; then
  case " $shard_names " in *" $shard "*) ;; *) echo "CHECK_SHARD=$shard: want one of: $shard_names"; exit 2 ;; esac
fi
root="$(cd "$(dirname "$0")" && pwd)"
keep=0
if [ "$mode" != run ]; then
  logs=""   # --list and --plan run nothing and keep nothing
elif [ -n "${CHECK_LOGS:-}" ]; then
  keep=1; mkdir -p "$CHECK_LOGS"; logs="$(cd "$CHECK_LOGS" && pwd)"
  export PROOF_LOGS="$logs/proofs"
  printf 'label\tlog\tcommand\tseconds\tpeak_kb\texit\tlast_line\n' > "$logs/steps.tsv"
  {
    echo "tree: $(git -C "$root" rev-parse 'HEAD^{tree}' 2>/dev/null) (commit $(git -C "$root" rev-parse HEAD 2>/dev/null); $(git -C "$root" status --porcelain 2>/dev/null | wc -l) paths differ from it)"
    echo "python: $(python3 --version 2>&1)"
    echo "lean: $(lean --version 2>&1 | head -n 1)"
    echo "rustc: $(rustc --version 2>&1)"
    echo "cargo: $(cargo --version 2>&1)"
    echo "java: $(java -version 2>&1 | head -n 1)"
    echo "system: $(uname -srm), $(nproc 2>/dev/null) processors, $(awk '/MemTotal/ {printf "%.0f GB", $2/1048576}' /proc/meminfo 2>/dev/null) memory"
    echo "run: CHECK_SKIP_CRATE=${CHECK_SKIP_CRATE:-} CHECK_SKIP_PLANTS=${CHECK_SKIP_PLANTS:-} CHECK_SHARD=${shard:-}"
  } > "$logs/versions.txt"
else
  logs="$(mktemp -d)"
fi
timer=""; [ -x /usr/bin/time ] && /usr/bin/time -f %M true 2>/dev/null && timer=/usr/bin/time
export GATES_TMP="$logs"
# python3 -I ignores PYTHON* variables, so bytecode caches may appear; .gitignore covers them
rc=0
n=0
bad=0

if [ "$mode" = run ]; then
  lv="$(lean --version 2>/dev/null || true)"
  case "$lv" in
    *"version 4.14.0"*) ;;
    "") echo "lean not found on PATH: install Lean 4.14.0 (README.md, Build and run)"; exit 1 ;;
    *) echo "note: the proofs are checked under Lean 4.14.0; found: $lv" ;;
  esac
fi

# The shard of every step, by its log name (the second word of its step line). Times are from the run of main on
# 2026-12-31 (the pull request run 52939650936, 321 minutes in one job), on the GitHub runner; steps that were not in
# that run are marked "time not known yet". Steps are the unit: a shard is a list of them, nothing is split inside a step.
declare -A SHARD_OF
dup=""
shard_set() {  # shard_set <shard> <log name>...
  local s="$1" nm; shift
  for nm in "$@"; do
    [ -n "${SHARD_OF[$nm]:-}" ] && dup="$dup $nm"
    SHARD_OF[$nm]="$s"
  done
}
# key_person: one step, alone. With 0.17.0 it ran 71 minutes on the runner (4281 s) in one process. 0.18.0's cases cost
# about three times as much, so the step runs its planted breaks three at a time (--jobs 3: each in a process forked
# after the cases, the same answers): about 75 minutes on the build box under load, not yet timed on the runner. Bringing
# the cost of its cases down is tracked separately; the shard has its own time limit (ci.yml) and holds up no other.
shard_set key_person \
  keyperson
# seat_table: one step, check_attacks (the seat rule's table of cases): 56 minutes on the runner (3376 s).
shard_set seat_table \
  attacks
# heads: check_count_heads, 29 min on the runner. fixtures, crate, conform and plants are skipped in CI (CHECK_SKIP_CRATE,
# CHECK_SKIP_PLANTS) and run here only on a local run of this shard.
shard_set heads \
  cheads fixtures crate conform plants
# models_a: the old steps took 2637 s on the runner (44 min); the 9 m_* steps are new: on the build box they took 40 s
# (admission), 113 s (blob), 255 s (commit) and under 3 s each for the rest; not yet timed on the runner.
shard_set models_a \
  tla rchange keyview key_end trustrows election roomkey selfline winrows lean elnow elvoid devlinks two fold \
  epoch root keeps polspec cosignend rkvec tassent rootdescent targets retain nextnames keyplane \
  m_admission m_blind m_blob m_claims m_commit m_config m_consent_state m_copy m_erasure m_offered_again m_row_shape m_session m_owed tokenreasons m_agent_keys m_agent_keys_seat m_agent_keys_rooms m_agent_owner_row \
  meshconfig publicrooms publicdoor agebands reftokens relays link filebytes keyplanerules mailbox readerkeys routeplace
# (0.20.0 adds meshconfig, publicrooms and agebands here; agebands took about 4 min on the build box, the others are short.)
# models_b: the old steps took 2637 s on the runner (44 min); the 8 m_* steps are new: on the build box they took 38 s
# (family_lone_admit), 32 s (key_grant) and under 8 s each for the rest; not yet timed on the runner.
# (0.20.0 adds the duty seats' five and the takedown's two here, all short.)
shard_set models_b \
  agent refpeer inforce roomkeys actsperson quarantine rootseed check elrows dutyseat dutydevice nodeclaims rosters \
  acts reports namedrows route lockshort charter key_kind fork winperson devlist manifrows deleg recall \
  manifends claims m_family_lone_admit m_half_binding m_kept m_key_grant m_location m_mls m_moderation \
  m_owner_lane seatend lockwin countvoice deputyact stepdown takedownreach actinforce singleact mls_ended agentdeputy mls_door agentholder dutyadult
# models_c: the old steps took 2636 s on the runner (44 min), in many short steps; the 8 m_* steps are new: on the build
# box each took under 6 s. The whole shard took 31 minutes with 0.18.0. 0.19.0 adds four: keyinroom (3 min on the build box),
# worlds (6 min: every room of up to three events) and two short ones.
shard_set models_c \
  agcons refgath content onechat call_groups signpres agentseat resign consent rmerge elclose rmaud cut \
  accord_halt ties ccimpl manifest audience rootplace loneacts presenter readeralike contactend lonesil \
  amend readmit lockwld verifyjoin time ranked purge pollcount parents locktab lockcls famtable diverge \
  conferral authdev m_planes m_recall_union m_regime m_revision m_revoke_all m_signers m_study m_withdraws \
  onereading shapes planted kvectors
# worlds: the two longest steps of what was models_c, apart since the run of 2027-01-02 on the runner, where models_c was cut at its
# 120 minutes with 38 of its 52 steps passed and none failed: check_worlds took 2372 s there and check_key_in_room 1467 s (64 minutes
# together); the 36 others that ran took 3339 s (56 minutes), and 14 had not finished.
shard_set worlds \
  keyinroom worlds

skipped=0
declare -A SEEN
badshard=0
# step_wanted <label> <log name>: says whether this run should run the step. Counts it, and prints, for the other modes
step_wanted() {
  local label="$1" name="$2" sh="${SHARD_OF[$2]:-}"
  SEEN[$name]=1
  if [ -z "$sh" ]; then
    badshard=$((badshard + 1))
    if [ "$mode" = list ]; then printf 'none\t%s\t%s\n' "$name" "$label"
    else printf 'FAIL  %-34s        no shard: add %s to shard_set in check.sh\n' "$label" "$name"; fi
    return 1
  fi
  case "$mode" in
    list) printf '%s\t%s\t%s\n' "$sh" "$name" "$label"; return 1 ;;
    plan) if [ -z "$shard" ] || [ "$sh" = "$shard" ]; then printf 'plan  %-10s %s\n' "$sh" "$label"; else
            printf 'skip  %-10s %s\n' "$sh" "$label"; fi; return 1 ;;
  esac
  if [ -n "$shard" ] && [ "$sh" != "$shard" ]; then
    printf 'skip  %-34s        in shard %s, not %s (CHECK_SHARD)\n' "$label" "$sh" "$shard"
    skipped=$((skipped + 1)); return 1
  fi
  return 0
}

step() {  # step <label> <log name> <command...>
  local label="$1" name="$2" log="$logs/$2.log"; shift 2
  step_wanted "$label" "$name" || return 0
  local t0=$SECONDS peak=""
  if [ -n "$timer" ]; then
    ( cd "$root" && "$timer" -o "$logs/$name.peak" -f %M "$@" ) > "$log" 2>&1
  else
    ( cd "$root" && "$@" ) > "$log" 2>&1
  fi
  local code=$?
  [ -f "$logs/$name.peak" ] && { peak="$(tail -n 1 "$logs/$name.peak")"; rm -f "$logs/$name.peak"; }
  local last
  last="$(grep -v '^[[:space:]]*$' "$log" | tail -n 1)"
  n=$((n + 1))
  if [ $keep -eq 1 ]; then
    sed -i -e "s#$root#<repo>#g" -e "s#$HOME#<home>#g" "$log"
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$label" "$name.log" "$*" "$((SECONDS - t0))" "$peak" "$code" \
      "$(printf '%s' "$last" | tr '\t' ' ')" | sed -e "s#$root#<repo>#g" -e "s#$HOME#<home>#g" >> "$logs/steps.tsv"
  fi
  if [ $code -eq 0 ]; then
    printf 'ok    %-34s %4ss  %s\n' "$label" "$((SECONDS - t0))" "$last"
  else
    printf 'FAIL  %-34s %4ss  exit %s: %s\n' "$label" "$((SECONDS - t0))" "$code" "$last"
    bad=$((bad + 1)); rc=1
  fi
}

step_env_skip() {  # step_env_skip <label> <log name> <why>: a step this run leaves to another job; shown in its shard only
  step_wanted "$1" "$2" || return 0
  printf 'skip  %-34s        %s\n' "$1" "$3"
}

step "proofs/build.sh"                    lean      bash proofs/build.sh
step "check_purge (checkpoint, purge)"    purge     python3 -I models/causal_kernel/check_purge.py
step "check_retain (K29, drop beneath own checkpoint)" retain python3 -I models/causal_kernel/check_retain.py
step "check_time (two notions of time)"   time      python3 -I models/causal_kernel/check_time.py
step "check_call_groups (MLS rows of other calls a store may leave out)" call_groups python3 -I models/causal_kernel/check_call_groups.py
step "check_mls_ended (a Commit of a leaf that has ended)" mls_ended python3 -I models/causal_kernel/check_mls_ended.py
step "check_mls_door (the Welcome and Commit door)" mls_door python3 -I models/causal_kernel/check_mls_door.py
step "check_key_kind (a key's kind across its records)" key_kind python3 -I models/causal_kernel/check_key_kind.py
step "check_key_in_room (who a key is in a room)" keyinroom python3 -I models/causal_kernel/check_key_in_room.py
step "check_one_reading (no reading by hand)" onereading python3 -I models/causal_kernel/check_one_reading.py
step "check_shapes (an act in every shape)"  shapes     python3 -I models/causal_kernel/check_shapes.py
step "check_worlds (every small room)"     worlds     python3 -I models/causal_kernel/check_worlds.py
step "check_key_end (a key's own end)"    key_end   python3 -I models/causal_kernel/check_key_end.py
step "check_key_view (the end rule at the voices step)"  keyview  python3 -I models/causal_kernel/check_key_view.py
step "check_conferral_end (an end)"      conferral python3 -I models/causal_kernel/check_conferral_end.py
step "check_conferral_content (tips)"    content   python3 -I models/causal_kernel/check_conferral_content.py
step "check_conferral_two (two records)" two       python3 -I models/causal_kernel/check_conferral_two.py
step "check_route_row (a node key's route)" route    python3 -I models/causal_kernel/check_route_row.py
step "check_reader_keys (a person's keys for a reader)" readerkeys python3 -I models/causal_kernel/check_reader_keys.py
step "check_route_place (which route, placement by placement)" routeplace python3 -I models/causal_kernel/check_route_place.py
step "check_amendment (an agent's profile)" amend    python3 -I models/causal_kernel/check_amendment.py
step "check_delegation (a chain)"         deleg     python3 -I models/causal_kernel/check_delegation.py
step "check_duty_seats (on a member)"     dutyseat  python3 -I models/causal_kernel/check_duty_seats.py
step "check_duty_seat_device (a duty seat that names a person's device)" dutydevice python3 -I models/causal_kernel/check_duty_seat_device.py
step "check_accord_halt (the life of a halt)" accord_halt python3 -I models/causal_kernel/check_accord_halt.py
step "check_reports (a report after a withhold)" reports python3 -I models/causal_kernel/check_reports.py
step "check_keeps (a keeps row counts)"   keeps     python3 -I models/causal_kernel/check_keeps.py
step "check_presenter (who presents a founding row)" presenter python3 -I models/causal_kernel/check_presenter.py
step "check_readmit (re-admitted counts)" readmit   python3 -I models/causal_kernel/check_readmit.py
step "check_recall (a recall)"            recall    python3 -I models/causal_kernel/check_recall.py
step "check_ranked (ranked choice)"       ranked    python3 -I models/causal_kernel/check_ranked.py
step "check_election (the count, the id, the lock)" election  python3 -I models/causal_kernel/check_election.py
step "check_election_close (windows, which stands)" elclose python3 -I models/causal_kernel/check_election_close.py
step "check_election_now (as it stands)"    elnow     python3 -I models/causal_kernel/check_election_now.py
step "check_election_void (the election read over the changes the roster takes)"    elvoid    python3 -I models/causal_kernel/check_election_void.py
step "check_reader_alike (the election and the lock read alike for every reader)" readeralike python3 -I models/causal_kernel/check_reader_alike.py
step "check_lock_shortcut (the lock's shortcut, read both ways)" lockshort python3 -I models/causal_kernel/check_lock_shortcut.py
step "check_election_rows (the author's model)" elrows  python3 -I models/causal_kernel/check_election_rows.py
step "check_lock_table (a family's lock)"  locktab   python3 -I models/causal_kernel/check_lock_table.py
step "check_lock_classes (the seat model's classes)" lockcls python3 -I models/causal_kernel/check_lock_classes.py
step "check_seat_end (the end a duty seat's own row states)" seatend python3 -I models/causal_kernel/check_seat_end.py
step "check_takedown_reach (what a takedown notice reaches, and the table of bases)" takedownreach python3 -I models/causal_kernel/check_takedown_reach.py
step "check_act_in_force (whether a duty holder's act is in force)" actinforce python3 -I models/causal_kernel/check_act_in_force.py
step "check_single_act (a count one key alone met, and an end that does not reach it)" singleact python3 -I models/causal_kernel/check_single_act.py
step "check_mesh_config (a setting of the mesh, and who may set it)" meshconfig python3 -I models/causal_kernel/check_mesh_config.py
step "check_public_rooms (a public room: who reads, who is seated, who serves)" publicrooms python3 -I models/causal_kernel/check_public_rooms.py
step "check_file_bytes (what a file row carries, the receipt a node signs, the pulls it owes)" filebytes python3 -I models/causal_kernel/check_file_bytes.py
step "check_public_door (the seat rule asks public rooms: the joiner at the door, what a record declares)" publicdoor python3 -I models/causal_kernel/check_public_door.py
step "check_mailbox (who may hold a sealed envelope for a peer that is away, for how long, and from whom)" mailbox python3 -I models/causal_kernel/check_mailbox.py
step "check_age (the age band and what reads it)" agebands python3 -I models/causal_kernel/check_age.py
step "check_onion (the relays of the Anonymous Tier)" relays python3 -I models/causal_kernel/check_onion.py
step "check_link (a direct link, a dialled node, the rows a stranger needs)" link python3 -I models/causal_kernel/check_link.py
step "check_key_plane (what a node hands and takes on the key plane)" keyplanerules python3 -I models/causal_kernel/check_key_plane.py
step "check_lock_windows (any other window of a locked room)" lockwin python3 -I models/causal_kernel/check_lock_windows.py
step "check_duty_adult (a person's acceptance of a duty seat states adult; the acceptances owed)" dutyadult python3 -I models/causal_kernel/check_duty_adult.py
step "check_counted_voice (a met count is final against its members)" countvoice python3 -I models/causal_kernel/check_counted_voice.py
step "check_deputy_act (a deputy's act counts under its seat)" deputyact python3 -I models/causal_kernel/check_deputy_act.py
step "check_agent_deputy (an agent as a moderator's deputy: an ordinary, a private and a public room)" agentdeputy python3 -I models/causal_kernel/check_agent_deputy.py
step "check_agent_holder (an agent's key as a holder of a duty seat: an ordinary, a private and a public room)" agentholder python3 -I models/causal_kernel/check_agent_holder.py
step "check_stepdown (a second guardian steps down)" stepdown python3 -I models/causal_kernel/check_stepdown.py
step "check_lock_worlds (ordinary rosters, locked)" lockwld python3 -I models/causal_kernel/check_lock_worlds.py
step "poll_count (the count of a choice)"  pollcount python3 -I models/causal_kernel/poll_count.py
step "check_acts (act to policy)"        acts      python3 -I models/causal_kernel/check_acts.py
step "check_charter (licence classes)"   charter   python3 -I models/causal_kernel/check_charter.py
step "check_lone_acts (quarantine, slash, takedown)" loneacts python3 -I models/causal_kernel/check_lone_acts.py
step "check_acts_by_person (an act is its person's)" actsperson python3 -I models/causal_kernel/check_acts_by_person.py
step "check_links (a device and its person)" devlinks python3 -I models/causal_kernel/check_links.py
step "check_device_list (a person's list)" devlist python3 -I models/causal_kernel/check_device_list.py
step "check_named_rows (what a change names)" namedrows python3 -I models/causal_kernel/check_named_rows.py
step "check_next_names (what the next change names)" nextnames python3 -I models/causal_kernel/check_next_names.py
step "check_node_claims (a person's nodes)" nodeclaims python3 -I models/causal_kernel/check_node_claims.py
step "check_removal_audience (who is told)" rmaud python3 -I models/causal_kernel/check_removal_audience.py
step "check_target_assent (the target's yes)" tassent python3 -I models/causal_kernel/check_target_assent.py
step "check_window_person (who took it)" winperson python3 -I models/causal_kernel/check_window_person.py
step "check_lone_silence (signs of life)" lonesil python3 -I models/causal_kernel/check_lone_silence.py
step "check_author_device (the author's devices)" authdev python3 -I models/causal_kernel/check_author_device.py
step "check_signers_presented (who is presented)" signpres python3 -I models/causal_kernel/check_signers_presented.py
step "check_trust_rows (the walk)"       trustrows python3 -I models/causal_kernel/check_trust_rows.py
step "check_resignation (wrap, dissolved)" resign   python3 -I models/causal_kernel/check_resignation.py
step "check_cosigner_end (what a withdrawal ends)" cosignend python3 -I models/causal_kernel/check_cosigner_end.py
step "check_audience (placement)"         audience  python3 -I models/causal_kernel/check_audience.py
step "check_root_placement (a row stating none)" rootplace python3 -I models/causal_kernel/check_root_placement.py
step "family_placement (the pinned table)" famtable python3 -I tools/family_placement.py --check
step "check_agent_removal (the lift)"     agent     python3 -I models/causal_kernel/check_agent_removal.py
step "check_window_rows (#221 ballots)"  winrows   python3 -I models/causal_kernel/check_window_rows.py
step "check_policy_spec (table to spec)" polspec   python3 -I models/causal_kernel/check_policy_spec.py
step "check_agent_seat (no count)"         agentseat python3 -I models/causal_kernel/check_agent_seat.py
step "check_removal_in_force (an end)"     inforce   python3 -I models/causal_kernel/check_removal_in_force.py
step "check_room_keys (a room key's end)"  roomkeys  python3 -I models/causal_kernel/check_room_keys.py
step "room_key_vectors (a room row's door)" rkvec  python3 -I models/causal_kernel/room_key_vectors.py
step "check_key_person (a key's person)"   keyperson python3 -I models/causal_kernel/check_key_person.py --jobs 3
step "check_count_heads (newest heads)"    cheads    python3 -I models/causal_kernel/check_count_heads.py
step "check_roster_merge (one roster)"   rmerge    python3 -I models/causal_kernel/check_roster_merge.py
step "check_self_line (a device list)"   selfline   python3 -I models/causal_kernel/check_self_line.py
step "check_roster_change (change kind)"  rchange   python3 -I models/causal_kernel/check_roster_change.py
step "check_epoch (a room's epochs)"      epoch     python3 -I models/causal_kernel/check_epoch.py
step "check_rosters (one roster)"         rosters   python3 -I models/causal_kernel/check_rosters.py
step "check_consent (consent peer set)"   consent   python3 -I models/causal_kernel/check_consent.py
step "check_attacks (35 attacks)"         attacks   python3 -I models/causal_kernel/check_attacks.py
step "check (order-freeness)"             check     python3 -I models/causal_kernel/check.py
step "check_cut (the cut)"                cut       python3 -I models/causal_kernel/check_cut.py
step "check_roomkey (private rooms)"      roomkey   python3 -I models/causal_kernel/check_roomkey.py
step "fork_check (roster tips)"           fork      python3 -I models/roster_fork/fork_check.py --check
step "fold_check (the fold at tips)"      fold      python3 -I models/roster_fork/fold_check.py
step "check_root (the trust root's fold)"  root      python3 -I models/trust_root/check_root.py
step "check_root under six hash seeds"   rootseed  python3 -I models/trust_root/check_root_seeds.py
step "check_verify_join (Verify joins)"  verifyjoin python3 -I models/trust_root/check_verify_join.py
step "check_root_descent (descent, a counted withdrawal)" rootdescent python3 -I models/trust_root/check_root_descent.py
step "check_manifest (does a manifest row stand)" manifest python3 -I models/causal_kernel/check_manifest.py
step "check_manifest_ends (lines 8 and 16)" manifends python3 -I models/causal_kernel/check_manifest_ends.py
step "check_manifest_rows (a row from rows)" manifrows python3 -I models/causal_kernel/check_manifest_rows.py
step "check_refused_peer (a refused peer)" refpeer   python3 -I models/causal_kernel/check_refused_peer.py
step "check_refused_peer_gather (its gather)" refgath   python3 -I models/causal_kernel/check_refused_peer_gather.py
step "check_agent_consent (an agent under consent)" agcons   python3 -I models/causal_kernel/check_agent_consent.py
step "check_contact_end (a contact's end)" contactend python3 -I models/causal_kernel/check_contact_end.py
step "check_quarantine (what a quarantine withholds)" quarantine python3 -I models/causal_kernel/check_quarantine.py
step "check_one_chat (the one chat of two persons)" onechat python3 -I models/causal_kernel/check_one_chat.py
step "key_plane_model (writer's keys)"    keyplane  python3 -I models/key_plane/key_plane_model.py --check
step "divergence list (counts)"           diverge   python3 -I tools/divergence_counts.py
step "plants name text that is there"   targets   python3 -I tools/kernel_plants_targets.py
step "every break is planted (source)"  planted   python3 -I tools/breaks_planted.py
step "kernel_vectors (the neutral cases, #224)" kvectors python3 -I tools/kernel_vectors.py --check
# the three tables about this repository (data/README.md): each is held to the pages and the code it was read from
step "claims table (data/claims.tsv)"     claims    python3 -I tools/claims_table.py --check
step "ties table (data/ties.tsv)"         ties      python3 -I tools/ties_table.py --check
# the evidence manifest for the Constitution (#184): every row names a function and a test file that exist, at this version (after the ties table: it reads it)
step "evidence table (evidence/cc_impl.tsv)" ccimpl  python3 -I tools/cc_impl.py --check
step "parent paths (data/parent_paths.tsv)" parents python3 -I tools/parent_paths.py --check
step "refusal tokens (evidence/refusal_tokens.tsv)" reftokens python3 -I tools/refusal_tokens.py --check
# Model checks that existed in models/causal_kernel/ but no step ran (added to the run 2026-12-31). Their run times are not
# known yet: the shard table says where each runs, and the times are to be read from the first run and written there.
step "check_admission (not run before)"  m_admission python3 -I models/causal_kernel/check_admission.py
step "check_blind (not run before)"     m_blind python3 -I models/causal_kernel/check_blind.py
step "check_blob (not run before)"      m_blob python3 -I models/causal_kernel/check_blob.py
step "check_claims (not run before)"    m_claims python3 -I models/causal_kernel/check_claims.py
step "check_commit (not run before)"    m_commit python3 -I models/causal_kernel/check_commit.py
step "check_config (not run before)"    m_config python3 -I models/causal_kernel/check_config.py
step "check_consent_state (not run before)"  m_consent_state python3 -I models/causal_kernel/check_consent_state.py
step "check_copy (not run before)"      m_copy python3 -I models/causal_kernel/check_copy.py
step "check_erasure (not run before)"   m_erasure python3 -I models/causal_kernel/check_erasure.py
step "check_offered_again"              m_offered_again python3 -I models/causal_kernel/check_offered_again.py
step "check_row_shape"                  m_row_shape python3 -I models/causal_kernel/check_row_shape.py
step "check_session"                    m_session python3 -I models/causal_kernel/check_session.py
step "check_agent_keys"                 m_agent_keys python3 -I models/causal_kernel/check_agent_keys.py
step "check_agent_keys_seat"            m_agent_keys_seat python3 -I models/causal_kernel/check_agent_keys_seat.py
step "check_agent_keys_rooms"           m_agent_keys_rooms python3 -I models/causal_kernel/check_agent_keys_rooms.py
step "check_agent_owner_row"            m_agent_owner_row python3 -I models/causal_kernel/check_agent_owner_row.py
step "check_owed"                       m_owed python3 -I models/causal_kernel/check_owed.py
step "check_token_reasons (the reasons of the yes-or-no functions)" tokenreasons python3 -I models/causal_kernel/check_token_reasons.py
step "check_family_lone_admit (not run before)"  m_family_lone_admit python3 -I models/causal_kernel/check_family_lone_admit.py
step "check_half_binding (not run before)"  m_half_binding python3 -I models/causal_kernel/check_half_binding.py
step "check_kept (not run before)"      m_kept python3 -I models/causal_kernel/check_kept.py
step "check_key_grant (not run before)"  m_key_grant python3 -I models/causal_kernel/check_key_grant.py
step "check_location (not run before)"  m_location python3 -I models/causal_kernel/check_location.py
step "check_mls (not run before)"       m_mls python3 -I models/causal_kernel/check_mls.py
step "check_moderation (not run before)"  m_moderation python3 -I models/causal_kernel/check_moderation.py
step "check_owner_lane (not run before)"  m_owner_lane python3 -I models/causal_kernel/check_owner_lane.py
step "check_planes (not run before)"    m_planes python3 -I models/causal_kernel/check_planes.py
step "check_recall_union (not run before)"  m_recall_union python3 -I models/causal_kernel/check_recall_union.py
step "check_regime (not run before)"    m_regime python3 -I models/causal_kernel/check_regime.py
step "check_revision (not run before)"  m_revision python3 -I models/causal_kernel/check_revision.py
step "check_revoke_all (not run before)"  m_revoke_all python3 -I models/causal_kernel/check_revoke_all.py
step "check_signers (not run before)"   m_signers python3 -I models/causal_kernel/check_signers.py
step "check_study (not run before)"     m_study python3 -I models/causal_kernel/check_study.py
step "check_withdraws (not run before)"  m_withdraws python3 -I models/causal_kernel/check_withdraws.py
# CI sets CHECK_SKIP_CRATE=1: there crate.yml's own jobs make the scene files, build the crate (host, no_std, wasm, the docs) and run its
# tests and this conformance step, on runners of their own; here all that would be done a second time.
if [ "${CHECK_SKIP_CRATE:-}" = 1 ] && [ "$mode" != list ]; then
  step_env_skip "kernel_fixtures (fixtures current)" fixtures "CHECK_SKIP_CRATE=1: run elsewhere (in CI, crate.yml's fixtures job)"
  step_env_skip "ciris-kernel build (no_std)" crate "CHECK_SKIP_CRATE=1: run elsewhere (in CI, crate.yml's test and nostd jobs)"
  step_env_skip "ciris-kernel conformance" conform "CHECK_SKIP_CRATE=1: run elsewhere (in CI, crate.yml's test and nostd jobs)"
else
  step "kernel_fixtures (fixtures current)"  fixtures  python3 -I tools/kernel_fixtures.py --check
  step "ciris-kernel build (no_std)"         crate     bash tools/kernel_crate_build.sh
  step "ciris-kernel conformance"            conform   bash tools/kernel_conformance.sh
fi
# CI sets CHECK_SKIP_PLANTS=1: there the plants run as parallel jobs of crate.yml (tools/kernel_crate_plants.sh
# says why), and this step would run them all again, one after another.
if [ "${CHECK_SKIP_PLANTS:-}" = 1 ] && [ "$mode" != list ]; then
  step_env_skip "ciris-kernel plants" plants "CHECK_SKIP_PLANTS=1: run elsewhere (the build box; crate.yml's plants jobs are manual)"
else
  step "ciris-kernel plants"                 plants    bash tools/kernel_crate_plants.sh
fi
step "tla (TLC, nine specs, plants)"       tla       bash tools/tla_check.sh

echo "---"
if [ "$mode" != run ]; then
  if [ "$mode" = list ]; then
    for nm in "${!SHARD_OF[@]}"; do [ -n "${SEEN[$nm]:-}" ] || { echo "stale: shard_set names $nm, which is not a step"; badshard=$((badshard + 1)); }; done
    for sh in $shard_names; do
      c=0; for nm in "${!SHARD_OF[@]}"; do [ "${SHARD_OF[$nm]}" = "$sh" ] && c=$((c + 1)); done
      echo "shard $sh: $c steps"
    done
    echo "steps listed: ${#SEEN[@]}"
  fi
  [ -n "$dup" ] && { echo "named in two shard_set lines:$dup"; badshard=$((badshard + 1)); }
  [ $badshard -eq 0 ] && exit 0 || { echo "$badshard shard problems"; exit 1; }
fi
[ -n "$dup" ] && { echo "FAIL  named in two shard_set lines:$dup"; bad=$((bad + 1)); rc=1; }
if [ $badshard -gt 0 ]; then bad=$((bad + badshard)); rc=1; fi
[ -n "$shard" ] && echo "shard $shard: ran $n steps, left $skipped to the other shards"
if [ $keep -eq 1 ]; then
  [ -d "$logs/proofs" ] && sed -i -e "s#$root#<repo>#g" -e "s#$HOME#<home>#g" "$logs"/proofs/* 2>/dev/null
  [ $rc -eq 0 ] && echo "all $n steps passed; the run is kept in $logs" || echo "$bad of $n steps did not pass; the run is kept in $logs"
elif [ $rc -eq 0 ]; then
  echo "all $n steps passed"
  rm -rf "$logs"
else
  echo "$bad of $n steps did not pass; logs kept in $logs"
fi
exit $rc
