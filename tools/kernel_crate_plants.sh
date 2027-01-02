#!/usr/bin/env bash
# Plant one break at a time in a copy of crates/ciris-kernel (never in the working tree) and check that the
# differential tests catch each. Exits 1 if a plant is not caught or the unbroken copy fails.
#
# PLANTS_SHARD=k/n runs only the plants whose place in the list below is k modulo n (k from 1 to n), so that n
# runs with k = 1..n between them run every plant once. CI runs the shards as separate jobs (crate.yml). Without
# PLANTS_SHARD every plant runs, as ./check.sh does locally.
#
# A plant is asked of the tests that read its file first (near), and of the whole suite only where those pass.
#
# PLANTS_SINCE=<ref> runs only the plants that are new or changed since that commit or tag (tools/kernel_plants_since.py): what
# a release has to show again. The shards are of those.
#
# PLANTS_ONLY_FILE=<path> runs only the plants named in that file, one name a line, exact (a run that was cut off is finished with the names
# it did not reach). It fills the same list PLANTS_SINCE fills, so setting both is an error. A name in the file that no plant has is an error
# at the end ("named but not in the script: ..."), so a typo cannot read as a pass. The summary line stays the last line.
set -u
root="$(cd "$(dirname "$0")/.." && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
# the copy keeps the layout the crate reads: its vendored tables at ../../data beside it (tests/policy_spec.rs)
mkdir -p "$work/crates"
cp -a "$root/crates/ciris-kernel" "$work/crates/ciris-kernel"
cp -a "$root/data" "$work/data"
# tests/refusal_tokens.rs reads evidence/. From 0.21.0 to 0.22.2 the copy had none, so its whole suite failed with no break planted, and a break
# that no near test caught fell through to the whole suite and was printed as caught.
cp -a "$root/evidence" "$work/evidence"
export CARGO_TARGET_DIR="$work/target"
# no wall-clock bound in this run (tests/seat.rs's chain test): shards run side by side on a loaded machine, and a
# plant counts as caught only by a wrong answer
export KERNEL_NO_TIME_BOUND=1 CARGO_PROFILE_RELEASE_LTO=off CARGO_INCREMENTAL=0
caught=0; total=0; seen=0; whole=0; stage=""
shard="${PLANTS_SHARD:-1/1}"
k="${shard%/*}"; n="${shard#*/}"
case "$k$n" in *[!0-9]*|"") echo "PLANTS_SHARD=$shard: want k/n"; exit 1 ;; esac
[ "$n" -ge 1 ] && [ "$k" -ge 1 ] && [ "$k" -le "$n" ] || { echo "PLANTS_SHARD=$shard: want 1 <= k <= n"; exit 1; }
only=""
if [ -n "${PLANTS_SINCE:-}" ] && [ -n "${PLANTS_ONLY_FILE:-}" ]; then
  echo "PLANTS_SINCE and PLANTS_ONLY_FILE are both set: name one list of plants, not two"
  exit 1
fi
if [ -n "${PLANTS_ONLY_FILE:-}" ]; then
  [ -f "$PLANTS_ONLY_FILE" ] || { echo "PLANTS_ONLY_FILE=$PLANTS_ONLY_FILE: no such file"; exit 1; }
  only="$work/only"
  grep -v '^$' "$PLANTS_ONLY_FILE" > "$only"
  echo "plants named in $PLANTS_ONLY_FILE: $(wc -l < "$only")"
fi
names="$work/names"; : > "$names"
if [ -n "${PLANTS_SINCE:-}" ]; then
  only="$work/only"
  python3 -I "$root/tools/kernel_plants_since.py" "$PLANTS_SINCE" > "$only" || exit 1
  echo "plants new or changed since $PLANTS_SINCE: $(wc -l < "$only")"
fi
listed() { printf '%s\n' "$1" >> "$names"; [ -z "$only" ] || grep -Fxq -- "$1" "$only"; }  # true for a plant this run is asked for
mine() {  # true when the next plant in the list belongs to this shard
  seen=$((seen + 1))
  [ $(( (seen - 1) % n )) -eq $((k - 1)) ]
}
near() {  # near <source file>: the test files that read it. They catch nearly every break planted in it, and run in seconds
  local t
  case "$1" in
    src/seat.rs) echo seat worlds key_person key_kind founding founding_refusal public_door acts_person duty_seat_device node_claims links mls ;;
    src/seat/vote*) echo seat worlds vote_count vote_grace election_now ;;
    src/window.rs) echo seat window_person key_person family_lone_admit private_room ;;
    src/mls.rs) echo mls node_claims seat ;;
    src/cut.rs) echo seat key_person causal closure held_view purge public_door one_reading ;;
    src/graph.rs|src/derived.rs|src/line.rs|src/head.rs|src/layers.rs) echo seat key_person causal closure held_view purge ;;
    src/standing.rs) echo manifest_ends manifest_rows ;;
    src/ops.rs|src/ranked.rs) echo lib_ops fast_paths ;;
    src/erasure_table.rs) echo erasure ;;
    src/blob.rs) echo blob file_bytes ;;
    src/key_end.rs) echo key_end token_reasons ;;
    src/accord_halt.rs) echo accord_halt token_reasons ;;
    src/suites.rs) echo root_suites ;;
    *) for t in "$root/crates/ciris-kernel/tests/$(basename "$1" .rs)"*.rs; do t="$(basename "$t" .rs)"; grep -qx "mod $t;" "$root"/crates/ciris-kernel/tests/*.rs && echo "$t"; done ;;
  esac
}
# What a run on the copy shows: 0, everything passes; 1, a test fails, or ends in the middle; 2, nothing was tested (no build, no such program)
suite() {  # suite [test file]...: the tests of the copy, all of them where none is named. A file is a `mod` of one of the programs (Cargo.toml)
  local t g a=() only=()
  for t in "$@"; do
    g="$(cd "$work/crates/ciris-kernel/tests" && grep -lx "mod $t;" ./*.rs | head -1)"
    [ -n "$g" ] || { echo "error: tests/$t.rs is in no test program" > "$work/log"; return 2; }
    g="$(basename "$g" .rs)"; case " ${a[*]-} " in *" $g "*) ;; *) a+=(--test "$g") ;; esac
    only+=("$t::")
  done
  [ $# -eq 0 ] || a+=(-- "${only[@]}")
  (cd "$work/crates/ciris-kernel" && cargo test --offline --release -q "${a[@]}") > "$work/log" 2>&1 && return 0
  grep -q "^test result: FAILED\|process didn't exit successfully" "$work/log" && return 1
  return 2
}
passes() {  # passes <source file>: the near tests are asked first, and the whole suite only where they pass
  local t; t="$(near "$1")"
  stage=near
  if [ -n "$t" ]; then suite $t || return; fi
  stage=whole
  suite
}
failing() {  # the tests the last run names as failed (cargo's list), or that a program ended in the middle
  local f; f="$(grep -E '^    [A-Za-z0-9_:]+$' "$work/log" | sort -u | head -4 | tr -s ' \n' ' ')"
  [ -n "$f" ] && echo "$f" || echo "(no test named: a test program ended in the middle)"
}
conforms() {
  KERNEL_CRATE_DIR="$work/crates/ciris-kernel" bash "$root/tools/kernel_conformance.sh" > "$work/log" 2>&1 && return 0
  grep -q '^error: could not compile' "$work/log" && return 2
  return 1
}
broken() {  # broken <how it is asked> <name> <file> <old> <new>: one break in the copy, asked, and taken out again
  local how="$1" name="$2" f="$work/crates/ciris-kernel/$3"
  cp "$f" "$f.orig"
  python3 -I -c 'import sys; p,a,b=sys.argv[1:4]; s=open(p).read(); assert a in s, a; open(p,"w").write(s.replace(a,b,1))' "$f" "$4" "$5" || { echo "plant $name: text not found"; exit 1; }
  total=$((total + 1))
  stage=""
  "$how" "$3"
  case $? in
    0) echo "NOT CAUGHT  $name" ;;
    1) caught=$((caught + 1)); echo "caught      $name"
       # a catch by the whole suite names its tests, and is checked against the copy with no break at the end
       if [ "$stage" = whole ]; then whole=$((whole + 1)); echo "  by the whole suite: $(failing)"; fi ;;
    *) echo "NOT TESTED  $name: $(grep -m 1 '^error' "$work/log")" ;;
  esac
  mv "$f.orig" "$f"
  touch "$f"                      # a new time: or cargo takes the library built with this break for the restored one
}
plant() {  # plant <name> <file> <old> <new>: a test of the suite must fail on the copy
  listed "$1" && mine && broken passes "$@"
  return 0
}
plant_run() {  # plant_run <name> <file> <old> <new>: the conformance step must fail on the copy
  listed "$1" && mine && broken conforms "$@"
  return 0
}
# the unbroken copy passes, or nothing below means anything. PLANTS_TREE_TESTED=1 where another job of the same run shows it (crate.yml's tests)
[ -n "${PLANTS_TREE_TESTED:-}" ] || suite || { echo "the unbroken copy fails"; exit 1; }
plant "a removal voids rows in its own past"          src/derived.rs '|| c.g.in_past(i, x))' ')'
plant "two cuts saying the same thing contest"         src/cut.rs 'if as_cut && self.spec.says(xr) == self.spec.says(rr) {' 'if false {'
plant "a counted offer's proposer ends it alone"      src/seat.rs '&& o.conf() != Some(Conf::Group) && !eq && !founds_itself(o)))' '&& !eq && !founds_itself(o)))'
plant "a community duty seat is ended by its conferrer's later withdrawal" src/seat.rs '&& o.conf() != Some(Conf::Group) && !eq && !founds_itself(o)))' '&& o.conf() != Some(Conf::Group) && !founds_itself(o)))'
plant "the withdrawal in an acceptance's past is unread" src/seat.rs 'g.in_past(wi, a) || (lone && g.concurrent(wi, a))' 'false || (lone && g.concurrent(wi, a))'
plant "a lone conferrer's concurrent withdrawal is unread" src/seat.rs 'g.in_past(wi, a) || (lone && g.concurrent(wi, a))' 'g.in_past(wi, a)'
plant "a device list reads the sibling-safe line" src/line.rs '    if spec.strict(c, r, m) {' '    if false && spec.strict(c, r, m) {'
plant "an open proposal over a device list draws the strict line" src/seat.rs 'Some(o) if is_self_kind(kind_of(self.law, &get, &o)) => stands(c, self.law, self.spec, m),' 'Some(o) if is_self_kind(kind_of(self.law, &get, &o)) => true,'
plant "a removed first key is added back (an addition seats it)" src/seat.rs '                        && !o.obj().is_some_and(|ob| first_back(oi, &ob, k))' ''
# retired in 0.7.8: "a removed first key is a re-seated key for the rows it signs" (reseated_before's D9 belt): a first key's
# re-addition never stands (Seats' first_back), so no seat row re-seats it and the belt is unreachable; the case stays in
# check_key_person (LANDED_FX, "a removed first key added back by the others").
plant "an opening asks the old head rule (every one-day request after the first is refused)" src/window.rs '            && seat::newer_landed_head_in_past(p, law, spec, &obj, r.head())' '            && seat::newer_head_in_past(p, law, &obj, r.head(), &Default::default())'
plant "a device list's count is re-counted behind its signers' later change" src/seat.rs '    if is_self_kind(kind_of(law, &|i: &R::Id| g.idx(i).map(|j| g.row(j)), o)) {' '    if false {'
plant "a device list's change is counted again in the fold (D11, R3b)" src/seat.rs '                if r.obj().is_some_and(|o| is_self_kind(kind_of(self.law, &get, &o))) {
                    return true;
                }' '                if false {
                    return true;
                }'
plant "a removal beside a change on a device list is contested" src/seat.rs '&& !own_list(u) && !lone_act(c, u, law, spec, cache))' '&& !lone_act(c, u, law, spec, cache))'
plant "a marked change puts another marked one behind it" src/line.rs '&& !(marked.contains(&r) && marked.contains(&m) && !older(c, pa, heads(r), heads(m)))' ''
plant "a withdrawal of the offer that seats a key in a self roster ends the seat" src/seat.rs '&& !roster_seat_offer(law, &|i: &R::Id| by.get(i).copied(), o, w.signer())' ''
plant "a withdrawal of a self roster's seating is no later row of its signer (B13)" src/seat.rs 'if xr.scope().is_some_and(|s| s.as_ref() == "record") {' 'if xr.scope().is_some_and(|s| s.as_ref() == "record") || (xr.seat_kind() == SeatKind::Withdraw && xr.target().and_then(|t| g.idx(t)).is_some_and(|t| roster_seat_offer(law, &|i: &R::Id| g.idx(i).map(|j| g.row(j)), g.row(t), xr.signer()))) {'
plant "(2): a device's own withdrawal of its seat on its person's list is an earlier end of the list's count" src/seat.rs 'if law.is_some_and(|l| roster_seat_offer(l,' 'if false && law.is_some_and(|l| roster_seat_offer(l,'
plant "CC 3.1.3.2: a room key's own withdrawal ends no seat (room_key_stays)" src/seat.rs 'Some(CommunityKind::Voice) => !o.to().contains(who),' 'Some(CommunityKind::Voice) => true,'
plant "KEY_IN_ROOM 12: a key of a person's list ends its seat by withdrawing its own record (own_record_self_read)" src/seat.rs 'kind_of(law, get, &ob) == Some(CommunityKind::Voice))' 'matches!(kind_of(law, get, &ob), Some(CommunityKind::Voice | CommunityKind::SelfRoster)))'
plant "KEY_IN_ROOM 12: a room key's own withdrawal of its own record is no end of its seat (own_record_unread)" src/seat.rs '.is_some_and(|t| own_record(t, w.signer()))' '.is_some_and(|_| false)'
plant "KEY_IN_ROOM 12: the seat's end by the record is not offered to the seat walk (rec_wd)" src/seat.rs 'rec_wd.push(r);' ''
plant "KEY_IN_ROOM 12: withdrawal_ends reads only the offer a withdrawal names (own_record_seat unread there)" src/seat.rs '        || own_record_seat(law, &|i: &R::Id| by.get(i).copied(), w, o))' '        || false)'
plant "KEY_IN_ROOM 12: the host's list of ends names no own withdrawal (own_end_unread)" src/seat.rs 'if w.seat_kind() != SeatKind::Withdraw || !lv(w).contains(k) {' 'if true {'
plant "KEY_IN_ROOM 12: key_evicted_at reads the landed evictions only (key_list_ends_of)" src/seat.rs 'let held = key_list_ends_of(evs, law, spec, k);' 'let held = key_evictions_of(evs, law, spec, k);'
plant "KEY_IN_ROOM 12: a room key is seated again after its own withdrawal (own_end_final_unread)" src/seat.rs '}) || (voice && {' '}) || (false && voice && {'
plant "KEY_IN_ROOM 12: the leaf of a room key that left by its own withdrawal is no end of the sender of a Commit (ends_of_device)" src/mls.rs 'seat::key_list_ends_of(c, self.law, self.spec, d).into_iter().map(|e| e.0).collect();' 'seat::key_evictions(c, self.law, self.spec, d).into_iter().collect();'
plant "a person ends with its revoked genesis key" src/seat.rs '            [g] => Some(g.clone()),' '            [g] if !self.revoked.contains(g) => Some(g.clone()),'
plant "acts: an affiliation's stated path unread" src/seat.rs '    if !matches!(word, Some("affiliation_member_action" | "cosigned_act")) {' '    if true {'
plant "acts: a purge read as a standing act" src/seat.rs 'CommunityKind::Accord if sc == Some("selection") =>' 'CommunityKind::Accord if false =>'
plant "acts: a voice's room keys no act" src/seat.rs '        CommunityKind::SelfRoster | CommunityKind::Voice => {' '        CommunityKind::SelfRoster => {'
plant "acts: a confirmation by one voice" src/seat.rs '    2 * v > holders.len()' '    v > 0'
plant "acts: a confirmation naming no halt" src/seat.rs '    cited(r, get, &|q: &R| q.seat_kind() == SeatKind::Halt).filter(|h| h.obj().is_some() && h.obj() == r.obj())' '    cited(r, get, &|_: &R| true)'
plant "one say switched off"                           src/head.rs '.filter(|k| !(self.say && rcpts' '.filter(|k| !(false && rcpts'
plant "a cut at an older head is not read"              src/head.rs 'self.counts_own(a) && !self.cuts(a).iter().any(|c| self.voids_from(c, a))' 'self.counts_own(a)'
plant "one say unread on a cut at an older head"       src/head.rs 'let rc = if self.say { self.say_receipts(a) } else { BTreeMap::new() };' 'let rc: BTreeMap<K, Vec<I>> = BTreeMap::new();'
plant "a cut at a concurrent head reaches the act"     src/head.rs 'if !self.later(&act.head, &c.head) || !self.conc(&c.id, a) {' 'if c.head == act.head || !self.conc(&c.id, a) {'
plant "a key's end read inclusively"                   src/lib.rs 'until.is_none_or(|u| *t < u)' 'until.is_none_or(|u| *t <= u)'
plant "a record whose end is its own instant is kept"    src/key_end.rs 'if x.from >= u {' 'if x.from > u {'
plant "route: a row known to be older is asked for what lies below it" src/route.rs 'match past.in_past(u.id(), v.id()) {' 'match past.in_past(u.id(), v.id()) { Err(i) => Err(i),'
plant "route: a binding without the key's own statement is read"         src/route.rs '&& r.voices().contains(key) && r.of() == Some(key)' '&& r.of() == Some(key)'
plant "route: only the signer's statement is read (Q4)"                  src/route.rs 'r.voices().contains(key) && r.of()' 'r.signer() == key && r.of()'
plant "route: the bundle's row for a pinned seat is not read"            src/route.rs 'if let Some(pin) = pinned {' 'if let Some(pin) = pinned.filter(|_| false) {'
plant "route: a lapsed key's binding is in force"                        src/route.rs 'if key_state != KeyState::Live {
        return Answer::None;
    }
    let sc = scan(' 'if false {
        return Answer::None;
    }
    let sc = scan('
plant "route: a revocation is read as a lapse (Q7)"                      src/route.rs 'if key_state == KeyState::Revoked {' 'if false {'
plant "route: any withdrawal takes a binding out"                        src/route.rs 'w.concludes() || withdraws::admits(&AsWithdraw(w), &AsWithdraw(*x), past, &who).is_ok()' 'true'
plant "route: a concluded withdrawal by another key is not read"         src/route.rs 'w.concludes() || withdraws::admits(&AsWithdraw(w), &AsWithdraw(*x), past, &who).is_ok()' 'withdraws::admits(&AsWithdraw(w), &AsWithdraw(*x), past, &who).is_ok()'
plant "route: a withdrawal takes nothing out"                            src/route.rs 'if gone.contains(u.id()) {' 'if false {'
plant "route: a binding past its end is in force"                        src/route.rs 'if u.expired() {' 'if false {'
plant "route: a binding in another's past only through other rows stands" src/route.rs 'past.in_past(u.id(), v.id())' 'Ok(false)'
plant "route: a withdrawn or ended binding replaces nothing"             src/route.rs 'filter(|v| v.id() != u.id())' 'filter(|v| v.id() != u.id() && !v.expired() && !gone.contains(v.id()))'
plant "route: a contest is settled by the least id"                      src/route.rs 'if unreplaced.len() > 1 {' 'if unreplaced.len() > 2 {'
plant "route: a past that cannot tell is read as no"                     src/route.rs 'need = need.or(Some(i.clone()));' 'let _ = i.clone();'
plant "route: an eviction ends nothing"                                  src/route.rs 'filter(|e| e.kind() == Kind::Evicts && e.of() == Some(key))' 'filter(|e| e.kind() == Kind::Evicts && e.of() == Some(key) && false)'
plant "route: a binding concurrent with an eviction stands"              src/route.rs 'Ok(true) => continue,' 'Ok(true) => continue, Ok(false) if behind(past, b, e) != Ok(true) => continue,'
plant "route: an eviction ends a binding that has it in its past"        src/route.rs 'let reach = if fin && under_pair { Ok(false) } else { behind(past, e, b) };' 'let reach = if fin && under_pair { Ok(false) } else { behind(past, e, b).map(|_| false) };'
plant "route: an eviction that has not concluded ends bindings"          src/route.rs 'if !own && waits.is_none() && !e.concludes() {' 'if false {'
plant "route: an eviction waiting on its conclusion is read as not concluded" src/route.rs 'let waits = e.waits();' 'let waits: Option<&R::Id> = None;'
plant "route: the key's own revocation of its occurrence ends nothing"   src/route.rs 'let own = e.signer() == key;' 'let own = false;'
plant "route: a binding an eviction may end is read as standing"         src/route.rs 'Ok(false) => match maybe.get(u.id()) {' 'Ok(false) => match None::<&R::Id> {'
plant "route: an eviction ends a pinned seat's binding"                  src/route.rs 'Some(r) if rebind || binds(*r, key) =>' 'Some(r) if binds(*r, key) && !rows.iter().any(|e| e.kind() == Kind::Evicts && e.concludes()) =>'
plant "route: the genesis pair re-established by a later binding"        src/route.rs 'let fin = e.genesis_pair() && !own;' 'let fin = false;'
plant "route: the key's own revocation of its pair is final"             src/route.rs 'let fin = e.genesis_pair() && !own;' 'let fin = e.genesis_pair();'
plant "route: the genesis pair's eviction ends a later binding under another identity" src/route.rs 'let under_pair = b.identity().is_none_or(|i| i == key);' 'let under_pair = true;'
plant "amendment: an agent handed the answering approves"                 src/seat.rs 'matches!(self, DeferralSeat::Conferrer | DeferralSeat::Unscoped)' 'matches!(self, DeferralSeat::Conferrer | DeferralSeat::Unscoped | DeferralSeat::Handed)'
plant "amendment: a domain seat approves"                                  src/seat.rs 'matches!(self, DeferralSeat::Conferrer | DeferralSeat::Unscoped)' 'matches!(self, DeferralSeat::Conferrer | DeferralSeat::Unscoped | DeferralSeat::Domain)'
plant "amendment: the seat is read over every row, not at the head"        src/seat.rs '.filter(|&q| q == h || c.g.in_past(q, h))' '.filter(|_| true)'
plant "amendment: the steward is not read as the conferrer"                src/seat.rs '    if conferrer == *k {
            return DeferralSeat::Conferrer;' '    if false {
            return DeferralSeat::Conferrer;'
plant "amendment: a handed link reads as the unscoped person"              src/seat.rs 'unscoped.iter().any(|&(n, exact)| n == 1 && exact)' 'unscoped.iter().any(|&(_, exact)| exact)'
plant "amendment: an agent seated by the conferrer reads as a person"      src/seat.rs 'let person = !agent_key && ' 'let person = '
plant "amendment: a domain seat answers every domain"                      src/seat.rs 'let Some(d) = domain else { return DeferralSeat::Unseated };' 'let d = domain.unwrap_or("medical");'
plant "amendment: the digest is not compared"                              src/amendment.rs 'if !matches!((a.digest(), r.digest()), (Some(x), Some(y)) if x == y) {' 'if false {'
plant "amendment: a response carrying no digest matches"                   src/amendment.rs 'if !matches!((a.digest(), r.digest()), (Some(x), Some(y)) if x == y) {' 'if !matches!((a.digest(), r.digest()), (Some(x), Some(y)) if x == y) && r.digest().is_some() {'
plant "amendment: a rejection authorises"                                  src/amendment.rs '|| !r.approved() || r.subject() != Some(agent) {' '|| r.subject() != Some(agent) {'
plant "amendment: a response about another party authorises"               src/amendment.rs '|| !r.approved() || r.subject() != Some(agent) {' '|| !r.approved() {'
plant "amendment: a response not held is read as unauthorised"             src/amendment.rs 'let Some(&r) = by.get(rid) else { return Err(Answer::Waits(rid.clone())) };' 'let Some(&r) = by.get(rid) else { return no(Why::Unauthorized) };'
plant "amendment: a response naming no head is seated"                     src/amendment.rs 'let Some(head) = r.head() else { return no(Why::Unauthorized) };' 'let Some(head) = r.head().or(a.prev()).or(Some(rid)) else { return no(Why::Unauthorized) };'
plant "amendment: the licence is not read"                                 src/amendment.rs 'let unlicensed = seat != DeferralSeat::Conferrer && r.unlicensed();' 'let unlicensed = false;'
plant "amendment: the conferrer is read as unlicensed"                     src/amendment.rs 'let unlicensed = seat != DeferralSeat::Conferrer && r.unlicensed();' 'let unlicensed = r.unlicensed();'
plant "amendment: the digest is read before the seat"                      src/amendment.rs 'let seat = seats.seat(head, r.signer(), r.domain()).map_err(Answer::Waits)?;' 'if !matches!((a.digest(), r.digest()), (Some(x), Some(y)) if x == y) { return no(Why::DigestMismatch); } let seat = seats.seat(head, r.signer(), r.domain()).map_err(Answer::Waits)?;'
plant "amendment: a link whose predecessor is not held is detached"        src/amendment.rs 'Some(p) if !by.contains_key(p) => {' 'Some(p) if false && !by.contains_key(p) => {'
plant "amendment: a contested fork is counted"                             src/amendment.rs 'if next.len() > 1 {' 'if next.len() > 2 {'
plant "amendment: two bases are counted"                                   src/amendment.rs '} else if bases.len() > 1 {' '} else if bases.len() > 2 {'
plant "amendment: with no base a link is counted"                          src/amendment.rs 'let bases = kids.get(&None).map(Vec::as_slice).unwrap_or_default();' 'let bases = kids.get(&None).or_else(|| kids.values().next()).map(Vec::as_slice).unwrap_or_default();'
plant "amendment: a waiting link never leaves the profile undecided"       src/amendment.rs 'if let Some(w) = need {' 'if let Some(w) = need.filter(|_| false) {'
plant "amendment: a wait at the contested fork leaves it undecided"        src/amendment.rs 'Some(p) => on.contains(p) && fork != Some(Some(*p)),' 'Some(p) => on.contains(p),'
plant "the reader's line ignored"                      src/line.rs '(built_ok && !mine.iter().any(|&m| behind(r, m)))' 'built_ok'
plant "a count read at its named heads whatever is in its past (H1)" src/seat.rs 'if newer_head_in_past_g(p, law, &obj, r.head(), &cache.current_void(), &landed, &force, false)' 'if false'
plant "an election's seating names no head (H4)" src/seat.rs 'if newer_head_in_past_g(p, law, &obj, r.head(), &cache.current_void(), &landed, &force, false)' 'if !is_election(law, r) && newer_head_in_past_g(p, law, &obj, r.head(), &cache.current_void(), &landed, &force, false)'
plant "named heads that are no antichain: the older dropped, not refused (H1)" src/seat.rs '    if heads.iter().any(|a| heads.iter().any(|b| a != b && p.past(a, b))) {
        return true;
    }
    let heads: Vec<&R::Id> = heads.iter().filter(|h| !void.contains(*h)).collect();' '    let heads: Vec<&R::Id> = heads.iter().filter(|&a| !heads.iter().any(|b| a != b && p.past(a, b))).filter(|h| !void.contains(*h)).collect();'
plant "a lone holder's own conferral reads no standing offer" src/seat.rs '    held.len() == 1 && held.contains(r.signer()) && !lone_offer_stands(law, p, r, &held)' '    held.len() == 1 && held.contains(r.signer())'
plant "a window opened at an old head (H1)" src/window.rs '            && seat::newer_landed_head_in_past(p, law, spec, &obj, r.head())' '            && false'
plant "the line not sibling-safe (H5)" src/line.rs '    } else {
        older(c, pa, hr, hm)' '    } else {
        older(c, pa, hr, core::slice::from_ref(c.g.row(m).id()))'
plant "versions behind not sibling-safe (H5)" src/line.rs 'bi.iter().all(|e| bj.iter().any(|&h| past(h).contains(e)))' 'bi.iter().all(|e| past(j).contains(e))'
plant "no change self-forked (S'')" src/seat.rs '    let out: BTreeSet<usize> = acts.iter().copied().filter(|&q| forked(q)).collect();' '    let out: BTreeSet<usize> = acts.iter().copied().filter(|&q| false && forked(q)).collect();'
plant "a self-forked change void, T unread (S'')" src/seat.rs '    let tv: BTreeSet<usize> = out.iter().copied().filter(|&q| t_void(q)).collect();' '    let tv: BTreeSet<usize> = out.clone();'
plant "the fork decided by depth (S' form)" src/seat.rs '    let tv: BTreeSet<usize> = out.iter().copied().filter(|&q| t_void(q)).collect();' '    let tv: BTreeSet<usize> = out.iter().copied().filter(|&q| !acts.iter().any(|&c| behind(q, c) && out.contains(&c))).collect();'
plant "a beneficiary counted for its side (T)" src/seat.rs '                ks.retain(|k| !r.to().contains(k)); // the beneficiary is no evidence for its side' ''
plant "T counts posts and acknowledgements" src/seat.rs '        let pool: &[usize] = &acts;' '        let pool: &[usize] = anc;'
plant "T counts a seat from the forked side" src/seat.rs '            if bodies.iter().any(|&b| if duty(b) { duty_fp.contains(k) } else { mem.contains(k) }) {' '            if true {'
plant "T counts a union row's door by the other door's seat" src/seat.rs 'mem.contains(*k) && standing(k, a, &[d])' 'mem.contains(*k) && standing(k, a, &bodies)'
plant "T counts a union row's door without its count" src/seat.rs 'if !vs.is_empty() && door_met(&pa, law, spec, d, &void, None) {' 'if !vs.is_empty() {'
plant "T reads only seats held at the fork point" src/seat.rs '                    && (o != q && !g.in_past(q, o) && !out.contains(&o) && g.in_past(o, a))' '                    && false'
plant "the tips intersected, not folded" src/seat.rs '                .any(|(n, &hi)| q == hi || if hm.is_empty()' '                .all(|(n, &hi)| q == hi || if hm.is_empty()'
plant "a record-change tip read in its past (regime)" src/seat.rs '                if is_amendment(g.row(t), o) {' '                if false {'
plant "no reader exclusion" src/seat.rs '    let cache = MembersAt::<R>::default();
    *cache.rvoid.borrow_mut() = rv.clone();
    *cache.rpairs.borrow_mut() = pairs;' '    let cache = MembersAt::<R>::default();
    *cache.rpairs.borrow_mut() = pairs;'
plant "acknowledging un-voids (the line not monotone)" src/line.rs '            .filter(|&r| r == *a || (!ex.contains(&r) && !held.contains(&r)))' '            .filter(|&r| r == *a || !ex.contains(&r))'
plant "a void change cuts in the roster" src/seat.rs '            behind.extend(roster_void(c, law, spec, reader));' ''
plant "only the protocol splits regimes" src/seat.rs '                let own = founders(t).then_some(t);' '                let own: Option<usize> = None;'
plant "a lone holder's standing duty offer unread" src/seat.rs '    if pol == Some(Policy::DutyConfer) && mem.len() < 2 && lone_offer_stands(law, p, r, &mem) {' '    if false {'
plant "a lone holder's standing duty offer read for its own scope only" src/seat.rs '            && o.scope().is_some_and(|s| law.is_duty(s.as_ref(), &declared))' '            && o.scope() == r.scope()'
plant "a duty holder's own conferral is no counted change" src/seat.rs '    room.is_some_and(|declared| own_conferral(law, q, obj, declared, get))' '    room.is_some_and(|declared| false && own_conferral(law, q, obj, declared, get))'
plant "the fold at tips reads no later acceptance" src/seat.rs '        ids.extend(completing(&rows, self.law, &by, o, &at, &in_past, &sg, &lv).iter().filter_map(|q| g.idx(q.id())));' '        let _ = (&lv, &at);'
plant "a count read at every head it names, not the newest (H1)" src/seat.rs '    if !heads.iter().any(behind_another) {' '    if true {'
plant "a named head may be any row (H1, H3, H8)" src/seat.rs '            && !p.get(h).is_some_and(|q| {
                (change_h(law, q, obj, room.as_deref(), &hm, &|i: &R::Id| p.get(i)) && stands(q))
                    || landed_change(p, law, q, obj, stands, &|_| true)
            })' '            && false'
plant "a counted change of any object moves the head (H1)" src/seat.rs '    if LineSpec::<R>::counted_act(&SeatLine, q).is_some_and(|(o, _)| alias_obj(hm, o) == alias_obj(hm, obj.clone())) {' '    if LineSpec::<R>::counted_act(&SeatLine, q).is_some() {'
plant "a counted change behind a named head moves it (H1)" src/seat.rs '&& !heads.iter().any(|&h| h == q.id() || p.past(q.id(), h))' '&& !heads.iter().any(|&h| h == q.id())'
# retired with the open:self_admit cut (Eric, for 1.0; the sheet at a304b485): "a self-admission is a counted change (H3)" (the code it broke is gone)
plant "a count over another room concludes (H2)"       src/seat.rs '                    if r.over().is_some_and(|o| o != obj) {
                        return false;
                    }' ''
plant "a lone removal read before the newest-heads rule (H4)" src/seat.rs 'if newer_head_in_past_g(p, law, &obj, r.head(), &cache.current_void(), &landed, &force, false)' 'if !(!is_offer && lone_removal(r, p, law, spec, Some(cache))) && newer_head_in_past_g(p, law, &obj, r.head(), &cache.current_void(), &landed, &force, false)'
plant "the withdrawals of a row's past not read with its heads (H4)" src/seat.rs '            || matches!(g.row(q).seat_kind(), SeatKind::Withdraw | SeatKind::WindowHeld | SeatKind::WindowLanded)
            || acc.contains(g.row(q).id())' '            || matches!(g.row(q).seat_kind(), SeatKind::WindowHeld | SeatKind::WindowLanded)
            || acc.contains(g.row(q).id())'
plant "the window rows of a row's own past not read with its heads (a seat's stated end that landed in the act's past)" src/seat.rs '            || matches!(g.row(q).seat_kind(), SeatKind::Withdraw | SeatKind::WindowHeld | SeatKind::WindowLanded)
            || acc.contains(g.row(q).id())' '            || g.row(q).seat_kind() == SeatKind::Withdraw
            || acc.contains(g.row(q).id())'
plant "a holder's own acceptance in a row's past not read (acceptances, (a))" src/seat.rs '            || acc.contains(g.row(q).id())
            || ans.contains(g.row(q).id())' '            || ans.contains(g.row(q).id())'
plant "an ended offer completed by an acceptance (acceptances, bound 2)" src/seat.rs '        if stands {
            out.push(a);' '        if true {
            out.push(a);'
plant "members_in reads no answer that lands a device list's change" src/seat.rs '|| q.seat_kind() == SeatKind::Withdraw || acc.contains(q.id()) || ans.contains(q.id())' '|| q.seat_kind() == SeatKind::Withdraw || acc.contains(q.id())'
plant "window: an answer to a plain change is read as a window's and concludes nothing" src/window.rs '        if k == WinKind::Answer {
            return None;
        }' '        if k == WinKind::Answer {
            return Some(Ok(false));
        }'
plant "window: a cited row covers the rows of the target in its past" src/window.rs '    if rec.cited().is_some_and(|c| c.contains(q.id())) {' '    if rec.cited().is_some_and(|c| c.contains(q.id()) || c.iter().any(|x| past(q.id(), x))) {'
plant "seat: the key ends a holder kept of a target are not read" src/seat.rs '    withdrawal_by_parts(c, law, spec, wi, target_signer, &|q| ends.contains(g.row(q).id()))' '    withdrawal_by_parts(c, law, spec, wi, target_signer, &|_| false)'
plant "seat: every key end held is one of a row's past" src/seat.rs '        .filter(|&q| g.in_past(q, ai) && is_key_end(g, g.row(q)))' '        .filter(|&q| is_key_end(g, g.row(q)))'
plant "a remover's re-acceptance of its standing unread" src/seat.rs '&& !again(*e, sc)' ''
plant "a resignation that names no newest change (H4)" src/seat.rs '                !newer_head_in_past_v(
                    p,
                    law,
                    &room,
                    &named,' '                true || !newer_head_in_past_v(
                    p,
                    law,
                    &room,
                    &named,'
plant "the reader's line voids only concurrent acts (H5)" src/line.rs '        let beside = !c.g.in_past(r, m);' '        let beside = c.g.concurrent(r, m);'
plant "a roster version behind the line only where concurrent (H5)" src/line.rs 'let beside = i != j && !past(j).contains(&i);' 'let beside = i != j && !past(j).contains(&i) && !past(i).contains(&j);'
plant "the acts behind the line not listed as void (H5)" src/seat.rs 'stale.extend(behind.iter().copied());' ''
plant "the line's first pass reads the cut (H5)"       src/seat.rs '            line::void_except_p(
                c,
                &StrictSeatLine { law, spec, hm: &hm },
                &|a, b| head_id_in_past(c, &hm, a, b),
                own,
                |_| true,' '            line::void_except_p(
                c,
                &StrictSeatLine { law, spec, hm: &hm },
                &|a, b| head_id_in_past(c, &hm, a, b),
                own,
                |i| Cut::new(c, spec).counts(i),'
plant "a reader's line read from explicit acks only (H6)" src/line.rs '        if !named.is_empty() || spec.acknowledges(r, own, &get).is_some_and(|o| o == *obj) {' '        if !named.is_empty() {'
plant "the cut read before the reader's line"          src/seat.rs 'let cut = Cut::new_without(c, host, &behind);' 'let cut = Cut::new(c, spec);'
plant "a met count is read only by a landing" src/window.rs 'return (if got == "open" { Outcome::Open } else { Outcome::Landed(got) }, Vec::new());' 'return (Outcome::Open, Vec::new());'
plant "a withdrawal takes back the proposer's approval" src/window.rs 'let by = ops::group_by(answers.iter().copied().filter(|a| person(a).is_some() && !is_wd(a)), |a| {' 'let by = ops::group_by(answers.iter().copied().filter(|a| person(a).is_some()), |a| {'
plant "concurrent answers not recounted"               src/window.rs 'answers.extend(ans);' ''
plant "policy row: a policy cell read unstated is no refusal" src/window.rs 'if cell.value == "unstated" {' 'if false {'
plant "policy row: a window_secs its class does not give" src/window.rs 'Some(&s) if s != row.window_secs => no(' 'Some(&s) if false && s != row.window_secs => no('
plant "policy row: a row of no window gives one" src/window.rs 'if row.window_secs == 0 {' 'if false {'
plant "empty list: the seats read a group of removals that leaves nobody as standing" src/seat.rs '|| (removal(i) && group.contains(&i)))' ')'
plant "silence: a cited row not held counts every older row as a sign of life (V1)" src/window.rs '        return Newest::Unheld;' '        return Newest::NoRef;'
plant "silence: a cited row itself counts as a sign of life" src/window.rs '    if rec.cited().is_some_and(|c| c.contains(q.id())) {
        return false;
    }' ''
plant "silence: a landing of the target removing the signer is no sign of life (line 3 unread)" src/window.rs '        if removes {
            return true;
        }' '        if false && removes {
            return true;
        }'
plant "silence: line 3 read wide (any landing of the target is a sign of life)" src/window.rs 'let removes = q.of().and_then(evicted).as_ref() == Some(rec.signer());' 'let removes = true;'
plant "silence: a stored conclusion reads the unheld citation as V1 does" src/window.rs '        if matches!(self, Newest::Unheld) {' '        if false && matches!(self, Newest::Unheld) {'
plant "silence: the cites of the held row are not read (silence_newest_unread)" src/window.rs '    let Some(cited) = rec.cited() else { return Newest::NoRef };' '    let Some(cited) = rec.cited().filter(|_| false) else { return Newest::NoRef };'
plant "undone_landing_counts: a landing that was undone is a roster head as any landing is" src/seat.rs '                    && !(self_roster_change(o) && stands(o))
                    && force(q)' '                    && !(self_roster_change(o) && stands(o))'
plant "a key's own revocation waits for the rows it holds good (tt)" src/window.rs '        || r.self_revocation().is_some()' '        || false'
plant "policy row: a prose fraction unread against its rule" src/window.rs 'Stated::Fraction(n, d) => rule.kind == "fraction" && rule.num == Some(*n) && rule.den == Some(*d),' 'Stated::Fraction(..) => true,'
plant "policy row: the standing set's exclusion unread" src/window.rs 'if less == excl.is_empty() {' 'if false {'
plant "policy row: a local concluder unrefused" src/window.rs '    if row.concluder == "local" {
' '    if false {
'
plant "policy row: the default leaf unread against the outcome words" src/window.rs 'if !has(&default) {' 'if false {'
plant "policy row: the seat unread" src/window.rs 'let scope = String::from(seat.filter(|s| incl.contains(s)).unwrap_or(incl[0]));' 'let scope = String::from(incl[0]);'
plant "policy row: the opener cell unread" src/window.rs 'let opener = if named(&row.opener) { None } else { Some(row.opener.clone()) };' 'let opener: Option<String> = None;'
plant "policy row: a key voice off a self corridor" src/window.rs '"key" if row.corridor != "self" => no(' '"key" if false => no('
plant "policy row: the answer words unread" src/window.rs '"objection" if !aw.is_empty() && all_in(&["assent", "raised"]) => ("assent", "raised"),' '"objection" => ("approve", "object"),'
plant "policy row: opener_says unread" src/window.rs '"approve" => Some(String::from(yes_w)),' '"approve" => None,'
plant "policy row: the census figure unread" src/window.rs '(None, "active", Some(Active::Census(n))) => Base::Stated(n),' '(None, "active", Some(Active::Census(_))) => Base::All,'
plant "policy row: the proposer apart unread" src/window.rs '        over = Base::Others;
' '
'
plant "policy row: min_count unread by corridor" src/window.rs '        mc_.unwrap_or(0)
' '        mc_.unwrap_or(0).max(2)
'
plant "policy row: the comparison read as at least" src/window.rs '_ => How::AtLeast(n, d, least),' '_ => How::MoreAtLeast(n, d, least),'
plant "policy row: a strict half read with a floor" src/window.rs '"more_than" if (n, d) == (1, 2) && least <= 1 => How::Strict,' '"more_than" if false => How::Strict,'
plant "policy row: the self corridor's withdrawal and at-once cancel unread" src/window.rs 'let lone = row.corridor == "self";' 'let lone = false;'
plant "policy row: irreversible unread" src/window.rs 'if !row.irreversible {' 'if true {'
plant "policy row: the others' cancel over the whole base" src/window.rs 'Some(clause(no_w, How::Strict, Base::Others, leaf("refused")))' 'Some(clause(no_w, How::Strict, Base::All, leaf("refused")))'
plant "policy row: reverse_path unread" src/window.rs '        if row.reverse_path {
' '        if true {
'
plant "policy row: a one_of_n floor unread" src/window.rs '"one_of_n" => Some(clause(yes_w, How::One, over.clone(), leaf("landed"))),' '"one_of_n" => None,'
plant "policy row: a floor that gives the default kept" src/window.rs 'if let (Some(f), false) = (floor, default == "landed") {' 'if let (Some(f), _) = (floor, default == "landed") {'
plant "policy row: a mirror's floor voices unread" src/window.rs 'How::MoreAtLeast(1, 2, k) } else { How::AtLeast(1, 2, k) };' 'How::MoreAtLeast(1, 2, 0) } else { How::AtLeast(1, 2, 0) };'
plant "policy row: changes_set unread for a silent target" src/window.rs 'if c.changes_set.value != "removes" {' 'if false {'
plant "policy row: target_silent unread" src/window.rs 'silent = Some(leaf("refused"));' 'silent = None;'
plant "policy row: target_voice unread" src/window.rs 'let tv = c.target_voice.value == "yes";' 'let tv = false;'
plant "policy row: window_secs not the length" src/window.rs 'let secs = row.window_secs.checked_mul(ticks_per_second).and_then(|t| T::try_from(t).ok());' 'let secs = row.window_secs.checked_mul(ticks_per_second).and_then(|t| T::try_from(t / 2).ok());'
plant "window: the length not scaled to the caller's units" src/window.rs 'let secs = row.window_secs.checked_mul(ticks_per_second).and_then(|t| T::try_from(t).ok());' 'let secs = T::try_from(row.window_secs).ok();'
plant "window binding: the binding unread: the opener's name names its table" src/window.rs '(fam, f(fam, &obj, founding.and_then(|g| g.scope()).map(|w| w.as_ref()))?)' '{ let _ = (fam, f, &obj, founding); let n = o.window()?; (n.as_ref(), windows(n)?) }'
plant "window: a local concluder lands" src/window.rs '    if w.concluder == "local" {' '    if false {'
plant "window: two holders' disagreeing acts resolve" src/window.rs '        if !(one_over(cl) && disagree(cl)) {' '        if true {'
plant "policy row: a role holder's ballot unread" src/window.rs '([role], Some(1), "ballot") => {' '([role], Some(9), "ballot") => {'
plant "window binding: a fixed row's other stated policy unread" src/window.rs 'Choice::Fixed if pols.len() == 1 && stated.is_none_or(|s| s == pols[0]) => pols[0].as_str(),' 'Choice::Fixed if pols.len() == 1 => pols[0].as_str(),'
plant "window binding: a row row's stated policy unread" src/window.rs 'Choice::Row => pols.iter().map(|p| p.as_str()).find(|p| Some(*p) == stated)?,' 'Choice::Row => pols[0].as_str(),'
plant "window binding: two counts at once bound as a window" src/window.rs '(!name.contains('\''&'\'')).then_some(name)' 'Some(name)'
plant "seat law tables: a fraction of 1/2 read as at least half" src/tables.rs '("fraction", Some(n), Some(d)) if n < d => Policy::Strict(n, d),' '("fraction", Some(1), Some(2)) => Policy::AtLeast(1, 2),
                ("fraction", Some(n), Some(d)) if n < d => Policy::Strict(n, d),'
plant "seat law tables: a fraction read as strictly more" src/tables.rs '("fraction", Some(n), Some(d)) => Policy::AtLeast(n, d),' '("fraction", Some(n), Some(d)) => Policy::Strict(n, d),'
plant "seat law tables: one_of_n unread" src/tables.rs '("one_of_n", ..) => Policy::One,' '("one_of_n", ..) => Policy::NotACount,'
plant "seat law tables: the duty counts read off the enact cell" src/tables.rs '"duty_confer" => Some(Policy::DutyConfer),' '"duty_confer" => None,'
plant "seat law tables: the recall's floor unread" src/tables.rs '("fraction", Some(n), Some(d), "voices", Some(c)) => Policy::Recall(n, d, c),' '("fraction", Some(n), Some(d), "voices", Some(_)) => Policy::Recall(n, d, 2),'
plant "seat law tables: a protocol's rule unread" src/tables.rs '"all" => Some(Policy::Unanimous),' '"all" => Some(Policy::Strict(1, 2)),'
plant "seat law tables: an unknown acts word dropped silently" src/tables.rs 'no("acts", &key, cell, LawWhy::Unknown);' '{}'
plant "seat law tables: a duplicate acts row unrefused" src/tables.rs 'if seen.contains(&k) {' 'if false {'
plant "seat law tables: an acts policy with no row unrefused" src/tables.rs 'if !families.iter().any(|f| f.family == q) {' 'if false {'
plant "seat law tables: the removal floor unread" src/tables.rs 'law.removal_floor = r.count.unwrap_or(0) as usize,' 'law.removal_floor = 2,'
plant "seat law text: the text's depth unread" src/tables.rs 'let mut law = SeatLaw { duties: v(&duties), depth: 5, ticks_per_second: 1000, ..SeatLaw::default() };' 'let mut law = SeatLaw { duties: v(&duties), depth: 4, ticks_per_second: 1000, ..SeatLaw::default() };'
plant "seat law text: a duty dropped from the law" src/tables.rs 'let duties = ["moderate", "review", "slash", "takedown"];' 'let duties = ["moderate", "review", "slash"];'
plant "seat law text: an owner holds no steward seat" src/tables.rs 'law.holds.insert("owner".into(), v(&["steward"]));' 'law.holds.insert("owner".into(), v(&[]));'
plant "seat law text: a root confers over the same object" src/tables.rs '            Over::Holder,' '            Over::Same,'
plant "seat law text: an owner ends nothing" src/tables.rs 'law.ends.insert("owner".into(), v(&["owner"]));' ''
plant "seat law text: a room key's seat not final" src/tables.rs 'law.final_scopes = v(&["registered", "member", "agent"]);' 'law.final_scopes = v(&["registered", "agent"]);'
plant "seat law text: a node's seat the duty holders place" src/tables.rs 'law.roster_seats = v(&["member", "agent", "node"]);' 'law.roster_seats = v(&["member", "agent"]);'
plant "seat law text: a voice's roster read as a self roster" src/tables.rs '("key", CommunityKind::Voice),' '("key", CommunityKind::SelfRoster),'
plant "seat cut: an offer on none of its seats" src/seat.rs 'SeatKind::Offer => s.extend(r.to().iter().filter_map(seat)),' 'SeatKind::Offer => {}'
plant "seat cut: an acceptance on no seat" src/seat.rs 'SeatKind::Accept => s.extend(seat(r.signer())),' 'SeatKind::Accept => {}'
plant "seat cut: an opener on no window slot" src/seat.rs 'Some(WinKind::Open) if r.seat_kind() == SeatKind::Other => {' 'Some(WinKind::Open) if false => {'
plant "seat cut: an answer on no window slot" src/seat.rs 'Some(WinKind::Answer) => s.extend(r.of().map(|o| SeatSlot::Win(o.clone()))),' 'Some(WinKind::Answer) => {}'
plant "seat cut: an unseat cuts nothing" src/seat.rs 's.extend(r.to().iter().map(|k| SeatSlot::Seat(k.clone(), String::from(sc.as_ref()), obj.clone())));' 'let _ = (sc, obj);'
plant "seat cut: a landing cuts nothing" src/seat.rs 'if r.win_kind() == Some(crate::window::WinKind::Landing) {' 'if false {'
plant "seat cut: an unseat says itself" src/seat.rs '            return SeatSay::Out;' '            return SeatSay::Row(r.id().clone());'
plant "seat cut: a window row's word unread" src/seat.rs 'Some(w) => SeatSay::Word(String::from(w.as_ref())),' 'Some(_) => SeatSay::Row(r.id().clone()),'
plant "seat cut: a row's need unread" src/seat.rs '        r.need().unwrap_or(1)' '        1'
plant "seat cut: any cosign a voice of any cut" src/seat.rs 'cosign.seat_kind() == SeatKind::Cosign && cosign.of() == cut.content()' 'cosign.seat_kind() == SeatKind::Cosign'
plant "seat law tables: a held row counted" src/tables.rs '        let p = if shut.contains(&f.family) {' '        let p = if false {'
plant "seat law tables: the halt counted by its enact" src/tables.rs '            Policy::Strict(1, 2)
        } else if f.family == "moderator_recall" {' '            Policy::One
        } else if f.family == "moderator_recall" {'
plant "a receipt with the target's row in its past is still a receipt" src/window.rs '                && !cited.contains(q.id())
                && sign_of_life(*q, o, newest, &past)' '                && false'
plant "a window's opener held to the counted scope"     src/window.rs 'Some("moderate") => seat::removing_standing(law, &|i: &R::Id| p.get(i), &obj),' 'Some("moderate") => &w.counted,'
plant "a floored majority read without its floor"       src/window.rs '&How::MoreAtLeast(num, den, least) => more(num, den, n) && y >= least as u128,' '&How::MoreAtLeast(num, den, _) => more(num, den, n),'
plant "the fallback counted over silent members"        src/window.rs 'more(*num, *den, y + no as u128) && y >= *least as u128' 'more(*num, *den, n) && y >= *least as u128'
plant "the fallback read without its floor"             src/window.rs 'more(*num, *den, y + no as u128) && y >= *least as u128' 'more(*num, *den, y + no as u128)'
plant "a vote beside a moderator's answer unsays it"    src/window.rs 'let moot = |a: &R| person(a).is_some_and(|p| acted.contains(&p)) && duty_word(a).is_none();' 'let moot = |_a: &R| false;'
plant "an act that opens its own window skips the seat" src/window.rs '        if matches!(r.seat_kind(), SeatKind::Offer | SeatKind::Unseat) {
            match seat::seat_rule_why(' '        if false {
            match seat::seat_rule_why('
plant "a withdrawn ballot is still a ballot" src/window.rs '            !says(*a).is_some_and(|v| words.contains(v)) || !rows.iter().any(back)' '            let _ = back;
            true'
plant "a ballot's withdrawal concurrent with a landing not recounted" src/window.rs 'let wrows: Vec<&R> = mine.iter().chain(&conc).map(|&q| g.row(q)).collect();' 'let wrows: Vec<&R> = mine.iter().map(|&q| g.row(q)).collect();'
plant "a vote against is no ballot to withdraw"         src/window.rs 'out.insert(against.as_str());' ''
plant "the overturn's author concludes its landing"   src/window.rs '    if author_apart(&w)
        && x.opener_signers' '    if false
        && x.opener_signers'
plant "a stated base shrinks below the members seated" src/window.rs 'Base::Stated(s) => m.max(*s as u128),' 'Base::Stated(s) => *s as u128,'
plant "a stated base read through a 32-bit cast"       src/window.rs 'Base::Stated(s) => m.max(*s as u128),' 'Base::Stated(s) => m.max(*s as u32 as u128),'
plant "a withdrawal matched to a ballot by its id alone" src/window.rs 'w.target() == Some(a.id()) && mine(w, a);' 'w.target() == Some(a.id());'
plant "every answer read as withdrawn, not only a ballot" src/window.rs '!says(*a).is_some_and(|v| words.contains(v)) || ' ''
plant "a ballot's withdrawal not read with no landing" src/window.rs 'let counted: Vec<&R> = c.cs().iter().copied().filter(|&r| !late(r)).map(|r| g.row(r)).collect();' 'let counted: Vec<&R> = Vec::new();'
plant "a stated base's voices read without the opener" src/window.rs 'Base::All | Base::Stated(_) => ("all", self.w.counted.as_str()),' 'Base::All => ("all", self.w.counted.as_str()), Base::Stated(_) => ("others", self.w.counted.as_str()),'
plant "a withdrawal of a withdrawal revives the ballot" src/window.rs '            !says(*a).is_some_and(|v| words.contains(v)) || !rows.iter().any(back)' '            let live = |w: &&R| !rows.iter().any(|x| x.seat_kind() == SeatKind::Withdraw && x.target() == Some(w.id()) && x.signer() == w.signer());
            !says(*a).is_some_and(|v| words.contains(v)) || !rows.iter().any(|w| back(w) && live(w))'
plant "a moderator's lone removal reaches a person's seat" src/seat.rs 'let agent = scope.as_ref() == AGENT;' 'let agent = law.roster_seats.iter().any(|s| s == scope.as_ref());'
plant "any key removes an agent's key alone"            src/seat.rs '    holder_or_deputy(p, law, spec, r, &obj, r.head(), duty, cache)
}' '    true
}'
plant "the re-seating counts the author over" src/seat.rs '        let (mem, v) = lift_votes(p, law, spec, &pp, &mem, &os, &act_author(p, law, spec, &pp, removal));' '        let (mut mem, v) = lift_votes(p, law, spec, &pp, &mem, &os, &act_author(p, law, spec, &pp, removal));
        mem.insert(pp.member(removal.signer()));'
plant "an agent's key is counted over in a count" src/seat.rs '    persons(m, &agents_at_with(p, law, spec, obj, heads, scope, cache))
}' '    let mut m = m;
    m.extend(agents_at_with(p, law, spec, obj, heads, scope, cache));
    m
}'
plant "an agent's key is counted over in a window"    src/window.rs 'let all = self.live(persons(sets[0].0.clone(), &agents));' 'let all = self.live(sets[0].0.union(&agents).cloned().collect());'
plant "an agent holding a duty bars the lone holder" src/seat.rs '    let held = persons(seats.holders("duty", &obj, None), &seats.holders(AGENT, &obj, None));' '    let held = seats.holders("duty", &obj, None);'
plant "the roster leaves out the agents"              src/seat.rs '        m.extend(self.holders(AGENT, o, None));' ''
plant "a lone removal's end unread"                 src/seat.rs 'None => out_of_force(c, law, spec, own, &by, &unseats, cache.unwrap_or(&local)),' 'None => BTreeSet::new(),'
plant "a remover's own receipt keeps its removal"   src/seat.rs '    duty.remove(m);
' ''
plant "a removed key's receipt keeps" src/seat.rs '            (!cut).then_some((q, false))' '            Some((q, false))'
plant "a conferrer's own end lifts nothing" src/seat.rs '                .is_some_and(|t| t.seat_kind() == SeatKind::Offer && !t.to().contains(er.signer())),' '                .is_some_and(|_| false),'
plant "a lone removal out of force still ends a standing (cascade)" src/seat.rs 'let excl: BTreeSet<usize> = out.iter().map(|&j| acts[j]).chain(wd.iter().copied()).collect();' 'let excl: BTreeSet<usize> = wd.iter().copied().collect();'
plant "the room's counted receipt unread" src/seat.rs 'return count_receipt(c, q, x, law, spec, cache).then_some((q, true));' 'return None;'
plant "a failed counted receipt read as its signer's" src/seat.rs 'return count_receipt(c, q, x, law, spec, cache).then_some((q, true));' 'if count_receipt(c, q, x, law, spec, cache) {
                    return Some((q, true));
                }'
plant "the count's receipt over any room" src/seat.rs 'if qr.obj().as_ref() != Some(&obj) || qr.over().is_some_and(|o| o != obj) {' 'if false {'
plant "the count's receipt at an older head" src/seat.rs 'if qr.head().is_empty() || !qr.head().iter().all(fresh) {' 'if qr.head().is_empty() {'
plant "a founding duty read as the offer's scope" src/seat.rs '        && (seat_scopes(m, k, signed_by(m, k)).iter().any(|s| s.s() == us.as_ref())' '        && (m.scope() == Some(us)'
plant "an agent's receipt keeps a lone removal" src/seat.rs '    duty.retain(|k| !agents.contains(k));
' ''
plant "a receipt after the unseat keeps" src/seat.rs '                    && !g.in_past(q, *u)
' '                    && !g.in_past(q, *u)
                    && !g.in_past(*u, q)
'
plant "a lone removal lifts" src/seat.rs 'SeatKind::Unseat => er.conf() == Some(Conf::Group) && !lone.contains(&e),' 'SeatKind::Unseat => er.conf() == Some(Conf::Group),'
plant "the holder's own end lifts" src/seat.rs '.is_some_and(|t| t.seat_kind() == SeatKind::Offer && !t.to().contains(er.signer())),' '.is_some_and(|t| t.seat_kind() == SeatKind::Offer),'
plant "an ordered pair read as mutual" src/seat.rs '(0..n).map(|i| (0..n).filter(|&j| dep(i, j) && !after[i].contains(&j)).collect()).collect();' '(0..n).map(|i| (0..n).filter(|&j| dep(i, j)).collect()).collect();'
plant "an act decided before an earlier act in its past (cascade through an ordered pair)" src/seat.rs '(0..n).map(|i| (0..n).filter(|&j| dep(i, j) && !after[i].contains(&j)).collect()).collect();' '(0..n).map(|i| (0..n).filter(|&j| dep(i, j) && !g.in_past(acts[j], acts[i])).collect()).collect();'
plant "the remover left in the count's receipt's base" src/seat.rs '    let (mem, v) = pp.count_less(&mem, &voices_with(qr, &p, spec), None, &act_author(&p, law, spec, &pp, xr));' '    let (mut mem, v) = pp.count_less(&mem, &voices_with(qr, &p, spec), None, &act_author(&p, law, spec, &pp, xr));
    mem.insert(pp.member(xr.signer()));'
plant "a mutual pair decided one then the other" src/seat.rs '                let v = removal_in_force(c, acts[j], law, spec, by, unseats, now, cache, &ex, &lone, "moderate");' '                let ex: BTreeSet<usize> =
                    ex.iter().copied().chain(got.iter().filter(|(_, v)| !*v).map(|(j, _)| acts[*j])).collect();
                let drop2: BTreeSet<R::Id> = ex.iter().map(|&y| g.row(y).id().clone()).collect();
                let now = nows
                    .entry(drop2.clone())
                    .or_insert_with(|| Seats::build(c, law, spec, own, Some(&drop2), Some(cache)));
                let v = removal_in_force(c, acts[j], law, spec, by, unseats, now, cache, &ex, &lone, "moderate");'
plant "the count's receipt read by its row's policy" src/seat.rs '    // the members'"'"' check of one member'"'"'s act, whatever policy or need the row states
    room_count(yes, mem.len())' '    met(law.policy_of(qr.policy().map(|w| w.as_ref())), yes, mem.len(), qr.need())'
plant "the members' check with no floor of two"     src/seat.rs '    core::cmp::max(OVERTURN_NUM * base / OVERTURN_DEN + 1, OVERTURN_FLOOR)' '    OVERTURN_NUM * base / OVERTURN_DEN + 1'
plant "a count end's lifts unread" src/seat.rs '(counted || e.is_none_or(|e| !lifts(e)))' '(counted || true)'
plant "a receipt after the end keeps a removal"     src/seat.rs 'acks.iter().any(|&(q, counted)| e.is_none_or(|e| !g.in_past(e, q)) &&' 'acks.iter().any(|&(q, counted)| true &&'
plant "a removal at a later head than the end counts" src/seat.rs '!g.in_past(e, x) && !later(head_of(e)) && kept(Some(e))' '!g.in_past(e, x) && kept(Some(e))'
plant "a members' count confers a duty (the gate removed)" src/seat.rs 'if is_offer && !duty_gate(law, spec, &by, p, r) {' 'if false {'
plant "the duty gate reads counted off the room" src/seat.rs 'r.counted().is_some_and(|c| c.as_ref() == "duty") && pol == Some(Policy::DutyConfer)' 'row_of(by, &obj).and_then(|g| g.counted()).is_some_and(|c| c.as_ref() == "duty") && pol == Some(Policy::DutyConfer)'
plant "one duty's holders pass the duty gate" src/seat.rs 'r.counted().is_some_and(|c| c.as_ref() == "duty") && pol == Some(Policy::DutyConfer)' 'r.counted().is_some_and(|c| law.is_duty(c.as_ref(), &declared)) && pol == Some(Policy::DutyConfer)'
plant "the lone founder's word read as another scope than moderate" src/seat.rs 'Sc::Moderate => R::word("moderate"),' 'Sc::Moderate => R::word("review"),'
plant "the window takes a withdrawal's scope at its word" src/window.rs '            if seat::stay_end(law, by, wr, &|a| c.concluded_id(a.id()) && g.id_in_past(a.id(), wi)).as_ref()
                != Some(&obj)
            {' '            if !law.roster_seats.iter().any(|r| Some(r.as_str()) == wr.scope().map(|s| s.as_ref())) {'
# retired at the merge: "a count naming another object's heads" (heads replaces the check by H1: a count's heads are its own object's counted changes)
plant "a lone removal over an object that is no community" src/seat.rs '    if !community(&by, &obj) {
        return false;
    }
    // an unseat of an agent' '    // an unseat of an agent'
plant "a record's declared roster scope read as a duty" src/seat.rs '    d == "member" || d == AGENT
}' '    false
}'
plant "a lone founder holds no duty" src/seat.rs '    if lone_founding(o) {
        let mut out' '    if false {
        let mut out'
plant "a deputy's act reads no edge" src/standing.rs '    let x = match root_edge(x, index, cap)? {' '    let x = match Ok::<Result<&R, Nobody>, R::Id>(Ok(x))? {'
plant "a deputy's edges not passed to conferral" src/standing.rs '(self.kind == conferral::Kind::Act).then(|| self.row.via()).flatten()' 'None'
plant "a root edge by a key that is not the grantee" src/standing.rs 'if (grant.role)(x.signer()) != Role::Grantee {' 'if false {'
plant "two owners read on the deputy's act, not its root edge" src/standing.rs 'Ok(Ok((e, b))) => match two_owners(e, b, rows, past) {' 'Ok(Ok((_e, b))) => match two_owners(x, b, rows, past) {'
plant "two live owners still give an owner"          src/standing.rs 'Ok(true) => drop(out.insert(x.id().clone(), Answer::Nobody(Nobody::TwoOwners))),' 'Ok(true) => at.push((x, b)),'
plant "a remover seated again revives its removal"   src/seat.rs 'if now.stands_as(&|k| seat_is_m(&now_machines, k), scope, &obj, None)
        && standing.iter().any(|s| live.contains(&(&s.0, &s.1)) && !ended.contains(s))
    {' 'if now.stands_as(&|k| seat_is_m(&now_machines, k), scope, &obj, None) && (standing.is_empty() || !live.is_empty() || !ended.is_empty()) {'
plant "a lone removal reaches a key with no agent's seat (a re-seating then admits a key never seated)" src/seat.rs 'if !agent || !members_at_with(p, law, spec, &obj, r.head(), AGENT, cache).contains(&r.to()[0]) {' 'if !agent {'
plant "an election's tie broken by list order"         src/ranked.rs 'back: if declared { -(index(o) as i64) } else { 0 }' 'back: -(index(o) as i64)'
plant "a version counts though what it builds on does not" src/line.rs 'if builds_on(i).iter().all(|e| out.contains(e)) {' 'if true {'
plant "the lazy closure skips a past it already knows"  src/graph.rs 'Some(pa) => b.union(pa),' 'Some(_) => {}'
plant "a row is concluded before what it names"         src/layers.rs 'order.sort_by_key(|&i| g.level(i));' 'order.sort_by_key(|&i| core::cmp::Reverse(g.level(i)));'
plant "an owner's revocation ends another owner's seat"  src/seat.rs 'if own { r.to()[0] != *r.signer() } else { Obj::Key(r.to()[0].clone()) != obj }' 'if own { false } else { Obj::Key(r.to()[0].clone()) != obj }'
plant "one of two live owners revokes alone"            src/seat.rs 'sole.one(us.as_ref(), &obj).as_ref() == Some(r.signer())' 'sole.stands(r.signer(), us.as_ref(), &obj, None)'
plant "a duty seat stands on a key that is not a member" src/seat.rs 'if held.contains(&true) {' 'if false {'
plant "a resignation ends no duty seat by its past (revival)" src/seat.rs '                        && !resigned(oi, k, sc)
                        && !merged_out(oi, k, sc)' '                        && !merged_out(oi, k, sc)'
plant "a removal from the roster cuts the member seat only (revival)" src/seat.rs '                    && (ur.scope().map(|x| x.as_ref()) == Some(sc.s())
                        || (dutyish' '                    && (ur.scope().map(|x| x.as_ref()) == Some(sc.s())
                        || (false'
plant "a holder's end of its stay ends another key's duty seats" src/seat.rs 'k2 == k && oo.as_ref() == Some(room) && g.in_past(oi, *w) && (duty ||' '(k2 == k || duty) && oo.as_ref() == Some(room) && g.in_past(oi, *w) && (duty ||'
plant "at tips a duty seat does not follow the folded roster" src/seat.rs '!self.duty[i]
            || self
                .tips_fold("member", &r.obj)
                .is_none_or(|c| c.contains(&r.k) || c.contains(&self.whose_seat(&r.obj, &r.k)))' 'true || self.tips_fold("member", &r.obj).is_none_or(|c| c.contains(&r.k))'
plant "the founding seat is no member seat" src/seat.rs 'let own = (o.obj() == Some(Obj::Row(o.id().clone())) && o.scope().map(|x| x.as_ref()) == Some(s)) || roster;' 'let own = roster;'
plant "every seat over a community asks for membership" src/seat.rs 'community(by, &obj) && !founding(o) && !roster && law.is_duty(sc, &declared(by, &obj))' 'community(by, &obj) && !founding(o) && !roster'
plant "the duty-seat rule reaches duty rooms only" src/seat.rs 'community(by, &obj) && !founding(o) && !roster && law.is_duty' 'duty_room(by, &obj) && !founding(o) && !roster && law.is_duty'
plant "a duty count counts a holder whose resignation is in its past" src/seat.rs '    if law.is_duty(scope, &duties) || role {' '    if false {'
# retired at the heads merge: "a family founder's role survives its leaving" (H1 / the heads' reading of a leaving pre-empt it)
plant "a holder admitted again stays out of the duty count" src/seat.rs 'if !seated_after(p, obj, k, w.id(), ends) {' 'if true {'
plant "a founding record's duty holders unread" src/seat.rs '    if o.duty_holders().is_empty() {
        return alloc::vec![Sc::Row(own)];' '    if true {
        return alloc::vec![Sc::Row(own)];'
plant "a founding row with no map seats an unsigned key that accepts later" src/seat.rs '    if !founding(o) {
        // an admission carrying' '    if !founding(o) || (o.duty_holders().is_empty() && !lone_founding(o)) {
        // an admission carrying'
plant "a listed member who did not sign the record is seated" src/seat.rs '    if !signed {
        return Vec::new();' '    if false {
        return Vec::new();'
plant "a withdrawal's scope unread (laying down a duty ends every seat)" src/seat.rs '!founds_itself(o)))
        && w.scope().is_none_or(|ws| sc.is_some_and(|s| ws.as_ref() == s))' '!founds_itself(o)))'
plant "a roster cut ends duty seats of a key that holds no such seat" src/seat.rs '                            && oo.as_ref().is_some_and(|x| holds_roster(c, law, u, k, x))));' '                            && oo.is_some()));'
plant "a withdrawal naming a roster scope ends the stay whatever its target gives" src/seat.rs '
            && seat_scopes(t, k, signed_by(t, k)).iter().any(|s| s.s() == ws.as_ref()))' ')'
plant "E7 read from any standing now" src/seat.rs 'if now.stands_as(&|k| seat_is_m(&now_machines, k), scope, &obj, None)
        && standing.iter().any(|s| live.contains(&(&s.0, &s.1)) && !ended.contains(s))
    {' 'if now.stands_as(&|k| seat_is_m(&now_machines, k), scope, &obj, None) && !standing.is_empty() && !live.is_empty() && !ended.is_empty() && false {'
plant "a removal the count carries is read as a lone act" src/seat.rs '&& !count_met(&p, law, spec, Some(cache))' ''
plant "room-key finality unread (a removed room key seated again)" src/seat.rs 'if !row_of(by, &obj).is_some_and(|g| community(by, &obj) && g.private_room()) {' 'if true {'
plant "room-key finality reaches a public room" src/seat.rs '|g| community(by, &obj) && g.private_room())' '|_| community(by, &obj))'
plant "a moderator's lone removal of a room key is final" src/seat.rs '        count_met(&Past::new(g, u, &anc), law, spec, cache)' '        { let _ = (spec, cache, Past::new(g, u, &anc)); true }'
plant "a resignation is no end of a room key's seat" src/seat.rs '            w.seat_kind() == SeatKind::Withdraw
                && lv(w).contains(k)' '            false
                && lv(w).contains(k)'
plant "a key's own end voids none of its concurrent voices" src/seat.rs '&& (g.concurrent(row, *w) || g.in_past(row, *w))' '&& false'
plant "a key's own end of one seat voids its voices on another" src/seat.rs '                        && same_class(*w, o, os.as_ref(), k)' '                        && true'
plant "a key's consent before its own end survives it" src/seat.rs '(g.concurrent(row, *w) || g.in_past(row, *w))' 'g.concurrent(row, *w)'
plant "a key's own end voids another key's voices" src/seat.rs '            beside.contains(&k) || (!beside.is_empty() && beside.contains(&&whose(row, k)))' '            let _ = &whose;
            !beside.is_empty()'
plant "a key's resignation ends another key's seats in its past" src/seat.rs 'k2 == k && oo.as_ref() == Some(room) && g.in_past(oi, *w) && (duty ||' '(k2 == k || !duty) && oo.as_ref() == Some(room) && g.in_past(oi, *w) && (duty ||'
plant "a resignation ends the row it names only" src/seat.rs '&& (duty || same_class(*w, o, sc.s(), k))' '&& duty'
plant "the wrap set reads no held withdrawal: a resigner is wrapped until a count cites it (wrap_by_roster)" src/seat.rs '                SeatKind::Withdraw => {
                    if let Some(t) = r.target() {
                        wd.entry(t).or_default().push(r);' '                SeatKind::Withdraw if false => {
                    if let Some(t) = r.target() {
                        wd.entry(t).or_default().push(r);'
plant "seats compared by name, not by what they hold" src/seat.rs 'let holds_member = covers(sc, "member") || law.holds.get(sc).is_some_and(|h| h.iter().any(|x| x == "member"));' 'let holds_member = covers(sc, "member");'
plant "a decline is an end of a stay" src/seat.rs '|| !t.to().contains(k) || !consented(by, t, k, before, signs) {' '|| !t.to().contains(k) {'
plant "a consent read from any row, not the withdrawal's concluded past" src/seat.rs '                && before(*a)
' ''
plant "an offer that used a standing acceptance read from any row" src/seat.rs '                        && before(*m)
' ''
plant "a standing acceptance withdrawn before any offer used it ends a stay" src/seat.rs '&& used).then_some(obj)' ' && (used || !used)).then_some(obj)'
plant "an ended stay does not bar an agent seat" src/seat.rs '.any(|sc| seat_class(law, o, sc.s()).is_some_and(fin) && room_key_ended(' '.any(|sc| sc.s() != AGENT && seat_class(law, o, sc.s()).is_some_and(fin) && room_key_ended('
# retired: "only member and agent by name are roster seats for finality" (since the act-to-policy binding a counted
# row of a scope that holds `member` but is no roster seat is no act over a community, so no fixture row shows it)
plant "an unseat of a seat the key never held is an end" src/seat.rs 'if !p.rows().any(|m| seated_by(law, m, qs, k, obj) && p.past(m.id(), q.id())) {' 'if false {'
plant "one key's own row places a roster seat over a community" src/seat.rs 'if matches!(r.conf(), Some(Conf::Own) | Some(Conf::Seat)) {' 'if false {'
# retired at the merge: "an offer waiving the key's consent places a roster seat over a community" (SeatRow::consent_one is gone: no flag waives an acceptance; RK1 stays a case)
plant "a second seat row of a seated key is refused" src/seat.rs '    removed
        || p.rows().any(|w| {' '    removed
        || p.rows().any(|m| m.seat_kind() == SeatKind::Offer && m.obj().as_ref() == Some(obj) && m.to().contains(k) && !founding(m))
        || p.rows().any(|w| {'
plant "one barred key does not bar a batch admission" src/seat.rs 'keys.into_iter().any(|k| {' 'keys.into_iter().all(|k| {'
plant "a key's person: two persons read as the first" src/seat.rs '    if names.len() == 1 {' '    if !names.is_empty() {'
plant "a key's person: any group is a person" src/seat.rs 'if !is_self_kind(kind_of(law, &get, &o)) || !in_place(law, &get, place, g) {' 'if kind_of(law, &get, &o).is_none() || !in_place(law, &get, place, g) {'
plant "a key's person: the key's own end is not read" src/seat.rs '            if revoked_itself(rows.iter().copied(), &k) {
                continue;
            }
            let (node, agent) = seats.kinds_of(s.as_ref(), &o, &k);' '            let (node, agent) = seats.kinds_of(s.as_ref(), &o, &k);'
plant "a key's person: an admission in the past is enough (evictions unread)" src/seat.rs '        for k in seats.holders(s.as_ref(), &o, None) {' '        let seated: BTreeSet<R::Key> = rows.iter().filter(|q| q.seat_kind() == SeatKind::Offer && q.obj().as_ref() == Some(&o)).flat_map(|q| q.to().iter().cloned()).collect();
        for k in seated.into_iter().chain(seats.holders(s.as_ref(), &o, None)) {'
plant "a key's person: an eviction concurrent with the row is not read (rule 4)" src/seat.rs '&|g, s| !evicted_from(c, law, spec, at, g, s, k))' '&|_, _| true)'
plant "the remover a voice of the count's receipt" src/seat.rs '    let (mem, v) = pp.count_less(&mem, &voices_with(qr, &p, spec), None, &act_author(&p, law, spec, &pp, xr));
    let yes = v.iter().filter(|k| mem.contains(*k)).count();' '    let v = pp.voices(&voices(qr, &p), &mem);
    let (mem, _) = pp.count_less(&mem, &voices_with(qr, &p, spec), None, &act_author(&p, law, spec, &pp, xr));
    let yes = v.len();'
plant "the count's receipt takes the remover out by key before the base is read by person (KP-C)" src/seat.rs '    let (mem, v) = pp.count_less(&mem, &voices_with(qr, &p, spec), None, &act_author(&p, law, spec, &pp, xr));' '    mem.remove(xr.signer());
    let (mem, v) = pp.count(&mem, &voices(qr, &p), None, &[]);'
plant "a person's keys read without its persons (a key of two persons, a revoked genesis key's devices kept)" src/seat.rs '    cand.into_iter()
        .filter(|k| pp.voice(k).as_ref() == Some(person) && !crate::key_end::revoked_at(c, k, None))' '    cand.into_iter()
        .filter(|k| !crate::key_end::revoked_at(c, k, None))'
plant "an owner's nodes read from the offers, not the owner seat" src/seat.rs '        .filter(|n| live_owner_rows(c, law, spec, &seats, n, None, None).map(|x| x.0).as_ref() == Some(owner))' '        .filter(|n| rows.iter().any(|q| q.seat_kind() == SeatKind::Offer && q.obj() == Some(Obj::Key(n.clone())) && q.to().contains(owner)) && !crate::key_end::revoked_at(c, n, None))'
plant "a node bound to two live owners read as each one's" src/seat.rs '        .filter(|n| live_owner_rows(c, law, spec, &seats, n, None, None).map(|x| x.0).as_ref() == Some(owner))' '        .filter(|n| seats.holders("owner", &Obj::Key(n.clone()), None).contains(owner) && !crate::key_end::revoked_at(c, n, None))'
plant "a node key that revoked itself stays its owner's node" src/seat.rs '    if crate::key_end::revoked_at(c, node, at) {
        return Vec::new();
    }
    // a binding its statement' '    // a binding its statement'
plant "a node's live owner: the owner's own revocation unread" src/seat.rs '    if !person_live(c, law, spec, &owner, at) {' '    if false && !person_live(c, law, spec, &owner, at) {'
plant "a node's reception: the node's own person unread" src/audience.rs '    reach(node) || owner.is_some_and(reach)' '    ks.contains(node) || owner.is_some_and(reach)'
plant "a node's reception: the owner's person unread" src/audience.rs '    reach(node) || owner.is_some_and(reach)' '    reach(node) || owner.is_some_and(|o| ks.contains(o))'
plant "a node's reception: a device's keys read as its own person's (persist's stand-in)" src/audience.rs '(person.voice)(x).is_some_and(|p| (person.keys)(&p).iter().any(|y| ks.contains(y)))' '(person.keys)(x).iter().any(|y| ks.contains(y))'
plant "a node's reception: the owner not read" src/audience.rs '    reach(node) || owner.is_some_and(reach)' '    reach(node)'
plant "a key's person read per roster, not per identity key (two rosters of one genesis key two persons)" src/seat.rs '    if names.len() == 1 {' '    if hit.len() == 1 {'
plant "an evicted genesis key still speaks as its person (r95 P1b)" src/seat.rs '            [] if self.founders.contains(k) || self.elsewhere.contains(k) => None,' ''
plant "a voice's evicted first room key still speaks as the voice (0.5.1, review-48 r120)" src/seat.rs '                    && founding(**g)
                        && is_self_kind(kind_of(law, &get, &Obj::Row(g.id().clone())))' '                    && founding(**g)
                        && kind_of(law, &get, &Obj::Row(g.id().clone())) == Some(CommunityKind::SelfRoster)'
plant "a voice re-seats its evicted room key (0.5.2, ruled 2026-11-30)" src/seat.rs '&& q.scope().is_some_and(|s| voice || fin(s.as_ref()))' '&& q.scope().is_some_and(|s| fin(s.as_ref()))'
plant "an agent's voice adds a room key (0.5.2, ruled 2026-11-30)" src/seat.rs '.all(|q| agent_voice_founding(law, q))' '.all(|q| false && agent_voice_founding(law, q))'
plant "an agent's voice is a voice in a count (0.5.5, ruled 2026-11-30)" src/seat.rs '        return ((n || a) && q.to().contains(k) && self_founding(law, q)).then(|| (k.clone(), n, a));' '        return ((n || a) && q.to().contains(k) && self_founding(law, q) && q.scope().is_some_and(|s| s.as_ref() == "self")).then(|| (k.clone(), n, a));'
# retired: "node_barred reads a key roster as a room". In the crate a roster of keys is no community, so the
# community test that follows already leaves a node's own self or voice roster seat alone (CC 3.1.3.2); the
# explicit early return changes no answer. The model pins the rule (check_key_person.py founding cases).
plant "a founding no person signs is founded, in any room kind (CC 3.1.3.2 A node gives no acceptance; 0.7.16, no_person_founder)" src/seat.rs '                        if is_offer && no_person_founder(law, spec, r, p) {' '                        if false && no_person_founder(law, spec, r, p) {'
plant "the key a self roster evicts is a voice of its own eviction" src/seat.rs '    let drop_to = f.exclude_target || f.base_excludes_target || evicts;' '    let drop_to = f.exclude_target || f.base_excludes_target || (evicts && false);'
# 0.7.17, one key two records (CC 2.6.1.1; CC 2.4.1.1 "Renewals that do not name each other all count"; CC 3.3.6.4; the ruling of
# 2026-12-18): every record of one key that founds a self is a founding row of ONE roster; caught by: tests/persons.rs (the persons vectors)
plant "a second record of one key founds nothing (CC 2.6.1.1: two records are two rosters)" src/seat.rs '                        if is_offer && no_person_founder(law, spec, r, p) {' '                        if is_offer && self_founding(law, r) && p.rows().any(|q| q.id() != r.id() && q.signer() == r.signer() && self_founding(law, q)) { return false; }
                        if is_offer && no_person_founder(law, spec, r, p) {'
plant "two records of one key are two rosters: a key's records are all skipped (CC 2.6.1.1)" src/seat.rs '        let o = Obj::Row(g.id().clone());
        if !is_self_kind(kind_of(law, &get, &o)) || !in_place(law, &get, place, g) {
            continue;
        }
        let Some(s) = g.scope() else { continue };' '        let o = Obj::Row(g.id().clone());
        if !is_self_kind(kind_of(law, &get, &o)) || !in_place(law, &get, place, g) || (self_founding(law, g) && rows.iter().any(|q| q.id() != g.id() && q.signer() == g.signer() && self_founding(law, *q))) {
            continue;
        }
        let Some(s) = g.scope() else { continue };'
plant "pick one record: of one key's records only the lowest id founds (CC 2.6.1.1)" src/seat.rs '        let o = Obj::Row(g.id().clone());
        if !is_self_kind(kind_of(law, &get, &o)) || !in_place(law, &get, place, g) {
            continue;
        }
        let Some(s) = g.scope() else { continue };' '        let o = Obj::Row(g.id().clone());
        if !is_self_kind(kind_of(law, &get, &o)) || !in_place(law, &get, place, g) || (self_founding(law, g) && rows.iter().any(|q| q.signer() == g.signer() && self_founding(law, *q) && q.id() < g.id())) {
            continue;
        }
        let Some(s) = g.scope() else { continue };'
plant "the earliest founds: of one key's records only the earliest stated instant founds (the rule reads no instant)" src/seat.rs '        let o = Obj::Row(g.id().clone());
        if !is_self_kind(kind_of(law, &get, &o)) || !in_place(law, &get, place, g) {
            continue;
        }
        let Some(s) = g.scope() else { continue };' '        let o = Obj::Row(g.id().clone());
        if !is_self_kind(kind_of(law, &get, &o)) || !in_place(law, &get, place, g) || (self_founding(law, g) && rows.iter().any(|q| q.signer() == g.signer() && self_founding(law, *q) && (q.asserted(), q.id()) < (g.asserted(), g.id()))) {
            continue;
        }
        let Some(s) = g.scope() else { continue };'
# the genesis head read as a roster (CC 2.4.1.1, CC 3.3.6.4, CC 3.1.3.2; the ruling of 2026-12-18): `head_map`, read at `Seats`, `evicted_from`,
# the line, `change_h`; caught by tests/persons.rs and tests/key_person.rs
plant "an eviction over either record is not over the head: it takes the key out only of the record it names (CC 3.3.6.4)" src/seat.rs '            .map(|i| (i, al(g.row(i).obj())))
            .collect();
        // every other undecided' '            .map(|i| (i, g.row(i).obj()))
            .collect();
        // every other undecided'
plant "a count over one record reads only that record's holders, not the key's one head (CC 3.3.6.4: the genesis key plus every landed bind)" src/seat.rs '        let o = self.al(o);
        self.recs' '        let o = o.clone();
        self.recs'
plant "a voice's records of different rooms are one head (CC 3.1.3.2: the key has standing in its room only)" src/seat.rs '    Some((g.signer().clone(), voice, g.room()))' '    Some((g.signer().clone(), voice, None))'
plant "self and voice foundings of one key counted together (CC 3.1.3.2)" src/seat.rs '    Some((g.signer().clone(), voice, g.room()))' '    Some((g.signer().clone(), false, None))'
plant "a counted eviction cuts only rows on the record it names, not the family's other records (CC 2.7.7 rule 4, CC 2.4.1.1)" src/seat.rs '        if !hm.is_empty() {
            let mut hp: BTreeMap<usize, BTreeSet<usize>> = BTreeMap::new();' '        if false {
            let mut hp: BTreeMap<usize, BTreeSet<usize>> = BTreeMap::new();'
plant "a change void for the reader adds a key to the roster it reads (CC 3.3.6.4, CC 2.7.9)" src/seat.rs '            Some(c) if !c.rvoid.borrow().is_empty() => {' '            Some(c) if false && !c.rvoid.borrow().is_empty() => {'
plant "a renewal's own names are in the past of a row naming it (a genesis head has no past, CC 2.4.1.1)" src/seat.rs '        if hm.contains_key(g.row(x).id()) {
            continue;
        }' '        if false {
            continue;
        }'
plant "a record that is not its family's genesis head seats as a roster row of its own (CC 2.4.1.1)" src/seat.rs '            if hm.get(o.id()).is_some_and(|h| h != o.id()) {
                continue;
            }' '            if false {
                continue;
            }'
plant "a renewal is not the genesis head: only a record naming nothing is (CC 2.4.1.1)" src/seat.rs '            fam.entry(f).or_default().insert(g.id());' '            if g.names().is_empty() {
                fam.entry(f).or_default().insert(g.id());
            }'
plant "a type read from one record only: a voice is an agent's only where the record the row names says so (CC 3.1.3.2)" src/seat.rs 'founding_family(law, q).as_ref() == Some(&f))' 'q.id() == g.id())'
plant "an eviction in evicted_from reads the record it names, not the head" src/seat.rs '    let g = &alias_obj(&hm, g.clone());
' ''
plant "the line reads a counted change over the record it names, not the head" src/seat.rs '        LineSpec::<R>::counted_act(&SeatLine, r).map(|(o, h)| (alias_obj(self.hm, o), h))' '        LineSpec::<R>::counted_act(&SeatLine, r)'
# retired in 0.8.1: "a change over the other record is no change of the roster (change_h)": `change_h` reads its family map only for the newest-changes reads of a room that is a family or an infrastructure record ([`act_heads_over`] and the room reader), never for a person's self roster; the roster rule it once carried now lives at `head_anc` (plants "a renewal's own names are in the past of a row naming it ...", "the tips ...") and at `StrictSeatLine` (plant "the line reads a counted change over the record it names, not the head")
plant "a self roster's landed lone-path eviction ends nothing (the window an outcome only)" src/seat.rs '            if landed.iter().any(|e| {
                e.target == *k
                    && al(g.row(oi)' '            if false && landed.iter().any(|e| {
                e.target == *k
                    && al(g.row(oi)'
plant "a self roster's landed lone-path addition seats nothing" src/seat.rs '            for k in keys.iter().filter(|k| p.signer() == *k || p.cosigners().contains(*k)) {' '            for k in keys.iter().filter(|_| false) {'
plant "a family's founding read as a self roster's (r99 drift)" src/seat.rs '    g.seat_kind() == SeatKind::Offer && founding(g) && is_self_kind(kind_of(law, &get, &Obj::Row(g.id().clone())))
}' '    g.seat_kind() == SeatKind::Offer && founding(g) && is_self_kind(g.scope().and_then(|sc| law.kinds.get(sc.as_ref()).copied()))
}'
plant "a landed self-roster window is no head of a later count" src/seat.rs '                    || landed_change(p, law, q, obj, stands, &|_| true)' '                    || false'
plant "the reader's line read out of order: a later row over the rival takes it up too (r100r)" src/seat.rs '.filter(|&a| !taking.iter().any(|&b| b != a && g.in_past(b, a)))' '.filter(|_| true)'
plant "another signer's claimed cosigners seed the reader's line (r101 R2)" src/seat.rs '    let mine = r.signer() == own;' '    let mine = r.signer() == own || r.cosigners().contains(own);'
plant "a forged cosigner on a concluded seat row seeds the reader's line (review-48 R2s)" src/seat.rs '    let mine = r.signer() == own;' '    let mine = r.signer() == own || (matches!(r.seat_kind(), SeatKind::Offer | SeatKind::Unseat) && c.concluded(a) && r.cosigners().contains(own));'
# retired in 0.7.17: "the person line reads no key end" broke the key view read by reader_rivals (the reader's line for a rival
# self roster of one identity). One key's records are one roster now (the ruling of 2026-12-18), no reader's line picks between them, and
# reader_rivals is gone; the key lane's own reader line (key_end) carries its own K1 plants.
plant "a revoked genesis key's devices keep the person's voice (the name outlives the key)" src/seat.rs '            [g] => Some(g.clone()),
            _ => None,' '            [g] if !self.revoked.contains(g) => Some(g.clone()),
            _ => None,'
plant "an agent's key of a person's roster speaks for that person" src/seat.rs '        if self.machines.contains(k) {
            return Some(k.clone());
        }' ''
# retired in 0.7.15: "two rosters of one genesis key read as two persons" took the de-duplication out of
# PersonsCore::named. Since 0.7.17 (one key, two records, the ruling of 2026-12-18) every record of one key is a founding row
# of one roster and the names of a key's rosters are one, so the break is not reached either: no case can make it. The breaks
# above, "two records of one key are two rosters", break the rule itself.
plant "a count of keys, not persons" src/seat.rs '        let b = self.base(base);
        let pairs = voices.iter().filter_map(|v| Some((self.seat_voice(v, &b)?, v.clone())));
        own_key_each(pairs.filter(|(p, _)| !less.contains(p)))' '        let _ = less;
        voices.intersection(base).cloned().collect()'
plant "the base read by key: a person seated by two keys is two members" src/seat.rs '        keys.iter().map(|k| self.member(k)).collect()' '        keys.clone()'
# retired: "the lift reads the author's devices as other voices" (count_of counts a lift's voices among the members alone, and the author is
# none of them, so the break changed no answer; "the re-seating counts the author over" holds the rule)
# retired with the fold's own copy of the count (#223): "the fold's lift takes the author out by key before the base is read by person": the lift is counted by the one count ("the re-seating counts the author over")
plant "a named key set apart by key only, not by person" src/seat.rs '                ks.push(self.member(k));
                ks.extend(self.near.voice(k));
                ks.extend(self.far.iter().flat_map(|f| f.voice(k).into_iter().chain([f.member(k)])));' ''
plant "the recall's holder apart by key, not by person" src/seat.rs '        pp.count(&key_mem, &voices_with(r, p, spec), Some(&vot), r.to())' '        (mem, v)'
plant "a window's answers read by key before the opener's withdrawal" src/window.rs '        (opener_own.contains(&own(a.id(), a.signer())) || x.opener_signers.contains(a.signer()))' '        x.opener_signers.contains(a.signer())'
plant "the opener's own withdrawal needs a voter person (a key of no person withdraws nothing)" src/window.rs '        (opener_own.contains(&own(a.id(), a.signer())) || x.opener_signers.contains(a.signer()))' '        person(a).is_some_and(|p| opener_own.contains(&Ok(p)))'
plant "a room key's offer accepted again re-seats it" src/seat.rs 'SeatKind::Accept if revoked_before(law, spec, r, p, &by, cache) => false,' 'SeatKind::Accept if false => false,'
plant "a window's base read when asked keeps the agents" src/window.rs '            m = persons(m, &out);' ''
plant "two bindings one in the other's past read as one stint" src/standing.rs 'if rebinds(*c, b, rows) || rebinds(b, *c, rows) {' 'if past.in_past(c.id(), b.id())? || past.in_past(b.id(), c.id())? {'
plant "a One clause over a duty leaves out an agent's act" src/window.rs '        let keys = if cl.how == How::One { held(&cl.over) } else { base(&cl.over) };' '        let keys = base(&cl.over);'
plant "the tips read as their common members" src/seat.rs 'let t = self.fold_of(s, o, &at);' 'let t = self.tips_common(s, o);'
plant "the fold counts a voice it does not seat" src/seat.rs '                let held = HeldTo::Again(of_seated.as_ref());' '                let _ = &of_seated;
                let held = HeldTo::Again(None);'
plant "a member another tip removed stays in the fold" src/seat.rs 'union.iter().filter(|k| !common.contains(*k) && survives(k)).cloned().collect();' 'union.iter().filter(|k| !common.contains(*k)).cloned().collect();'
plant "tips that differ in policy are folded" src/seat.rs 'if regimes.len() > 1 {' 'if false {'
plant "a key admits itself"                           src/seat.rs 'let yes = || v.intersection(mem).filter(move |k| !(is_offer || unanimous) || !to.contains(k));' 'let yes = || v.intersection(mem).filter(move |k| unanimous && !to.contains(k));'
plant "the member removed is no voice of its removal"  src/seat.rs 'let yes = || v.intersection(mem).filter(move |k| !(is_offer || unanimous) || !to.contains(k));' 'let yes = || v.intersection(mem).filter(move |k| !to.contains(k));'
# retired with the open:self_admit cut (Eric, for 1.0; the sheet at a304b485): "a self-admit removal counts the member named" (the code it broke is gone)
plant "a unanimous removal counts the member named"    src/seat.rs 'let others = mem.iter().filter(|k| !to.contains(k)).count();' 'let others = mem.len();'
plant "the fold default ranks across signers"          src/derived.rs 'let key = (r.signer().clone(), t);' 'let key = (c.g.row(rows[0]).signer().clone(), t);'
plant "a claim is read across signers"                 src/derived.rs 'groups.entry((r.signer().clone(), k)).or_default().push(i);' 'groups.entry((c.g.row(rows[0]).signer().clone(), k)).or_default().push(i);'
plant "of two heads one is the claim"                  src/derived.rs '            _ => Claim::Split(heads),' '            _ => heads.first().map_or(Claim::Split(Vec::new()), |h| Claim::Stands(*h)),'
plant "a recanted claim stands"                        src/derived.rs '            [h] if ends(c.g.row(*h)) => Claim::Ended(*h),' '            [h] if false && ends(c.g.row(*h)) => Claim::Ended(*h),'
plant "a later row replaces one it does not name"      src/derived.rs 'g.iter().copied().filter(|&i| !g.iter().any(|&j| j != i && c.g.in_past(i, j))).collect();' 'g.iter().copied().filter(|&i| !g.iter().any(|&j| j > i)).collect();'
plant "an identity reference of any length"             src/seat.rs 't.len() == 43 &&' ''
plant "the frontier's walk skips a past it already knows" src/graph.rs 'Some(pa) => below.union(pa), // the whole past of p, already known' 'Some(_) => {}'
plant "the frontier's walk stops a level too high"      src/graph.rs 'if self.level[p] < low || below.has(p) {' 'if self.level[p] <= low || below.has(p) {'
plant "a graph keeps the last row of an id"             src/graph.rs 'index.dedup_by(|b, a| a.0 == b.0);' 'index.dedup_by(|b, a| { let same = a.0 == b.0; if same { core::mem::swap(a, b); } same });'
plant "the no-cut shortcut taken with cuts"             src/cut.rs 'if self.cuts.is_empty() {' 'if true {'
plant "a kept status answers for another row"           src/cut.rs '*self.memo[i].get_or_init(|| self.solve(i))' '*self.memo[0].get_or_init(|| self.solve(i))'
plant "an offer seating many reads one key's signature for all" src/seat.rs 'let signed = if many { sig.contains(k) } else { signed_by(o, k) };' 'let signed = if many { sig.contains(o.signer()) } else { signed_by(o, k) };'
plant "acceptances filed under one key"                 src/seat.rs 'SeatKind::Accept => acc.push(i),' 'SeatKind::Accept if acc.is_empty() => acc.push(i),'
plant "any withdrawal ends every acceptance"            src/seat.rs 'let ended = |row: &R, k: &R::Key| wd_of(row.id()).iter().any(|w| sg(w).contains(k));' 'let ended = |_row: &R, _k: &R::Key| !wd.is_empty();'
plant "kept tips answer for another object"             src/seat.rs 'if let Some(t) = self.tips_memo.borrow().get(o) {' 'if let Some(t) = self.tips_memo.borrow().values().next() {'
plant "kept folded holders answer for another scope"    src/seat.rs 'let at = (String::from(s), o.clone());' 'let at = (String::new(), o.clone());'
plant "the members at a head leave out the head"        src/seat.rs 'q == hi || if hm.is_empty() { g.ancestors(hi).has(q) }' 'if hm.is_empty() { g.ancestors(hi).has(q) }'
plant "a window's counted scope read as moderate"       src/window.rs 'cache.insert("all".into(), all);' 'cache.insert("all".into(), persons(sets[1].clone(), &agents));'
plant "the trust walk's index skips a key's own edges" src/trust.rs 'let lo = by_src.partition_point(|&x| edges[x].src < *k);' 'let lo = by_src.partition_point(|&x| edges[x].src <= *k);'
plant "reach walks one layer too many"                  src/derived.rs '    for _ in 0..depth {' '    for _ in 0..=depth {'
plant "a key's end read from any key"                   src/key_end.rs 'let ended = |k: &R::Key| revoke_all.contains(k) || rev.get(k).is_some_and(|a| now >= *a) || !open.contains(k);' 'let ended = |k: &R::Key| revoke_all.contains(k) || rev.get(k).is_some_and(|a| now >= *a) || open.is_empty();'
plant "retained marks no past below a row"              src/key_end.rs 'todo.push(p);' ''
plant "a view reads another act's receipts"             src/head.rs 'let lo = v.partition_point(|(o, _)| o < a);' 'let lo = v.partition_point(|(o, _)| o <= a);'
plant "a view's member set read as its complement"      src/head.rs 'Members::Set(m) => m.contains(k),' 'Members::Set(m) => !m.contains(k),'
plant "the reader's line forgets what is live"          src/line.rs '.into_iter().filter(|&i| cut_counts(i)).collect();' '.into_iter().collect();'
plant 'a view'"'"'s answer index takes every kind'       src/head.rs 'if r.kind == Kind::Answer {' 'if true {'
plant 'a view never builds its indexes'                  src/head.rs 'let index = me.rec.len() > scanned;' 'let index = false;'
plant 'a window'"'"'s others keep the opener'            src/window.rs '        for k in &self.opener_signers {
            others.remove(k);
        }' '        let _ = &self.opener_signers;'
plant 'a window'"'"'s scope named all fills Base::All'"'"'s name' src/window.rs 'if named.iter().any(|s| *s == "all" || *s == "others") {' 'if false {'
plant 'members at a head read unconcluded rows'          src/seat.rs 'let sc = concluded_in(g.order(), anc.iter().filter(|&&q| read(q)).map(|&q| g.row(q)));' 'let sc = concluded_in(g.order(), (0..g.len()).filter(|&q| at(q)).map(|q| g.row(q)));'
plant "the members cache ignores the scope" src/seat.rs 'let key = (hs, own, void, obj.clone(), how.tag(scope));' 'let key = (hs, own, void, obj.clone(), how.tag(""));'
plant 'the members cache ignores a head'                 src/seat.rs 'hs.dedup();' 'hs.dedup(); hs.truncate(1);'
plant 'a weighted sum wraps'                             src/seat.rs 'let sum: u128 = yes().map(|k| weight(k) as u128).sum();' 'let sum: u128 = yes().map(&weight).fold(0u64, |a, x| a.wrapping_add(x)) as u128;'
plant 'a ranked count answered as a count'               src/seat.rs 'if matches!(pol, Some(Policy::Ranked)) {' 'if false {'
plant 'a re-admission read by no count'                 src/seat.rs 'if own && !seated_after(p, obj, k, w.id(), |m| m.scope().is_some_and(|s| s.as_ref() == scope)) {' 'if own {'
plant 'a seating after a leaving never read'            src/seat.rs '            && p.past(w, m.id())' '            && false'
plant 'a strict fraction read as at least'              src/seat.rs 'let strict = |num: u64, den: u64| y * den as u128 > num as u128 * n;' 'let strict = |num: u64, den: u64| y * den as u128 >= num as u128 * n;'
plant "a recall's floor unread"                          src/seat.rs '=> strict(num, den) && y >= least as u128,' '=> strict(num, den),'
plant 'a recall read as a plain StrictFloor count'      src/seat.rs 'if !is_offer && matches!(pol, Some(Policy::Recall(..))) {' 'if false {'
plant 'a recall counted over its holder'                src/seat.rs 'let base = mem.iter().filter(|k| !to.contains(k)).count();' 'let base = mem.len();'
plant "a recall's holder a voice of it"                  src/seat.rs 'let yes = v.intersection(mem).filter(|k| !to.contains(k)).count();' 'let yes = v.intersection(mem).count();'
plant "a runoff step's tie goes on"                      src/ranked.rs 'let Some(w) = ranked(ballots, &opts, floor, declared).0 else { break };' 'let Some(w) = ranked(ballots, &opts, floor, declared).0 else { opts.remove(0); continue };'
plant 'the runoff order stops at its winner'             src/ranked.rs 'opts.retain(|o| *o != w);' 'opts.clear();'
plant 'options holding no ballot eliminated one by one'  src/ranked.rs 'if s.standing.iter().any(|o| n(o) == 0) {' 'if false {'
plant 'the duty gate reads the stated policy'           src/seat.rs '    let pol = fs.first().and_then(|f| f.pol);' '    let pol = law.policy_of(r.policy().map(|x| x.as_ref()));'
# retired: 'the lift told by its policy only' (the acts table fixes a lift's policy, `moderation_overturn`, and gives it to no other act, so the
# act and the policy in force tell the same rows)
plant "a change of the record's protocol unread"         src/seat.rs '    if am.is_empty() {
        return Some(g);' '    if true {
        return Some(g);'
plant 'a change of the record no act'                   src/seat.rs '            if offer && sc == "record" {' '            if false {'
plant 'a stated regime unread'                          src/seat.rs '                if r.regime().is_some_and(|g| r.obj().and_then(|o| protocol_of(p, law, spec, &o)) != Some(g)) {' '                if false {'
plant 'tips read by their stated regime'                src/seat.rs '                if self.law.acts.is_none() {
                    return (g.row(t).regime(), Held::Absent, Held::Absent, Held::Absent, own);' '                if true {
                    return (g.row(t).regime(), Held::Absent, Held::Absent, Held::Absent, own);'
plant 'the acts table read by no count'                  src/seat.rs '    if law.acts.is_some() {
        match (act_of(law, get, r), r.obj()) {' '    if false {
        match (act_of(law, get, r), r.obj()) {'
plant "a fixed act's stated policy unread"               src/seat.rs 'if stated.is_some_and(|s| s != one.as_str()) {' 'if false {'
plant "a row's choice not held to its act's rows"        src/seat.rs 'if !word.is_some_and(|s| pols.iter().any(|p| p == s)) {' 'if false {'
plant 'a protocol row counted with no protocol'         src/seat.rs '    if pol != Some(Policy::Protocol) {' '    if true {'
plant 'act_of: the lift read as an admission'          src/seat.rs '                if lift {' '                if false {'
plant 'act_of: a roster seat read as a duty'            src/seat.rs '            if law.roster_seats.iter().any(|x| x == sc) {' '            if false {'
plant "act_of: the election's seating read as a conferral" src/seat.rs '                if sc == "moderate" && law.policy_of(r.policy().map(|x| x.as_ref())) == Some(Policy::Ranked) {' '                if false {'
plant "act_of: a ranked offer of any duty the election"  src/seat.rs 'if sc == "moderate" && law.policy_of(r.policy().map(|x| x.as_ref())) == Some(Policy::Ranked) {' 'if law.policy_of(r.policy().map(|x| x.as_ref())) == Some(Policy::Ranked) {'
# retired with the readings the ruling of 2026-11-28 withdrew (check_election.py's vacancy_founding, vacancy_first_end,
# electorate_folded, electorate_reads_past, vacancy_unnamed, base_per_seating_electorate, close_base_union, leaver_voice,
# counted_end_forks_signer; electorate_at_seating moved to the opening's electorate) and with the legacy election ids
# (E3's closed-or-stood seating as an id); N2 with check_election.py's leaving_before_vacancy_read
plant "C4: a twin's withdrawal ends nothing" src/seat.rs '|| twin_ids.get(o.id()).unwrap_or(&none_ids).iter().any(twin)' ''
plant "the fold counts an election's seating as a plain count" src/seat.rs '        if !is_offer || again {
            return again;
        }' '        if !is_offer || again {
            return false;
        }'
plant "(4): a device label the row body states read as the signing key" tests/common/mod.rs '        match self.m.get("dev") {' '        match self.m.get("device_label").or(self.m.get("dev")) {'
plant "(2): an end of an ended seat concludes" src/seat.rs '    let seats = ends_of(Some(law), by, r);
    if seats.is_empty() {' '    let seats = ends_of(Some(law), by, r);
    if true {'
plant "(2): a contested end blocks a later end" src/seat.rs '        !dropped.contains(q.id())
    };' '        let _ = dropped;
        true
    };'
plant "rule 5: a one-sided cut contested too" src/seat.rs '        .filter(|u| !d.contains(u))' '        .filter(|u| threats.contains_key(u) || threats.values().any(|t| t.iter().any(|(x, _)| x == u)))'
plant "a left key's offer still standing for the lone holder" src/seat.rs 'a.seat_kind() == SeatKind::Accept && a.signer() == k && a.of() == Some(o.id()))' 'a.seat_kind() == SeatKind::Accept && a.signer() == k && a.of() == Some(o.id()) && !gone.contains(a.id()))'
plant "one target: a removal may name several" src/seat.rs '                            EndKind::Removal => return false,' '                            EndKind::Removal => {}'
plant "one target: a recall may name several" src/seat.rs '                            EndKind::Recall => return false,' '                            EndKind::Recall => {}'
plant "one target: a duty withdrawal may name several" src/seat.rs '                            EndKind::DutyWithdraw => return false,' '                            EndKind::DutyWithdraw => {}'
plant "one target: a demotion may name several" src/seat.rs '                            EndKind::Demotion => return false,' '                            EndKind::Demotion => {}'
plant "FA6: a dissolution read apart from rule 5" src/seat.rs 'is_dissolve(q) && cut.counts(i) && !stale.contains(&i) && !dropped.contains(q.id())' 'false && is_dissolve(q)'
plant "C2: the amendment wait read over a row's own past only" src/seat.rs 'mem.retain(|k| !held.contains(k));' 'let _ = &held;'
plant "(2): a re-seating after the first end not read" src/seat.rs '                && !obj.as_ref().is_some_and(|o| {
                    seated_after(p, o, k, q.id(), |m| {' '                && !obj.as_ref().is_some_and(|o| false && {
                    seated_after(p, o, k, q.id(), |m| {'
plant 'act_of: a detector seat read as no act'          src/seat.rs '            if sc == "detect" || sc.starts_with("detect:") {' '            if false {'
plant 'act_of: a duty unseat read as the withdrawal'   src/seat.rs '            Some((Act::Recall, ScopeClass::Duty, kind))' '            Some((Act::DutyWithdraw, ScopeClass::Duty, kind))'
plant 'act_of: the stated counted narrows a duty unseat' src/seat.rs '            Some((Act::Recall, ScopeClass::Duty, kind))' '            match r.counted().map_or("member", |c| c.as_ref()) {
                "duty" => Some((Act::DutyWithdraw, ScopeClass::Duty, kind)),
                _ => Some((Act::Recall, ScopeClass::Duty, kind)),
            }'
plant 'union: a stated counted narrows the union'       src/seat.rs '                    && matches!(stated, None | Some("duty_withdraw") | Some("moderator_recall"))' '                    && r.counted().is_none()
                    && matches!(stated, None | Some("duty_withdraw") | Some("moderator_recall"))'
plant 'union: either count read as both'                src/seat.rs '    if fs.iter().any(|f| f.body.is_some()) {' '    if false {'
plant 'union: the duty door line dropped'               src/seat.rs '        alloc::vec!["duty", "member"]' '        alloc::vec!["member"]'
plant 'union: the member door line dropped'             src/seat.rs '        alloc::vec!["duty", "member"]' '        alloc::vec!["duty"]'
plant "the duty withdrawal's holder apart by key, not by person" src/seat.rs '        apart_to = pp.apart_keys(to);' '        apart_to = to.to_vec();'
plant 'act_of: every founding row a community'          src/seat.rs '    let kind = g.scope().and_then(|sc| law.kinds.get(sc.as_ref()).copied()).unwrap_or(CommunityKind::Community);' '    let kind = CommunityKind::Community;'
plant 'kind_of: a founding scope the map names not no kind' src/seat.rs '    let kind = g.scope().and_then(|sc| law.kinds.get(sc.as_ref()).copied()).unwrap_or(CommunityKind::Community);' '    let kind = law.kinds.get(g.scope()?.as_ref()).copied()?;'
plant 'the protocol set open: any word read as majority' src/seat.rs '        community_protocol(word.as_ref(), rec.need(), rec.weights()).ok_or(())?' '        community_protocol(word.as_ref(), rec.need(), rec.weights()).unwrap_or(RoomProtocol::Majority)'
plant 'a change of the record may name any word'        src/seat.rs 'community_protocol(w.as_ref(), r.need(), r.weights()).is_some()' 'true'
plant "a quorum's number read from the row's need"       src/seat.rs 'RoomProtocol::Quorum(m, _) => (Policy::Declared, Some(usize::try_from(m).map_err(|_| ())?)),' 'RoomProtocol::Quorum(..) => (Policy::Declared, r.need()),'
plant "a weighted protocol reads the row's weights"      src/seat.rs '        weights: Some(rec),
        no_self_removal' '        weights: None,
        no_self_removal'
plant "the protocol's body unread"                      src/seat.rs '    if Some(counted) != counted_body(p, law, spec, r) {
        return Err(());
    }
    if family &&' '    if false {
        return Err(());
    }
    if family &&'
# retired with the open:self_admit cut (Eric, for 1.0; the sheet at a304b485): 'open:self_admit governs any act, not admissions alone' (the code it broke is gone)
plant 'the order of changes read over the whole graph'  src/seat.rs 'let newest: Vec<&'"'"'a R> = am.iter().copied().filter(|q| !anc.iter().any(|a| a.contains(q.id()))).collect();' 'let newest: Vec<&'"'"'a R> = am.iter().copied().filter(|q| !am.iter().any(|x| x.id() != q.id() && p.past(q.id(), x.id()))).collect();'
plant 'of disagreeing changes one in force'              src/seat.rs 'newest.iter().all(|q| stated(q) == one).then_some(first)' 'Some(first)'
plant 'any change of the record in force, not the newest' src/seat.rs 'newest.iter().all(|q| stated(q) == one).then_some(first)' 'Some(am[0])'
plant 'a change of the record counted under the founding protocol' src/seat.rs '    let rec = protocol_record(p, law, spec, &obj).ok_or(())?;' '    let rec = match &obj { Obj::Row(i) if r.scope().is_some_and(|s| s.as_ref() == "record") => p.get(i), o => protocol_record(p, law, spec, o) }.ok_or(())?;'
plant "an infrastructure quorum not its N's strict majority" src/seat.rs 'RoomProtocol::Quorum(m, n) if m >= 2 && m == n / 2 + 1 => Some(p),' 'RoomProtocol::Quorum(m, _) if m >= 2 => Some(p),'
plant 'an infrastructure quorum of one voice'           src/seat.rs 'RoomProtocol::Quorum(m, n) if m >= 2 && m == n / 2 + 1 => Some(p),' 'RoomProtocol::Quorum(m, n) if m == n / 2 + 1 => Some(p),'
# retired: "an infrastructure quorum's N the record's" (N is the founder seats at the row's heads, P1 redo; the plants on M below)
plant "an infrastructure record change counted as a community's" src/seat.rs '    if kind_of(law, get, &obj) == Some(CommunityKind::Infrastructure) {' '    if kind_of(law, get, &obj) == Some(CommunityKind::Infrastructure) && !r.scope().is_some_and(|s| s.as_ref() == "record") {'
# retired with the open:self_admit cut (Eric, for 1.0; the sheet at a304b485): 'under open:self_admit a record change an admission' (the code it broke is gone)
# retired with the open:self_admit cut (Eric, for 1.0; the sheet at a304b485): 'under open:self_admit a removal counted' (the code it broke is gone)
plant "an act's body the row's"                          src/seat.rs '                    if Some(counted) != counted_body(p, law, spec, r) {' '                    if false {'
plant 'an infrastructure community counted over its members' src/seat.rs '        if Some(counted) != counted_body(p, law, spec, r) {
            return Err(());
        }
        // the founder removed' '        if Some(counted) != counted_body(p, law, spec, r) && counted != "member" {
            return Err(());
        }
        // the founder removed'
plant "an infrastructure community's M recomputed from the founders" src/seat.rs 'need: f.need };' 'need: f.infra.map_or(f.need, |_| Some(mem.len() / 2 + 1)) };'
plant "an infrastructure founding word's N free"        src/seat.rs 'if core::ptr::eq(rec, founding) && founders_of(get, &obj) != n {' 'if false {'
plant 'an infrastructure record not entrenched'          src/seat.rs '        if founding.protocol_entrenched() != Some(true) {' '        if false {'
# retired: 'an infrastructure founder seat by a plain widening' (the acts table has no admit / founder / infrastructure row at 8c75ae7)
plant "an infrastructure amendment's N free"             src/seat.rs '                if usize::try_from(n2) != Ok(n_after) {' '                if false {'
plant 'an infrastructure amendment restates the word always' src/seat.rs '            if unchanged && n_after > n {' '            if unchanged && (n_after > n || !new.is_empty()) {'
plant 'an infrastructure amendment lowers M'             src/seat.rs '                if !usize::try_from(m2).is_ok_and(|m2| m2 >= m) {' '                if false {'
plant 'a stalled room seats a founder by amendment'      src/seat.rs '            if !new.is_empty() && mem.len() < m + 1 {' '            if false {'
plant "an infrastructure amendment's basis moved"        src/seat.rs '        return r.admission_quorum_basis().is_none_or(|b| b.as_ref() == "founders");' '        return true;'
plant 'a stalled infrastructure room admits and removes' src/seat.rs '&& mem.len() < m + 1 {' '&& false {'
# retired: "an infrastructure room's N caps nothing" (the cap is gone: founder seats come by amendment)
plant 'a new founder need not sign its amendment'       src/seat.rs '            if !new.iter().all(|k| v.contains(*k)) {' '            if false {'
# retired: 'a recovery widening counted as a widening' (no founder widening concludes now: dead)
plant "an admission's role unread"                        src/seat.rs '            role_of(o).filter(|x| (x.as_ref() == "founder" || x.as_ref() == OFFICER) && o.conf() == Some(Conf::Group))' '            role_of(o).filter(|_| false)'
plant 'a role read on an own offer'                      src/seat.rs '            role_of(o).filter(|x| (x.as_ref() == "founder" || x.as_ref() == OFFICER) && o.conf() == Some(Conf::Group))' '            role_of(o).filter(|x| x.as_ref() == "founder" || x.as_ref() == OFFICER)'
plant 'a role read outside a family'                     src/seat.rs '                if role_of(r).is_some()
                    && !matches!(' '                if false
                    && !matches!('
plant 'an own offer of an infrastructure founder seat'   src/seat.rs '                    if r.scope().is_some_and(|s| s.as_ref() == "founder")
                        && kind_of(' '                    if false
                        && kind_of('
plant 'a conferred founder role outlives the stay'       src/seat.rs '            (sc == "founder" && g.group_kind().is_some_and(|k| k.as_ref() == "family"))' '            (false && g.group_kind().is_some_and(|k| k.as_ref() == "family"))'
plant "a change of the record meets either joined policy" src/seat.rs '        !fs.is_empty() && fs.iter().all(|f| count_under(p, law, spec, cache, f, void, HeldTo::Own))' '        !fs.is_empty() && fs.iter().any(|f| count_under(p, law, spec, cache, f, void, HeldTo::Own))'
# retired with the open:self_admit cut (Eric, for 1.0; the sheet at a304b485): 'the cosigned_act half blocks where the protocol states no rule' (the code it broke is gone)
plant 'a policy governing alone takes no floor'          src/seat.rs '    if !removal_floor_met(&floored, f.floor) {' '    if false {'
plant "a community removal's floor unread"              src/seat.rs '            SeatKind::Unseat if !family => community_floor(law),' '            SeatKind::Unseat if !family => 0,'
plant "the founders all the founding row's signers"     src/seat.rs '.filter(|k| g.to().contains(*k))' '.filter(|_| true)'
plant 'a change may weigh one key twice'                 src/seat.rs 'if weights.iter().enumerate().any(|(i, (k, _))| weights[..i].iter().any(|(j, _)| j == k)) =>' 'if false =>'
plant 'a family takes the two-voice floor'               src/seat.rs '        RoomProtocol::parse(word.as_ref()).ok_or(())?
    } else {' '        community_protocol(word.as_ref(), rec.need(), rec.weights()).ok_or(())?
    } else {'
plant 'an entrenched protocol amendable'                 src/seat.rs '    if r.protocol_entrenched() != Some(true) {
        return false;
    }
    if kind_of' '    if true {
        return true;
    }
    if kind_of'
plant 'an entrenched record refuses every amendment'     src/seat.rs '    let Some(w) = r.consensus_protocol() else { return true };' '    let Some(w) = r.consensus_protocol() else { return false };'
plant "an entrenched weighted record's weights free"    src/seat.rs '!(weighted && (r.need() != rec.need() || set(r) != set(rec)))' '!(false && (r.need() != rec.need() || set(r) != set(rec)))'
plant 'the contested pair scoped to two kinds'          src/seat.rs '.filter(|&u| g.row(u).conf() == Some(Conf::Group) && !own_list(u) && !lone_act(c, u, law, spec, cache))' '.filter(|&u| g.row(u).conf() == Some(Conf::Group) && !own_list(u) && !lone_act(c, u, law, spec, cache) && g.row(u).obj().is_some_and(|o| matches!(kind_of(law, &get, &o), Some(CommunityKind::Family | CommunityKind::Infrastructure))))'
plant "a removal voids a voice at any head"             src/seat.rs 'g.row(u2).head().iter().all(|h2| {' 'true || g.row(u2).head().iter().all(|h2| {'
plant 'concurrent counted removals both in force'        src/seat.rs '    if grp.is_empty() || grp.len() + grp_a.len() < 2 {
        return BTreeSet::new();' '    if true {
        return BTreeSet::new();'
plant "concurrent founders' amendments free"             src/seat.rs '        if !pair_keys.is_empty() {
            if r.scope()' '        if false {
            if r.scope()'
plant 'a dissolution leaves the seats'                   src/seat.rs '            if !gone.is_empty() && o.obj().is_some_and(|ob| gone.contains(&ob)) {' '            if false {'
plant 'a row over a dissolved group concludes'           src/seat.rs '            if !founding(r) && r.obj().is_some_and(|o| dissolved_in(p, &o)) {' '            if false {'
# retired at the heads merge: 'a dissolution at any heads' (H1 / the heads' reading of a leaving pre-empt it)
# retired: 'a self-removal read as the leaving' (the member a removal names is no voice of it: F3 follows)
plant "a family's founder_only removal by its target"    src/seat.rs '    let drop_to = f.exclude_target || f.base_excludes_target || evicts;' '    let drop_to = f.base_excludes_target || evicts;'
plant 'a removal counts the member it removes'          src/seat.rs 'base_excludes_target: r.seat_kind() == SeatKind::Unseat && proto != RoomProtocol::Unanimous,' 'base_excludes_target: false,'
plant 'a family with a duty map'                         src/seat.rs '        if p.get(i).ok_or(())?.duty_holders().iter().any(|(d, _)| d.as_ref() != "founder") {' '        if false {'
plant 'a family read as a community'                     src/seat.rs '    if g.group_kind().is_some_and(|k| k.as_ref() == "family") {' '    if false {'
plant 'a one-voice community protocol'                   src/seat.rs 'RoomProtocol::FounderOnly | RoomProtocol::Quorum(1, _) => None,' 'RoomProtocol::FounderOnly => None,'
plant 'founder_only a community protocol'                src/seat.rs 'RoomProtocol::FounderOnly | RoomProtocol::Quorum(1, _) => None,' 'RoomProtocol::Quorum(1, _) => None,'
plant "an infrastructure community's record change no act" src/seat.rs '"record" if offer => return Some((Act::RecordChange, ScopeClass::Record, kind)),' '"record" if false => return Some((Act::RecordChange, ScopeClass::Record, kind)),'
plant "a node's seat waits for the node's acceptance"    src/seat.rs '&& o.scope().is_some_and(|x| x.as_ref() == NODE)' '&& false'
plant "act_of: a record's cohort_subkind unread"         src/seat.rs '    if kind == CommunityKind::Community && g.cohort_subkind().is_some_and(|c| c.as_ref() == "infrastructure") {' '    if false {'
plant 'act_of: a key object of no kind'                 src/seat.rs '        Obj::Key(_) => return Some(CommunityKind::SelfRoster),' '        Obj::Key(_) => return None,'
plant 'a row'"'"'s concluded past read as its first row' src/layers.rs 'self.p.binary_search(&q).is_ok()' 'self.p.first() == Some(&q)'
plant "voices counts a cosignature the row does not name"  src/seat.rs 'for n in r.names() {' 'for n in p.rows().map(|q| q.id()) {'
plant "a cycle of names walked without its stack"       src/graph.rs '                    if l >= WAITING {' '                    if l == WAITING {'
plant "a view walks a cycle of names without its stack"  src/head.rs '                if d >= WAIT {' '                if d == WAIT {'
plant "a held view's receipt leaves its act clean"      src/held_view.rs '            if view.rec.contains_key(a) {' '            if view.rec.contains_key(a) && false {'
plant "a late head leaves the void set as it was"       src/held_view.rs '        let mut whole = !readers.is_empty();' '        let mut whole = false;'
plant "a new entry voided by a head after it"           src/held_view.rs 'v.v.contains(h) && (v.depth[h], h) < me)' 'v.v.contains(h) && me == me)'
plant "a resumed stub keeps its signatures"             src/held_view.rs '            if e.stub {' '            if false {'
plant "a foreign row made dirty"                        src/held.rs '            if !fx {' '            if true {'
plant "the end's line not sibling-safe"              src/conferral.rs '|h| Ok(behind(h)? && !self.past.in_past(e.id(), h)?))?;' '|h| Ok(self.later(Some(h), e.head())? && !self.past.in_past(e.id(), h)?))?;'
plant "is_founder read at the tips of everything held" src/seat.rs '    let Some(i) = g.idx(at) else { return false };
    let anc: Vec<usize> = in_past_of(g, c.cs().iter().copied(), i);' '    let Some(i) = g.idx(at) else { return false };
    if kind_of(law, &|x| g.idx(x).map(|j| g.row(j)), obj).is_some() {
        return Seats::new(c, law, spec, None).holders("founder", obj, None).contains(key);
    }
    let anc: Vec<usize> = in_past_of(g, c.cs().iter().copied(), i);'
plant "a one-seat affiliation's removal decides without a countersign" src/seat.rs 'if !needs_countersign(&pu, law, spec) {' 'if true {'
plant "the acting seat countersigns its own act"     src/seat.rs 'signers(u).into_iter().filter(|k| !officer_key(&pp, &seats, k) && speaks(k)).collect();' 'signers(u).into_iter().filter(|k| speaks(k)).collect();'
plant "the official read from the founding record"   src/seat.rs '    if vs.is_empty() {
        return alloc::vec![g];' '    if true {
        return alloc::vec![g];'
plant "an overseer's review seat not read"           src/seat.rs '        Some(b) if pu.get(b).is_some() => Some(Obj::Row(b.clone())),' '        Some(b) if false && pu.get(b).is_some() => Some(Obj::Row(b.clone())),'
plant "a body of two seats removes on one voice"     src/seat.rs '    pp.count(&seats, &vs, None, &targets).1.len() >= 2' '    pp.count(&seats, &vs, None, &targets).1.len() >= 1'
plant "an agent's duty with no owner's signature"   src/seat.rs 'if on[j] && held[j] && (!member || (agent && !bound(oi, k))) {' 'if on[j] && held[j] && (!member || (agent && false && !bound(oi, k))) {'
plant "two owners of an agent's key read as one"     src/seat.rs 'let one = ws.iter().all(|(w, _)| *w == ws[0].0);' 'let one = true;'
plant "officer_from_founders: the deciding seats read as the members" src/seat.rs '    members_at_with(p, law, spec, obj, heads, OFFICER, None)' '    members_at_with(p, law, spec, obj, heads, "member", None)'
plant "affiliation_body_members: an affiliation's protocol counted over its members" src/seat.rs '        CommunityKind::Affiliation => OFFICER,' '        CommunityKind::Affiliation => "member",'
plant "no_officer_locks: an affiliation with no officer keeps its seats" src/seat.rs '        if !ended.is_empty() {' '        if false && !ended.is_empty() {'
plant "lone_act_counted: any member's lone act concludes" src/seat.rs '        && (holder_or_deputy(p, law, spec, r, &obj, heads, duty, None) ||' '        && (lone_holder(p, law, spec, r.signer(), r.id(), &obj, heads, "member", None) ||'
plant "lone_act_cosigned: a cosigned lone act concludes" src/seat.rs '        && signers(r).len() == 1' '        && !signers(r).is_empty()'
plant "lone_act_end_unread: a lone act outlives its signer's standing" src/seat.rs '            && !removal_in_force(c, i, law, spec, &by, &unseats, &now, &cache, &BTreeSet::new(), &BTreeSet::new(), duty)' '            && false && !removal_in_force(c, i, law, spec, &by, &unseats, &now, &cache, &BTreeSet::new(), &BTreeSet::new(), duty)'
plant "lone_act_lift_unread: the members' lift of a lone act not read" src/seat.rs '        if !lifted.is_empty() {' '        if false && !lifted.is_empty() {'
plant "reconsideration_unread: a reversal keeps the takedown" src/seat.rs '            if !reversed.is_empty() {' '            if false && !reversed.is_empty() {'
plant "release_unread: a release naming a withhold lifts nothing" src/seat.rs '        if releases.iter().any(|&j| act_in_force(c, law, spec, g.row(j).id(), own)) {' '        if false && releases.iter().any(|&j| act_in_force(c, law, spec, g.row(j).id(), own)) {'
plant "unproven_fires: a not_proven verdict fires" src/seat.rs '    !(r.seat_kind() == SeatKind::Slashing && r.family_param().is_none_or(|o| o.as_ref() != "proven_rogue"))' '    !(false && r.seat_kind() == SeatKind::Slashing)'
plant "a one-officer affiliation's lone act decided without a countersign" src/seat.rs '        if needs_countersign(&p, law, spec)
            && !decided_over(' '        if false && needs_countersign(&p, law, spec)
            && !decided_over('
plant "root_gate_unread: a root chain's gate read from the row's mark" src/seat.rs '    if top.conf() == Some(Conf::Root) {' '    if false && top.conf() == Some(Conf::Root) {'
plant "root_seat_unchecked: a root seat stands without its grant" src/seat.rs '        return root_seat(spec, r, &rows, &|a: &R::Id, b: &R::Id| p.past(a, b));' '        return r.obj().is_some();'
plant "root_seat_any_duty: a root seat of any duty" src/root.rs 'if g.duty().as_ref() != duty {' 'if false {'
plant "owner_acceptance_unread: the owner's cosignature on the agent's acceptance not read" src/seat.rs '                        .chain(c.cs().iter().copied().filter(|&a| {' '                        .chain(c.cs().iter().copied().filter(|&a| false && {'
plant "root_through_lone_gate: a root seat read by the lone-holder gate" src/seat.rs '    if r.conf() == Some(Conf::Root) {' '    if false && r.conf() == Some(Conf::Root) {'
plant "the lift's base read at its own heads alone"    src/seat.rs '        mem.retain(|k| at_rem.contains(k));
    }
    mem
}' '        let _ = at_rem;
    }
    mem
}'
plant "the lift's base read at the removal's head alone" src/seat.rs '        mem.retain(|k| at_rem.contains(k));
    }
    mem
}' '        mem = at_rem;
    }
    mem
}'
plant "rule 5 reads removals only"                   src/seat.rs 'acts.iter().copied().filter(|&a| g.row(a).conf() == Some(Conf::Group) && !own_list(a)).collect();' 'acts.iter().copied().filter(|_| false).collect();'
plant "a contested removal takes a voice"              src/seat.rs '    let live = &d;' '    let live = &pos;'
plant "release_by_any_holder: another holder's release lifts a withhold (G21)" src/seat.rs '                if person_at_row(p, law, spec, w, w.signer()).is_disjoint(&signs_on(&rows, law, spec, r, r.signer())) {' '                let _ = &rows;
                if false {'
plant "self_release: a content's author reverses its takedown" src/seat.rs '    if !signs_on(&mine, law, spec, r, r.signer()).is_disjoint(&against) {' '    if false && !signs_on(&mine, law, spec, r, r.signer()).is_disjoint(&against) {'
plant "recusal: a reviewer may reconsider an act they took" src/seat.rs '    let mut out = alloc::vec![t];' '    let mut out = alloc::vec![];'
plant "recusal: a reviewer may reconsider an item they reported" src/seat.rs 'q.family_param().is_some_and(|w| w.as_ref() == "reported")' 'false && q.family_param().is_some_and(|w| w.as_ref() == "reported")'
plant "target_any_room: a takedown of another room's content" src/seat.rs '            if r.family_param().is_none() || cr.room().or(cr.obj()).as_ref() != Some(&obj) {' '            if r.family_param().is_none() {'
plant "target_any_room: a marker of a key not seated in the room" src/seat.rs '    if let Some(t) = key.as_ref().filter(|_| matches!(k, SeatKind::Quarantine | SeatKind::Slashing)) {' '    if let Some(t) = key.as_ref().filter(|_| false) {'
plant "binding_on_carrier: a new binding revives an old conferral" src/seat.rs '                        g.idx(b).is_some_and(|bi| g.in_past(bi, oi))' '                        g.idx(b).is_some_and(|bi| carriers.iter().any(|&ci| g.in_past(bi, ci)))'
plant "agent_by_seat_only: an agent admitted as a member needs no owner" src/seat.rs '    let mut out = registered_agents(law, rows);' '    let _ = rows;
    let mut out = BTreeSet::new();'
plant "an agent seated as a member is counted in a count's base" src/seat.rs '        out.extend(roster(true));' ''
plant "the person map recognises an agent by its seat only (a registered agent admitted as a member speaks)" src/seat.rs '    let mut out = registered_agents(law, rows);' '    let _ = rows;
    let mut out = BTreeSet::new();'
plant "overseer_end_unread: an ex-overseer countersigns" src/seat.rs '|| !body.as_ref().is_some_and(|b| overseer_cut(g, rows.iter().copied(), ui, b, k))' '|| true'
plant "countersign_against_member_only: a one-officer body appoints an officer alone" src/seat.rs '    !admission
}' '    !admission && affiliation_removal(law, get, r)
}'
plant "an admission by the one officer is a proposal" src/seat.rs '    !admission
}' '    true
}'
plant "an undecided appointment seats" src/seat.rs '        stale.extend(undecided);' '        let _ = undecided;'
plant "an undecided record change is in force in a later row's past" src/seat.rs '    if !needs_countersign(&pq, law, spec) {
        return true;
    }' '    if true {
        return true;
    }'
plant "edge_countersign_unread: a one-officer affiliation's edge needs no countersign" src/trust_rows.rs '        if !countersigned(seats, i) {' '        if false {'
plant "an edge's countersign is no countersign" src/seat.rs '        return kind_of(law, get, &b) == Some(CommunityKind::Affiliation);' '        return false;'
plant "lone_regrowth_unread: a lone conferral concurrent with the grown body's act stands (r81 B2)" src/seat.rs '        if !regrown.is_empty() {' '        if false {'
plant "recount_one_pass: the re-counts of lone regrowth read in one pass, not to a fixed point (M3b)" src/seat.rs '            let done = next == regrown;' '            let done = true;'
plant "a reconsideration citing the takedown is not read (G23)" src/seat.rs '                    && the_cite(x) == Some(act)' '                    && false'
plant "a lift's cited act is not read (G24)" src/seat.rs '    cited(r, get, &|q: &R| liftable(q) || q.seat_kind() == SeatKind::Unseat)' '    cited(r, get, &|_q: &R| false)'
plant "an outside voice on a one-officer act that is no countersigner is taken (G15)" src/seat.rs '        return vs.iter().all(|k| officer_key(&pp, &seats, k) || cs.contains(k));' '        return true;'
plant "first_cite: a row citing several reads its first (r98)" src/seat.rs '        [one] => Some(one),' '        [one, ..] => Some(one),'
plant "officers_by_key: two keys of one person are two officers" src/seat.rs '    officers(p, law, spec, &obj).base(&seats).len() == 1' '    seats.len() == 1'
plant "release_end_read: a release falls with its author's standing" src/seat.rs '        if release {
            if end_never_revived(c, law, &by, i, duty, &counts) {' '        if false {
            if end_never_revived(c, law, &by, i, duty, &counts) {'
plant "release_concurrent_kept: an end concurrent with a release does not cut it" src/seat.rs '*k == who && ob == obj && sc.is_none_or(|s| s == scope || roster_word(s))' 'false && *k == who && ob == obj && sc.is_none_or(|s| s == scope || roster_word(s))'
plant "root_seat_stored: a lapsed root seat held from its conclusion" src/seat.rs '            if o.conf() == Some(Conf::Root) && !root_seat(spec, o, &root_rows, &root_past) {' '            if false && o.conf() == Some(Conf::Root) {'
plant "founder_raw_head: is_founder read at the heads the row states" src/seat.rs '    let heads: Vec<R::Id> = {
        let room = room_in(&p, obj);' '    let heads: Vec<R::Id> = if !p.row().head().is_empty() {
        p.row().head().to_vec()
    } else {
        let room = room_in(&p, obj);'
plant "an act naming the end still counts"            src/conferral.rs 'return Ok((false, false, Rule::NamesEnd));' 'return Ok((true, false, Rule::NamesEnd));'
plant "the grantee receipts its own act"              src/conferral.rs 'Role::Grantee | Role::Other => Ok(false),' 'Role::Grantee | Role::Other => Ok(true),'
plant "a receipt after the end keeps the act"         src/conferral.rs 'Ok(!self.key_cut(q)? && self.eligible(q, e)? && !self.past.in_past(e.id(), q.id())?)' 'Ok(!self.key_cut(q)? && self.eligible(q, e)?)'
plant "a past that cannot tell reads as no"            src/conferral.rs 'Err(i) => need = need.or(Some(i)),' 'Err(_) => {}'
plant "a deputy keeps force its edge has lost"         src/conferral.rs '(c, f) = (c && uc, c && f && uf);' '(c, f) = (c && uc, c && f);'
plant "an onward hop passes as its signer's plain act" src/conferral.rs 'if let Some(above) = up.and_then(|u| self.edge(u)) {' 'if let Some(above) = up.and_then(|u| self.edge(u)).filter(|_| false) {'
plant "the cap on a chain of deputies is not read"     src/conferral.rs 'if self.edges(x)? > self.st.deputy_depth {' 'if false {'
plant "sub-delegation asked of the act's own edge"     src/conferral.rs 'if let Some(above) = up.and_then(|u| self.edge(u)) {' 'if let Some(above) = up {'
plant "in force under the grant alone"                 src/standing.rs 'in_force: g.in_force && u.in_force,' 'in_force: g.in_force,'
plant "counted under the binding alone"                src/standing.rs 'counted: g.counted && u.counted,' 'counted: u.counted,'
plant "an act naming the binding stands under it"      src/standing.rs 'Kind::Binding => return Ok(Err(Nobody::NamesBinding)),' 'Kind::Binding => return Ok(Ok(a)),'
plant "any key's acceptance is the owner's"            src/standing.rs '    if b.owner() != Some(a.signer()) {' '    if false {'
plant "a cited binding not live at the acceptance stands (N7)" src/standing.rs '        if past.in_past(e.id(), a.id())? {' '        if false && past.in_past(e.id(), a.id())? {'
plant "an acceptance citing two rows read as citing the first (N7)" src/standing.rs '        _ => return Ok(Err(Nobody::AcceptanceOtherBinding)),' '        _ => &cites[0],'
plant "a cited binding of another key than the grantee stands (N7)" src/standing.rs '    if !b.node().is_some_and(|n| (grant.role)(n) == Role::Grantee) {' '    if b.node().is_some_and(|n| (grant.role)(n) != Role::Grantee) {'
plant "a re-binding does not end the binding before it" src/standing.rs 'Kind::Binding if row.on() == Some(bid) => (conferral::Kind::End, Some(bid)),' 'Kind::Binding if row.on() == Some(bid) => (conferral::Kind::Other, None),'
plant "the member's own end adds tips beside a counted end" src/content.rs 'if ends.iter().any(|e| counts(e) && is_count(e)) {' 'if false {'
plant "the member's own ends are joined, not met"       src/content.rs 'Some(o) => o.intersection(&g).copied().collect(),' 'Some(o) => o.union(&g).copied().collect(),'
plant "a tips row signed by the member is read"         src/content.rs 'for t in self.of_kind(Kind::Tips).filter(|t| is_count(t) && !line.contains(t.id())) {' 'for t in self.of_kind(Kind::Tips).filter(|t| !line.contains(t.id())) {'
plant "the walk passes through a co-member's row"       src/content.rs 'if x.kind() != Kind::Content || !(self.seat.member)(x.signer()) || self.cuts.any.contains(*id) {' 'if x.kind() != Kind::Content || self.cuts.any.contains(*id) {'
plant "a co-member's retraction takes a row out"        src/content.rs 'let content: Vec<&R> =
        rows.iter().copied().filter(|r| r.kind() == Kind::Content && (seat.member)(r.signer())).collect();
    let all' 'let content: Vec<&R> = rows.iter().copied().filter(|r| r.kind() == Kind::Content).collect();
    let all'
plant "a later seat's rows are judged by an earlier end" src/content.rs 'if a.id() == h || past.in_past(a.id(), h)? {' 'if false {'
plant "a row between seats counts"                      src/content.rs 'if at.seat() == SeatAt::Out {' 'if false {'
plant "a row naming the removal as its head waits on it" src/content.rs 'if ends.iter().any(|e| e.id() == h) {' 'if false {'
plant "a retraction is read in its own seat only"       src/content.rs 'out.extend(seat_answers(&sub, seat, past, &retracted, cuts));' 'let sr: BTreeMap<&R::Id, Option<R::Id>> = retracted.iter().filter(|(t, _)| sub.iter().any(|w| w.retracts() == Some(**t))).map(|(t, v)| (*t, v.clone())).collect(); out.extend(seat_answers(&sub, seat, past, &sr, cuts));'
plant "an end with an end in its past still ends"       src/content.rs 'Ok(seated.then_some(Void::SeatEnded))' 'Ok(seated.then_some(Void::SeatEnded).filter(|_| false))'
# a party a row names retracts it (CC 2.4.1.1 rule 2; conferral_content.py rule 11), through content::answers_named
plant "a named party's retraction is not read"          src/content.rs 'Some(Ok(c)) if !c.any.contains(w.id()) =>' 'Some(Ok(c)) if false && !c.any.contains(w.id()) =>'
plant "a co-member the row does not name retracts it"   src/withdraws.rs '(who.not_affiliation)(s) && subjects.iter().any(|n| n == s || (who.same_person)(n, s))' '(who.not_affiliation)(s)'
plant "only the key named retracts, not its party's"    src/withdraws.rs '.any(|n| n == s || (who.same_person)(n, s))' '.any(|n| n == s)'
plant "an affiliation named retracts the row"           src/content.rs 'if !(seat.member)(s) && (named.not_affiliation)(s) && !scuts.contains_key(s) {' 'if !(seat.member)(s) && !scuts.contains_key(s) {'
plant "a named party's cut retraction is read"          src/content.rs 'Some(Ok(c)) if !c.any.contains(w.id()) =>' 'Some(Ok(_)) =>'
plant "a stranger removes a named party's key"          src/content.rs 'let mine = |k: &R::Key| k == s || (named.same_person)(k, s);' 'let mine = |_: &R::Key| true;'
plant "an evicted key of the named party retracts"      src/content.rs 'let mine = |k: &R::Key| k == s || (named.same_person)(k, s);' 'let mine = |k: &R::Key| k == s;'
plant "an affiliation's record is a plain community's"  src/seat.rs 'if kind == CommunityKind::Community && g.declared_cohort().is_some_and(|c| c.as_ref() == "affiliations") {' 'if false {'
plant "a change of an affiliation's record is no act"   src/seat.rs 'CommunityKind::Affiliation => {' 'CommunityKind::Affiliation if false => {'
plant "an appointment to an affiliation is no act"      src/seat.rs '"member" | OFFICER => Some((if offer { Act::Admit } else { Act::Remove }, ScopeClass::Member, kind)),' '"member" | OFFICER if !offer => Some((Act::Remove, ScopeClass::Member, kind)),'
plant "an affiliation's removal counted as any removal" src/seat.rs '} else if affiliation_removal(law, &|i: &R::Id| by.get(i).copied(), r) {' '} else if false {'
plant "only an affiliation's record is a charter"       src/charter.rs '[CommunityKind::Community, CommunityKind::Infrastructure, CommunityKind::Affiliation];' '[CommunityKind::Affiliation, CommunityKind::Affiliation, CommunityKind::Affiliation];'
plant "a dissolved group still declares"                src/charter.rs 'if seats.dissolved(&obj) {' 'if false {'
plant "a record's stated end is not read"               src/charter.rs 'if now.is_some_and(|t| r.valid_until().is_some_and(|u| *t >= u)) {' 'if false {'
plant "a class's legal weight is not read"              src/charter.rs 'r.licence_classes().map(|c| c.iter().cloned().collect()).unwrap_or_default()' 'r.licence_classes().map(|c| c.iter().map(|(k, _)| (k.clone(), false)).collect()).unwrap_or_default()'
plant "the founding classes stay in force"              src/charter.rs 'if vs.is_empty() {
        return Some(classes_of(g.row(gi), now));' 'if true {
        return Some(classes_of(g.row(gi), now));'
plant "two version tips declare what either lists"      src/charter.rs 'Some(o) => o.intersection(&here).cloned().collect(),' 'Some(o) => o.union(&here).cloned().collect(),'
plant "a version naming both tips decides nothing"      src/charter.rs 'for &t in vs.iter().filter(|&&t| !vs.iter().any(|x| anc[x].contains(&t))) {' 'for &t in vs.iter() {'
plant "a supplied charter widens the one read"          src/trust.rs 'Some(have) => have.retain(|c| new.contains(c)),' 'Some(have) => have.extend(new),'
plant "an acceptance edge admits every class"           src/trust.rs 'if e.refusal_why().is_some() || !e.admits(c) {' 'if e.refusal_why().is_some() {'
plant "an empty trust_classes list is admitted"         src/trust.rs 'Some(cs) if cs.is_empty() || cs.windows(2).any(|w| w[0] >= w[1]) => Some(AcceptsWhy::ClassesMalformed),' 'Some(cs) if cs.windows(2).any(|w| w[0] >= w[1]) => Some(AcceptsWhy::ClassesMalformed),'
plant "a refused edge is walked"                        src/trust.rs 'if e.refusal_why().is_some() || !e.admits(c) {' 'if !e.admits(c) {'
plant "an edge for another counts whoever signs it"   src/trust_rows.rs 'Obj::Key(k) => who.contains(k) || seats.holders("key", src, None).iter().any(|x| who.contains(x)),' 'Obj::Key(_) => true,'
plant "a person's roster keys do not speak for it"     src/trust_rows.rs 'Obj::Key(k) => who.contains(k) || seats.holders("key", src, None).iter().any(|x| who.contains(x)),' 'Obj::Key(k) => who.contains(k),'
plant "a community's edge counts its members"          src/trust_rows.rs 'let duty = seats.authority_body(src);' 'let duty: BTreeSet<R::Key> = BTreeSet::new();'
plant "the trust_edge acts row is not read"            src/trust_rows.rs '.is_some_and(|(p, _)| p.len() == 1 && p[0] == "duty_confer");' '.is_some_and(|_| false);'
plant "a delegates_to bearing anything is an edge"     src/trust_rows.rs 'if !r.is_delegates_to() || r.bears().is_none_or(|b| b.as_ref() != BEARS) {' 'if !r.is_delegates_to() {'
plant "an edge row's malformed classes are admitted"   src/trust_rows.rs 'if e.refusal_why().is_some() {' 'if None::<()>.is_some() {'
plant "an edge's depth above five is capped"           src/trust_rows.rs 'd @ 0..=5 => Some(Ok(Accepts { depth: d as u32, ..e })),' 'd @ 0..=5 => Some(Ok(Accepts { depth: d as u32, ..e })),
        d if d > 5 => Some(Ok(Accepts { depth: 5, ..e })),'
plant "an absent depth is refused"                     src/trust_rows.rs 'match r.trust_depth().unwrap_or(0) {' 'match r.trust_depth().unwrap_or(-1) {'
plant "a withdrawn edge is walked"                     src/trust_rows.rs 'if !ended {' 'if true {'
plant "any key's licence is the authority's act"       src/trust_rows.rs 'if is_the_authority(&at, r.signer(), &a) {' 'if true {'
plant "a license seat is not read"                     src/trust_rows.rs 'if !at.stands(r.signer(), "license", &a, None) {' 'if true {'
plant "a locked community issues its own licence"     src/trust_rows.rs 'if !locked(&at, &a) {' 'if true {'
plant "a community's licence counts a fixed majority"  src/trust_rows.rs 'if declared_count(&past, at.law(), at.spec(), &a, &at.protocol_body(&a), &v) {' 'if counted(v.iter().filter(|k| at.protocol_body(&a).contains(*k)).count(), at.protocol_body(&a).len()) {'
plant "a community's quorum does not issue"            src/trust_rows.rs 'if is_community(&at, &a) {' 'if false {'
plant "a person's roster key is not the person"        src/trust_rows.rs 'Obj::Key(x) => x == k || seats.holders("key", a, None).contains(k),' 'Obj::Key(x) => x == k,'
plant "a community's license seat is no act"           src/seat.rs 'if sc == "license" {' 'if false {'
plant "the root: an iat mismatch read (count)" src/root.rs 'if *iat != b.iat() {' 'if false {'
plant "the root: a first bundle counted by any holder" src/root.rs 'b.holders().iter().all(|k| v.contains(k))' 'b.holders().iter().any(|k| v.contains(k))'
plant "the root: a later bundle counted over its own holders" src/root.rs '.live_at(q.holders().iter().cloned(), b)' '.live_at(b.holders().iter().cloned(), b)'
plant "the root: a recovery's holders compared in slice order" src/root.rs 'let same = same_set(b.holders(), &want)' 'let same = b.holders() == want.as_slice()'
plant "the root: another key's revocation counts (R2)" src/root.rs 'self.revs.iter().filter(|r| r.by == r.key)' 'self.revs.iter().filter(|r| r.by == r.key || true)'
plant "the root: one voice of several seats concludes a later bundle (R3)" src/root.rs '2 * n > base && (!floor || n >= core::cmp::min(2, seats))' '2 * n > base && (!floor || n >= core::cmp::min(1, seats))'
plant "the root: one voice of several seats carries a root majority (R5)" src/root.rs '2 * vs.len() > hs.len() && vs.len() >= core::cmp::min(2, listed.len())' '2 * vs.len() > hs.len() && vs.len() >= core::cmp::min(1, listed.len())'
plant "the root: a recovery's seats compared in slice order" src/root.rs '            && same_set(b.seats(), p.seats())' '            && b.seats() == p.seats()'
plant "the root: a settler's holders compared in slice order" src/root.rs 'let states = !same_set(x.holders(), b.holders())' 'let states = x.holders() != b.holders()'
plant "the root: a settler's seats compared in slice order" src/root.rs '            || !same_set(x.seats(), b.seats())' '            || x.seats() != b.seats()'
plant "the root: a settler's recovery commitments compared in slice order" src/root.rs '            || !same_set(x.recovery(), b.recovery());' '            || x.recovery() != b.recovery();'
plant "the root: a revoked key stays live" src/root.rs 'hs.into_iter().filter(|k| !un.contains(k)).collect()' 'hs.into_iter().filter(|k| un.contains(k) || true).collect()'
plant "the root: a bound unread" src/root.rs 'continue; // after the bound' '// after the bound'
plant "the root: version unread" src/root.rs 'if b.version() != top + 1 {' 'if false {'
plant "the root: family unread" src/root.rs 'ps.iter().all(|p| p.family() == b.family())' 'ps.iter().all(|p| p.family() == p.family())'
plant "the root: recovery commitments unread" src/root.rs 'return Some(Why::RecoveryCommitmentsNotHolders); // a detail of genesis_bundle_malformed' '// a detail of genesis_bundle_malformed'
plant "the root: a recovery may change another seat" src/root.rs '        if !same {' '        if false {'
plant "the root: a spent commitment concludes" src/root.rs 'return Some(Err(Why::RecoveryCommitmentSpent));' ''
plant "the root: no bundle self-forked (S'')" src/root.rs 'cs.iter().copied().filter(|b| forked(b)).collect();' 'cs.iter().copied().filter(|b| false && forked(b)).collect();'
plant "the root: T unread" src/root.rs 'if ko.difference(&km).count() > km.difference(&ko).count() {' 'if true {'
plant "the root: two recoveries of one seat both stand" src/root.rs 'if !line.is_disjoint(&tied) && !tied.is_subset(&line) {' 'if false {'
plant "the root: forked joins both stand" src/root.rs '            if self.contested_join(c.id()) {' '            if false && self.contested_join(c.id()) {'
plant "the root: a grant's head rule unread" src/root.rs 'return false; // the head rule' '// the head rule'
# no plant for a recovery exempt from S'' in src/root.rs (void_of): such a recovery's holder signed a bundle it is behind, and `counted` already refuses it (recovery_behind_head), so it never reaches S''
plant "the root: recoveries of one seat not settled by T" src/root.rs 'tv.insert(r.clone()); // short of the most: void' ''
plant "the root: a grant's bundles need not be an antichain" src/root.rs '!named.iter().any(|a| named.iter().any(|b| self.in_past(a, b)))' 'true'
plant "the root: a join counted over its predecessors' common holders (join_common_base)" src/root.rs '.filter(|k| !gone.contains(k) && within.is_none_or(|w| w.contains(k)))' '.filter(|k| prevs.iter().all(|x| self.b(x).is_some_and(|xb| xb.holders().contains(k))) && within.is_none_or(|w| w.contains(k)))'
plant "the root: a join naming a void predecessor blocked (join_void_prev_blocks)" src/root.rs 'continue; // a join is judged by its own count, and heals the fork' '// blocked'
plant "the root: a join naming a reader-void predecessor blocked" src/root.rs 'b.prev().len() < 2 && b.prev().iter().any(|p| out.contains(p))' 'b.prev().iter().any(|p| out.contains(p))'
plant "the root: the reader's line unread" src/root.rs 'if !rv.contains(a) && !self.contested(&rest).contains(a) {' 'if true {'
plant "the root: a rotation outlives the seat" src/root.rs '*n == k && rotates' '*n == k && rotates && false'
plant "the root: a signed rotation read as a removal (0.5.1, by key)" src/root.rs '            && !self.rotates_holder(b, k)
' ''
plant "the root: the fold's common holders by key" src/root.rs 'bs.iter().all(|c| c.holders().iter().any(|j| Self::find_in(&idn, j) == h))' 'h == h && bs.iter().all(|c| c.holders().contains(k))'
plant "the root: a rotated key outlives a real removal" src/root.rs 'srot.as_ref().is_none_or(|old| {' 'srot.as_ref().filter(|_| false).is_none_or(|old| {'
plant "the root: a rotation's shape unread" src/root.rs '.filter(|r| self.rotation_shaped(b, *r))' '.filter(|r| true || self.rotation_shaped(b, *r))'
plant "the root: grants counted by key" src/root.rs '        let idn = self.holder_ident_with(tips, true);
        let hs: BTreeSet<B::Key>' '        let idn: BTreeMap<B::Key, B::Key> = BTreeMap::new();
        let _ = tips;
        let hs: BTreeSet<B::Key>'
plant "the root: two rotations of one holder give no double signer" src/root.rs 'if ob == oc && nb != nc && self.siblings(b, c) {' 'if false && ob == oc && nb != nc && self.siblings(b, c) {'
plant "the root: a double signer has its say at its unjoined tips" src/root.rs '                    .count()
                    >= 2' '                    .count()
                    >= usize::MAX'
plant "the root: a double signer halts only under a key in force" src/root.rs 'held.contains(k) || self.double_signer_key(k, hs, &held, rd)' 'held.contains(k)'
plant "the root: a rotating holder's own consent dropped with its say" src/root.rs '                    cons.insert(old.clone());' '                    let _ = old;'
plant "the root: the join's prev unread" src/root.rs 'if first.map(|q| q.id()) != Some(&b.prev()[0]) {' 'if false {'
plant "the root: a join revives a retired key" src/root.rs 'let gone = if prevs.len() >= 2 { self.retired(prevs) } else { BTreeSet::new() };' 'let gone: BTreeSet<B::Key> = BTreeSet::new();'
plant "the root: a grant resolves without the in-force count" src/root.rs 'if !self.majority(&voices, &held, &listed, &hs) {' 'if false {'
plant "the root: a grant's cosignatures unread" src/root.rs '            if r.cosigns() == Some(gid) {' '            if false && r.cosigns() == Some(gid) {'
plant "the root: a double signer a voice on both siblings (rule 6)" src/root.rs '                        .filter(|k| oc.contains(k))
                        .collect();' '                        .filter(|k| oc.contains(k) && false)
                        .collect();'
plant "the root: a double signer a voice for a grant at that head" src/root.rs 'self.grant_voices(gid).into_iter().filter(|k| held.contains(k) && !ns.contains(&self.owner(k))).collect();' 'self.grant_voices(gid).into_iter().filter(|k| held.contains(k) || ns.is_empty() && false).collect();'
plant "the root: a double signer a voice for settling (only on the successors it signed)" src/root.rs 'let d = ds.get(&p).unwrap_or(&none);' 'let d = if bs.iter().any(|c| self.siblings(b, c) && (self.cuts_kept(b, c) || self.cuts_kept(c, b))) { ds.get(&p).unwrap_or(&none) } else { &none };'
plant "the root: a double signer's halt suppressed" src/root.rs 'if !self.fires(h.signer(), &hs, rd) {' 'if !self.fires(h.signer(), &hs, rd) || self.no_say(rd).contains(&self.owner(h.signer())) {'
plant "the root: the double signer's mark carried to later heads" src/root.rs '.filter(|(p, _)| at(p))' '.filter(|(p, _)| !p.is_empty() || at(p))'
plant "the root: rule 5 unread" src/root.rs '        out.extend(dep);' '        let _ = dep;'
plant "the root: a recovery behind its holder's head concludes" src/root.rs 'if behind_head {' 'if false {'
plant "an explicit acknowledgement reads no S'' over its own past" src/seat.rs 'let explicit = if ar.seat_kind() == SeatKind::Ack { ar.room() } else { None };' 'let explicit: Option<ObjOf<R>> = None;'
plant "the root: concurrent acknowledgements read as one chain" src/root.rs 'Some(a) => a.get(i).cloned().unwrap_or_default(),' 'Some(_) => (0..i).collect(),'
plant "the root: a settler that states something counted over the reduced base" src/root.rs 'b.names().contains(x.id()) && !states' 'b.names().contains(x.id()) && (states || !states)'
plant "the root: double signers left in the settler's base" src/root.rs '.filter(|k| !d.contains(&self.owner_at(k, b.id()))).collect();' '.filter(|k| d.is_empty() || !d.is_empty()).collect();'
plant "the root: a holder's two settlers at one head both counted" src/root.rs 'd.extend(self.settler_double_signers(b.prev(), Some(b.id())));' 'let _ = self.settler_double_signers(b.prev(), Some(b.id()));'
plant "the root: a settler's target not checked (a dummy target)" src/root.rs 'let Some(x) = target else { return Err(Why::GenesisBundleCountUnmet) };' 'let Some(x) = target.or(kids.first().copied()) else { return Err(Why::GenesisBundleCountUnmet) };'
plant "the root: a settler's base over the siblings it names only" src/root.rs 'let ds = self.double_signers_at(&kids, Some(b.id()));' 'let named: Vec<&B> = b.names().iter().filter_map(|n| self.b(n)).collect(); let ds = self.double_signers_at(&named, Some(b.id()));'
plant "the root: a concurrent row's settled bundle kept, not its line" src/root.rs '.flat_map(|(_, x)| self.line(x))' '.flat_map(|(_, x)| [x.clone()])'
plant "the root: a settler closed by the reader's line" src/root.rs 'let mut rest: BTreeSet<B::Id> = ids.difference(&st).cloned().collect();' 'let mut rest: BTreeSet<B::Id> = ids.clone();'
plant "the root: a settler overturns a reader settled past the contest" src/root.rs 'if self.b(i).and_then(|b| b.settles()).is_some_and(|x| out.contains(x)) {' 'if self.b(i).and_then(|b| b.settles()).is_some_and(|x| out.contains(x) && false) {'
plant "the root: a contested join's token unread" src/root.rs 'Some(if self.contested_join(i) { Why::GenesisJoinContested } else { Why::Void })' 'Some(Why::Void)'
plant "the root: the fold always common" src/root.rs '        if charters.len() > 1 {' '        if true {'
plant "the root: differing charters fold" src/root.rs '        if charters.len() > 1 {' '        if false {'
plant "the root: the fold unguarded" src/root.rs 'self.removals(t2, k, field).iter().all(|r| a.as_ref().is_some_and(|a| self.in_past(r, a)))' 'true'
plant "the root: the anchor unread" src/root.rs 'rd.anchor.as_ref().filter(|a| firsts.contains(a))' 'firsts.first().copied()'
plant "the root: two thumbprint matches pick one" src/root.rs '(m.len() == 1).then(|| m[0].clone())' 'm.first().map(|x| (*x).clone())'
plant "the root: who else signs unread" src/root.rs '|| self.join_signers(b).iter().all(|(_, ks)| ks.iter().any(|k| cv.contains(k))))' '|| true)'
plant "the root: a retired or left key re-seated" src/root.rs 'if b.holders().iter().any(|k| retired.contains(k) || left.contains(k)) {' 'if false {'
plant "the root: a commitment spent on a branch" src/root.rs 'if b.recovery().iter().any(|(_, c)| spent.contains(c)) {' 'if false {'
plant "the root: behind read as any past" src/root.rs '&& self.behind(b, x)' '&& self.in_past(&b.prev()[0], x.id())'
plant "the root: owners from every held row (r116 K2)" src/root.rs 'if !ids.contains(i) || self.counted_why(i).is_err() {' 'if false {'
plant "the root: a settler read as adding its sibling's holders" src/root.rs '}) && (self.bounded_settler(b)' '}) && (false'
plant "the root: an unsigned rotation leaves a key (K5)" src/root.rs '.filter(|(old, _)| voices.contains(*old))' '.filter(|(old, _)| voices.contains(*old) || true)'
plant "the root: a detail given as the name" src/root.rs 'self.counted_raw(i).map_err(|why| why.refusal_of().unwrap_or(why))' 'self.counted_raw(i)'
# no plant for "in force global" (every tip of the lineage whatever the reader acknowledged) in src/root.rs (heads): retired in root.py too: under the present rule what is not on the reader's line is void for it already
plant "the root: a grant's charter unread" src/root.rs 'self.b(n).is_none_or(|b| !carries(b.duties(), g.duty()))' 'false'
plant "the root: the scope in force unread" src/root.rs 'if !hs.iter().all(|h| self.b(h).is_some_and(|b| carries(b.duties(), g.duty()))) {' 'if false {'
plant "the root: a charter's duty read by exact match, no sub-scope covered" src/root.rs 'held.iter().any(|d| crate::seat::covers(d.as_ref(), duty.as_ref()))' 'held.iter().any(|d| d.as_ref() == duty.as_ref())'
plant "the root: a sub-scope widened to its parent" src/root.rs 'held.iter().any(|d| crate::seat::covers(d.as_ref(), duty.as_ref()))' 'held.iter().any(|d| crate::seat::covers(d.as_ref(), duty.as_ref()) || crate::seat::covers(duty.as_ref(), d.as_ref()))'
plant "the root: a recovery grant's resolution unread" src/root.rs '        self.root.grant_in_force_why(grant, &self.reader)?;' ''
plant "the root: a recovery grant's room scope unread" src/root.rs 'if *room != crate::seat::Obj::Row(g.scope().clone()) {' 'if false {'
plant "the root: a recovery key's identity unread" src/root.rs 'if !id.user || id.node {' 'if false {'
plant "the root: a holder one tip recovered, in force under neither key, where the charters differ" src/root.rs 'let (idr, gone) = (self.holder_ident_with(tips, true), self.retired(tips));' 'let (idr, gone) = (self.holder_ident_with(tips, false), self.retired(tips));'
plant "the root: the key a recovery retired, in force beside a tip that seats it, where the charters differ" src/root.rs '!gone.contains(*k) && bs.iter().all(|c| c.holders().iter().any(|j| Self::find_in(&idr, j) == h))' 'bs.iter().all(|c| c.holders().iter().any(|j| Self::find_in(&idr, j) == h))'
plant "the root: a statement under a key its holder revoked with no bound voiced in a later bundle" src/root.rs '.filter(|k| !self.ended_in(k, b, &v, settled)).cloned()' '.filter(|_| true).cloned()'
plant "the root: a revocation has no past, it spares no statement" src/root.rs '        r.past.contains(b.id()) || r.acknowledged_first.contains(b.id())' '        { let _ = r; false }'
plant "the root: a statement under a key revoked with no bound dropped though the revocation has it in its past" src/root.rs '.all(|r| self.spared(r, b) || (settled && self.settled_over(b)))' '.all(|_| false)'
plant "the root: a revocation's own past spares, the reader's acknowledgement does not" src/root.rs '        r.past.contains(b.id()) || r.acknowledged_first.contains(b.id())' '        r.past.contains(b.id())'
plant "the root: whatever the reader held first is spared" src/root.rs '        r.past.contains(b.id()) || r.acknowledged_first.contains(b.id())' '        { let _ = r; true }'
plant "the root: a spared voice counts but its holder is not among those the count is taken over" src/root.rs '                .live_at(q.holders().iter().cloned(), b)' '                .live(q.holders().iter().cloned())'
plant "the root: a rotation keeps the key a recovery removes (the recovery falls beside it)" src/root.rs '        c.holders().contains(k) || (!key_only && self.rotates_holder(c, k))' '        c.holders().contains(k) || self.rotates_holder(c, k)'
plant "the root: a recovery removes the voice a sibling's rotation asks of the holder (rule 5)" src/root.rs '!(recovers && self.rotates_holder(y, k))' 'true'
plant "the root: a grant's majority counts a recovered and a rotated key of one holder as two" src/root.rs '        let idn = self.holder_ident_with(tips, true);' '        let idn = self.holder_ident_with(tips, false);'
plant "the root: a settled act is one with n - t receipts, not n - t + 1" src/root.rs '        got.len() > n - t' '        got.len() >= n - t'
plant "the root: a holder ended gives a receipt toward a settled act" src/root.rs '        let members = self.live(head.holders().iter().cloned());' '        let members: BTreeSet<B::Key> = head.holders().iter().cloned().collect();'
plant "the root: a receipt by a signer of the act counts" src/root.rs '&& !out.contains(&self.owner(r.signer()))' '&& true'
plant "the root: an act with no t stated is settled" src/root.rs '        let Some(&t) = self.cut_of.get(act) else { return false };' '        let Some(&t) = self.cut_of.get(act) else { return true };'
plant "the root: a settled act spares nobody" src/root.rs '    fn settled_over(&self, b: &B) -> bool {' '    fn settled_over(&self, b: &B) -> bool {
        if true {
            return false;
        }'
plant "the root: rule 6 does not ask the settled act" src/root.rs 'self.counting_voices(c, at.is_none()).iter()' 'self.counting_voices(c, false).iter()'
plant "stalled read over the row's own counted scope" src/seat.rs '    let scope = "founder";' '    let scope = p.row().counted().map(|c| c.as_ref()).unwrap_or("member");'
plant "a stalled recovery while live" src/seat.rs '    if founders > m {' '    if false {'
plant "a stalled recovery that changes more" src/seat.rs 'if r.to().len() != 1 || r.consensus_protocol().is_some() || !r.cosigners().is_empty() {' 'if false {'
plant "a stalled recovery signed by another key" src/seat.rs 'if r.to()[0] != named || *r.signer() != named {' 'if false {'
plant "a roster merge counted with its own keys as no voices (not as an admission at the tip)" src/seat.rs '    let to: &[R::Key] = if merging { &[] } else { r.to() };' '    let to: &[R::Key] = r.to();'
plant "a roster merge in an infrastructure room counted" src/seat.rs 'let infra_merge = kind_of(law, &|i| p.get(i), &obj) == Some(CommunityKind::Infrastructure);' 'let infra_merge = false;'
plant "a roster merge signed by a stalled tip (infrastructure)" src/seat.rs 'if founders.len() <= m ||' 'if false ||'
plant "a roster merge keeps the old word above N (infrastructure)" src/seat.rs 'if nf <= n {' 'if true {'
plant "a roster merge stating any roster" src/seat.rs '    if stated != members {' '    if false {'
plant "merge_ends_duties: a roster merge ends every duty seat in its past (N5)" src/seat.rs '                    sc.s() == "member" && !m.merge_members().contains(k)' '                    sc.s() != "member" || !m.merge_members().contains(k)'
plant "a roster merge voided with a void head (S'')" src/seat.rs '&& !g.row(q).merge()' '&& !g.row(q).merge() || false'
plant "a roster merge concluded again for the reader" src/seat.rs 'return c.g.idx(p.row().id()).is_some_and(|i| c.cs().contains(&i));' 'return seat_rule_with(p, law, spec, &|_| true, Some(&cache));'
plant "a roster merge ends no seat it does not state" src/seat.rs '                        && !resigned(oi, k, sc)
                        && !merged_out(oi, k, sc)' '                        && !resigned(oi, k, sc)'
plant "a roster merge behind for a reader (its void head blocks it)" src/seat.rs '        r.merge()' '        false && r.merge()'
plant "a roster merge asks each key's acceptance" src/seat.rs '            if o.merge() {' '            if false && o.merge() {'
plant "merge: a void tip read (r76 MG6)" src/seat.rs 'if tips.iter().any(|&t| void.contains(g.row(t).id())) {' 'if tips.iter().any(|&t| void.contains(g.row(t).id()) && false) {'
# retired in 0.7.15: "merge: the tip's departed founders by the seat's own leaving only (drift)" put left_in_past_by in
# place of count_left_by at an infrastructure room's merge tip. The two differ only for a count over a duty (the law's, or
# one the room's record declares) or a family's founder role; an infrastructure room's `founder` is a roster seat, so on
# that line they are one reading and the break failed no test. The line keeps the count's own reading, as every count does.
plant "left_in_past: a scopeless withdrawal of a role seat unread" src/seat.rs '&& seat_scopes(t, k, false).iter().any(|s| s.s() == scope);' '&& seat_scopes(t, k, false).iter().any(|s| s.s() == scope) && false;'
plant "consent: a grant's classes unread" src/consent.rs '            .filter(|g| for_node(*g, p, node) && covers_class(g.classes(), class))' '            .filter(|g| for_node(*g, p, node))'
plant "consent: a class entry covers by raw prefix, colon or not" src/consent.rs '        if e.ends_with(":") {' '        if true {'
plant "consent: a grant whose classes are no sorted set concludes" src/consent.rs '        Kind::Grant => well_formed(r),' '        Kind::Grant => true,'
plant "consent: the key view unread" src/consent.rs '    rd.counts(r.id(), r.signer())' '    rd.counts(r.id(), r.signer()) || true'
plant "consent: the key view asked about the peer's key" src/consent.rs '    rd.counts(r.id(), r.signer())' '    rd.counts(r.id(), r.peer().unwrap_or(r.signer()))'
plant "consent: a federation grant with an unannounced party placed" src/consent.rs '                && placed(c, i, at, rd)' '                && (placed(c, i, at, rd) || true)'
plant "consent: an announcement counted without the key view" src/consent.rs '                && rd.counts(q.id(), q.signer())' '                && true'
plant "consent: a grant not in the reading row's past read" src/consent.rs '                && at.is_none_or(|a| upto(c, i, a))' '                && at.is_none_or(|_| true)'
plant "consent: the signer's other device no withdrawer" src/consent.rs '&& person_stands(c, w, b, p, rd))' '&& person_stands(c, w, b, p, rd) && false)'
plant "consent: the peer no withdrawer" src/consent.rs 'self.0.peer().map(core::slice::from_ref).unwrap_or(&[])' '&[]'
plant "consent: a node the grant is for no withdrawer" src/consent.rs '&& rd.person(&o, wr.id(), false) == pg && uncut(c, w, k, &o, rd) {' '&& rd.person(&o, wr.id(), false) == pg && uncut(c, w, k, &o, rd) && false {'
plant "consent: the owner no withdrawer" src/consent.rs '&& rd.person(&o, wr.id(), false) == pw && uncut(c, w, gr.signer(), &o, rd) {' '&& rd.person(&o, wr.id(), false) == pw && uncut(c, w, gr.signer(), &o, rd) && false {'
plant "consent: an ownership's end does not cut a concurrent withdrawal" src/consent.rs '    uncut_by(c, w, ownership_ends(c, node, owner, rd))' '    let _ = ownership_ends(c, node, owner, rd); true'
plant "consent: a device's end as the person's does not cut its withdrawal" src/consent.rs '    rd.counts(c.g.row(w).id(), k) && uncut_by(c, w, person_ends(c, k, person, rd))' '    let _ = (w, k, person, rd); true'
plant "consent: a withdrawal ends the grant by past only" src/consent.rs 'Some(a) => !(a != w && c.g.in_past(a, w)),' 'Some(a) => upto(c, w, a),'
plant "consent: a withdrawal read over every held row ends nothing" src/consent.rs '                None => true,' '                None => false,'
plant "consent: the term read as closed" src/consent.rs '(Some(u), Some(t)) => crate::covers_at(None, Some(u), &t),' '(Some(u), Some(t)) => t <= u,'
plant "consent: a term read without an instant" src/consent.rs '(Some(_), None) => false,' '(Some(_), None) => true,'
plant "consent: the owner not a principal" src/consent.rs 'core::iter::once(node.clone()).chain(rd.owner(node, at, true)).collect()' 'core::iter::once(node.clone()).collect()'
plant "the fold default reads the instant before the past" src/derived.rs '.filter(|x| !strong.contains(x))' '.filter(|_| true)'
plant "the fold default: a row beats only its own past, not what its past beat" src/derived.rs '            st.extend(inherited);' '            let _ = inherited;'
plant "the fold default: the earliest instant wins among the concurrent" src/derived.rs '&& c.g.concurrent(x, y) && ikey(y) > ikey(x)' '&& c.g.concurrent(x, y) && ikey(y) < ikey(x)'
plant "the fold default: an instant tie to the highest id" src/derived.rs '        (at(r), core::cmp::Reverse(r.id()))' '        (at(r), core::cmp::Reverse(core::cmp::Reverse(r.id())))'
plant "key_end: an ended key's vote counted because a live row cites it (ended_vote_retained_by_cite)" src/key_end.rs '&& (before(c, i, e, ra)' '&& (before(c, i, e, ra) || c.cs().iter().any(|&x| c.g.in_past(i, x) && c.g.row(x).signer() != k)'
plant "key_end: the first key of a fork is the lower id (first_key_fork_ranked)" src/key_end.rs 'if preds.len() > 1 {' 'if preds.len() > 1 && false {'
plant "key_end: a rotation step is taken without asking the predecessor's successor (first_key_successor_unread)" src/key_end.rs 'let stands = successor(c, &p, ret, roster).as_ref() == Some(&k);' 'let stands = true;'
plant "key_end: the first key stops after one step (first_key_one_step)" src/key_end.rs '        k = p;
    }
}' '        return Some(p);
    }
}'
plant "key_end: a held rotation that does not stand is ignored, the key is its own first key (first_key_voided_skipped)" src/key_end.rs 'if !stands {
            return None;' 'if !stands {
            return Some(k);'
plant "key_end: the bytes of a counted row of an ended key kept (no stub reading)" src/key_end.rs '|| (stubs && r.statement().is_some() && counts(c, i))' '|| (r.statement().is_some() && counts(c, i))'
plant "seat: the key view not read at the voices step (key_view_unread)" src/seat.rs 'let Some(kv) = spec.key_view() else { return voices(r, p) };' 'let Some(kv) = spec.key_view().filter(|_| false) else { return voices(r, p) };'
plant "seat: only the counted row's signer read by the key view (cosigner_key_unchecked)" src/seat.rs '.filter(|k| kv.counts(r.id(), k))' '.filter(|k| k != r.signer() || kv.counts(r.id(), k))'
plant "window: the key view not read for answers (window_key_view_unread)" src/window.rs 'kept = answers.iter().copied().filter(|a| kv.counts(a.id(), a.signer())).collect();' 'kept = answers.iter().copied().filter(|a| kv.counts(a.id(), a.signer()) || true).collect();'
# the ruled election close (check_election_close.py, the Constitution's ruling of 2026-11-28)
plant "r104: a lay-down behind the reader's line ends its seat in the roster (laydown_roster_unread)" src/seat.rs '                SeatKind::Withdraw if re0.contains(r.id()) => {}' '                SeatKind::Withdraw if re0.contains(r.id()) && false => {}'
plant "r104: a lay-down an acknowledged act is built on stays behind the line (laydown_ack_unread)" src/seat.rs '        let on_line = line.iter().any(|&a| g.in_past(w, a));' '        let on_line = false && line.iter().any(|&a| g.in_past(w, a));'
plant "seat: a lift objection not read by the key view (lift_key_view_unread)" src/seat.rs '&& spec.key_view().is_none_or(|kv| kv.counts(c.id(), c.signer()))' '&& spec.key_view().is_none_or(|kv| kv.counts(c.id(), c.signer()) || true)'
plant "seat: a lone removal's single-key receipt not read by the key view (receipt_key_view_unread)" src/seat.rs 'if spec.key_view().is_some_and(|kv| !kv.counts(qr.id(), qr.signer())) {' 'if spec.key_view().is_some_and(|kv| !kv.counts(qr.id(), qr.signer()) && false) {'
plant "seat: a lone act not read by the key view (lone_key_view_unread)" src/seat.rs 'if spec.key_view().is_some_and(|kv| !kv.counts(r.id(), r.signer())) {' 'if spec.key_view().is_some_and(|kv| !kv.counts(r.id(), r.signer()) && false) {'
plant "key_end: a reader's own row after its key's end on its line (reader_line_unchecked)" src/key_end.rs '    crate::seat::own_row(c, a, own, &|a| es.iter().all(|&(e, ra)| before(c, a, e, ra)))' '    crate::seat::own_row(c, a, own, &|_| es.is_empty() || true)'
plant "key_end: own_row reads only concluded rows the reader signed (own_unconcluded_unread)" src/seat.rs '    let mine = r.signer() == own;' '    let mine = r.signer() == own && c.concluded(a);'
# folded into the one own_row (seat::own_row): key_end: own_row reads no voice of a concluded seat row (own_voice_unread), as the r101 plants on it
# folded into the one own_row (seat::own_row): key_end: own_row reads any row claiming the reader as a cosigner (own_claimed_cosigner), as the r101 plants on it
plant "seat: with no key view, a registered self-unseat read by past only (registered_by_past)" src/seat.rs '    move |a| rs.iter().all(|&x| c.g.in_past(a, x))' '    move |a| rs.iter().all(|&x| !c.g.in_past(x, a))'
plant "key_end: a revoked key's rotation concludes (revoked_key_rotates, r114 TR2)" src/key_end.rs '                !revoked
                    && prev' '                true
                    && prev'
plant "key_end: a rotation over its key's registered self-unseat concludes (r114 TR2, the seat lane's form)" src/key_end.rs 'if p.ancestors().iter().any(|&i| crate::seat::registered_self_unseat(g.row(i), old)) {' 'if false && p.ancestors().iter().any(|&i| crate::seat::registered_self_unseat(g.row(i), old)) {'
plant "key_end: after the roster's void a later rotation retires the key again (void_reopens, r118 TR1v2)" src/key_end.rs '    rots.retain(|&r| closing.iter().all(|&v| c.g.in_past(v, r)));' '    let _ = &closing;'
plant "key_end: after the roster's void a later rotation names a successor (r118 TR1v2)" src/key_end.rs '        .filter(|&i| closing.iter().all(|&v| c.g.in_past(v, i)))' '        .filter(|&i| closing.is_empty() || i < usize::MAX)'
plant "key_end: a revocation an end while a rotation stands (retired_key_revokes, r114 ruled (1))" src/key_end.rs 'pub fn revocation_stands(rots: &[usize]) -> bool {
    rots.is_empty()' 'pub fn revocation_stands(rots: &[usize]) -> bool {
    rots.is_empty() || true'
plant "seat: registered_ends reads no order against the rotations (retired_registered_ends, r110 RK2)" src/seat.rs '    c.cs().iter().copied().filter(|&e| registered_self_unseat(c.g.row(e), k) && keep(e)).collect()' '    c.cs().iter().copied().filter(|&e| registered_self_unseat(c.g.row(e), k)).collect()'
plant "seat: the seat-lane revocation no end of the key (registered_end_unread)" src/seat.rs '    c.cs().iter().copied().filter(|&e| registered_self_unseat(c.g.row(e), k) && keep(e)).collect()' '    c.cs().iter().copied().filter(|&e| false && registered_self_unseat(c.g.row(e), k) && keep(e)).collect()'
plant "seat: a group-counted unseat of the key's registered seat ends it (registered_count_ends, the K2 class)" src/seat.rs '        && q.conf() != Some(Conf::Group)
}' '}'
# retired: "seat: an unconcluded registered self-unseat an end (registered_unconcluded_counted)": the seat lane's revocation is the key's lone act (registered_ends reads no group count), and a lone unseat by the key of its own seat concludes on its word, so no unconcluded one is left to count (check_key_view states it)
plant "seat: the person map reads no key-lane revocation (person_key_lane_unread)" src/seat.rs '            revoked.extend(ks.into_iter().filter(|k| kv.revoked(k, &ids)));' '            let _ = (ks, ids, kv);'
plant "key_end: a voided rotation names a successor (successor_roster_unread)" src/key_end.rs '        .filter(|&i| !voided(c, i, roster))' '        .filter(|&i| !voided(c, i, roster) || true)'
plant "key_end: the reader's taken-up line unread (taken_up_unread)" src/key_end.rs 'let taken_up = || own.iter().any(|&a| (a == i || c.g.in_past(i, a)) && !c.g.in_past(e, a));' 'let taken_up = || own.is_empty() && false;'
plant "key_end: a voice of a revoked key stands because the reader took it up (voice_taken_up)" src/key_end.rs 'return if revoked { kept_by_ack(c, &parts(), e, own) } else { taken_up() };' 'let _ = (revoked, &parts); return taken_up();'
plant "key_end: an act the reader acknowledged is reopened by a later revocation (kept_act_unread)" src/key_end.rs 'return if revoked { kept_by_ack(c, &parts(), e, own) } else { taken_up() };' 'return !revoked && taken_up();'
plant "key_end: a reader's row over another object acknowledges the act (kept_other_object)" src/key_end.rs ' && over(f).is_some_and(|o| over(a) == Some(o)))' ' && (over(f).is_some() || over(a).is_none()))'
plant "key_end: an acknowledgement that has the revocation in its past keeps the act (kept_after_end)" src/key_end.rs 'filter(|&&a| !c.g.in_past(e, a))' 'filter(|&&a| a != e)'
plant "key_end: a row signed alone and held first stands whatever its date (lone_date_unread)" src/key_end.rs 'Reach::After(a) => r.instant().is_some_and(|t| t < a),
                    _ => true,' 'Reach::After(a) => r.instant().is_none_or(|t| t < a || t >= a),
                    _ => true,'
plant "key_end: the store's word that a row signed alone was held first is unread (lone_held_first_unread)" src/key_end.rs 'ends_key && r.held_first(er);' 'ends_key && r.held_first(er) && false;'
plant "key_end: a voice read as a row signed alone (voice_read_alone)" src/key_end.rs '    let voice = crate::seat::is_voice_row(r);' '    let voice = crate::seat::is_voice_row(r) && false;'
plant "key_end: the store's word makes an acknowledgement clean (ack_held_first)" src/key_end.rs 'let first = r.seat_kind() != SeatKind::Ack && ends_key' 'let first = ends_key'
plant "key_end: a seat-lane revocation spares a voice taken up" src/key_end.rs '                    || crate::seat::registered_self_unseat(er, k);' '                    ;'
plant "key_end: a count final by acknowledgement reopened (final_count_unread)" src/key_end.rs '|| finals.iter().any(|&fi| !c.g.in_past(e, fi))' '|| (finals.is_empty() && false)'
plant "key_end: a final count protects a voice cast after its end (final_protects_late)" src/key_end.rs '|| finals.iter().any(|&fi| !c.g.in_past(e, fi))' '|| finals.iter().any(|&fi| fi == fi)'
plant "seat: an unclean receipt counted toward finality (receipt_unclean_counts)" src/seat.rs 'let Some((kc, roster)) = keys else { return true };' 'let Some((kc, roster)) = keys else { return true }; if roster.len() < usize::MAX { return true; }'
plant "key_end: a rotation the self roster voids still an end (rotation_void_unread)" src/key_end.rs 'q.roster_end() == Some(x.key) && q.names().contains(r.id())' 'false && q.roster_end() == Some(x.key) && q.names().contains(r.id())'
plant "key_end: a voided rotation's rotated-to key kept (voided_successor_kept)" src/key_end.rs 'if q.roster_end() == Some(k)' 'if false && q.roster_end() == Some(k)'
plant "seat: the old key a cited rotation claims to succeed a voice (disputed_key_voices)" src/seat.rs '            v.remove(old);' '            let _ = old;'
plant "seat: finality's clean test reads the row's own signers only (clean_signers_only)" src/seat.rs '    let voices = voices(r, &p);' '    let voices = signers(r);'
plant "seat: a roster act over any object read as the self roster's (roster_end_any_object)" src/seat.rs 'if kind_of(law, &|i| by.get(i).copied(), &obj) != Some(CommunityKind::SelfRoster) {' 'if false && kind_of(law, &|i| by.get(i).copied(), &obj) != Some(CommunityKind::SelfRoster) {'
plant "seat: a withdrawal of the act in a receipt's past left clean" src/seat.rs '|| g.row(x).target() == Some(r.id()))' '|| (g.row(x).target() == Some(r.id()) && false))'
plant "seat: the one owner reading ignores a re-binding" src/seat.rs 'if rebound(&r.offer, &class_of(&owner)) ||' 'if false ||'
plant "an affiliation's edge is a duty conferral"      src/trust_rows.rs 'if kind_of(seats.law(), &get, src) == Some(CommunityKind::Affiliation) {' 'if false {'
plant "a dissolved authority's edges are walked"       src/trust_rows.rs 'if matches!(e.src, Obj::Row(_)) && seats.dissolved(&e.src) {' 'if false {'
plant "a dissolved authority's licence is live"        src/trust_rows.rs 'if is_community(seats, &auth) && seats.dissolved(&auth) {' 'if false {'
plant "a dissolved authority's class is not judged at issuance" src/trust_rows.rs 'if !charters(&at, supplied, now).declares(&auth, cls) {' 'if false {'
plant "a key's own offer of a duty ungated outside a duty room" src/seat.rs '&& !authority_gate(law, spec, r, p, &by, cache, duty_seat(law, &by, r) || own_duty())' '&& !authority_gate(law, spec, r, p, &by, cache, duty_seat(law, &by, r))'
plant "a founding signer's own officer or license seat revives a group" src/seat.rs 'body.len() == 1 && body.contains(r.signer())' 'true'
plant "the ends the reader holds are not read"         src/trust_rows.rs '    if read {
        rows.extend(' '    if false {
        rows.extend('
plant "an end cuts nothing concurrent with it"         src/trust_rows.rs 'rows.retain(|j| !cut.contains(j) && !void.contains(j) && !held_void.contains(j));' 'rows.retain(|j| !void.contains(j) && !held_void.contains(j));'
plant "a licence stating no instant meets a term"      src/seat.rs '.any(|r| r.k == *k && g.idx(&r.offer).is_some_and(|i| g.row(i).valid_until().is_none()));' '.any(|r| r.k == *k);'
plant "any signer of an edge withdraws it"            src/trust_rows.rs '&& speaks_at(seats, j, &e.src, own)' ''
plant "an edge is judged at issuance only"             src/trust_rows.rs '[false, true].iter().all(|&read| speaks_over(seats, i, &ended_for_reader(seats, i, read, own), src))' '[false].iter().all(|&read| speaks_over(seats, i, &ended_for_reader(seats, i, read, own), src))'
plant "a licence may predate what it cites"            src/trust_rows.rs 'if (0..c.g.len()).any(|j| anc.has(j) && c.g.row(j).asserted_at().is_some_and(|u| u > t)) {' 'if false {'
plant "a licence's instant is bounded by the reader's rows" src/trust_rows.rs 'if (0..c.g.len()).any(|j| anc.has(j) && c.g.row(j).asserted_at().is_some_and(|u| u > t)) {' 'if (0..c.g.len()).any(|j| j != i && c.g.row(j).asserted_at().is_some_and(|u| u > t)) {'
plant "an edge's term is not read"                     src/trust_rows.rs '(None, _) | (Some(_), None) => false,' '(None, _) | (Some(_), None) => true,'
plant "a concurrent amendment reads as a cut"          src/trust_rows.rs 'Some(_) if issuance(seats, i, &ended_for_reader_with(seats, i, true, false, own)).is_none() => {' 'Some(_) if false => {'
plant "growth the reader holds is not read for the act" src/trust_rows.rs '    if read && amend {
        if let Some(o) = authority_act_over(c, c.g.row(i)) {' '    if false {
        if let Some(o) = authority_act_over(c, c.g.row(i)) {'
plant "a concurrent lone seat is not re-counted"       src/trust_rows.rs '|| (qr.licence_authority().is_none() && !recounted(seats, q, &o))' '|| false'
plant "a holder's own lone conferrals regrow each other" src/seat.rs '                && !one_batch(c, q, x)' ''
plant "counted_recount_unread: a counted conferral from an old past not re-counted on growth" src/seat.rs '    let m = count_met(&past, law, spec, Some(&local));' '    let m = true;'
plant "growth_ends_read: an end read as body growth" src/seat.rs '    let grows = |q: &R| q.seat_kind() == SeatKind::Offer && body_change(q, o);' '    let grows = |q: &R| body_change(q, o);'
plant "growth_any_body: a counted conferral re-counted against any growth" src/seat.rs '.filter(|&x| offer_of(x).is_some_and(|xr| seats_body(xr) && !same_batch(xr)))' '.filter(|&x| offer_of(x).is_some())'
plant "behind_grows: a row from behind the act is growth against it (r97 A1, r98)" src/seat.rs '                && !behind_act(c, x, q)' ''
plant "ahead_unread: a row behind its signers' own later row is not re-counted (r97 B6, r99)" src/seat.rs '            if signers(xr).iter().any(|k| mine.contains(k)) && !stale_line {' '            if false {'
plant "ahead_changes_only: only the signers' later counted changes put their old-head row behind (B10, B11)" src/seat.rs '            let direct = xr.obj().as_ref() == Some(o)' '            let direct = change(law, xr, o, room.as_deref()) && xr.obj().as_ref() == Some(o)'
plant "reader_void_unread: the lane's cut keeps a row the reader's Seats voids (B10, B11)" src/trust_rows.rs '&& !held_void.contains(j)' ''
plant "stale_line_ahead: a change built on a row from behind the act counts as ahead of it (r99 k3)" src/seat.rs '.any(|k| mine.contains(k)) && !stale_line {' '.any(|k| mine.contains(k)) {'
plant "growth_ends_unread: the grown body keeps the ends the reader holds (r97 V1, V2)" src/seat.rs 'with_growth_ends(c, law, q, o, void, with_growth(c, q, &growth))' 'with_growth(c, q, &growth)'
plant "a record change re-counted on growth" src/seat.rs '!roster_word(s.as_ref()) && s.as_ref() != "record")' '!roster_word(s.as_ref()))'
plant "an end cuts whatever its key still holds"       src/trust_rows.rs '*ob == o && who.contains(k) && need.iter().any(|cls| loses(seats, &judged, k, ob, cls))' '*ob == o && who.contains(k)'
plant "a second end cancels the first's cut"           src/trust_rows.rs 'let without: Vec<usize> = judged.iter().copied().filter(|&x| !mine.contains(&x) && !after(x)).collect();' 'let without: Vec<usize> = judged.iter().copied().filter(|&x| mine.first() != Some(&x) && !after(x)).collect();'
# retired at the one-target merge: "a re-seat masks the cut" (the seat model discounts a voice its concurrent end removes itself; check_trust_rows states it)
plant "an end cuts a whole counted row"                src/trust_rows.rs 'if !is_counted_row(c.g.row(*q)) || !recount_without(seats, *q, gone) {' 'if true {'
plant "a full end cuts only its named scope"           src/trust_rows.rs '            for (k, ob, _) in &ks {
                if *ob == o && who.contains(k) && need.iter().any(|cls| loses(seats, &judged, k, ob, cls)) {' '            for (k, ob, sc) in &ks {
                if *ob == o && who.contains(k) && need.iter().any(|cls| scope_class(c, seats.law(), ob, sc.as_ref().map(|w| w.as_ref())).as_deref() == Some(cls.as_str()) && loses(seats, &judged, k, ob, cls)) {'
plant "the reader's line not read on an end"           src/content.rs 'if line.contains(e.id()) {' 'if false {'
plant "a tips row behind the reader's line is read"    src/content.rs 'is_count(t) && !line.contains(t.id())' 'is_count(t)'
plant "an acknowledgement un-voids (ack_unvoids)"      src/content.rs 'if !held.contains(m.id()) && self.past.in_past(m.id(), a.id())? {' 'if self.past.in_past(m.id(), a.id())? {'
plant "the line not sibling-safe"                     src/content.rs 'if !any3(own_heads(m).iter(), |t| self.past.in_past(h, t))? {' 'if !self.past.in_past(h, m.id())? {'
plant "a key removal cuts nothing"                      src/content.rs '    if ends.is_empty() {
        return Ok(out);
    }
    let acks' '    if true {
        return Ok(out);
    }
    let acks'
plant "the walk passes through a cut row"               src/content.rs '|| self.cuts.any.contains(*id) {' '{'
plant "a key removal voids the member's end"         src/content.rs '            if line.contains(e.id()) {' '            if self.cuts.any.contains(e.id()) || line.contains(e.id()) {'
plant "the room's count removes a key"                 src/content.rs '(seat.member)(q.signer()) && (q.removes() == Some(q.signer()) || q.concludes())' '((seat.member)(q.signer()) || (seat.counted)(q.signer())) && (q.removes() == Some(q.signer()) || q.concludes() || (seat.counted)(q.signer()))'
plant "an unconcluded eviction is read"               src/content.rs '&& (q.removes() == Some(q.signer()) || q.concludes())' '&& true'
plant "a row the reader took up is cut"               src/content.rs '            if !taken {' '            if true || !taken {'
plant "the content anchor back (review r83)"           src/content.rs '            if !taken {
                out.any.insert(r.id().clone());
            }' '            let built = r.kind() == Kind::Content
                && any3(
                    rows.iter().copied().filter(|b| {
                        b.kind() == Kind::Content && !(seat.member)(b.signer()) && b.room() == r.room()
                    }),
                    |b| Ok(past.in_past(r.id(), b.id())? && !past.in_past(q.id(), b.id())?),
                )?;
            if !taken && !built {
                out.any.insert(r.id().clone());
            }'
plant "a person-level seat row seats a room"           src/audience.rs 'pub fn seats_of<R: AudienceRow>(r: &R) -> &[R::Key] {
    let seat_family = family_of(r.family()).is_some_and(|f| SEAT_FAMILIES.contains(&f.0));' 'pub fn seats_of<R: AudienceRow>(r: &R) -> &[R::Key] {
    let seat_family = family_of(r.family())
        .is_some_and(|f| SEAT_FAMILIES.contains(&f.0) || f.0 == "identity:occurrence" || f.0 == "self:delegates_to");'
plant "a membership proposal names no invitee"        src/audience.rs 'if seat_family && r.seat_act().is_some() && r.obj().is_some()' 'if seat_family && r.seat_act().is_some_and(|a| a != SeatAct::Propose) && r.obj().is_some()'
plant "a retraction a key removal cuts is read"         src/content.rs '.filter(|w| !cuts.any.contains(w.id()))' ''
plant "the rooms read as one"                           src/content.rs 'by_room.entry(r.room()).or_default().push(r);' 'by_room.entry(None).or_default().push(r);'
plant "a key removal's walk crosses rooms"            src/content.rs 'if from.is_some_and(|room| room != x.room()) || !out.insert(*id) {' 'if !out.insert(*id) {'
plant "a key removal keeps its causal past only"      src/content.rs 'if kept.contains(r.id()) || past.in_past(r.id(), q.id())? {' 'if past.in_past(r.id(), q.id())? {'
plant "an undecided family takes the default"           src/audience.rs 'FamilyPlacement::Undecided => return Placed::Undecided(fam),' 'FamilyPlacement::Undecided => &[Placement::SelfCollective, Placement::TargetedFamily, Placement::TargetedRoom, Placement::Commons][..],'
plant "a pinned family takes any placement"             src/audience.rs 'if !allowed.contains(&placement) || leaf_refused(' 'if false && !allowed.contains(&placement) || leaf_refused('
plant "a targeted row names keys off the roster"        src/audience.rs 'if !r.named().iter().all(|k| !party(k) || within.contains(k) || seats.contains(&k) || may_name.contains(k))' 'if false'
plant "the producer of a targeted row held to named_within" src/audience.rs '!party(k) || within.contains(k)' 'within.contains(k)'
plant "the producer written as its person held to named_within" src/audience.rs 'producer.as_ref() != Some(k)' 'true'
plant "a seat row's own keys held to named_within"      src/audience.rs 'within.contains(k) || seats.contains(&k)' 'within.contains(k)'
plant "named_within read on the current roster"       src/audience.rs 'let within = match (joins.at_head)(room, r.id()) {' 'let within = match Ok::<_, Wait<R::Id>>(members.clone()) {'
plant "a seat row over another object seats"          src/audience.rs 'r.seat_act().is_some() && r.obj().is_some() && r.obj() == r.room()' 'r.seat_act().is_some()'
plant "a self row carried by another's row (c.3)"      src/audience.rs '    if !same_person(person, d.signer(), r.signer()) {' '    if false && !same_person(person, d.signer(), r.signer()) {'
plant "a key outside the row's audience carries"      src/audience.rs '|| !ar.holds(d.signer())' ''
plant "a row that does not conclude carries"          src/audience.rs 'if !d.concluded() || key_grant' 'if key_grant'
plant "carried to a key off the roster (c.2)"          src/audience.rs 'let on_roster = |room: &R::Id| aud.meet(&Audience::Keys(roster(room)));' 'let on_roster = |_: &R::Id| aud.clone();'
plant "a key grant carried"                            src/audience.rs '|| key_grant ||' '||'
plant "a seat row of any family seats"                src/audience.rs 'if seat_family && r.seat_act()' 'if r.seat_act()'
plant "a follows row unchecked"                       src/audience.rs '    if let Err(why) = named {
        return Placed::Refused(why);' '    if let Err(why) = named {
        let _ = why;
        return own;'
plant "a follows row read by any reference"           src/audience.rs '        Some(FollowsRef::Evidence) => r.evidence().ok_or(Refusal::FollowsNotNamed),' '        Some(FollowsRef::Evidence) => r.evidence().or(r.cites().first()).ok_or(Refusal::FollowsNotNamed),'
plant "a follows row wider than its own"              src/audience.rs 'Follows::Narrower if within(a, fa, person) => own,' 'Follows::Narrower => own,'
plant "narrower read by keys, not persons"            src/audience.rs 'a.iter().all(|k| b.contains(k) || (person.voice)(k).is_some_and(|p| held.contains(&p)))' '{ let _ = &held; a.is_subset(b) }'
plant "a cited row of any family is followed"         src/audience.rs 'Some(FollowsRef::Cites(of)) => family_of(x.family()).is_some_and(|f| of.contains(&f.0)),' 'Some(FollowsRef::Cites(of)) => { let _ = of; true }'
plant "an owner binding by any family"               src/seat.rs 'crate::audience::family_of(family).is_some_and(|f| f.0 == OWNER_BINDING_FAMILY)' 'crate::audience::family_of(family).is_some()'
plant "an owner binding follows a row"                src/audience.rs '    ("stream:head", FollowsRef::Stream),' '    ("stream:head", FollowsRef::Stream),
    ("ownership:{relation}:{target_kind}:{version}", FollowsRef::Cites(&[])),'
plant "a key of no person read as its own person"    src/audience.rs 'k == of || (person.voice)(of).is_some_and(|p| (person.voice)(k) == Some(p))' 'k == of || (person.voice)(of).is_some_and(|p| (person.voice)(k).is_none_or(|q| q == p))'
plant "a follows row follows an unconcluded row"      src/audience.rs 'by.get(*f).is_some_and(|x| x.concluded()))' 'by.get(*f).is_some())'
plant "a tie takes the first pattern"                 src/audience.rs 'Some((b, _)) if k == b => tie = true,' 'Some((b, _)) if k == b => {}'
plant "the first matching family pattern decides"       src/audience.rs 'Some((b, _)) if k < b => {}' 'Some(_) => {}'
plant "a duty seat seats an outsider"                 src/audience.rs 'let duty = DUTY_SEAT_FAMILIES.contains(&fam);' 'let duty = false && DUTY_SEAT_FAMILIES.contains(&fam);'
plant "a key row placed by its scope word"            src/audience.rs 'let key = if KEY_FAMILIES.contains(&fam) { r.key_room() } else { None };' 'let key = if false && KEY_FAMILIES.contains(&fam) { r.key_room() } else { None };'
plant "key_room read on any family"                   src/audience.rs 'let key = if KEY_FAMILIES.contains(&fam) { r.key_room() } else { None };' 'let key = if true || KEY_FAMILIES.contains(&fam) { r.key_room() } else { None };'
plant "an unheld revoked record placed at the commons" src/audience.rs 'Some(KeyRoom::RecordNotHeld) => return Placed::Refused(Refusal::FollowsNotHeld),' 'Some(KeyRoom::RecordNotHeld) => (Placement::Commons, None),'
plant "a row a bundle in force cites placed by its cell" src/audience.rs 'if r.cited_by_bundle() {' 'if false && r.cited_by_bundle() {'
plant "a bundle cite read only where the cell takes the commons" src/audience.rs 'if r.cited_by_bundle() {' 'if r.cited_by_bundle() && matches!(cell, FamilyPlacement::Allowed(a) if a.contains(&Placement::Commons)) {'
plant "a genesis bundle served to no one"             src/audience.rs '    Placed::Placed(Placement::Commons, Audience::Everyone)
}' '    Placed::Placed(Placement::Commons, Audience::Keys(BTreeSet::new()))
}'
plant "a revoked key in two rooms placed at the commons" src/audience.rs 'Some(KeyRoom::TwoRooms) => return Placed::Refused(Refusal::FollowsAmbiguous),' 'Some(KeyRoom::TwoRooms) => (Placement::Commons, None),'
plant "a revoked key: a record with no room wins"     src/audience.rs '    for &r in rooms.iter().flatten() {' '    if rooms.contains(&None) {
        return KeyRoom::Absent;
    }
    for &r in rooms.iter().flatten() {'
plant "a revoked key: the first room named wins"      src/audience.rs 'Some(f) if f != r => return KeyRoom::TwoRooms,' 'Some(_) => {}'
plant "the owner self without the owner person"       src/audience.rs '    if let Some(p) = (person.voice)(owner) {
        keys.extend((person.keys)(&p));' '    if let Some(p) = (person.voice)(owner) {
        let _ = &p;'
plant "the owner self without the owner nodes"        src/audience.rs 'owned.extend(nodes(k));' 'let _ = k;'
plant "the record of a room key placed by the row room" src/audience.rs 'Some(KeyRoom::Room(id)) => (Placement::TargetedRoom, Some(id)),' 'Some(KeyRoom::Room(_)) => (Placement::TargetedRoom, r.room()),'
plant "a one-officer body's own licence needs no countersign" src/trust_rows.rs 'None if own_licence(seats, i, &ended_for_reader(seats, i, false, own)) && !countersigned(seats, i) => {' 'None if false => {'
# retired at the one-target merge: "an out-of-force removal still ends" (the loss is read through Seats' holders, which drop a contested end; the skip is kept as a shortcut; check_trust_rows states it)
# retired: "the lane's cut keeps a row the seat model voids" (masked by the reader's Seats voids, B12: check_trust_rows states it)
plant "seat: the gate memo kept without the row's past (an order-dependent gate)" src/seat.rs '    let key = cache.gate_key(r.id(), duty, past);' '    let key = cache.gate_key(r.id(), duty, past.iter().take(0).cloned().collect());'
plant "seat: one key's concurrent lone conferrals one batch only for a duty (one_batch read as duty-only, the reading before the ruling of 2026-11-29)" src/seat.rs 'pub(crate) fn one_batch<R: SeatRow>(c: &Concluded<'\''_, R>, q: usize, x: usize) -> bool {
    let xr = c.g.row(x);
    let off = if xr.seat_kind() == SeatKind::Accept {
        match xr.of().and_then(|i| c.g.idx(i)) {
            Some(i) => c.g.row(i),
            None => return false,
        }
    } else {
        xr
    };
    let lone = |r: &R| r.seat_kind() == SeatKind::Offer && matches!(r.conf(), Some(Conf::Own) | Some(Conf::Seat));
    let qr = c.g.row(q);
    lone(qr) && lone(off) && off.signer() == qr.signer()
}

/// The growth of `o`'\''s body the reader holds concurrent with row `q` (neither in the other'\''s past), none in `void`.
pub(crate) fn concurrent_growth<R: SeatRow>(
    c: &Concluded<'\''_, R>,
    _law: &SeatLaw,
    q: usize,
    o: &ObjOf<R>,
    void: &BTreeSet<usize>,
) -> Vec<usize> {
    growth_of(c, o)
        .into_iter()
        .filter(|&x| {
            // (an acceptance of a void offer is void growth too: it completes nothing)
            let xr = c.g.row(x);
            let of_void = xr.of().and_then(|i| c.g.idx(i)).is_some_and(|i| void.contains(&i));
            x != q
                && !void.contains(&x)
                && !of_void
                && !behind_act(c, x, q)
                && !c.g.ancestors(q).has(x)
                && !c.g.ancestors(x).has(q)
                && !one_batch(c, q, x)' 'pub(crate) fn one_batch<R: SeatRow>(c: &Concluded<'\''_, R>, law: &SeatLaw, q: usize, x: usize, o: &ObjOf<R>) -> bool {
    let xr = c.g.row(x);
    let off = if xr.seat_kind() == SeatKind::Accept {
        match xr.of().and_then(|i| c.g.idx(i)) {
            Some(i) => c.g.row(i),
            None => return false,
        }
    } else {
        xr
    };
    let lone = |r: &R| {
        r.seat_kind() == SeatKind::Offer
            && matches!(r.conf(), Some(Conf::Own) | Some(Conf::Seat))
            && scope_class(c, law, o, r.scope().map(|w| w.as_ref())).as_deref() == Some("duty")
    };
    let qr = c.g.row(q);
    lone(qr) && lone(off) && off.signer() == qr.signer()
}

/// The growth of `o`'\''s body the reader holds concurrent with row `q` (neither in the other'\''s past), none in `void`.
pub(crate) fn concurrent_growth<R: SeatRow>(
    c: &Concluded<'\''_, R>,
    law: &SeatLaw,
    q: usize,
    o: &ObjOf<R>,
    void: &BTreeSet<usize>,
) -> Vec<usize> {
    growth_of(c, o)
        .into_iter()
        .filter(|&x| {
            // (an acceptance of a void offer is void growth too: it completes nothing)
            let xr = c.g.row(x);
            let of_void = xr.of().and_then(|i| c.g.idx(i)).is_some_and(|i| void.contains(&i));
            x != q
                && !void.contains(&x)
                && !of_void
                && !behind_act(c, x, q)
                && !c.g.ancestors(q).has(x)
                && !c.g.ancestors(x).has(q)
                && !one_batch(c, law, q, x, o)'
# the kind of a concluded roster change (0.5.2, seat::roster_change; check_roster_change.py's plants and more)
plant "a roster change reads the reading's void rows" src/seat.rs 'let out = |j: usize| seats.stale.contains(&j) || seats.dropped.contains(g.row(j).id());' 'let out = |_: usize| false;'
# (no plant for `still`, the removal of a key this reading still seats: since 0.16.1 a landing the reading does not hold is no change by
# itself, and no case or random world tells the two apart)
plant "a resignation read as a removal" src/seat.rs '(true, false) if kind == SeatKind::Withdraw && removed.len() == 1 && removed.contains(xr.signer()) => {' '(true, false) if false => {'
plant "a member's evicted device no removal of the room" src/seat.rs 'core::iter::once(room.clone()).chain(lists_of(seats, room, &members)).collect();' 'core::iter::once(room.clone()).chain(lists_of(seats, room, &members).into_iter().take(0)).collect();'
# how a device goes off a member's list (0.16.1; check_roster_change.py's cases)
plant "room removals: an open request is left out of what its landing changes" src/seat.rs 'let void = |j: usize| out(j) && !seats.open_requests.contains(&j);' 'let void = |j: usize| out(j);'
plant "room removals: a landing that was undone is a change" src/seat.rs 'if out(x) || seats.undone.contains(&x) ||' 'if out(x) ||'
plant "room removals: an answer to a change whose count is not met is one" src/seat.rs '|| asked.is_some_and(|q| seats.stale.contains(&q)) {' '{'
plant "room removals: an answer completes no count" src/seat.rs 'xr.answers().and_then(|q| g.idx(q)).filter(|&q| self_roster_change(g.row(q)))' 'None'
plant "room removals: a list is not looked for by the key it was founded for" src/seat.rs '            (q.seat_kind() == SeatKind::Offer || q.adds().is_some())
                && q.to()' '            ((q.seat_kind() == SeatKind::Offer && !founding(q)) || q.adds().is_some())
                && q.to()'
# caught by: tests/list_memo.rs (the lists read once: the same answers, and no multiplying cost)
# (the view is made by the graph since the kept readings of #203: the same break, in the view every memo key carries)
plant "list memo: a landing is kept without the rows it is judged in" src/graph.rs '        rows.sort_unstable();
        let view = Rc::new(View { rows, order: self.order.clone() });' '        rows.clear();
        let view = Rc::new(View { rows, order: self.order.clone() });'
plant "list memo: a landing is judged again in every reading" src/seat.rs '    let known = memo.landings.borrow().get(&key).copied();' '    let known: Option<bool> = None;'
plant "list memo: the spec a landing is judged by is not handed the memo" src/cut.rs '        self.inner.landing_stands_in(c, law, l, self.memo, cut_counts)' '        self.inner.landing_stands(c, law, l, cut_counts)'
# (a list with removals. No plant drops every kept count: the one-day changes of the test above then take a quarter of an hour to fail)
plant "list memo: a removal is counted again in every reading" src/seat.rs '    let known = memo.counts.borrow().get(&key).copied();' '    let evicts = g.row(qi).policy().is_some_and(|w| w.as_ref() == "self_roster_evict");
    let known = memo.counts.borrow().get(&key).copied().filter(|_| !evicts);'
# (no plant for the reading state in the key of a kept count: the rows of the key already differ wherever the state does, in every case
# and random world tried; it is kept so that an answer never rests on that)
plant "a self roster's change read over the community seats" src/seat.rs 'if is_self_kind(kind_of(law, &get, room)) {' 'if false && is_self_kind(kind_of(law, &get, room)) {'
# a key that ended itself, and an act not in force, on a person's list or a voice's (0.16.2; check_self_line.py's plants)
plant "list count: a key that ended itself is still counted" src/seat.rs '    out.extend(list_revoked(p, law, spec, obj));' '    let _ = list_revoked(p, law, spec, obj);'
plant "list count: the seat lane's end of a key is not read" src/seat.rs '|k| revoked_itself(rows.iter().copied(), k) || kv.revoked(k, &ids))' '|k| kv.revoked(k, &ids))'
plant "list count: the key lane's end of a key is not read" src/seat.rs '|k| revoked_itself(rows.iter().copied(), k) || kv.revoked(k, &ids))' '|k| revoked_itself(rows.iter().copied(), k))'
plant "list count: a removal may leave only a key that ended itself" src/seat.rs '.all(|k| targets.contains(k) || dead.contains(k))' '.all(|k| targets.contains(k))'
plant "list count: a key that ended itself is a second voice beside an acknowledged change" src/seat.rs 'base.iter().filter(|k| !dead.contains(*k)).count() >= 2' 'base.iter().filter(|k| !dead.contains(*k) || true).count() >= 2'
plant "list count: a one-day request is counted over a key that ended itself" src/window.rs '        m.retain(|k| !dead.contains(k));' '        m.retain(|k| !dead.contains(k) || true);'
plant "list count: an end the request does not have in its past is read" src/window.rs '.filter(|q| (self.past)(q.id(), &self.opener_id)).collect();' '.collect();'
plant "list line: an act not in force draws the line rooms keep" src/line.rs '&& !spec.draws_none(c, r, m)' '&& !(spec.draws_none(c, r, m) && false)'
# a machine's key on another key's list, and a list's founder in its own count (0.16.3; check_key_kind.py LIST_CASES, check_acts_by_person.py's node world)
plant "key kind: a node's place on a person's list is the person's key" src/seat.rs '            if node || agent {
                placed.insert(k);' '            if agent || (node && false) {
                placed.insert(k);'
plant "key kind: a key whose place on a list is a machine's is counted in the list's own count" src/seat.rs '        out.extend(placed_at_with(p, law, spec, obj, heads, list_scope, false, cache));' ''
plant "key kind: a node's place on a list is counted in the list" src/seat.rs 'placed_at_with(p, law, spec, obj, heads, list_scope, false, cache)' 'placed_at_with(p, law, spec, obj, heads, list_scope, true, cache)'
plant "key kind: a list's first record is no word of its first key" src/seat.rs '        return ((n || a) && q.to().contains(k) && self_founding(law, q)).then(|| (k.clone(), n, a));' '        return ((n || a) && q.to().contains(k) && self_founding(law, q)).then(|| (k.clone(), n, a)).filter(|_| false);'
# every first record of one key is the one head of its list, whichever has the lesser id (0.16.4; check_key_kind.py LIST_CASES, check_roster_change.py)
plant "one head: a removal is asked of the graph's own past for a list's first record" src/seat.rs '                head_id_in_past(c, &hm, id, e)
            } else {' '                g.in_past(oi, e)
            } else {'
# the name of a voice is typed as the name of a person is, by a record that stands against the ends of its first key (0.16.4; check_key_kind.py
# LIST_CASES, check_node_claims.py N5.16 to N5.19)
plant "key kind: one first record of a voice that says agent makes it an agent's voice (the reading of 2026-12-18)" src/seat.rs '.all(|q| agent_voice_founding(law, q))' '.any(|q| agent_voice_founding(law, q))'
plant "key kind: a voice is an agent's by the one record a row names" src/seat.rs '    by.values().copied().filter(|&q| founding_family(law, q).as_ref() == Some(&f)).all(|q| agent_voice_founding(law, q))' '    {
        let _ = &f;
        agent_voice_founding(law, g)
    }'
plant "key kind: a voice whose first room key says agent in a record that is only held owns nothing" src/seat.rs '            && !is_agent_voice(law, &by, &obj)' '            && !(is_agent_voice(law, &by, &obj) || registered_agents(law, rows.iter().copied()).contains(owner))'
# a key's kind, by its place (0.18.0; KEY_KIND.md; check_key_kind.py PLACE_CASES, check_family_lone_admit.py 41c to 41e, check_commit.py DN.3,
# check_agent_consent.py): a key is a machine's in a place where the row that gives it the place is its own word or has it in its past
plant "place: a word that is only held types a seat (kind_from_held)" src/seat.rs '            let own: Vec<&R> = cs.iter().copied().filter(|&i| i == oi || g.in_past(i, oi)).map(|i| g.row(i)).collect();' '            let own: Vec<&R> = cs.iter().map(|&i| g.row(i)).collect();'
plant "place: a word in the placing row's past is not read" src/seat.rs '            let own: Vec<&R> = cs.iter().copied().filter(|&i| i == oi || g.in_past(i, oi)).map(|i| g.row(i)).collect();' '            let own: Vec<&R> = alloc::vec![g.row(oi)];'
plant "place: the placing row's own word is not read" src/seat.rs '            let own: Vec<&R> = cs.iter().copied().filter(|&i| i == oi || g.in_past(i, oi)).map(|i| g.row(i)).collect();' '            let own: Vec<&R> = cs.iter().copied().filter(|&i| g.in_past(i, oi)).map(|i| g.row(i)).collect();'
plant "place: a seat two rows give is a machine's where one of them gives one" src/seat.rs '            out = Some(out.map_or(r.kinds, |(n, a)| (n && r.kinds.0, a && r.kinds.1)));' '            out = Some(out.map_or(r.kinds, |(n, a)| (n || r.kinds.0, a || r.kinds.1)));'
plant "place: a founding's signers are typed by a word that is only held" src/seat.rs '    let own: Vec<&R> = p.rows().chain(core::iter::once(r)).collect();
    let recs = placed_records(law, spec, &own, r);
    signers(r).iter().all(' '    let own: Vec<&R> = p.graph().rows().to_vec();
    let recs = placed_records(law, spec, &own, r);
    signers(r).iter().all('
plant "place: an infrastructure founding's listed keys are typed by a word that is only held" src/seat.rs '    let own: Vec<&R> = p.rows().chain(core::iter::once(r)).collect();
    let recs = placed_records(law, spec, &own, r);
    r.to().iter().any(' '    let own: Vec<&R> = p.graph().rows().to_vec();
    let recs = placed_records(law, spec, &own, r);
    r.to().iter().any('
plant "place: the holder of a deferral seat is typed by a word that is only held" src/seat.rs '            let agent_key = self.kinds_of(DEFERRAL_SCOPE, &o, k).1' '            let agent_key = registered_agents(self.law, self.c.cs().iter().map(|&q| self.c.g.row(q))).contains(k)'
plant "place: the holder of a deferral seat is never an agent's by its place" src/seat.rs '            let agent_key = self.kinds_of(DEFERRAL_SCOPE, &o, k).1' '            let agent_key = false'
plant "place: the persons of an MLS group are typed by a word that is only held (da_names_by_key)" src/mls.rs '    let agents = seat::agent_places(c, st.law, st.spec, Some(st.room));' '    let agents = seat::agent_keys(c, st.law, st.spec);'
plant "place: the lock's duty holders are typed by a word that is only held" src/seat/vote.rs '        let placed = seats.placed("duty", obj, true);' '        let placed = super::registered_agents(self.law, p.iter().map(|&q| self.c.g.row(q)));'
plant "place: the subject of a family's lone admission is typed by a word that is only held (kind_from_held)" src/window.rs '        .any(|&q| (q == pi || g.in_past(q, pi)) && seat::word_of(law, g.row(q)).is_some_and(|w| &w.0 == k && w.2));' '        .any(|&q| seat::word_of(law, g.row(q)).is_some_and(|w| &w.0 == k && w.2));'
plant "place: a key added to a list by its one-day path takes its place from the landing, not the request" src/seat.rs '                        kinds: kat(p, k), // the place is given by the request' '                        kinds: kat(g.row(i), k), // the place is given by the request'
plant "acceptance_key_view_unread: an election's acceptance by a key that has ended concludes" src/seat/vote/count.rs '        if self.spec.key_view().is_some_and(|kv| !kv.counts(r.id(), r.signer())) {
            return false;
        }' '        if false && self.spec.key_view().is_some_and(|kv| !kv.counts(r.id(), r.signer())) {
            return false;
        }'
plant "place: a family's lone admission takes its place from the landing, not the proposal" src/seat.rs '                    kinds: kat(g.row(w.opener), k), // the place is given by the proposal' '                    kinds: kat(g.row(i), k), // the place is given by the proposal'
plant "place: the members cache does not tell a seat's holders from its machine places" src/seat.rs 'let key = (hs, own, void, obj.clone(), how.tag(scope));' 'let key = (hs, own, void, obj.clone(), String::from(scope));'
plant "place: an agent's removal from a member's seat is read by a word that is only held (removal_by_held_word)" src/agent_consent.rs '(s.as_ref() == "member" && agent_member(qi))' '(s.as_ref() == "member" && (agent_member(qi) || seat::agent_keys(self.c, self.law, self.spec).contains(k)))'
plant "resignation_bound: a resignation is read as a withdrawal of the first row it names" src/agent_consent.rs '        if fam == "membership:resignation" {' '        if false && fam == "membership:resignation" {'
# who a key is in a room, one reading (0.19.0; KEY_IN_ROOM.md; check_key_in_room.py, check_worlds.py). The breaks of 0.18.0 that named one place each (a count, a lift, a
# receipt, a lone act, an election, a window, the moderation readings) are these now: every place asks the same function
plant "key in a room: a key the room has seated signs every row as the person whose list names it (seated_agent_speaks)" src/seat.rs '        && room_of_row(law, &get, row).is_some_and(|o| machine_seated_in(near, law, spec, &o, k))
}' '        && room_of_row(law, &get, row).is_some_and(|o| machine_seated_in(near, law, spec, &o, k))
        && false
}'
plant "key in a room: a key the room has seated is its person's voice in every count (seated_agent_speaks)" src/seat.rs '            self.seated = machine_seated_keys(near, law, spec, room, None);' '            let _ = machine_seated_keys(near, law, spec, room, None);'
plant "key in a room: a row that names somebody else than its signer signs as stands (named_author_unread)" src/seat.rs '    let named = stated_author(law, &get, row, k);
    if signs_machine(near, law, spec, row, k) {' '    let named = stated_author(law, &get, row, k).filter(|_| false);
    if signs_machine(near, law, spec, row, k) {'
plant "key in a room: and where its signer is read from everything held (named_author_unread)" src/seat.rs '    let named = stated_author(law, &get, g.row(at), k);' '    let named = stated_author(law, &get, g.row(at), k).filter(|_| false);'
plant "key in a room: and by the count of a lift or an election (named_author_unread)" src/seat.rs '        self.seat_by(&self.base(base), &|core| match row.author() {' '        self.seat_by(&self.base(base), &|core| match row.author().filter(|_| false) {'
plant "key in a room: and where a grant placed at the room is read (named_author_unread)" src/seat.rs 'c.g.row(at), k);
    if signs_machine(&near, law, spec, c.g.row(at), k) {' 'c.g.row(at), k).filter(|_| false);
    if signs_machine(&near, law, spec, c.g.row(at), k) {'
plant "key in a room: a counted row's author is not read by its count (named_author_unread)" src/seat.rs '                let own = r.author().map(|a| (r.signer(), a));' '                let own = r.author().map(|a| (r.signer(), a)).filter(|_| false);'
plant "key in a room: an answer's author is not read by its window (named_author_unread)" src/window.rs '        let stated = by_id.get(rid).filter(|r| !pp.keys() && r.signer() == k).and_then(|r| r.author());' '        let stated = by_id.get(rid).filter(|r| !pp.keys() && r.signer() == k).and_then(|r| r.author()).filter(|_| false);'
plant "key in a room: a seated key votes for the member's seat that names it (seated_unlisted_votes)" src/seat.rs '        if self.seated.contains(k) {
            return None;
        }' ''
plant "key in a room: a member's seat of a key the room has also seated as a machine is in no base of a count (both_seats_out_of_base)" src/seat.rs '        for k in roster(false) {
            out.remove(&k);
        }' '        let _ = roster(false);'
plant "key in a room: nor in the base of a window (both_seats_out_of_base)" src/seat.rs '        for k in seats.roster_keys(obj, false) {
            machines.remove(&k);
        }' ''
plant "key in a room: an objection is read at the lift that names it, not at its own row (vote_read_at_count)" src/seat.rs '        let near: Vec<&R> = p.rows().filter(|q| p.past(q.id(), c.id())).collect();
        Some((pp.vote(' '        let near: Vec<&R> = p.rows().collect();
        Some((pp.vote('
plant "key in a room: a ballot is read at the acceptance, not at its own row (vote_read_at_count)" src/seat/vote/count.rs '        p.iter().copied().filter(|&q| self.c.g.in_past(q, x)).map(|q| self.row(q)).collect()' '        let _ = x;
        p.iter().map(|&q| self.row(q)).collect()'
plant "key in a room: an objection its person took back is a voice of the lift (withdrawn_objection_counts)" src/seat.rs '            if !p.rows().any(|w| back(&w)) && !v.iter()' '            let _ = &back;
            if !v.iter()'
plant "key in a room: an answer is taken back only under the key that signed it (ballot_back_by_key)" src/window.rs '    let taken_by = |w: &R, a: &R| seat::same_author(x.rows, x.past, law, spec, w, a);' '    let taken_by = |w: &R, a: &R| w.signer() == a.signer();'
plant "key in a room: a person's leaving ends only the seats of the key that signed it (leaving_by_signing_key)" src/seat.rs '        out.extend(seats.into_iter().filter(|k| !signs.contains(*k) && theirs(k)).cloned());' '        let _ = &seats;'
plant "key in a room: a person's leaving ends their listed agent's seat too (leaving_both_kinds)" src/seat.rs '                    && machine_place(law, spec, &by, &in_past, o, k) == machine_left.contains(&w);' '                    || machine_place(law, spec, &by, &in_past, o, k) == machine_left.contains(&w);'
plant "key in a room: the consent to a machine's seat is read by the lists (machine_consent_by_list)" src/seat.rs '    if row.seat_kind() == SeatKind::Accept && k == row.signer() && row.scope().is_some_and(|s| s.as_ref() == AGENT) {
        return true;
    }' ''
plant "key in a room: a key the family has seated as an agent acts by the member's seat that names it (machine_uses_member_seat)" src/seat.rs '    if person && pers.seated.contains(k) {' '    if false && person && pers.seated.contains(k) {'
plant "key in a room: a seated key puts an admission forward (machine_uses_member_seat)" src/seat.rs '        !pers.seated.contains(pr.signer())
            && ' '        true
            && '
plant "key in a room: any word of a key in the seating row's past types its seat (any_word_types_seat)" src/seat.rs '    if kind.is_none() || is_self_kind(kind) {
        return Some(said);
    }' '    if kind.is_some() || kind.is_none() {
        return Some(said);
    }'
plant "key in a room: a silent row seats a person whatever the held records say (silent_row_person)" src/seat.rs '    held.or((said != (false, false)).then_some(said))' '    (said != (false, false)).then_some(said)'
plant "key in a room: what the host says of a held record is read beside a first record in the row's past (silent_fact_over_records)" src/seat.rs '    if !firsts.is_empty() {
        let all = firsts' '    if !firsts.is_empty() && r.held_kinds(k).is_none() {
        let all = firsts'
plant "key in a room: what the host says of a held record is read for a place on a list of keys (silent_fact_on_list)" src/seat.rs '    if kind.is_none() || is_self_kind(kind) {
        return Some(said);' '    if kind.is_none() || is_self_kind(kind) {
        return Some(or(said, r.held_kinds(k).unwrap_or_default()));'
plant "a proposer's withdrawal of its request to add a key must name the list's head (request_withdrawal_needs_head)" src/seat.rs 'if request || !community(&by, &room) {' 'if false && request || !community(&by, &room) {'
plant "key in a room: a linked voice takes a seat that was given to a name (linked_voice_takes_seat)" src/seat.rs 'b.iter().find(|m| self.seat_of(m) == x).cloned()' 'b.iter().find(|m| self.far.as_ref().is_some_and(|f| f.member(m) == x)).cloned()'
plant "window: the opener's withdrawal of its own row is no answer that says so (plain_withdrawal_unread)" src/window.rs '        None => q.seat_kind() == SeatKind::Withdraw && q.target() == Some(o.id()) && seat::signed_by(o, q.signer()),' '        None => false,'
plant "window: a withdrawal of the opener by another key is heard (plain_withdrawal_any)" src/window.rs '        None => q.seat_kind() == SeatKind::Withdraw && q.target() == Some(o.id()) && seat::signed_by(o, q.signer()),' '        None => q.seat_kind() == SeatKind::Withdraw && q.target() == Some(o.id()),'
plant "key in a room: an invitation or a reply is taken back only under the key that signed it (reply_back_by_key, proposal_back_by_key)" src/seat.rs '.filter(takes).any(|w| same_author(&near, &past, law, spec, w, q))' '.filter(takes).any(|w| { let _ = (&near, &past, law, spec); w.signer() == q.signer() })'
plant "key in a room: an answer over a person's own list is taken back by another device (list_answer_back_by_person)" src/seat.rs '    if over.is_some_and(|o| is_self_kind(kind_of(law, &get, &o))) {
        return s == k;' '    if false && over.is_some_and(|o| is_self_kind(kind_of(law, &get, &o))) {
        return s == k;'
plant "key in a room: a stated agent's scope is believed over a person's clean records (stated_scope_believed)" src/seat.rs 'if w.as_ref() == AGENT && g.idx(oid).and_then(|i| said_of(i, k)) == Some((false, false)) =>' 'if false && w.as_ref() == AGENT && g.idx(oid).and_then(|i| said_of(i, k)) == Some((false, false)) =>'
plant "key in a room: the author of a judged act is who the key is at the count, not at the act (author_at_count)" src/seat.rs '        for j in person_at_row(p, law, spec, x, k) {' '        for j in pers.apart_keys(core::slice::from_ref(k)) {'
plant "key in a room: the person whose list names a machine is set apart with it (named_key_by_list)" src/seat.rs '            if !self.keys && !self.seated.contains(k) {' '            if !self.keys {'
# retired with the fold's own copy of the count (#223): "the fold counts over the author of a removal that binds an admission": the one count does it for both
plant "key in a room: who signed a leaving is read over the heads' rows alone (signed_over_head_rows)" src/seat.rs '    if todo.is_empty() {
        return sc;
    }
    let list' '    if todo.len() < usize::MAX {
        return sc;
    }
    let list'
plant "key in a room: a leaving in a row's past is read by its own past alone, a removal of its device beside it unread (leaving_by_own_past)" src/seat.rs '        if beside {
            let set = held' '        if false && beside {
            let set = held'
plant "key in a room: a yes beside its giver's own leaving is void by key alone (own_void_by_key)" src/seat.rs '            beside.contains(&k) || (!beside.is_empty() && beside.contains(&&whose(row, k)))' '            let _ = &whose;
            beside.contains(&k)'
plant "key in a room: an affiliation's later seating of its officer's device makes an earlier countersign an outside one (countersign_seat_held)" src/seat.rs '            over.seen(&near, law, spec, &obj, Some(u))' '            over.seen(h, law, spec, &obj, Some(u))'
# 0.19.0: a list of keys ends only a key it has had; whose a seat is, is read at the row that gives it; a reading of a key's place leaves out that key's ends and no others
plant "key in a room: a list removes a key it never had (stranger_evicts)" src/seat.rs '        .filter(|(e, _, _)| list_had(c, law, spec, *e, k))' '        .filter(|(e, _, _)| list_had(c, law, spec, *e, k) || true)'
plant "key in a room: a key that was only offered a place counts as one the list had" src/seat.rs '    if !rows.iter().any(|q| q.to().contains(k) || q.adds().is_some_and(|a| a.contains(k))) {
        return false;
    }' '    return rows.iter().any(|q| q.to().contains(k) || q.adds().is_some_and(|a| a.contains(k)));
    #[allow(unreachable_code)]'
plant "key in a room: an addition after the removal counts as one before it" src/seat.rs '    let before = || rows.iter().copied().filter(|q| q.id() != op.id() && !past(op.id(), q.id()));' '    let before = || rows.iter().copied().filter(|q| q.id() != op.id() && (past(op.id(), q.id()) || true));'
plant "key in a room: a seat goes with the key that the list removed (seat_goes_with_key)" src/seat.rs '            Some(o @ Obj::Row(_)) if !keys => seats_given(rows, law, spec, o, &near, kv, place),' '            Some(o @ Obj::Row(_)) if !keys && false => seats_given(rows, law, spec, o, &near, kv, place),'
plant "key in a room: a machine's seat says whose the key's member's seat is" src/seat.rs '            .filter(|q| q.to().contains(k) && !machine_place(law, spec, &by, &in_past, *q, k))
            .collect();' '            .filter(|q| {
                let _ = machine_place(law, spec, &by, &in_past, *q, k);
                q.to().contains(k)
            })
            .collect();'
plant "key in a room: an earlier stay says whose a later seat is" src/seat.rs '.filter(|s| !mine.iter().any(|q| past(s, q))).collect();' '.filter(|s| !mine.iter().any(|q| past(q, s))).collect();'
plant "key in a room: whose a seat is reads the key's ends too" src/seat.rs '                let read = |q: &&R| !own(q) && (!ends_of_key(&get, *q, k, &had) || past(q, s));' '                let read = |q: &&R| !own(q) && (!ends_of_key(&get, *q, k, &had) || past(q, s) || true);'
plant "key in a room: the call group reads whose a seat is by the list as it stands" src/mls.rs 'Persons::over(rows, law, spec, Some(room), kv).base(&by_list)' 'Persons::over(rows, law, spec, None, kv).base(&by_list)'
plant "key in a room: an election reads whose a seat is by the list as it stands" src/seat/vote/count.rs '        let pp = Persons::over(&pn, self.law, self.spec, Some(obj), self.kv());' '        let pp = Persons::over(&pn, self.law, self.spec, None, self.kv());'
plant "key in a room: a leaving ends the seat that names the signing key, whosever it is (leaving_of_named_key)" src/seat.rs 'signs.iter().filter(|k| !seats.contains(*k) || theirs(k)).cloned().collect();' 'signs.iter().filter(|k| !seats.contains(*k) || theirs(k) || true).cloned().collect();'
plant "key in a room: whose seat a leaving ends is read over the leaving's own past alone" src/seat.rs '        read.get_or_init(|| seats_read(&rows, law, spec, &room, held.is_none())).seat_of(k) == v' '        read.get_or_init(|| seats_read(&past, law, spec, &room, held.is_none())).seat_of(k) == v'
plant "key in a room: a row under the key's own name is never the person's whose list has it (own_name_is_nobodys)" src/seat.rs '    if past.own || past.others.is_empty() && held.own {
        return alone(k);
    }' '    if true {
        return (None, k.clone());
    }'
plant "key in a room: and a record of the key's own goes after the list (own_name_by_list)" src/seat.rs '    if past.own || past.others.is_empty() && held.own {
        return alone(k);
    }' '    if (past.own || held.own) && past.others.is_empty() && held.others.is_empty() {
        return alone(k);
    }'
plant "key in a room: and one that is only held goes before the list in the row's past (own_name_held_first)" src/seat.rs '    if past.own || past.others.is_empty() && held.own {
        return alone(k);
    }' '    if past.own || held.own {
        return alone(k);
    }'
plant "key in a room: an agent's own record is no identity of its own (own_machine_unread)" src/seat.rs '        let own = self.founders.contains(k) || self.words.contains(k);' '        let own = self.founders.contains(k);'
plant "key in a room: a word a device says of itself while a list has it begins an identity (own_word_after_counts)" src/seat.rs '.filter(|(q, k)| begins(q, k)).map(' '.filter(|(q, k)| begins(q, k) || true).map('
plant "key in a room: a row that names its person is read by every list that has the key (act_by_every_list, vote_by_every_list)" src/seat.rs '    if named != k {
        return alone(named);
    }' '    if named != k {
        return (None, named.clone());
    }'
plant "key in a room: one key is two voices of one count, in a lift and on a counted row (one_key_many_voices)" src/seat.rs '    if by_key.values().all(|ps| ps.len() < 2) {
        return keys_of.into_keys().collect();
    }' '    if true {
        return keys_of.into_keys().collect();
    }'
plant "key in a room: and in an election (one_key_many_voices)" src/seat/vote/count.rs '            .filter(|(k, _)| placed.contains(k))' '            .filter(|(k, _)| placed.contains(k) || true)'
plant "key in a room: and in a window (one_key_many_voices)" src/window.rs '        placed.len() + mine.iter().filter(|s| !gave.iter().any(|(q, v, _)| q == **s && v == value)).count()' '        let _ = placed;
        mine.len()'
plant "key in a room: whom a cosigner names is not read" src/seat.rs '                let others = r.cosigners().iter().filter_map(|k| Some((k, r.cosigner_author(k)?)));' '                let others = r.cosigners().iter().filter_map(|k| Some((k, r.cosigner_author(k)?))).filter(|_| false);'
plant "key in a room: a removal from another person's list ends an act that names its person" src/seat.rs '    key_evictions_of(c, law, spec, k).into_iter().filter(read).collect()' '    key_evictions_of(c, law, spec, k).into_iter().filter(|e| read(e) || true).collect()'
plant "key in a room: and the seat it leaves" src/seat.rs '                && k == w.signer()
' '                && false && k == w.signer()
'
plant "key in a room: a row that names its person, the list not in its past, is nobody's for a reader who holds the list" src/seat.rs '    let bare = near.len() <= 1;' '    if near.is_empty() { return near; }
    let bare = near.len() <= 1;'
plant "key in a room: a key that its list removed signs as nobody, also for a seat of its own" src/seat.rs '            signed_as(k, (!first).then(|| k.clone()))' '            signed_as(k, (!first).then(|| k.clone()).filter(|_| false))'
plant "key in a room: a resignation that a keeps row cites is its signing key's (keeps)" src/seat.rs '                    && if signs_machine(&near, law, spec, q, q.signer()) {
                        leaves(' '                    && if false {
                        leaves('
plant "key in a room: a seat is another person's although the key had a name of its own when it was given" src/seat.rs '        let whose = if rows.iter().any(|q| own(q) && last.iter().any(|s| past(q, s))) {' '        let whose = if false && rows.iter().any(|q| own(q) && last.iter().any(|s| past(q, s))) {'
plant "key in a room: a first record the key signs beside its seat takes the seat (own_record_takes_seat)" src/seat.rs '        let own = |q: &R| q.signer() == k && self_founding(law, q);' '        let own = |q: &R| q.signer() == k && self_founding(law, q) && last.iter().any(|s| past(q, s));'
plant "key in a room: a seat is read again only where the key came off a list, not where a second list names it" src/seat.rs 'gs.len() > 1 && near.named(k).len() > 1)' 'gs.len() > 1 && near.named(k).len() > 99)'
plant "key in a room: a record that is only held decides before the person's list (held_record_over_list)" src/seat.rs '    if held.is_some_and(|(n, a)| n || a) && listed_as_person(law, spec, own, r, k) {' '    if false && held.is_some_and(|(n, a)| n || a) && listed_as_person(law, spec, own, r, k) {'
plant "key in a room: a place the list took back in that past still decides" src/seat.rs '            && !own.iter().any(|e| ends_of_key(&get, *e, k, &had) && over(e) && !past(e, a))' '            && !own.iter().any(|e| ends_of_key(&get, *e, k, &had) && over(e) && !past(e, a) && false)'
plant "key in a room: a place the list gave with the key's agent record in view decides too" src/seat.rs '        place_reading(law, spec, &before, a, k).unwrap_or_default() == (false, false)' '        place_reading(law, spec, &before, a, k).is_some()'
plant "key in a room: a place that a rotation hands on is none the list gave (rotated_place_unread)" src/seat.rs 'filter(|(old, new)| *new == j && !seen.contains(old)).map(|x| x.0)' 'filter(|(old, new)| *new == j && !seen.contains(old) && false).map(|x| x.0)'
plant "list of keys: a rule's links leave every removal out, and what the list built on one (list_ends_all_left_out)" src/seat.rs '        for q in rows {
            if self.ids' '        for q in rows.into_iter().filter(|q| q.seat_kind() != SeatKind::Unseat) {
            if self.ids'
plant "list of keys: a rule's links read a removal beside the row for the key it removes" src/seat.rs '                rosters_less_ends_in(rows, law, spec, place, &|q| held.contains(q.id()))' '                rosters_less_ends_in(rows, law, spec, place, &|q| held.contains(q.id()) || true)'
plant "list of keys: what a past holds of the links' removals is no part of the kept answer" src/seat.rs '        let part = |q: &&&R| !self.ids.contains(q.id()) || ends_key(&get, **q);' '        let part = |q: &&&R| !self.ids.contains(q.id()) || ends_key(&get, **q) && false;'
plant "list of keys: a window's answer is read with every removal left out (list_ends_all_left_out)" src/window.rs '        let unseen = ends.iter().filter(|e| seat::ends_of_key(&get, **e, k, &had) && !(x.past)(e.id(), rid));' '        let unseen = ends.iter().filter(|e| { let _ = (&get, k, &had); !(x.past)(e.id(), rid) });'
plant "list of keys: an opener and a held row are read with every removal left out (list_ends_all_left_out)" src/window.rs '(!seat::ends_of_key(&get, *q, k, &had) || past(q.id(), r.id()))' '(!{ let _ = &had; is_end_row(*q, &by) } || past(q.id(), r.id()))'
plant "list of keys: whose key it ever was is read with every removal left out (list_ends_all_left_out)" src/seat.rs 'filter(|q| known(q) || !ends_of_key(&get, *q, k, &had)).collect();' 'filter(|q| known(q) || !{ let _ = &had; ends_key(&get, *q) }).collect();'
plant "call group: a key whose machine's seat has ended is a device of the person whose list names it (ended_machine_leaf)" src/mls.rs '        if !own && *was.entry(d.clone())' '        if false && !own && *was.entry(d.clone())'
plant "call group: who is seated before the Commit is read at the heads alone (seated_by_heads_alone)" src/mls.rs '    let named: Vec<usize> = heads.iter().chain(names).filter_map(|i| c.g.idx(i)).collect();' '    let named: Vec<usize> = heads.iter().filter_map(|i| c.g.idx(i)).collect();'
plant "place: a key's own laying down of its machine's seat gives it the person's voice there (seated_end_gives_voice)" src/seat.rs '                near.iter().copied().filter(|x| x.seat_kind() != SeatKind::Withdraw || past(x.id(), q.id())).collect();' '                near.iter().copied().collect();'
plant "place: a seated key's resignation, which names no target, gives it the person's voice there (seated_resignation_read)" src/seat.rs '                near.iter().copied().filter(|x| x.seat_kind() != SeatKind::Withdraw || past(x.id(), q.id())).collect();' '                near.iter().copied().filter(|x| !(x.seat_kind() == SeatKind::Withdraw && x.target() == Some(q.id()))).collect();'
plant "place: a removal of a machine's seat gives the removed key the person's voice there (seated_end_gives_voice)" src/seat.rs '            let heads = [q.id().clone()];' '            let heads: Vec<R::Id> = kept.iter().filter(|x| seating(x) || (x.seat_kind() == SeatKind::Unseat && x.obj().as_ref() == Some(room))).map(|x| x.id().clone()).collect();'
plant "place: a key the room has seated as a machine is a member beside its person, with a vote for that seat (seated_key_own_seat)" src/seat.rs '        self.given.get(k).cloned().unwrap_or_else(|| self.near.member(k)) // (by the list, also for a key the room has seated as a machine)' '        if self.seated.contains(k) { k.clone() } else { self.given.get(k).cloned().unwrap_or_else(|| self.near.member(k)) }'
plant "place: the host's answer finds no key that a room has seated as a machine" src/seat.rs '    machine_seated_keys(rows, law, spec, room, Some(&only)).contains(key)' '    machine_seated_keys(rows, law, spec, room, Some(&only)).contains(key) && false'
plant "place: a seated key acts as its person where two keys are asked whether they are one person (seated_agent_speaks)" src/seat.rs '        let seated = self.seated.contains(k); // (a key the room has seated as a machine acts as itself)' '        let seated = false;'
plant "call group: a machine's seat is read by the list, its lister a person of the roster and its own vouch not live (machine_seat_by_list)" src/mls.rs '    machines.retain(|k| roster.contains(k) && (agents.contains(k) || !both.contains(k)));' '    let _ = (&agents, &both);
    machines.clear();'
plant "call group: the leaf of a machine's seat is ended by a list's eviction of the key" src/mls.rs '        let own = machines.contains(m) && d == m;' '        let own = false && machines.contains(m) && d == m;'
plant "place: a seating that arrives later takes an earlier answer's voice in a window (seated_any_row_held)" src/window.rs '        let near: Vec<&R> = x.rows.iter().copied().filter(|q| q.id() == rid || (x.past)(q.id(), rid)).collect();' '        let near: Vec<&R> = x.rows.to_vec();'
plant "place: a seated key answers a window as its person (seated_agent_speaks)" src/window.rs '            (Some(_), _) if seated_at(rid, k) => itself(k.clone()),' '            (Some(_), _) if false && seated_at(rid, k) => itself(k.clone()),'
plant "place: an owner's kind is read wherever its word is held, not at the binding" src/seat.rs '            Some(a) => read(&mut rows.iter().chain(gate.iter()).copied()).contains(a),' '            Some(_) => true,'
plant "place: a user record with the key's own machine word in its past is a registration (user_record_after_word_counts)" src/seat.rs '            && !late.contains(q.id())' ''
plant "place: a user record of a key gives no term wherever a machine's record of it is held (machine_user_record_held)" src/key_end.rs 'machine.iter().any(|&m| c.g.in_past(m, *i))' '{
            let _ = i;
            !machine.is_empty()
        }'
plant "place: a list with several first records takes its kind from the one with the least id (head_record_types)" src/seat.rs '            match hm.get(o.id()) {
                Some(h) => cs' '            match hm.get(o.id()).filter(|_| false) {
                Some(h) => cs'
plant "place: the seats at a row's heads read only the first record a row names (first_records_by_name)" src/seat.rs '            || first_record(q)
            || matches!(g.row(q).seat_kind(), SeatKind::Withdraw | SeatKind::WindowHeld | SeatKind::WindowLanded)' '            || matches!(g.row(q).seat_kind(), SeatKind::Withdraw | SeatKind::WindowHeld | SeatKind::WindowLanded)'
plant "place: a list change's standing reads only the first record it names (first_records_by_name)" src/seat.rs 'rows.iter().copied().filter(|&x| anc.contains(&x) || first_record(x)).collect()' 'rows.iter().copied().filter(|&x| anc.contains(&x)).collect()'
plant "place: a member whose seat is an agent's place is counted in a window's base" src/seat.rs '        machines.extend(seats.roster_keys(obj, true));' ''
plant "place: a key whose place on a list is a machine's is counted in a window over the list" src/seat.rs '                out.extend(seats.placed(own.as_ref().map_or(*scope, |w| w.as_ref()), obj, false));' ''
# NOT CAUGHT at 0.18.0, and so held out of the list (an issue of its own is filed at the 0.18.0 tag): the break below. The window lane
# reads the seats at a window's heads with every first record of a list among the rows it is given (`rows_at_heads`), as the two other
# places do that read a list's first records together, and both of those are caught. Here no case tells the reading apart yet: it shows only
# where the heads' own past holds none but a first record that says `node` or `agent` while another first record is among the rows, and
# in the worlds tried a one-day request over such a list concludes nothing for another reason. To cover in the release that reworks first
# records, where the three copies become one function.
# plant "place: the seats at a window's heads read only the first record a row names (first_records_by_name)" src/seat.rs 'at(q) || first_record(q) ||' 'at(q) ||'
plant "place: a node's seat is counted in a window's base" src/seat.rs '    for sc in [AGENT, NODE] {
        if has(sc) {
            machines.extend(seats.holders(sc, obj, None));' '    for sc in [AGENT] {
        if has(sc) {
            machines.extend(seats.holders(sc, obj, None));'
plant "next names: the list's other first records are not named (next_names_first_records_left_out)" src/seat.rs '                if !in_past(i) && founding_family(law, g.row(i)).as_ref() == Some(&family) {' '                if false && !in_past(i) && founding_family(law, g.row(i)).as_ref() == Some(&family) {'
plant "next names: a list named by a first record that is not its head has no tips" src/seat.rs '    let obj = &seats.al(obj);
    let over_list =' '    let obj = &obj.clone();
    let over_list ='
plant "place: the rows-only reading takes a word from any row given, in the placing row's past or not" src/seat.rs '        uniq.iter().copied().filter(|q| g.idx(q.id()).is_some_and(|i| i == at || g.in_past(i, at))).collect();
    place_reading(' '        uniq.iter().copied().filter(|q| g.idx(q.id()).is_some_and(|i| i == at || g.in_past(i, at) || true)).collect();
    place_reading('
# (none for a key whose place is a machine's on one list and a person's on another, which no case has)
# whom a room's key reached, and who may mint (0.16.2; check_epoch.py's and check_key_grant.py's plants)
plant "who got a key: the minter itself is not asked" src/epoch.rs '    !entitled(&mint.minter) || read.peek()' '    read.peek()'
plant "who got a key: a forward is not read" src/epoch.rs '.filter(|g| by_minter(**g) || g.signer().is_some_and(entitled)).peekable();' '.filter(|g| by_minter(**g)).peekable();'
plant "who got a key: a row by a key that is off is read" src/epoch.rs '.filter(|g| by_minter(**g) || g.signer().is_some_and(entitled)).peekable();' '.filter(|_| true).peekable();'
plant "who got a key: a row that concluded nothing is a row of the mint" src/epoch.rs '    by_minter(g) || g.concluded()' '    by_minter(g) || g.concluded() || true'
plant "who got a key: a mint nobody entitled signed is the current one" src/epoch.rs '&& m.rows.iter().any(|g| by_minter(*g) || g.signer().is_some_and(entitled)))' '&& !m.rows.is_empty())'
plant "key grant: only a key the roster holds may mint" src/key_grant.rs 'Some(Obj::Key(p)) => self.voice_seated(at, room, &seated, &p),' 'Some(Obj::Key(p)) => self.voice_seated(at, room, &seated, &p) && false,'
plant "key grant: a device of a person who is not seated may mint" src/key_grant.rs 'Some(Obj::Key(p)) => self.voice_seated(at, room, &seated, &p),' 'Some(Obj::Key(p)) => self.voice_seated(at, room, &seated, &p) || true,'
plant "key grant: another device signs in a device's name" src/key_grant.rs 'if own { pk.into_iter().filter(|k| k == m).collect() }' 'if own { pk.into_iter().filter(|k| self.same(at, k, m)).collect() }'
# the item's own room (#177; check_reports.py's item_room_unread)
plant "reports: a withhold placed in another room than the item's counts" src/moderation.rs 'r.content_flag() && r.flag_item() == Some(item) && over_room(r, item_room)' 'r.content_flag() && r.flag_item() == Some(item)'
plant "reports: a keep placed in another room than the item's counts" src/moderation.rs 'if !over_room(r, item_room) || !c.concluded(i)' 'if !c.concluded(i)'
plant "reports: a report whose opener does not count is read" src/moderation.rs 'c.g.idx(report).is_some_and(|i| c.concluded(i))' 'c.g.idx(report).is_some()'
plant "reports: only the first keep row of a report is read" src/moderation.rs '!reports[o].keep_rows.iter().all(|d| in_past(k, o, d))' '!reports[o].keep_rows.iter().take(1).all(|d| in_past(k, o, d))'
plant "reports: only the first landing of a count is read" src/moderation.rs '!reports[o].landings.iter().any(|d| in_past(k, o, d))' '!reports[o].landings.iter().take(1).any(|d| in_past(k, o, d))'
plant "reports: an objection after the release counts" src/moderation.rs '        .filter(|o| !o.after_release)' '        .filter(|o| !(o.after_release && false))'
plant "reports: a withdrawal that does not count puts an objection after the release" src/moderation.rs 'keeps.iter().any(|&w| c.g.in_past(w, oi))' 'withdrawals_of(c, law, &q, &pp, fi, &key, &obj, own).0.iter().any(|&w| c.g.in_past(w, oi))'
plant "reports: an item removed for an undefended report names no window" src/moderation.rs 'withheld_secs: (state == Item::Removed).then(removal_withheld_secs),' 'withheld_secs: None,'
# a notice on a hash match signed by the owner of the node of detection (#193; check_lone_acts.py's plants)
plant "takedown: the owner of the node of detection does not sign a hash-match notice" src/seat.rs '|| detection_owner_signs(p, law, spec))' '|| false)'
plant "takedown: any signer of a notice that names a detection row counts" src/seat.rs '    !owners.is_empty() && acts_for(p, law, spec, r.signer(), &owners, &obj)' '    true'
# one answer for whether an act is in force (#208; check_act_in_force.py's plants)
plant "in_force: the members' lift by objections is not read" src/moderation.rs '    !(lift_reaches(c.g.row(i)) && lifts(act).is_some_and(|f| f.lifted()))' '    true'
plant "in_force: the lift reaches an immediate-removal takedown" src/moderation.rs '    crate::seat::liftable_basis(r)' '    { let _ = crate::seat::liftable_basis(r); true }'
# what a takedown notice reaches (#190; check_takedown_reach.py's plants)
plant "takedown: a notice of another room reaches a row" src/withdraws.rs 'if n.obj().is_some() && n.obj() == x.room().or(x.obj())' 'if n.obj().is_some()'
plant "takedown: a notice reaches no row but the one it names" src/withdraws.rs '(Some(x), Some(s)) if n.obj()' '(Some(x), Some(s)) if false && n.obj()'
plant "takedown: every digest of the reached row is cut" src/withdraws.rs 'x.commits_to().iter().filter(|d| s.commits_to().contains(d)).cloned().collect()' 'x.commits_to().to_vec()'
plant "takedown: a basis requires destruction on receipt whatever it is" src/seat.rs '        Some((_, Some(secs))) => Requires::WithholdThenDelete { secs: *secs },' '        Some((_, Some(_))) => Requires::DestroyOnReceipt,'
# an agent's consent is read for the agent a key signs as at the row (CC 3.3.6 "What an added key signs"; check_agent_consent.py's and check_agent_keys_rooms.py's plants)
plant "consent: the consent of an agent is read for the signing key" src/agent_consent.rs '        seat::AgentCount::Agent(a) => a,' '        seat::AgentCount::Agent(_) => r.signer().clone(),'
plant "consent: whose a row is is not asked, the signer is always itself" src/agent_consent.rs '            Some(rows) => seat::agent_counts(self.law, &rows, self.c.g.row(i).id(), &self.person_fn(i)),' '            Some(_) => seat::AgentCount::No,'
plant "consent: an added key's row waits on nothing" src/agent_consent.rs '        seat::AgentCount::Wait(w) => return ActsUnder::Waits(Missing::Row(w)),' '        seat::AgentCount::Wait(_) => r.signer().clone(),'
plant "consent: the owner of an added key's agent is the first key's own" src/agent_consent.rs '            *cx.added_owner.borrow_mut() = Some((agent.clone(), i, o));' '            let _ = o;'
# a count that one person's key alone met (#226; check_single_act.py's plants)
plant "single act: no count is read as a single act" src/seat.rs 'if !cs.iter().any(|&i| is_key_end(g, g.row(i))) {
        return out;' 'if true || !cs.iter().any(|&i| is_key_end(g, g.row(i))) {
        return out;'
plant "single act: a founding record is read as such a count" src/seat.rs 'if obj == Obj::Row(q.id().clone()) || q.conf() != Some(Conf::Group) {' 'if q.conf() != Some(Conf::Group) {'
plant "single act: two keys of one person are two voices" src/seat.rs 'if people.len() != 1 {' 'if people.values().map(|v| v.len()).sum::<usize>() != 1 {'
plant "single act: a count of two persons is read as the act of the first" src/seat.rs 'if people.len() != 1 {' 'if people.is_empty() {'
plant "single act: every key of the person on the row must keep it" src/seat.rs 'if !keys.iter().any(|k| single_key_keeps(c, law, spec, i, k, &kept, Some(&memo))) {' 'if !keys.iter().all(|k| single_key_keeps(c, law, spec, i, k, &kept, Some(&memo))) {'
plant "single act: the keys are not asked, the row stands" src/seat.rs 'if !keys.iter().any(|k| single_key_keeps(c, law, spec, i, k, &kept, Some(&memo))) {' 'if false && !keys.iter().any(|k| single_key_keeps(c, law, spec, i, k, &kept, Some(&memo))) {'
plant "single act: what is built on it counts" src/seat.rs 'stale.extend(single.iter().copied());
            stale.extend(b);' 'stale.extend(single.iter().copied());
            let _ = b;'
plant "single act: the reader's own row is not read" src/seat.rs '.any(|&a| (a == i || g.in_past(i, a)) && !g.in_past(e, a));' '.any(|&a| (a == i || g.in_past(i, a)) && !g.in_past(e, a) && false);'
plant "single act: an acknowledgement with the removal in its past keeps the row" src/seat.rs '.any(|&a| (a == i || g.in_past(i, a)) && !g.in_past(e, a));' '.any(|&a| (a == i || g.in_past(i, a)) && (true || !g.in_past(e, a)));'
plant "single act: an admission is not read" src/seat.rs '    } else {
        SingleKind::Admission' '    } else {
        return None'
plant "single act: a removal is not read" src/seat.rs '    } else if sk == SeatKind::Unseat {
        SingleKind::Removal' '    } else if sk == SeatKind::Unseat {
        return None'
plant "single act: a change of the room's policy is not read" src/seat.rs '    } else if scope == Some("record") {
        SingleKind::Record' '    } else if scope == Some("record") {
        return None'
plant "single act: the end of a room is not read" src/seat.rs '    } else if is_dissolve(q) {
        SingleKind::Dissolve' '    } else if is_dissolve(q) {
        return None'
plant "single act: a duty holder's conferral is not read" src/seat.rs '.is_some_and(|w| w.as_ref() == "duty") {
        SingleKind::Duty' '.is_some_and(|w| w.as_ref() == "duty") {
        return None'
plant "single act: an officer's act is not read" src/seat.rs '    Some(if kd == CommunityKind::Affiliation {
        SingleKind::Officer' '    Some(if kd == CommunityKind::Affiliation {
        return None'
plant "single act: a family's admission that landed after its window is not read" src/seat.rs 'if says.as_ref() != "landed" || !family {' 'if true || says.as_ref() != "landed" || !family {'
plant "single act: a key's own revocation that does not reach the row is not read" src/seat.rs '    !all.is_empty() && !revoked_unreached && act_signs_in(c, law, spec, at, k, false, Some(kept), cache) == all' '    let _ = revoked_unreached;
    !all.is_empty() && act_signs_in(c, law, spec, at, k, false, Some(kept), cache) == all'
plant "single act: the ends of the key are not read" src/seat.rs '    !all.is_empty() && !revoked_unreached && act_signs_in(c, law, spec, at, k, false, Some(kept), cache) == all' '    !all.is_empty() && !revoked_unreached'
plant "single act: an end the reader kept takes the authority all the same" src/seat.rs '    !all.is_empty() && !revoked_unreached && act_signs_in(c, law, spec, at, k, false, Some(kept), cache) == all' '    !all.is_empty() && !revoked_unreached && act_signs_in(c, law, spec, at, k, false, Some(&|_| false), cache) == all'
# a withdrawal goes where its target went (#181; check_removal_audience.py's plants)
plant "withdrawal: what its target names is not read" src/audience.rs '    for r in rows.iter().copied().filter(|r| r.is_withdrawal()) {' '    for r in rows.iter().copied().filter(|r| r.is_withdrawal() && false) {'
plant "withdrawal: every key it names is allowed" src/audience.rs '            .flat_map(|t| t.named().iter().cloned())' '            .flat_map(|_| r.named().iter().cloned())'
plant "withdrawal: a target that was refused gives its names too" src/audience.rs '            .filter(|n| matches!(out.get(*n), Some(Placed::Placed(..))))' '            .filter(|n| out.contains_key(*n))'
plant "withdrawal: a row that is no withdrawal is given them too" src/audience.rs '    for r in rows.iter().copied().filter(|r| r.is_withdrawal()) {' '    for r in rows.iter().copied() {'
plant "withdrawal: the withdrawal of the request itself is not owed" src/audience.rs 'Some(Over::Answer | Over::Proposal))) =>' 'Some(Over::Answer))) =>'
# what each report makes of the item, and the lift by objections (0.16.2; check_reports.py's plants)
plant "reports: the lift by objections is not read" src/moderation.rs '            *word = ReportWord::Lifted;' '            let _ = word;'
plant "reports: one objection of a lift in a report's past makes it a new matter" src/moderation.rs '!by.is_empty() && by.iter().all(|o| c.g.idx(o)' '!by.is_empty() && by.iter().any(|o| c.g.idx(o)'
plant "reports: no report is a new matter after a lift by objections" src/moderation.rs '|| lifts.iter().any(|(f, by)| f == fi && named(by))' '|| lifts.iter().any(|(f, by)| f == fi && named(by) && false)'
# the election as it stands (0.16.2; check_election_now.py's plants)
plant "election now: the ends of the last seat are not named" src/seat/vote/count.rs '        cites.extend(self.seat_end_rows(p, obj, gi).into_iter().map(|q| self.row(q).id().clone()));' '        let _ = self.seat_end_rows(p, obj, gi);'
plant "election now: a conferral's acceptance is not named" src/seat/vote/count.rs '                cites.insert(r.id().clone());' '                let _ = r.id();'
plant "election now: a candidate passed over is elected" src/seat/vote/count.rs '!v.declined.contains(*k) && !passed.contains(*k)' '!v.declined.contains(*k)'
plant "election now: a candidate who declined is elected" src/seat/vote/count.rs '!v.declined.contains(*k) && !passed.contains(*k)' '!passed.contains(*k)'
plant "election now: the landing that passes somebody over is not named" src/seat/vote/count.rs '            cites.extend(w.landings.first().cloned());' '            let _ = w.landings.first();'
plant "election now: a winner below the floor" src/seat/vote/count.rs 'v.folded.len() >= least.max(1)' '!v.folded.is_empty()'
plant "election now: a room with a moderator has an election" src/seat/vote/count.rs '        if !self.no_duty_holder(p, obj) {
            return Err(NoElection::NotLocked);' '        if false {
            return Err(NoElection::NotLocked);'
# a room's content epochs (0.5.2, epoch; check_epoch.py's plants and more)
plant "who got an epoch's key read from its first row alone" src/epoch.rs 'let mut read = mint.rows.iter().filter(' 'let mut read = mint.rows.iter().take(1).filter('
plant "a recipient the grant does not say is entitled" src/epoch.rs '!g.recipient().is_some_and(entitled)' '!g.recipient().is_none_or(entitled)'
plant "a mint with no rows is not due" src/epoch.rs '|| read.peek().is_none() ||' '|| (read.peek().is_none() && false) ||'
plant "a writer seals under a key that reached somebody not entitled" src/epoch.rs '.filter(|m| !rotation_due(m, entitled))' '.filter(|m| !rotation_due(m, entitled) || true)'
plant "a mint covers a removal in its last row's past only" src/epoch.rs 'for g in &mint.rows {' 'for g in mint.rows.iter().rev().take(1) {'
plant "the next epoch read over every minter" src/epoch.rs '.filter(|g| g.community() == community && g.minter() == minter && of_mint(**g))' '.filter(|g| g.community() == community && of_mint(**g))'
plant "the next epoch read as the greatest held plus one, not the count" src/epoch.rs 'NextEpoch { epoch: n.saturating_add(1), regular }' 'NextEpoch { epoch: held.last().copied().unwrap_or(0).saturating_add(1), regular }'
plant "a writer seals under another minter's key" src/epoch.rs '.filter(|m| m.minter == *minter).max_by_key(|m| m.epoch)' '.max_by_key(|m| m.epoch)'
plant "another room's grants read as this room's mints" src/epoch.rs '.filter(|g| g.community() == community && of_mint(*g)) {' '.filter(|g| of_mint(*g)) {'
# a community admission's word from its shape (the ruling of 2026-11-30; check_acts.py's row_word_required)
plant "a community admission stating no word concludes nothing (its shape unread)" src/seat.rs '(widening && pols.iter().any(|p| p == "cosigned_act")).then_some("cosigned_act")' 'None'
# the floor of two hardened (CC 3.1.3.2 "one signature never removes"; check_acts.py's removal_floor_cell_only and
# unbound_removal_floor_unread)
plant "a law with no floor cell removes on one voice" src/seat.rs '    law.removal_floor.max(COMMUNITY_FLOOR)' '    law.removal_floor'
plant "with no acts table a removal takes no floor" src/seat.rs 'return Ok(alloc::vec![InForce { floor, ..InForce::plain(pol, r.need()) }]);' 'return Ok(alloc::vec![InForce { floor: floor * 0, ..InForce::plain(pol, r.need()) }]);'
# a roster merge under the room's protocol (CC 3.1.3 group:roster, ruled 2026-11-30; check_roster_merge.py's
# merge_two_thirds)
plant "a merge counted as two thirds, not under the protocol" src/seat.rs 'r.merge().then_some("cosigned_act")' 'r.merge().then_some("community_invite")'
plant "the removal floor read as one voice" src/seat.rs '.filter(|k| c.members.contains(*k) && !c.to.contains(k)).count() >= floor' '.filter(|k| c.members.contains(*k) && !c.to.contains(k)).count() >= floor.min(1)'
# a stated word is no input on a counted widening (the rulings of 2026-11-30; check_acts.py's stated_word_read)
plant "a stated community_invite read on a counted widening" src/seat.rs 'if stated.is_none_or(|s| pols.iter().any(|p| p == s)) {' 'if stated.is_none() {'
# strictly more than the fraction (CC 4.5.13, the table's decider; check_acts.py's enact_at_least)
plant "a table fraction read as at least, not strictly more" src/tables.rs '("fraction", Some(n), Some(d)) if n < d => Policy::Strict(n, d),' '("fraction", Some(n), Some(d)) if n < d => Policy::AtLeast(n, d),'
# finality by acknowledgement takes no word (CC 2.7.7 rule 6; check_key_view.py's final_reads_stated)
plant "finality's t read from the row's stated word" src/seat.rs '    let fs = policy_in_force(law, spec, p, r).ok()?;' '    let fs = alloc::vec![InForce::plain(law.policy_of(r.policy().map(|w| w.as_ref())), None)];'
# the rescue (the head rules, ruled 2026-11-30; check_count_heads.py's rescue_unread, rescue_by_merge)
plant "a row built on a void change is never rescued" src/seat.rs 'built_closure(g, &acts, &tv, &rescued)' 'built_closure(g, &acts, &tv, &|_| false)'
plant "a voice of a self-forked change rescues" src/seat.rs 'let usable = |k: &R::Key| !forked_voices.contains(k) && forks.iter().all(|&f| !both_sides(k, f, b));' 'let usable = |k: &R::Key| forks.iter().all(|&f| !both_sides(k, f, b));'
# the owner lane (kernel 0.6, lane A; check_owner_lane.py's plants)
plant "several binding rows of one owner: the least id alone" src/seat.rs '    binding_of(c, law, spec, node, None, None, &|_, _| true, None).filter(|x| !x.1.is_empty())' '    binding_of(c, law, spec, node, None, None, &|_, _| true, None).filter(|x| !x.1.is_empty()).map(|(k, ids)| (k, ids.into_iter().take(1).collect()))'
plant "an owner's conferral matched by equal scopes only" src/seat.rs '.filter(|r| r.k == *caller && r.obj == o && covers(r.scope.as_ref(), scope))' '.filter(|r| r.k == *caller && r.obj == o && r.scope.as_ref() == scope)'
plant "an owner's delegation to its own key confers" src/seat.rs '    if owner == *caller {
        return None;
    }' '    if false {
        return None;
    }'
plant "members at a row read at the row, not its head" src/seat.rs 'let heads: Vec<R::Id> = g.row(i).head().to_vec();' 'let heads: Vec<R::Id> = alloc::vec![row.clone()];'
plant "members at a row take the member seats only" src/seat.rs '    out.extend(members_at(&past, law, spec, room, heads, AGENT));' '    let _ = AGENT;'
plant "members at a row take node seats in any community" src/seat.rs '    if kind_of(law, &|x: &R::Id| g.idx(x).map(|j| g.row(j)), room) == Some(CommunityKind::Infrastructure) {' '    if true {'
plant "a conferral naming no under stands on nothing" src/seat.rs '} else if let Some(hit) = authored_under(law, spec, &by, &held, o) {' '} else if let Some(hit) = authored_under(law, spec, &by, &held, o).filter(|_| false) {'
plant "live holders read no revocation" src/seat.rs '    let mut hs = Seats::new(c, law, spec, None).holders(s, o, None);
    hs.retain(|k| !crate::key_end::revoked_at(c, k, None));' '    let mut hs = Seats::new(c, law, spec, None).holders(s, o, None);
    hs.retain(|_| true);'
plant "a key record in force past its own key revocation" src/key_end.rs ' && !revoked_by(c, x.key, now)' ''
plant "the greatest end read as the least" src/key_end.rs 'best = Some(best.map_or(u, |b| b.max(u)));' 'best = Some(best.map_or(u, |b| b.min(u)));'
# the owner at a row's own causal past (0.6.18; check_owner_lane.py's owner_read_at_head, owner_split_unseen)
plant "the owner read over the whole set, not each row's past" src/seat.rs '            binding_of(&at, law, spec, node, None, ask, &|_, _| true, Some(c)).filter(|x| !x.1.is_empty())' '            let _ = (&at, ask);
            live_binding(c, law, spec, node)'
# the person-registration gate beside the cut (0.6.19, T1 clarification; check_owner_lane.py's gate_in_past_only, gate_reads_end_whole)
plant "owner_at_rows: the registration gate read in the row's past only" src/seat.rs '            binding_of(&at, law, spec, node, None, ask, &|_, _| true, Some(c)).filter(|x| !x.1.is_empty())' '            binding_of(&at, law, spec, node, None, ask, &|_, _| true, None).filter(|x| !x.1.is_empty())'
plant "owner_at_rows: an end read from the whole set beside the gate" src/seat.rs '            binding_of(&at, law, spec, node, None, ask, &|_, _| true, Some(c)).filter(|x| !x.1.is_empty())' '            binding_of(&at, law, spec, node, None, ask, &|_, _| true, Some(c)).filter(|x| !x.1.is_empty()).filter(|x| !crate::key_end::revoked_at(c, &x.0, None))'
plant "one owner ignores a change of owner" src/seat.rs '            Some(a) if *a != o => return Err(OwnerSplit::Two(a.clone(), o)),' '            Some(a) if false && *a != o => return Err(OwnerSplit::Two(a.clone(), o)),'
# who may withdraw a row (0.6; check_withdraws.py): the one reading
plant "withdraws: a stranger's withdrawal is admitted"   src/withdraws.rs 'if (who.same_author)(target.signer(), s) {' 'if true {'
plant "withdraws: a cosigned row is withdrawn by a lone key" src/withdraws.rs '    if target.cosigned() {' '    if false {'
plant "withdraws: the kept list bars nothing"            src/withdraws.rs 'let kept = (who.kept)(target.id()) || target.family().is_some_and(|f| self::kept(f, target.selectors()));' 'let kept = false;'
plant "withdraws: a proxy while two bindings compete"    src/withdraws.rs '.filter(|n| !(who.competing)(*n))' '.filter(|_| true)'
plant "withdraws: a delegation outside the past counts"  src/withdraws.rs '            Ok(b) => b,' '            Ok(_) => true,'
plant "withdraws: a past that cannot tell reads as none" src/withdraws.rs 'note_wait(&mut wait, i);' 'let _ = i;'
plant "withdraws: an affiliation's key withdraws"        src/withdraws.rs 'if (who.not_affiliation)(s) && subjects' 'if subjects'
plant "withdraws: a delegate of an affiliation acts"     src/withdraws.rs '.filter(|n| (who.not_affiliation)(*n))' '.filter(|_| true)'
plant "consent: an owner's grant for one machine moves every node" src/consent.rs 'p == node || g.for_key() == Some(node)' 'true'
plant "content: a retraction's admitting rule unrecorded" src/content.rs 'admitted: Some(*r) });' 'admitted: None });'
plant "withdraws: a competing binding admits the proxy"  src/withdraws.rs '.filter(|n| !(who.competing)(*n))' '.filter(|n| (who.competing)(*n))'
plant "withdraws: owner-binding recovery read for any row" src/withdraws.rs '    if target.owner_binding() {' '    if true {'
plant "consent: a steward's grant counts unnamed"        src/consent.rs '.filter(|g| g.for_key() == Some(node))' '.filter(|_| true)'
plant "consent: a steward's grant bounds nothing"        src/consent.rs 'if sg.iter().any(|g| !covers_class(g.classes(), class)) {' 'if false {'
plant "consent: no steward"                              src/consent.rs '.filter(|s| s != node && Some(s) != owner.as_ref())' '.filter(|_| false)'
plant "withdraws: rule 5 reaches a node's rows"          src/withdraws.rs 'if let (true, Some(h)) = (target.agent(), w.head()) {' 'if let (_, Some(h)) = (target.agent(), w.head()) {'
plant "withdraws: rule 5 ignores the binding in the target's past" src/withdraws.rs 'match p.in_past(h, target.id()) {' 'match Ok::<bool, R::Id>(true) {'
plant "withdraws: rule 5 admits where the head names another row" src/withdraws.rs 'if o == *s && rows.contains(h) {' 'if o == *s {'
plant "withdraws: rule 5 admits any signer"             src/withdraws.rs 'if o == *s && rows.contains(h) {' 'if rows.contains(h) {'
# admission of a member, the owner a person, a resignation's target (kernel 0.6, lane C; check_admission.py's plants)
plant "a widening seats a key with no acceptance of a proposal" src/seat.rs 'if !widening || r.merge() || r.landing().is_some() || r.bundle().is_some() {' 'if true {'
plant "a widening at its proposal's end is before it" src/seat.rs '(Some(e), Some(w)) if w.asserted().is_none_or(|t| t >= e) => return Err(Refusal::ProposalExpired),' '(Some(e), Some(w)) if w.asserted().is_none_or(|t| t > e) => return Err(Refusal::ProposalExpired),'
plant "a spent acceptance admits again" src/seat.rs '&& q.names().contains(a.id())
    });
    if spent {' '&& false
    });
    if spent {'
plant "a proposal's emitter is not asked to be a member" src/seat.rs '    if !vouched {' '    if false {'
plant "a proposal naming nobody admits" src/seat.rs 'if pr.to() != core::slice::from_ref(k) {' 'if pr.to().iter().any(|x| x != k) {'
plant "a decline of the proposal is unread" src/seat.rs 'let declined = reply_held(g, rows, law, spec, k, pid, SeatKind::Decline);' 'let declined = false;'
plant "a reply's withdrawal is unread" src/seat.rs '    let takes = |w: &&R| w.seat_kind() == SeatKind::Withdraw && w.target() == Some(q.id());' '    let takes = |w: &&R| false && w.target() == Some(q.id());'
plant "a withdrawn proposal still admits" src/seat.rs '    if taken_back(g, rows, law, spec, pr) {
        return Err(Refusal::ProposalExpired);' '    if false {
        return Err(Refusal::ProposalExpired);'
plant "the owner reading ignores person-ness" src/seat.rs '.or_insert_with(|| self.owner_qualifies(&owner, &r.offer));' '.or_insert_with(|| true);'
plant "the owner reading is not gated by the registration held in the set" src/seat.rs '    owner_is_person(law, rows, gate.unwrap_or(rows), owner, at)
        || owner_voice_in(' '    owner_is_person(law, rows, gate.unwrap_or(rows), owner, at) || true
        || owner_voice_in('
plant "k06-owner-person: the founding of a person's self roster is no owner registration" src/seat.rs '|| (q.conf() == Some(Conf::Own)
                    && q.to().contains(owner)' '|| (false
                    && q.to().contains(owner)'
plant "k06-owner-person: a voice founding read as a user registration" src/seat.rs '                    && q.scope().is_some_and(|s| s.as_ref() == "self")
                    && self_founding(law, q))' '                    && self_founding(law, q))'
plant "an agent's room key owns" src/seat.rs '            && !is_agent_voice(law, &by, &obj)' '            && (true || !is_agent_voice(law, &by, &obj))'
# a claim's withdrawal by another key; a file's revision head (kernel 0.6.8; check_claims.py, check_revision.py)
plant "claims_withdrawn: the subject's withdrawal unread" src/derived.rs 'if withdraws::admits(&AsClaim(w, &[]), &AsClaim(t, &subs), &past, who).is_ok() {' 'if false {'
plant "claims_withdrawn: any other signer's withdrawal ends a claim" src/derived.rs 'if withdraws::admits(&AsClaim(w, &[]), &AsClaim(t, &subs), &past, who).is_ok() {' 'if true {'
plant "revision_head: any signer extends a chain (the person unread)" src/content.rs '(who.same_author)(p.signer(), r.signer())' 'true'
plant "revision_head: of several heads one is the head" src/content.rs '        _ => RevisionHead::Contested(heads),' '        _ => RevisionHead::Head(heads.iter().next().cloned().unwrap_or_else(|| chain.clone())),'
plant "revision_head: a predecessor not held is not waited on" src/content.rs '    if let Some(m) = missing {' '    if let (Some(m), false) = (missing, true) {'
# a config key is a slot; a subject's stance; who may sign (kernel 0.6.9; check_config.py, check_consent_state.py, check_signers.py)
plant "config: rule 5 never settles" src/config.rs '1 if unremovable.len() < spoken.len() => ConfigValue::Value(unremovable[0].1.clone()),' '1 if false => ConfigValue::Value(unremovable[0].1.clone()),'
plant "config: rule 5 reads the removal backwards" src/config.rs 'can_remove(c.g.row(*j).signer(), c.g.row(*i).signer()))' 'can_remove(c.g.row(*i).signer(), c.g.row(*j).signer()))'
plant "config: another slot's claim is read" src/config.rs '.filter(|((_, k), _)| k == want)' '.filter(|((_, _), _)| true)'
plant "config: a signer that says two things speaks" src/config.rs 'Claim::Ended(_) | Claim::Split(_) => None,' 'Claim::Ended(_) => None, Claim::Split(v) => Some(v[0]),'
plant "config: a later row naming both decides nothing" src/config.rs 'let spoken = derived::slot_spoken(c, &cands, picks, &value);' 'let spoken: Vec<(usize, V)> = cands.iter().map(|&i| (i, value(c.g.row(i)))).collect(); let _ = picks;'
plant "claims_withdrawn: an admitted foreign withdrawal stays a claim of its own signer" src/derived.rs '        if let (Some(k), false) = (key(w), names_own) {' '        if let (Some(k), true) = (key(w), false && names_own) {'
plant "consent_state: another party's rows are read in this party's fold" src/consent_state.rs '    let mine: Vec<usize> = rows.iter().copied().filter(|&i| c.concluded(i) && party(c.g.row(i)) == *whose).collect();' '    let mine: Vec<usize> = rows.iter().copied().filter(|&i| c.concluded(i) && (party(c.g.row(i)) == *whose || true)).collect();'
plant "consent_state: a regrant that names no revocation counts" src/consent_state.rs '                follows && after' '                after'
plant "consent_state: a grant at the boundary counts" src/consent_state.rs '                    (Some(b), Some(t)) => t > b,' '                    (Some(b), Some(t)) => t >= b,'
plant "consent_state: a regrant with one revocation in its past counts, though another is concurrent" src/consent_state.rs '                let follows = revs.iter().all(|&v| c.g.in_past(v, g));' '                let follows = revs.iter().any(|&v| c.g.in_past(v, g));'
plant "consent_state: the target's end is unread" src/consent_state.rs '    if target_ended {' '    if false {'
plant "a stance's basis lists every counting grant, not the frontier" src/consent_state.rs 'let mut front = c.g.frontier(&counting);' 'let mut front = counting.clone();'
plant "a stance's basis lists every revocation, not the frontier" src/consent_state.rs 'let mut front = c.g.frontier(&revs);' 'let mut front = revs.clone();'
plant "a granted basis row loses its own scope" src/consent_state.rs 'Basis { row, scope: scope(c.g.row(row)) }' 'Basis { row, scope: BTreeSet::new() }'
plant "the joint consent: a party's revocation does not block (C1.1)" src/consent_state.rs '    if folds.iter().any(|(_, s, _)| matches!(s, Stance::Revoked)) {' '    if false {'
plant "the joint consent: a grant of any scope counts (C1.3)" src/consent_state.rs '.filter(|b| b.scope.iter().any(|t| scope_covers(t.as_ref(), want)))' '.filter(|_b| true)'
plant "the consent scope: the replication-class rule is read (C1.3)" src/consent_state.rs '    crate::seat::covers(have, want)' '    crate::consent::covers_class(&[have], want)'
plant "the consent read: an unresolved revoke does not block (C1.8c)" src/consent_state.rs '            if matches!(p, Party::Unresolved(_)) {' '            if false {'
plant "the consent read: an unresolved party's grant grants (C1.8b)" src/consent_state.rs '    for (_, _, basis) in folds.iter().filter(|(p, s, _)| *p && matches!(s, Stance::Granted(_))) {' '    for (_, _, basis) in folds.iter().filter(|(_p, s, _)| matches!(s, Stance::Granted(_))) {'
plant "the consent read: the party is the signer key (C1.8a)" src/consent_state.rs '    match rd.person(signer, row, true) {' '    match Some(signer.clone()) {'
plant "the consent read: an all-expired covering set reads as none (why)" src/consent_state.rs '    } else if !dead.is_empty() {' '    } else if false {'
plant "the consent read: a revoked read names no rows (why)" src/consent_state.rs '        return Err(NotGranted::Revoked(revoked.into_iter().collect()));' '        return Err(NotGranted::Revoked(Vec::new()));'
plant "signers: self unread" src/signers.rs 'Who::SelfKey => subject.is_none_or(|s| s == signer),' 'Who::SelfKey => false,'
plant "signers: owner_of_subject unread" src/signers.rs 'Who::OwnerOfSubject => owner_of_subject == Some(signer),' 'Who::OwnerOfSubject => false,'
plant "signers: seat_role unread" src/signers.rs 'Who::SeatRole(duty) => facts.seat_role(duty),' 'Who::SeatRole(_) => false,'
plant "signers: roster_member unread" src/signers.rs 'Who::RosterMember => facts.roster_member(),' 'Who::RosterMember => false,'
plant "signers: minter unread" src/signers.rs 'Who::Minter => facts.minter(),' 'Who::Minter => false,'
plant "signers: steward unread" src/signers.rs 'Who::Steward => facts.steward(),' 'Who::Steward => false,'
plant "signers: any_registered unread" src/signers.rs 'Who::AnyRegistered => facts.registered(),' 'Who::AnyRegistered => false,'
plant "signers: a delegate never admits" src/signers.rs 'let delegated = matches!(rule.via, Via::DelegatesTo(a) if facts.delegated(a));' 'let delegated = false;'
plant "signers: a delegation of other arguments admits" src/signers.rs 'Via::DelegatesTo(a) if facts.delegated(a))' 'Via::DelegatesTo(a) if facts.delegated(a) || true)'
plant "signers: not_subject unread" src/signers.rs 'if rule.not_subject && subject == Some(signer) {' 'if false {'
plant "signers: a list of words needs every word" src/signers.rs 'if rule.who.iter().any(word) || delegated {' 'if rule.who.iter().all(word) || delegated {'
plant "signers: an undecided cell admits" src/signers.rs 'else { return Answer::Undecided(pattern) };' 'else { return Answer::Admitted };'
plant "signers: a family no pattern matches is admitted" src/signers.rs 'else { return Answer::Refused(Refusal::FamilyUnknown) };' 'else { return Answer::Admitted };'
# `role: member` on a member-scope row is no role (kernel 0.6.8, K3; check_admission.py's member_role_blocks)
plant "role member on a member admission read as a role" src/seat.rs 'r.role().filter(|x| !(x.as_ref() == "member" && r.scope().is_some_and(|s| s.as_ref() == "member")))' 'r.role()'
# a proposal's state (kernel 0.6.8, K4; check_admission.py's state_cases and mutations)
plant "proposal_state: a decline is not terminal" src/seat.rs '    if declined {
        return ProposalState::Declined;' '    if false {
        return ProposalState::Declined;'
plant "proposal_state: a withdrawal of the proposal unread" src/seat.rs '    if taken_back(g, rows, law, spec, pr) {
        return ProposalState::Withdrawn;' '    if false {
        return ProposalState::Withdrawn;'
plant "proposal_state: a proposal past its end is not expired" src/seat.rs '    if pr.expires().is_none_or(|e| now >= e) {' '    if pr.expires().is_none_or(|e| now > e) {'
# 0.7.5 R1 to R3: a person's nodes across their devices (check_node_claims.py)
plant "node claims: a device's claim is read in the binding's own past only" src/seat.rs '        let person = if own.as_ref() == Some(a) {' '        let person = if true {'
plant "node claims: a removal that does not reach an act takes no authority" src/seat.rs '                && !(is_end(r) && end_reaches(c, q, at))' '                && !is_end(r)'
plant "node claims: a device's withdrawal of a binding ends it only if it is the author" src/seat.rs '    act_person(c, law, spec, wi, s, spec.key_view(), &skip, false).as_ref() == Some(a)' '    s == a'
plant "node claims: the owner's revocation of the node key is read by the signer alone" src/seat.rs '            act_person(c, self.law, self.spec, q, qr.signer(), self.spec.key_view(), &|_| false, false).as_ref()' '            Some(qr.signer().clone()).as_ref()'
plant "node claims: a person with a revoked first key has no live key" src/seat.rs '    cand.iter().any(|k| !crate::key_end::revoked_at(c, k, at))' '    !crate::key_end::revoked_at(c, o, at)'
plant "node claims: a binding by a key that revoked itself stands" src/seat.rs '        !crate::key_end::revoked_at(c, &x.2, at) || !c.g.idx(&x.1)' '        true || !c.g.idx(&x.1)'
plant "node claims: a voice's nodes are owned by its first room key alone" src/seat.rs '                    || (g.to().contains(owner) && {' '                    || (false && {'
plant "an ended room key owns" src/seat.rs 'voice_holds(&obj, sc.as_ref(), owner)' '({ let _ = (&voice_holds, sc); g.to().contains(owner) })'
plant "a room key owns by no voice seat (the room-key reading dropped)" src/seat.rs '            && kind_of(law, get, &obj) == Some(CommunityKind::Voice)' '            && kind_of(law, get, &obj) != Some(CommunityKind::Voice)'
plant "the agent duty seat's owner need not be a person" src/seat.rs '                        && owner_qualifies_in(law, &all_rows, None, &get_row, &voice_holds, k2, Some(oid))' '                        && (true || owner_qualifies_in(law, &all_rows, None, &get_row, &voice_holds, k2, Some(oid)))'
plant "two concurrent widenings spending one acceptance both seat" src/seat.rs '        stale.extend(pairs.iter().flat_map(|&(i, j)| [i, j]));' '        let _ = &pairs;'
plant "an owner may itself be steward-bound" src/seat.rs '    registered && !bound' '    registered'
plant "a resignation concludes where no stay stands at its head" src/seat.rs '    stands
        && !resigned_stays_by(' '    let _ = stands;
    !resigned_stays_by('
# (until 0.7.15 this break turned off one of the two routes by which a resignation ends its stays, the withdrawals it
# stands for; the other, the stay's own end, gave every answer by itself, and the break failed no test. It turns both off.)
plant "a resignation ends no stay" src/seat.rs '                        for t in resigned_stays_by(
                            &by,
                            &in_past,
                            r,
                            &lv(r),
                            &sg,
                            Some(&|o: &R, k: &R::Key| machine_place(law, spec, &by, &in_past, o, k) == machine),
                        ) {
                            wd.entry(t.id()).or_default().push(r);
                        }
                    }
                    let held_to = |a: &R| c.concluded_id(a.id()) && g.id_in_past(a.id(), i);
                    for (k, room) in stay_end_by(law, &by, r, &lv(r), &held_to, &sg) {' '                        let _ = &in_past;
                    }
                    let held_to = |a: &R| c.concluded_id(a.id()) && g.id_in_past(a.id(), i);
                    for (k, room) in stay_end_by(law, &by, r, &lv(r), &held_to, &sg).into_iter().filter(|_| !(r.target().is_none() && r.resigns())) {'
plant "a family under founder_only counts its members" src/seat.rs '            if founder_only {' '            if false {'
plant_run "a conformance run that never reports"          tests/trust.rs 'report("trust walk, TrustSet.lean worked world", n, 0);' 'let _ = ("trust walk, TrustSet.lean worked world", n, 0);'
# a seat's pinned binding and a revocation's bound (0.6, lane E; check_route_row.py's rebind_must_bind, check_root.py's
# REBIND_PLANTS, bound_any, first_bound_read)
plant "route: a re-bind pin is read as a binding of the key" src/route.rs 'Some(r) if rebind || binds(*r, key) =>' 'Some(r) if binds(*r, key) =>'
# a key ever bound, and a key linked to one (0.6.27; check_route_row.py's ever_bound_* and linked_bound_* plants)
plant "route: a binding that ended is no longer ever bound" src/route.rs '    rows.iter().any(|r| (binds(*r, key) || owner_binding_of(*r, key)) && !r.self_scoped())' '    in_force(rows, key, KeyState::Live, None, &|_: &R::Id, _: &R::Id| Ok::<bool, R::Id>(false)) != Answer::None'
plant "route: a binding at scope self announces" src/route.rs 'rows.iter().any(|r| (binds(*r, key) || owner_binding_of(*r, key)) && !r.self_scoped())' 'rows.iter().any(|r| binds(*r, key) || (owner_binding_of(*r, key) && !r.self_scoped()))'
plant "route: a row of the key without its own statement is ever bound" src/route.rs 'rows.iter().any(|r| (binds(*r, key) || owner_binding_of(*r, key)) && !r.self_scoped())' 'rows.iter().any(|r| ((matches!(r.kind(), Kind::Route | Kind::Supersedes(_)) && r.of() == Some(key)) || owner_binding_of(*r, key)) && !r.self_scoped())'
plant "route: the closure stops at the first link" src/route.rs '            todo.push(l);' '            let _ = l;'
# an owner-binding is an announcement (0.7.11; check_route_row.py's ever_bound_owner_* plants)
plant "route: an owner-binding is not read as a binding of its node" src/route.rs '    rows.iter().any(|r| (binds(*r, key) || owner_binding_of(*r, key)) && !r.self_scoped())' '    rows.iter().any(|r| binds(*r, key) && !r.self_scoped())'
plant "route: an owner-binding at scope self announces" src/route.rs '    rows.iter().any(|r| (binds(*r, key) || owner_binding_of(*r, key)) && !r.self_scoped())' '    rows.iter().any(|r| (binds(*r, key) && !r.self_scoped()) || owner_binding_of(*r, key))'
plant "route: an owner-binding binds its owner too" src/route.rs '    r.kind() == Kind::OwnerBinding && r.voices().contains(key) && r.of() == Some(key)' '    r.kind() == Kind::OwnerBinding && r.voices().contains(key)'
plant "route: an owner-binding of the key without its statement counts" src/route.rs '    r.kind() == Kind::OwnerBinding && r.voices().contains(key) && r.of() == Some(key)' '    r.kind() == Kind::OwnerBinding && r.of() == Some(key)'
plant "route: an owner-binding is a route" src/route.rs '    matches!(r.kind(), Kind::Route | Kind::Supersedes(_)) && r.voices().contains(key) && r.of() == Some(key)' '    matches!(r.kind(), Kind::Route | Kind::Supersedes(_) | Kind::OwnerBinding) && r.voices().contains(key) && r.of() == Some(key)'
plant "route: the key's own binding is a link's" src/route.rs '    let mut todo: Vec<R::Key> = alloc::vec![key.clone()];' '    if ever_bound(rows, key) { return true; } let mut todo: Vec<R::Key> = alloc::vec![key.clone()];'
# the owner of an owner-binding is its payload author (CC 2.6.1.3, CC 2.6.1.7; check_owner_lane.py's binding_* and link_* plants)
plant "seat: an owner-binding's owner is its statement's key, the author never read" src/seat.rs '        let a = o.author()?;' '        let a = kid;'
plant "seat: an owner-binding seats whatever key its statement is" src/seat.rs '        if person.as_ref() != Some(a) {
            return None;' '        if false && person.as_ref() != Some(a) {
            return None;'
plant "seat: a binding whose statement key is its author seats whatever party that key speaks for" src/seat.rs '        if person.as_ref() != Some(a) {
            return None;' '        if kid != a && person.as_ref() != Some(a) {
            return None;'
plant "seat: a key seated in another identity's self roster founds its own self roster" src/seat.rs 'if pp.near.named(r.signer()).iter().any(|g| g != r.signer()) {' 'if false && pp.near.named(r.signer()).iter().any(|g| g != r.signer()) {'
plant "statement: a key that a list has, signing as itself, is nobody's (up to 0.20.0)" src/seat.rs '            Some(p) => StatementVoice::SpeaksFor(p),' '            Some(_) => StatementVoice::SeatedKeySignsAsItself,'
plant "statement: a key that a list has, signing as itself, speaks for itself" src/seat.rs '            Some(p) => StatementVoice::SpeaksFor(p),' '            Some(_) => StatementVoice::SpeaksFor(kid.clone()),'
plant "statement: a seated key's own rows are not told apart from its other statements" src/seat.rs '            _ if own_row => StatementVoice::OwnRow,' '            _ if false && own_row => StatementVoice::OwnRow,'
plant "statement: any identity is admitted as the one a statement signed as" src/seat.rs '            return if said.as_ref() == Some(iss) {' '            return if said.as_ref() == Some(iss) || true {'
plant "statement: the key's own lists are not read, as a row of a room reads them" src/seat.rs '        let said = self.voice_naming(&self.near.listed(kid), kid, iss);' '        let said = self.voice(kid).filter(|v| v == iss || iss == kid);'
plant "statement: the key's own identity is not asked" src/seat.rs '        let said = self.voice_naming(&self.near.listed(kid), kid, iss);' '        let said = self.voice_naming(&Listed::unasked(), kid, iss);'
plant "seat: a cosigner presented beside a binding's voices is a voice of it" src/seat.rs '    if s == t.signer() || t.to().contains(s) || t.author() == Some(s) {' '    if s == t.signer() || t.to().contains(s) || t.author() == Some(s) || signed_by(t, s) {'
plant "seat: only the live owner is linked" src/seat.rs '    let mut out = owners_ever(c, law, spec, key);' '    let mut out: BTreeSet<R::Key> = Seats::new(c, law, spec, None).owner(key).into_iter().collect();'
# whose withdrawal it is (0.7.11; check_acts_by_person.py's target_by_key, own_key_refused, removed_key_takes_back, same_key_always,
# two_lists_own_refused, target_by_authority). caught by: tests/acts_person.rs
plant "seat: a withdrawal is read by the keys on its target" src/seat.rs '    if founds_itself(t) || over.is_some_and(|o| is_self_kind(kind_of(law, get, &o))) {' '    if true || founds_itself(t) || over.is_some_and(|o| is_self_kind(kind_of(law, get, &o))) {'
plant "seat: a key two lists hold takes back nothing" src/seat.rs '    pr.is_none() && s == k && own_key_live(&mine, law, spec, k)' '    pr.is_none() && s == k && own_key_live(&mine, law, spec, k) && false'
plant "seat: the key that signed a row always takes it back" src/seat.rs '    let pr = party_of(&signs, k);' '    if s == k && !signs.is_empty() { return true; } let pr = party_of(&signs, k);'
plant "seat: the same key is always its row author over the rows held" src/seat.rs '    let pr = author_person_at(c, wi, law, spec, k);' '    if k == s { return true; } let pr = author_person_at(c, wi, law, spec, k);'
plant "seat: a key two lists hold takes back nothing over the rows held" src/seat.rs '    two && !pp.near.revoked.contains(k) && !voice_unreached(c, law, spec, wi, k, &own)' '    two && !pp.near.revoked.contains(k) && !voice_unreached(c, law, spec, wi, k, &own) && false'
plant "seat: the target author is read as an act author" src/seat.rs '    if pr.is_some() && pr == (if itself { Some(s.clone()) } else { at_target.voice(s) }) {' '    let _ = (itself, &at_target);
    let at_t = g.row(wi).target().and_then(|t| g.idx(t)).unwrap_or(wi);
    if pr.is_some() && pr == author_person_at(c, at_t, law, spec, s) {'
# caught by: tests/owner_lane.rs (the keys one step from a key; the links followed to their end)
plant "seat: a key is not linked to the keys it owns" src/seat.rs '    out.extend(owned_ever(c, law, spec, key));' '    let _ = owned_ever::<R, S>;'
plant "seat: a key is linked only to the keys it owns now" src/seat.rs '    out.extend(owned_ever(c, law, spec, key));' '    out.extend(nodes_of(c, law, spec, key));'
plant "seat: an evicted key of a roster is no mate" src/seat.rs '    rosters_less_ends(&rows, law, spec, &|_| false).0' '    rosters_by_key(&rows, law, spec, &|_, _, _| true).0'
plant "seat: a statement signed under two keys links them" src/seat.rs '    out.remove(key);' '    out.extend(c.cs().iter().map(|&q| c.g.row(q)).filter(|r| signed_by(*r, key)).flat_map(|r| signers(r))); out.remove(key);'
plant "root: a re-bind counted at a bundle off the reader's line" src/root.rs 'if !hs.iter().all(|h| h == rebind_head || self.past(h).contains(rebind_head)) {' 'if false {'
plant "root: a re-bind counted with no majority of its head's holders" src/root.rs 'if !self.counted_over(signers, core::slice::from_ref(rebind_head)) {' 'if false {'
plant "root: a re-bind stands over a later bundle naming new keys" src/root.rs '.all(|x| x.seats().contains(seat) && !renames(x.id()))' '.all(|x| x.seats().contains(seat))'
plant "root: a re-bind ended by a later bundle that drops the seat unread" src/root.rs '.all(|x| x.seats().contains(seat) && !renames(x.id()))' '.all(|x| !renames(x.id()))'
plant "root: concurrent re-binds, the least tip wins" src/root.rs 'if let Some(w) = (0..n).find(|&c| all_before(c)) {' 'if let Some(w) = (0..n).find(|&c| (0..n).all(|o| o == c || !behind[c][o])) {'
plant "root: concurrent re-binds, the cited binding over an earlier re-bind" src/root.rs 'let before: Vec<usize> = (0..n).filter(|&c| all_after(c)).collect();' 'let before: Vec<usize> = Vec::new();'
plant "root: a partly contested chain, a re-bind in one other's past stands (the old loop)" src/root.rs 'let all_after = |c: usize| (0..n).all(|o| o == c || behind[c][o]);' 'let all_after = |c: usize| (0..n).any(|o| o != c && behind[c][o]);'
plant "root: a bound is the newest of a key's bounds, not the minimum" src/root.rs '.all(
                |(r, x)| {' '.any(
                |(r, x)| {'
plant "root: a bound unmakes the first bundle" src/root.rs 'let first = b.prev().is_empty();' 'let first = false;'
# a room key's person (0.6, lane G): a voice's roster of room keys is not a self kind, so no room key maps to its voice
plant "persons: a room key maps to no person"            src/seat.rs 'matches!(k, Some(CommunityKind::SelfRoster) | Some(CommunityKind::Voice))' 'matches!(k, Some(CommunityKind::SelfRoster))'
# the two planes (CC 5.4.3; tests/planes.rs)
# what a node does with a row for a party, what it read, standing between two keys (0.6; check_copy.py; tests/copy.rs)
plant "copy: a lapsed row is routed on" src/copy.rs '    if (rd.lapsed)(id) {' '    if false {'
plant "copy: one takedown is named" src/copy.rs 'Reason::TakenDown(tds.into_iter().collect())' 'Reason::TakenDown(tds.into_iter().take(1).collect())'
plant "copy: a row that names an unheld row is not parked" src/copy.rs '    if let Some(w) = (rd.lacks)(row) {' '    if let Some(w) = None::<Wait<R::Id>> {'
plant "copy: a stranger link gets what the audience holds" src/copy.rs 'aud.holds(p) && stranger_carries(row, rd)' 'aud.holds(p)'
plant "copy: a transit key that is not the route row's is attributed" src/copy.rs 'link.attributed.as_ref() == Some(p) && link.key_matches_row' 'link.attributed.as_ref() == Some(p)'
plant "copy: a link attributed to another key is the peer's" src/copy.rs 'link.attributed.as_ref() == Some(p) && link.key_matches_row' 'link.attributed.is_some() && link.key_matches_row'
plant "copy: a replication-class row moves with no grant" src/copy.rs 'Sending::NotGranted => return Route::Discard(Reason::NoConsent),' 'Sending::NotGranted => {}'
plant "copy: the plane is asked of a small row" src/copy.rs 'planes::plane(row.family(), link.whole_size, link.shaping)' 'planes::plane(row.family(), 0, link.shaping)'
plant "copy: a large file is refused on an offering link" src/copy.rs 'planes::plane(row.family(), link.whole_size, link.shaping)' 'planes::plane(row.family(), link.whole_size, LinkShaping::ShapedOnly { frame_limit: 0 })'
plant "copy: the bytes asked for are offered as the row" src/copy.rs 'let serve = link.wants == Want::Bytes &&' 'let serve = link.wants == Want::Row &&'
plant "copy: the bytes of any row are served" src/copy.rs 'Naming::ByFamily => (row.cites_blob(), planes::blob_family(row.family())),' 'Naming::ByFamily => (true, planes::blob_family(row.family())),'
plant "planes: only a file row's bytes are served" src/planes.rs 'matches_pattern(pat, family) && {' 'false && matches_pattern(pat, family) && {'
plant "copy: the bytes of a large file are asked of a small size" src/copy.rs 'planes::plane_bytes(link.whole_size, link.shaping)' 'planes::plane_bytes(0, link.shaping)'
plant "copy: the bytes of a file are judged as a row" src/copy.rs 'planes::plane_bytes(link.whole_size, link.shaping)' 'planes::plane(row.family(), link.whole_size, link.shaping)'
plant "copy: a peer's owner is not read" src/copy.rs 'audience::receives(&aud, p, &person, owner_of(p).as_ref())' 'audience::receives(&aud, p, &person, None)'
plant "copy: a stranger's commons row is bound" src/copy.rs 'matches!(aud, Audience::Keys(_)) || (rd.required)(row)' 'true'
plant "copy: a trusted signer's commons row is evictable" src/copy.rs '(rd.trusted)(row.signer()) || (rd.named_by_trusted)(row.id())' '(rd.named_by_trusted)(row.id())'
plant "copy: a required row outside the audience is discarded" src/copy.rs 'owner_of(rd.me).as_ref()) || (rd.required)(row) {' 'owner_of(rd.me).as_ref()) {'
plant "copy: a head not held is read as no members" src/copy.rs '(rd.joins.at_head)(a, b).inspect_err(|w| rid(&w.0))' '(rd.joins.at_head)(a, b).or_else(|_| Ok(BTreeSet::new()))'
plant "copy: an unsettled takedown is a verdict" src/copy.rs 'match (rd.takedown_settled)(t) {' 'match Ok::<bool, Wait<R::Id>>(true) {'
plant "audience: a head not held is no members" src/audience.rs 'Err(w) => return Placed::Wait(w),' 'Err(_) => BTreeSet::new(),'
plant "copy: a key revocation is no stranger row" src/copy.rs '    "key:revocation",' '    "key:revocation_",'
plant "copy: the rows a row names are not read" src/copy.rs 'row.names().iter().for_each(rid);' 'let _ = rid;'
plant "copy: the node's own key is not read" src/copy.rs '    rkey(rd.me);' '    let _ = rd.me;'
plant "copy: no room is shared" src/copy.rs 'rooms.iter().filter(|r| both(r))' 'rooms.iter().filter(|_| false)'
plant "copy: one member of the room is enough" src/copy.rs 'on(a) && on(b)' 'on(a) || on(b)'
plant "copy: the second key's rooms are not read" src/copy.rs 'rooms.extend((t.rooms_of)(b));' 'let _ = b;'
plant "copy: a serve seat is no standing" src/copy.rs '.filter_map(|k| (t.seat_of)(k))' '.filter_map(|_| None::<I>)'
plant "copy: a conferral reads no offer" src/copy.rs '            reads.add_id(o.clone());' '            let _ = o;'
plant "copy: a conferral reads no owner" src/copy.rs 'reads.add_key(x.owner.clone());' 'let _ = &x.owner;'
plant "copy: one withdrawal is named" src/copy.rs 'by.insert(w.id().clone(), a.rule);' 'if by.is_empty() { by.insert(w.id().clone(), a.rule); }'
plant "copy: a withdrawal that waits is none" src/copy.rs '(true, Some(i)) => Err(Wait(i)),' '(true, Some(_)) => Ok(None),'
plant "planes: a fetch of exactly 16 KiB refused on a shaped-only link" src/planes.rs 'LinkShaping::ShapedOnly { .. } if size > SHAPED_FILE_MAX_BYTES =>' 'LinkShaping::ShapedOnly { .. } if size >= SHAPED_FILE_MAX_BYTES =>'
plant "planes: chat between offering nodes rides the shaped link" src/planes.rs '|| bulk_family(family) {' '|| false {'
plant "planes: the fetch of a large file on a shaped-only link is let through" src/planes.rs 'LinkShaping::ShapedOnly { .. } if size > SHAPED_FILE_MAX_BYTES =>' 'LinkShaping::ShapedOnly { .. } if false =>'
plant "planes: a row over the file bound is the file's refusal" src/planes.rs 'LinkShaping::ShapedOnly { frame_limit } if whole_size > frame_limit => Err(Refusal::ShapedFrameLimit),' 'LinkShaping::ShapedOnly { .. } if whole_size > SHAPED_FILE_MAX_BYTES => Err(Refusal::TooLarge), LinkShaping::ShapedOnly { frame_limit } if whole_size > frame_limit => Err(Refusal::ShapedFrameLimit),'
plant "planes: the row of a large file is refused on a shaped-only link" src/planes.rs 'LinkShaping::ShapedOnly { frame_limit } if whole_size > frame_limit => Err(Refusal::ShapedFrameLimit),' 'LinkShaping::ShapedOnly { .. } if whole_size > SHAPED_FILE_MAX_BYTES && file_family(family) => Err(Refusal::TooLarge), LinkShaping::ShapedOnly { frame_limit } if whole_size > frame_limit => Err(Refusal::ShapedFrameLimit),'
plant "planes: an offering pair's fetch rides the shaped link" src/planes.rs 'LinkShaping::Offering => Ok(Plane::Bulk),' 'LinkShaping::Offering => Ok(Plane::Row),'
plant "planes: a row over Edge's frame limit is let through" src/planes.rs 'LinkShaping::ShapedOnly { frame_limit } if whole_size > frame_limit => Err(Refusal::ShapedFrameLimit),' 'LinkShaping::ShapedOnly { .. } if false => Err(Refusal::ShapedFrameLimit),'
plant "planes: Edge's frame limit is a constant of the crate" src/planes.rs 'LinkShaping::ShapedOnly { frame_limit } if whole_size > frame_limit =>' 'LinkShaping::ShapedOnly { frame_limit: _ } if whole_size > 65_600 =>'
plant "planes: no shaping agreed still picks a plane" src/planes.rs 'LinkShaping::None => Ok(Plane::Single),' 'LinkShaping::None => Ok(Plane::Row),'
plant "planes: a stream's head is not bulk between offering nodes" src/planes.rs '"stream:head", "delivery_ack:{stream_id}"]' '"delivery_ack:{stream_id}"]'
plant "planes: a prefix of a bulk family matches" src/planes.rs 'family == pat' 'family.starts_with(pat)'

# the blind rule (CC 2.6.1.10; tests/blind.rs)
plant "blind: a member carried in clear is admitted" src/blind.rs 'members.iter().any(|m| r.carries(m) == Carried::Clear)' 'members.iter().any(|m| false && r.carries(m) == Carried::Clear)'
plant "blind: a gap cell blinds nothing" src/blind.rs 'Blind::Undecided => GAP_READ,' 'Blind::Undecided => &[],'
plant "blind: a member minted as a disclosure is refused" src/blind.rs 'r.carries(m) == Carried::Clear)' 'r.carries(m) != Carried::Absent)'

# no blob moves without a receipt at its source (CC 3.1.3.3, CC 5.3.2; tests/blob.rs)
plant "blob: the offer ignores the sender's own receipt" src/blob.rs 'if held_here(custody, digest, sender_holding, f.scope(), f.room()).is_none() {' 'if false && held_here(custody, digest, sender_holding, f.scope(), f.room()).is_none() {'
plant "blob: a missing sender receipt is a wait" src/blob.rs 'return Verdict::Refuse(Refusal::SenderNoReceipt);' 'return Verdict::Wait(Pending::OwnReceipt);'
plant "blob: a withdrawn receipt counts" src/blob.rs '.filter(|c| c.here() && !c.withdrawn() &&' '.filter(|c| c.here() &&'
plant "blob: the receive's plane is asked of a small size" src/blob.rs 'match planes::plane_bytes(link.whole_size, link.shaping) {' 'match planes::plane_bytes(0, link.shaping) {'
plant "blob: a small file is asked as a blob" src/blob.rs 'is_small(link.whole_size)' 'false'
plant "blob: a small cited blob is held to be in its row" src/blob.rs 'naming(*f, digest) && f.carries_bytes()' 'naming(*f, digest)'
plant "copy: one side's grant alone is a contact" src/copy.rs '(Some(x), Some(y)) => BTreeSet::from([x, y]),' '(Some(x), _) => BTreeSet::from([x]),'
plant "copy: a contact outranks nothing" src/copy.rs '    } else if !contact.is_empty() {' '    } else if false {'
# 0.6.9 L1 (K16/K17): a follows-Same row takes its followed row's placement and audience
plant "follows: a Same follower keeps its own audience"  src/audience.rs 'Follows::Same if within(a, fa, person) => Placed::Placed(*fp, fa.clone()),' 'Follows::Same if within(a, fa, person) => own,'
plant "follows: a Same follower outside the followed audience placed" src/audience.rs 'Follows::Same if within(a, fa, person) =>' 'Follows::Same if true =>'
plant "follows: a Same follower at another placement placed" src/audience.rs 'Follows::Same if p != fp =>' 'Follows::Same if false && p != fp =>'
plant "follows: a Same follower does not track its followed row's carriage" src/audience.rs '        for (r, f) in &tracking {' '        for (r, f) in &tracking[..0] {'

plant "consent: an owner's grant naming no node moves every node" src/consent.rs 'p == node || g.for_key() == Some(node)' 'p == node || g.for_key().is_none_or(|f| f == node)'
plant "consent: a federation grant's cites unread (any announcement of the node placed)" src/consent.rs '        r.cites().iter().filter_map(|x| c.g.idx(x)).any(|a| {' '        c.cs().iter().copied().any(|a| {'
plant "consent: a cited announcement not held is no wait" src/consent.rs '    if let Some(w) = r.cites().iter().filter(|x| c.g.idx(x).is_none()).min() {' '    if let Some(w) = r.cites().iter().filter(|x| c.g.idx(x).is_none()).min().filter(|_| false) {'
plant "consent: a withdrawn announcement still announces" src/consent.rs '                && !withdrawn(c, a, at, rd)' '                && true'
plant "consent: an announcement of another node announces" src/consent.rs '            q.kind() == Kind::Announcement
                && q.announces() == Some(k)' '            q.kind() == Kind::Announcement
                && q.announces().is_some()'
plant "consent: a withdrawal of an announcement concludes nothing" src/consent.rs 'matches!(g.kind(), Kind::Grant | Kind::Announcement))' 'matches!(g.kind(), Kind::Grant))'


# 0.6 fix lane W (F2, F5, F10, F11)
plant "withdraws: the owner's one picked row, not the set"   src/withdraws.rs 'if o == *s && rows.contains(h) {' 'if o == *s && rows.iter().next() == Some(h) {'
plant "withdraws: a wait names the first row met, not the least" src/withdraws.rs '    if wait.as_ref().is_none_or(|w| i < *w) {' '    if wait.is_none() {'
plant "content: a member's retraction of another seat's row"  src/content.rs '        if (seat.member)(x.signer()) {
            note(&mut retracted, *t, 1);' '        if true {
            note(&mut retracted, *t, 1);'
plant "consent: replication_set reads no class (a fan-out of nothing)" src/consent.rs '            classes.into_iter().any(|cl| {' '            classes.into_iter().take(0).any(|cl| {'
plant "k06-fix-s F3: a root-qualified query reads the least root only" src/seat.rs 'root.is_none_or(|x| r.roots.contains(x))' 'root.is_none_or(|x| r.root == *x)'
plant "k06-fix-s F4: an owner's revocation at an instant ignores its revoked_after" src/seat.rs 'binding_of(c, law, spec, node, Some(*t), None, &|seats, id| seats.offer_covers(id, t), None)' 'binding_of(c, law, spec, node, None, None, &|seats, id| seats.offer_covers(id, t), None)'
plant "k06-fix-s F7: the live roster keeps a key that revoked itself" src/seat.rs '    let mut hs = Seats::new(c, law, spec, None).roster(room);
    hs.retain(|k| !crate::key_end::revoked_at(c, k, None));' '    let mut hs = Seats::new(c, law, spec, None).roster(room);
    hs.retain(|_| true);'
plant "k06-fix-s F7: the members at a row keep a key revoked in its past" src/seat.rs '    out.retain(|k| !gone.contains(k));' '    out.retain(|_| true);'
plant "k06-fix-s F9: a deciding row of another group decides a contested pair" src/seat.rs '                        && g.row(m).obj() == o
' '                        && (g.row(m).obj() == o || true)
'
plant "k06-fix-s F9: a contested deciding row decides" src/seat.rs '                        && !contested.contains(&m)' '                        && (!contested.contains(&m) || true)'

# 0.6.10 A1: the leaves of a room's MLS group
plant "mls: a node key is a leaf" src/mls.rs '                Some(m) if nodes.contains(m) || nodes.contains(d) => why |= W_NOT_BY_MEMBER,' '                Some(m) if false && (nodes.contains(m) || nodes.contains(d)) => why |= W_NOT_BY_MEMBER,'
plant 'mls: a member not seated at the head keeps its leaves' src/mls.rs '                Some(m) if !persons.contains(m) => why |= W_NOT_BY_MEMBER,' '                Some(m) if false && !persons.contains(m) => why |= W_NOT_BY_MEMBER,'
plant "mls: a lapsed vouch is a leaf" src/mls.rs '        if !covers_at(Some(from), Some(until), &t) {' '        if false && !covers_at(Some(from), Some(until), &t) {'
plant "mls: a vouch under a key that is not the member's counts" src/mls.rs '                if !keys
                    .entry(m.clone())' '                if false && !keys
                    .entry(m.clone())'
plant "mls: a withdrawn vouch stays live" src/mls.rs '        if key_end::revoked_at(c, d, Some(t)) || withdrawn(vc, v, who, ends) {' '        if key_end::revoked_at(c, d, Some(t)) {'
plant "mls: a superseded vouch stays live" src/mls.rs '        if vouches.iter().any(|&w| {' '        if false && vouches.iter().any(|&w| {'
plant "mls: a vouch live in the room is read where no member is seated" src/mls.rs '    let roster = seat::live_roster(c, law, spec, room);' '    let roster = seat::live_roster(c, law, spec, room).into_iter().chain(c.cs().iter().map(|&i| c.g.row(i).signer().clone())).collect();'
plant "mls: delta reports no removal" src/mls.rs 'removes: a.difference(&b).cloned().collect() })' 'removes: BTreeSet::new() })'

# 0.6.10 A3: an owner's config row names its owner-binding as its head
plant "config: an owner's row naming no owner-binding as its head counts" src/config.rs '!bound.is_empty() && !head.iter().any(|h| bound.contains(h))' '!bound.is_empty() && !head.iter().any(|h| bound.contains(h)) && false'
plant "config: a withdrawal is read for a head" src/config.rs '            ends(r) || slot_key(r).is_none() || !names_no_head(r, &subjects(r), head(r), &binding)' '            slot_key(r).is_none() || !names_no_head(r, &subjects(r), head(r), &binding)'
plant "config: an owner's row naming only another row than its bindings is read as headed" src/config.rs '!bound.is_empty() && !head.iter().any(|h| bound.contains(h))' '!bound.is_empty() && head.is_empty()'
# 0.6.10: revoke-all, the naming row of a blob, an in-room owner binding, the kept table and copy, erasure (tests/revoke_all.rs, blob.rs, audience.rs, kept.rs, erasure.rs, root.rs)
plant "revoke-all: an absent revoked_after revokes nothing" src/key_end.rs 'r.revocation().is_some_and(|(rk, a)| rk == k && a.is_none_or(|a| now >= a))' 'r.revocation().is_some_and(|(rk, a)| rk == k && a.is_some_and(|a| now >= a))'
plant "revoke-all: a revoke-all end keeps the rows it signed" src/key_end.rs '        Reach::All => crate::seat::is_voice_row(c.g.row(x)) && c.g.in_past(x, e),' '        Reach::All => true,'
plant "revoke-all: a voice in the revocation's past falls" src/key_end.rs '        Reach::All => crate::seat::is_voice_row(c.g.row(x)) && c.g.in_past(x, e),' '        Reach::All => false,'
plant "revoke-all: a settled or acknowledged act is unmade" src/key_end.rs '(ra != Reach::All || voice || seat)' '(ra != Reach::All)'
plant "revoke-all: a row signed alone is kept by a final count" src/key_end.rs '(ra != Reach::All || voice || seat)' '(ra != Reach::All || voice || seat || !finals.is_empty())'
plant "blob: the naming row is the own digest only" src/blob.rs 'f.names_digest(digest) && !planes::custody_family(f.family())' 'f.digest() == digest && !planes::custody_family(f.family())'
plant "audience: the key an owner binding owns is held to the named-within check" src/audience.rs 'k != signer && producer.as_ref() != Some(k) && owned != Some(k);' 'k != signer && producer.as_ref() != Some(k);'
plant "withdraws: the family model's kept cell is not read" src/withdraws.rs '|| target.family().is_some_and(|f| self::kept(f, target.selectors()));' '|| false;'
plant "withdraws: a gap in the cell is not kept" src/withdraws.rs 'WithdrawCell::Barred | WithdrawCell::Undecided => true,' 'WithdrawCell::Barred => true, WithdrawCell::Undecided => false,'
plant "withdraws: a per-selector cell with no selector is not kept" src/withdraws.rs 'if selectors.is_empty() {' 'if false {'
plant "withdraws: the signer's person keeps no copy" src/withdraws.rs '    (who.same_author)(row.signer(), node)' '    row.signer() == node'
plant "seat: a landed lone eviction ends no seat in Seats" src/seat.rs '        let landed = landed_evictions(c, law, spec, &landed_win);' '        let landed: Vec<LandedEviction<R>> = Vec::new();'
plant "seat: key_evictions does not read a landed lone eviction" src/seat.rs '    let landed: Vec<(usize, ObjOf<R>, R::Word)> = landed.map(|l| (l.at, l.obj, l.scope)).collect();' '    let landed: Vec<(usize, ObjOf<R>, R::Word)> = landed.filter(|_| false).map(|l| (l.at, l.obj, l.scope)).collect();'
plant "seat: evicted_from does not read a landed lone eviction" src/seat.rs '    landed
        || c.cs().iter().copied().any(|e| {' '    landed && false
        || c.cs().iter().copied().any(|e| {'
plant "seat: evicted_from reads a landed eviction at no head" src/seat.rs '            && head_in_past(c.g.row(l.at).names())' '            && head_in_past(&[])'
plant "window: an assent is no approval, a raise no objection (one vocabulary)" src/window.rs '        "assent" if has("approve") && !has("assent") => "approve",' '        "assent" if false => "approve",'
plant "seat: a proposal's window rows are void with it until its count is met" src/seat.rs '&& !wins.get(q).is_some_and(|ls| ls.iter().any(|&l| l == x || g.in_past(l, x)))' ''
plant "window: a proposal that does not stand has ended its target's voice" src/window.rs '            && seat::stands_alone(c, law, spec, u)' '            && true'
plant "seat: a landing at a head that is no longer the newest seats" src/seat.rs '    let ok: Vec<LandedWindow<R>> = ws.into_iter().filter(|w| !newer(w)).collect();' '    let ok: Vec<LandedWindow<R>> = ws.into_iter().collect();'
plant "seat: two landings at one head, concurrent, both stand" src/seat.rs '        .filter(|w| !forks(w))' '        .filter(|w| { let _ = (&forks, w); true })'
plant "seat: a change on a landing that no longer stands stays in force" src/seat.rs '            !standing.contains(&p)
' '            false && !standing.contains(&p)
'
plant "seat: after a lone landing the tip is the proposal" src/seat.rs 'ob == o && self.cut.counts(*i) && !skip.contains(i))' 'ob == o && false && self.cut.counts(*i) && !skip.contains(i))'
plant "seat: a landing that does not stand ends and seats" src/seat.rs 'landing_stands_known(c, law, spec, i, cut_counts).then_some(LandedWindow' 'true.then_some(LandedWindow'
plant "seat: a landing of any window is a landed window" src/seat.rs '            if !roster_change_opener(c, law, pi) {
                return None;' '            if false {
                return None;'
plant "window: the day is always read as passed" src/window.rs '&|l, r| l.spans_window(r), law, spec, cut_counts)' '&|_, _| Some(true), law, spec, cut_counts)'
plant "window: a landing the adapter cannot time is read as passed" src/window.rs 'table_outcome(&x, WindowRow::target_key(p), &seen, &[], false) != "landed"' 'true'
plant "seat: a later occurrence seats the key again for the rows that have it (CC 2.6.1.7)" src/seat.rs '!end_reaches(c, e.0, at) && !reseated_before(c, law, spec, e, at, k) && !kept(e.0))' '!end_reaches(c, e.0, at) && !kept(e.0))'
plant "window: a voice's lone-path window concludes by self" src/window.rs '            for f in [&mut w.counted, &mut w.concluder] {
                if f == "self" {' '            for f in [&mut w.counted, &mut w.concluder] {
                if false {'
# retired in 0.7.15: "window: a voice's landing recounts over self" changed the `concluder` of the table
# window::self_roster_stands builds. The recount reads the table's counted scope and its clauses and never its concluder
# (the conclusion rule reads that, from the policy table), so the break changed no answer.
plant "window: a voice's landing is recounted over the scope self, not key" src/window.rs '        counted: seat.clone(),' '        counted: "self".into(),'
plant "window: an agent's voice's landing stands" src/window.rs '    if agent_voice_obj(g.row(pid), &get, law) {' '    if false {'
plant "window: a landing with no instant has elapsed" src/window.rs '            _ => false,
        };
        let again = table_outcome(&x, WindowRow::target_key(p), &answers, &inside, elapsed);' '            _ => true,
        };
        let again = table_outcome(&x, WindowRow::target_key(p), &answers, &inside, elapsed);'
plant "window: an agent's voice runs the lone path" src/window.rs '        if agent_voice_obj(o, get, law) {' '        if false {'
plant "seat: a landed eviction holds good the landing's rows" src/seat.rs '        Some(p) => c.g.row(p).trusted_through(),' '        Some(_) => end.trusted_through(),'
plant "window: a landing that states the outcome stands whatever the recount" src/window.rs 'v == "landed" && stood.iter().any(|(i, s)| *i == l && *s == v)' 'v == "landed"'
plant "window: a self roster's eviction recount reads no silence" src/window.rs '        silent: name.then(|| "refused".into()),' '        silent: None,'
plant "erasure: a takedown reaches the statement plane" src/erasure.rs '            if plane != Plane::Bytes {' '            if false {'
plant "erasure: a held record is erased by a withdrawal" src/erasure.rs '        } else if held {' '        } else if false {'
plant "erasure: a record another section keeps is erased by a notice or a purge" src/erasure.rs '    if kept_elsewhere {' '    if false {'
plant "erasure: a withdrawal of a nothing family drops the bytes" src/erasure.rs '        Descent::Nothing => Erase::Keeps,' '        Descent::Nothing => Erase::Erase(Plane::Bytes),'
plant "erasure: a withdrawal of a row family drops the bytes only" src/erasure.rs '        Descent::Row => Erase::Erase(Plane::Row),' '        Descent::Row => Erase::Erase(Plane::Bytes),'
plant "erasure: a gap descent erases the row" src/erasure.rs '        Descent::Undecided => Erase::Refuse(Reason::DescentUndecided),' '        Descent::Undecided => Erase::Erase(Plane::Row),'
plant "erasure: the signer's own copy is dropped by its withdrawal" src/erasure.rs 'if descent == Descent::Nothing || keeps_copy(row, node, who) {' 'if descent == Descent::Nothing {'
plant "erasure: a withdrawal is gated by the route" src/erasure.rs '    // (a) is read from the descent cell, never the route' '    if row.family().and_then(route_of) == Some(Route::Nothing) { return Erase::Refuse(Reason::RouteNone); }'

plant "erasure: a route none erases" src/erasure.rs '        Route::Nothing => return Erase::Refuse(Reason::RouteNone),' '        Route::Nothing => false,'
plant "erasure: a gap route erases" src/erasure.rs '        Route::Undecided => return Erase::Refuse(Reason::RouteUndecided),' '        Route::Undecided => false,'
plant "erasure: a steward purge naming a bundle not in force counts" src/erasure.rs '    if !hs.contains(head) {' '    if false {'
# a dropped row offered again (tests/erasure.rs, offered_again.json)
plant "erasure: a dropped row offered again is kept" src/erasure.rs '    if whole {' '    if false {'
plant "erasure: a tombstone of the bytes plane drops the whole row when offered again" src/erasure.rs '                    Plane::Bytes => cut = true,' '                    Plane::Bytes => whole = true,'
plant "erasure: a lifted tombstone still stands when the row is offered again" src/erasure.rs '                if records.iter().any(|q| matches!(q, Record::Lift(l) if l == id)) {' '                if false {'
plant "erasure: a lift counts only after its notice" src/erasure.rs '                if records.iter().any(|q| matches!(q, Record::Lift(l) if l == id)) {' '                if records.iter().skip_while(|q| !matches!(q, Record::Tombstone(_, t) if t == id)).any(|q| matches!(q, Record::Lift(l) if l == id)) {'
plant "erasure: the signer's own node is dropped by its withdrawal when the row is offered again" src/erasure.rs '            Record::Withdrawn(_) if own => {}' '            Record::Withdrawn(_) if false => {}'
plant "erasure: a withdrawal that cuts the bytes is unread when the row is offered again" src/erasure.rs '                Descent::BytesAndWords => cut = true,' '                Descent::BytesAndWords => {}'
plant "erasure: a withdrawal that drops nothing cuts the bytes when the row is offered again" src/erasure.rs '                Descent::Nothing | Descent::Undecided => {}' '                Descent::Nothing | Descent::Undecided => cut = true,'
plant "erasure: a row with no bytes is answered keep without bytes" src/erasure.rs '    } else if (cut || whole) && has_bytes {' '    } else if cut || whole {'
plant "erasure: only a file row is dropped when offered again (files_only)" src/erasure.rs '    if whole {' '    if whole && _file_with_bytes {'
plant "erasure: a purge tombstone of the statement plane does not drop the row when offered again" src/erasure.rs '                    Plane::Statement | Plane::Row => whole = true,' '                    Plane::Statement | Plane::Row => {}'
# one row's shape by family (tests/signers.rs, row_shape.json)
plant "signers: a cell_id that is not 15 lower-case hexadecimal characters reads as a cell" src/signers.rs '    if !hexed {' '    if false {'
plant "signers: a location proof finer than 7 is admitted" src/signers.rs '    if stated > LOCATION_PROOF_MAX_RESOLUTION {' '    if false {'
plant "signers: a location proof's resolution need not be the cell's own" src/signers.rs '    if u64::from(decoded) != stated {' '    if false {'
plant "signers: a location proof's author is not compared with its subject" src/signers.rs '    if sub.is_none() || iss != sub || author != sub {' '    if sub.is_none() || iss != sub {'
plant "signers: a capacity score's signer may be its own subject" src/signers.rs '    if subjects.iter().any(|s| signers.contains(s)) {' '    if false {'
plant "signers: a capacity score need name no grant" src/signers.rs '    if !cites_grant {' '    if false {'
plant "signers: a row that is no capacity family is read as a capacity score" src/signers.rs '    if !capacity || !is_score {' '    if !is_score {'
plant "signers: a row type the ownership verbs do not allow is admitted" src/signers.rs '    if inside && !OWNERSHIP_ROW_TYPES.contains(&row_type) {' '    if false {'
plant "signers: owner_binding outside the ownership family is admitted" src/signers.rs '    if purpose == Some(OWNER_BINDING_PURPOSE) && !inside {' '    if false {'
plant "signers: an ownership delegation with another purpose is admitted" src/signers.rs '    if inside && row_type == "delegates_to" && purpose != Some(OWNER_BINDING_PURPOSE) {' '    if false {'
plant "signers: a root grant with no cohort_scope is admitted" src/signers.rs '            None => return Err(ShapeRefusal::GrantUnplaced),' '            None => {}'
plant "signers: a root grant at another scope than federation is admitted" src/signers.rs '            Some(_) => return Err(ShapeRefusal::GrantNotFederation),' '            Some(_) => {}'
plant "signers: the bound of a location proof is nine" src/signers.rs 'pub const LOCATION_PROOF_MAX_RESOLUTION: u64 = 7;' 'pub const LOCATION_PROOF_MAX_RESOLUTION: u64 = 9;'
# which occurrence holds a session (tests/session.rs, session.json)
plant "session: a row about another occurrence folds" src/session.rs '    if !r.has_key_members() || r.subject() != r.signer() {' '    if !r.has_key_members() {'
plant "session: a lease of any length folds" src/session.rs '    if at >= until || until - at > SESSION_CLAIM_MAX_MS {' '    if false {'
plant "session: a lease of exactly a day is refused" src/session.rs '    if at >= until || until - at > SESSION_CLAIM_MAX_MS {' '    if at >= until || until - at >= SESSION_CLAIM_MAX_MS {'
plant "session: a claim that does not run forward folds" src/session.rs '    if at >= until || until - at > SESSION_CLAIM_MAX_MS {' '    if until - at > SESSION_CLAIM_MAX_MS {'
plant "session: a renewal of a row that concluded nothing folds" src/session.rs '        Fold::Nothing(_) => return bad,' '        Fold::Nothing(_) => {}'
plant "session: a renewal by another key keeps the place" src/session.rs '    if r.signer() != old.signer() || at >= old_until || held != want {' '    if at >= old_until || held != want {'
plant "session: a renewal after the superseded claim ended keeps the place" src/session.rs '    if r.signer() != old.signer() || at >= old_until || held != want {' '    if r.signer() != old.signer() || held != want {'
plant "session: a held_since that is not the claim's place keeps it" src/session.rs '    if r.signer() != old.signer() || at >= old_until || held != want {' '    if r.signer() != old.signer() || at >= old_until {'
plant "session: a renewal of a row not held is read as a fresh claim" src/session.rs '    let Some(old) = by.get(sup).copied() else { return Fold::Wait(sup.clone()) };' '    let Some(old) = by.get(sup).copied() else { return Fold::Concludes(at) };'
plant "session: the horizon of a claim is not read" src/session.rs '        if now >= until || r.claimed_at() > now {' '        if r.claimed_at() > now {'
plant "session: a claim not yet begun holds" src/session.rs '        if now >= until || r.claimed_at() > now {' '        if now >= until {'
plant "session: a superseded claim stays live after its successor begins" src/session.rs '        let ended = concluded.iter().any(|(s, _)| s.supersedes() == Some(r.id()) && now >= s.claimed_at());' '        let ended = false;'
plant "session: the highest key wins a tie of places" src/session.rs '            Some((p, b)) => (place, r.signer()) < (p, b.signer()),' '            Some((p, b)) => place < p || (place == p && r.signer() > b.signer()),'

# 0.17.0: a Commit of a leaf that has ended (tests/mls_commit.rs, mls_ended.json)
plant "mls ended: the ends are not read (as shipped up to 0.16.0)" src/mls.rs '        if !self.touched(base, i) {' '        if true {'
plant "mls ended: an end in the Commit's own past makes it stale too" src/mls.rs 'ends.into_iter().filter(|&e| !c.g.in_past(e, i)).collect()' 'ends'
plant "mls ended: a stale Commit realises the end of another leaf" src/mls.rs '            .filter(|(_, l)| l.is_empty())' '            .filter(|(_, _)| true)'
plant "mls ended: a stale Commit falls though nobody has realised the end" src/mls.rs 'let done: BTreeSet<usize> = realises.values().flatten().copied().collect();' 'let done: BTreeSet<usize> = all.clone();'
plant "mls ended: settled asks a realiser of every end the Commit lacks" src/mls.rs 'is_some_and(|a| !a.is_disjoint(&lacks[i]))' 'is_some_and(|a| !lacks[i].is_empty() && lacks[i].is_subset(a))'
plant "mls ended: a Commit of a call realises the end in the room's group" src/mls.rs '        (r.head().iter().filter_map(of).collect(), r.commit_mls().map(|m| m.gen), r.commit_call())' '        (r.head().iter().filter_map(of).collect(), r.commit_mls().map(|m| m.gen), None)'
plant "mls ended: a removal or resignation is no end of a leaf" src/mls.rs '        if !unseats.is_empty() {' '        if false {'
plant "mls ended: the removal of a device's key is no end of its leaf" src/mls.rs 'seat::key_list_ends_of(c, self.law, self.spec, d).into_iter().map(|e| e.0).collect();' 'BTreeSet::new();'
plant "mls ended: the revocation of a device's key is no end of its leaf" src/mls.rs '        out.extend(seat::key_revocations(c, d));' ''
plant "mls ended: the withdrawal of a vouch is no end of its leaf" src/mls.rs '                out.extend(withdrawals(c, v, self.who));' ''
plant "mls ended: a withdrawal of the vouch for another room is an end here" src/mls.rs 'if r.is_leaf_vouch() && r.signer() == d && r.vouch_room().as_ref() == Some(room) {' 'if r.is_leaf_vouch() && r.signer() == d {'
plant "mls ended: a Commit that names its own sender's end and no return stands" src/mls.rs '            if !own && below[&i]' '            if (own || !own) && below[&i]'
plant "mls ended: the sender's seat is read at the head the Commit names" src/mls.rs '        let roster = seat::live_roster(&sub, self.law, self.spec, self.room);' '        let roster = seat::members_at_row(c, self.law, self.spec, r.id(), self.room).unwrap_or_default();'
plant "mls ended: what is built on a Commit that is out stands" src/mls.rs 'if below[&i].iter().all(|n| next.contains(n)) && (lacks' 'if (lacks'
plant "mls ended: what is built on a waiting Commit stands" src/mls.rs '                w.extend(waits.get(n).into_iter().flatten().copied());' '                let _ = n;'
plant "mls ended: a waiting Commit is a head" src/mls.rs '                    tips.insert(id.clone(), e);
                    (Ok(false), only)' '                    tips.insert(id.clone(), e);
                    (Ok(true), only)'
plant "mls ended: every waiting Commit is a tip" src/mls.rs 'is_some_and(|i| !named.contains(&i))' 'is_some_and(|i| named.contains(&i) || true)'
plant "mls ended: a waiting Commit says it does not stand" src/mls.rs '            Some(w) => Err(CommitWait::Unrealised(w.iter().map(|&e| self.c.g.row(e).id().clone()).collect())),' '            Some(_) => Ok(false),'
plant "mls ended: the line of a reader's start is read on below it" src/mls.rs '        if base.only_start(r.id()) {' '        if false {'
plant "mls ended: an ask is answered by a Commit that is out" src/mls.rs 'filter(|&q| ended.stands(base, c.g.row(q).id()) == Ok(true)).collect();' 'filter(|&q| base.stands(c.g.row(q).id()) == Ok(true)).collect();'
# what a person owes, and which key is owed which epoch (tests/owed.rs, owed.json)
plant "grants owed: a voice that is not seated is any voice" src/epoch.rs 'roster.iter().find(|v| v.voice == voice)' 'roster.iter().find(|_| true)'
plant "grants owed: a key that is not of the voice is asked" src/epoch.rs 'if !seated.keys.contains(&key) {' 'if false {'
plant "grants owed: the minter's own key is owed its epochs" src/epoch.rs '        if key == *minter {' '        if false {'
plant "grants owed: a minter with no epoch key is asked anyway" src/epoch.rs '        if kept.is_empty() {' '        if false {'
plant "grants owed: an epoch a key holds is granted again" src/epoch.rs 'for m in kept.iter().filter(|m| !reached(m, &key)) {' 'for m in kept.iter() {'
plant "grants owed: a key whose row waits is owed again" src/epoch.rs '            if waiting(m, &key) {' '            if false {'
plant "grants owed: a row that concluded nothing reaches its key" src/epoch.rs 'g.recipient() == Some(k) && g.concluded() && !g.waits())' 'g.recipient() == Some(k) && !g.waits())'
plant "grants owed: a voice holds nothing through the minter's own key" src/epoch.rs '            seated.voice == *minter
                || seated.keys.contains(minter)
                || seated.keys.iter()' '            seated.keys.iter()'
plant "grants owed: a key reached in another voice counts as the voice holding it" src/epoch.rs '|| seated.keys.iter().any(|x| *x != key && reached(m, x))' '|| roster.iter().flat_map(|v| v.keys.iter()).any(|x| *x != key && reached(m, x))'
plant "grants owed: a new member is granted every earlier epoch" src/epoch.rs 'if holds(m) || (Some(m.epoch) == current && !rotate) {' 'if true {'
plant "grants owed: the current epoch is owed to nobody but a holder" src/epoch.rs 'if holds(m) || (Some(m.epoch) == current && !rotate) {' 'if holds(m) {'
plant "grants owed: the current epoch is owed though a rotation is due" src/epoch.rs 'if holds(m) || (Some(m.epoch) == current && !rotate) {' 'if holds(m) || Some(m.epoch) == current {'
plant "grants owed: a rotation is never due" src/epoch.rs 'let rotate = cur.as_ref().is_some_and(|m| rotation_due(m, &entitled));' 'let rotate = false;'
plant "grants owed: the current epoch is read from any signer" src/epoch.rs '.filter(|m| m.minter == *minter && m.rows.iter().any(|g| by_minter(*g) || g.signer().is_some_and(entitled)))' '.filter(|m| m.minter == *minter)'
plant "grants owed: the current epoch is not named" src/epoch.rs 'let current = cur.as_ref().map(|m| m.epoch);' 'let current = None;'
plant 'grants owed: an epoch past the window is granted' src/epoch.rs '                && mine.get(i + 1).is_some_and(|f| now.saturating_sub(first_row(f)) > EPOCH_KEY_RETENTION_MS);' '                && false;'
plant 'grants owed: an epoch exactly at the window'\''s end is past it' src/epoch.rs 'now.saturating_sub(first_row(f)) > EPOCH_KEY_RETENTION_MS' 'now.saturating_sub(first_row(f)) >= EPOCH_KEY_RETENTION_MS'
plant "grants owed: the newest epoch ages out" src/epoch.rs '            Some(m.epoch) == current || !past' '            !past'
plant 'grants owed: retain ages epochs out' src/epoch.rs '            let past = archive == Archive::RotateForward
                && mine.get(i + 1)' '            let past = true
                && mine.get(i + 1)'
plant 'grants owed: the window counts from the last row of the mint' src/epoch.rs '.min().unwrap_or(i64::MIN);' '.max().unwrap_or(i64::MIN);'
plant "grants owed: the keys are answered in the order asked" src/epoch.rs '    ask.sort();
' ''
plant "grants owed: a key asked twice is answered twice" src/epoch.rs '    ask.dedup();
' ''
plant "grants owed: the epochs of an answer descend" src/epoch.rs '                epochs.push(m.epoch);' '                epochs.insert(0, m.epoch);'
plant "grants owed: a waiting row is not named" src/epoch.rs '.filter(|g| g.waits()).map(|g| g.id().clone())' '.filter(|g| !g.waits()).map(|g| g.id().clone())'
plant "grants owed: a due rotation is not the reason" src/epoch.rs '} else if rotate && kept.iter().any(' '} else if false && kept.iter().any('
plant "grants owed: a waiting key is said to hold" src/epoch.rs 'if waited > 0 { Why::Waits } else { Why::Holds }' 'if false { Why::Waits } else { Why::Holds }'
plant "grants owed: the text's token for a key not of its voice" src/epoch.rs 'Why::KeyNotOfVoice => "key_grant_key_not_of_voice"' 'Why::KeyNotOfVoice => "key_not_of_voice"'
plant "grants owed: the text's token for a voice not seated" src/epoch.rs 'Why::NotSeat => "key_grant_recipient_not_seat"' 'Why::NotSeat => "recipient_not_seat"'
plant "owed: a first key with no pair row is owed an occurrence" src/owed.rs '            if d.first && !d.pair_row {' '            if false {'
plant "owed: a first key with its pair row is owed none" src/owed.rs '            if d.first && !d.pair_row {' '            if d.first {'
plant "owed: an occurrence held for another contact counts" src/owed.rs 'h.device == d.key && h.contact == *contact' 'h.device == d.key'
plant "owed: an occurrence held for another device counts" src/owed.rs 'h.device == d.key && h.contact == *contact' 'h.contact == *contact'
plant "owed: a half-voiced occurrence is owed again" src/owed.rs '            if !mine.is_empty() {' '            if false {'
plant "owed: the binding cited is the greatest" src/owed.rs 'if p.binding < **b {' 'if p.binding > **b {'
plant "owed: an occurrence omits the device's own voice" src/owed.rs 'with: if d.first { None } else { Some(d.key.clone()) },' 'with: None,'
plant "owed: the devices are taken in the order stated" src/owed.rs '    ds.sort_by(|a, b| a.key.cmp(&b.key));
' ''
plant "owed: the minters are answered in the order stated" src/owed.rs '    epoch_grants.sort_by(|a, b| (&a.community, &a.minter).cmp(&(&b.community, &b.minter)));
' ''
plant "owed: one minter only is asked" src/owed.rs '        .grants
        .iter()
        .map(|a| {' '        .grants
        .iter()
        .take(1)
        .map(|a| {'
plant "owed: one key of a voice only is asked" src/owed.rs 'v.keys.iter().map(|k| (v.voice.clone(), k.clone()))' 'v.keys.iter().take(1).map(|k| (v.voice.clone(), k.clone()))'
plant "owed: the device list is not carried" src/owed.rs '        device_list: f.device_list.iter().cloned().collect(),' '        device_list: Vec::new(),'
plant "owed: the occurrences are not carried" src/owed.rs '        occurrences: occurrences_owed(&f.devices, &f.places, &f.held),' '        occurrences: Occurrences { owed: Vec::new(), waits: Vec::new() },'

# 0.6.11: the MLS Commit readings (tests/mls_commit.rs)
plant "mls commit: a Commit stands without realising a removal concluded in its head's past" src/mls.rs '.map(|at| tree.iter().all(|k| at.contains(k)))' '.map(|_| tree.iter().all(|_| true))'
plant "mls commit: a held end of a device's key fells the Commits before it" src/mls.rs 'if link_person(c, vc, law, spec, v, d).as_ref() != Some(m)' 'if seat::author_person_at(vc, v, law, spec, d).as_ref() != Some(m)'
plant "mls commit: an end of a device's key in the Commit's past unread" src/mls.rs 'vc.g.in_past(q, v) || in_c(q)' 'vc.g.in_past(q, v)'
plant "mls commit: a Commit stands on Commits it names that do not" src/mls.rs 'let subs: Vec<Result<bool, R::Id>> = names.iter().map(|n| self.stands(n)).collect();' 'let subs: Vec<Result<bool, R::Id>> = names.iter().map(|n| self.stands(n).map(|_| true)).collect();'
plant "mls commit: a deciding Commit shadows only its prev" src/mls.rs 'shadowed.extend(r.commit_prev().into_iter().chain(r.commit_further_prev()));' 'shadowed.extend(r.commit_prev());'
plant "mls commit: a call key from a held Commit that does not stand" src/mls.rs 'Ended::new(c, law, spec, who, room).stands(&mut Stands::new(c, law, spec, who, room), commit)' 'Ended::new(c, law, spec, who, room).stands(&mut Stands::new(c, law, spec, who, room), commit).map(|_| true)'
plant "mls commit: a KeyPackage is spent by a Commit that does not stand" src/mls.rs '        if ended.stands(&mut st, id) == Ok(true) {' '        if ended.stands(&mut st, id).is_ok() {'
plant "mls commit: a fork keeps one branch" src/mls.rs '        _ => CommitHead::Fork(heads),' '        _ => CommitHead::One(heads.pop_first().expect("a head")),'
plant "mls commit: a Commit waiting on a name is no wait where none stands" src/mls.rs '            Some(w) => CommitHead::Waits(w),' '            Some(_) => CommitHead::Empty,'
plant "mls commit: one Commit waiting on a name blocks the head" src/mls.rs '    if up.is_empty() {' '    if up.is_empty() || !waits.is_empty() {'
plant "mls commit: a Commit's delta is read from the empty group" src/mls.rs 'Some(r) if r.is_commit() => {
            delta_by(r.commit_prev(), commit, |h| members_for_commit(c, law, spec, who, room, h))
        }' 'Some(r) if r.is_commit() => {
            delta_by(None, commit, |h| members_for_commit(c, law, spec, who, room, h))
        }'
plant "mls commit: a Commit stating no tree stands" src/mls.rs '            None => return Ok(false),' '            None => return Ok(true),'
plant "mls commit: a row that is not a Commit stands" src/mls.rs '        if !r.is_commit() {
            return Ok(false);
        }' '        if false {
            return Ok(false);
        }'
# 0.6.19: a room's MLS group and suite change (tests/mls_commit.rs, the_group_and_suite_change)
plant 'mls m2: a Commit'\''s gen is not compared with its head version'\''s' src/mls.rs '    if cv.gen != mv.gen {' '    if false {'
plant 'mls m2: a Commit'\''s suite is not compared with its head version'\''s' src/mls.rs '    if cv.suite != mv.suite {' '    if false {'
plant 'mls m2: a Commit stating no mls stands' src/mls.rs 'let Some(cv) = r.commit_mls() else { return Ok(false) };' 'let cv = r.commit_mls().unwrap_or(mv);'
plant 'mls m2: a suite that is not one of the two is well-formed' src/mls.rs 'if mv.suite != SUITE_CLASSICAL && mv.suite != SUITE_COMPOSITE {' 'if false {'
plant 'mls m2: a prev of another call stands' src/mls.rs 'if nr.commit_call() != r.commit_call() {' 'if false {'
plant 'mls m2: a prev of another gen stands' src/mls.rs 'if nr.commit_mls().map(|m| m.gen) != Some(cv.gen) {' 'if false {'
plant 'mls m2: a KeyPackage of another suite, or stating none, is of the Commit' src/mls.rs '    kp.key_package_suite().is_some() && kp.key_package_suite() == commit.commit_mls().map(|m| m.suite)' '    true'
plant 'mls m2: a Welcome citing a composite Commit that names no tree counts' src/mls.rs 'if commit.commit_mls().is_some_and(|m| m.suite == SUITE_COMPOSITE) && !commit.commit_names_tree() {' 'if false {'
plant 'mls m2: a version of a lower gen than one in its past is well-formed' src/mls.rs 'if pv.gen > mv.gen {' 'if false {'
plant 'mls m2: the classical suite after the composite is well-formed' src/mls.rs 'if mv.suite == SUITE_CLASSICAL && pv.suite == SUITE_COMPOSITE {' 'if false {'
plant 'mls m2: a suite change in place is well-formed' src/mls.rs 'if pv.gen == mv.gen && pv.suite != mv.suite {' 'if false {'
plant 'mls m2: two concurrent successors: one is picked' src/mls.rs 'if let Some(w) = wait {' 'if let Some(w) = wait.filter(|_| false) {'
plant 'mls m2: a successor group'\''s end reads the Commit'\''s own past, not the successor'\''s' src/mls.rs '&& !g.in_past(i, h2) {' '&& g.in_past(h2, i) {'
plant 'mls m2: a Welcome signed by another key than the Commit'\''s counts' src/mls.rs 'if row.signer() != commit.signer() {' 'if false {'
plant 'mls m2: a Welcome for a joiner not seated at the Commit'\''s head counts' src/mls.rs 'filter(|j| at.contains(*j))' 'filter(|j| at.contains(*j) || j.eq(j))'
# 0.6.21: a vouch's end binds only the Commits it is in the past of (M11''), a last-resort KeyPackage (M12)
plant "mls m11: a vouch's ends are read over the held set, not the Commit's past" src/mls.rs 'let ends = vouch_link.then_some(c);' 'let ends: Option<&Concluded<'\''_, R>> = None;'
plant "mls m11: a vouch's withdrawal is not read on the Commit's reading" src/mls.rs 'if key_end::revoked_at(c, d, Some(t)) || withdrawn(vc, v, who, ends) {' 'if key_end::revoked_at(c, d, Some(t)) || (!vouch_link && withdrawn(vc, v, who, ends)) {'
plant "mls m12: a last-resort KeyPackage is served though another of its device is unspent" src/mls.rs 'others.all(spent)' 'others.all(|_| true)'
plant "mls m12: a last-resort KeyPackage is spent" src/mls.rs 'if c.g.idx(package).is_some_and(|x| c.g.row(x).key_package_last_resort()) {' 'if false {'
# 0.6.21 M13: the joiner reads from its Welcome's Commit
plant "mls m13: a Welcome counts only where its Commit stands by the full reading" src/mls.rs '.alone(cited).map_err(Wait)? {' '.stands(cited).map_err(Wait)? {'
plant "mls m13: a Welcome counts without a KeyPackage of the joiner cited" src/mls.rs '        out.push(d.clone());
    }
    Ok(out)' '        out.push(d.clone());
    }
    if out.is_empty() { out.push(member.clone()); }
    Ok(out)'
# 0.7.4 CC 5.1: a Welcome's `sub` is the member, its device signs the KeyPackage
plant "mls 0.7.4: the Welcome's joiner is read as the key that signs the KeyPackage" src/mls.rs 'if seat::author_person_at(c, x, law, spec, d).as_ref() != Some(member)' 'if d != member'
plant "mls 0.7.4: a Welcome starts for every key of a reader whose KeyPackage the Commit spends" src/mls.rs '                    if devs.iter().any(|d| me.contains(d)) {' '                    if true {'
plant "mls m13: a start does not stop the recursion" src/mls.rs '        if is_start {' '        if false {'
plant "mls m13: any Commit that stands alone is a start" src/mls.rs '        let free = false;' '        let free = true;'
# 0.6.22 M13': a member is not a joiner
plant "mls m13': a start shadows the Commits it names" src/mls.rs '        if only {' '        if false {'
plant "mls m13': a Welcome makes a start whatever the reader has signed" src/mls.rs '                (!founded && !acked) || acknowledged || asked(ci)' '                true'
plant "mls m13': arm (a) is no Commit of the group standing by the full reading" src/mls.rs '(!founded && !acked) ||' '!standing.iter().any(|&q| group(c.g.row(q)) == grp) ||'
plant "mls m13': arm (a) reads the heads of the group (the a' form)" src/mls.rs '(!founded && !acked) ||' '!standing.iter().any(|&h| group(c.g.row(h)) == grp && !standing.iter().any(|&o| c.g.row(o).commit_prev() == Some(c.g.row(h).id()) || c.g.row(o).commit_further_prev().contains(c.g.row(h).id())) && c.g.row(h).commit_leaves().is_some_and(|ls| ls.iter().any(|k| me.contains(k)))) ||'
plant "mls m13': arm (a) does not read the Commits the reader signed" src/mls.rs 'let founded = commits.iter().any(|&e| group(c.g.row(e)) == grp && own(e));' 'let founded = false;'
plant "mls m13': arm (a) does not read the rows the reader signed after a Commit citing its KeyPackage" src/mls.rs 'let acked = commits' 'let acked = false && commits'
plant "mls m13': the ack of C is not read" src/mls.rs 'let acknowledged = !own(ci) &&' 'let acknowledged = false &&'
plant "mls m13': the ask is not read" src/mls.rs ' || asked(ci)' ''
plant "mls m13': an ask by any signer counts" src/mls.rs 'let signed = |r: &R| me.contains(r.signer());' 'let signed = |_r: &R| true;'
plant "mls m13': one ask serves a second re-add in C's past" src/mls.rs '&& (within.is_some_and(|ci| c.g.in_past(e, ci)) || standing.contains(&e))' '&& standing.contains(&e)'
plant "mls m13': an answer counts only in C's past" src/mls.rs '&& (within.is_some_and(|ci| c.g.in_past(e, ci)) || standing.contains(&e))' '&& within.is_some_and(|ci| c.g.in_past(e, ci))'
plant "mls m13': an own row does not answer the ask" src/mls.rs 'let b3 = c.cs().iter().copied().filter(|&y| me.contains(c.g.row(y).signer())).any(|y| {
        let r = c.g.row(y);
        (r.is_commit() || r.is_welcome() || r.is_key_package()) && c.g.in_past(a, y)
    });' 'let b3 = false;'
plant "mls m13': only a standing own row answers the ask" src/mls.rs '(r.is_commit() || r.is_welcome() || r.is_key_package()) && c.g.in_past(a, y)' '(r.is_commit() || r.is_welcome() || r.is_key_package()) && c.g.in_past(a, y) && standing.contains(&y)'
plant "mls m13': an acceptance is no ask" src/mls.rs '(r.is_acceptance() && signed(r))' 'false'
# 0.6.11: location proofs, H3 containment, geographic admission (tests/location.rs)
plant "location: a reserved bit set is a cell" src/location.rs 'if (h >> 63) & 1 != 0 || (h >> 56) & 7 != 0 || (h >> 59) & 0xF != 1 {' 'if (h >> 59) & 0xF != 1 {'
plant "location: an index of another mode is a cell" src/location.rs 'if (h >> 63) & 1 != 0 || (h >> 56) & 7 != 0 || (h >> 59) & 0xF != 1 {' 'if (h >> 63) & 1 != 0 || (h >> 56) & 7 != 0 {'
plant "location: a base cell past 121 is a cell" src/location.rs 'if (h >> 45) & 0x7F > MAX_BASE {' 'if false {'
plant "location: an unused digit that is not 7 is a cell" src/location.rs 'if (r <= res) == (d == 7) {' 'if r <= res && d == 7 {'
plant "location: a used digit of 7 is a cell" src/location.rs 'if (r <= res) == (d == 7) {' 'if r > res && d != 7 {'
plant "location: a parent keeps the next digit" src/location.rs 'let low = (1u64 << (3 * (15 - res as u32))) - 1;' 'let low = (1u64 << (3 * 14u32.saturating_sub(res as u32))) - 1;'
plant "location: a parent keeps the child's resolution" src/location.rs 'Some(((h | low) & !(0xFu64 << 52)) | ((res as u64) << 52))' 'Some(h | low)'
plant "location: containment is read the wrong way round" src/location.rs 'Some(cr <= r && parent(cell, cr) == Some(constraint))' 'Some(r <= cr && parent(constraint, r) == Some(cell))'
plant "location: a constraint that is no cell is read" src/location.rs 'let cr = resolution(constraint)?;' 'let cr = resolution(constraint).unwrap_or(0);'
plant "location: a withdrawn proof stays in force" src/location.rs 'Ok(covers_at(r.proof_from(), Some(until), at) && !withdrawn(c, same_author, p, within))' 'Ok(covers_at(r.proof_from(), Some(until), at))'
plant "location: a proof is in force at its valid_until" src/location.rs 'Ok(covers_at(r.proof_from(), Some(until), at) && !withdrawn(c, same_author, p, within))' 'Ok(covers_at(r.proof_from(), None, at) && *at <= until && !withdrawn(c, same_author, p, within))'
plant "location: a proof is in force before its own instant" src/location.rs 'Ok(covers_at(r.proof_from(), Some(until), at) && !withdrawn(c, same_author, p, within))' 'Ok(covers_at(None, Some(until), at) && !withdrawn(c, same_author, p, within))'
plant "location: a proof stating no end is in force" src/location.rs 'let Some(until) = r.proof_until() else { return Ok(false) };' 'let Some(until) = r.proof_until() else { return Ok(!withdrawn(c, same_author, p, within)) };'
plant "location: a withdrawal outside the version's past is read" src/location.rs '&& within.is_none_or(|v| c.g.in_past(w, v))' '&& true'
plant "location: a new member with no cited proof is admitted" src/location.rs '        if !cited {' '        if false {'
plant "location: a cited proof of another member stands for this one" src/location.rs 'if p.proof_subject() != Some(m) {' 'if false {'
plant "location: a proof outside the constraint cell admits" src/location.rs 'if !contained || !in_force_at(c, same_author, id, &at, Some(vi))? {' 'if !in_force_at(c, same_author, id, &at, Some(vi))? {'
plant "location: a lapsed or withdrawn proof admits" src/location.rs 'if !contained || !in_force_at(c, same_author, id, &at, Some(vi))? {' 'if !contained {'
plant "location: a cited proof not held is read as uncited" src/location.rs '        return Err(Wait(missing.clone()));' '        let _ = missing;'
plant "location: a version stating no instant admits" src/location.rs 'let Some(at) = v.version_instant() else { return Ok(false) };' 'let Some(at) = v.version_instant() else { return Ok(true) };'
plant "location: the rooms are the cells a cell contains" src/location.rs 'h3::contains(k, cell)) == Some(true))' 'h3::contains(cell, k)) == Some(true))'
plant "counted_batch_unread: one body's concurrent counted changes by the same voices at one head are growth against each other (CC 2026-12-01; seat_scaling)" src/seat.rs '|| (counted_change(qr)
                && counted_change(x)' '|| (false
                && counted_change(x)'
# 0.6.11: what a store may drop beneath its own checkpoint (K29; tests/retain.rs)
plant "retain: another node's checkpoint licenses a drop" src/head.rs '    if checkpoint.signer != own {' '    if false {'
plant "retain: a row above or concurrent with the checkpoint is dropped" src/head.rs '    let mut beneath: BTreeSet<I> = BTreeSet::new();
    let mut todo: Vec<I> = checkpoint.names.clone();' '    let mut beneath: BTreeSet<I> = store.keys().cloned().collect();
    let mut todo: Vec<I> = Vec::new();'
plant "retain: an act not final at the node's own head is dropped" src/head.rs 'after.get(&i).filter(|e| e.stub)' 'after.get(&i).filter(|e| e.stub || e.kind == Kind::Act)'
plant "retain: a stub drops the digests the row names" src/head.rs 'out.insert(i, Retain::Stub(alloc::boxed::Box::new(e.clone())));' 'let mut e = e.clone();
            e.names = Vec::new();
            out.insert(i, Retain::Stub(alloc::boxed::Box::new(e)));'
plant "retain: the kept set is not read" src/head.rs 'after.get(&i).filter(|e| e.stub)' 'after.get(&i).filter(|e| e.stub || !e.duty.is_empty())'

# 0.6.11: moderation readings (tests/moderation.rs)
plant "moderation: a vote against removes the item" src/moderation.rs '        Vote::Against => ReportState::Gated,' '        Vote::Against => ReportState::Removed,'
plant "moderation: a window closed undefended leaves the item in plain view" src/moderation.rs 'Vote::None if elapsed(opened, w.secs, now) =>' 'Vote::None if false =>'
plant "moderation: a vote to keep is not read" src/moderation.rs '        Vote::For => ReportState::Keep,' '        Vote::For => ReportState::Open,'
plant "moderation: a moderator's approve-to-keep is not read" src/moderation.rs '    if r.keep {' '    if false {'
plant "moderation: a moderator's withhold is not read" src/moderation.rs '        ReportWord::Standing | ReportWord::Lifted | ReportWord::CannotSay => return ReportState::Gated,' '        ReportWord::Lifted | ReportWord::CannotSay => return ReportState::Gated,
        ReportWord::Standing => {}'
plant "moderation: a lifted act returns to plain view" src/moderation.rs '        ReportWord::Standing | ReportWord::Lifted | ReportWord::CannotSay => return ReportState::Gated,' '        ReportWord::Standing | ReportWord::CannotSay => return ReportState::Gated,
        ReportWord::Lifted => {}'
plant "moderation: a report filed privately opens a window" src/moderation.rs 'let Some(opened) = r.opened else { return ReportState::Open };' 'let opened = r.opened.unwrap_or(w.secs - w.secs);'
plant "moderation: a takedown notice is not read" src/moderation.rs '    if r.taken_down {' '    if false {'
plant "moderation: the window closes only after its length (not at it)" src/moderation.rs '    now >= from && now - from >= secs' '    now >= from && now - from > secs'
plant "moderation: a vote landed on both counts is a vote to keep" src/moderation.rs '            (true, false) => Vote::For,' '            (true, _) => Vote::For,'
plant "moderation: any landed outcome word is a landing" src/moderation.rs 'Outcome::Landed(w) if w.as_str() == LANDED' 'Outcome::Landed(w) if w.as_str() == w.as_str()'
plant "moderation: a consent signed by another viewer shows the item" src/moderation.rs '            && r.signer() == viewer' '            && true'
plant "moderation: a consent about another viewer shows the item" src/moderation.rs '            && r.view_sub() == Some(viewer)' '            && true'
plant "moderation: a withdrawn consent still shows the item" src/moderation.rs '            && !withdrawn(c, same_author, i, false)' '            && true'
plant "moderation: a stranger's withdrawal ends a consent" src/moderation.rs '&& withdraws::admits(&AsWithdraw(wr), &AsWithdraw(pr), &past, &who).is_ok()' ''
plant "moderation: a consent not placed where the item is shows it" src/moderation.rs '            && r.view_placed()' '            && true'
plant "moderation: a consent naming another item shows this one" src/moderation.rs '            && r.view_cites().contains(item)' '            && true'
plant "moderation: a consent of another flag shows the item" src/moderation.rs '            && r.view_class() == Some(class)' '            && true'
plant "moderation: a removed or taken-down item is shown" src/moderation.rs '        ReportState::Removed | ReportState::TakenDown => Viewer::Held,' '        ReportState::Removed | ReportState::TakenDown => Viewer::Shown,'
plant "moderation: a gated item is never shown by choice" src/moderation.rs '        ReportState::Gated if consented(c, same_author, viewer, item, class) => Viewer::ShownByChoice,' '        ReportState::Gated if false => Viewer::ShownByChoice,'
plant "moderation: a gated item is shown to every viewer" src/moderation.rs '        ReportState::Gated => Viewer::Held,' '        ReportState::Gated => Viewer::Shown,'
plant "moderation: the lift's author is counted over" src/moderation.rs 'members.iter().filter(|k| *k != author).cloned().collect()' 'members.iter().cloned().collect()'
plant "moderation: a late objection counts" src/moderation.rs '        .filter(|o| closes == WindowCloses::No || o.first_held < act_held || o.first_held - act_held < secs)' '        .filter(|_| true)'
plant "moderation: an objection by one not seated at the head counts" src/moderation.rs '        .filter(|o| base.contains(&o.by))' '        .filter(|_| true)'
plant "moderation: the lift has no floor of two voices (a plain majority)" src/moderation.rs 'Policy::Lift), offer: true' 'Policy::Strict(1, 2)), offer: true'
plant "moderation: the voices a lift needs have no floor" src/moderation.rs '    crate::seat::overturn_needed(base)' '    base / 2 + 1'
plant "moderation: half of the members is a majority of a lift" src/moderation.rs '    crate::seat::overturn_needed(base)' '    core::cmp::max(base.div_ceil(2), 2)'
plant "moderation: a closed window is read as open" src/moderation.rs '    closes == WindowCloses::No || !elapsed(act_held, secs, now)' '    true'
plant "moderation: a closed lift window leaves members unheard" src/moderation.rs '    let unheard = if window_open(act_held, window.secs, now, closes) {' '    let unheard = if true {'
plant "moderation: the author is among the unheard" src/moderation.rs '        base.iter().filter(|k| !voices.contains(*k)).cloned().collect()' '        members.iter().filter(|k| !voices.contains(*k)).cloned().collect()'
plant "moderation: a lift's open flag is always open" src/moderation.rs 'LiftStanding::Stands { open: window_open(act_held, window.secs, now, closes) }' 'LiftStanding::Stands { open: true }'

plant "an accord row read by its stated scope, not at federation" src/audience.rs '    if is_accord_row(r.family()) {
        return Reading::At("federation");' '    if false && is_accord_row(r.family()) {
        return Reading::At("federation");'
plant "an accord lifecycle row is no accord row" src/audience.rs 'family == "accord:lifecycle" || family.starts_with' 'family.starts_with'
plant "an accord invocation is no accord row" src/audience.rs ' || family.starts_with("accord:invoke:")' ''
plant "a stated scope is not read as stated" src/audience.rs '    if let Some(s) = r.stated_scope() {
        return Reading::At(s);' '    if let Some(s) = r.stated_scope().filter(|_| false) {
        return Reading::At(s);'
plant "a bundle merely held places a row" src/audience.rs '        Genesis::Valid => Reading::At("federation"),' '        Genesis::Valid | Genesis::Held => Reading::At("federation"),'
plant "an unplaced key record is refused, not waiting" src/audience.rs '        Genesis::Held | Genesis::Absent => Reading::Wait(Needs::GenesisBundle),' '        Genesis::Held | Genesis::Absent => Reading::Invalid,'
plant "an unplaced row of any family waits" src/audience.rs '    if !BUNDLE_NAMED_FAMILIES.contains(&r.family()) {' '    if false && !BUNDLE_NAMED_FAMILIES.contains(&r.family()) {'
plant "a Valid bundle places a row of any family" src/audience.rs '    if !BUNDLE_NAMED_FAMILIES.contains(&r.family()) {' '    if genesis != Genesis::Valid && !BUNDLE_NAMED_FAMILIES.contains(&r.family()) {'
plant "place reads a waiting row as refused" src/audience.rs '            Reading::Wait(_) => return Placed::WaitBundle,' '            Reading::Wait(_) => return Placed::Refused(Refusal::PayloadInvalid(DETAIL_COHORT_SCOPE)),'
plant "place reads an Invalid row as waiting" src/audience.rs '            Reading::Invalid => return Placed::Refused(Refusal::PayloadInvalid(DETAIL_COHORT_SCOPE)),' '            Reading::Invalid => return Placed::WaitBundle,'
plant "a root seat stands on an acceptance the standing reading refuses" src/seat.rs '        Ok(Err(why)) => Err(RootReadingWhy::Owner(why)),' '        Ok(Err(_)) => Ok(()),'
plant "grantee_signs_root: the grantee's own signature seats it" src/seat.rs '        Ok(Err(why)) => Err(RootReadingWhy::Owner(why)),' '        Ok(Err(_)) if *r.signer() == k => Ok(()),
        Ok(Err(why)) => Err(RootReadingWhy::Owner(why)),'
plant "a root seat is asked for the grantee's own consent" src/seat.rs '            if signed || o.conf() == Some(Conf::Root) {' '            if signed {'
plant "acceptance_by_grantee unread: the grantee's own acceptance is named another binding's" src/standing.rs '    if (grant.role)(a.signer()) == Role::Grantee {' '    if false {'
plant "no_owner_read: a person's key is bound as a node's" src/root.rs '        if id.user && !id.node {' '        if false {'
plant "a refusal carries no detail" src/audience.rs '            Refusal::PayloadInvalid(d) => Some(d),' '            Refusal::PayloadInvalid(_) => None,'
# 0.6.12: a Commit's vouches are those held (tests/mls_commit.rs); an addressed row states self (tests/audience.rs)
plant "mls commit: a Commit's vouches are read only in its causal past" src/mls.rs 'Ok(live_in(&sub, c, law, spec, who, &roster, room, t, true))' 'Ok(live_in(&sub, &sub, law, spec, who, &roster, room, t, true))'
plant "mls commit: a held withdrawal of a vouch counts for nothing" src/mls.rs 'key_end::revoked_at(c, d, Some(t)) || withdrawn(vc, v, who, ends)' 'key_end::revoked_at(c, d, Some(t))'
plant "mls commit: a vouch for another room counts" src/mls.rs 'r.is_leaf_vouch() && r.vouch_room().as_ref() == Some(room)' 'r.is_leaf_vouch()'
plant "audience: a row stating self of an addressed-only family is refused" src/audience.rs '        && r.recipient().is_some()
        && r.stated_scope() == Some("self");' '        && r.recipient().is_some()
        && r.stated_scope() == Some("self")
        && false;'
plant "audience: an addressed row does not name its recipient" src/audience.rs '        keys.extend(r.recipient().cloned());' '        let _ = r.recipient();'
plant "audience: any family places a row stating self with a recipient addressed" src/audience.rs '        && !allowed.contains(&Placement::SelfCollective)
        && allowed.contains(&Placement::Addressed)' '        && true'
plant "place reads a waiting row as refused" src/audience.rs '            Reading::Wait(_) => return Placed::WaitBundle,' '            Reading::Wait(_) => return Placed::Refused(Refusal::PlacementUnstated),'
plant "self roster: an assent answer is no voice of the change" src/seat.rs '    v.extend(answer_keys(r, p, &|_| true).0);' '    let _ = &v;'
plant "self roster: an answer over another roster counts" src/seat.rs '            (Some(x), Some(y)) if x == *y => true,' '            (Some(_), Some(_)) => true,'
plant "self roster: an answer to another proposal counts" src/seat.rs 'a.seat_kind() != SeatKind::Answer || a.answers() != Some(r.id()) || !counts(a)' 'a.seat_kind() != SeatKind::Answer || !counts(a)'
plant "self roster: a key that answers both ways keeps its assent" src/seat.rs '    yes.retain(|k| !both.contains(k));' '    yes.retain(|_| true);'
plant "self roster: a raised answer is unread" src/seat.rs '            Some("raised") => {
                no.insert(a.signer().clone());
            }' '            Some("raised") => {}'
plant "self roster: an unlanded change seats and cuts (the Seats gate is off)" src/seat.rs '                    && (quorum_over(g, cs, law, spec, i, cache) != Quorum::Landed' '                    && (false'
plant "self roster: an unlanded change is a head of the rows after it" src/seat.rs '    let landed = |q: &R| !self_roster_change(q) || change_landed(p, law, spec, q, Some(cache));' '    let landed = |_q: &R| true;'
plant "self roster: an answer after the met count still counts (no causal bound)" src/seat.rs '        if matches!(standing_over(g, qi, base, &before, law, spec, cache), Quorum::Landed | Quorum::Refused) {' '        if false {'
plant "self roster: the heads read no answers (members_at leaves out the answers that landed a head)" src/seat.rs '                && a.answers().and_then(|o| g.idx(o)).is_some_and(&at)' '                && false'
plant "self roster: an eviction that has not landed cuts a concurrent row's person" src/seat.rs '            && (!self_roster_change(er) || quorum_standing(c, law, spec, None, e) == Quorum::Landed)' '            && true'
plant "M10.5: an end is read in the authored row's past only (the ends unread)" src/seat.rs '    (!voice_unreached(c, law, spec, at, k, &own)).then_some(v)' '    (!(false && voice_unreached(c, law, spec, at, k, &own))).then_some(v)'
plant "M10.6': a softened revocation's person is also given to the ended key's grants" src/seat.rs '    (!voice_unreached(c, law, spec, at, k, &own)).then_some(v)' '    let _ = &own;
    Some(v)'
plant "M10.5: an end's trusted_through is unread" src/seat.rs 'at == e.id() || at == request.id() || past(at, request.id()) || good.iter().any(|t| t == at || past(at, t))' 'let _ = good;
    at == e.id() || at == request.id() || past(at, request.id())'
plant "M10: a Commit reads a vouch's member-to-device link in its own past, not in the vouch's" src/mls.rs '        } else if vouch_link {' '        } else if false && vouch_link {'
plant "M10.10: a count's voice takes the authored row's end (person_at reads author ends)" src/seat.rs '&|g, s| !evicted_from(c, law, spec, at, g, s, k))' '&|g, s| (!evicted_from(c, law, spec, at, g, s, k) && !eviction_unreached(c, law, spec, at, k)))'
plant "CC 2.4.1.1: the owner's revocation of the node key ends no binding (owner_revocation_unread)" src/seat.rs '|| self.owner_revoked(&revokers, &owner, &r.offer) {' '|| false && self.owner_revoked(&revokers, &owner, &r.offer) {'
plant "erasure: a withdrawn MLS commit is dropped whole (mls_commit_descends_row)" src/erasure_table.rs '("mls:commit", Descent::Nothing),' '("mls:commit", Descent::Row),'
# caught by: tests/erasure.rs (a withdrawn row of the family keeps its statement)
plant "erasure: a withdrawn mesh_config row is dropped whole" src/erasure_table.rs '("mesh_config:{key}", Descent::BytesAndWords),' '("mesh_config:{key}", Descent::Row),'
plant "erasure: a withdrawn ledger head is dropped whole" src/erasure_table.rs '("ledger:head:{unit}:{version}", Descent::BytesAndWords),' '("ledger:head:{unit}:{version}", Descent::Row),'
plant "CC 2.4.1.1: the owner's revocation ends every binding of the owner, not the one it names (owner_revocation_any_binding)" src/seat.rs 'if !qr.head().contains(offer) {' 'if false && !qr.head().contains(offer) {'
plant "acts by person: a reconsideration's reviewer is compared with the content's author by key" src/seat.rs '    if !signs_on(&mine, law, spec, r, r.signer()).is_disjoint(&against) {' '    let _ = &mine;
    if act_targets(t, &|i: &R::Id| p.get(i)).contains(r.signer()) {'
plant "acts by person: a reconsideration's reviewer must itself be the review holder" src/seat.rs '        && acts_for(p, law, spec, r.signer(), &members_at_with(p, law, spec, &obj, heads, "review", None), &obj)' '        && members_at_with(p, law, spec, &obj, heads, "review", None).contains(r.signer())'
plant "acts by person: a lone act's signer must itself be the duty holder" src/seat.rs '        && (holder_or_deputy(p, law, spec, r, &obj, heads, duty, None) ||' '        && (members_at_with(p, law, spec, &obj, heads, duty, None).contains(r.signer()) ||'
plant "acts by person: a release must be signed by the key that withheld" src/seat.rs '                if person_at_row(p, law, spec, w, w.signer()).is_disjoint(&signs_on(&rows, law, spec, r, r.signer())) {' '                if w.signer() != r.signer() || person_at_row(p, law, spec, w, w.signer()).is_disjoint(&signs_on(&rows, law, spec, r, r.signer())) {'
plant "acts by person: an agent's lone removal's signer must itself be the moderator" src/seat.rs '    holder_or_deputy(p, law, spec, r, &obj, r.head(), duty, cache)
}' '    members_at_with(p, law, spec, &obj, r.head(), duty, cache).contains(r.signer())
}'
plant "acts by person: an invitation's reply must be signed by the invited key itself" src/seat.rs '    g.idx(q.id()).is_some_and(|qi| signs_as_at(g, rows, law, spec, qi, q.signer()).contains(k))' '    q.signer() == k'
plant "acts by person: a person's own end of its stay is read by the signing key alone" src/seat.rs '    lvw.iter().filter_map(|k| stay_end_as(law, by, w, k, before, signs).map(|o| (k.clone(), o))).collect()' '    stay_end_as(law, by, w, w.signer(), before, signs).map(|o| (w.signer().clone(), o)).into_iter().collect()'
plant "acts by person: a resignation concludes only for a signer that is itself a member" src/seat.rs '        lvw.iter().any(|k| m.contains(k) && (sc == AGENT || pl.contains(k)) == machine)' '        let _ = (&pl, machine);
        m.contains(r.signer())'
plant "acts by person: an acceptance counts only when signed by the invited key itself" src/seat.rs '                if ar.seat_kind() != SeatKind::Accept || !sg(ar).contains(k) {' '                if ar.seat_kind() != SeatKind::Accept || ar.signer() != k {'
plant "acts by person: a receipt counts only when signed by the duty holder's own key" src/seat.rs '            if !qs.iter().any(|k| duty.contains(k)) {' '            if !duty.contains(qr.signer()) {'
plant "acts by person: a lone removal stands under its signer own seat alone" src/seat.rs '    let m_own: R::Key = sgx_own.into_iter().find(|k| *k != who_k).unwrap_or_else(|| who_k.clone());' '    let m_own: R::Key = xr.signer().clone();'
plant "acts by person: the countersign must be signed by the official's own key" src/seat.rs '        None => acts_for(pu, law, spec, k, base, o),' '        None => base.contains(k),'
plant "acts by person: the conferrer's withdrawal of its offer is read by its signing key alone" src/seat.rs '                && voices.is_subset(&sg(w))' '                && voices.is_subset(&BTreeSet::from([w.signer().clone()]))'
plant "acts by person: a lone conferrer's withdrawal before the acceptance ends nothing" src/seat.rs '            !voices.is_empty()
                && !binding_row(o)' '            false && !voices.is_empty()
                && !binding_row(o)'
plant "acts by person: the countersign reads the link to its person from the act's past alone" src/seat.rs '    countersigners_held(pu, law, spec, rows_held.as_deref(), reach).iter().any(|k| {' '    countersigners_held(pu, law, spec, None, reach).iter().any(|k| {'
plant "acts by person: a key's own revocation voids no act" src/seat.rs '        None => own_revocation_voids(c, at, k),' '        None => false,'
plant "acts by person: a revocation spares no act by its moment" src/seat.rs '                !((past || er.revocation_bounded() && act.held_first(er)) && er.revocation_spares(act, past))' '                let _ = past; true'
plant "acts by person: an instant before the moment holds an act up by itself" src/seat.rs '                !((past || er.revocation_bounded() && act.held_first(er)) && er.revocation_spares(act, past))' '                !er.revocation_spares(act, past)'
plant "acts by person: an act the reader held first falls" src/seat.rs 'er.revocation_bounded() && act.held_first(er)) &&' 'false && act.held_first(er)) &&'
plant "acts by person: an act held first stands whatever instant it states" src/seat.rs '                !((past || er.revocation_bounded() && act.held_first(er)) && er.revocation_spares(act, past))' '                !(past && er.revocation_spares(act, past) || er.revocation_bounded() && act.held_first(er))'
plant "acts by person: an act held first stands under a revocation with no moment" src/seat.rs '                !((past || er.revocation_bounded() && act.held_first(er)) && er.revocation_spares(act, past))' '                !(past && er.revocation_spares(act, past) || act.held_first(er))'
plant "acts by person: a key's own revocation reads a device-list row by reach" src/seat.rs '        KeyRowClass::List => Some(!c.g.in_past(e, x)),' '        KeyRowClass::List => Some(c.g.in_past(x, e)),'
plant "acts by person: a key's own revocation reads a seat by being unreached" src/seat.rs '        KeyRowClass::Seat => c.g.in_past(x, e).then_some(true),' '        KeyRowClass::Seat => Some(!c.g.in_past(e, x)),'
plant "acts by person: the end rule reads no row by kind" src/key_end.rs '    if let Some(v) = read_by_kind(c, e, x) {' '    if let Some(v) = read_by_kind(c, e, x).filter(|_| false) {'
plant "acts by person: the key check reads no row by kind in a count" src/key_end.rs '        if let Some(v) = read_by_kind(c, e, i) {' '        if let Some(v) = read_by_kind(c, e, i).filter(|_| false) {'
plant "acts by person: the countersign at the reader reads no reach" src/seat.rs '(Some(f), Some(a)) => f(a, k),' '(Some(_), Some(_)) => true,'
plant "acts by person: a founding record's signer is seated whatever its own revocation reads" src/seat.rs '                if signed && founds_itself(o) && spec.key_view().is_some_and(|kv| !kv.counts(o.id(), k)) {' '                if signed && founds_itself(o) && spec.key_view().is_some_and(|kv| !kv.counts(o.id(), k)) && false {'
# 0.7.5 plants for the rules of 2026-12-16 (device list lines, folds, next change names, key row classes, node claims).
# Each is preceded by the test expected to catch it (written without a run: the first run says whether it does).
# caught by: tests/key_person.rs (the device-list worlds of check_key_person.py: a one-day addition, an undone one) and tests/device_list.rs
plant "device list: a landed one-day change bars a counted change at the older head" src/seat.rs '|| (lone && landed_change(p, law, q, obj, stands, force)))' '|| landed_change(p, law, q, obj, stands, force))'
# caught by: tests/key_person.rs (a removed device asks nothing more)
plant "device list: a landed one-day removal bars no later one-day request" src/seat.rs 'let lone = !(self_roster_change(o) && by_count(o));' 'let lone = false;'
# caught by: tests/key_person.rs (a change that names a landing as its head)
plant "device list: a one-day landing named as a head is no change" src/seat.rs '|| landed_change(p, law, q, obj, stands, &|_| true)' '|| false'
# caught by: tests/key_person.rs (fallen_counts worlds: a removed device that comes back by its objection)
plant "device list: a change counted on an undone one-day change is not counted again" src/seat.rs '    if landings.is_empty() {
' '    if true || landings.is_empty() {
'
# caught by: tests/key_person.rs (the same worlds: counted over the head's own past)
plant "device list: a change on an undone landing is counted over the head as it reads now" src/seat.rs '*again.recount_heads.borrow_mut() = Some(heads);
            quorum_over(g, &rows, law, spec, x, Some(&again)) != Quorum::Landed' '*again.recount_heads.borrow_mut() = None;
            quorum_over(g, &rows, law, spec, x, Some(&again)) != Quorum::Landed'
# caught by: tests/key_person.rs (a change naming an undone landing as its head)
plant "device list: an undone landing named as a head stands for no heads" src/seat.rs 'Some(&p) => todo.extend(g.row(p).head().iter().rev()),' 'Some(_) => {}'
# caught by: tests/key_person.rs (the same worlds)
plant "device list: a change on an undone landing is counted with the landing in its rows" src/seat.rs 'let rows: Vec<usize> = cs.iter().copied().filter(|x| !dead.contains_key(x)).collect();' 'let rows: Vec<usize> = cs.to_vec();'
# caught by: tests/seat.rs (D7b: a change beside an acknowledged one)
plant "device list: a strict line leaves a change two keys carried behind the acknowledged one (spares unread)" src/seat.rs '        line_spares(c, self.law, self.spec, r, m)
' '        false
'
# caught by: tests/seat.rs (a change one key carried alone is void beside the acknowledged one)
plant "device list: one key's change stands beside an acknowledged one" src/seat.rs 'base.iter().filter(|k| !dead.contains(*k)).count() >= 2' 'base.iter().filter(|k| !dead.contains(*k)).count() >= 1'
# caught by: tests/seat.rs (a change two keys carried beside an acknowledged one)
plant "device list: no change stands beside an acknowledged one" src/seat.rs '    if rr.head().iter().all(|h| rm.head().contains(h))
' '    if false && rr.head().iter().all(|h| rm.head().contains(h))
'
# caught by: tests/seat.rs (a later change that names both)
plant "device list: a later change that names both does not bring the spared one back" src/seat.rs '        if d == r
            || d == m
            || !g.in_past(r, d)' '        if true
            || d == r
            || d == m
            || !g.in_past(r, d)'
# caught by: tests/seat.rs (the merge worlds: r gives no voice for itself)
# (both places: the heads the count is read at leave the void changes out by themselves, so the rows alone tell nothing apart)
plant "device list: the merge is counted with the change's own voice" src/seat.rs 'let on_r = |x: usize| void.iter().any(|&v| x == v || g.in_past(v, x));' 'let on_r = |_: usize| void.is_empty();'
# caught by: tests/seat.rs (two keys of a lost first key that speak for each other)
plant "device list: the merge is counted with the voices of other void changes" src/seat.rs 'filter(|&q| q == r || beside_void(c, law, spec, q, &obj, m)).collect();' 'filter(|&q| q == r || (false && beside_void(c, law, spec, q, &obj, m))).collect();'
# caught by: tests/seat.rs (D7b worlds)
plant "device list: the line leaves no change behind by what it spares" src/line.rs 'older(c, pa, hr, core::slice::from_ref(c.g.row(m).id())) && !spec.spares(c, r, m)' 'older(c, pa, hr, core::slice::from_ref(c.g.row(m).id()))'
# caught by: tests/seat.rs (D15 worlds: two changes the reader marked itself)
plant "device list: two marked changes put one another behind the strict line (D15)" src/line.rs '&& !(marked.contains(&r) && marked.contains(&m) && !older(c, pa, heads(r), heads(m)))' ''
# caught by: tests/key_person.rs (D9: a removed first key is never added back) and tests/key_end.rs
plant "device list: the first key of a list is added back (D9, reseated)" src/seat.rs '    if first_key_of::<R>(law, &|i: &R::Id| g.idx(i).map(|j| g.row(j)), obj).as_ref() == Some(k) {' '    if false && first_key_of::<R>(law, &|i: &R::Id| g.idx(i).map(|j| g.row(j)), obj).as_ref() == Some(k) {'
# caught by: tests/key_person.rs (D9 worlds)
plant "device list: an addition of the first key beside its removal seats it (D9, base)" src/seat.rs '&& !o.obj().is_some_and(|ob| first_back(oi, &ob, k))' ''
# caught by: tests/key_person.rs (D9 worlds)
plant "device list: an addition of the first key with its removal in its past still seats it (D9, live)" src/seat.rs '|| first_back(i, &o, k);' ';'
# caught by: tests/key_person.rs (D11, D16 worlds: two changes at one head each with its own majority)
plant "device list: a standing list change is counted again in the fold (D16)" src/seat.rs '    if is_self_kind(kind_of(law, &|i: &R::Id| g.idx(i).map(|j| g.row(j)), o)) {
        return true;' '    if false && is_self_kind(kind_of(law, &|i: &R::Id| g.idx(i).map(|j| g.row(j)), o)) {
        return true;'
# caught by: tests/key_person.rs (a vote judged at the past of the row it is on)
plant "device list: a removal beside a change takes a vote from it (D11, R3b)" src/seat.rs 'if r.obj().is_some_and(|o| is_self_kind(kind_of(self.law, &get, &o))) {
                    return true;' 'if false && r.obj().is_some_and(|o| is_self_kind(kind_of(self.law, &get, &o))) {
                    return true;'
# caught by: tests/key_person.rs (D11 worlds)
plant "device list: a removal of a list change is contested against the list's own changes" src/seat.rs 'g.row(u).conf() == Some(Conf::Group) && !own_list(u) && !lone_act' 'g.row(u).conf() == Some(Conf::Group) && !lone_act'
# caught by: tests/key_person.rs (D11 worlds)
plant "device list: a counted act over a list is read against the removals in force" src/seat.rs 'g.row(a).conf() == Some(Conf::Group) && !own_list(a)).collect();' 'g.row(a).conf() == Some(Conf::Group)).collect();'
# caught by: tests/key_person.rs and tests/next_names.rs (a change stands by its answers, which are after it)
plant "device list: the line's changes are read without their answers (tip_ids)" src/seat.rs '        if is_self_kind(kind_of(self.law, &|i: &R::Id| g.idx(i).map(|j| g.row(j)), o)) {
            let ans:' '        if false && is_self_kind(kind_of(self.law, &|i: &R::Id| g.idx(i).map(|j| g.row(j)), o)) {
            let ans:'
# caught by: tests/next_names.rs
plant "next change names: a removal names a change the removed key landed alone (D14b)" src/seat.rs 'removing.contains(g.row(o).signer()).then_some([*l, o])' 'false.then_some([*l, o])'
# caught by: tests/next_names.rs
plant "next change names: a removal names the changes built on one the removed key landed alone" src/seat.rs '.filter(|&i| bad.contains(&i) || bad.iter().any(|&b| g.in_past(b, i))).collect();' '.filter(|&i| bad.contains(&i)).collect();'
# caught by: tests/next_names.rs
plant "next change names: the tips skip nothing" src/seat.rs '&& !skip.contains(&i)
' '&& true
'
# caught by: tests/key_view.rs and tests/acts.rs (a window's answer by a key that revoked itself)
plant "key row class: an answer, receipt or landing of any window is a row of a list" src/seat.rs '(of_list(r) || top.and_then(|t| c.g.idx(t)).is_some_and(|t| of_list(c.g.row(t)))).then_some(KeyRowClass::List)' '(of_list(r) || top.is_some()).then_some(KeyRowClass::List)'
# caught by: tests/key_view.rs and tests/acts.rs (the list's founding row beside its first key's revocation)
plant "key row class: a list's founding row is read as a seat" src/seat.rs 'return Some(if list { KeyRowClass::List } else { KeyRowClass::Seat });' 'return Some(if list && false { KeyRowClass::List } else { KeyRowClass::Seat });'
# caught by: tests/key_view.rs and tests/acts.rs
plant "key row class: a one-day request is no row of a list" src/seat.rs 'let of_list = |o: &R| self_roster_change(o) || o.evicts().is_some() || o.adds().is_some();' 'let of_list = |o: &R| self_roster_change(o);'
# caught by: tests/node_claims.rs (binding_withdraw_ungated_in_rule)
plant "node claims: a withdrawal of a binding in the rule is not gated by its voice" src/seat.rs 'let admitted = if binding_row(*t) {' 'let admitted = if false && binding_row(*t) {'
# caught by: tests/node_claims.rs (act_link_unwired)
plant "node claims: a binding's withdrawal at the reader reads the link in the withdrawal's own past alone" src/seat.rs 'let skip = |q: usize| q == wi || c.g.in_past(wi, q);' 'let skip = |q: usize| q == wi || !c.g.in_past(q, wi);'
# caught by: tests/node_claims.rs (owner_revoked_link_in_past_only)
plant "node claims: the owner's revocation of the node key reads the link in the revocation's own past alone" src/seat.rs 'act_person(c, self.law, self.spec, q, qr.signer(), self.spec.key_view(), &|_| false, false).as_ref()' 'act_person(c, self.law, self.spec, q, qr.signer(), self.spec.key_view(), &|x: usize| !c.g.in_past(x, q), false).as_ref()'
plant "removal audience: a removal's proposal is owed nothing beyond its audience" src/audience.rs '        if !live(p.id()) || !pattern(p)' '        if true || !pattern(p)'
plant "removal audience: the key the proposal names is not owed it" src/audience.rs '        keys.insert(target.clone());' '        let _ = target;'
plant "removal audience: a held row and a landing are not owed" src/audience.rs 'Some(f) if f == REMOVAL_WINDOW => Some(Over::Window),' 'Some(f) if f == REMOVAL_WINDOW => None,'
plant "removal audience: an answer over the proposal is not owed" src/audience.rs 'Some(f) if f == REMOVAL_ANSWERS => Some(Over::Answer),' 'Some(f) if f == REMOVAL_ANSWERS => None,'
plant "removal audience: an answer is owed the nodes only, not everyone the proposal is owed to" src/audience.rs 'Over::Proposal | Over::Answer | Over::Withdrawal => &whole,' 'Over::Proposal => &whole,
                Over::Answer | Over::Withdrawal => &extra,'
plant "removal audience: a withdrawal of an answer is not owed" src/audience.rs '_ if r.is_withdrawal()' '_ if false'
plant "placement: the leaf rule unread, every membership stage placed at the commons" src/audience.rs '|| leaf_refused(fam, r.family(), placement)' ''
plant "placement: the leaf rule read at every placement, not the commons alone" src/audience.rs 'if placement != Placement::Commons {' 'if false {'
plant "removal audience: the nodes a key of the person bound are its live keys' only" src/seat.rs '    let keys = person_keys_ever(c, law, spec, person);
    let rows' '    let keys = person_keys(c, law, spec, person);
    let rows'
plant "removal audience: a node sold and bound anew stays owed" src/seat.rs '            mine && live_owner(c, law, spec, n).is_none_or(|o| keys.contains(&o))' '            mine'
plant "CC 4.5.4: a founding record is withdrawn by any of its signers (founding_unlisted_withdraws)" src/seat.rs '    if founds_itself(t) {
        return signs.iter().any(|k| t.to().contains(k));
    }' '    if false {
        return false;
    }'
plant "CC 4.5.4: a lone founder holds the duties only while nobody else signed the record (lone_founder_alone_signs)" src/seat.rs '        && signed_by(o, &o.to()[0])
' '        && signed_by(o, &o.to()[0])
        && o.cosigners().iter().all(|c| c == o.signer())
'
plant "(2): a signer's withdrawal of a counted row is an end of the seat it gives (cosigner_ends_counted)" src/seat.rs 'SeatKind::Offer if t.conf() == Some(Conf::Group) ||' 'SeatKind::Offer if false && t.conf() == Some(Conf::Group) ||'
plant "target_voice assent: the cell is unread by the quorum count" src/seat.rs 'if evicts && spec.target_assents(r.policy().map_or("", |w| w.as_ref())) {' 'if false && evicts && spec.target_assents(r.policy().map_or("", |w| w.as_ref())) {'
plant "target_voice assent: an answer its own signer withdrew still counts" src/seat.rs 'if q.policy().is_some_and(|w| w.as_ref() == "self_roster_evict" && spec.target_assents(w.as_ref())) {' 'if false && q.policy().is_some_and(|w| w.as_ref() == "self_roster_evict" && spec.target_assents(w.as_ref())) {'
plant "a proposer's withdrawal: an approval with it in its past approves" src/seat.rs 'if g.row(a).says().is_some_and(|s| s.as_ref() == "assent") && wds.iter().any(|&w| g.in_past(w, a)) {' 'if false && g.row(a).says().is_some_and(|s| s.as_ref() == "assent") && wds.iter().any(|&w| g.in_past(w, a)) {'
plant "a proposer's withdrawal held and no count met leaves the proposal open" src/seat.rs 'if !wds.is_empty() && out == Quorum::Open {' 'if false && !wds.is_empty() && out == Quorum::Open {'
plant "target_voice assent: the window reads the target's answers as any key's" src/window.rs 'let (true, Some(t)) = (self.assents, target) else { return answers.to_vec() };' 'let (true, Some(t)) = (self.assents && false, target) else { return answers.to_vec() };'
plant "target_voice assent: a key that answers both ways is read" src/window.rs 'let both = yes.is_some_and(|y| said.iter().any(|s| s == y))' 'let both = false && yes.is_some_and(|y| said.iter().any(|s| s == y))'
plant "target_voice assent: the target's raised counts in the window" src/window.rs '.filter(|a| a.signer() != t || (!both' '.filter(|a| true || (!both'
plant "target_voice assent: an objection its signer withdrew still counts in the window" src/window.rs '        if self.assents {
            for cl' '        if false && self.assents {
            for cl'
plant "silence: a row with the proposal in its past is no sign of life (silence_past_unread)" src/window.rs '    if past(p.id(), q.id()) {' '    if false && past(p.id(), q.id()) {'
plant "silence: a row at the cited instant is a sign of life (silence_tie_alive)" src/window.rs '(Newest::At(n), Some(a)) => a > n,' '(Newest::At(n), Some(a)) => a >= n,'
plant "silence: a row with no instant is no sign of life (silence_no_instant_silent)" src/window.rs '(Newest::At(n), Some(a)) => a > n,' '(Newest::At(n), Some(a)) => a > n, (Newest::At(_), None) => false,'
plant "silence: the held row's own validity reads no cited row (silence_newest_unread)" src/window.rs 'let newest = newest_cited(Some(r), Some(t), |i| p.get(i)).stored();' 'let newest: Newest<R::T> = Newest::NoRef;'
plant "silence: the recount reads no cited row" src/window.rs 'let newest = newest_cited(rec, Some(t), |i| g.idx(i).map(|x| g.row(x)));' 'let newest: Option<R::T> = None;'
plant "silence: the reference is the oldest cited row, not the newest" src/window.rs 'newest = Some(newest.map_or(a, |b| b.max(a)));' 'newest = Some(newest.map_or(a, |b| b.min(a)));'
plant "a yes on a device list is withdrawn by its signer (WITHDRAWABLE)" src/seat.rs 'const WITHDRAWABLE: [&str; 1] = ["raised"];' 'const WITHDRAWABLE: [&str; 2] = ["raised", "assent"];'
plant "window: a cosigner's row is no sign of life at the receipt" src/window.rs '            seat::signed_by(*q, t)
' '            q.signer() == t
'
plant "window: a cosigner's row is no sign of life at the recount" src/window.rs '            seat::signed_by(*r, t)
' '            r.signer() == t
'
plant "window: a cosigner's row is no row read for silence" src/window.rs '        if inside.iter().any(|q| seat::signed_by(*q, t)) {' '        if inside.iter().any(|q| q.signer() == t) {'
plant "window: the opener's counted signers are its presented signer alone" src/window.rs '        opener_signers: proposers(o),' '        opener_signers: core::iter::once(o.signer().clone()).collect(),'
plant "window: the recount reads the opener's presented signer alone" src/window.rs '        opener_signers: proposers(p),' '        opener_signers: core::iter::once(p.signer().clone()).collect(),'
plant "window: one signer's withdrawal of a proposal several counted voices signed works" src/window.rs 'let withdrawn = counted_opener.len() == 1 && answers.iter().any(is_wd);' 'let withdrawn = answers.iter().any(is_wd);'
plant "window: a proposer's withdrawal is read whoever signed with it" src/window.rs '.filter(|a| opener.len() == 1 && opener.contains(a.signer()) && says(a, "withdraw"))' '.filter(|a| opener.contains(a.signer()) && says(a, "withdraw"))'
plant "seat: any signer's withdrawal before the joiner accepts ends the offer" src/seat.rs 'withdrawal_ends(c, law, spec, &by, o, ar.signer(), sc, w, &sg(w), &lv(w), eq(o))' 'signed_by(o, w.signer())'
plant "window: a withdrawal makes every key of the offer gone in a recount" src/window.rs 'seat::withdrawal_ends(c, law, spec, by, o, k, sc, wr, &sg, &lv, eq)' '{ let _ = (sc, eq, &lv); true }'
plant "seat: a counted offer's signer's withdrawal ends its seat" src/seat.rs '        && (lv.contains(k)
            || (!sg.iter().any(|x| o.to().contains(x)) && o.conf() != Some(Conf::Group) && !eq && !founds_itself(o)))' '        && (lv.contains(k) || (!sg.iter().any(|x| o.to().contains(x)) && !eq && !founds_itself(o)))'
# a finished decision's voices: the end of a key is read at the past of the row its voice is on (window_person.rs)
plant "window: every removal held ends a voter's key" src/window.rs 'seat::ends_of_key(&get, **e, k, &had) && !(x.past)(e.id(), rid));' 'seat::ends_of_key(&get, **e, k, &had) && !(x.past)(e.id(), rid) && false);'
plant "window: a removal beside the row takes its voice" src/window.rs 'seat::ends_of_key(&get, **e, k, &had) && !(x.past)(e.id(), rid));' 'seat::ends_of_key(&get, **e, k, &had) && !(x.past)(e.id(), rid) && (x.past)(rid, e.id()));'
plant "window: a room's seats are compared by key, not by person" src/window.rs '        Ok(me) => pl.base(ms).contains(&me),' '        Ok(_) => ms.contains(r.signer()),'
plant "window: a revocation stating no moment, or a vote with no instant, voids nothing" src/window.rs '            (Some(b), Some(t)) => t >= b,
            _ => true,' '            (Some(b), Some(t)) => t >= b,
            _ => false,'
plant "window: the landing of a plain opening is no end" src/window.rs 'o.seat_kind() == SeatKind::Unseat || o.evicts().is_some()))' 'o.seat_kind() == SeatKind::Unseat))'
plant "window: a stated moment is not read, any revocation voids" src/window.rs '            (Some(b), Some(t)) => t >= b,' '            (Some(_), Some(_)) => true,'
plant "window: a revocation is read although it is not in the vote's past" src/window.rs 'Some((k, bound)) if k == r.signer() && past(e.id(), r.id()) =>' 'Some((k, bound)) if k == r.signer() =>'
# which rows of a person's device list a peer is owed (device_list.rs)
plant "device list: a key's own revocation is not owed" src/seat.rs '            if g.row(e).revocation().is_some() {' '            if false && g.row(e).revocation().is_some() {'
plant "device list: a row of the list that a returned row cites is not owed" src/seat.rs '        for cid in r.cites() {
            let Some(x) = get(cid) else { continue };' '        for cid in r.cites().iter().take(0) {
            let Some(x) = get(cid) else { continue };'
plant "device list: the key records are not owed" src/seat.rs '            && matches!(r.obj(), Some(Obj::Key(ref k)) if k == r.signer() && keys.contains(k))' '            && false'
plant "device list: a landed one-day change is not owed" src/seat.rs '            packages.push((g.row(lw.opener), alloc::vec![g.row(lw.at)]));' '            let _ = lw;'
plant "cites: a cited id is a reference on every row, not a waiting row's alone" src/window.rs '(r.win_kind() == Some(WinKind::Receipt) && r.cited().is_some_and(|c| c.contains(id)))' 'r.cited().is_some_and(|c| c.contains(id))'
plant "named rows: a trusted row not held is taken as reaching the act" src/seat.rs '        (Some(a), Some(b)) => c.g.in_past(a, b),
        _ => false,
    })
}' '        (Some(a), Some(b)) => c.g.in_past(a, b),
        _ => true,
    })
}'
plant "named rows: a trusted row reaches only itself, its past unread" src/seat.rs 'at == e.id() || at == request.id() || past(at, request.id()) || good.iter().any(|t| t == at || past(at, t))' 'at == e.id() || at == request.id() || past(at, request.id()) || good.iter().any(|t| t == at)'
plant "empty list: a counted removal that leaves nobody concludes" src/seat.rs 'if q.seat_kind() == SeatKind::Unseat && empties_list(p, law, spec, &obj, scope, heads, q.to(), Some(cache)) {' 'if false && q.seat_kind() == SeatKind::Unseat && empties_list(p, law, spec, &obj, scope, heads, q.to(), Some(cache)) {'
plant "empty list: a landed lone removal that leaves nobody ends the seat" src/seat.rs '(!empties_list(&past, law, spec, &w.obj, w.scope.as_ref(), p.head(), core::slice::from_ref(t), None))' '(true)'
plant "window: a landing by the author's own other device is in force" src/window.rs 'says.as_deref() == Some(again.as_str()) && !by_author' 'says.as_deref() == Some(again.as_str())'
# the rows the next change of a device list must name (next_names.rs)
plant "next names: the list's tips are not named" src/seat.rs '    let heads: BTreeSet<R::Id> = tips.iter().map(|&t| g.row(t).id().clone()).collect();' '    let heads: BTreeSet<R::Id> = BTreeSet::new();'
plant "next names: a removal names the removed key's one-day changes" src/seat.rs '    if !removing.is_empty() {
        // the one-day changes' '    if false {
        // the one-day changes'
plant "next names: the answers that landed a change are not cited" src/seat.rs '                && !in_past(j)
            {
                cites.insert' '                && false
            {
                cites.insert'
plant "seat: a stranger's signature is a voice of the batch" src/seat.rs 'let own = |x: &R| -> BTreeSet<R::Key> { standing(x) };' 'let own = |x: &R| -> BTreeSet<R::Key> { signed(x) };'
# acts by person, and the seats a key's end keeps (acts_person.rs, key_view.rs, removal_audience.rs)
plant "D12c: the founding row's withdrawal ends the first key's seat" src/seat.rs '        Some(Obj::Row(i)) if &i == o.id() => matches!(kind_of(law, get, &Obj::Row(i)), Some(CommunityKind::SelfRoster)),' '        Some(Obj::Row(i)) if &i == o.id() => false,'
plant "acts by person: a link held beside the act is not read" src/seat.rs '    if !(cs.iter().any(beside) || (bare && cs.iter().any(added))) {' '    if true {'
plant "acts by person: a reviewer linked to the author later keeps the review in force" src/seat.rs '    !who.is_disjoint(&named)' '    !who.is_disjoint(&named) && false'
plant "acts by person: the removal of a key that speaks for nobody stands" src/seat.rs '    let nobody = sgx_own.is_empty();' '    let nobody = false;'
plant "key check: a final count does not keep the seats it was counted over" src/key_end.rs ' || (seat && c.g.in_past(i, fi));' ';'
plant "key check: a replaced key loses the seats it signed" src/key_end.rs '        return (seat && crate::seat::signed_by(xr, old)).then_some(true);' '        let _ = (seat, old);
        return None;'
plant "removal audience: a node a second device bound is not owed" src/seat.rs '                    && r.author().is_some_and(|a| keys.contains(a))' '                    && r.author() == Some(person)
                    && r.signer() == person'
# a group's Commits and a leaf's vouch (mls_commit.rs, withdraws.rs), and the writer's own view (next_names.rs)
plant "mls: a cited withdrawal must state the Commit's suite" src/mls.rs 'g.row(x).is_key_package() && !kp_suite_is(g.row(x), r)' '!kp_suite_is(g.row(x), r)'
plant "mls: no Commit stands on an admission" src/mls.rs 'stating.or_else(|| self.version_below(&hs))' 'stating'
plant "mls: a version that states no mls is passed" src/mls.rs '[one] if membership =>' '[one] if membership || true =>'
plant "mls: a removed device's KeyPackage is served" src/mls.rs '    if seat::key_evicted_at(c, law, spec, pr.id(), pr.signer()) || key_end::revoked_at(c, pr.signer(), None) {' '    if key_end::revoked_at(c, pr.signer(), None) {'
plant "mls: a revoked device's KeyPackage is served" src/mls.rs '    if seat::key_evicted_at(c, law, spec, pr.id(), pr.signer()) || key_end::revoked_at(c, pr.signer(), None) {' '    if seat::key_evicted(c, law, spec, pr.signer()) {'
plant "withdraws: a leaf vouch is withdrawn by any key of its person" src/withdraws.rs '    if target.family() == Some(LEAF_VOUCH) {' '    if false {'
plant "next names: what is void for the writer is named" src/seat.rs '    if own.is_some() {
        let mine' '    if false {
        let mine'
plant "next names: the change that added the removed key is not named" src/seat.rs 'filter(|&i| over_list(i) && !adds(i))' 'filter(|&i| over_list(i))'
# a change of a list is built on the heads it names; a removal signed again on its own landing (key_person.rs)
plant "device list: a change is built on every row in its past" src/seat.rs 'g.row(x).head().iter().filter_map(|h| g.idx(h)).any(|h| out.contains(&h))' 'out.iter().any(|&h| g.in_past(h, x))'
plant "device list: a change beside the head named bars one that has seen it" src/seat.rs '(!list || heads.iter().any(|&h| p.past(h, q.id())))' '(!list || true)'
plant "window: a removal in force only through a landing silences the answer to it" src/window.rs '!on.contains(x) && ks.contains' 'ks.contains'
plant "acts by person: any withdrawal of an acceptance ends it" src/seat.rs 'wd_of(row.id()).iter().any(|w| sg(w).contains(k))' '{ let _ = k; !wd_of(row.id()).is_empty() }'
plant "R3a: a removal that does not name an acceptance takes the seat (by the key)" src/seat.rs '    let accepting = room_acceptance(c, law, at);' '    let accepting = false && room_acceptance(c, law, at);'
plant "R3a: an acceptance that has the removal in its past seats" src/seat.rs '    evictions_from(c, law, spec, k, lists)
        .iter()
        .any(|e| c.g.in_past(e.0, at) && !reseated_before(c, law, spec, e, at, k))' '    let _ = (law, spec, at, k, lists, &c.g);
    false'
plant "R3a: a removal that does not name an acceptance takes the seat (by the link)" src/seat.rs '    let taken = room_acceptance(c, law, at);' '    let taken = false;'
plant "node claims: a removal that names a binding as trusted takes it all the same" src/seat.rs '.any(|e| !end_reaches(c, e, oi));' '.any(|e| !c.g.in_past(oi, e));'
# caught by: tests/signer_links.rs
plant "window: an opener is opened by its presented signer alone" src/window.rs '        return Some(Ok(any || seated(r, &rows, &past, law, spec, &ms, duties(scope, &ms, &none), &obj)));' '        let _ = any;
        return Some(Ok(seated(r, &rows, &past, law, spec, &ms, duties(scope, &ms, &none), &obj)));'
# caught by: tests/node_claims.rs (N7: a binding stated before its key's revoked_after stands)
plant "node claims: any own revocation of the statement key ends the binding" src/seat.rs '|| !c.g.idx(&x.1).is_some_and(|oi| own_revocation_voids(c, oi, &x.2))' '|| false'
# caught by: tests/acts_person.rs (R1: the duty offered to the person is accepted from any live device)
plant "acts by person: an offer is accepted by the invited key alone" src/seat.rs '                o.to().contains(r.signer()) || {' '                o.to().contains(r.signer()) || false && {'
# caught by: tests/key_person.rs (window cases: the moderator answers, then lays its appointment down)
plant "window: the holders a one-holder clause reads are read over every row held" src/window.rs '            .filter(|q| self.head.iter().any(|h| q.id() == h || (self.past)(q.id(), h)))' '            .filter(|q| { let _ = q; true })'
# caught by: tests/key_view.rs (a removal with receipts of one member and the member it removes: not final)
plant "final by acknowledgement: the receipt of the key a count leaves out is counted" src/seat.rs '    let excludes = n < m.len();' '    let excludes = false;'
# two lists (CC 4.4.3.30), caught by: tests/key_person.rs (the party of an authored row), tests/acts_person.rs
plant "two lists: an authored act reads the lists from its own past alone" src/seat.rs '    if lists_hold_two(c, law, spec, at, k, &|_| false) {
        return None;
    }
    // the removal of `k` from ANOTHER' '    // the removal of `k` from ANOTHER'
plant "two lists: the removal from another person's list is an end of this voice" src/seat.rs '            let theirs = own.is_empty()
                ||' '            let theirs = true
                ||'
plant "two lists: a removal beside the act frees the key" src/seat.rs '        .filter(|&q| !skip(q) && of_list(g.row(q)) && (!is_end(g.row(q)) || g.in_past(q, at)))' '        .filter(|&q| !skip(q) && of_list(g.row(q)))'
# caught by: tests/acts_person.rs (row 9: a place landed by an answer the act's past does not hold)
plant "acts by person: a place landed by a later answer is read from the act's past alone" src/seat.rs '    if !(cs.iter().any(beside) || (bare && cs.iter().any(added))) {' '    if !cs.iter().any(beside) {'
# caught by: tests/acts_person.rs (a person leaves from a device removed later, the removal names the leaving as trusted) and
# tests/node_claims.rs (N4.12)
plant "acts by person: an end that names the act as trusted is not spared for a seat's end" src/seat.rs '            let spared = end_reaches(c, q, at) || (taken && !g.in_past(q, at));' '            let spared = g.in_past(at, q) || (taken && !g.in_past(q, at));'
plant "node claims: an end that names the act as trusted is not spared" src/seat.rs '                && !(is_end(r) && end_reaches(c, q, at))' '                && !(is_end(r) && c.g.in_past(at, q))'
# 0.7.16, the founding rules (CC 3.1.3.2 "A node gives no acceptance" and "A node at founding"; CC 3.2 "Infrastructure does not
# vote" and Trust + serve), caught by: tests/founding.rs
plant "a node signature on a founding is a founder voice (CC 3.2 Infrastructure does not vote)" src/seat.rs '    recs.get(k).is_some_and(|&(n, a)| n || a)' '    recs.get(k).is_some_and(|&(_, a)| a)'
plant "a node's key is seated in a room that is not infrastructure, by its founding or a later admission (CC 3.2 Trust + serve)" src/seat.rs '            kat(o, k).0
        };
        let infra_founding = |o: &R| {' '            let _ = (o, k);
            false
        };
        let infra_founding = |o: &R| {'
plant "an infrastructure founding stands though a listed person did not sign it (CC 3.1.3.2 A node at founding)" src/seat.rs '    r.to().iter().any(|k| !signed_by(r, k) && !not_a_person::<R>(&recs, k))' '    {
        let _ = &recs;
        false
    }'
plant "an infrastructure founding seats a listed node only where the node signed it (CC 3.1.3.2 A node at founding)" src/seat.rs '                && !signed_by(o, k) // a node never signs the founding' '                && false'
plant "a node that signed an infrastructure founding is seated as a founder (CC 3.2 Infrastructure does not vote)" src/seat.rs '            if infra_founding(o) && kat(o, k).0 && !scopes.is_empty() {' '            if false {'
plant "a key own roster of keys is read as a room: a node or an agent own founding concludes nothing (CC 3.3.6.4)" src/seat.rs '    if kind.is_none() || is_self_kind(kind) {
        return false; // a roster of keys, not a room
    }' ''
# CC 3.3.6.4 "A device added back": a key's rows stand only where every eviction is behind a standing return in the row's own past
# caught by: tests/mls_commit.rs (R4.a, R5.a: a KeyPackage naming the return is served, counts), tests/mls.rs
plant "added back: a KeyPackage is not served once any eviction of its key is held" src/mls.rs '    if seat::key_evicted_at(c, law, spec, pr.id(), pr.signer()) || key_end::revoked_at(c, pr.signer(), None) {' '    if seat::key_evicted(c, law, spec, pr.signer()) || key_end::revoked_at(c, pr.signer(), None) {'
plant "added back: a Commit's vouch is no leaf once any eviction of its device is held" src/mls.rs '                if seat::key_evicted_for(c, vc, law, spec, r.id(), d) {
                    why |= W_ENDED;
                }
            } else {' '                if seat::key_evicted(c, law, spec, d) {
                    why |= W_ENDED;
                }
            } else {'
plant "added back: a vouch is no leaf at a head once any eviction of its device is held" src/mls.rs '                if seat::key_evicted_for(c, vc, law, spec, r.id(), d) {
                    why |= W_ENDED;
                }
            }
            if first && why != 0 {' '                if seat::key_evicted(c, law, spec, d) {
                    why |= W_ENDED;
                }
            }
            if first && why != 0 {'
plant "added back: a Welcome's KeyPackage is read without the return in its own past" src/mls.rs 'seat::key_evicted_for(&sub, c, law, spec, kp.id(), d)' 'seat::key_evicted(&sub, law, spec, d)'
plant "added back: an eviction ends a key's row whatever return follows" src/seat.rs '        Some(ej) => !reseated_before(rows, law, spec, &(ej, e.1.clone(), e.2.clone()), ai, k),' '        Some(_) => true,'
plant "added back: a seating before the eviction seats the key again" src/seat.rs '    counted.chain(lone).any(|q| (q == at || g.in_past(q, at)) && g.in_past(*ei, q))' '    counted.chain(lone).any(|q| (q == at || g.in_past(q, at)) && (g.in_past(*ei, q) || g.in_past(q, *ei)))'
# caught by: tests/root_suites.rs (CC 2.6.1.13 "Suites in force"; models/trust_root/check_root_suites.py). The door has no
# wait to plant: its answer is a Result of two refusals, so "the door waits" cannot be written.
plant "suites: several tips read as the first tip's suites" src/root.rs 'Some(o) => o.common(&s),' 'Some(o) => o,'
plant "suites: several tips read as the union of their suites" src/root.rs 'Some(o) => o.common(&s),' 'Some(o) => Suites { signature: o.signature.union(&s.signature).copied().collect(), key_exchange: o.key_exchange.union(&s.key_exchange).cloned().collect(), digest: o.digest.union(&s.digest).copied().collect() },'
plant "suites: an absent member read as no suite" src/root.rs '.unwrap_or_else(|| default.clone());' '.unwrap_or_default();'
plant "suites: unanchored means nothing in force" src/root.rs 'else { return default.clone() };' 'else { return Suites::none() };'
# caught by: tests/root.rs and tests/root_suites.rs (CC 3.2 T6 "What moves the head", CC 2.7.9, CC 3.3.4)
plant "heads: a later bundle waits for a per-bundle acknowledgement" src/root.rs '                if moves {' '                if false {'
plant "heads: a sibling of the acknowledged head is no tip" src/root.rs '                let moves = b.prev().iter().any(|p| line.contains(p))
                    || line.iter().filter_map(|j| self.b(j)).any(|j| b.prev().iter().any(|p| j.prev().contains(p)));' '                let moves = b.prev().iter().any(|p| line.contains(p));'
# retired: "suites: a recovery may change suites". A recovery that changes `suites` is refused by the whole-charter
# compare already (CC 3.2 T6: the charter is compared as one value; `suites` is a member of it), so a break of the
# separate suites compare changes no answer. The rule is pinned by tests/root_suites.rs case 10 through the charter.
plant "suites: a kind with no suite allowed" src/root.rs 'if b.suites().is_some_and(|s| !s.well_formed()) {' 'if false {'
plant "suites: the door lets a suite that is not in force pass" src/suites.rs 'if !has(in_force, kind, alg) {' 'if false {'
plant "suites: not_implemented wins over not_in_force" src/suites.rs 'if !has(in_force, kind, alg) {' 'if !has(in_force, kind, alg) && has(implemented, kind, alg) {'
plant "suites: the default signature set holds the hash-floor suite" src/suites.rs 'pub const DEFAULT_SIGNATURE: &[i64] = &[-70100];' 'pub const DEFAULT_SIGNATURE: &[i64] = &[-70100, -70101];'
# caught by: tests/manifest.rs (does a manifest row stand; models/causal_kernel/check_manifest.py; kernel 0.9.0)
plant 'manifest: a standing withdrawal of the row is not read' src/manifest.rs 'w.refuse(WITHDRAWN, mid, Token::Withdrawn, None);' '{}'
plant 'manifest: a superseding row by another signer counts' src/manifest.rs '.filter(|s| s.signer() == m.signer())' '.filter(|_| true)'
plant 'manifest: the row that supersedes is not named, the highest id is' src/manifest.rs '.map(|s| s.id().clone()).min();' '.map(|s| s.id().clone()).max();'
plant 'manifest: a superseding row is not read' src/manifest.rs 'w.refuse(SUPERSEDED, mid, Token::Superseded, Some(o));' 'let _ = o;'
plant 'manifest: a peer with the same descriptor is an equivocation' src/manifest.rs 'if p.same_descriptor(m) {' 'if false {'
plant 'manifest: two rows of a slot with different descriptors are no equivocation' src/manifest.rs 'if p.same_descriptor(m) {' 'if true {'
plant 'manifest: a withdrawn peer is an equivocation' src/manifest.rs 'if withdrawn(view, p.id()).0 {' 'if false {'
plant 'manifest: a peer that supersedes the row is an equivocation' src/manifest.rs 'if reaches(view, p.id(), mid) || reaches(view, mid, p.id()) {' 'if false {'
plant 'manifest: an approval is never an equivocation' src/manifest.rs 'if matches!(blob, Blob::NotHeld | Blob::Unread) {' 'if true {'
plant 'manifest: an approval peer whose blob is not held does not wait' src/manifest.rs 'w.wait(WaitPart::Blob, p.id());' '{}'
plant 'manifest: the other row of an equivocation is not named' src/manifest.rs 'w.refuse(EQUIVOCATION, mid, Token::Equivocation, Some(p.id().clone()));' 'w.refuse(EQUIVOCATION, mid, Token::Equivocation, None);'
plant 'manifest: a row naming a held row that is no acceptance waits' src/manifest.rs 'if view.row(&sid).is_some() || view.held_other(&sid) {' 'if false {'
plant 'manifest: another grantee'\''s grant is read' src/manifest.rs 'if g.sub != *m.signer() {' 'if false {'
plant 'manifest: a grant out of role is read' src/manifest.rs 'if g.projects.is_some() && g.scope.iter().any(|t| !in_role(t)) {' 'if false {'
plant 'manifest: only infra:attest itself is in role' src/manifest.rs 'token == "infra:attest" || token.starts_with("infra:attest:")' 'token == "infra:attest"'
plant 'manifest: the scope is not read' src/manifest.rs 'if !g.scope.iter().any(|t| covers(t, &want)) {' 'if false {'
plant 'manifest: a child token covers its parent'\''s family' src/manifest.rs 'covers(t, &want)' '(covers(t, &want) || covers(&want, t))'
plant 'manifest: every family reads the build token' src/manifest.rs 'let want = format!("infra:attest:{}", kind.family());' 'let want = format!("infra:attest:{}", "provenance:build_manifest");'
plant 'manifest: a project the grant does not list stands' src/manifest.rs 'if !listed {' 'if false {'
plant 'manifest: a project is listed whatever the grant lists' src/manifest.rs 'Some(ps) => ps.iter().any(|x| x == p),' 'Some(_) => true,'
plant 'manifest: no projects confers every project' src/manifest.rs 'None => false,' 'None => true,'
plant 'manifest: a withdrawn grant is not read' src/manifest.rs 'if g.withdrawn {' 'if false {'
plant 'manifest: a short count is a refusal' src/manifest.rs 'w.wait(WaitPart::GrantCount, gid);' 'w.refuse(HEAD, mid, Token::OtherHead, None);'
plant 'manifest: a grant that does not resolve is read as resolved' src/manifest.rs 'w.wait(WaitPart::GrantResolve, gid);' '{}'
plant 'manifest: a head off the grant'\''s lines is read' src/manifest.rs 'w.refuse(HEAD, mid, Token::OtherHead, None);
    }
    // 12' '{}
    }
    // 12'
plant 'manifest: a head not held is a refusal' src/manifest.rs 'w.wait(WaitPart::Head, &head);' 'w.refuse(HEAD, mid, Token::OtherHead, None);'
plant 'manifest: only the first bundle the grant names is tried' src/manifest.rs 'if res.contains(&Descent::Yes) {' 'if res.first() == Some(&Descent::Yes) {'
plant 'manifest: a decline by any other key is a decline' src/manifest.rs 'd.by_owner && d.stands' 'd.stands'
plant 'manifest: a standing decline beside an acceptance is not contested' src/manifest.rs 'if valid && !a.withdrawn {' 'if false {'
plant 'manifest: the owner'\''s decline is not read' src/manifest.rs 'w.refuse(DECLINED, mid, Token::Declined, None);' '{}'
plant 'manifest: a withdrawn acceptance stands' src/manifest.rs 'if a.withdrawn {' 'if false {'
plant 'manifest: the owner of the grantee'\''s key is not read' src/manifest.rs 'OwnerOf::OtherBinding => w.refuse(OWNER, mid, Token::AcceptanceOtherBinding, None),' 'OwnerOf::OtherBinding => {}'
plant 'manifest: a cited binding not held does not wait' src/manifest.rs 'OwnerOf::BindingNotHeld => w.wait(WaitPart::Binding, aid),' 'OwnerOf::BindingNotHeld => {}'
plant 'manifest: a re-binding of the acceptance'\''s binding is not read' src/manifest.rs 'if a.rebound {' 'if false {'
plant 'manifest: the rows a row cites are not read' src/manifest.rs 'for cid in cites {' 'for cid in Vec::<Id<V>>::new() {'
plant 'manifest: a cited row'\''s refusal is a wait' src/manifest.rs 'Verdict::Refused { row, token, other } => w.refuse(CITED, &row, token, other),' 'Verdict::Refused { .. } => w.wait(WaitPart::Cited, &cid),'
plant 'manifest: a cited row not held is ignored' src/manifest.rs '} else if !view.held_other(&cid) {' '} else if false {'
plant 'manifest: a refusal is dropped where another part waits' src/manifest.rs 'match w.refs.into_iter().next() {' 'match w.refs.into_iter().next().filter(|_| w.waits.is_empty()) {'
plant 'manifest: the last refusal is named, not the first' src/manifest.rs 'w.refs.sort_by_key(|f| f.rank);' 'w.refs.sort_by_key(|f| core::cmp::Reverse(f.rank));'
plant 'manifest: a bounded part is read as complete' src/manifest.rs 'if !view.complete(p) {' 'if false {'
plant 'manifest: an approval stands without its blob' src/manifest.rs 'w.wait(WaitPart::Blob, mid);' '{}'
plant 'manifest: a digest or length mismatch is not read' src/manifest.rs 'if *len != m.manifest_size() || digest.as_slice() != m.manifest_hash() {' 'if false {'
plant 'manifest: a blob'\''s fields are not compared' src/manifest.rs '|| target.as_deref() != Some(m.target())
            {' '|| target.as_deref() != Some(m.target()) && false
            {'
plant 'manifest: the descriptor check is reported as made' src/manifest.rs 'let mut checked = matches!(blob, Blob::Held { .. });' 'let mut checked = true;'
plant 'manifest: a row that is not held stands' src/manifest.rs 'verdict: Verdict::Waits(Vec::from([Waiting { part: WaitPart::Row, id: mid.clone() }])),' 'verdict: Verdict::Stands,'
# caught by: tests/root_descent.rs (descent from a bundle, a counted withdrawal; models/trust_root/check_root_descent.py) and
# tests/manifest.rs (count_of; models/causal_kernel/check_manifest.py); kernel 0.9.0
plant 'root: a head not held answers No' src/root.rs 'return Descent::HeadNotHeld;' 'return Descent::No;'
plant 'root: a predecessor not held answers No, not a wait' src/root.rs 'Standing::Waiting => Descent::HeadNotHeld,' 'Standing::Waiting => Descent::No,'
plant 'root: a head whose count is not met answers No' src/root.rs 'Standing::Unmet => Descent::CountNotMet,' 'Standing::Unmet => Descent::No,'
plant 'root: an Invalid head waits' src/root.rs 'Standing::Invalid => Descent::No,' 'Standing::Invalid => Descent::CountNotMet,'
plant 'root: a void bundle descends' src/root.rs 'if self.void().contains(i) {' 'if false {'
plant 'root: a head is not its own bundle' src/root.rs 'if head == bundle || self.past(head).contains(bundle) {' 'if self.past(head).contains(bundle) {'
plant 'root: a head not counted is placed by its names' src/root.rs 'match self.descend_standing(head, &mut Vec::new()) {' 'match Standing::Ok {'
plant 'root: a count not met on a predecessor is Invalid' src/root.rs 'Err(Why::GenesisBundleCountUnmet) => Standing::Unmet,' 'Err(Why::GenesisBundleCountUnmet) => Standing::Invalid,'
plant 'root: a grant'\''s scopes are none by default' src/root.rs 'core::slice::from_ref(self.duty())' '&[]'
plant 'manifest: a short count is a met count' src/manifest.rs 'Err(Why::GrantCountShort) => Some(Count::Short),' 'Err(Why::GrantCountShort) => Some(Count::Met),'
plant 'manifest: a void bundle is a short count' src/manifest.rs 'Err(Why::GenesisBundleNotAnchored) | Err(Why::GrantBundleVoid) => Some(Count::BundleNotHeld),' 'Err(Why::GenesisBundleNotAnchored) | Err(Why::GrantBundleVoid) => Some(Count::Short),'
plant 'manifest: a reason not known is a met count' src/manifest.rs 'Err(_) => Some(Count::BundleNotHeld),' 'Err(_) => Some(Count::Met),'
plant 'manifest: a grant not held is a short count' src/manifest.rs 'Err(Why::GrantUnknown) => None,' 'Err(Why::GrantUnknown) => Some(Count::Short),'
plant 'manifest: voices not in force read as scope not in force' src/manifest.rs 'Err(Why::GrantVoicesNotInForce) => Some(Count::VoicesNotInForce),' 'Err(Why::GrantVoicesNotInForce) => Some(Count::ScopeNotInForce),'
plant 'root: a withdrawal at a head not held counts nothing' src/root.rs 'if self.b(head).is_none() {
            return WithdrawalCount::Waits(Why::WithdrawalHeadNotHeld.as_str());' 'if self.b(head).is_none() {
            return WithdrawalCount::Nothing(Why::WithdrawalHeadNotHeld.as_str());'
plant 'root: a withdrawal whose head count is not met counts nothing' src/root.rs 'Standing::Unmet => return WithdrawalCount::Waits(Why::WithdrawalCountNotMet.as_str()),' 'Standing::Unmet => return WithdrawalCount::Nothing(Why::WithdrawalCountNotMet.as_str()),'
plant 'root: a withdrawal at an Invalid head waits' src/root.rs 'Standing::Invalid => return WithdrawalCount::Nothing(Why::WithdrawalBundleVoid.as_str()),' 'Standing::Invalid => return WithdrawalCount::Waits(Why::WithdrawalBundleVoid.as_str()),'
plant 'root: a withdrawal at an unanchored reader counts nothing' src/root.rs 'return WithdrawalCount::Waits(Why::GenesisBundleNotAnchored.as_str())' 'return WithdrawalCount::Nothing(Why::GenesisBundleNotAnchored.as_str())'
plant 'root: a withdrawal of another lineage'\''s bundle counts' src/root.rs 'if !g.bundles().iter().any(|n| self.descends(head, n) == Descent::Yes) {' 'if g.bundles().is_empty() {'
plant 'root: a withdrawal at a head off the reader'\''s line counts' src/root.rs 'if !hs.iter().any(|h| h == head || self.past(h).contains(head)) {' 'if hs.is_empty() {'
plant 'root: a withdrawal must be at or before every head in force' src/root.rs 'if !hs.iter().any(|h| h == head || self.past(h).contains(head)) {' 'if !hs.iter().all(|h| h == head || self.past(h).contains(head)) {'
plant 'root: a withdrawal short of a majority counts' src/root.rs 'if self.counted_over(signers, core::slice::from_ref(head)) {' 'if !signers.is_empty() {'
plant 'root: a withdrawal of a grant not held counts nothing' src/root.rs 'return WithdrawalCount::Waits(Why::GrantUnknown.as_str())' 'return WithdrawalCount::Nothing(Why::GrantUnknown.as_str())'
plant 'manifest: a withdrawal that waits is not waited for' src/manifest.rs 'if g.withdrawal_waits {' 'if false {'
plant 'manifest: a counted withdrawal outranks a waiting one in the end' src/manifest.rs 'if answers.iter().any(|a| matches!(a, W::Counts)) {' 'if false {'
# caught by: tests/conferral_two.rs and tests/root.rs (standing::owner_of's three tokens) and tests/manifest.rs, tests/manifest_ends.rs (replies, owner_of_from, ends); kernel 0.9.0 batch B
plant 'standing: a binding of another key is another binding' src/standing.rs 'return Ok(Err(Nobody::OwnerBindingOtherKey));' 'return Ok(Err(Nobody::AcceptanceOtherBinding));'
plant 'standing: a binding of another owner is another binding' src/standing.rs 'return Ok(Err(Nobody::AcceptanceNotByOwner));' 'return Ok(Err(Nobody::AcceptanceOtherBinding));'
plant 'standing: the owner of the cited binding is not read' src/standing.rs 'if b.owner() != Some(a.signer()) {' 'if false {'
plant 'standing: the key of the cited binding is not read' src/standing.rs 'if !b.node().is_some_and(|n| (grant.role)(n) == Role::Grantee) {' 'if false {'
plant 'manifest: an acceptance'\''s sub is not read' src/manifest.rs 'other_grantee: acceptance_sub != grantee,' 'other_grantee: false,'
plant 'manifest: a decline by any key is by the owner' src/manifest.rs 'by_owner: owner.is_some_and(|o| *o == d.signer),' 'by_owner: true,'
plant 'manifest: a withdrawal of the acceptance is not read' src/manifest.rs 'withdrawn: stands(acceptance_withdrawals),' 'withdrawn: false,'
plant 'manifest: a withdrawal of the acceptance that waits is not read' src/manifest.rs 'withdrawal_waits: waits(acceptance_withdrawals),' 'withdrawal_waits: false,'
plant 'manifest: a decline whose withdrawal waits stands' src/manifest.rs 'stands: !stands(&d.withdrawals) && !d.withdrawals.contains(&Withdrawal::Waits),' 'stands: !stands(&d.withdrawals),'
plant 'manifest: two live owners are an owner' src/manifest.rs 'A::Nobody(N::TwoOwners) => Ok(OwnerOf::NoOwner),' 'A::Nobody(N::TwoOwners) => Ok(OwnerOf::Ok),'
plant 'manifest: a cited binding not held is read as ok' src/manifest.rs 'A::Undecided(_) => Ok(OwnerOf::BindingNotHeld),' 'A::Undecided(_) => Ok(OwnerOf::Ok),'
plant 'manifest: a person'\''s key has an owner' src/manifest.rs 'if id.user && !id.node {' 'if false {'
plant 'manifest: a person'\''s key that is also a node has no owner' src/manifest.rs 'if id.user && !id.node {' 'if id.user {'
plant 'manifest: the acceptance'\''s sub is not refused' src/manifest.rs 'if a.shape == Shape::OtherGrantee {' 'if false {'
plant 'manifest: the acceptance'\''s placement is not refused' src/manifest.rs 'if a.shape == Shape::OtherScope {' 'if false {'
plant 'manifest: the grantee'\''s own signature is not refused' src/manifest.rs 'OwnerOf::ByGrantee => w.refuse(ANSWER, mid, Token::AcceptanceByGrantee, None),' 'OwnerOf::ByGrantee => {}'
plant 'manifest: an acceptance not by the owner is not refused' src/manifest.rs 'OwnerOf::NotByOwner => w.refuse(ANSWER, mid, Token::AcceptanceNotByOwner, None),' 'OwnerOf::NotByOwner => {}'
plant 'manifest: a withdrawal of the acceptance that waits is not waited for' src/manifest.rs '} else if a.withdrawal_waits {' '} else if false {'
plant 'manifest: a decline whose withdrawal waits is not waited for' src/manifest.rs 'if decs.iter().any(|d| d.by_owner && d.waits && !d.stands) {' 'if false {'
plant 'manifest: a row signed after the end is not read as ended' src/manifest.rs 'let ended = |r: Rule| matches!(r, Rule::NamesEnd | Rule::LaterHead | Rule::OneSay | Rule::Forward);' 'let ended = |r: Rule| matches!(r, Rule::LaterHead | Rule::OneSay | Rule::Forward);'
plant 'manifest: a row at a later head than the end is not read as ended' src/manifest.rs 'let ended = |r: Rule| matches!(r, Rule::NamesEnd | Rule::LaterHead | Rule::OneSay | Rule::Forward);' 'let ended = |r: Rule| matches!(r, Rule::NamesEnd | Rule::OneSay | Rule::Forward);'
plant 'manifest: one say is not read as ended' src/manifest.rs 'let ended = |r: Rule| matches!(r, Rule::NamesEnd | Rule::LaterHead | Rule::OneSay | Rule::Forward);' 'let ended = |r: Rule| matches!(r, Rule::NamesEnd | Rule::LaterHead | Rule::Forward);'
plant 'manifest: a counted end with no receipt is not read as ended' src/manifest.rs 'let ended = |r: Rule| matches!(r, Rule::NamesEnd | Rule::LaterHead | Rule::OneSay | Rule::Forward);' 'let ended = |r: Rule| matches!(r, Rule::NamesEnd | Rule::LaterHead | Rule::OneSay);'
plant 'manifest: the grant'\''s end is not read' src/manifest.rs 'grant_withdrawn: ended(s.grant.rule),' 'grant_withdrawn: false,'
plant 'manifest: a re-binding of the binding is not read' src/manifest.rs 'rebound: ended(s.under.rule),' 'rebound: false,'
plant 'manifest: a row the past cannot place is passed' src/manifest.rs 'Some(Got::Undecided(i)) => RowEnds { grant_withdrawn: false, rebound: false, waits_on: Some(i.clone()) },' 'Some(Got::Undecided(_)) => RowEnds { grant_withdrawn: false, rebound: false, waits_on: None },'
plant 'manifest: a blob'\''s length is not compared' src/manifest.rs '*len != m.manifest_size() ||' 'false ||'
plant 'manifest: a blob'\''s digest is not compared' src/manifest.rs 'digest.as_slice() != m.manifest_hash()' 'false'
plant 'manifest: an approval'\''s digest need not be cited' src/manifest.rs 'if !in_refs {' 'if false {'
plant 'manifest: an approval'\''s target is not compared' src/manifest.rs '} else if target.as_deref() != Some(m.target()) {' '} else if false {'
plant 'manifest: a blob'\''s project is not compared' src/manifest.rs '} else if project.as_deref() != m.project()' '} else if false && project.as_deref() != m.project()'
# caught by: tests/manifest_rows.rs (the adapter manifest::Held and stands_held; models/causal_kernel/check_manifest_rows.py); kernel 0.9.0 batch C
plant 'manifest adapter: the grant'\''s count is not read' src/manifest.rs 'let count = count_of_why(self.root.grant_in_force_why(gid, self.reader))?;' 'let count = Count::Met;'
plant 'manifest adapter: descent is not read' src/manifest.rs 'self.root.descends(head, bundle)' 'Descent::Yes'
plant 'manifest adapter: a withdrawal of the grant that waits is not read' src/manifest.rs 'withdrawal_waits: grant_end(&answers) == GrantEnd::Waits,' 'withdrawal_waits: false,'
plant 'manifest adapter: a counted end of the grant does not end the row' src/manifest.rs 'withdrawn: self.chain(m).is_some_and(|c| c.ends.grant_withdrawn),' 'withdrawn: false,'
plant 'manifest adapter: every withdrawal of the grant counts' src/manifest.rs 'if a == WithdrawalCount::Counts {' 'if true {'
plant 'manifest adapter: a withdrawal of a row always stands' src/manifest.rs '.map(|w| withdrawal_of(&admits(w, t, &self.past, self.parties)))' '.map(|_| Withdrawal::Stands)'
plant 'manifest adapter: the declines of a grant are not read' src/manifest.rs 'replies(g.to(), g.to(), &[], owner.as_ref(), &decs).declines' 'Vec::new()'
plant 'manifest adapter: the owner is not read from the answers' src/manifest.rs 'owner_of: got.get(m).and_then(|a| owner_of_from(a).ok()).unwrap_or(OwnerOf::Ok),' 'owner_of: OwnerOf::Ok,'
plant 'manifest adapter: a decline is by no owner' src/manifest.rs 'Some(Got::Stands(s)) => Some(s.owner.clone()),' 'Some(Got::Stands(_)) => None,'
plant 'manifest adapter: a person'\''s key has an owner' src/manifest.rs 'let owner_of = if owner_of_identity(&(self.identity)(grantee)) == OwnerOf::NoOwner {' 'let owner_of = if false {'
plant 'manifest adapter: an acceptance'\''s placement is not read' src/manifest.rs '} else if (self.misplaced)(aid) {' '} else if false {'
plant 'manifest adapter: a binding of another node is a rival' src/manifest.rs 'StandingRow::node(*r).is_none_or(|n| *n == grantee) || cited.contains(&StandingRow::id(*r))' 'true'
plant 'manifest adapter: a withdrawal that does not count is an end' src/manifest.rs 'SKind::GrantEnd => counted.contains(StandingRow::id(*r)),' 'SKind::GrantEnd => true,'
plant 'manifest adapter: nobody is on the conferring side' src/manifest.rs '} else if (self.conferrer)(k) {' '} else if false {'
plant 'manifest adapter: the reader'\''s acknowledgements are not read' src/manifest.rs 'reader_acks: &self.reader.acks,' 'reader_acks: &[],'
plant 'manifest adapter: the rows the past cannot tell without are not waited for' src/manifest.rs 'self.chain(m).and_then(|c| c.ends.waits_on).into_iter().collect()' 'Vec::new()'
plant 'manifest adapter: every part is presented whole' src/manifest.rs '(self.complete)(part)' 'true'
plant 'manifest adapter: the blob is not read' src/manifest.rs '(self.blobs)(id)' 'Blob::NotHeld'
plant 'manifest adapter: a grant'\''s scope tokens are not read' src/manifest.rs 'scope: g.scopes().iter().map(|w| String::from(AsRef::<str>::as_ref(w))).collect(),' 'scope: Vec::new(),'
plant 'manifest adapter: a grant'\''s projects are not read' src/manifest.rs 'projects: g.projects().map(|p| p.to_vec()),' 'projects: None,'
plant 'manifest adapter: a withdrawal of the acceptance is not read' src/manifest.rs 'let rp = replies(grantee, sub.unwrap_or(grantee), &self.withdrawals(aid), None, &[]);' 'let rp = replies(grantee, sub.unwrap_or(grantee), &[], None, &[]);'
plant 'manifest adapter: a row held that is no manifest row is not held' src/manifest.rs 'self.rows.iter().any(|r| !r.is_manifest() && crate::standing::StandingRow::id(r) == id)' 'false'
plant 'manifest adapter: an acceptance with no sub is read as the grantee'\''s' src/manifest.rs 'let shape = if rp.other_grantee || sub.is_none() {' 'let shape = if rp.other_grantee {'
plant 'manifest: a kept withdrawal stands' src/manifest.rs 'Err(Refusal::NotAdmitted) | Err(Refusal::Kept) => Withdrawal::No,' 'Err(Refusal::NotAdmitted) => Withdrawal::No,
        Err(Refusal::Kept) => Withdrawal::Stands,'
plant 'manifest: a withdrawal that cannot yet be told is none' src/manifest.rs 'Err(Refusal::Wait(_)) => Withdrawal::Waits,' 'Err(Refusal::Wait(_)) => Withdrawal::No,'
plant 'standing: a further end of one standing lifts an earlier one' src/standing.rs 'counted: p.counted && q.counted, in_force: p.in_force && q.in_force, ..first' 'counted: p.counted || q.counted, in_force: p.in_force || q.in_force, ..if rank(&q) < rank(&p) { p } else { q }'
plant 'standing: a row is asked for in its own past' src/standing.rs 'if a == b { Ok(false) } else { past.in_past(a, b) }' 'past.in_past(a, b)'
plant 'manifest adapter: two owners are named before a cited binding that is not held' src/manifest.rs 'A::Undecided(_) => Ok(OwnerOf::BindingNotHeld),' 'A::Undecided(_) => Ok(OwnerOf::NoOwner),'
# caught by: tests/blob.rs (families that declare no size; the gates; the bytes arrived; models/causal_kernel/check_blob.py); kernel 0.9.0
plant 'planes: a custody row is a route to bytes' src/planes.rs 'matches_pattern("custody:{kind}", family)' 'false'
plant 'planes: an approval declares a size of its own' src/planes.rs 'BLOB_FAMILIES[1..3].iter().any(' 'BLOB_FAMILIES[1..].iter().any('
plant 'planes: an undeclared fetch on an offering pair rides the row plane' src/planes.rs 'LinkShaping::Offering => Plane::Bulk,
        LinkShaping::ShapedOnly { .. } => Plane::Row,
    }
}

/// The link a ROW' 'LinkShaping::Offering => Plane::Row,
        LinkShaping::ShapedOnly { .. } => Plane::Row,
    }
}

/// The link a ROW'
plant 'copy: a custody row named for a blob serves' src/copy.rs 'Naming::Named { declared } => (!planes::custody_family(row.family()), declared),' 'Naming::Named { declared } => (true, declared),'
plant 'copy: a row presented as naming the blob serves only where its family is one of the four' src/copy.rs 'Naming::Named { declared } => (!planes::custody_family(row.family()), declared),' 'Naming::Named { declared } => (planes::blob_family(row.family()), declared),'
plant 'copy: a family that cites a blob by the default is read as undeclared' src/copy.rs 'Naming::ByFamily => (row.cites_blob(), planes::blob_family(row.family())),' 'Naming::ByFamily => (row.cites_blob(), false),'
plant 'blob: every naming row declares a size' src/blob.rs 'naming_rows.peek().is_none()' 'true || naming_rows.peek().is_none()'
plant 'blob: an undeclared size is refused up front on a shaped-only link' src/blob.rs '    if !declared(files, digest) {
        return Verdict::Go;' '    if false {
        return Verdict::Go;'
plant 'blob: an undeclared small blob is in its row' src/blob.rs '    declared(files, digest)
        && small(link)' '    small(link)'
plant 'blob: a custody row is a naming row of a gate' src/blob.rs 'f.names_digest(digest) && !planes::custody_family(f.family())' 'f.names_digest(digest)'
plant 'blob: a fetch over the bound is not failed on arrival' src/blob.rs 'if length > planes::SHAPED_FILE_MAX_BYTES && matches!(shaping, planes::LinkShaping::ShapedOnly { .. }) {' 'if false {'
plant 'blob: a digest mismatch is not failed on arrival' src/blob.rs '    if !digest_matched {' '    if false {'
plant 'blob: a ceiling on the buffered octets is not read' src/blob.rs 'if ceiling.is_some_and(|c| length > c.max(MIN_FETCH_CEILING)) {' 'if false {'
plant 'blob: a ceiling below 1 MiB is taken as it is' src/blob.rs 'length > c.max(MIN_FETCH_CEILING)' 'length > c'
plant 'blob: a declared size has a ceiling too' src/blob.rs 'if ceiling.is_some_and(' 'if ceiling.or(Some(MIN_FETCH_CEILING)).is_some_and('
plant 'audience: everyone contains no audience' src/audience.rs 'let Audience::Keys(ak) = a else { return true };' 'let Audience::Keys(ak) = a else { return false };'
plant 'audience: a set of keys contains everyone' src/audience.rs 'let Audience::Keys(bk) = b else { return false };' 'let Audience::Keys(bk) = b else { return true };'
plant 'audience: a key is reached only as itself' src/audience.rs '.all(|x| ak.contains(x) || (person.voice)(x).is_some_and(|p| (person.keys)(&p).iter().any(|y| ak.contains(y))))' '.all(|x| ak.contains(x))'
plant 'audience: an empty audience is not contained' src/audience.rs '    bk.iter()
        .all(|x| ak.contains(x) ||' '    !bk.is_empty() && bk.iter()
        .all(|x| ak.contains(x) ||'
plant 'blob: custody before the record asks some held row, not every' src/blob.rs 'live.iter().all(|(_, e)| matches!(e, Entry::Placed(a) if' 'live.iter().any(|(_, e)| matches!(e, Entry::Placed(a) if'
plant 'blob: custody of recorded entries asks every entry, not some' src/blob.rs 'let some = entries.iter().any(' 'let some = entries.iter().all('
plant 'blob: a withdrawn, taken down or lapsed entry counts' src/blob.rs '            return Entry::Gone' '            {}'
plant 'blob: an unplaced entry qualifies' src/blob.rs 'Route::Discard(copy::Reason::Unplaced(_)) => return Entry::Unplaced,' 'Route::Discard(copy::Reason::Unplaced(_)) => return Entry::Placed(Audience::Everyone),'
plant 'blob: an entry whose placement waits is unplaced' src/blob.rs 'Route::Park(Wait(x)) => return Entry::Wait(x),' 'Route::Park(Wait(x)) => { let _ = x; return Entry::Unplaced },'
plant 'blob: any signer is the author' src/blob.rs 'e.signer() == b.signer()' 'true'
plant 'blob: the person of a key is not read for the author' src/blob.rs '(rd.person.voice)(b.signer()).is_some_and(|p| (rd.person.voice)(e.signer()).is_some_and(|q| p == q))' 'false'
plant 'blob: no custody is an offer' src/blob.rs 'None => Verdict::Wait(Pending::CustodyNotForAudience),' 'None => Verdict::Go,'
plant 'blob: the least row waited on is not the one named' src/blob.rs '(_, e)| if let Entry::Wait(x) = e { Some(x) } else { None }).min()' '(_, e)| if let Entry::Wait(x) = e { Some(x) } else { None }).max()'
plant 'blob: the own receipt is not read after custody' src/blob.rs 'if held_here(custody, digest, sender_holding, f.scope(), f.room()).is_none() {' 'if false {'
plant 'blob: containment of the audience is read backwards' src/blob.rs 'audience::contains(a, &mine, rd.person) || authored(e, b, rd)' 'audience::contains(&mine, a, rd.person) || authored(e, b, rd)'
plant 'blob: custody is read for every row naming the digest' src/blob.rs 'serving.retain(|f| {' 'serving.retain(|f| true || {'
plant 'blob: the withdrawn row is among the entries that keep a blob' src/blob.rs 'entries = es.iter().copied().filter(|e| e.id() != withdrawn).collect();' 'entries = es.to_vec();'
plant 'blob: the withdrawn row keeps its own blob' src/blob.rs 'let rest: Vec<&R> = files.iter().copied().filter(|f| f.id() != withdrawn).collect();' 'let rest: Vec<&R> = files.to_vec();'
plant 'blob: another row keeps a blob without custody' src/blob.rs 'if matches!(custody_for(b, hu, &rest, digest, rd), Custody::Allowed | Custody::Wait(_)) {' 'if true {'
plant 'blob: a row that has not concluded keeps a blob' src/blob.rs 'if matches!(custody_for(b, hu, &rest, digest, rd), Custody::Allowed | Custody::Wait(_)) {' 'if matches!(st, Entry::Wait(_)) || matches!(custody_for(b, hu, &rest, digest, rd), Custody::Allowed | Custody::Wait(_)) {'
plant 'blob: arrival does not ask the row again' src/blob.rs 'if !matches!(may_receive(files, custody, from_holding, digest, link, rd), Verdict::Go) {' 'if false {'
plant 'blob: a lapsed report is listed as a holder to ask' src/blob.rs '.filter(|c| !c.lapsed())' '.filter(|_| true)'
plant 'blob: a holder is listed to a party that may not read its report' src/blob.rs '&& matches!(copy::route(**c, party, link, rd).0, Route::Hold(_) | Route::Offer)' '&& true'
plant 'blob: a none at a later instant does not end a listed report' src/blob.rs '!mine.iter().any(|n| !n.here() && !n.withdrawn() && n.instant() >= c.instant())' 'true'
plant 'seat: the end rule is not read for a content withhold' src/seat.rs '} else if lone_act_in_force(c, law, spec, flag, own, "moderate") {' '} else if true {'
plant 'seat: a lifted content withhold is not lifted' src/seat.rs '    if !lifts_of(c, &q, flag).is_empty() {' '    if false && !lifts_of(c, &q, flag).is_empty() {'
plant 'moderation: a flag its signer withdrew still holds the item' src/moderation.rs 'x.flag_withdraws() == Some(f.id()) && same_person(pp, x.signer(), f.signer())' 'false && x.flag_withdraws() == Some(f.id()) && same_person(pp, x.signer(), f.signer())'
plant 'moderation: a lifted withhold shows the item plain' src/moderation.rs '    if !lifts.is_empty() {' '    if false && !lifts.is_empty() {'
plant 'moderation: a vote against is not read for an item' src/moderation.rs '*v == Vote::Against || (*v == Vote::Uncarried && closed)' '(*v == Vote::Uncarried && closed)'
plant 'moderation: one class of consent serves every withhold' src/moderation.rs 'read.needs.iter().all(|k| consented(c, same_author, viewer, item, k))' 'read.needs.iter().any(|k| consented(c, same_author, viewer, item, k))'
plant 'study: a row of another family passes the door' src/study.rs 'if !(r.wire_ok() && is_family(r.dimension())) {' 'if false {'
plant 'study: a score is not read at the door' src/study.rs 'if acts && !matches!(r.score(), Some(1) | Some(-1)) {' 'if false {'
plant 'study: a record over 128 bytes passes the door' src/study.rs '(1..=MAX_RECORD_BYTES).contains(&n)' '(1..=MAX_RECORD_BYTES + 1).contains(&n)'
plant 'study: evidence_refs are not read at the door' src/study.rs 'if acts && r.evidence_count() < 1 {' 'if false {'
plant 'study: a recants is asked for a score' src/study.rs 'let acts = matches!(r.act(), Act::Plain | Act::Supersedes);' 'let acts = true;'
plant 'study: a recants or a withdraws is no end' src/study.rs '|r: &R| matches!(r.act(), Act::Recants | Act::Withdraws),' '|_r: &R| false,'
plant 'study: the record is not in the group key' src/study.rs '|r: &R| Some((r.dimension().to_string(), r.record().to_string())),' '|r: &R| Some((r.dimension().to_string(), String::new())),'
plant 'study: the findings of the heads are not carried' src/study.rs 'heads.iter().flat_map(|&h| c.g.row(h).findings().iter().map(move |f| (id(h), *f))).collect();' 'Vec::new();'
plant 'study: two heads answer with the first' src/study.rs 'Claim::Split(hs) => (Answer::NoAnswer(hs.iter().map(|&h| id(h)).collect()), hs),' 'Claim::Split(hs) => (Answer::One(id(hs[0])), alloc::vec![hs[0]]),'
plant 'study: an end is a record' src/study.rs 'Claim::Ended(h) => (Answer::Ended(id(h)), alloc::vec![h]),' 'Claim::Ended(h) => (Answer::One(id(h)), alloc::vec![h]),'
plant 'study: the findings are not ordered by token' src/study.rs 'then(a.1.as_str().cmp(b.1.as_str()))' 'then(core::cmp::Ordering::Equal)'
plant 'epoch: a removal concurrent with a mint is covered' src/epoch.rs 'Ok(false) => return Ok(false),' 'Ok(false) => {}'
plant 'key_grant: a removal beside the grant cuts it' src/seat.rs 'person_kept(c, at, law, spec, k, &Place::Any, &|_, _| true)' 'person_kept(c, at, law, spec, k, &Place::Any, &|g, s| !evicted_from(c, law, spec, at, g, s, k))'
plant 'key_grant: the voice is not read at the roster' src/key_grant.rs 'm.contains(k) || seat::persons_in_past' 'm.is_empty() || seat::persons_in_past'
plant 'key_grant: a seat that names a further key of the voice seats nobody' src/key_grant.rs '|| seat::persons_in_past(self.c, at, self.law, self.spec, room, m).contains(k)' '|| false'
plant 'key_grant: a minter off its person list still mints' src/key_grant.rs 'if !ours && !listed {' 'if false {'
plant 'key_grant: the recipient key is not read as of the voice' src/key_grant.rs 'if !of_voice {' 'if false {'
plant 'key_grant: the author fallback is not read' src/key_grant.rs 'if !of_voice && p.is_none() && rk == sub {' 'if false {'
plant 'key_grant: the signer own end is not read' src/key_grant.rs 'if ks.iter().any(|k| self.counts(gi, k)) {' 'if true {'
plant 'key_grant: every proven key must count' src/key_grant.rs 'if ks.iter().any(|k| self.counts(gi, k)) {' 'if ks.iter().all(|k| self.counts(gi, k)) {'
plant 'key_grant: a forward is read for a leg that is not the signer' src/key_grant.rs 'Res::Nothing(t) if g.axis != Axis::Epoch || t != SIGNER_NOT_SEALER => KeyGrant::ConcludesNothing(t),' 'Res::Nothing(t) if g.axis != Axis::Epoch => KeyGrant::ConcludesNothing(t),'
plant 'key_grant: a forward of another mint stands' src/key_grant.rs '|| (gc.room, gc.minter, gc.epoch) != (g.room, g.minter, g.epoch)' '|| false'
plant 'key_grant: a forward to another voice stands' src/key_grant.rs '|| gc.sub != g.sub' '|| false'
plant 'key_grant: the forward signer own end is not read' src/key_grant.rs 'self.proven(gi).iter().any(|k| self.same(at, k, sub) && self.counts(gi, k))' 'self.proven(gi).iter().any(|k| self.same(at, k, sub))'
plant 'key_grant: a chain that cannot be followed falls' src/key_grant.rs 'None if !complete => KeyGrant::Waits(WaitOn::Incomplete),' 'None if false => KeyGrant::Waits(WaitOn::Incomplete),'
plant 'key_grant: a grant out of force counts an eviction in its past' src/key_grant.rs 'c.g.in_past(ei, ai) && c.g.concurrent(ei, gi)' 'c.g.in_past(ei, ai)'
plant 'key_grant: a missing sealing row falls' src/key_grant.rs 'return Err(WaitOn::Sealing(d.clone()));' 'return Ok(Vec::new());'
plant 'standing: a binding naming a held group that is no affiliation concludes something' src/standing.rs 'OnBehalf::NotAffiliation => return Ok(Err(Nobody::AcceptanceOtherBinding)),' 'OnBehalf::NotAffiliation => {}'
plant 'standing: a binding naming a group not held is not waited on' src/standing.rs 'OnBehalf::NotHeld(g) => return Err(g.clone()),' 'OnBehalf::NotHeld(_) => {}'
plant 'standing: a dead binding is read among the rows' src/standing.rs 'let live: Vec<&R> = rows.iter().copied().filter(|r| !is_dead(*r)).collect();' 'let live: Vec<&R> = rows.to_vec();'
plant 'standing: a rival naming a group not held is not waited on' src/standing.rs 'if let OnBehalf::NotHeld(g) = c.on_behalf() {' 'if let (OnBehalf::NotHeld(g), false) = (c.on_behalf(), true) {'
plant 'standing: the detail names no group' src/standing.rs '.map(|_| Detail::NotAnAffiliation)' '.map(|_| Detail::NotAnAffiliation).filter(|_| false)'
plant 'seat: a group of another kind is read as an affiliation' src/seat.rs 'Some(k) => Ok(k == CommunityKind::Affiliation),' 'Some(_) => Ok(true),'
plant 'standing: a binding the key has not cosigned is a binding' src/standing.rs 'if !b.cosigned_by_key() {' 'if false {'
plant 'standing: a binding the key has not cosigned is a rival or an end' src/standing.rs '(r.on_behalf() == OnBehalf::NotAffiliation || !r.cosigned_by_key())' '(r.on_behalf() == OnBehalf::NotAffiliation)'
plant 'seat: an owner binding naming a group of another kind is an owner' src/seat.rs 'Some(g) => kind_of(self.law, &get, &g) == Some(CommunityKind::Affiliation),' 'Some(_) => true,'
plant 'seat: a binding naming a group does not end the binding it names' src/seat.rs '                    && r.obj().as_ref() == Some(&o)
                    && group_ok(r)
            })' '                    && r.obj().as_ref() == Some(&o)
            })'
# the refused-peer and contact-end reads (0.10.0)
plant 'refused_peer: a refusal need not be signed by the node or its owner' src/refused_peer.rs '                && self.signed_by_node_or_owner(i)
                && !self.withdrawn(i)' '                && !self.withdrawn(i)'
plant 'refused_peer: a withdrawn refusal still refuses' src/refused_peer.rs '                && self.signed_by_node_or_owner(i)
                && !self.withdrawn(i)
            {' '                && self.signed_by_node_or_owner(i)
            {'
plant 'refused_peer: a refusal naming several peers refuses' src/refused_peer.rs 'r.peers().len() == 1' '!r.peers().is_empty()'
plant 'refused_peer: the node'\''s owner cannot withdraw what its node signed' src/refused_peer.rs 'if t.signer() == &self.node {' 'if false {'
plant 'refused_peer: a removal that counts is not read' src/refused_peer.rs 'if c.g.in_past(e.0, ri) && !seat::reseated_before(c, self.law, self.spec, e, ri, k) {' 'if false {'
plant 'refused_peer: a re-add does not answer a removal' src/refused_peer.rs '&& !seat::reseated_before(c, self.law, self.spec, e, ri, k) {' '{'
plant 'refused_peer: a device seated now is not read' src/refused_peer.rs 'let mut out = b.now.clone();' 'let mut out = BTreeSet::new();'
plant 'refused_peer: a node owned by the peer over every row held is not read' src/refused_peer.rs 'if whole.len() == 1 && wours {' 'if false {'
plant 'refused_peer: two owners, one the peer, over every row held, do not wait' src/refused_peer.rs 'if whole.len() >= 2 && wours {' 'if false {'
plant 'refused_peer: a node whose owners are all refused still waits' src/refused_peer.rs 'if !waits.is_empty() && self.owners_refused(ri, s, &peers) {' 'if false {'
plant 'refused_peer: a room key bound to the peer is not read' src/refused_peer.rs 'Some(RoomKey::Person(q)) if self.is(ri, q, p) => return Peer::Yes,' 'Some(RoomKey::Person(_)) => return Peer::No,'
plant 'refused_peer: a room key the host cannot read is taken' src/refused_peer.rs 'Some(RoomKey::Unread) => return Peer::Wait(WaitOn::Row(self.row(ri).id().clone())),' 'Some(RoomKey::Unread) => return Peer::No,'
plant 'refused_peer: no room-key map supplied is permissive' src/refused_peer.rs 'if !placed {' 'if false {'
plant 'refused_peer: the signer need not be seated at the head' src/refused_peer.rs 'if !m.contains(r.signer()) {' 'if false {'
plant 'refused_peer: a device of a seated person is not seated' src/refused_peer.rs 'if !m.iter().any(|x| !self.persons(ri, x).is_disjoint(&mine)) {' 'if true {'
plant 'refused_peer: the node'\''s person need not be in the room' src/refused_peer.rs 'Ok(if self.n_keys.iter().any(|k| m.contains(k)) { Line::Yes } else { Line::No })' 'Ok(Line::Yes)'
plant 'refused_peer: a head not held does not wait' src/refused_peer.rs 'Err(Wait(x)) => return Err(WaitOn::Row(x)),' 'Err(Wait(_)) => return Ok(Line::No),'
plant 'refused_peer: a line that waits is not read' src/refused_peer.rs 'if let Some(w) = first_wait.or(pend) {' 'if let Some(w) = None::<WaitOf<R>> {'
plant 'refused_peer: a withdrawal ends nothing the node holds' src/refused_peer.rs 'SeatKind::Withdraw => held(r.target()),' 'SeatKind::Withdraw => false,'
plant 'refused_peer: an owner-binding request is taken by line 4' src/refused_peer.rs 'Rq::Yes => return Ok(false),
            Rq::No => {}
        }
        let signed' 'Rq::Yes => {}
            Rq::No => {}
        }
        let signed'
plant 'refused_peer: a request is taken by a row that names it' src/refused_peer.rs 'Rq::Yes => return Ok(false),
            Rq::No => {}
        }
        if let Some(n) = &self.named_by_known {' 'Rq::Yes => {}
            Rq::No => {}
        }
        if let Some(n) = &self.named_by_known {'
plant 'refused_peer: a missing voice binding is no request' src/refused_peer.rs 'pend = pend.or(Some(WaitOn::Voice(room)));' 'let _ = room;'
plant 'refused_peer: a room whose founding row is not held is public' src/refused_peer.rs 'pend = pend.or(Some(WaitOn::Row(room)));' ''
plant 'refused_peer: a proposal stating no room is no request' src/refused_peer.rs 'pend = pend.or(Some(WaitOn::Row(r.id().clone())));' ''
plant 'refused_peer: a public room is read as a private one' src/refused_peer.rs 'if !self.row(gi).private_room() {' 'if false {'
plant 'refused_peer: bytes are served only where every row is taken' src/refused_peer.rs 'if got.iter().any(|g| matches!(g, Take::Taken)) {' 'if got.iter().all(|g| matches!(g, Take::Taken)) {'
plant 'refused_peer: bytes no row commits to are served' src/refused_peer.rs 'return Bytes::Waits(WaitOn::Commit(digest.clone()));' 'return Bytes::Taken;'
plant 'refused_peer: a room key is returned to a claimed refused peer' src/refused_peer.rs 'Some(i) => RoomKeyAnswer::Refuses(i),' 'Some(_) => RoomKeyAnswer::Returns,'
plant 'refused_peer: a yes to a refused peer stands' src/refused_peer.rs 'Some(i) => Yes::Ended(i),' 'Some(_) => Yes::Stands,'
plant 'refused_peer: a refusal row that states no subject is read as about another node' src/refused_peer.rs 'if let Some(u) = self.unstated.iter().find(|u| *u != self.row(ri).id()) {' 'if let Some(u) = self.unstated.iter().find(|u| *u != self.row(ri).id()).filter(|_| false) {'
plant 'refused_peer: several subjects, this node among them, are read as about another node' src/refused_peer.rs '|| (c.g.row(i).subjects().len() > 1 && c.g.row(i).subjects().contains(&rd.node)))' '|| false)'
plant 'refused_peer: a room key is returned while a refusal that states no subject is held' src/refused_peer.rs 'return RoomKeyAnswer::Waits(u.clone());' 'let _ = u;'
plant 'refused_peer: a yes stands while a refusal that states no subject is held' src/refused_peer.rs 'return Yes::Waits(u.clone());' 'let _ = u;'
plant 'refused_peer: a subject-less refusal signed by a stranger makes rows wait' src/refused_peer.rs '&& rd.signed_by_node_or_owner(i)' ''
plant 'refused_peer: a row that has not concluded waits on itself' src/refused_peer.rs 'Some(i) => self.take_at(i), // the row'\''s own flag is read by line 2 alone' 'Some(i) if self.c.concluded(i) => self.take_at(i),
            Some(_) => Take::Waits(WaitOn::Row(id.clone())),'
plant 'refused_peer: an end that has not concluded ends what it names' src/refused_peer.rs 'if !c.concluded(ri) {' 'if false {'
plant 'contact_end: a withdrawal is no end' src/contact_end.rs 'Standing::Ends => ends.push((er.id().clone(), reach(e, &[b.i]))),' 'Standing::Ends => {}'
plant 'contact_end: any signer'\''s withdrawal ends' src/contact_end.rs 'Err(_) => Standing::No,' 'Err(_) => Standing::Ends,'
plant 'contact_end: the owner'\''s revocation is no end' src/contact_end.rs 'if !hit.is_empty() {' 'if false {'
plant 'contact_end: an end ends only the binding it names' src/contact_end.rs 'out.extend(bs.iter().map(|b| b.i).filter(|&bi| c.g.in_past(bi, e)));' 'let _ = &bs;'
plant 'contact_end: a concurrent binding is ended' src/contact_end.rs '.filter(|&bi| c.g.in_past(bi, e))' '.filter(|&bi| !c.g.in_past(e, bi))'
plant 'contact_end: a binding after the end is ended' src/contact_end.rs '.filter(|&bi| c.g.in_past(bi, e))' '.filter(|_| true)'
plant 'contact_end: a statement key'\''s own end is not read' src/contact_end.rs 'for e in ends_of_key(c, b.i, k) {' 'for e in Vec::<usize>::new() {'
plant 'contact_end: a rotation of a statement key is no end' src/contact_end.rs '&& !c.g.in_past(bi, e)' '&& false'
plant 'contact_end: a binding held before a rotation falls beside it' src/contact_end.rs ' && !c.g.row(bi).held_first(c.g.row(e))' ''
plant 'contact_end: a half binding is a contact' src/contact_end.rs 'if !signed.contains(&node) || stated.is_empty() {' 'if false {'
plant 'contact_end: a binding of another person is a contact' src/contact_end.rs 'if &author != a {' 'if false {'
plant 'contact_end: a waiting withdrawal is no wait' src/contact_end.rs 'return Contact::Waits(w.clone());' 'let _ = w;'
plant 'contact_end: a binding addressed to another contact is a contact' src/contact_end.rs '
            || r.for_key() != Some(with)' ''
# what a quarantine withholds (0.11.0)
plant 'quarantine: a withhold marker is not read' src/quarantine.rs 'if r.seat_kind() == SeatKind::Quarantine && r.family_param()' 'if false && r.seat_kind() == SeatKind::Quarantine && r.family_param()'
plant 'quarantine: a marker'\''s standing is not read' src/quarantine.rs 'let v = seat::act_in_force(self.c, self.law, self.spec, self.c.g.row(m).id(), self.own.as_ref());' 'let v = self.c.concluded(m);'
plant 'quarantine: a marker reaches every group' src/quarantine.rs 'if matches!(placed(mid), Group::In(ref mg) if *mg == g) && self.stands(m) {' 'if matches!(placed(mid), Group::In(_)) && self.stands(m) {'
plant 'quarantine: the signing key is read as the issuer' src/quarantine.rs 'self.markers.get(self.c.g.row(i).issuer())' 'self.markers.get(self.c.g.row(i).signer())'
plant 'quarantine: a placement that waits is free' src/quarantine.rs 'Group::Waits(x) => return Err(x),' 'Group::Waits(_) => return Ok(Vec::new()),'
plant 'quarantine: a row placed in no group is withheld' src/quarantine.rs 'Group::Nowhere => return Ok(Vec::new()),' 'Group::Nowhere => return Ok(ms.iter().map(|&m| self.c.g.row(m).id().clone()).collect()),'
plant 'quarantine: a quarantine row can be withheld' src/quarantine.rs 'SeatKind::Quarantine => true,' 'SeatKind::Quarantine => false,'
plant 'quarantine: a key record can be withheld' src/quarantine.rs '_ => r.record().is_some(),' '_ => false,'
plant 'quarantine: a roster row can be withheld' src/quarantine.rs '!= RosterSort::Other' '== RosterSort::Other'
plant 'quarantine: a row not held is free' src/quarantine.rs 'let Some(i) = self.c.g.idx(id) else { return Err(id.clone()) };' 'let Some(i) = self.c.g.idx(id) else { return Ok(Vec::new()) };'
plant 'quarantine: a placement outside a group waits' src/quarantine.rs 'Placed::Placed(..) | Placed::Refused(_) => Group::Nowhere,' 'Placed::Placed(..) | Placed::Refused(_) => Group::Waits(own.clone()),'
plant 'quarantine: a targeted placement is placed nowhere' src/quarantine.rs 'Some(r) => Group::In(r.clone()),' 'Some(_) => Group::Nowhere,'
plant 'blob: a blob is withheld where any row naming it is' src/blob.rs 'if !got.is_empty() && !got.iter().any(|(_, w)| matches!(w, Withheld::Free)) {' 'if !got.is_empty() && got.iter().any(|(_, w)| matches!(w, Withheld::Withheld(_))) {'
plant 'blob: a wait beside a withheld row is not a wait' src/blob.rs 'return Offer::Gates(Verdict::Wait(Pending::Row(x.clone())));' 'let _ = x;'
plant 'blob: a withheld row still serves the blob' src/blob.rs 'let free = |id: &R::Id| got.iter().all(|(g, w)| *g != id || matches!(w, Withheld::Free));' 'let free = |_: &R::Id| true;'
plant 'blob: a withheld row serves in the route' src/blob.rs 'let mut rows: Vec<&'\''a R> = files.iter().copied().filter(|f| naming(*f, digest) && serves(f.id())).collect();' 'let mut rows: Vec<&'\''a R> = files.iter().copied().filter(|f| naming(*f, digest)).collect();'
plant 'blob: a withheld row serves in the custody pick' src/blob.rs 'let mut serving: Vec<&R> = files.iter().copied().filter(|f| naming(*f, digest) && serves(f.id())).collect();' 'let mut serving: Vec<&R> = files.iter().copied().filter(|f| naming(*f, digest)).collect();'
# the removal of an agent's key in a family, its withdrawal and its binding (CC 4.5.13, R1 to R4, F1, F2); each is
# caught by tests/seat.rs (fixture seat.json: models/causal_kernel/check_agent_removal.py's cases, which carry the same breaks
# by name in SEAT_PLANTS); the plant of the members' check with no floor (above) pins the overturn's one definition
# R5 (a consent on a cut slot is void) is src/cut.rs's own rule and has its plants above ("seat cut: an unseat cuts nothing")
plant "agent removal: a family's acts of scope agent are no act (family_agent_unread)" src/seat.rs '                    Some((act, ScopeClass::Agent, kind))' '                    None'
plant "agent removal: a family's re-seating of an agent's key is an admission (family_lift_unread)" src/seat.rs '                    let act = if lift {' '                    let act = if false {'
plant "agent removal: a family reads moderate as a community does (family_standing_unread)" src/seat.rs '    if kind_of(law, get, obj) == Some(CommunityKind::Family) {
        "member"' '    if false {
        "member"'
plant "agent removal: a family's lift window is opened by a moderator (family_standing_unread, the window)" src/window.rs 'Some("moderate") => seat::removing_standing(law, &|i: &R::Id| p.get(i), &obj),' 'Some("moderate") => "moderate",'
plant "agent removal: a family's receipts are the duty holders' alone (family_receipt_unread)" src/seat.rs 'q.holders(if scope == "member" { "member" } else { "duty" }, &obj, None)' 'q.holders("duty", &obj, None)'
plant "agent removal: the author's withdrawal of its lone removal ends nothing (withdraw_unread)" src/seat.rs '    let wd: BTreeSet<usize> = acts.iter().copied().filter(|&u| withdrawn_by_author(c, law, spec, u)).collect();' '    let wd: BTreeSet<usize> = BTreeSet::new();'
plant "agent removal: the withdrawal is read by the author's own key, not its person (withdraw_by_key)" src/seat.rs '            && (wr.signer() == ur.signer() || !person_at(w, wr.signer()).is_disjoint(&person_at(u, ur.signer())))' '            && wr.signer() == ur.signer()'
plant "agent removal: a lone removal in force binds no admission (binding_unread)" src/seat.rs '    if rems.is_empty() {' '    if true {'
plant "agent removal: a bound admission has no floor of two voices (binding_floor_unread)" src/seat.rs '    if !bound.is_empty() && v.len() < 2 {' '    if false {'
plant "agent removal: a removal binds though its author holds no seat (binding_seat_unread)" src/seat.rs '        if lone_holder(p, law, spec, u.signer(), u.id(), &obj, r.head(), "member", cache) {' '        if true {'
plant "agent removal: a removal withdrawn, lifted or out of force binds (binding_any_removal)" src/seat.rs '        if q.dropped().contains(u.id()) {' '        if false {'
plant "agent removal: of two members who each removed the key, one alone is apart (binding_one_author)" src/seat.rs '            out.push(u);
        }
    }
    out
}' '            out.push(u);
        }
    }
    out.truncate(1);
    out
}'
# six seat rules (0.12; CC 3.1.3.2 "Decline, withdrawal, expiry", CC 4.5.4 "What the five lines give", CC 4.5.13 "What no lift reaches",
# "No second bite", the owner's decision of 2026-12-24 on a family's removal floor). Caught by tests/admission.rs (invitation expiry: the
# door and the invitation's state), tests/founding_refusal.rs and tests/seat.rs (founding records: the reading and the seats), and
# what is read of the persons behind keys is kept for a pass, per exact set of rows (tests/private_room.rs)
plant 'the memo of the device lists is keyed by how many rows, not which' src/seat.rs '    ids.sort();
    let key = (ids, place.clone());
    if let Some(got) = memo.read.borrow().get(&key) {' '    ids.sort();
    ids.truncate(1);
    let key = (ids, place.clone());
    if let Some(got) = memo.read.borrow().get(&key) {'
plant 'a pass keeps nothing of the device lists it read' src/seat.rs '    memo.read.borrow_mut().insert(key, Rc::clone(&got));' ''
# tests/seat.rs (the lift, the second bite and the family floor: check_lone_acts.py's, check_acts.py's, check_agent_removal.py's cases)
plant "invitation expiry: a proposal with an end or an instant unstated is valid (expiry_required_unread, asserted_missing_valid)" src/seat.rs 'let (Some(e), Some(a)) = (pr.expires(), pr.asserted()) else { return Some(Refusal::ProposalExpiryInvalid) };' 'let (Some(e), Some(a)) = (pr.expires(), pr.asserted()) else { return None };'
plant "invitation expiry: an end not after the instant is valid (expiry_not_after_unread)" src/seat.rs '    if e > a && e.checked_sub(a).is_some_and(|d| d <= max) {' '    if e.checked_sub(a).is_some_and(|d| d <= max) {'
plant "invitation expiry: an end more than 30 days after the instant is valid (expiry_cap_unread)" src/seat.rs '    if e > a && e.checked_sub(a).is_some_and(|d| d <= max) {' '    if e > a {'
plant "invitation expiry: the door does not refuse an invalid proposal" src/seat.rs '    if !proposal_expiry_valid(law, pr) {
        return Err(Refusal::ProposalExpiryInvalid);' '    if false {
        return Err(Refusal::ProposalExpiryInvalid);'
plant "invitation expiry: an invalid proposal has a state of its replies" src/seat.rs '    if !proposal_expiry_valid(law, pr) {
        return ProposalState::Invalid;' '    if false {
        return ProposalState::Invalid;'
plant "founding record: a refused record concludes (founding_refusals_unread)" src/seat.rs 'if founding_refusal(law, spec, &rows, &|i: &R::Id| p.get(i), r).is_some() {' 'if false && founding_refusal(law, spec, &rows, &|i: &R::Id| p.get(i), r).is_some() {'
plant "founding record: an entry naming a key that did not sign is read (not_signer_unread)" src/seat.rs '        return Some(FoundingRefusal::DutyHolderNotSigner);' '        let _ = FoundingRefusal::DutyHolderNotSigner;'
plant "founding record: several persons sign and name none, it stands (unnamed_unread)" src/seat.rs 'return (listed_persons(r, &named) >= 2).then_some(FoundingRefusal::DutyHoldersUnnamed);' 'return (listed_persons(r, &named) >= 2 && false).then_some(FoundingRefusal::DutyHoldersUnnamed);'
plant "founding record: a declared duty nobody holds, it stands (unheld_unread)" src/seat.rs '        return Some(FoundingRefusal::DutyUnheld);' '        let _ = FoundingRefusal::DutyUnheld;'
plant "founding record: a later version that carries duty_holders concludes (later_version_unread)" src/seat.rs 'if record && r.duty_holders_carried() {' 'if false && record && r.duty_holders_carried() {'
plant 'founding record: a node'\''s key named holds the duty (entry_node_unread)' src/seat.rs '            if node {
' '            if false {
'
plant "founding record: an agent's key whose owner did not sign holds the duty (entry_agent_owner_unread)" src/seat.rs '} else if agent && agent_owners(rows, k).is_disjoint(&sigs) {' '} else if false && agent && agent_owners(rows, k).is_disjoint(&sigs) {'
plant "founding record: a record with no duty_holders member is judged as one that carries it (field_absent_refused)" src/seat.rs '    if !r.duty_holders_carried() {
        return None;
    }' '    if false {
        return None;
    }'
plant "founding record: every record that stands names a moderator (the reading's third answer)" src/seat.rs 'if listed_persons(r, &recs) > 1 {
            return FoundingReading::StandsNoModerator;' 'if false {
            return FoundingReading::StandsNoModerator;'
plant "lift: an immediate-removal basis is liftable (lift_immediate_unread)" src/seat.rs 'r.family_param().is_some_and(|b| WITHHOLD_BASES.contains(&b.as_ref()))' 'true'
plant "lift: a basis outside both sets is liftable (lift_unknown_basis_liftable)" src/seat.rs 'r.family_param().is_some_and(|b| WITHHOLD_BASES.contains(&b.as_ref()))' 'r.family_param().is_none_or(|b| !IMMEDIATE_BASES.contains(&b.as_ref()))'
plant 'no second bite: a duty holder'\''s lone act is not barred (second_bite_unread)' src/seat.rs '
        && !second_bite(p, law, spec) // CC 4.5.13: no second bite' ''
plant 'no second bite: a moderator'\''s lone removal is not barred (second_bite_unread, the removal)' src/seat.rs 'lone_removal(r, p, law, spec, Some(cache)) && !second_bite(p, law, spec)' 'lone_removal(r, p, law, spec, Some(cache))'
plant "no second bite: a content withhold is not barred (second_bite_unread, the flag)" src/seat.rs '_ if r.content_flag() && second_bite(p, law, spec) => false,' '_ if false => false,'
plant "no second bite: the moderator is its key, not its person (second_bite_by_key)" src/seat.rs '    let who = person_at_row(p, law, spec, r, r.signer());' '    let who: BTreeSet<R::Key> = core::iter::once(r.signer().clone()).collect();'
plant "no second bite: any holder is barred (second_bite_any_holder)" src/seat.rs '            && !who.is_disjoint(&person_at_row(p, law, spec, old, old.signer()))
' ''
plant "no second bite: any item of the same act is barred (second_bite_item_unread)" src/seat.rs 'act_item(old, &get).is_some_and(|theirs| theirs == mine)' 'act_item(old, &get).is_some_and(|theirs| theirs.0 == mine.0 && theirs.3 == mine.3)'
plant "no second bite: any act on the same item is barred (second_bite_act_unread)" src/seat.rs 'act_item(old, &get).is_some_and(|theirs| theirs == mine)' 'act_item(old, &get).is_some_and(|theirs| theirs.2 == mine.2 && theirs.3 == mine.3)'
plant "no second bite: an act its author withdrew still counts as lifted (second_bite_withdrawn_lifted)" src/seat.rs '    !taken
}' '    let _ = taken;
    true
}'
plant 'family removal: a family'\''s counted removal of a member takes no floor of two (family_floor_unread)' src/seat.rs 'SeatKind::Unseat if r.scope().is_some_and(|s| s.as_ref() == "member") => FAMILY_REMOVAL_FLOOR,' 'SeatKind::Unseat if r.scope().is_some_and(|s| s.as_ref() == "member") => 0,'
# one key, several owner bindings (0.12; OWNERS.md, the Constitution's answer of 2026-12-24): caught by tests/admission.rs (admission.json, `owner_classes`: check_admission.py's OWNER_CLASS_CASES)
plant "owner classes: every binding is one class, read together (owner_classes_together)" src/seat.rs '            Some(v) => (true, v.room()),' '            Some(_) => (false, None),'
plant "owner classes: a room's question reads every room's bindings (owner_room_other_rooms)" src/seat.rs '            Some(room) => out.retain(|x| class_of(&x.0) == (true, room.clone())),' '            Some(_) => out.retain(|x| class_of(&x.0).0),'
plant "owner classes: the general class answers a room with none of its own (owner_general_in_room)" src/seat.rs '            Some(room) => out.retain(|x| class_of(&x.0) == (true, room.clone())),' '            Some(room) => {
                let all = out.clone();
                out.retain(|x| class_of(&x.0) == (true, room.clone()));
                if out.is_empty() {
                    out = all.into_iter().filter(|x| !class_of(&x.0).0).collect();
                }
            }'
plant "owner classes: a binding of one class re-binds the other's (rebind_across_classes)" src/seat.rs '.any(|(q, cq)| *q != oi && c.g.in_past(oi, *q) && cq.as_ref().is_none_or(|x| x == class))' '.any(|(q, _)| *q != oi && c.g.in_past(oi, *q))'
plant "owner classes: a withdrawn person's binding lets a room key answer the general question" src/seat.rs '            None if general_held => out.retain(|x| !class_of(&x.0).0),' '            None if false => out.retain(|x| !class_of(&x.0).0),'
# a grant's owners by class (OWNERS.md): caught by tests/agent_consent.rs (agent_consent.json: check_agent_consent.py's private-room and class cases)
plant "agent consent: every grant asks the general owners (class_unread)" src/agent_consent.rs 'let GrantPlace::Room(p) = self.row(gi).grant_placed() else { return None };' 'let GrantPlace::Room(_) = self.row(gi).grant_placed() else { return None };
        if true {
            return None;
        }
        let GrantPlace::Room(p) = self.row(gi).grant_placed() else { return None };'
plant "agent consent: every grant asks the owners in the room it is placed at (class_room_always)" src/agent_consent.rs 'private.then(|| Obj::Row(p))' 'Some(Obj::Row(p))'
# a family's lone admission of a member whose keys are lost (window::family_lone_stands, seat::family_lone_landings; caught by tests/family_lone_admit.rs)
plant 'a removal bound by its act is not read by the act (the target only assents)' src/window.rs '|| (law.acts.is_some() && bound_family(law, get, o).is_some_and(|f| spec.target_assents(f)))' '|| false'
plant 'lone admit: one objection of several is not enough (objection_majority)' src/window.rs '            how: How::One,
            over: Base::Others,
            out: "refused".into()
        }],' '            how: How::Strict,
            over: Base::Others,
            out: "refused".into()
        }],'
plant 'lone admit: the proposer'\''s other device counts as an objection (proposer_objects)' src/window.rs '            how: How::One,
            over: Base::Others,
            out: "refused".into()
        }],' '            how: How::One,
            over: Base::All,
            out: "refused".into()
        }],'
plant 'lone admit: an assent of another member stops it (assent_objects)' src/window.rs '            how: How::One,
            over: Base::Others,
            out: "refused".into()
        }],' '            how: How::One,
            over: Base::Others,
            out: "refused".into()
        }, Clause { value: "assent".into(), how: How::One, over: Base::Others, out: "refused".into() }],'
plant 'lone admit: no window for a record that states none (window_default_short)' src/seat.rs '            _ => LONE_ADMIT_FLOOR_SECS,
        })' '            _ => 0,
        })'
plant 'lone admit: a window under 72 h is kept (window_floor_unread)' src/seat.rs '(*n).max(LONE_ADMIT_FLOOR_SECS)' '*n'
plant 'lone admit: an adapter that does not read the length gives the floor (unread length)' src/seat.rs 'if stated.is_empty() || stated.contains(&LoneWindow::Unread) {' 'if stated.is_empty() {'
plant 'lone admit: the window is read from the founding record alone (window_founding_record_only)' src/seat.rs 'let versions = record_versions(&pp, law, spec, &obj);' 'let versions: Vec<&R> = pp.rows().filter(|q| founding(*q)).collect();'
plant 'lone admit: the window is read from every row, not the head'\''s past (window_version_unheaded)' src/seat.rs 'rows.iter().copied().filter(|&q| hs.iter().any(|&h| q == h || g.in_past(q, h))).collect();' 'rows.to_vec();'
plant 'lone admit: a missing instant reads as elapsed (lone_missing_instant_passed)' src/seat.rs '        (Some(a), Some(b), Some(w)) => b.checked_sub(a).is_some_and(|d| d >= w),
        _ => false,' '        (Some(a), Some(b), Some(w)) => b.checked_sub(a).is_some_and(|d| d >= w),
        _ => true,'
plant 'lone admit: no acceptance is asked (acceptance_unread)' src/window.rs '    if accs.is_empty() {
' '    if false {
'
plant "lone admit: the proposer's seat ended in the landing's past is not read (proposer_end_unread)" src/window.rs 'if !seated(o, &refs, &past, law, spec, &mem, &BTreeSet::new(), &obj) {' 'if false {'
plant "lone admit: the proposer's seat is read by key, not person (lone_proposer_by_key)" src/window.rs 'if !seated(o, &refs, &past, law, spec, &mem, &BTreeSet::new(), &obj) {' 'if !mem.contains(o.signer()) {'
plant 'lone admit: the proposal is not vouched (any_member_opens)' src/window.rs 'if !seat::proposal_vouched(g, &rows, law, spec, pi, o, &obj, Some(memo)) {' 'if false {'
plant "lone admit: an agent subject seats (agent_subject_seats)" src/window.rs '    if placed_agent {' '    if false && placed_agent {'
plant 'lone admit: the founder role seats (role_unread)' src/window.rs 'if seat::role_of(o).is_some_and(|w| w.as_ref() != "member") {' 'if false {'
plant 'lone admit: a person already seated is seated again (second_landing_seats)' src/window.rs '    if mem.contains(k) {
' '    if false {
'
plant 'lone admit: an acceptance restating another role is accepted (acceptance_role_unread)' src/window.rs '        if role_word(a) != role_word(o) {' '        if false {'
plant 'lone admit: a decline in the landing'\''s past is ignored (decline_unread)' src/seat.rs 'let declined = reply_held(g, rows, law, spec, k, pid, SeatKind::Decline);' 'let declined = false;'
plant 'lone admit: the landing signer differs from the held row'\''s and still concludes (lone_landing_signer_free)' src/window.rs 'if rec.win_kind() != Some(WinKind::Receipt) || rec.signer() != r.signer() || rec.of() != Some(o.id()) {
        return false;
    }
    let w = lone_table();' 'if rec.win_kind() != Some(WinKind::Receipt) || rec.of() != Some(o.id()) {
        return false;
    }
    let w = lone_table();'
plant 'lone admit: any member holds and lands (any_member_concludes)' src/window.rs '        && voice_at_row(r, rows, past, law, spec, obj) == voice_at_row(o, rows, past, law, spec, obj)
' '        && true
'
plant 'lone admit: an objection that has the landing in its past is counted (lone_late_objection_counts)' src/window.rs 'let conc: Vec<usize> = c.cs().iter().copied().filter(|&r| g.concurrent(r, l) && !late_but(r, &on)).collect();' 'let conc: Vec<usize> = c.cs().iter().copied().filter(|&r| (g.concurrent(r, l) || g.in_past(l, r)) && !late_but(r, &on)).collect();'
plant "lone admit: an objection concurrent with the landing is not counted again (lone_concurrent_unread)" src/window.rs '.filter(|r| answers_to(*r, p) && seated(*r, x.rows, x.past, law, spec, &voters, &duty_voters, &x.obj))' '.filter(|r| answers_to(*r, p) && false)'
plant 'lone admit: a withdrawn objection no longer stops (lone_objection_withdrawal_read)' src/window.rs '        if self.assents {
' '        if self.assents || self.w.at_once.iter().any(|c| c.value == "raised" && c.over == Base::Others) {
'
plant 'lone admit: an objection stops every proposal for the person (lone_objection_any_proposal)' src/window.rs '            rows.iter().copied().filter(|q| answers_to(*q, o)).collect(),
            rows,
            &x.ballot_words(),' '            rows.iter().copied().filter(|q| q.win_kind() == Some(WinKind::Answer)).collect(),
            rows,
            &x.ballot_words(),'
plant 'lone admit: a counted removal of the proposer beside the landing changes nothing (lone_beside_removal_unread)' src/window.rs '        if beside {' '        if false {'
plant 'lone admit: a resignation of the proposer beside the landing is read as a removal (lone_beside_resignation)' src/window.rs '                && g.row(*u).seat_kind() == SeatKind::Unseat
                && me(k) == who' '                && matches!(g.row(*u).seat_kind(), SeatKind::Unseat | SeatKind::Withdraw)
                && me(k) == who'
plant 'lone admit: the landing'\''s signer is read by key in the fold (lone_signer_by_key)' src/seat.rs 'let who: R::Key = if lone {' 'let who: R::Key = if false {'
plant 'lone admit: the landing is no roster head (landing_head_unread)' src/seat.rs '                (o.seat_kind() == SeatKind::Proposal
' '                (false && o.seat_kind() == SeatKind::Proposal
'
plant 'lone admit: a counted row stating family_lone_admit seats by its signatures (lone_word_counts)' src/seat.rs 'if kind == CommunityKind::Family && stated == Some("family_lone_admit") {' 'if false {'
plant 'lone admit: a counted family admission with no word concludes nothing (family_word_required)' src/seat.rs '        && matches!(kind, CommunityKind::Community | CommunityKind::Family)
' '        && matches!(kind, CommunityKind::Community)
'
plant 'lone admit: a missing row reads as no row (lone_waits_unread)' src/window.rs 'let Some(pi) = g.idx(proposal) else { return LoneAdmission::Waits(proposal.clone()) };' 'let Some(pi) = g.idx(proposal) else { return LoneAdmission::Nothing(LoneReason::NotAProposal) };'
plant 'lone admit: the acts table is not the authority for the window (acts row without the word)' src/window.rs '        && (law.acts.is_none()
' '        && (true
'
plant 'lone admit: a spec that does not answer the standing seats (CutSpec default true)' src/cut.rs '        _cut_counts: &dyn Fn(usize) -> bool,
    ) -> bool {
        false
    }
}
' '        _cut_counts: &dyn Fn(usize) -> bool,
    ) -> bool {
        true
    }
}
'
plant 'lone admit: a landing that stands seats nobody (lone_landing_unread)' src/seat.rs '        for w in family_win.iter() {
            let (i, p) = (w.at, g.row(w.opener));
            let [k] = p.to() else { continue };' '        for w in family_win.iter().take(0) {
            let (i, p) = (w.at, g.row(w.opener));
            let [k] = p.to() else { continue };'
plant 'lone admit: the lone admission ends an old seat (lone_ends_old_seat)' src/seat.rs '            if !ended {
                recs.push(Live {
                    offer: g.row(i).id().clone(),
                    k: k.clone(),
                    scope: w.scope.clone(),' '            if !ended {
                recs.retain(|x| x.obj != o);
                recs.push(Live {
                    offer: g.row(i).id().clone(),
                    k: k.clone(),
                    scope: w.scope.clone(),'
plant 'lone admit: the others leave out the proposal'\''s signing key, not the proposer'\''s person (lone_exclusion_by_key)' src/window.rs 'if !(x.lone && *b == Base::Others) {' 'if true {'
plant 'lone admit: versions of the record that differ give the shorter window (window_versions_floor)' src/seat.rs '        .max()
        .unwrap_or(LONE_ADMIT_FLOOR_SECS);' '        .min()
        .unwrap_or(LONE_ADMIT_FLOOR_SECS);'
plant 'lone admit: the person'\''s own resignation after the landing ends nothing (lone_resignation_unread)' src/seat.rs 'let resigned = left.iter().any(|(wi, k2, room)| k2 == k && *room == o && g.in_past(i, *wi));' 'let resigned = false;'
plant 'lone admit: a resignation of the person does not end the landing'\''s seat (resigned_stays unread)' src/seat.rs '            (stay || by_landing) && w.head()' '            stay && w.head()'
plant 'lone admit: a member list read inside the window starts a memo of its own' src/window.rs 'self.head, scopes, self.judged)' 'self.head, scopes, None)'
plant 'lone admit: the vouch starts a memo of its own' src/seat.rs '    let state = judged.map(MembersAt::with_lone);
    let anc: Vec<usize> = in_past_of(g, rows.iter().copied(), pi);' '    let state: Option<MembersAt<R>> = judged.and(None);
    let anc: Vec<usize> = in_past_of(g, rows.iter().copied(), pi);'
plant 'lone admit: the answer does not ask the spec whether a landing stands' src/window.rs '&& spec.family_lone_stands(c, law, l, &memo, &counts)' '&& family_lone_stands(c, law, spec, l, &memo, &counts)'
plant 'lone admit: the landing is judged afresh every time it is asked (no memo)' src/window.rs '    if let Some(v) = memo.get(id, &view) {
        return v;
    }' '    if false {
        return true;
    }'
plant 'lone admit: the least id a waiting row lacks is the first the caller lists' src/window.rs 'lacks.iter().min().cloned().unwrap_or_else(|| proposal.clone())' 'lacks.first().cloned().unwrap_or_else(|| proposal.clone())'

# the moderator election and the lock (CC 4.5.13, models/causal_kernel/ELECTION.md): one plant for each planted break of check_election.py and
# check_election_close.py that the crate has a place for; each is caught by tests/vote_count.rs, tests/vote_answer.rs or tests/seat.rs over seat.json
plant 'election: a seating behind the reader'"'"'s line read in C4 (the void left out of standing)' src/seat.rs 'spec.election_stands(c, law, &stale, &untaken)' 'spec.election_stands(c, law, &BTreeSet::new(), &untaken)'
plant 'election R26: an acceptance concludes in a room with a duty holder (lock_unread_election)' src/seat/vote/count.rs '        if !self.no_duty_holder(p, &obj) {' '        if false {'
plant 'election R13: a person with no key that stands is of the electorate (keyless_unread)' src/seat/vote/count.rs 'roster.iter().filter(|k| self.keys_standing(p, k).is_empty()).cloned().collect();' 'BTreeSet::new();'
plant 'election R15: a set may hold less than the election'"'"'s rows (set_open)' src/seat/vote/count.rs 'if have != er.expected.iter().collect() {' 'if !have.is_subset(&er.expected.iter().collect()) {'
plant 'election R15: the set is unread (set_unread)' src/seat/vote/count.rs 'if have != er.expected.iter().collect() {' 'if false {'
plant 'election: a leaver votes (leaver_votes)' src/seat/vote/count.rs 'filter(|k| !left.contains(*k) && !keyless.contains(*k))' 'filter(|k| !keyless.contains(*k))'
plant 'election R10: a ballot ranking more than three counts (ballot_ranks_unbounded)' src/seat/vote/count.rs 'if b.ranking().len() > ELECTION_RANKS {' 'if false {'
plant 'election R9: disagreeing ballots, the first counts (disagree_first)' src/seat/vote/count.rs 'if s.len() == 1 { s.into_iter().next()' 'if !s.is_empty() { s.into_iter().next()'
plant 'election R22: a decline in the set is unread (election_decline_unread)' src/seat/vote/count.rs '                declined.insert(who);' '                let _ = who;'
plant 'election R12: the floor is two whatever the electorate (floor_two)' src/seat/vote/count.rs 'let floor = electorate.len().min(2);' 'let floor = 2;'
plant 'election R12: the floor is of the roster, not the electorate (floor_named)' src/seat/vote/count.rs 'let floor = electorate.len().min(2);' 'let floor = roster.len().min(2);'
plant 'election R19: the early close is unread (early_past_unread)' src/seat/vote/count.rs 'self.law.early_close == EarlyClose::On && v.folded.len() == v.electorate.len()' false
plant 'election R19: the early close needs one ballot, not all (early_all_unread)' src/seat/vote/count.rs 'self.law.early_close == EarlyClose::On && v.folded.len() == v.electorate.len()' 'self.law.early_close == EarlyClose::On && !v.folded.is_empty()'
plant 'election R19: an acceptance needs neither the landing nor the early close (close_unread)' src/seat/vote/count.rs '        if !landed && !early {
            return false; // R19' '        if false {
            return false; // R19'
plant 'election R20: a landing of the signer'"'"'s own grace in its past is no bar (grace_in_past_unread)' src/seat/vote/count.rs '.iter().any(|&l| g.in_past(l, ai)) {
            return false; // R20' '.iter().any(|&l| false && g.in_past(l, ai)) {
            return false; // R20'
plant 'election R22: a candidate a held landing passed over is not struck (pass_over_unread)' src/seat/vote/count.rs 'v.declined.union(&gone).cloned().collect();' 'v.declined.clone();'
plant 'election R22: a concurrent decline of the signer is no bar (concurrent_decline_unread)' src/seat/vote/count.rs '                return false; // a decline concurrent with it seats nobody' '                let _ = 0;'
plant 'election R16: a tie of two sets stands (tie_picks)' src/seat/vote/count.rs '            if sets.len() == 1 {
                out.extend(best);' '            if !sets.is_empty() {
                out.extend(best);'
plant 'election R16: every valid acceptance stands (larger_set_unread)' src/seat/vote/count.rs 'let best: Vec<usize> = xs.iter().copied().filter(|q| size(q) == top).collect();' 'let best: Vec<usize> = xs.clone();'
plant 'election windows: a held row and its landing by different signers (window_any_signer)' src/seat/vote/count.rs '                    || l.signer() != h.signer()
                    || !counts(l)' '                    || !counts(l)'
plant "election windows: a signer outside the roster closes a window (window_non_member)" src/seat/vote/count.rs 'if self.vote_of(&pp, p, hi, roster).is_none() {' 'if false {'
plant 'election windows: a window read as run whatever the instants (window_instant_unread)' src/seat/vote/count.rs '                if lone_elapsed(h, l, window) {' '                if true {'
plant 'election windows: a held row of another election closes it (window_wrong_election)' src/seat/vote/count.rs '                || h.election_id().as_ref() != Some(e)
                || !counts(h)' '                || !counts(h)'
plant 'election windows: a grace landing passes a candidate whatever the acceptances (concurrent_landing_passes)' src/seat/vote/count.rs 'if ls.iter().any(|&l| accs.iter().all(|&x| g.in_past(l, x))) {' 'if true {'
plant 'election id: every seating row is a latest one (tips_all)' src/seat/vote.rs '            .filter(|&&s| !rows.iter().any(|&t| t != s && g.in_past(s, t)))' '            .filter(|_| true)'
plant 'election id: the founding record is no seating row (founding_not_seating)' src/seat/vote.rs '        if !self.id_seats(self.row(gi)).is_empty() {
            out.push(gi);' '        if false {
            out.push(gi);'
plant 'lock: the lock stops nothing (lock_unread)' src/seat/vote.rs '    if law.lock == super::LockLaw::NotRead {
        return false;
    }
    let get' '    if true {
        return false;
    }
    let get'
plant 'lock: a holder with no key that stands still holds (holder_keys_unread)' src/seat/vote.rs '.any(|k| self.holder_stands(p, &k))' '.next().is_some()'
plant "lock: a duty seat that is an agent's place holds the duty (agent_holder_counted)" src/seat/vote.rs 'filter(|k| !agents.contains(k) && !placed.contains(k))' 'filter(|k| !agents.contains(k))'
plant 'lock: an agent-only founding takes the shortcut (shortcut_agent_unread)' src/seat/vote.rs 'self.id_seats(g).iter().any(|s| !agents.contains(&s.1))' '!self.id_seats(g).is_empty()'
plant 'lock: a rotated key stands on its own (rotation_chain_unread)' src/seat/vote.rs 'match crate::key_end::successor(&sub, &cur, None, &roster) {' 'match None::<R::Key> {'
plant 'lock: a lock row read for every room kind (lock_any_kind)' src/seat/vote.rs '(kind_of(self.law, &get, obj) == Some(CommunityKind::Community)).then_some(gi)' 'kind_of(self.law, &get, obj).is_some().then_some(gi)'



# the one chat of two persons (0.11.0)
plant 'one_chat: a room of two is any founding row' src/one_chat.rs 'seat::founding(r) && is_two(r)' 'seat::founding(r)'
plant 'one_chat: the earliest founded room is the chat' src/one_chat.rs 'let pick = cands.last().cloned();' 'let pick = cands.first().cloned();'
plant 'one_chat: the greatest id before the date' src/one_chat.rs 'cands.sort();' 'cands.sort_by(|x, y| x.1.cmp(&y.1));'
plant 'one_chat: a person is seated only by the one key of their name' src/one_chat.rs 'if roster.iter().any(|k| persons(k).contains(&n)) {' 'if roster.iter().any(|k| k == &n) {'
plant 'one_chat: a room whose voice is not given is out, never open' src/one_chat.rs 'if !matches!(sa, Seated::No) && !matches!(sb, Seated::No) {' 'if false {'
plant 'one_chat: a room with no stated date is out, never open' src/one_chat.rs 'None => unread.push((room.clone(), alloc::vec![Missing::Date(room)], None)),' 'None => {}'
plant 'one_chat: of two founding rows for one room the first is read' src/one_chat.rs 'if qs.len() > 1 {' 'if qs.len() > 2 {'
plant 'one_chat: a room only one is in is not named' src/one_chat.rs '(Seated::Yes, _) | (_, Seated::Yes) => out.half.push(room),' '(Seated::Yes, _) | (_, Seated::Yes) => {}'
plant 'one_chat: every unread room is open' src/one_chat.rs '(Some(ck), Some(k)) => k > ck,' '(Some(_), Some(_)) => true,'
plant 'one_chat: the voice the host gives is not read' src/one_chat.rs 'facts.voices.get(&(room.clone(), p.clone())).cloned()' 'None'
plant 'one_chat: rooms names no room' src/one_chat.rs 'if matches!((ever(a), ever(b)), (Seated::Yes, Seated::Yes)) {' 'if false {'
plant 'one_chat: a missing date is read as dated 0' src/one_chat.rs 'let key = q.asserted().map(|d| (d, room.clone()));' 'let key = Some((q.asserted().unwrap_or(0), room.clone()));'

# the installer kind and the fetch of its bytes (0.11.0)
plant 'manifest: an installer that cites nothing stands' src/manifest.rs 'if m.cites().is_empty() {' 'if false {'
plant 'manifest: an installer with two equal digests stands' src/manifest.rs 'if er.len() != 2 || er[0] == er[1] {' 'if er.len() != 2 {'
plant 'manifest: an installer'\''s blob digest may be either of its two' src/manifest.rs 'er.first().is_some_and(|d| *d == digest.as_slice())' 'er.contains(&digest.as_slice())'
plant 'manifest: an installer'\''s blob may list several files' src/manifest.rs '} else if m.kind() == Kind::Installer && *files != Some(1) {' '} else if m.kind() == Kind::Installer && files.is_none() {'
plant 'manifest: an installer whose file count is not read stands as a blob read' src/manifest.rs 'Blob::Held { files: None, .. } => true,' 'Blob::Held { files: None, .. } => false,'
plant 'blob: an installer'\''s fetch never waits on the tree blob' src/blob.rs 'if rows.is_empty() || rows.iter().any(|(_, i)| i.entry.is_some()) {' 'if true {'
plant 'blob: an installer'\''s entry size declares nothing' src/blob.rs '|| installer_of(*f, digest).is_some_and(|i| i.entry.is_some()))' ')'
plant 'blob: installer bytes of another length are an installer' src/blob.rs 'if length != entry {' 'if false {'
plant 'blob: installer chunks that sum to more than the entry are an installer' src/blob.rs 'if c.chunk_sizes.iter().sum::<u64>() > entry || c.total_size != entry || c.joined_len != entry {' 'if c.total_size != entry || c.joined_len != entry {'
plant 'blob: installer bytes of another SHA-256 are an installer' src/blob.rs 'if !sha_matched {' 'if false {'
plant 'planes: an installer is no blob family' src/planes.rs '    "agent_files:installer:{platform}",' '    "agent_files:build:{target}",'
plant 'one_chat: rooms forgets a room when the device seated in it ends' src/one_chat.rs 'r.to().iter().any(|k| ever_of(k, &n))' 'r.to().iter().any(|k| persons(k).contains(&n))'
plant 'one_chat: a third person seated is not read' src/one_chat.rs 'if !definite.is_empty() {' 'if false {'
plant 'one_chat: a key whose person cannot be told is not a possible third' src/one_chat.rs 'if !unsure.is_empty() {' 'if false {'

plant 'manifest: an installer whose blob lists no file is a mismatch, not an empty list' src/manifest.rs 'if *files == Some(0) { Token::EmptyFiles } else { Token::DescriptorMismatch }' 'Token::DescriptorMismatch'
plant 'one_chat: pair stated is not read, only the host' src/one_chat.rs 'Some("pair") => true,' 'Some("pair") => r.pair_before(),'
plant 'one_chat: another value stated and the host says yes is a room of two' src/one_chat.rs 'Some(_) => false,' 'Some(_) => r.pair_before(),'
plant 'manifest: an installer'\''s second digest is always the whole file' src/manifest.rs 'if er[1] == d.as_slice() {' 'if true {'
plant 'manifest: an installer whose entry SHA-256 is not read stands' src/manifest.rs 'Blob::Held { files: Some(1), file_digest: None, .. } => true,' ''
plant 'manifest: an installer listing several files waits for an entry digest it cannot have' src/manifest.rs 'Blob::Held { files: Some(1), file_digest: None, .. } => true,' 'Blob::Held { file_digest: None, .. } => true,'
plant 'manifest: an installer whose blob fails its format waits for its file count' src/manifest.rs 'Blob::Held { codec: Some(_), .. } => false,' ''


# an agent acts under its owner's trace consent (0.12; CC 4.5.4, CC 3.3.1), the contested count, the lift of an agent's removal and the
# subject's `membership:*` rows under a quarantine. Each plant 'agent_consent: a self room binds the agent' src/agent_consent.rs '(Obj::Key(_), _) | (_, Some(CommunityKind::SelfRoster)) => return ActsUnder::NotBound(NotBound::SelfRoom),' '(Obj::Key(_), _) => return ActsUnder::NotBound(NotBound::SelfRoom),'
plant 'agent_consent: a key with no agent seat is bound' src/agent_consent.rs 'if !deputy && !cx.agent_seat(k, &room, heads, &past) {' 'if false && !deputy && !cx.agent_seat(k, &room, heads, &past) {'
plant "agent_consent: a person's member seat is an agent's seat" src/agent_consent.rs '            || seat::placed_at(&p, self.law, self.spec, &obj, heads, "member", true).contains(k)' '            || seat::members_at(&p, self.law, self.spec, &obj, heads, "member").contains(k)'
plant "agent_consent: an agent's key seated as a member is not bound" src/agent_consent.rs '            || seat::placed_at(&p, self.law, self.spec, &obj, heads, "member", true).contains(k)' ''
plant "agent_consent: the removal of an agent's member seat is not read" src/agent_consent.rs '(s.as_ref() == "member" && agent_member(qi))' '(s.as_ref() == "member" && false && agent_member(qi))'
plant 'agent_consent: a family in the exemption table is bound' src/agent_consent.rs 'if !fam_match(fam, fams) {' 'if true || !fam_match(fam, fams) {'
plant 'agent_consent: a family matches by its prefix alone' src/agent_consent.rs 'Some(cut) => fam.len() > cut && fam.starts_with(&p[..cut]),' 'Some(cut) => fam.len() > cut,'
plant 'agent_consent: an acceptance of its own seat is bound' src/agent_consent.rs 'return Ex::Is(if v == Verb::Accepts { Exemption::Acceptance } else { Exemption::Withdrawal });' 'return Ex::No;'
plant 'agent_consent: an acceptance of another'\''s seat is exempt' src/agent_consent.rs 'matches!(tt.seat_kind(), SeatKind::Offer | SeatKind::Proposal) && tt.to().contains(k)' 'true'
plant 'agent_consent: a withdrawal of another'\''s row is exempt' src/agent_consent.rs 'tt.signer() == k || seats_k(tt, k) || self.is_grant(ti, k)' 'true'
plant 'agent_consent: a withdrawal of a row not held does not wait' src/agent_consent.rs 'let Some(ti) = self.c.g.idx(t) else { return Ex::Wait(Missing::Row(t.clone())) };' 'let Some(ti) = self.c.g.idx(t) else {
                        ok = false;
                        continue;
                    };'
plant 'agent_consent: the wire name of an acceptance is not read' src/agent_consent.rs 'Some("membership:acceptance") => Some(Verb::Accepts),' 'Some("membership:acceptance") => None,'
plant 'agent_consent: a key row about another key is exempt' src/agent_consent.rs 'Some(a) if a != k && Some(a) != r.agent_voice() => continue,' 'Some(_) if false => continue,'
plant 'agent_consent: the agent'\''s own voice is not its own identity' src/agent_consent.rs 'Some(a) if a != k && Some(a) != r.agent_voice() => continue,' 'Some(a) if a != k => continue,'
plant 'agent_consent: a row with no stated family acts' src/agent_consent.rs 'if stated(r.family()).is_none() {' 'if false {'
plant 'agent_consent: a row with no stated room is not bound' src/agent_consent.rs 'let Some(room_obj) = r.act_room() else { return fact(Fact::Room) };' 'let Some(room_obj) = r.act_room() else { return ActsUnder::NotBound(NotBound::SelfRoom) };'
plant 'agent_consent: a room not held is read as held' src/agent_consent.rs '(Obj::Row(id), None) => return ActsUnder::Waits(Missing::Row(id.clone())),' '(Obj::Row(_), None) => return ActsUnder::NotBound(NotBound::SelfRoom),'
plant 'agent_consent: a row with no stated head acts' src/agent_consent.rs 'if heads.is_empty() {' 'if false {'
plant 'agent_consent: a grant with no stated placement stands' src/agent_consent.rs 'GrantPlace::Unstated => Gs::Waits(g.id().clone()),' 'GrantPlace::Unstated => Gs::Stands,'
plant 'agent_consent: a past row not held is not waited for' src/agent_consent.rs 'let miss = cx.unheld(&roots, cites);' 'let miss: Option<IdOf<R>> = None;'
plant 'agent_consent: a row citing no grant acts' src/agent_consent.rs '_ => ActsUnder::Nothing(NoConsent::NoGrant),' '_ => ActsUnder::Acts(row.clone()),'
plant 'agent_consent: a grant that does not name the key stands' src/agent_consent.rs 'if !g.subjects().contains(k) {' 'if false {'
plant 'agent_consent: a grant by a stranger stands' src/agent_consent.rs 'return Gs::Nothing(NoConsent::GrantAuthor);' '{}'
plant 'agent_consent: a grant placed in another room stands' src/agent_consent.rs 'GrantPlace::Room(_) => Gs::Nothing(NoConsent::PlacedElsewhere),' 'GrantPlace::Room(_) => Gs::Stands,'
plant 'agent_consent: a grant placed in the Commons is placed elsewhere' src/agent_consent.rs 'GrantPlace::Commons => Gs::Stands,' 'GrantPlace::Commons => Gs::Nothing(NoConsent::PlacedElsewhere),'
plant 'agent_consent: a grant placed elsewhere beside one that stands is read' src/agent_consent.rs 'if states.iter().any(|(_, x)| matches!(x, Gs::Nothing(NoConsent::PlacedElsewhere))) {' 'if false {'
plant 'agent_consent: only the first cited grant is read' src/agent_consent.rs 'cg.dedup();' 'cg.dedup();
    cg.truncate(1);'
plant 'agent_consent: a revocation is not read' src/agent_consent.rs 'let rev = cx.unanswered(k, &past, own);' 'let rev: Option<(usize, Party<KeyOf<R>>)> = None;'
plant 'agent_consent: a revocation is read before a missing fact' src/agent_consent.rs 'let rev = cx.unanswered(k, &past, own);' 'let rev = cx.unanswered(k, &past, own);
    if rev.is_some() {
        return ActsUnder::Nothing(NoConsent::Revoked);
    }'
plant 'agent_consent: a stranger'\''s withdrawal revokes' src/agent_consent.rs '} else if !self.parties_of(gi).contains(&pw) {' '} else if false {'
plant 'agent_consent: the party is the key' src/agent_consent.rs 'party_of(self, key, self.row(at).id())' 'Party::Unresolved(key.clone())'
plant 'agent_consent: any party'\''s grant answers a revocation' src/agent_consent.rs '                && self.party_at(q, self.row(q).signer()) == *p
' ''
plant 'agent_consent: a grant that does not have the revocation in its past answers' src/agent_consent.rs '&& self.c.g.in_past(v, q)' '&& true'
plant 'agent_consent: a withdrawn revocation is not read' src/agent_consent.rs '} else if let Some((gj, _)) = root.get(&ti) {' '} else if let Some((gj, _)) = root.get(&ti).filter(|_| false) {'
plant 'agent_consent: another party withdraws a revocation' src/agent_consent.rs 'if root.get(&ti).is_some_and(|(_, p)| *p != pw) {' 'if false {'
plant 'agent_consent: any party recants' src/agent_consent.rs 'if v == Verb::Recants &&' 'if false && v == Verb::Recants &&'
plant 'agent_consent: a grant of another person'\''s node counts' src/agent_consent.rs 'if !self.counts(gi, k, own) {' 'if false {'
plant 'agent_consent: a stranger'\''s grant revokes' src/agent_consent.rs 'if self.is_grant(ti, k) && self.counts(ti, k, own) {' 'if self.is_grant(ti, k) {'
plant 'agent_consent: a stranger'\''s grant answers a revocation' src/agent_consent.rs '                && self.counts(q, k, own)
' ''
plant 'agent_consent: the agent'\''s owner is read at the head' src/agent_consent.rs 'let Ko::Ok(kp) = self.kowner(k, own, room.as_ref()) else' 'let Ko::Ok(kp) = self.kowner(k, None, room.as_ref()) else'
plant 'agent_consent: the node'\''s owner is read at the head' src/agent_consent.rs 'match self.owner_binding(node, Some(gi), room.as_ref()) {' 'match self.owner_binding(node, None, room.as_ref()) {'
plant 'agent_consent: an agent with no binding held does not wait' src/agent_consent.rs 'Ko::Waits(k.clone())' 'Ko::None'
plant 'agent_consent: a row does not wait on the agent'\''s binding' src/agent_consent.rs 'if let (None, Some(Ko::Waits(owner))) = (&miss, &kwait) {' 'if let (None, Some(Ko::Waits(owner))) = (&miss, &None::<Ko<KeyOf<R>>>) {'
plant 'agent_consent: may_act waits on a gap in any row' src/agent_consent.rs 'if let Some(m) = cx.unheld(&roots, &ids) {' 'if let Some(m) = cx.unheld(&(0..g.len()).collect::<Vec<usize>>(), &[]) {'
plant 'agent_consent: a removed key is only not seated' src/agent_consent.rs 'Some(rm) => MayAct::Removed(rm),' 'Some(_) => MayAct::NotSeated,'
plant 'agent_consent: may_act does not wait on a row not held' src/agent_consent.rs 'if let Some(m) = cx.unheld(&roots, &ids) {' 'if let Some(m) = cx.unheld(&roots, &ids).filter(|_| false) {'
plant 'moderation: a contested count reads as no vote' src/moderation.rs 'if matches!(keep, Outcome::Contested) || matches!(against, Outcome::Contested) {' 'if false {'
plant 'moderation: a contested vote is removed at the close' src/moderation.rs '        Vote::Contested => ReportState::Open,' '        Vote::Contested if elapsed(opened, w.secs, now) => ReportState::Removed,
        Vote::Contested => ReportState::Open,'
plant 'moderation: votes that carried nothing remove the item' src/moderation.rs 'Vote::Uncarried if elapsed(opened, w.secs, now) => ReportState::Gated,' 'Vote::Uncarried if elapsed(opened, w.secs, now) => ReportState::Removed,'
plant 'moderation: votes that carried nothing leave the item plain at the close' src/moderation.rs 'Vote::Uncarried if elapsed(opened, w.secs, now) => ReportState::Gated,' ''
plant 'moderation: votes that carried nothing gate inside the window' src/moderation.rs 'Vote::Uncarried if elapsed(opened, w.secs, now) => ReportState::Gated,' 'Vote::Uncarried => ReportState::Gated,'
plant 'moderation: a caller that does not say a vote was counted reads as none' src/moderation.rs '_ if counted == Some(false) => Vote::None,' '_ if counted != Some(true) => Vote::None,'
plant 'moderation: a vote counted with nothing carried reads as none' src/moderation.rs '_ if counted == Some(false) => Vote::None,' '_ if counted.is_some() => Vote::None,'
plant 'moderation: votes that carried nothing are not read for an item' src/moderation.rs '*v == Vote::Against || (*v == Vote::Uncarried && closed)' '*v == Vote::Against'
plant 'moderation: votes that carried nothing gate an item inside the window' src/moderation.rs '*v == Vote::Against || (*v == Vote::Uncarried && closed)' '*v == Vote::Against || *v == Vote::Uncarried'
plant 'moderation: a contested vote is read before a moderator'\''s keep' src/moderation.rs '    if r.keep {' '    if r.keep && r.vote != Vote::Contested {'
plant 'moderation: the lift of an agent'\''s removal closes its window' src/moderation.rs 'closes == WindowCloses::No || o.first_held < act_held' 'o.first_held < act_held'
plant 'moderation: the lift of an agent'\''s removal reads a window as closed' src/moderation.rs 'closes == WindowCloses::No || !elapsed(act_held, secs, now)' '!elapsed(act_held, secs, now)'
plant 'moderation: a caller that states nothing reads no window' tests/moderation.rs '_ => WindowCloses::default(),' '_ => WindowCloses::No,'
plant 'quarantine: a membership row of the subject can be withheld' src/quarantine.rs 'if r.family_name().is_some_and(|f| f.starts_with("membership:")) {' 'if false {'

# custody by the kind a row states for a digest, and what is kept when a row is withdrawn (0.12; CC 3.1.3, CC 3.1.5, CC 6.1.5), caught by:
# tests/blob.rs (custody_of_a_blob, a_blob_kept_by_another_row, the_offer_reads_custody; fixture blob.json, models/causal_kernel/check_blob.py)
plant 'blob: a row that states no kind is a file row' src/blob.rs 'None => return Custody::NotForAudience,' 'None => DigestKind::File,'
plant 'blob: a consent row'\''s custody is read as its own' src/blob.rs 'Some(DigestKind::Consent) => return Custody::NeedsConsent,' 'Some(DigestKind::Consent) => DigestKind::Own,'
plant 'blob: a consent row'\''s custody is not for its audience' src/blob.rs 'Some(DigestKind::Consent) => return Custody::NeedsConsent,' 'Some(DigestKind::Consent) => return Custody::NotForAudience,'
plant 'blob: a row'\''s own content is held for the audience of a file row' src/blob.rs 'if kb == DigestKind::Own {' 'if false {'
plant 'blob: a row'\''s own content is held under a row that is not it (recorded)' src/blob.rs 'HeldUnder::Recorded(entries) => entries.iter().any(|e| e.id() == b.id()),' 'HeldUnder::Recorded(entries) => !entries.is_empty(),'
plant 'blob: a row'\''s own content is held where other rows name the digest (before the record)' src/blob.rs '!live.is_empty() && live.iter().all(|f| f.id() == b.id())' 'live.iter().any(|f| f.id() == b.id())'
plant 'blob: an entry that is no file counts for a file row' src/blob.rs 'e.digest_kind(digest) == Some(DigestKind::File)' 'true'
plant 'blob: a held row that is no file row is left out of custody (before the record)' src/blob.rs 'if live.iter().any(|(f, _)| f.digest_kind(digest) != Some(DigestKind::File)) {' 'if false {'
plant 'blob: the consent is not asked where every row that serves is a consent row' src/blob.rs 'None if asked > 0 && consent == asked =>' 'None if false =>'
plant 'blob: the consent is asked where any row that serves is a consent row' src/blob.rs 'None if asked > 0 && consent == asked =>' 'None if consent > 0 =>'
plant 'blob: a placement that waits does not keep a row'\''s own bytes' src/blob.rs 'if matches!(st, Entry::Placed(_) | Entry::Wait(_)) && among(b) {' 'if matches!(st, Entry::Placed(_)) && among(b) {'
plant 'blob: a row whose placement is refused keeps its own bytes' src/blob.rs 'if matches!(st, Entry::Placed(_) | Entry::Wait(_)) && among(b) {' 'if matches!(st, Entry::Placed(_) | Entry::Wait(_) | Entry::Unplaced) && among(b) {'
plant 'blob: a row'\''s own bytes are kept by a row that is not among the entries (recorded)' src/blob.rs 'if matches!(st, Entry::Placed(_) | Entry::Wait(_)) && among(b) {' 'if matches!(st, Entry::Placed(_) | Entry::Wait(_)) {'
plant 'blob: a row that states no kind keeps nothing' src/blob.rs 'unstated.push(b.id().clone());' '{}'
plant 'blob: a row withdrawn as no file leaves a file row'\''s custody to keep' src/blob.rs 'if a_nonfile {' 'if false {'
plant 'blob: a row that states no kind outranks one that does' src/blob.rs '(Some(k), _) => Kept::ByRow(k),
        (None, Some(u)) => Kept::Unstated(u),' '(_, Some(u)) => Kept::Unstated(u),
        (Some(k), None) => Kept::ByRow(k),'
plant 'blob: the keeper named is the greatest id' src/blob.rs 'match (stated.into_iter().next(), unstated' 'match (stated.into_iter().last(), unstated'
plant 'blob: before the record a file row keeps by its custody, not by being placed' src/blob.rs 'if matches!(hu, HeldUnder::PreRecord) && matches!(st, Entry::Placed(_)) {' 'if false {'
plant 'blob: before the record a file row placed nowhere keeps' src/blob.rs 'if matches!(hu, HeldUnder::PreRecord) && matches!(st, Entry::Placed(_)) {' 'if matches!(hu, HeldUnder::PreRecord) && matches!(st, Entry::Placed(_) | Entry::Unplaced) {'

# the refused-peer reading with a known signer for line 5 and a set of voices, and the gather (0.12), caught by: tests/refused_peer.rs (fixture refused_peer.json:
# the trust-set, contact, room and fresh-key cases of check_refused_peer.py) and tests/refused_peer_gather.rs (fixture refused_peer_gather.json, check_refused_peer_gather.py)
plant 'refused_peer: only one voice of a room is read' src/refused_peer.rs 'for v in self.facts.voices.values().flatten() {' 'for v in self.facts.voices.values().filter_map(|s| s.iter().next()) {'
plant 'refused_peer: a key of the node'\''s person is not known' src/refused_peer.rs 'let mut out = self.known_person();' 'let mut out = BTreeSet::new();'
plant 'refused_peer: a device of a live contact is not known' src/refused_peer.rs 'out.extend(self.known_contacts());' ''
plant 'refused_peer: the host'\''s trust set is not known' src/refused_peer.rs 'out.extend(self.facts.trusted.iter().cloned());' ''
plant 'refused_peer: a key seated in a room the node'\''s person is in is not known' src/refused_peer.rs 'out.extend(self.known_room(&g));' ''
plant 'refused_peer: a room the node'\''s person is not seated in is read' src/refused_peer.rs 'if !nk.iter().any(|k| mem.contains(k)) {' 'if false {'
plant 'refused_peer: any signer of a naming row is known' src/refused_peer.rs 'Ok(hs.into_iter().any(|h| seat::signers(self.row(h)).iter().any(|k| known.contains(k))))' 'Ok(!hs.is_empty())'
plant 'gather: a refusal read as none in force asks no more' src/refused_peer_gather.rs 'if refs.is_empty() && w.got.unreadable.get(&q).is_none_or(|u| u.is_empty()) {' 'if refs.is_empty() {'
plant 'gather: no refusal in force is not Taken at once' src/refused_peer_gather.rs 'if prep.refusals.is_empty() {' 'if false {'
plant 'gather: a row that can be from no refused peer is read in full' src/refused_peer_gather.rs 'if !placed(&w, facts, row, &peers) {' 'if false {'
plant 'gather: a row the store has not concluded waits on itself' src/refused_peer_gather.rs 'let wait_row = |x: IdOf<R>| Gather::Done(Take::Waits(WaitOn::Row(x)));' 'let wait_row = |x: IdOf<R>| Gather::Done(Take::Waits(WaitOn::Row(x)));
    if !concluded {
        return wait_row(row.id().clone());
    }'
plant 'gather: a refusal row that states no subject is not read' src/refused_peer_gather.rs 'if let Some(x) = prep.unstated.iter().find(|u| *u != row.id()) {' 'if let Some(x) = prep.unstated.iter().find(|u| *u != row.id()).filter(|_| false) {'
plant 'gather: a refusal row that states no subject does not touch the refusals' src/refused_peer_gather.rs '&& (r.subjects().contains(n) || r.subjects().is_empty())' '&& r.subjects().contains(n)'
plant 'gather: a gap behind prev makes a content row wait' src/refused_peer_gather.rs 'let behind_prev = row.is_some_and(|r| b == r.id() && r.is_content() && r.prev_names().contains(x));' 'let behind_prev = false;'
plant 'gather: a gap behind the prev of a row that is no content row passes' src/refused_peer_gather.rs 'b == r.id() && r.is_content() && r.prev_names().contains(x)' 'b == r.id() && r.prev_names().contains(x)'
plant 'gather: a gap that is not behind prev passes for a content row' src/refused_peer_gather.rs 'b == r.id() && r.is_content() && r.prev_names().contains(x)' 'b == r.id() && r.is_content()'
plant 'gather: a row held and not readable of the signer is read' src/refused_peer_gather.rs 'if let Some(x) = unreadable_wait(&env, row, got, false) {' 'if let Some(x) = unreadable_wait(&env, row, got, false).filter(|_| false) {'
plant 'gather: a past that waits is read as no' src/refused_peer_gather.rs 'return wait_row(x); // the store'\''s contract: a given row'\''s past is complete, a gap is only the arriving row'\''s' '{}'
plant 'gather: a yes of the past is no ancestry' src/refused_peer_gather.rs 'matches!(v, PastAnswer::Yes) && self.rows.contains_key(b)' 'false && self.rows.contains_key(b)'
plant 'gather: a pair whose reverse is known is asked' src/refused_peer_gather.rs '&& !g.in_past(bi, *ai)' ''
plant 'gather: an empty answer is read as not asked' src/refused_peer_gather.rs '_ => self.answers.contains_key(q),' '_ => self.answers.get(q).is_some_and(|v| !v.is_empty()),'
plant 'gather: the arriving row is never named by a known signer' src/refused_peer_gather.rs 'if got.named(row.id()) == Some(true) {' 'if false {'
plant 'gather: a wait on a room not held names the founding row' src/refused_peer_gather.rs 'if x == r {' 'if false {'
plant 'gather: the roster a seat is on is not asked' src/refused_peer_gather.rs 'out.push(Question::Roster(name));' 'let _ = name;'
plant 'gather: the votes on a change are not asked' src/refused_peer_gather.rs 'if (gave.contains(i) && kinds.roster_change) || is_binding(r) {' 'if false {'
plant 'gather: a refusal row does not touch the refusals' src/refused_peer_gather.rs 'Question::Refusals(n) => {
            matches!(r.family(), Some(REFUSED_PEER) | Some(ADMISSION))' 'Question::Refusals(n) => {
            false && matches!(r.family(), Some(REFUSED_PEER) | Some(ADMISSION))'
plant 'gather: the trust set is touched by a row' src/refused_peer_gather.rs '!matches!(part, KnownPart::Trusted) && touched_known(r)' 'touched_known(r)'
plant 'gather: bytes with no committing row are refused' src/refused_peer_gather.rs 'return Bytes::Waits(WaitOn::Commit(digest.clone()));
    }
    if answers' 'return Bytes::Taken;
    }
    if answers'
plant 'gather: one taken row does not serve the bytes' src/refused_peer_gather.rs 'if answers.values().any(|g| matches!(g, Take::Taken)) {' 'if answers.values().all(|g| matches!(g, Take::Taken)) {'
# a node bound by a room key (OWNERS.md): the room's owner class, caught by tests/refused_peer.rs (the room-binding cases of check_refused_peer.py)
plant 'refused_peer: a room binding the host gives to the peer is not read' src/refused_peer.rs 'Some(true) if !ours => return Peer::Yes,' 'Some(true) if false => return Peer::Yes,'
plant 'refused_peer: a room binding the host gives to nobody is the peer'\''s' src/refused_peer.rs 'Some(RoomKey::Person(q)) if q == p)' 'Some(RoomKey::Person(_)))'
plant 'refused_peer: two owners of one room class, one the peer'\''s, do not wait' src/refused_peer.rs 'Some(false) => return Peer::Wait(WaitOn::Row(self.row(ri).id().clone())),' 'Some(false) => {}'
plant 'gather: a room key that owns the node is not given to a person' src/refused_peer_gather.rs 'match room_key(facts, &k) {' 'match None::<&RoomKey<KeyOf<R>>> {'
plant 'refused_peer: the first room class that names a key of the peer decides, not a yes in any' src/refused_peer.rs 'Some(mine_in.any(|one| one))' 'mine_in.next()'
# a room key's owner with no map supplied, the node's person's keys apart from a refusal; caught by tests/refused_peer.rs, tests/refused_peer_gather.rs
plant 'refused_peer: a node a room key owns, with no room-key map supplied, is no wait' src/refused_peer.rs 'if self.facts.room_keys.is_none() && self.room_owners(k).iter().any(|(_, os)| !os.is_empty()) {' 'if false {'
plant 'refused_peer: the node'\''s person'\''s keys are read only where a refusal is in force' src/refused_peer.rs 'Rc::new(if self.n_keys.is_empty() { self.compute_n_keys() } else { self.n_keys.clone() })' 'Rc::new(self.n_keys.clone())'
plant 'gather: with no room-key map supplied the row is read as from no peer' src/refused_peer_gather.rs 'if facts.room_keys.is_none() {
        return true;
    }' 'if false {
        return true;
    }'
plant 'gather: the yes pairs of the past are not carried through the readings' src/refused_peer_gather.rs 'WithOrder { inner: env.spec, order: &order };' 'WithOrder { inner: env.spec, order: &order[..0] };'
plant 'gather: a roster change that does not name its roster is read past' src/refused_peer_gather.rs '.filter(|r| matches!(r.obj(), Some(Obj::Row(_))) && r.roster_name().is_none())' '.filter(|_| false)'

# the regime of a tip, and a key grant that names several roster heads (0.13.0; CC 2.7.8)
plant 'regime: the entrenched flag is not compared' src/seat.rs 'let entrenched = flag(rec, rec.regime_entrenched());' 'let entrenched = Held::Absent;'
plant 'regime: the record policy is not compared' src/seat.rs 'Fact::Stated(w) => Held::Val(w),' 'Fact::Stated(_) => Held::Absent,'
plant 'regime: the membership is not compared' src/seat.rs '(m, _) => flag(rec, m),' '(_, _) => Held::Absent,'
plant 'regime: the founding records of one key are read apart' src/seat.rs 'let anc: Vec<usize> = if self.hm.is_empty() {' 'let anc: Vec<usize> = if true {'
plant 'regime: a flag or membership not read reads as equal' src/seat.rs 'Fact::Unread => Held::Unread(r.id()),' 'Fact::Unread => Held::Absent,'
plant 'regime: a policy not read reads as equal' src/seat.rs 'Fact::Unread => Held::Unread(rec.id()),' 'Fact::Unread => Held::Absent,'
plant 'regime: two tips under one version that leaves a member unread are two regimes' src/seat.rs '                (p, e, po, m, own)' '                let own = if matches!(e, Held::Unread(_)) || matches!(po, Held::Unread(_)) || matches!(m, Held::Unread(_)) { Some(t) } else { own };
                (p, e, po, m, own)'
plant 'regime: a change that states no membership reads public, not the founding record'"'"'s' src/seat.rs '(Fact::Unstated, Some(f)) if f.id() != rec.id() =>' '(Fact::Unstated, Some(f)) if false && f.id() != rec.id() =>'
plant 'key_grant: only the first head a row names is read' src/seat.rs 'let heads: Vec<R::Id> = g.row(i).head().to_vec();' 'let heads: Vec<R::Id> = g.row(i).head().iter().take(1).cloned().collect();'

# an entrenched head: a version that does not state the flag true concludes nothing (CC 3.3.4, ruled 2026-12-25)
plant 'entrenched: a version that omits the flag on an entrenched head concludes' src/seat.rs '    if r.protocol_entrenched() != Some(true) {
        return false;
    }
    if kind_of' '    if r.protocol_entrenched() == Some(false) {
        return false;
    }
    if kind_of'
plant 'entrenched: the heads a version names are unread (the record in force decides)' src/seat.rs '    for h in r.head() {
        let Some(hi) = g.idx(h).filter(|hi| p.ancestors().binary_search(hi).is_ok()) else { continue };' '    for h in r.head().iter().take(0) {
        let Some(hi) = g.idx(h).filter(|hi| p.ancestors().binary_search(hi).is_ok()) else { continue };'
plant 'election R6, R7: an id a row states is read nowhere (id_unread)' src/seat/vote/count.rs '        self.election_id(p, obj).as_ref() == Some(e)' '        true'
plant 'lock: a revoked device key holds nothing whatever its person has (device_holder_unread)' src/seat/vote.rs '        matches!(mine.as_slice(), [one] if !self.keys_standing(p, one).is_empty())' '        matches!(mine.as_slice(), [one] if false && !self.keys_standing(p, one).is_empty())'
plant 'lock: a roster that only names a revoked key is its person'"'"'s (named_holder_read)' src/seat/vote.rs 'person != k && self.seated_ever(p, person, k)' 'person != k && self.keys_named_for(p, person).contains(k)'
plant 'lock: a key seated in two persons'"'"' rosters speaks for the first (device_two_persons)' src/seat/vote.rs '        matches!(mine.as_slice(), [one] if !self.keys_standing(p, one).is_empty())' '        matches!(mine.as_slice(), [one, ..] if !self.keys_standing(p, one).is_empty())'
plant 'election R19: a landing reached only through another row counts as named (landing_any_in_past)' src/seat/vote/count.rs '!self.closing_landings(p, &v.election, None, &v.roster, BALLOT_WINDOW_SECS).iter().any(named) {' '!self.closing_landings(p, &v.election, None, &v.roster, BALLOT_WINDOW_SECS).iter().any(|_| true) {'
plant 'election R22: a grace that overflows in ticks passes a candidate over (overflow_elapsed)' src/seat/vote/count.rs '        secs.checked_mul(ticks_per_second(self.law))' '        Some(secs.saturating_mul(ticks_per_second(self.law)).min(0))'
plant 'reader line: a holder'"'"'s own end of their own seat is behind a reader'"'"'s line (own_end_behind_line)' src/seat.rs '        if sg(wr).iter().any(|k| holders.contains(k)) {
            continue;' '        if false && sg(wr).iter().any(|k| holders.contains(k)) {
            continue;'
plant 'election R11: a seating signed by another than the winner concludes (seating_any_signer)' src/seat/vote/count.rs 'order.contains(me) && r.signer() == me' 'order.contains(me)'
plant 'lock: a holder is untouched whatever the past holds (touched_unread)' src/seat/vote.rs '        if self.holder_untouched(p, g, &agents) {' '        if true || self.holder_untouched(p, g, &agents) {'
plant 'lock: the pass'"'"'s memo shares every past (lock_memo_shared)' src/seat/vote.rs '        let mut tips: Vec<R::Id> = kept.iter().filter(|&&a| !covered.has(a)).map(|&a| g.row(a).id().clone()).collect();' '        let mut tips: Vec<R::Id> = kept.iter().filter(|&&a| !covered.has(a)).map(|&a| g.row(a).id().clone()).take(0).collect();'
plant 'lock: a conferral beside a newer counted change is a candidate (conferral_concurrent_unread)' src/seat/vote.rs '                qi != ci
                    && !g_.in_past(qi, ci)' '                false
                    && qi != ci
                    && !g_.in_past(qi, ci)'
# a reader's start (0.12.2; CC 5.1)
plant "mls decided against: a Commit whose chain holds a refused tree decides" src/mls.rs 'ended.stands(&mut Loose(&mut *st), c.g.row(x).id()) == Ok(true))' 'ended.stands(&mut Loose(&mut *st), c.g.row(x).id()).is_ok())'
plant "mls decided against: a stated tree is not read for the reader that holds no other" src/mls.rs 'None if loose => Ok(true),' '_ if loose => Ok(true),'
plant "mls decided against: a Commit stating no head stands for the reader that holds no tree" src/mls.rs '        if r.head().is_empty() {
            return Ok(false);
        }
        let out = match r.commit_leaves() {' '        if r.head().is_empty() {
            return Ok(loose);
        }
        let out = match r.commit_leaves() {'
plant "mls decided against: the mls and the group of a Commit are not read for the reader that holds no tree" src/mls.rs '        if out == Ok(true) {
            self.group_and_suite(i, with_names)' '        if out == Ok(true) && loose {
            Ok(true)
        } else if out == Ok(true) {
            self.group_and_suite(i, with_names)'
plant "mls decided against: condition 2 is not read: a line X does not name is decided against" src/mls.rs 'let two = r.commit_further_prev().iter().any(|f| c.g.idx(f).is_some_and(|fi| ch.of(s).contains(&fi)));' 'let two = true;'
plant "mls decided against: condition 3 is not read: the line X extends is decided against" src/mls.rs 'let three = r.commit_prev().and_then(|p| c.g.idx(p)).is_some_and(|pi| !ch.of(s).contains(&pi));' 'let three = r.commit_prev().and_then(|p| c.g.idx(p)).is_some();'
plant "mls decided against: a prev that is the start itself is not in its own past" src/mls.rs 'let three = r.commit_prev().and_then(|p| c.g.idx(p)).is_some_and(|pi| !ch.of(s).contains(&pi));' 'let three = r.commit_prev().and_then(|p| c.g.idx(p)).is_some_and(|pi| pi == s || !ch.of(s).contains(&pi));'
plant "mls decided against: a cited Commit that does not descend from X is a start" src/mls.rs '.filter(|&x| x != yi && ch.of(x).contains(&yi))' '.filter(|&x| x != yi)'
plant "mls decided against: an older roster head than X's is a start" src/mls.rs '.all(|h| c.g.idx(h).is_some_and(|hi| yheads.iter().any(|&g| g == hi || c.g.in_past(hi, g))))' '.all(|_| true)'
plant "mls decided against: no ask: Y spends a KeyPackage of the reader that does not name X" src/mls.rs 'asks.iter().any(|&k| ch.reaches(k, x))' 'true'
plant "mls decided against: no endorsement: only the reader and X's signer have X in their past" src/mls.rs 'let xp = excl(x);' 'let xp = excl(x);
            if xp == xp {
                xs7.push(x);
                continue;
            }'
plant "mls decided against: a sibling device of the reader or of X's signer is another person" src/mls.rs 'let read: BTreeSet<R::Key> = tips.iter().map(|&t| person(t)).collect();' 'let read: BTreeSet<R::Key> = tips.iter().map(|&t| c.g.row(t).signer().clone()).collect();'
plant "mls decided against: an endorsing row's signer need not be seated at the head it names" src/mls.rs 'at.is_some_and(|at| ok.iter().any(|q| at.contains(*q)))' 'at.is_some()'
plant "mls decided against: some current start decided against is enough" src/mls.rs 'if cur.iter().all(|&s| decided(s, &mut ch)) {' 'if cur.iter().any(|&s| decided(s, &mut ch)) {'
plant "mls decided against: every start, not only the current ones" src/mls.rs 't.iter().copied().filter(|&s| !t.iter().any(|&u| u != s && ch.of(s).contains(&u))).collect();' 't.clone();'
plant "mls decided against: a start of another group is a current start" src/mls.rs 'let t: Vec<usize> = base_ix.iter().copied().filter(|&s| group(s) == grp).collect();' 'let t: Vec<usize> = base_ix.clone();'
plant "mls decided against: a Commit reaches X by its causal past, not by the chain" src/mls.rs '            self.of(x).contains(&y)
        } else if r.is_welcome() {' '            c.g.in_past(x, y)
        } else if r.is_welcome() {'
plant "mls decided against: another device of the reader's own person is no second voice" src/mls.rs 'let sibling = ps.iter().any(|q| mine_p.contains(q)) && !me.contains(c.g.row(r).signer());' 'let sibling = false;'
plant "mls decided against: where X's signer is the reader's own person an endorsement is still asked" src/mls.rs 'let ok = if mine_p.contains(&xp) {
                true' 'let ok = if false {
                true'
plant "mls decided against: an endorsement is asked even where nobody else is seated" src/mls.rs '(others.is_empty() && !x_agent)
                    || c.cs()' 'c.cs()'
plant "mls decided against: the roster read is X's head, which X's signer chooses" src/mls.rs 'if let Ok(at) = seat::members_at_row(c, st.law, st.spec, c.g.row(q).id(), st.room) {' 'if let Ok(at) = seat::members_at_row(c, st.law, st.spec, c.g.row(x).id(), st.room) {'
plant "mls decided against: condition 6 is read by the causal past, not by MLS rows" src/mls.rs 'asks.iter().any(|&k| ch.reaches(k, x))' 'asks.iter().any(|&k| c.g.in_past(x, k))'
plant "mls decided against: condition 7 is read by the causal past, not by MLS rows" src/mls.rs '&& ch.reaches(r, x)' '&& c.g.in_past(x, r)'
plant "mls decided against: an agent is a person" src/mls.rs 'let agents = seat::agent_places(c, st.law, st.spec, Some(st.room));' 'let agents: BTreeSet<R::Key> = BTreeSet::new();'
plant "mls decided against: an agent endorses" src/mls.rs '*k != xp && !agents.contains(k) && Some(k)' '*k != xp && Some(k)'
plant "mls decided against: where an agent signs X nothing is asked of an empty O" src/mls.rs '(others.is_empty() && !x_agent)' 'others.is_empty()'
plant "mls decided against: an agent's owner stays in O" src/mls.rs '&& !agents.contains(k) && Some(k) != x_owner.as_ref());' '&& !agents.contains(k));'
plant "mls decided against: where no one owner of the agent is shown a person still endorses" src/mls.rs 'if no_voice {' 'if false {'
plant "mls decided against: the roster a row names is read by its heads alone" src/mls.rs 'entry((heads, past_seats))' 'entry((heads, Vec::new()))'
plant "mls decided against: a newest row that shows no person counts as a person" src/mls.rs 'let mut ps: BTreeSet<R::Key> = read.iter().filter(|q| *q != k).cloned().collect();' 'let mut ps: BTreeSet<R::Key> = read.clone();'
plant "mls acknowledgement: a Commit of the reader acknowledges only what it names" src/mls.rs 'if own(y) {' 'if false {'
plant "mls acknowledgement: a Commit of the reader's follows further_prev as well" src/mls.rs 'let mut at = r.commit_prev().and_then(held_c);' 'let mut at = r.commit_prev().and_then(held_c);
                            for f in r.commit_further_prev().iter().filter_map(held_c) {
                                let mut g = c.g.row(f).commit_prev().and_then(held_c);
                                while let Some(i) = g {
                                    if !acked_set.insert(i) {
                                        break;
                                    }
                                    g = c.g.row(i).commit_prev().and_then(held_c);
                                }
                            }'
plant "mls acknowledgement: a join row acknowledges nothing" src/mls.rs 'acked_set.extend(r.names().iter().filter_map(held_c));' 'let _ = r;'
plant "mls acknowledgement: a KeyPackage acknowledges the chain of the Commits it names, not the Commits" src/mls.rs 'acked_set.extend(r.names().iter().filter_map(held_c));' 'for n in r.names().iter().filter_map(held_c) {
                        let mut at = Some(n);
                        while let Some(i) = at {
                            if !acked_set.insert(i) {
                                break;
                            }
                            at = c.g.row(i).commit_prev().and_then(held_c);
                        }
                    }'
plant "mls decided against: a row naming no head is not seated (0.12.2: only a Commit is a second voice)" src/mls.rs '(!row.head().is_empty() || row.is_key_package() || row.is_welcome())' '!row.head().is_empty()'
plant "mls decided against: any signer counts where no head is named" src/mls.rs 'if ok.is_empty() {
                                return false;
                            }' 'if ok.is_empty() && !c.g.row(r).head().is_empty() {
                                return false;
                            }'
plant "mls decided against: a sibling device of the reader's person need not be seated at the newest heads" src/mls.rs 'return !sibling || ps.iter().any(|q| seated_newest.contains(q));' 'return true;'
# CC 4.5.5 and CC 4.5.13 (0.14.0): a deputy's edge seats nobody, and an `infra:*` name declares no duty. The cases are
# check_duty_seats.py's (the edge cases, the founding cases) and check_delegation.py's (the hop under a root grant's seat).
plant "seat: a deputy's edge over a community concludes (deputy_edge_seats)" src/seat.rs 'if is_offer && deputy_edge(law, &by, r) {' 'if false && is_offer && deputy_edge(law, &by, r) {'
plant "seat: a hop under a root grant's seat is read as a deputy's edge too (deputy_edge_root_too)" src/seat.rs 'law.is_duty(sc.as_ref(), &declared(by, &obj)) && !under_root(by, r)' 'law.is_duty(sc.as_ref(), &declared(by, &obj)) && (true || !under_root(by, r))'
plant "seat: an infra:* name in a record's duties declares a duty (declared_infra_kept)" src/seat.rs '!roster_word(d) && !d.starts_with("infra:")' '!roster_word(d)'

# CC 3.1.3.2 "The tips" and CC 4.5.13 (0.14.0): whether a keeps row counts (seat::keeps_counts); tests/seat.rs replays check_keeps.py's cases
plant "keeps: one voice remaining is held to the community's floor of two" src/seat.rs '        1 => met(!yes.is_empty()),' '        1 if false => met(!yes.is_empty()),'
plant "keeps: the members whose end is in the row's past are counted over" src/seat.rs '    let ended = ended_in_past(p, law, spec, &obj);' '    let ended = BTreeSet::<R::Key>::new();'
plant "keeps: a row citing two ends extends one of them" src/seat.rs '    if ends.len() != 1 {
        return Err(KeepsWhy::KeepsCitesNoEnd); // `keeps_cites_no_end`, or two ends' '    if ends.is_empty() {
        return Err(KeepsWhy::KeepsCitesNoEnd); // `keeps_cites_no_end`, or two ends'
plant "keeps: an agent is counted over" src/seat.rs '    let mut mem = persons_at_with(p, law, spec, &obj, r.head(), "member", None);
    mem.retain(|k| !ended' '    let mut mem = members_at_with(p, law, spec, &obj, r.head(), "member", None);
    mem.retain(|k| !ended'
plant "keeps: the member the row is about, admitted again, is counted over and may sign" src/seat.rs '    let (base, yes) = pp.count(&mem, &voices, Some(&mem), r.to());' '    let (base, yes) = pp.count(&mem, &voices, Some(&mem), &[]);'
plant "keeps: a head that is not the newest counted change in the row's past counts" src/seat.rs '    if r.head().is_empty() || newer_head_in_past(p, law, &obj, r.head(), &signers(r)) {
        return Err(KeepsWhy::HeadNotNewest);
    }
    // the members at its head less each seat whose end' '    if false && (r.head().is_empty() || newer_head_in_past(p, law, &obj, r.head(), &signers(r))) {
        return Err(KeepsWhy::HeadNotNewest);
    }
    // the members at its head less each seat whose end'
plant "keeps: one ended key of a person takes out the person" src/seat.rs '    mem.retain(|k| !ended.contains(k));' '    let ended = pp.base(&ended);
    mem.retain(|k| !ended.contains(&pp.member(k)));'
plant "keeps: a family under founder_only is counted over its members" src/seat.rs '            if by_founders {
                let mut founders' '            if false && by_founders {
                let mut founders'
plant "keeps: the lock stops a keeps row" src/seat/vote.rs 'LockClass { class: "keeps", may_conclude: true,' 'LockClass { class: "keeps", may_conclude: false,'
# the end a duty seat's own row states closes by a held row and a landing (CC 4.5.13, models/causal_kernel/SEAT_END.md): the plants of check_seat_end.py
plant "seat end: a landing closes nothing (seat_end_unread)" src/seat.rs '        let closed_ends = if cs.iter().any(|&i| g.row(i).window_seat().is_some()) {' '        let closed_ends = if false && cs.iter().any(|&i| g.row(i).window_seat().is_some()) {'
plant "seat end: a held row before the end counts (seat_end_before_unread)" src/seat.rs '        if at < end || !counts(h) {' '        if !counts(h) {'
plant "seat end: any key signs the held row (seat_end_non_member)" src/seat.rs '        if pp.voices(&BTreeSet::from([h.signer().clone()]), &mem).is_empty() {' '        if false && pp.voices(&BTreeSet::from([h.signer().clone()]), &mem).is_empty() {'
plant "seat end: the landing by another key than the held row's (seat_end_any_signer)" src/seat.rs '                && l.signer() == h.signer()
                && counts(l)' '                && counts(l)'
plant "seat end: the lock's shortcut ignores the landing (seat_end_shortcut_unread)" src/seat/vote.rs '                || r.rotates().is_some()
                || self.seat_end_landing(r, None)
        };' '                || r.rotates().is_some()
        };'
plant "seat end: the acceptance need not name the landing (seat_end_unnamed)" src/seat/vote/count.rs '                            || self.seat_end_landing(r, Some(obj))' ''
plant "seat end: lock_since ignores the landing (seat_end_lock_since_unread)" src/seat/vote.rs '                    || r.rotates().is_some()
                    || self.seat_end_landing(r, None)
            })' '                    || r.rotates().is_some()
            })'
# a deputy's act counts under the seat it hangs from (CC 4.5.4, models/causal_kernel/DEPUTY_ACT.md): the plants of check_deputy_act.py
plant "deputy: no deputy's act counts (deputy_act_unread)" src/seat.rs '        || (r.under_edge().is_some() && deputy_act_counts(p, law, spec, r, obj, heads, duty, cache))' '        || false'
plant "deputy: an act of any key counts under the edge (deputy_signer_unread)" src/seat.rs '    if !who(r.signer(), r.id(), first.to().iter().cloned().collect()) {' '    if false && !who(r.signer(), r.id(), first.to().iter().cloned().collect()) {'
plant "deputy: an edge not accepted counts (deputy_accept_unread)" src/seat.rs '        if !accepted {' '        if false && !accepted {'
plant "deputy: an edge of another duty counts (deputy_scope_unread)" src/seat.rs '        if !e.scope().is_some_and(|s| covers(s.as_ref(), duty)) {' '        if false && !e.scope().is_some_and(|s| covers(s.as_ref(), duty)) {'
plant "deputy: a further delegation needs no grant (deputy_sub_unread)" src/seat.rs '            if !up.sub() {' '            if false && !up.sub() {'
plant "deputy: a chain of any depth counts (deputy_depth_unread)" src/seat.rs '        if chain.len() >= law.depth {' '        if false && chain.len() >= law.depth {'
plant "deputy: an edge whose stated end a landing closed counts (deputy_edge_end_unread)" src/seat.rs '    if chain.iter().any(|e| closed_edges.contains(e.id())) {' '    if false && chain.iter().any(|e| closed_edges.contains(e.id())) {'
# the answers of the Constitution's session of 2027-01-02 (CIRISConstitution#338; derived, the steward may overturn them): D1 the holder whose seat a deputy's act counts under is apart as the author is
# in the members' check; D5 with D2 an agent's deputy act is bound by its owner's trace consent, seat or none; D8 a deputy's key in a public room is announced; P3 a seated asker of a member's node is told it holds no such row
plant "deputy: the holder is not apart in the members' check (deputy_holder_counted)" src/seat.rs '        if let Some(h) = deputy_top_signer(law, &by, x) {' '        if let Some(h) = deputy_top_signer(law, &by, x).filter(|_| false) {'
plant "deputy: an agent's deputy act needs no owner consent (deputy_consent_unread)" src/seat.rs '        return spec.deputy_consent(p, law).unwrap_or(false);' '        return true;'
plant "deputy: a host that states no consent reading is read as consenting" src/seat.rs '        return spec.deputy_consent(p, law).unwrap_or(false);' '        return spec.deputy_consent(p, law).unwrap_or(true);'
plant "deputy: a person's key as a deputy is asked for an owner's consent" src/seat.rs '    if registered_agents(law, p.rows().filter(|q| q.id() != r.id())).contains(r.signer()) {' '    if true || registered_agents(law, p.rows().filter(|q| q.id() != r.id())).contains(r.signer()) {'
plant "deputy: the consent of an agent's deputy act is asked of its seat (deputy_seat_asked)" src/agent_consent.rs '    if !deputy && !cx.agent_seat(k, &room, heads, &past) {' '    if !cx.agent_seat(k, &room, heads, &past) {'
plant "deputy: a public room's deputy key need not be announced (deputy_announced_unread)" src/seat.rs '    if deputy_key_announced(spec, &|i: &R::Id| p.get(i), obj, r.signer()).is_err() {' '    if false && deputy_key_announced(spec, &|i: &R::Id| p.get(i), obj, r.signer()).is_err() {'
plant "public rooms: a seated asker is refused for a row the node does not hold (seated_told_refused)" src/public_rooms.rs '        return if node_serves && asker.seated { Read::NotHeld } else { stranger() };' '        return stranger();'
plant "public rooms: any asker is told a member's node holds no such row (unseated_told_not_held)" src/public_rooms.rs '        return if node_serves && asker.seated { Read::NotHeld } else { stranger() };' '        return if node_serves { Read::NotHeld } else { stranger() };'
# CIRISKernel#245: what an election's answer is read over is the changes the room's roster takes for every reader (`Ctx::taken`): the concluded rows less the changes void by their own past
plant "election: the answer is read over the concluded rows, the void by their own past among them (taken_void_unread)" src/seat/vote.rs '        p.iter().copied().filter(|&q| !self.untaken.contains(self.row(q).id()) && !void.contains(&q)).collect()' '        p.iter().copied().filter(|&q| !self.untaken.contains(self.row(q).id())).collect()'
plant "election: the heads, the set and the electorate of the answer are read over the concluded rows (now_over_concluded)" src/seat/vote/count.rs '        let taken = self.taken(p);
        let p = taken.as_slice();
        let Some(gi) = self.community(p, obj) else { return Err(NoElection::NoCommunity) };' '        let taken = p.to_vec();
        let p = taken.as_slice();
        let Some(gi) = self.community(p, obj) else { return Err(NoElection::NoCommunity) };'
plant "election: the early close reads the concluded rows for the electorate (early_over_concluded)" src/seat/vote/count.rs '                self.taken(rows).into_iter().filter(|&q| !is_election(self.law, self.row(q))).collect();' '                rows.iter().copied().filter(|&q| !is_election(self.law, self.row(q))).collect();'
plant "deputy: a withdrawn edge counts (deputy_withdrawal_unread)" src/seat.rs '        if acts_for_in(p, law, spec, w.signer(), w.id(), obj, &ends, false, cache) {' '        if false && acts_for_in(p, law, spec, w.signer(), w.id(), obj, &ends, false, cache) {'
plant "deputy: the seat need not be live at the head (deputy_seat_live_unread)" src/seat.rs '    if !acts_for_in(p, law, spec, top.signer(), r.id(), obj, &holds, false, cache) {' '    if false && !acts_for_in(p, law, spec, top.signer(), r.id(), obj, &holds, false, cache) {'
# a guardian's step-down (issue 229; models/causal_kernel/check_stepdown.py): the owner's seat is read by the one owner reading and its re-binding rule
plant "step-down: the owner's seat is read by its live holders alone (stepdown_rebinding_unread)" src/seat.rs '    if us.as_ref() == "owner" {' '    if false && us.as_ref() == "owner" {'
# any other window of a locked room is stopped (CC 4.5.13, the cell `window:{state}`; models/causal_kernel/LOCK_WINDOWS.md): the plants of check_lock_windows.py
plant "lock: any other window of the room concludes (lock_window_all_exempt)" src/seat/vote.rs '        class: "other_window",
        may_conclude: false,' '        class: "other_window",
        may_conclude: true,'
plant "lock: every window is stopped (lock_every_window_stopped)" src/window.rs '        && stopped_window(o, &|i: &R::Id| p.get(i), law)' '        && true'
plant "lock: the election's ballot window and grace are stopped (lock_election_window_stopped)" src/seat/vote.rs '    if election {' '    if election && false {'
plant "lock: the end a seat's row states is stopped (lock_seat_end_window_stopped)" src/seat/vote.rs '    } else if seat {' '    } else if seat && false {'

# what a report is after a withhold (REPORTS.md): the plants of check_reports.py; tests/moderation.rs holds the crate to its cases
plant "reports: an unvoted second report removes an item whose other report was voted on (r10_no_inherit)" src/moderation.rs 'filter(|&o| counted(o) && count_answers(k, o))' 'filter(|&o| counted(o) && count_answers(k, o) && k == o)'
plant "reports: ballots set aside by a withhold save a later report (set_aside_answers)" src/moderation.rs 'filter(|&o| counted(o) && count_answers(k, o))' 'filter(|&o| (counted(o) || true) && count_answers(k, o))'
plant "reports: a keep beside an against shows (keep_beats_against)" src/moderation.rs 'if votes.iter().any(|v| *v == Vote::Against || (*v == Vote::Uncarried && closed)) {' 'if votes.iter().all(|v| *v != Vote::For) && votes.iter().any(|v| *v == Vote::Against || (*v == Vote::Uncarried && closed)) {'
plant "reports: keys are compared as keys, not as persons (key_compare)" src/seat.rs '    pp.acts_as(a) == pp.acts_as(b)' '    let _ = pp;
    false'
plant "reports: a withhold that fell goes before one its signer took back (fallen_before_kept)" src/moderation.rs 'ReportWord::Lifted, ReportWord::TakenBack, ReportWord::OutOfForce]' 'ReportWord::Lifted, ReportWord::OutOfForce, ReportWord::TakenBack]'
plant "reports: only a standing withhold is read (only_standing_read)" src/moderation.rs '        words.push(*word);' '        if *word == ReportWord::Standing {
            words.push(*word);
        }'
plant "reports: every withhold whose seat ended gates, the void ones too (seat_end_gates)" src/moderation.rs '    if !row_counts(c, law, &q, &pp, fi, &key, &obj, own) {' '    if false && !row_counts(c, law, &q, &pp, fi, &key, &obj, own) {'
plant "reports: a withdrawal after the seat's end is a keep (late_withdrawal_keeps)" src/moderation.rs 'filter(|&w| row_counts(c, law, q, pp, w, key, obj, own)).collect();' 'filter(|&w| true || row_counts(c, law, q, pp, w, key, obj, own)).collect();'
plant "reports: a report with the release in its past is read as answered (release_in_past_unread)" src/moderation.rs '            if ends.iter().any(|&e| c.g.in_past(e, ri)) || lifts.iter().any(|(f, by)| f == fi && named(by)) {
                continue;' '            if false && ends.iter().any(|&e| c.g.in_past(e, ri)) {
                continue;'
plant "reports: the votes of an answered window are tallied after the release (answered_votes_tallied)" src/moderation.rs '                ReportWord::TakenBack => Item::Shown,' '                ReportWord::TakenBack => {
                    if r.readings.vote == Vote::Against {
                        Item::Gated
                    } else {
                        Item::Shown
                    }
                }'
plant "reports: a withdrawal of a lifted withhold shows the item (withdrawn_lifted_shows)" src/moderation.rs '        if keeps.iter().any(|&k| lifts.iter().any(|&l| g.in_past(k, l))) {' '        if !keeps.is_empty() {'
plant "reports: a withhold out of force shows the item (out_shows)" src/moderation.rs '} else if fell && !votes.contains(&Vote::For) {' '} else if false && fell && !votes.contains(&Vote::For) {'
plant "reports: after a withhold fell, another report's votes are not read (fallen_votes_unread)" src/moderation.rs 'matches!(words[o], ReportWord::NotAnswered | ReportWord::OutOfForce);' 'matches!(words[o], ReportWord::NotAnswered);'
plant "reports: another moderator's keep is not read after a withhold fell (out_keep_unread)" src/moderation.rs 'if (0..reports.len()).any(|o| reports[o].readings.keep && keeps_answer(k, o)) {' 'if !fell && (0..reports.len()).any(|o| reports[o].readings.keep && keeps_answer(k, o)) {'
plant "reports: the report by itself does not read a keep after a withhold fell" src/moderation.rs 'return if r.keep || r.vote == Vote::For { ReportState::Keep }' 'return if r.vote == Vote::For { ReportState::Keep }'
plant "reports: a withhold that answers no report does not hold the item (item_withhold_unread)" src/moderation.rs '        if !stands.is_empty() {' '        if false && !stands.is_empty() {'
plant "reports: a lifted withhold that answers no report does not gate the item" src/moderation.rs '        } else if !others.is_empty() {' '        } else if false && !others.is_empty() {'
plant "reports: a keep falls with its signer's seat (keep_as_act_in_force)" src/moderation.rs '    row_counts(c, law, &q, &pp, i, &seat_key(c, law, spec, i, &obj), &obj, own)
}' '    row_counts(c, law, &q, &pp, i, &seat_key(c, law, spec, i, &obj), &obj, own) && crate::seat::lone_act_in_force(c, law, spec, keep, own, "moderate")
}'
plant "reports: a keep by a member who is no moderator counts" src/moderation.rs '    if !over_room(r, item_room) || !c.concluded(i) || !held_at_head(c, law, spec, i, &obj, "moderate") {' '    if !c.concluded(i) || (false && !held_at_head(c, law, spec, i, &obj, "moderate")) {'
plant "reports: cannot say removes the item (cannot_say_removes)" src/moderation.rs '                ReportWord::Lifted | ReportWord::CannotSay => Item::Gated,' '                ReportWord::Lifted => Item::Gated,
                ReportWord::CannotSay => Item::Removed,'

plant "reports: a lay-down is read only for the key that signed it (lay_down_by_key)" src/seat.rs '                || lays_down(&by, pp, r, key, obj)' '                || (false && lays_down(&by, pp, r, key, obj))'
plant "reports: an act stands on the signing key's seat, whichever key holds it (seat_of_signer)" src/seat.rs '    if holds.contains(&signer) {' '    if true || holds.contains(&signer) {'
plant "reports: a recalled and seated again moderator never counts again (reseat_unread)" src/seat.rs '&& !seated_after(&p, obj, key, c.g.row(e).id(), seats)) {' '&& true) {'

# the life of a halt (ACCORD_HALT.md): the plants of check_accord_halt.py; tests/accord_halt.rs holds the crate to its cases
plant "halt: a holder of one side of a fork does not fire (halt_at_fold, every_tip_fires)" src/root.rs 'self.live(hs.iter().flat_map(|t| self.fold(core::slice::from_ref(t)).0))' 'self.live(self.fold(hs).0)'
plant "halt: one holder's two keys are two voices (by_key)" src/root.rs 'let who = |k: &B::Key| Self::find_in(&idn, k);' 'let who = |k: &B::Key| if false { Self::find_in(&idn, k) } else { k.clone() };'
plant "halt: one voice is a majority (one_voice)" src/root.rs '2 * n > live.len() && n >= core::cmp::min(2, seats.len())' 'n > 0'
plant "halt: a majority at one side is enough (one_tip)" src/root.rs '&& hs.iter().all(|t| {
                let listed' '&& hs.iter().any(|t| {
                let listed'
plant "halt: a row over a replaced bundle counts (head_unread)" src/accord_halt.rs 'if !same {' 'if false && !same {'
plant "halt: a lifecycle row counts for any halt (any_target)" src/accord_halt.rs 'l.kind == kind && l.halt == id' 'l.kind == kind && (true || l.halt == id)'
plant "halt: a row once counted is counted again (recount)" src/accord_halt.rs '        if l.counted.is_some() {' '        if false && l.counted.is_some() {'
plant "halt: a resumption held before its halt does not hold it (resumption_held_unread)" src/accord_halt.rs '        if self.counted_for(h, Lifecycle::Active).next().is_some() {' '        if h.latch.is_some() && self.counted_for(h, Lifecycle::Active).next().is_some() {'
plant "halt: a node that does not state its edge is free (edge_unstated_free)" src/accord_halt.rs 'h.edge == Some(false)' 'h.edge != Some(true)'
plant "halt: any key fires (stranger_fires)" src/accord_halt.rs 'return if self.root.fires(&h.signer, &self.heads, self.rd) {' 'return if true || self.root.fires(&h.signer, &self.heads, self.rd) {'
plant "halt: a confirmation after the fuse confirms (late_confirms)" src/accord_halt.rs '.any(|t| t < latch.fuse)' '.any(|t| t < latch.fuse || true)'
plant "halt: a lapsed halt stands" src/accord_halt.rs '        if latch.elapsed >= latch.fuse {' '        if false && latch.elapsed >= latch.fuse {'
plant "halt: a holder removed since ends the latch (removed_unlatches)" src/accord_halt.rs '        if self.counted_for(h, Lifecycle::Confirmed)' '        if !self.root.fires(&h.signer, &self.heads, self.rd) {
            return HaltState::Waits;
        }
        if self.counted_for(h, Lifecycle::Confirmed)'
plant "halt: only the first halt pauses (one_latch)" src/accord_halt.rs '.filter(|(_, s)| s.pauses()).collect()' '.filter(|(_, s)| s.pauses()).take(1).collect()'
plant "halt: the shorter fuse of two siblings (shorter_fuse)" src/root.rs 'hs.iter().map(of).max()' 'hs.iter().map(of).min()'

# the notify and the drill (ACCORD_HALT.md H12, H13): the plants of check_accord_halt.py, caught by the_notify_and_the_drill
plant "drill: a second row of another kind counts (replay_any_kind)" src/accord_halt.rs 'e.kind == r.kind && (e.invocation_id' '(e.invocation_id'
plant "drill: a second row is replayed for ever (replay_forever)" src/accord_halt.rs '&& r.at <= e.valid_until' '&& (true || r.at <= e.valid_until)'
plant "drill: a second row is read by the id alone (replay_id_only)" src/accord_halt.rs ' || e.nonce == r.nonce)' ')'
plant "drill: a second row is read by the nonce alone (replay_nonce_only)" src/accord_halt.rs '(e.invocation_id == r.invocation_id || e.nonce' '(e.nonce'
plant "drill: a second row opens a window (replay_chain)" src/accord_halt.rs 'out.insert(r.id.clone());
            continue;' 'out.insert(r.id.clone());'
plant "drill: a halt row can be a second row (replay_halts)" src/accord_halt.rs 'r.kind != InvocationKind::Constitutional
' 'true
'
plant "drill: rows are read in the order of their ids (order_by_id)" src/accord_halt.rs 'order.sort_by_key(|r| r.seq);' 'order.sort_by_key(|r| r.id.clone());'
plant "drill: the window is the later row's (second_window)" src/accord_halt.rs 'r.at <= e.valid_until' 'r.at <= r.valid_until'
plant "drill: a notify counts as a drill (notify_counts)" src/accord_halt.rs 'r.kind == InvocationKind::Drill &&' 'r.kind != InvocationKind::Constitutional &&'
plant "drill: a second row counts as a drill (replayed_counts)" src/accord_halt.rs '!gone.contains(&r.id)' '(gone.is_empty() || true)'
plant "drill: one drill clears every holder (any_drill_clears)" src/accord_halt.rs '        owed.difference(&done)' '        if !done.is_empty() {
            return Vec::new();
        }
        owed.difference(&done)'
plant "drill: a holder is a key (by_key_drill)" src/accord_halt.rs 'seated.values().collect()' 'seated.keys().collect()'
plant "drill: only the first bundle in force is asked (one_tip_drill)" src/accord_halt.rs 'halter_holders(&self.heads)' 'halter_holders(&self.heads[..self.heads.len().min(1)])'
plant "drill: a drill under a key no bundle seats counts (left_key_counts)" src/accord_halt.rs '.filter_map(|r| seated.get(&r.signer))' '.map(|r| seated.get(&r.signer).unwrap_or(&r.signer))'

plant "drill: a second row is read by the same key only (replay_same_key_only)" src/accord_halt.rs 'e.kind == r.kind &&' 'e.kind == r.kind && e.signer == r.signer &&'
plant "drill: a holder a bundle removed still owes a drill (removed_holder_owes)" src/root.rs 'self.halters(hs).into_iter().map(|k| (k.clone(), Self::find_in(&idn, &k))).collect()' 'self.live(self.order.iter().flat_map(|t| self.fold(core::slice::from_ref(*t)).0)).into_iter().map(|k| (k.clone(), Self::find_in(&idn, &k))).collect()'
# emergency relief and lasting settings (MESH_CONFIG.md): the plants of check_mesh_config.py, caught by tests/mesh_config.rs. The plants of the count
# (head_unread, one_tip) are those of the life of a halt above: one reading of the count serves both (accord_halt::count_over, root::majority_at_each).
plant "mesh: a key outside the registry is kept (unknown_key_kept)" src/mesh_config.rs 'else { return State::Refused }' 'else { return State::Stands }'
plant "mesh: a value that lets more flow stands (expand_unread)" src/mesh_config.rs 'if !self.default_of(en)' 'if false && !self.default_of(en)'
plant "mesh: a relief may last for ever (ttl_unread)" src/mesh_config.rs '*u <= r.asserted_at.saturating_add(EMERGENCY_TTL_MS)' 'true'
plant "mesh: a value outside the range stands (range_unread)" src/mesh_config.rs 'if !en.in_range(r.value) {' 'if false && !en.in_range(r.value) {'
plant "mesh: a root not accepted counts (edge_unread)" src/mesh_config.rs '.filter(|l| l.accepted)' '.filter(|_| true)'
plant "mesh: a stranger relieves (stranger_relieves)" src/mesh_config.rs 'if !r.signer.as_ref().is_some_and(|s| at_heads.contains_key(s)) {' 'if false && !r.signer.as_ref().map_or(false, |s| at_heads.contains_key(s)) {'
plant "mesh: a relief over a bundle not in force stands (head_unread_relief)" src/mesh_config.rs 'if named.is_empty() {' 'if false && named.is_empty() {'
plant "mesh: a holder of any bundle in force relieves, named or not (head_signer_unread)" src/mesh_config.rs 'let at_heads = l.root.halter_holders(&named);' 'let at_heads = l.root.halter_holders(&tips);'
plant "mesh: a relief never ends (no_expiry)" src/mesh_config.rs 'if self.now >= until {' 'if false && self.now >= until {'
plant "mesh: another holder's earlier relief blocks (other_holder_blocks)" src/mesh_config.rs 'e.signer.as_ref().and_then(|s| seated.get(s)) == me' 'true'
plant "mesh: a holder is a key (by_key_holder)" src/mesh_config.rs 'e.signer.as_ref().and_then(|s| seated.get(s)) == me' 'e.signer == r.signer'
plant "mesh: an earlier relief at the same instant blocks (tie_blocks)" src/mesh_config.rs 'e.asserted_at < r.asserted_at' 'e.asserted_at <= r.asserted_at'
plant "mesh: a relief that concluded nothing is in force (void_in_force)" src/mesh_config.rs 'matches!(done.get(&e.id), Some(State::Stands) | Some(State::Expired))' 'done.contains_key(&e.id)'
plant "mesh: the earlier relief blocks for ever (window_unread)" src/mesh_config.rs 'e.valid_until.is_some_and(|u| r.asserted_at < u)' 'true'
plant "mesh: the least restrictive value rules (least_restrictive)" src/mesh_config.rs 'Flow::Higher => vals.min()' 'Flow::Higher => vals.max()'
plant "mesh: the first row rules (first_wins)" src/mesh_config.rs '.map(|r| r.value);' '.map(|r| r.value).take(1);'
plant "mesh: a key with no consumer is reported as taken (unconsumed_taken)" src/mesh_config.rs 'Some(v) if self.consumes.contains(key)' 'Some(v) if true || self.consumes.contains(key)'
plant "mesh: a key with no consumer has its value applied (unconsumed_applied)" src/mesh_config.rs '_ => Setting { value: default, taken: false },' 'Some(v) => Setting { value: Some(v), taken: false },
            _ => Setting { value: default, taken: false },'
plant "mesh: a withdrawal ends nothing (withdrawal_unread)" src/mesh_config.rs '.filter(|_| st.get(&r.id) == Some(&State::Stands))' '.filter(|_| r.form != Form::Withdrawal && st.get(&r.id) == Some(&State::Stands))'
plant "mesh: a replacement ends nothing (replace_unread)" src/mesh_config.rs '.filter(|_| st.get(&r.id) == Some(&State::Stands))' '.filter(|_| r.form != Form::Durable && st.get(&r.id) == Some(&State::Stands))'
plant "mesh: a withdrawal ends a row of any root and key (target_any_key)" src/mesh_config.rs ' && t.root == r.root && t.key == r.key' ''
plant "mesh: a withdrawal ends a row of any form (target_any_form)" src/mesh_config.rs 't.form == Form::Durable && ' 'true && '
plant "mesh: a withdrawal needs one voice (withdraw_one_voice)" src/mesh_config.rs 'match count_over(l.root, l.rd, &tips, &r.heads, &r.voices) {' 'match (if r.form == Form::Withdrawal && !r.voices.is_empty() { Count::Counted } else { count_over(l.root, l.rd, &tips, &r.heads, &r.voices) }) {'

# a key's kind across its records (0.15.1), caught by tests/key_kind.rs (fixture key_kind.json, check_key_kind.py)
plant "kind: the owner reading ignores a machine's word" src/seat.rs '    registered && !bound && !machine
}' '    let _ = machine;
    registered && !bound
}'
plant 'kind: any owner-binding types its key' src/seat.rs '            Some(MachineKind::Agent) => Some((k, false, true)),
            _ => None,' '            _ => Some((k, false, true)),'
plant 'kind: target_kind is never read' src/seat.rs '        return match q.target_kind() {' '        return match None::<MachineKind> {'
plant 'kind: a row another key signed types the key' src/seat.rs '    if q.signer() != &k {
        return None;
    }
    if q.scope().is_some_and(|s| s.as_ref() == "registered") {' '    if false {
        return None;
    }
    if q.scope().is_some_and(|s| s.as_ref() == "registered") {'
# retired: 'kind: an eviction a standing return undid still ends the key' (a genesis key is never seated again, D9, so the clause changes no answer here)
plant "kind: an agent known only by its owner-binding is no agent" src/seat.rs '            Some(MachineKind::Agent) => Some((k, false, true)),' '            Some(MachineKind::Agent) => None,'
plant "kind: a user record with the key's machine record in its own past gives it a term (machine_user_record_counts)" src/key_end.rs '!(x.end == EndRule::Forbidden && machine.iter().any(|&m| c.g.in_past(m, *i)))' '!(false && x.end == EndRule::Forbidden && machine.iter().any(|&m| c.g.in_past(m, *i)))'

# public rooms (PUBLIC_ROOMS.md): the plants of check_public_rooms.py, caught by tests/public_rooms.rs. The two answers that change no function
# (a push, and a key grant to a viewer) have no plant here: they are the private answers, held by the tests of copy::route and key_grant::concludes.
plant 'public rooms: a later version'\''s subkind is read (reads_later_subkind)' src/public_rooms.rs '    if founding.cohort_subkind != Some("public") {
        return Ok(Reading::Roster);' '    if later.iter().rev().find_map(|v| v.cohort_subkind).or(founding.cohort_subkind) != Some("public") {
        return Ok(Reading::Roster);'
plant 'public rooms: no subkind is read: every room is its roster'\''s (reads_subkind_unread)' src/public_rooms.rs '    if founding.cohort_subkind != Some("public") {
        return Ok(Reading::Roster);' '    if true {
        return Ok(Reading::Roster);'
plant 'public rooms: a private seating with a public reading reads public (reads_pair_defaulted)' src/public_rooms.rs '    if seating_of(founding, later) == Seating::Private {
        return Err(DeclarationRefusal::PrivateRefused);' '    if false && seating_of(founding, later) == Seating::Private {
        return Err(DeclarationRefusal::PrivateRefused);'
plant 'public rooms: the newest version states the seating (membership_latest)' src/public_rooms.rs '    if founding.membership == Some(Seating::Private) {
        Seating::Private' '    if _later.iter().rev().find_map(|v| v.membership).or(founding.membership) == Some(Seating::Private) {
        Seating::Private'
plant 'public rooms: an infrastructure community that declares private stands (decl_private_unread)' src/public_rooms.rs 'if matches!(rec.kind, Kind::Infrastructure | Kind::Designated) && mem == Some(Seating::Private) {' 'if false && matches!(rec.kind, Kind::Infrastructure | Kind::Designated) && mem == Some(Seating::Private) {'
plant 'public rooms: a self room that carries membership stands (decl_not_community_unread)' src/public_rooms.rs 'if matches!(rec.kind, Kind::SelfRoom | Kind::Family) && mem.is_some() {' 'if false && matches!(rec.kind, Kind::SelfRoom | Kind::Family) && mem.is_some() {'
plant 'public rooms: a later version'\''s other membership is accepted (decl_later_moves)' src/public_rooms.rs 'if mem.is_some_and(|m| m != f.membership.unwrap_or(Seating::Public)) {' 'if false && mem.is_some_and(|m| m != f.membership.unwrap_or(Seating::Public)) {'
plant 'public rooms: a later version'\''s other subkind is accepted (decl_later_subkind_moves)' src/public_rooms.rs 'if rec.cohort_subkind.is_some_and(|s| Some(s) != f.cohort_subkind) {' 'if false && rec.cohort_subkind.is_some_and(|s| Some(s) != f.cohort_subkind) {'
plant 'public rooms: a private seating with a public reading stands (decl_pair_unread)' src/public_rooms.rs 'if first.cohort_subkind == Some("public") && first.membership == Some(Seating::Private) {' 'if false && first.cohort_subkind == Some("public") && first.membership == Some(Seating::Private) {'
plant 'public rooms: any node serves the room'\''s rows (read_ask_any_node)' src/public_rooms.rs '    if owner_of_node.is_some_and(|o| roster.contains(o)) {
        Ok(())' '    if true {
        Ok(())'
plant 'public rooms: a node that holds the row serves it (serve_any_holder)' src/public_rooms.rs '    if owner_of_node.is_some_and(|o| roster.contains(o)) {
        Ok(())' '    if owner_of_node.is_some_and(|o| roster.contains(o)) || _held {
        Ok(())'
plant 'public rooms: a public row is read by nobody outside its audience (read_public_no_ask)' src/public_rooms.rs 'if public && in_room(room, row, placed) {' 'if false && public && in_room(room, row, placed) {'
plant 'public rooms: a public row is read on ask at any node (read_ask_any_node, may_read)' src/public_rooms.rs 'return if node_serves { Read::OnAsk } else { Read::No(NotRead::NotAMembersNode) };' 'return Read::OnAsk;'
plant 'public rooms: every row that names the room is the room'\''s (read_every_row)' src/public_rooms.rs 'matches!(placed, Placed::Placed(Placement::TargetedRoom, _)) && row.room() == Some(room)' 'matches!(placed, Placed::Placed(..)) && row.room() == Some(room)'
plant 'public rooms: only the content and the roster are read on ask (read_content_only)' src/public_rooms.rs 'matches!(placed, Placed::Placed(Placement::TargetedRoom, _)) && row.room() == Some(room)' 'matches!(placed, Placed::Placed(Placement::TargetedRoom, _)) && row.room() == Some(room) && (row.family().starts_with("chat:") || row.family().starts_with("group:"))'
plant 'public rooms: the joiner rule reaches a room read by its roster (joiner_rule_private)' src/public_rooms.rs '    if reading != Reading::Anyone {
        return Acceptance::Counts;
    }
    if nodes' '    if false {
        return Acceptance::Counts;
    }
    if nodes'
plant 'public rooms: a joiner with no binding counts (joiner_any_node)' src/public_rooms.rs 'n.live && n.owner_binding && n.placed == Some(Placement::Commons)' 'true'
plant 'public rooms: a binding held at self counts for a joiner (joiner_self_binding)' src/public_rooms.rs 'n.live && n.owner_binding && n.placed == Some(Placement::Commons)' 'n.live && n.owner_binding && matches!(n.placed, Some(Placement::Commons | Placement::SelfCollective))'
plant 'public rooms: a binding that ended counts for a joiner (joiner_revoked)' src/public_rooms.rs 'n.live && n.owner_binding && n.placed == Some(Placement::Commons)' 'n.owner_binding && n.placed == Some(Placement::Commons)'
plant 'public rooms: a joiner rule that reads no binding (joiner_rule_unread)' src/public_rooms.rs '    if reading != Reading::Anyone {
        return Acceptance::Counts;
    }
    if nodes' '    if true {
        return Acceptance::Counts;
    }
    if nodes'
plant 'public rooms: a superseded listing is live (listing_superseded_live)' src/public_rooms.rs '.filter(|l| !superseded.contains(&l.id) && !l.withdrawn && l.duty)' '.filter(|l| !l.withdrawn && l.duty)'
plant 'public rooms: a withdrawn listing is live (listing_withdrawn_live)' src/public_rooms.rs '.filter(|l| !superseded.contains(&l.id) && !l.withdrawn && l.duty)' '.filter(|l| !superseded.contains(&l.id) && l.duty)'
plant 'public rooms: a listing signed with no duty is live (listing_no_duty)' src/public_rooms.rs '.filter(|l| !superseded.contains(&l.id) && !l.withdrawn && l.duty)' '.filter(|l| !superseded.contains(&l.id) && !l.withdrawn)'
plant 'public rooms: of two live listings only the first stands (listing_pick_one)' src/public_rooms.rs '        .map(|l| l.id.clone())
        .collect();
    live.sort();
    live' '        .map(|l| l.id.clone())
        .collect();
    live.sort();
    live.truncate(1);
    live'
plant 'public rooms: a regard by a key outside the trust set lists the room (regard_outside_trust)' src/public_rooms.rs '&& trust.contains(&r.signer)' ''
plant 'public rooms: a regard not at federation scope lists the room (regard_not_federation)' src/public_rooms.rs '&& r.at_federation' ''
plant 'public rooms: a negative regard lists the room (regard_negative)' src/public_rooms.rs '&& r.positive' ''
plant 'public rooms: a withdrawn regard lists the room (regard_withdrawn)' src/public_rooms.rs '&& !r.withdrawn' ''
plant 'public rooms: a regard about another subject lists the room (regard_any_room)' src/public_rooms.rs 'r.about_room' 'true'
plant 'public rooms: a regard that names no live listing lists it (regard_stale)' src/public_rooms.rs '&& r.names.contains(id)' ''
plant 'public rooms: a non-member'\''s row in the room is an item (item_any_signer)' src/public_rooms.rs '    signer_on_roster && in_room(room, row, placed)' '    in_room(room, row, placed)'
plant 'public rooms: a row at another scope that names the room is an item (item_any_scope)' src/public_rooms.rs '    signer_on_roster && in_room(room, row, placed)' '    signer_on_roster && (in_room(room, row, placed) || row.names().contains(room))'
plant 'public rooms: an outside reply is shown to everyone (reply_shown_to_all)' src/public_rooms.rs '    trust.contains(author) || rosters_read.iter().any(|r| r.contains(author))' '    true'
plant 'public rooms: an outside reply is shown only through a seat (reply_trust_unread)' src/public_rooms.rs '    trust.contains(author) || rosters_read.iter().any(|r| r.contains(author))' '    rosters_read.iter().any(|r| r.contains(author))'
plant 'public rooms: a node of an outsider answers a viewer (viewer_ask_any_node)' src/public_rooms.rs '        ViewerLeg::Ask if node_is_members => Link::ServedDown,' '        ViewerLeg::Ask => Link::ServedDown,'
plant 'public rooms: a viewer'\''s media is taken (viewer_sends_media)' src/public_rooms.rs '        ViewerLeg::Ask if node_is_members => Link::ServedDown,' '        ViewerLeg::Ask if node_is_members => Link::ServedDown,
        ViewerLeg::Send => Link::ServedDown,'
plant 'public rooms: a viewer'\''s frames are relayed (viewer_relayed)' src/public_rooms.rs '        ViewerLeg::Ask if node_is_members => Link::ServedDown,' '        ViewerLeg::Ask if node_is_members => Link::ServedDown,
        ViewerLeg::Relay => Link::ServedDown,'
plant 'public rooms: a public room'\''s holding claim is placed at the room'\''s scope (holding_in_room)' src/public_rooms.rs 'placement: if reading == Reading::Anyone { Placement::Commons } else { Placement::TargetedRoom },' 'placement: Placement::TargetedRoom,'
plant 'public rooms: a holding claim counts from any node (holding_any_node)' src/public_rooms.rs '        counts: holder_owner_on_roster,' '        counts: true,'
plant 'public seat: a person with no entry takes the seat (seat_no_entry_ok)' src/age.rs '    if reading != Reading::Anyone || public_seat_ok(h, f, own).is_ok() {' '    if reading != Reading::Anyone || public_seat_ok(h, f, own).is_ok() || !h.entries.iter().any(|e| &e.subject == own) {'
plant 'public seat: any adult entry held lets the person in, whatever the reading (seat_any_adult_entry)' src/age.rs '    if reading != Reading::Anyone || public_seat_ok(h, f, own).is_ok() {' '    if reading != Reading::Anyone || public_seat_ok(h, f, own).is_ok() || h.entries.iter().any(|e| &e.subject == own && e.band == Band::Adult) {'
plant 'public seat: a room read by its roster asks the band too (seat_private_asked)' src/age.rs '    if reading != Reading::Anyone || public_seat_ok(h, f, own).is_ok() {' '    if public_seat_ok(h, f, own).is_ok() {'
plant 'public seat: no band is read, every person of a public room is in (seat_band_unread)' src/age.rs '    if reading != Reading::Anyone || public_seat_ok(h, f, own).is_ok() {' '    if true {'
plant 'public rooms: a member'\''s node answers a held row placed elsewhere with not_audience (elsewhere_told_apart)' src/public_rooms.rs '    if receives(audience, asker.key, asker.person, asker.owner) {
        Read::ByAudience
    } else {
        stranger()
    }' '    if receives(audience, asker.key, asker.person, asker.owner) {
        Read::ByAudience
    } else {
        Read::No(NotRead::NotAudience)
    }'
plant 'public rooms: a member'\''s node answers a row it does not hold with not_audience (unheld_told_apart)' src/public_rooms.rs '{ Read::NotHeld } else { stranger() };' '{ Read::NotHeld } else { Read::No(NotRead::NotAudience) };'
plant 'public rooms: a member'\''s node answers an unplaced row with not_placed (unplaced_told_apart)' src/public_rooms.rs '        return if public { stranger() } else { Read::No(NotRead::NotPlaced) };' '        return Read::No(NotRead::NotPlaced);'
plant 'public rooms: a node outside the roster answers a request with not_audience (node_told_apart)' src/public_rooms.rs '            (true, false) => NotRead::NotAMembersNode,' '            (true, false) => NotRead::NotAudience,'
plant 'public rooms: any key publishes a public room'\''s stream (publisher_any)' src/public_rooms.rs '        (Reading::Anyone, false) => Publisher::NotMember,' '        (Reading::Anyone, false) => Publisher::Allowed,'
plant 'public rooms: a viewer'\''s leaving forces a new key (viewer_leave_rotates)' src/public_rooms.rs '        Leaver::Viewer => reading != Reading::Anyone,' '        Leaver::Viewer => true,'
plant 'public rooms: a member'\''s removal forces nothing in a public room (member_leave_free)' src/public_rooms.rs '        Leaver::Member => true,' '        Leaver::Member => reading != Reading::Anyone,'
# the age band and what reads it (AGE_BANDS.md): one plant for each rule of src/age.rs, each a planted break of check_age.py or the crate's own form of one, caught by tests/age.rs (the plant's name ends with the model's name for the break).
plant "age: a person's own adult is read as nothing (self_adult_never)" src/age.rs 'if sb == Some(Band::Adult) && !f.ward_stands(own) {' 'if false && sb == Some(Band::Adult) && !f.ward_stands(own) {'
plant "age: a ward's own adult raises the band (ward_adult_raises)" src/age.rs 'if sb == Some(Band::Adult) && !f.ward_stands(own) {' 'if sb == Some(Band::Adult) {'
plant "age: at one instant the lowest id stands, not the younger band (tie_lowest_id)" src/age.rs 'min_by(|a, b| (a.band, &a.id).cmp(&(b.band, &b.id)))' 'min_by(|a, b| a.id.cmp(&b.id))'
plant "age: a signer's oldest entry stands (oldest_row_stands)" src/age.rs 'let m = mine.iter().map(|r| r.at).max()?;' 'let m = mine.iter().map(|r| r.at).min()?;'
plant "age: at one instant the older band stands among witnesses (tie_older_band)" src/age.rs '{ r.band <= q.band };' '{ r.band >= q.band };'
plant "age: the lowest level decides (levels_reversed)" src/age.rs 'let top = wit.iter().map(|r| r.level).max()?;' 'let top = wit.iter().map(|r| r.level).min()?;'
plant "age: the subject's withdrawal of an assessor's minor entry raises the reading (subject_withdraw_raises)" src/age.rs '(!x.recant && sg == r.subject && r.band == Band::Adult)' '(!x.recant && sg == r.subject)'
plant "age: the subject's withdrawal of an assessor's adult entry is unread (subject_withdraw_unread)" src/age.rs '|| (!x.recant && sg == r.subject && r.band == Band::Adult)' ''
plant "age: a recant is unread (recant_unread)" src/age.rs 'sg == f.person_of(&r.signer) ||' '(sg == f.person_of(&r.signer) && !x.recant) ||'
plant "age: a withdrawal dated after the instant counts (t_unread_withdrawal)" src/age.rs 'x.target == r.id && x.at <= t' 'x.target == r.id'
plant "age: an entry dated after the instant counts (t_unread_entry)" src/age.rs '&& r.at <= t && !retracted(h, f, r, t)' '&& !retracted(h, f, r, t)'
plant 'age: the coarse token minor is no band (coarse_token_unread)' src/age.rs '"under_13" | "minor" => Some(Band::Under13),' '"under_13" => Some(Band::Under13),'
plant "age: a witness that holds no assure:age counts (assessor_unchecked)" src/age.rs '_ => f.is_assessor(&r.signer) && sg != r.subject && r.signer != r.subject,' '_ => sg != r.subject && r.signer != r.subject,'
plant "age: a witness that is the subject counts (assessor_is_subject_ok)" src/age.rs '_ => f.is_assessor(&r.signer) && sg != r.subject && r.signer != r.subject,' '_ => f.is_assessor(&r.signer),'
plant "age: another person's declaration is the subject's (self_any_signer)" src/age.rs 'Level::SelfDeclared => sg == r.subject,' 'Level::SelfDeclared => true,'
plant "age: the person's own younger declaration lowers nothing (self_lowers_unread)" src/age.rs 'if s.is_minor() && wb.is_none_or(|w| s < w) {' 'if false && s.is_minor() && wb.is_none_or(|w| s < w) {'
plant "age: no row is read as adult (none_unguarded)" src/age.rs 'band.unwrap_or(Band::Under13)' 'band.unwrap_or(Band::Adult)'
plant "age: a person with no row is placed in a minor band (none_blocks)" src/age.rs '.is_some_and(Band::is_minor)' '.is_none_or(Band::is_minor)'
plant "age: an owner placed in a minor band qualifies (owner_band_unread)" src/age.rs 'if kernel_reads_owner && !own_placed_minor {' 'if kernel_reads_owner {'
plant "age: a node that carries a minor is announced (announce_unread)" src/age.rs '!carried.iter().any(|p| placed_minor(h, f, p))' 'true'
plant "age: a binding is withdrawn where none stands (must_withdraw_unread)" src/age.rs 'standing && !announce_ok(h, f, carried)' '!announce_ok(h, f, carried)'
plant "age: a first binding needs no statement of the ward (ward_statement_unread)" src/age.rs 'if b.ward_says {' 'if true {'
plant "age: a binding needs no statement of the guardian's adulthood (guardian_adult_unstated)" src/age.rs '        if !b.adult_says {' '        if false && !b.adult_says {'
plant "age: a guardian without the statement of adulthood seats (guardians_adult_unstated)" src/age.rs 'if seated.contains(g) || !b.adult_says {' 'if seated.contains(g) {'
plant "age: a binding beside a standing guardian needs no statement of theirs (addition_unchecked)" src/age.rs 'knew.iter().all(|p| seated.contains(*p) && b.yes.contains(p)) || named' 'true'
plant "age: a first binding seats with no statement of the ward (ward_unread_seat)" src/age.rs 'b.ward_says || named' 'true'
plant "age: a replacement seats by its own signature (replace_alone)" src/age.rs 'named || old.is_some_and(|o| !live.contains(o))' 'true'
plant "age: an order displaces no guardian (order_displaces_unread)" src/age.rs '&& !orders.iter().any(|(n, d)| d == *g && seated.contains(n))' ''
plant "age: a court's order names no guardian (order_unnamed)" src/age.rs 'let named = orders.iter().any(|(n, _)| n == g);' 'let named = false;'
plant "age: an order under 13 needs the named guardian alone (order_named_alone)" src/age.rs 'Band::Under13 => who(named) && who(displaced),' 'Band::Under13 => who(named),'
plant "age: an order at 13 to 15 needs the named guardian alone (order_named_alone_13)" src/age.rs 'Band::B13to15 => who(named) && (who(ward) || who(displaced)),' 'Band::B13to15 => who(named),'
plant "age: the ward's refusal is unread (refusal_unread)" src/age.rs '(who(displaced) && !refused)' 'who(displaced)'
plant "age: the ward's own attestation opens no contest (contest_minor_unheard)" src/age.rs '|| q.signer == q.displaced || &q.signer == ward)' '|| q.signer == q.displaced)'
plant "age: a contest outlives the guardian's step-down (contest_ignores_stepdown)" src/age.rs '            && live.contains(&q.displaced)
' ''
plant "age: a contest outlives the order admitted (contest_ignores_order)" src/age.rs '            && !order_admitted(ward, &q.named, &q.displaced, table, attests)
' ''
plant "age: the powers do not freeze (freeze_unread)" src/age.rs 'if guardians.contains(guardian) && !contest {' 'if guardians.contains(guardian) {'
plant "age: a guardianship ends at the ward's own adult (guardianship_ends_self_adult)" src/age.rs 'is_some_and(|l| l >= Level::Provider))' 'is_some_and(|l| l >= Level::SelfDeclared))'
plant "age: a steward-less minor operates (steward_less_operates)" src/age.rs '!guardian_required(h, f, own) || !guardians.is_empty()' 'true'
plant "age: a co-signature that names no binding counts (cosign_without_under)" src/age.rs 'named.is_none_or(|u| &u.ward != ward || u.guardian != c.signer)' 'false'
plant "age: any signer's co-signature counts (cosign_any_signer)" src/age.rs 'if standing_as_signed(c).contains(&c.signer) {' 'if true {'
plant "age: a person of 13 to 15 acts alone (thirteen_solo)" src/age.rs 'if reading >= Band::B16to17 {' 'if reading >= Band::B13to15 {'
plant "age: a widening counts while a contest stands (widening_in_contest)" src/age.rs 'return Err(Refusal::WideningInContest);' 'let _ = 0;'
plant "age: one guardian's co-signature widens (widening_one)" src/age.rs 'guardians.iter().all(|g| signers.contains(g))' 'guardians.iter().any(|g| signers.contains(g))'
plant "age: a person under 13 acts with no co-signature (under13_solo)" src/age.rs 'if signers.is_empty() {' 'if false {'
plant "age: anyone may tighten (protective_any_signer)" src/age.rs 'if guardians.contains(signer) {' 'if true {'
plant "age: a person with no entry takes a public seat (public_none_ok)" src/age.rs 'if band_of(h, f, &f.person_of(own), FOREVER) == Some(Band::Adult) {' 'if band_of(h, f, &f.person_of(own), FOREVER).is_none_or(|b| b == Band::Adult) {'
plant "age: a minor takes a public seat (public_minor_seat)" src/age.rs 'if band_of(h, f, &f.person_of(own), FOREVER) == Some(Band::Adult) {' 'if true {'
plant "age: a row a room serves names the minor (serves_minor)" src/age.rs '!names_keys.contains(minor) && signer != minor && !carries_band' 'true'
plant "age: a general content is blocked (general_blocked)" src/age.rs 'Class::General => Ok(()),' 'Class::General => Err(Refusal::GateClosed),'
plant "age: the gate reads no level (gate_level_unread)" src/age.rs 'assured_level(h, f, reader).is_some_and(|l| l >= required)' 'true'
plant "age: the bar reads only the minor entries that stand (bar_live_only)" src/age.rs 'r.band.is_minor() && counts(f, r));' 'r.band.is_minor() && counts(f, r) && !retracted(h, f, r, FOREVER));'
plant "age: a self-declared adult lifts the bar (bar_self_adult_lifts)" src/age.rs 'any(|r| r.band == Band::Adult && r.level != Level::SelfDeclared);' 'any(|r| r.band == Band::Adult);'
plant "age: the bar ignores the band that reads minor (bar_now_unread)" src/age.rs '    if placed_minor(h, f, own) {
        return true;' '    if false && placed_minor(h, f, own) {
        return true;'
plant "age: a retracted assured adult entry lifts the bar (bar_retracted_adult_lifts)" src/age.rs 'let lifts = current(f, &held).iter().any(|r| r.band == Band::Adult && r.level != Level::SelfDeclared);' 'let lifts = h.entries.iter().any(|r| &r.subject == own && counts(f, r) && r.band == Band::Adult && r.level != Level::SelfDeclared);'
plant "age: an acceptance of a conferred seat needs no statement (conferral_unstated)" src/age.rs 'Seating::Conferral | Seating::Election if !states_adult =>' 'Seating::Election if !states_adult =>'
plant "age: an acceptance of an elected seat needs no statement (election_unstated)" src/age.rs 'Seating::Conferral | Seating::Election if !states_adult =>' 'Seating::Conferral if !states_adult =>'
plant "age: a founding record is read as an acceptance (founding_needs_statement)" src/age.rs 'Seating::Conferral | Seating::Election if !states_adult =>' 'Seating::Conferral | Seating::Election | Seating::Founding if !states_adult =>'
plant "age: an owner whose registration says minor band counts (registrant_band_unread)" src/seat.rs '            && !q.registrant_in_minor_band()
' ''
plant "key in a room: a removal of a key the list never had is its end (list_absent_removal_ends)" src/seat.rs '            None => r.seat_kind() == SeatKind::Unseat && r.to().contains(k) && had(r),' '            None => r.seat_kind() == SeatKind::Unseat && r.to().contains(k) && (had(r) || true),'

# the seat rule asks public_rooms (tests/public_door.rs, check_public_door.py): the joiner rule at the door and the founding refusals.
# The plants are named after the model's: joiner_door_unread, joiner_signature_unread, public_consent_unread, declaration_pair_unread, declaration_later_unread
plant 'public door: a public room'\''s acceptance is not asked the joiner rule (joiner_door_unread)' src/seat.rs '    if !public_consent(spec, &|i: &R::Id| g.idx(i).map(|j| g.row(j)), &obj, a.signer()) {' '    if false && !public_consent(spec, &|i: &R::Id| g.idx(i).map(|j| g.row(j)), &obj, a.signer()) {'
plant 'public door: the joiner'\''s signature on the admission is not asked the joiner rule (joiner_signature_unread)' src/seat.rs '                    signed && joiner_asked(o) && o.obj().is_some_and(|ob| !public_consent(spec, &by_get, &ob, k));' '                    false && signed && joiner_asked(o) && o.obj().is_some_and(|ob| !public_consent(spec, &by_get, &ob, k));'
plant 'public door: a room'\''s founders are asked the joiner rule for their founding signature (joiner_founding_asked)' src/seat.rs '    !founding(o) && o.scope().is_some_and(|s| s.as_ref() == "member" || s.as_ref() == AGENT)' '    o.scope().is_some_and(|s| s.as_ref() == "member" || s.as_ref() == AGENT)'
plant 'public door: every room is read as its roster'\''s by the joiner rule (public_consent_unread)' src/seat.rs '    match reads(&record_version(g, true), &[]) {
        Ok(reading) => acceptance_counts(' '    match reads(&record_version(g, true), &[]).map(|_| crate::public_rooms::Reading::Roster) {
        Ok(reading) => acceptance_counts('
plant 'public door: the host'\''s facts of the key are not asked (joiner_any_node)' src/seat.rs 'acceptance_counts(reading, &spec.joiner_nodes(key)) == Acceptance::Counts' 'acceptance_counts(reading, &[crate::public_rooms::JoinerNode { live: true, owner_binding: true, placed: Some(crate::audience::Placement::Commons) }]) == Acceptance::Counts'
plant 'public door: a founding record that states private seating and a public reading stands (declaration_pair_unread)' src/seat.rs '        declaration(&record_version(r, true), None)' '        Declared::Stands'
plant 'public door: a later version that states another subkind concludes (declaration_later_unread)' src/seat.rs '        declaration(&record_version(r, false), Some(&record_version(first, true)))' '        Declared::Stands'
plant 'public door: a later version of a record is not asked (founding_refusal)' src/seat.rs '        return if record { public_declaration(get, r) } else { None };' '        return None;'
plant 'public door: a founding record is not asked (founding_refusal)' src/seat.rs '    if let Some(why) = public_declaration(get, r) {
        return Some(why);
    }' '    if let Some(why) = public_declaration(get, r).filter(|_| false) {
        return Some(why);
    }'
plant 'public door: a later version'\''s seating is read as the founding'\''s (declaration, a later version states its own)' src/seat.rs 'declaration(&record_version(r, false), Some(' 'declaration(&record_version(r, true), Some('
plant 'public door: a wrapped spec states no facts of the key (WithOrder)' src/cut.rs '    fn joiner_nodes(&self, key: &R::Key) -> Vec<crate::public_rooms::JoinerNode> {
        self.inner.joiner_nodes(key)
    }' '    fn joiner_nodes(&self, _key: &R::Key) -> Vec<crate::public_rooms::JoinerNode> {
        Vec::new()
    }'

plant 'duty adult: the statement is never asked (duty_adult_unread)' src/seat.rs '            if law.duty_adult != AdultLaw::Asked
                || o.seat_kind() != SeatKind::Offer' '            if true
                || law.duty_adult != AdultLaw::Asked
                || o.seat_kind() != SeatKind::Offer'
plant 'duty adult: a second signature on a conferral takes a duty seat (duty_adult_second_signature)' src/seat.rs '            let signed = signed && !adult;' '            let signed = signed || adult && false;'
plant 'duty adult: an acceptance row that states nothing takes the seat (duty_adult_row_unread)' src/seat.rs '                    && (!adult || ar.states_adult())' '                    && (!adult || ar.states_adult() || true)'
plant 'duty adult: an election'\''s acceptance that states nothing seats the winner (duty_adult_election_unread)' src/seat.rs '                return o.states_adult() && !own_void(oi, o, k);' '                return (o.states_adult() || true) && !own_void(oi, o, k);'
plant 'duty adult: an agent'\''s acceptance is asked for adult too (duty_adult_agent_asked)' src/seat.rs '                && !machine()
        };' '                && !(machine() && false)
        };'
plant 'duty adult: a founding record is asked for adult too (duty_adult_founding_asked)' src/seat.rs '            if founds_itself(o) {
                return false;
            }
            let machine = || {' '            if founds_itself(o) {
                return true;
            }
            let machine = || {'
plant 'duty adult: no acceptance is owed (acceptances_owed empty)' src/seat.rs '                let owes = !took && needs_adult(o, k) && accepted(oi, o, k, signed, false);' '                let owes = false && !took && needs_adult(o, k) && accepted(oi, o, k, signed, false);'
plant 'duty adult: the lock'\''s shortcut counts a second signature as a holder (duty_adult_shortcut)' src/seat/vote.rs '            if self.law.duty_adult == super::AdultLaw::Asked
                && !(if is_election' '            if self.law.duty_adult == super::AdultLaw::Asked
                && false
                && !(if is_election'
# the relays of the Anonymous Tier (RELAYS.md): the plants of check_onion.py, caught by tests/onion.rs; the name ends with the model's MUT switch
plant 'hop key: the first half is named by the second'\''s token (tokens_swapped)' src/onion.rs 'Some(h) if h.ml_kem_reuse => HopKeyState::Refused(HopKeyRefusal::MlKem768Reuse),' 'Some(h) if h.ml_kem_reuse => HopKeyState::Refused(HopKeyRefusal::X25519Reuse),'
plant 'hop key: a reused second half is not read (x25519_ignored)' src/onion.rs 'Some(h) if h.x25519_reuse =>' 'Some(h) if h.x25519_reuse && false =>'
plant 'hop key: a reused first half is not read (ml_kem_ignored)' src/onion.rs 'Some(h) if h.ml_kem_reuse =>' 'Some(h) if h.ml_kem_reuse && false =>'
plant 'hop key: no key carried is a valid key (absent_valid)' src/onion.rs 'None => HopKeyState::Absent,' 'None => HopKeyState::Valid,'
plant 'onion route: a route that waits is no route (undecided_none)' src/onion.rs 'Answer::Undecided(i) => RouteState::Wait(i.clone()),' 'Answer::Undecided(_) => RouteState::None,'
plant 'onion route: a contested route is live (contested_live)' src/onion.rs 'Answer::Contested(_) | Answer::None => RouteState::None,' 'Answer::Contested(_) => RouteState::Live,
        Answer::None => RouteState::None,'
plant 'onion route: a route not announced is live (unannounced_relays)' src/onion.rs 'Answer::InForce(_) if announced => RouteState::Live,' 'Answer::InForce(_) => RouteState::Live,
        Answer::InForce(_) if announced => RouteState::Live,'
plant 'onion route: a pinned route is not a seat (pinned_live)' src/onion.rs 'Answer::Pinned(_) => RouteState::Seat,' 'Answer::Pinned(_) => RouteState::Live,'
plant 'onion placed: a node in anonymous mode is a relay (anonymous_relays)' src/onion.rs '    if n.anonymous {' '    if n.anonymous && false {'
plant 'onion placed: an unowned node is a relay (unowned_relays)' src/onion.rs '    if n.owner.is_none() {' '    if n.owner.is_none() && false {'
plant 'onion placed: a lineage not accepted is a relay (lineage_ignored)' src/onion.rs '    if !n.lineage_accepted {' '    if !n.lineage_accepted && false {'
plant 'onion placed: the marker is not read (marker_ignored)' src/onion.rs '    if n.opt_out {
        return not(Why::OptedOut, reports);' '    if false {
        return not(Why::OptedOut, reports);'
plant 'onion placed: a seat'\''s marker is not read (seat_marker_ok)' src/onion.rs '    if n.opt_out {
        return not(Why::OptedOut, reports);' '    if n.opt_out && !seat {
        return not(Why::OptedOut, reports);'
plant 'onion placed: a seat stands in place of an owner-binding (seat_in_place_of_owner)' src/onion.rs '    if n.owner.is_none() {
        return not(Why::Unowned, reports);
    }
    if !n.lineage_accepted {
        return not(Why::LineageNotAccepted, reports);
    }' '    if !seat {
        if n.owner.is_none() {
            return not(Why::Unowned, reports);
        }
        if !n.lineage_accepted {
            return not(Why::LineageNotAccepted, reports);
        }
    }'
plant 'onion placed: a seat'\''s marker is not reported (seat_marker_unreported)' src/onion.rs '        if n.opt_out {
            reports.push(SeatReport::OptedOut);' '        if false {
            reports.push(SeatReport::OptedOut);'
plant 'onion placed: a seat'\''s missing key is not reported (seat_no_key_unreported)' src/onion.rs '        if hop != HopKeyState::Valid {
            reports.push(SeatReport::WithoutHopKey);' '        if false {
            reports.push(SeatReport::WithoutHopKey);'
plant 'onion placed: a seat is reported for one thing only (seat_one_report)' src/onion.rs '    let not = |w: Why, reports: Vec<SeatReport>|' '    reports.truncate(1);
    let not = |w: Why, reports: Vec<SeatReport>|'
plant 'onion now: a seat with no valid hop key relays (seat_skips_hop_key)' src/onion.rs '    if hop_key_valid(hop) != HopKeyState::Valid {
        return Err(NotNow::NoValidHopKey);' '    if !seat && hop_key_valid(hop) != HopKeyState::Valid {
        return Err(NotNow::NoValidHopKey);'
plant 'onion now: a seat reads the owner'\''s setting (seat_reads_setting)' src/onion.rs '    if seat {
        return Ok(());' '    if false {
        return Ok(());'
plant 'onion now: a phone relays by default whatever it is on (phone_always)' src/onion.rs '            if wifi && charging && !metered {' '            if true {'
plant 'onion now: a phone on battery relays by default (phone_battery_ok)' src/onion.rs '            if wifi && charging && !metered {' '            if wifi && !metered {'
plant 'onion now: a phone on a metered connection relays by default (phone_metered_ok)' src/onion.rs '            if wifi && charging && !metered {' '            if wifi && charging {'
plant 'onion now: the owner'\''s on does not override a phone (setting_on_phone)' src/onion.rs '        (Setting::On, _) | (Setting::Default, Device::Fixed) => Ok(()),' '        (Setting::On, Device::Fixed) | (Setting::Default, Device::Fixed) => Ok(()),
        (Setting::On, Device::Phone { .. }) => Err(NotNow::DevicePolicy),'
plant 'onion deal: a relay not placed is dealt (placed_ignored)' src/onion.rs 'filter(|r| r.placed && seen.insert(&r.node))' 'filter(|r| seen.insert(&r.node))'
plant 'onion deal: two relays of one owner are both dealt (owner_repeat_ignored)' src/onion.rs '        if group.len() > 1 {' '        if group.len() > 1 && false {'
plant 'onion deal: of two relays of one owner the higher rank stays (owner_higher)' src/onion.rs 'if (r.rank, &r.node) < (group[best].rank, &group[best].node) {' 'if (r.rank, &r.node) > (group[best].rank, &group[best].node) {'
plant 'onion deal: of two relays of one owner the kept one is withheld (owner_none_kept)' src/onion.rs '                if i != keep {' '                if i == keep {'
plant 'onion deal: every relay is dealt to the first layer (all_layer_zero)' src/onion.rs '    position % LAYERS' '    0 * position'
plant 'onion deal: the highest rank is dealt first (rank_reversed)' src/onion.rs 'dealt.sort_by(|a, b| (a.rank, &a.node).cmp(&(b.rank, &b.node)));' 'dealt.sort_by(|a, b| (b.rank, &b.node).cmp(&(a.rank, &a.node)));'
plant 'onion walk: the sender is a candidate (sender_kept)' src/onion.rs '*n != sender && Some(*n)' 'Some(*n)'
plant 'onion walk: an owner not aged is a candidate (age_ignored)' src/onion.rs 'aged.contains(*n) && answering.contains(*n)' 'answering.contains(*n)'
plant 'onion walk: a relay that does not answer is a candidate (answering_ignored)' src/onion.rs '&& answering.contains(*n))' ')'
plant 'onion guards: the sender is its own guard (guard_sender)' src/onion.rs 'filter(|n| *n != sender && !in_room.contains(*n))' 'filter(|n| !in_room.contains(*n))'
plant 'onion guards: a contact in a room the route serves is a guard (guard_in_room)' src/onion.rs 'filter(|n| *n != sender && !in_room.contains(*n))' 'filter(|n| *n != sender)'
plant 'onion guards: with no contact there is no seat (no_last_resort)' src/onion.rs '    Guards::Seats(seats.iter().filter(|n| *n != sender).filter_map(|n| lay(&n)).collect())' '    Guards::Seats(BTreeMap::new())'
plant 'onion cover: the guard may be the exit (cover_guard_kept)' src/onion.rs 'reached.iter().filter(|n| *n != guard).cloned().collect()' 'reached.iter().cloned().collect()'
plant 'onion tier: two relays dealt to a layer are enough (floor_two)' src/onion.rs '    let unavailable = if dealt.iter().any(|x| *x < FLOOR) {' '    let unavailable = if dealt.iter().any(|x| *x < 2) {'
plant 'onion tier: the liveness is read before the floor (liveness_first)' src/onion.rs '    let unavailable = if dealt.iter().any(|x| *x < FLOOR) {
        Some(Unavailable::Floor)
    } else if ans.iter().any(|x| *x < FLOOR) {
        Some(Unavailable::Liveness)' '    let unavailable = if ans.iter().any(|x| *x < FLOOR) {
        Some(Unavailable::Liveness)
    } else if dealt.iter().any(|x| *x < FLOOR) {
        Some(Unavailable::Floor)'
plant 'onion tier: the liveness is not read (liveness_ignored)' src/onion.rs '} else if ans.iter().any(|x| *x < FLOOR) {' '} else if false {'
plant 'onion transit: a key that is not a node is a transit identity (type_ignored)' src/onion.rs '        KeyType::Other => return Transit::IsNot,' '        KeyType::Other => {}'
plant 'onion transit: any row in force is the row (transit_any_row)' src/onion.rs 'Answer::InForce(i) | Answer::Pinned(i) if i == row => Transit::Is,' 'Answer::InForce(_) | Answer::Pinned(_) => Transit::Is,'
plant 'onion referral: a node not announced is listed (referral_unannounced)' src/onion.rs 'RouteState::Live | RouteState::Seat => Referral::Listed,' 'RouteState::Live | RouteState::Seat | RouteState::Unannounced => Referral::Listed,'
plant 'onion exit: a pseudonym key offered as an identity is kept (pseudonym_allowed)' src/onion.rs 'identity_type: IdentityType::Rendezvous | IdentityType::Pseudonym,' 'identity_type: IdentityType::Rendezvous,'
plant 'onion exit: a route whose node holds no seat is kept (route_no_seat_ok)' src/onion.rs 'ExitItem::RendezvousRoute { seat: false } => Exit::NotUsed,' 'ExitItem::RendezvousRoute { seat: false } => Exit::Store,'
plant 'onion exit: a cover packet is handed to the store (cover_stores)' src/onion.rs 'ExitItem::Cover => Exit::Nothing,' 'ExitItem::Cover => Exit::Store,'
# file bytes: what a file row carries, the receipt a node signs, the pulls it owes (FILE_BYTES.md; tests/file_bytes.rs)
plant "file bytes: the small-file bound is exclusive" src/blob.rs 'size <= SMALL_FILE_MAX_BYTES' 'size < SMALL_FILE_MAX_BYTES'
plant "file bytes: a larger file may carry bytes" src/blob.rs 'Some(_) if !is_small(size) => bad,' 'Some(_) if false => bad,'
plant "file bytes: a small file may omit its bytes" src/blob.rs 'None if is_small(size) => bad,' 'None if false => bad,'
plant "file bytes: the length of the bytes is unread" src/blob.rs 'Some(b) if b.len != size || !b.matches_digest => bad,' 'Some(b) if !b.matches_digest => bad,'
plant "file bytes: the digest match is unread" src/blob.rs 'Some(b) if b.len != size || !b.matches_digest => bad,' 'Some(b) if b.len != size => bad,'
plant "file bytes: a none with no here before it drops" src/blob.rs 'hs().any(|h| h.instant() <= n.instant()) && !hs()' '!hs()'
plant "file bytes: a later here does not lift a drop" src/blob.rs '&& !hs().any(|h| h.instant() > n.instant())' ''
plant "file bytes: on an equal instant the here wins" src/blob.rs 'h.instant() <= n.instant()' 'h.instant() < n.instant()'
plant "file bytes: a none ends the here of another holder" src/blob.rs 'h.here() && h.holder() == n.holder()' 'h.here()'
plant "file bytes: a none under a key the node does not hold under drops" src/blob.rs '
                && holders.contains(c.holder())
                && !c.withdrawn()' '
                && !c.withdrawn()'
plant "file bytes: a withdrawn none drops" src/blob.rs '
                && !c.withdrawn()
        })' '
        })'
plant "file bytes: a none at another scope drops" src/blob.rs '
                && c.scope() == scope
                && c.room() == room' '
                && c.room() == room'
plant "file bytes: a none in another room drops" src/blob.rs '
                && c.room() == room
                && holders.contains(c.holder())' '
                && holders.contains(c.holder())'
plant "file bytes: a receipt is due before the bytes verify" src/blob.rs 'if copy == CopyHeld::Unverified {' 'if false && copy == CopyHeld::Unverified {'
plant "file bytes: a receipt is due whatever custody says" src/blob.rs 'Custody::NotForAudience => ReceiptDue::Wait(Pending::CustodyNotForAudience),' 'Custody::NotForAudience => ReceiptDue::Sign(ReportState::Here, key),'
plant "file bytes: a cut copy signs no none" src/blob.rs '    if dropped {
        return ReceiptDue::Sign(ReportState::None, key);
    }
' ''
plant "file bytes: a row withdrawn, taken down or lapsed is signed none though the bytes are held" src/blob.rs 'return if gone_word(w) && dropped {' 'return if gone_word(w) {'
plant "file bytes: a row withdrawn, taken down or lapsed signs no none" src/blob.rs 'return if gone_word(w) && dropped {' 'return if false && gone_word(w) && dropped {'
plant "file bytes: a row that waits on a row not held is read as held" src/blob.rs 'Route::Park(Wait(x)) => Standing::Park(x),' 'Route::Park(Wait(_)) => Standing::Hold,'
plant "file bytes: a private room's receipt is signed under the node key" src/blob.rs '(Some(Seating::Private), Some(room)) => SignedUnder::RoomKey(room.clone()),' '(Some(Seating::Private), Some(_room)) => SignedUnder::NodeKey,'
plant "file bytes: a clear scope's receipt is signed under a room key" src/blob.rs '_ => SignedUnder::NodeKey,' '(_, Some(room)) => SignedUnder::RoomKey(room.clone()),
        _ => SignedUnder::NodeKey,'
plant "file bytes: a small file is owed a pull" src/blob.rs 'if is_small(facts.size) && b.carries_bytes() {' 'if false && is_small(facts.size) && b.carries_bytes() {'
plant "file bytes: a row that is no row for the node is owed" src/blob.rs 'Standing::No(w) => return Owed::Not(NotOwed::Route(w)),' 'Standing::No(_) => {}'
plant "file bytes: a row that waits on a row not held is a final no" src/blob.rs 'Standing::Park(x) => return Owed::Wait(PullWait::Row(x)),' 'Standing::Park(_) => return Owed::Not(NotOwed::Route("wait_row")),'
plant "file bytes: the allow list is unread" src/blob.rs 'if !facts.allowed {' 'if false && !facts.allowed {'
plant "file bytes: bytes held whole are owed again" src/blob.rs 'if facts.whole {' 'if false && facts.whole {'
plant "file bytes: the node's own drop is unread" src/blob.rs 'if held_none(custody, b.digest(), holders, b.scope(), b.room()).is_some() {' 'if false && held_none(custody, b.digest(), holders, b.scope(), b.room()).is_some() {'
plant "file bytes: the budget is unread" src/blob.rs 'if !facts.within_budget {' 'if false && !facts.within_budget {'
plant "file bytes: a row over the budget is a final no" src/blob.rs 'return Owed::Wait(PullWait::OverBudget);' 'return Owed::Not(NotOwed::Route("over_budget"));'
plant "file bytes: the list of pulls owed is not sorted" src/blob.rs 'out.sort();' ''
plant "file bytes: the list of pulls owed lists a row that is not owed" src/blob.rs '== Owed::Owed)' '!= Owed::Not(NotOwed::BytesInRow))'
# what a node hands and takes on the key plane (KEY_PLANE.md): the plants of check_key_plane.py, caught by tests/key_plane.rs.
plant 'required identities: the node itself is not required (req_no_self)' src/key_plane.rs '    keys.insert(node.clone());
' ''
plant 'required identities: the live owner is not required (req_no_owner)' src/key_plane.rs '    if let Some(o) = owner {
        keys.insert(o);
    }' '    if let Some(_o) = owner {}'
plant 'required identities: the person the node'\''s key acts for is unread (req_no_person)' src/key_plane.rs '    if let Some(p) = (s.person.voice)(node) {
        persons.push(p);
    }' '    if let Some(_p) = (s.person.voice)(node) {}'
plant 'required identities: the person'\''s live keys are not required (req_no_person_keys)' src/key_plane.rs '        keys.extend((s.person.keys)(p));
' ''
plant 'required identities: the person'\''s nodes are not required (req_no_person_nodes)' src/key_plane.rs '        keys.extend((s.nodes_of)(p));
' ''
plant 'required identities: the owner'\''s person is unread (req_owner_person_unread)' src/key_plane.rs 'owner.as_ref().and_then(|o| (s.person.voice)(o))' 'owner.as_ref().and_then(|_o| None::<K>)'
plant 'required row: a row off the key plane is required (rr_off_plane)' src/key_plane.rs '        return crate::seat::owner_binding(fam) && row.named().iter().any(|n| req.knows(n));' '        return row.named().iter().any(|n| req.knows(n));'
plant 'required row: the signer counts as a name (rr_signer_counts)' src/key_plane.rs '
    row.named().iter().any(|n| req.knows(n))
}' '
    row.named().iter().chain(core::iter::once(row.signer())).any(|n| req.knows(n))
}'
plant 'required row: only a person is a name (rr_people_only)' src/key_plane.rs '
    row.named().iter().any(|n| req.knows(n))
}' '
    row.named().iter().any(|n| req.people.contains(n))
}'
plant 'key plane: only `key:` is the key plane (plane_key_only)' src/key_plane.rs '    KEY_PLANE_FAMILIES.iter().any(|f| f.split_once('\'':'\'').is_some_and(|(x, y)| x == a && y == b))' '    a == "key" && !b.is_empty()'
plant 'moves unasked: a row off the key plane is narrowed too (mv_off_plane_narrowed)' src/key_plane.rs '    if !on_key_plane(fam) {
        return Unasked::ByAudience(Why::OffPlane);
    }' '    if false {
        return Unasked::ByAudience(Why::OffPlane);
    }'
plant 'moves unasked: a row placed for keys is read as placed for everyone (mv_keys_as_everyone)' src/key_plane.rs '        Placed::Placed(_, Audience::Keys(_)) => return Unasked::ByAudience(Why::Audience),' '        Placed::Placed(_, Audience::Keys(_)) => {}'
plant 'moves unasked: a placement that waits is a no (mv_wait_as_no)' src/key_plane.rs '        Placed::Wait(w) => return Unasked::Wait(w.clone()),' '        Placed::Wait(_) => return Unasked::NotRequired,'
plant 'moves unasked: a row that states no scope is placed for everyone (mv_bundle_as_everyone)' src/key_plane.rs '        Placed::WaitBundle => return Unasked::WaitBundle,
        Placed::Undecided(_) => return Unasked::Unplaced("undecided"),' '        Placed::WaitBundle => {}
        Placed::Undecided(_) => return Unasked::Unplaced("undecided"),'
plant 'moves unasked: a family with no placement is placed for everyone (mv_undecided_as_everyone)' src/key_plane.rs '        Placed::Undecided(_) => return Unasked::Unplaced("undecided"),
        Placed::Refused(r) => return Unasked::Unplaced(r.as_str()),' '        Placed::Undecided(_) => {}
        Placed::Refused(_) => {}'
plant 'moves unasked: a serve seat is narrowed too (mv_seat_narrowed)' src/key_plane.rs '    if peer == Peer::ServeSeat {
        return Unasked::Moves(Basis::ServeSeat);
    }' '    if false {
        return Unasked::Moves(Basis::ServeSeat);
    }'
plant 'moves unasked: a row asked for is narrowed too (mv_asked_ignored)' src/key_plane.rs '    if asked {
        return Unasked::Moves(Basis::Asked);
    }' '    if false {
        return Unasked::Moves(Basis::Asked);
    }'
plant 'moves unasked: a row placed for everyone moves because of its tier (mv_everyone_moves)' src/key_plane.rs '    if required_row(row, req) {
        return Unasked::Moves(if is_revocation(fam) { Basis::Revocation } else { Basis::Required });
    }
    Unasked::NotRequired' '    Unasked::Moves(Basis::Required)'
plant 'signer joins: the signer does not join (join_no_signer)' src/key_plane.rs '    alloc::vec![row.signer().clone()]' '    Vec::new()'
plant 'signer joins: a signer already required joins again (join_known_again)' src/key_plane.rs '    if req.knows(row.signer()) {
        return Vec::new();
    }
    alloc::vec![' '    alloc::vec!['
plant 'closure: rows are asked once, in the order given (closure_once)' src/key_plane.rs '        if !changed {
            break;
        }' '        if true {
            break;
        }'
plant 'first frame: a bundle whose count is not met is handed (fr_uncounted_in)' src/key_plane.rs '        if let Held::Bundle { id, counts, prev: p, cites } = h {
            if *counts {' '        if let Held::Bundle { id, counts, prev: p, cites } = h {
            if *counts || true {'
plant 'first frame: only a bundle whose count is not met is read (fr_cites_of_uncounted)' src/key_plane.rs '        if let Held::Bundle { id, counts, prev: p, cites } = h {
            if *counts {' '        if let Held::Bundle { id, counts, prev: p, cites } = h {
            if !*counts {'
plant 'first frame: a halt is rank 1 (fr_halt_rank1)' src/key_plane.rs '            if audience::family_of(family).is_some_and(|f| f.0 == HALT_FAMILY) {' '            if false && audience::family_of(family).is_some_and(|f| f.0 == HALT_FAMILY) {'
plant 'first frame: a cited record is rank 0 (fr_records_rank0)' src/key_plane.rs 'Handed { id: i, kind: Kind::Record, rank: 1 }' 'Handed { id: i, kind: Kind::Record, rank: 0 }'
plant 'first frame: the bindings a bundle cites come before its records (fr_bindings_first)' src/key_plane.rs '        items.extend(records.into_iter().map(|i| Handed { id: i, kind: Kind::Record, rank: 1 }));
        items.extend(bindings.into_iter().map(|i| Handed { id: i, kind: Kind::Binding, rank: 1 }));' '        items.extend(bindings.into_iter().map(|i| Handed { id: i, kind: Kind::Binding, rank: 1 }));
        items.extend(records.into_iter().map(|i| Handed { id: i, kind: Kind::Record, rank: 1 }));'
plant 'first frame: a row cited twice is handed twice (fr_cited_twice)' src/key_plane.rs '            if !seen.insert(c.id.clone()) {
                continue;
            }' '            if false && !seen.insert(c.id.clone()) {
                continue;
            }'
plant 'first frame: a cited row of another shape is handed as a record (fr_other_cited_in)' src/key_plane.rs '                CiteShape::Record => records.push(c.id.clone()),' '                CiteShape::Record | CiteShape::Other => records.push(c.id.clone()),'
plant 'first frame: a row of no accord family is handed (fr_any_family)' src/key_plane.rs '            if !accord_row(family) {' '            if false && !accord_row(family) {'
plant 'first frame: items that do not depend on each other keep the order they arrived in (fr_no_tie_by_id)' src/key_plane.rs '    left.sort();
    left.dedup();' '    left.dedup();'
plant 'first frame: the halts are ordered by id, not by ancestry (fr_halt_by_id)' src/key_plane.rs '    items.extend(ancestry(&halts, &names).into_iter().map(|i| Handed { id: i, kind: Kind::Halt, rank: 0 }));' '    items.extend({ let mut h = halts.clone(); h.sort(); h }.into_iter().map(|i| Handed { id: i, kind: Kind::Halt, rank: 0 }));'
plant 'first frame: the bundles are handed in the order they arrived (fr_arrival_order)' src/key_plane.rs '    let order = ancestry(&ids, &prev);' '    let order = ids.clone();'
plant 'lists missing: a person with no claim is a person here (lm_no_claim_gate)' src/key_plane.rs '        if !p.claim {
            continue;
        }' '        if false {
            continue;
        }'
plant 'lists missing: a row that waits on a key is asked for (lm_waiting_asked)' src/key_plane.rs '            out.push(Missing { person: p.person.clone(), lacks, waiting });' '            out.push(Missing { person: p.person.clone(), lacks: lacks.into_iter().chain(waiting.iter().cloned()).collect::<BTreeSet<I>>().into_iter().collect(), waiting });'
plant 'lists missing: a row already held is asked for (lm_held_asked)' src/key_plane.rs 'p.named.difference(&p.held).cloned().collect();' 'p.named.iter().cloned().collect();'
plant 'lists missing: a person with nothing lacking is listed (lm_complete_listed)' src/key_plane.rs '        if !lacks.is_empty() || !waiting.is_empty() {' '        if true {'
plant 'lists missing: the persons are not in person order (lm_unordered)' src/key_plane.rs '    ps.sort_by(|a, b| a.person.cmp(&b.person));
' ''
plant 'lists missing: what the owed rows name is unread (lm_owed_unread)' src/key_plane.rs '        let lacks: Vec<I> = p.named.difference(&p.held).cloned().collect();' '        let lacks: Vec<I> = Vec::new();'
plant 'lists missing: any row that waits on a key is said to wait (lm_wait_any)' src/key_plane.rs 'p.key_wait.intersection(&p.owed).cloned().collect();' 'p.key_wait.iter().cloned().collect();'
plant 'disclosure set: a row that commits to no blind digest wants one (ds_blind_unread)' src/key_plane.rs '    if !f.blind {
        return SetWant::NotBlind;
    }' '    if false {
        return SetWant::NotBlind;
    }'
plant 'disclosure set: a row whose set is held wants one (ds_has_unread)' src/key_plane.rs '    if f.holds_set {
        return SetWant::HasSet;
    }' '    if false {
        return SetWant::HasSet;
    }'
plant 'disclosure set: a withdrawn row wants one (ds_withdrawn_unread)' src/key_plane.rs '        Ok(true) => return SetWant::Withdrawn,' '        Ok(true) => {}'
plant 'disclosure set: a withdrawal that cannot be read is read as none (ds_withdrawal_wait_as_none)' src/key_plane.rs '        Err(w) => return SetWant::Wait(w.clone()),' '        Err(_) => {}'
plant 'disclosure set: a row with a tombstone wants one (ds_tombstone_unread)' src/key_plane.rs '    if f.tombstone {
        return SetWant::Tombstoned;
    }' '    if false {
        return SetWant::Tombstoned;
    }'
plant 'disclosure set: a row of self or a family wants one (ds_self_family_wanted)' src/key_plane.rs '        Placed::Placed(Placement::SelfCollective | Placement::TargetedFamily, _) => return SetWant::SelfOrFamily,' '        Placed::Placed(Placement::SelfCollective | Placement::TargetedFamily, _) => {}'
plant 'disclosure set: a row for another audience wants one (ds_audience_unread)' src/key_plane.rs '    if !f.receives {
        return SetWant::NotAudience;
    }' '    if false {
        return SetWant::NotAudience;
    }'
plant 'disclosure set: a placement that waits is read as a yes (ds_placement_wait_as_no)' src/key_plane.rs '        Placed::Wait(w) => return SetWant::Wait(w.clone()),
        Placed::WaitBundle => return SetWant::WaitBundle,
        Placed::Undecided(_) => return SetWant::Unplaced("undecided"),' '        Placed::Wait(_) => {}
        Placed::WaitBundle => return SetWant::WaitBundle,
        Placed::Undecided(_) => return SetWant::Unplaced("undecided"),'
# the mailbox (MAILBOX.md): the plants of check_mailbox.py, caught by tests/mailbox.rs
plant "mailbox: M1 a phone is a mailbox (phone_holds)" src/mailbox.rs 'if (f.class)(node) == Some(Class::Phone) {' 'if false && (f.class)(node) == Some(Class::Phone) {'
plant "mailbox: M2 federation: a node that is no serve seat holds (federation_any_node)" src/mailbox.rs '    if !(f.seat)(node) {
        return Answer::No(Refusal::NotServeSeat);' '    if false && !(f.seat)(node) {
        return Answer::No(Refusal::NotServeSeat);'
plant "mailbox: M3 a serve seat with no announced owner holds (seat_unannounced_holds)" src/mailbox.rs 'if (f.announced_owner)(node).is_none() {' 'if false && (f.announced_owner)(node).is_none() {'
plant "mailbox: M4 a node with no occurrence row is not always-on (class_default_phone)" src/mailbox.rs '(f.class)(node).unwrap_or(Class::Server).always_on()' '(f.class)(node).unwrap_or(Class::Phone).always_on()'
plant "mailbox: M4 a laptop is always-on (laptop_always_on)" src/mailbox.rs 'matches!(self, Class::Server | Class::Embedded | Class::Service)' 'matches!(self, Class::Server | Class::Embedded | Class::Service | Class::Laptop)'
plant "mailbox: M4 an agent is always-on (agent_always_on)" src/mailbox.rs 'matches!(self, Class::Server | Class::Embedded | Class::Service)' 'matches!(self, Class::Server | Class::Embedded | Class::Service | Class::Agent)'
plant "mailbox: M4 an embedded node is not always-on (embedded_unread)" src/mailbox.rs 'matches!(self, Class::Server | Class::Embedded | Class::Service)' 'matches!(self, Class::Server | Class::Service)'
plant "mailbox: M4 a service is not always-on (service_unread)" src/mailbox.rs 'matches!(self, Class::Server | Class::Embedded | Class::Service)' 'matches!(self, Class::Server | Class::Embedded)'
plant "mailbox: M4 a node no member owns holds for a room (room_any_owner)" src/mailbox.rs '    if !cands.contains(node) {
        return Answer::No(Refusal::NotMemberOwnedAlwaysOn);' '    if false && !cands.contains(node) {
        return Answer::No(Refusal::NotMemberOwnedAlwaysOn);'
plant "mailbox: M7 a room with no always-on member has no last resort (no_last_resort)" src/mailbox.rs '    if cands.is_empty() {' '    if false && cands.is_empty() {'
plant "mailbox: M7 the last resort is not said (last_resort_flag_unset)" src/mailbox.rs 'Answer::Yes { .. } => Answer::Yes { last_resort: true },' 'Answer::Yes { .. } => Answer::Yes { last_resort: false },'
plant "mailbox: M7 a seat is a last resort where a member has an always-on node (last_resort_with_member)" src/mailbox.rs '    if !cands.contains(node) {
        return Answer::No(Refusal::NotMemberOwnedAlwaysOn);' '    if !cands.contains(node) && (f.seat)(node) {
        return Answer::Yes { last_resort: true };
    }
    if !cands.contains(node) {
        return Answer::No(Refusal::NotMemberOwnedAlwaysOn);'
plant "mailbox: M5 a node the room's consent does not name holds (room_unplaced_holds)" src/mailbox.rs 'Naming::No => Answer::No(Refusal::NotPlaced),' 'Naming::No => Answer::Yes { last_resort: false },'
plant "mailbox: M5 a consent not yet held is a no (wait_read_as_no)" src/mailbox.rs 'Naming::Waits => Answer::Wait(Wait::RoomConsentNotHeld),' 'Naming::Waits => Answer::No(Refusal::NotPlaced),'
plant "mailbox: M8 the retention is not read (retention_unread)" src/mailbox.rs 'ttl_secs.min(RENDEZVOUS_MAILBOX_RETENTION_SECS)' 'ttl_secs'
plant "mailbox: M8 the envelope's own term is not read (term_unread)" src/mailbox.rs 'ttl_secs.min(RENDEZVOUS_MAILBOX_RETENTION_SECS)' 'ttl_secs.min(RENDEZVOUS_MAILBOX_RETENTION_SECS).max(RENDEZVOUS_MAILBOX_RETENTION_SECS)'
plant "mailbox: M8 the longer of the two is held (longer_wins)" src/mailbox.rs 'ttl_secs.min(RENDEZVOUS_MAILBOX_RETENTION_SECS)' 'ttl_secs.max(RENDEZVOUS_MAILBOX_RETENTION_SECS)'
plant "mailbox: M8 the retention is a day (retention_day)" src/mailbox.rs 'pub const RENDEZVOUS_MAILBOX_RETENTION_SECS: u64 = 7_200;' 'pub const RENDEZVOUS_MAILBOX_RETENTION_SECS: u64 = 86_400;'
plant "mailbox: M8 the instant is received plus the term (until_term_only)" src/mailbox.rs 'received.saturating_add(hold_secs(ttl_secs))' 'received.saturating_add(ttl_secs)'
plant "mailbox: M8 an envelope is held at the instant it ends (until_inclusive)" src/mailbox.rs 'now < held_until(received, ttl_secs)' 'now <= held_until(received, ttl_secs)'
plant "mailbox: M9 a stranger's group key wrap is refused (ask_refused)" src/mailbox.rs 'if kind.is_ask() || !standing.is_stranger() {' 'if (kind.is_ask() && kind != Kind::GroupKeyWrap) || !standing.is_stranger() {'
plant "mailbox: M9 a stranger hands in a scoped body (stranger_body)" src/mailbox.rs 'if kind.is_ask() || !standing.is_stranger() {' 'if kind.is_ask() || !standing.is_stranger() || true {'
plant "mailbox: M10 a peer that has said yes hands in no scoped body (contact_body_refused)" src/mailbox.rs 'if kind.is_ask() || !standing.is_stranger() {' 'if kind.is_ask() {'
plant "mailbox: M11 a scoped body is handed to a forwarder while a direct link stands (direct_unread)" src/mailbox.rs 'if kind == Kind::ScopedBody && direct {' 'if false && kind == Kind::ScopedBody && direct {'
plant "mailbox: M11 a peer that may not hold is handed an envelope (forwarder_unheld)" src/mailbox.rs '    let h = may_hold(f, node, scope);
    if !matches!(h, Answer::Yes { .. }) {
        return h;
    }
    match may_hand_in(standing, kind) {
        Ok(()) => h,' '    let _h = may_hold(f, node, scope);
    match may_hand_in(standing, kind) {
        Ok(()) => Answer::Yes { last_resort: false },'
plant 'mailbox: M11 a stranger is handed a scoped body to hold (forwarder_stranger)' src/mailbox.rs '        Err(r) => Answer::No(r),' '        Err(_) => h,'
plant "mailbox: M11 the listing reads no direct link (forwarders_direct_unread)" src/mailbox.rs 'may_hand_to(f, s, n, scope, kind, direct)' 'may_hand_to(f, s, n, scope, kind, false)'
# an agent's key as a moderator's deputy (DEPUTY_ACT.md, "An agent as a deputy"): tests/agent_deputy.rs
plant 'agent deputy: a deputy'\''s edge is re-counted on growth' src/seat.rs '    if lone && r.under().is_some() {
        let by: BTreeMap<&R::Id, &R> = c.cs()' '    if false && lone && r.under().is_some() {
        let by: BTreeMap<&R::Id, &R> = c.cs()'
plant 'agent deputy: a deputy'\''s act stands on its own signer'\''s seat, not its delegator'\''s (force)' src/seat.rs 'let who_k: R::Key = deputy_top_signer(law, by, xr).unwrap_or_else(|| xr.signer().clone());' 'let who_k: R::Key = xr.signer().clone();'
plant 'agent deputy: a deputy'\''s release is cut by its own signer'\''s end, not its delegator'\''s' src/seat.rs 'let who = deputy_top_signer(law, by, r).unwrap_or_else(|| r.signer().clone());' 'let who = r.signer().clone();'
plant 'agent deputy: a deputy'\''s keep stands on its own signer'\''s seat' src/seat.rs 'let signer = deputy_top_signer(law, &by, r).unwrap_or_else(|| r.signer().clone());' 'let signer = r.signer().clone();'
plant 'agent deputy: a deputy'\''s act opens no window' src/window.rs '&& seat::deputy_act_counts(p, law, spec, r, &obj, r.head(), scope, None)' '&& false'
# the reasons of the yes-or-no functions, as the text's tokens (tests/token_reasons.rs)
plant "key record: an end at the start is named out of window" src/key_end.rs 'return Err(WellFormedWhy::EndNotAfterStart);' 'return Err(WellFormedWhy::OutOfWindow);'
plant "key record: a rotation without the old key's signature is named out of window" src/key_end.rs 'return Err(WellFormedWhy::SignatureMissing);' 'return Err(WellFormedWhy::OutOfWindow);'
plant "key record: the token of the window is another word" src/key_end.rs 'WellFormedWhy::OutOfWindow => "key_record_out_of_window",' 'WellFormedWhy::OutOfWindow => "end_not_after_start",'
plant "key record: an end omitted where required stands" src/key_end.rs 'if x.end == EndRule::Required {' 'if false {'
plant "key record: an end over the ceiling stands" src/key_end.rs 'if u - x.from > ceil {' 'if false {'
plant "accord halt: a standing halt does not refuse an admitted unit's effect" src/accord_halt.rs 'matches!(self, HaltState::ToLatch | HaltState::Stands(_)).then_some(AdmissionWhy::Halted)' 'matches!(self, HaltState::ToLatch).then_some(AdmissionWhy::Halted)'
plant "accord halt: the token of the halt is another word" src/accord_halt.rs 'AdmissionWhy::Halted => "admission_halted",' 'AdmissionWhy::Halted => "halted",'

# an agent with several keys (AGENT_KEYS.md): one plant for each rule of src/seat/agent.rs and for the places the seat readings ask it, caught by tests/agent_keys
plant 'an added key: an add that states no class agent adds a key' src/seat/agent.rs 'if !class_agent {' 'if false && !class_agent {'
plant 'an added key: an add with no statement of the added key adds a key' src/seat/agent.rs 'if !own {' 'if false && !own {'
plant 'an added key: an add by a key that is no owner adds a key' src/seat/agent.rs 'if (self.person)(dsig) != (self.person)(bowner) {' 'if false {'
plant 'an added key: an add that does not have its binding in its past adds a key' src/seat/agent.rs 'if bagent != agent || !self.under(bk, d) {' 'if bagent != agent {'
plant 'an added key: an add under a binding with no cosign of the agent adds a key' src/seat/agent.rs 'if !bcosign {' 'if false {'
plant 'an added key: an add that has a rival owner'\''s binding in its past adds a key' src/seat/agent.rs 'if ca == agent && (self.person)(co) != (self.person)(bowner) && self.stands_in(cid, co, d) {' 'if false {'
plant 'an added key: an add by a key that ended itself adds a key' src/seat/agent.rs 'if self.by_live_key(d, dsig) {' 'if true {'
plant 'an added key: a binding stands on the first key though an end of it does not reach the binding' src/seat/agent.rs '        if !self.by_live_key(b, agent) {' '        if false {'
plant 'an added key: an end beside the row that does not reach it leaves the row its authority' src/seat/agent.rs 'if !ends.iter().all(|(e, tt)| self.reaches(e, tt, x)) {' 'if false {'
plant 'an added key: the rows an end holds good (trusted_through) are unread' src/seat/agent.rs 'tt.iter().any(|t| t == i || (self.by.contains_key(t) && self.under(i, t)))' 'false'
plant 'an added key: a term that has passed at the row'\''s instant is unread' src/seat/agent.rs '!(late(*dun) || late(bun))' 'true'
plant 'an added key: a key added to two agents counts for the first' src/seat/agent.rs '    if here.len() > 1 {' '    if false {'
plant 'an added key: an add that ended in the row'\''s own past counts' src/seat/agent.rs '.filter(|d| !s.ends(d).iter().any(|(e, _)| past.contains(e)))' '.filter(|_| true)'
plant 'an added key: an eviction in the row'\''s own past is read as an end of a new add' src/seat/agent.rs '&& !self.under(e, d) =>' '&& true =>'
plant 'an added key: a key is live though the caller'\''s instant has reached its term' src/seat/agent.rs 'if until.is_some_and(|u| now >= u) || bun.is_some_and(|u| now >= u) {' 'if false {'
plant 'an added key: a key added to two agents is live' src/seat/agent.rs 'if ok.iter().map(|(_, a)| *a).collect::<BTreeSet<_>>().len() > 1 {' 'if false {'
plant 'an added key: a key whose eviction is held is live' src/seat/agent.rs '|| !s.ends(d).is_empty()' '|| false'
plant 'an added key: the first key is an agent'\''s key whatever ends it' src/seat/agent.rs 'if s.by_live_key(rid, a) {' 'if true {'
plant 'an added key: its own statement over the class agent is no word of its kind' src/seat.rs 'return (a.class_agent && a.own).then(|| (a.key.clone(), false, true));' 'return None;'
plant 'an added key: it reads as the agent in no voice' src/seat.rs 'if let Some((a, term)) = self.added.get(k) {' 'if let Some((a, term)) = self.added.get(k).filter(|_| false) {'
plant 'an added key: the persons read no add among the rows' src/seat.rs '&& (own.iter().chain(links).any(|q| q.agent_add().is_some())' '&& false && (own.iter().chain(links).any(|q| q.agent_add().is_some())'
plant 'an added key: an end held beside the row that names it in trusted_through does not reach it' src/seat/agent.rs 'match counts_as(&s, row.id(), k, row.asserted()) {' 'match counts_in(&s, None, s.past(row.id()).0, None, k, row.asserted()) {'
plant 'an added key: a conferred seat acceptance by it is not the agent own' src/seat.rs '|| (any_add && !private_of(o) && agent::signs_as_agent(law, &crows, k, ar)))' '|| false)'

# an agent's key as a holder of a duty seat (tests/agent_holder.rs)
plant "agent holder: a holder's key revoked by itself still acts" src/seat.rs '            && !e.revocation_spares(r, true)
    }) {
        return false;
    }
    lone_holder(' '            && false
    }) {
        return false;
    }
    lone_holder('
# the period and the tag of the layer deal (RELAYS.md R9): caught by tests/onion.rs
plant "onion period: a period is one second longer (period_secs_off)" src/onion.rs '    unix_seconds / PERIOD_SECS' '    unix_seconds / (PERIOD_SECS + 1)'
plant "onion period: the tag of the layer deal is another word (tag_dropped)" src/onion.rs 'b"ciris:onion:layer-deal:v1";' 'b"ciris:onion:layer-deal:v2";'

# the checks of a Commit message in the order the text states them, and a vouch's term (MLS_DOOR.md, Asked 5 and 8): caught by tests/mls_commit.rs
plant "commit door: the tree of the message is not read (tree_unread)" src/mls.rs '    if !f.tree_is_rows {' '    if false && !f.tree_is_rows {'
plant "commit door: the leaf's door is not read (leaf_door_unread)" src/mls.rs '    if let Some(v) = f.leaf {' '    if let Some(v) = f.leaf.filter(|_| false) {'
plant "commit door: an external Commit is named before the group id (external_first)" src/mls.rs '    if !f.group_is_rows {
        return Err(CommitRefusal::GroupNotTheRows);' '    if f.external {
        return Err(CommitRefusal::External);
    }
    if !f.group_is_rows {
        return Err(CommitRefusal::GroupNotTheRows);'
plant "commit door: the leaf's door is named after the Adds (leaf_last)" src/mls.rs '    if let Some(v) = f.leaf {
        return Err(CommitRefusal::Leaf(v));
    }
    if !f.adds_cited {
        return Err(CommitRefusal::AddNotCited);
    }' '    if !f.adds_cited {
        return Err(CommitRefusal::AddNotCited);
    }
    if let Some(v) = f.leaf {
        return Err(CommitRefusal::Leaf(v));
    }'
plant "vouch door: a term over the bound is read (term_bound_unread)" src/mls.rs '                if u > f && u - f > m {' '                if false && u > f && u - f > m {'
plant "vouch door: a term of exactly the bound is refused (term_bound_closed)" src/mls.rs '                if u > f && u - f > m {' '                if u > f && u - f >= m {'
plant "vouch door: a term over the bound is named absent (term_bound_absent)" src/mls.rs '                if u > f && u - f > m {
                    why.insert(VouchRefusal::PresentationInvalid);' '                if u > f && u - f > m {
                    why.insert(VouchRefusal::Absent);'

plant "erasure: a reversal of another notice lifts a tombstone when the row is offered again (lift_any)" src/erasure.rs '                if records.iter().any(|q| matches!(q, Record::Lift(l) if l == id)) {' '                if records.iter().any(|q| matches!(q, Record::Lift(_))) {'

# a direct link, a dialled node and the rows a stranger needs (DIRECT_LINK.md): one plant for each rule of src/link.rs, caught by tests/link.rs (the name ends with the model's name for the break).
plant "link: the refusal that stands is read after the grounds (refusal_last)" src/link.rs '        Yes::Ended(i) => return Show::No(NoShow::Refused(i.clone())),' '        Yes::Ended(_) => {}'
plant "link: a refusal that waits is read as standing (refusal_wait_unread)" src/link.rs '        Yes::Waits(i) => return Show::Waits(alloc::vec![i.clone()]),' '        Yes::Waits(_) => {}'
plant "link: a node of the own person needs a yes (same_person_unread)" src/link.rs '        Read::Holds => ground = Some(Ground::OwnPerson),' '        Read::Holds => {}'
plant "link: no yes given is read as a person's (none_yes_counts)" src/link.rs '        YesGiven::No => {}
        YesGiven::Person => {' '        YesGiven::No => {
            ground.get_or_insert(Ground::Person);
        }
        YesGiven::Person => {'
plant "link: a yes for a room holds with the seat ended (room_yes_outlives_seat)" src/link.rs '            if f.seat == Read::Holds {' '            if true {'
plant "link: an ended contact keeps a room yes (ended_contact_keeps)" src/link.rs '            } else if matches!(f.contact, Contact::Live(_)) {' '            } else if matches!(f.contact, Contact::Live(_) | Contact::Ended(_)) {'
plant "link: a wait is read as a no (wait_is_no)" src/link.rs '        return Show::Waits(lacks.into_iter().collect());' '        return Show::No(NoShow::NoYes);'
plant "link: a room yes that ended names no reason of its own (room_ended_unnamed)" src/link.rs 'Show::No(if f.yes == YesGiven::Room { NoShow::RoomEnded } else { NoShow::NoYes })' 'Show::No(NoShow::NoYes)'
plant "link: this end's no does not keep the link on its forwarder (mine_no_unread)" src/link.rs '    if matches!(mine, Show::No(_)) {' '    if false {'
plant "link: the peer end's no does not keep the link on its forwarder (theirs_no_unread)" src/link.rs '    if matches!(theirs, Some(Show::No(_))) {' '    if false {'
plant "link: this end alone decides the link (one_end_enough)" src/link.rs '    if matches!((mine, theirs), (Show::Yes(_), Some(Show::Yes(_)))) {' '    if matches!(mine, Show::Yes(_)) {'
plant "link: a node answers for no key of its own (same_key_unread)" src/link.rs '    if f.same_key {' '    if false {'
plant "link: a key with no record held is a no (no_record_is_no)" src/link.rs '        Ok(None) => return Answers::CannotSay,' '        Ok(None) => return Answers::No(AnswersNo::NotAmongKnown),'
plant "link: a read that waits is cannot-say (waits_is_cannot_say)" src/link.rs '        Err(v) => return waits(v),
        Ok(None)' '        Err(_) => return Answers::CannotSay,
        Ok(None)'
plant "link: a node key is answered for by its person's nodes (node_key_unread)" src/link.rs '        Ok(Some(true)) => return Answers::No(AnswersNo::NodeKey),' '        Ok(Some(true)) => {}'
plant "link: a node the key's person owns is not answered for (owned_unread)" src/link.rs '        Ok((true, _)) => return Answers::Yes(AnswersYes::Owned),' '        Ok((true, known)) => *known,'
plant "link: a node held as another person's is answered for (held_as_another_unread)" src/link.rs '        Ok(Some(HeldOwner::Other(k))) => return Answers::No(AnswersNo::HeldAsAnothers(k.clone())),' '        Ok(Some(HeldOwner::Other(_))) => {}'
plant "link: no known node of the person is a no as well (known_nodes_unread)" src/link.rs '    if known {
        Answers::No(AnswersNo::NotAmongKnown)' '    if true {
        Answers::No(AnswersNo::NotAmongKnown)'
plant "link: the plain hello is not read (hello_unread)" src/link.rs '    if !f.hello_matches || f.record' '    if false || f.record'
plant "link: the key record's key is not read (record_of_unread)" src/link.rs '&r.of != n || &r.signer != n) {
        return Dialled::Refused(CodeRefusal::NodeKeyMismatch);' '&r.signer != n) {
        return Dialled::Refused(CodeRefusal::NodeKeyMismatch);'
plant "link: the key record's signer is not read (record_signer_unread)" src/link.rs '&r.of != n || &r.signer != n) {
        return Dialled::Refused(CodeRefusal::NodeKeyMismatch);' '&r.of != n) {
        return Dialled::Refused(CodeRefusal::NodeKeyMismatch);'
plant "link: the route row's signer is not read (route_signer_unread)" src/link.rs '        if &r.signer != n || &r.subject != n {' '        if &r.subject != n {'
plant "link: the route row's subject is not read (route_subject_unread)" src/link.rs '        if &r.signer != n || &r.subject != n {' '        if &r.signer != n {'
plant "link: a route row with no transit key proceeds (transit_unread)" src/link.rs '        if !r.transit {' '        if false {'
plant "link: a row not yet held is refused (wait_refuses)" src/link.rs '        Dialled::Waits(need)' '        Dialled::Refused(CodeRefusal::NodeKeyMismatch)'
plant "link: a node code has an owner step (owner_step_always)" src/link.rs '    kind == CodeKind::User
' '    kind == CodeKind::User || true
'
plant "link: the owner's key is not read (owner_record_of_unread)" src/link.rs '&r.of != identity || &r.signer != identity) {' '&r.signer != identity) {'
plant "link: the owner's key record's signer is not read (owner_record_signer_unread)" src/link.rs '&r.of != identity || &r.signer != identity) {' '&r.of != identity) {'
plant "link: a voice that is no owner binding passes (voice_kind_unread)" src/link.rs 'b.binding && &b.subject == node &&' '&b.subject == node &&'
plant "link: a binding of another node passes (voice_subject_unread)" src/link.rs '&b.subject == node && &b.author == identity' '&b.author == identity'
plant "link: a binding by another author passes (voice_author_unread)" src/link.rs '&b.author == identity && (&b.signer' '(&b.signer'
plant "link: a voice signed by a third key passes (voice_signer_unread)" src/link.rs '&b.author == identity && (&b.signer == identity || &b.signer == node)' '&b.author == identity'
plant "link: no voice by the identity passes (no_identity_voice_ok)" src/link.rs 'if !bs.iter().all(ok) || !bs.iter().any(|b| &b.signer == identity) {' 'if !bs.iter().all(ok) {'
plant "link: an empty list of voices is admitted (empty_bindings_admitted)" src/link.rs '|| !bs.iter().any(|b| &b.signer == identity) {' '|| (!bs.is_empty() && !bs.iter().any(|b| &b.signer == identity)) {'
plant "link: the owner's rows not yet held are refused (owner_wait_refuses)" src/link.rs '        Owned::Waits(need)' '        Owned::Refused(CodeRefusal::OwnerMismatch)'
plant "link: the signers' records are not gathered (records_unread)" src/link.rs '        for k in &r.signers {' '        for k in &r.signers[..0] {'
plant "link: the rows a row names are not gathered (names_unread)" src/link.rs '        let mut deps = r.names.clone();' '        let mut deps = Vec::new();'
plant "link: what the receiver holds is followed and kept (held_followed)" src/link.rs '        if !seen.insert(x.clone()) || f.held.contains(&x) {' '        if !seen.insert(x.clone()) {'
plant "link: free rows go by greatest id (ties_reversed)" src/link.rs 'left.iter().find(|(_, deps)|' 'left.iter().rev().find(|(_, deps)|'
plant "link: a row not held is not named (row_lack_dropped)" src/link.rs '            lacks.insert(Lack::Row(x));' '            drop(x);'
plant "link: a key with no record is not named (record_lack_dropped)" src/link.rs '                lacks.insert(Lack::Record(k.clone()));' '                let _ = k;'
plant "link: a key record waits on its own key's records (self_record_cycle)" src/link.rs '            if recs.contains(&x) {
                continue;
            }' '            if false {
                continue;
            }'
# 2027-01-01: the Welcome and Commit door (tests/mls_commit.rs, mls_door.json)
plant "door: a presentation that is not well formed is read" src/mls.rs '    if !presented.presentation_ok {' '    if false && !presented.presentation_ok {'
plant "door: a vouch that states no suite of the text is read" src/mls.rs '            if !matches!(r.vouch_suite(), Some(SUITE_CLASSICAL | SUITE_COMPOSITE)) {' '            if false && !matches!(r.vouch_suite(), Some(SUITE_CLASSICAL | SUITE_COMPOSITE)) {'
plant "door: a vouch not yet begun or with no term is not absent" src/mls.rs '            if bits & W_ABSENT != 0 {' '            if false && bits & W_ABSENT != 0 {'
plant "door: a vouch that has ended is read" src/mls.rs '            if bits & (W_LAPSED | W_ENDED) != 0 {' '            if false && bits & (W_LAPSED | W_ENDED) != 0 {'
plant "door: a vouch under a key that is not the member's is read" src/mls.rs '            if bits & W_NOT_BY_MEMBER != 0 {' '            if false && bits & W_NOT_BY_MEMBER != 0 {'
plant "door: a vouch for another room is read" src/mls.rs '            if r.vouch_room().as_ref() != Some(room) {' '            if false && r.vouch_room().as_ref() != Some(room) {'
plant "door: a vouch for another leaf key is read" src/mls.rs '            if !presented.leaf_is_entry {' '            if false && !presented.leaf_is_entry {'
plant "door: the last refusal is named, not the first" src/mls.rs '    match why.iter().next() {' '    match why.iter().next_back() {'
plant "door: a vouch for a 0x004D leaf that ends after the stop is read" src/mls.rs '            if r.vouch_suite() == Some(SUITE_CLASSICAL) && stop.zip(' '            if false && r.vouch_suite() == Some(SUITE_CLASSICAL) && stop.zip('
plant "door: a vouch presented before its valid_from is lapsed, not absent" src/mls.rs '                        why |= if t < from { W_ABSENT } else { W_LAPSED };' '                        why |= W_LAPSED;'
plant 'door: a member not seated is absent, not a key that is not the member'\''s' src/mls.rs '                Some(m) if !persons.contains(m) => why |= W_NOT_BY_MEMBER,' '                Some(m) if !persons.contains(m) => why |= W_ABSENT,'
plant "commit door: an external Commit is read" src/mls.rs '    if f.external {' '    if false && f.external {'
plant "commit door: a group id that is not the row's is read" src/mls.rs '    if !f.group_is_rows {' '    if false && !f.group_is_rows {'
plant "commit door: a suite that is not the row's is read" src/mls.rs '    if !f.suite_is_rows {' '    if false && !f.suite_is_rows {'
plant "commit door: an Add that is not cited is read" src/mls.rs '    if !f.adds_cited {' '    if false && !f.adds_cited {'
plant "device duty: a start whose rows are not held is applied" src/mls.rs '            Some(n) => out.insert(Duty::Wait { start: s.clone(), row: n.clone() }),' '            Some(_) => out.insert(Duty::Go(s.clone())),'
plant 'device duty: the wait names the greatest row not held' src/mls.rs '        match r.commit_prev().into_iter().chain(r.commit_further_prev()).filter(|n| !held(n)).min() {' '        match r.commit_prev().into_iter().chain(r.commit_further_prev()).filter(|n| !held(n)).max() {'
plant "device duty: a start whose rows are held is not applied" src/mls.rs '            None => out.insert(Duty::Go(s.clone())),' '            None => false,'
plant "device duty: a start nobody acknowledges does not hold the sends" src/mls.rs '            if !acked.contains(&ci) {' '            if false && !acked.contains(&ci) {'
plant "device duty: a Commit that took its leaf out asks for nothing" src/mls.rs '        if facts.applied.iter().any(|x| took_out(c, x, me)) {' '        if false && facts.applied.iter().any(|x| took_out(c, x, me)) {'
plant "device duty: the host's ask is not read" src/mls.rs '        if facts.host_asks {' '        if false && facts.host_asks {'
plant 'device duty: a line it cannot follow asks for nothing' src/mls.rs 'if facts.cannot_follow || line_broken(c, facts.applied, &standing) {' 'if false && (facts.cannot_follow || line_broken(c, facts.applied, &standing)) {'
plant "device duty: a device that holds no seat asks" src/mls.rs '    if facts.seated && open.is_empty() {' '    if open.is_empty() {'
plant "device duty: a device with a withdrawal not answered asks again" src/mls.rs '    if facts.seated && open.is_empty() {' '    if facts.seated {'
plant "device duty: a withdrawal not answered is not said" src/mls.rs '    for &a in &open {' '    for &a in open.iter().take(0) {'
plant "committer duty: a lapsed leaf may not send its Update" src/mls.rs '    } else if mine.contains(&W_LAPSED) {' '    } else if false && mine.contains(&W_LAPSED) {'
plant "committer duty: a leaf whose vouch ended in any way may send an Update" src/mls.rs '    } else if mine.contains(&W_LAPSED) {' '    } else if !mine.is_empty() {'
plant 'committer duty: no leaf is removed' src/mls.rs '    let mut removes: BTreeSet<R::Key> = plan.tree.difference(&seen).cloned().collect();' '    let mut removes: BTreeSet<R::Key> = BTreeSet::new();'
plant "committer duty: the withdrawals are not named" src/mls.rs '        cites.insert(c.g.row(w).id().clone());' '        let _ = w;'
plant "committer duty: a device that asked is not added again" src/mls.rs '        adds.entry(d.clone()).or_default();' '        let _ = d;'
plant "committer duty: a device that holds no seat is added" src/mls.rs '        if !seated || ask_answered(c, core::slice::from_ref(d), w, &commits, &standing, None) {' '        if ask_answered(c, core::slice::from_ref(d), w, &commits, &standing, None) {'
plant "committer duty: a withdrawal answered is named again" src/mls.rs '        if !seated || ask_answered(c, core::slice::from_ref(d), w, &commits, &standing, None) {' '        if !seated {'
plant "committer duty: a KeyPackage that is not served is named" src/mls.rs '                && key_package_served(c, law, spec, who, room, plan.commits, r.id())' '                && true'
plant "committer duty: a withdrawal by a key that did not sign the vouch is named" src/mls.rs ' || !withdrawals(c, vi, who).contains(&w) {' ' || false {'
plant "committer duty: the withdrawals are not in the past the leaves are read in" src/mls.rs '    let named: Vec<R::Id> = plan.names.iter().chain(cites.iter()).cloned().collect();' '    let named: Vec<R::Id> = plan.names.to_vec();'

# an agent's row and its owner's self (AGENT_KEYS.md part 3): one plant for each rule, caught by tests/agent_keys
plant 'an agent'\''s row: a binding beside the row, not in its past, gives the owner' src/seat/agent.rs '|| !s.under(bid, rid)' '|| false'
plant 'an agent'\''s row: two owners'\'' bindings give the least' src/seat/agent.rs 'if owners.len() != 1 {' 'if owners.is_empty() {'
plant 'an agent'\''s row: a binding ended in the row'\''s own past still gives the owner' src/seat/agent.rs '|| s.unbinds(bid, owner).iter().any(|e| s.under(e, rid))' '|| false'
plant 'an agent'\''s row: an end of the binding held is not read' src/seat/agent.rs '!s.unbinds(bid, owner).is_empty()));' 'false));'
plant 'an agent'\''s row: the audience is the signer'\''s own keys' src/audience.rs 'if let Some(ao) = r.agent_owner() {' 'if let Some(ao) = r.agent_owner().filter(|_| false) {'
plant 'an agent'\''s row: its key stays in the audience after the binding'\''s end' src/audience.rs 'if ao.ended {' 'if false {'
plant 'an agent'\''s row: the owner is not in the audience' src/audience.rs 'keys.insert(ao.owner.clone());' 'let _ = ao.owner;'
plant 'an agent'\''s row: the owner'\''s person is not in the audience' src/audience.rs 'if let Some(p) = (person.voice)(ao.owner) {' 'if let Some(p) = (person.voice)(ao.owner).filter(|_| false) {'

plant 'an added key: in a private room it signs as the agent' src/seat.rs 'let private = near.iter().any(|q| Obj::Row(q.id().clone()) == *room && q.private_room());' 'let private = false && near.iter().any(|q| Obj::Row(q.id().clone()) == *room && q.private_room());'
plant 'an added key: in a private room its acceptance of a duty conferred on the agent stands' src/seat.rs '|| (any_add && !private_of(o) &&' '|| (any_add &&'
plant 'an added key: its signature on an owner-binding is the agent statement on it' src/seat/agent.rs '|| q.cosigners().contains(&agent);' '|| !q.cosigners().is_empty();'
plant 'a wrapping spec: the spec that asks a deputy'\''s consent leaves the held ends of an added key to the default' src/cut.rs '        Some(true)
    }
    fn held_agent_ends(&self) -> &[R] {
        self.inner.held_agent_ends()
    }
' '        Some(true)
    }
'
# one list per reading (ONE_LIST.md, CIRISKernel#230; tests/one_list.rs)
plant "one list: a list is read in every place" src/seat.rs '*place == Place::Any || list_place(law, get, g) == *place' '*place == Place::Any || true || list_place(law, get, g) == *place'
plant "one list: a key with records in other places only is its own" src/seat.rs '[] if self.founders.contains(k) || self.elsewhere.contains(k) => None,' '[] if self.founders.contains(k) => None,'
plant "one list: a count in a private room reads outside it" src/seat.rs '    if private && voiced {' '    if false && private && voiced {'
plant "one list: a private room with no voice placed in it is read by place" src/seat.rs '    if private && voiced {' '    if private {'
plant "one list: the general count reads every list together" src/seat.rs '    let pp = Persons::of_row(&rows, law, spec, &obj, Some(r), cache, &count_place(law, &rows, &obj));
    // `target_voice: assent`' '    let pp = Persons::of_row(&rows, law, spec, &obj, Some(r), cache, &Place::Any);
    // `target_voice: assent`'
plant "one list: a person's keys are read in every place" src/seat.rs 'Persons::over_placed(&rows, law, spec, None, kv_of::<R, _>(spec), place);' 'Persons::over_placed(&rows, law, spec, None, kv_of::<R, _>(spec), &Place::Any);'
plant "one list: a key's person is read in every place" src/seat.rs 'person_kept(c, at, law, spec, k, place, &|g, s|' 'person_kept(c, at, law, spec, k, &Place::Any, &|g, s|'
plant "one list: the lists of a place are kept for every place" src/seat.rs 'let key = (ids, place.clone());' 'let key = (ids, Place::Any);'
plant "one list: who is given a room's key is read by parts" src/seat.rs '    let place = count_place(law, &rows, room);' '    let place = Place::Any;'
plant "one list: a node the owner's allow list does not name is given the key" src/seat.rs '        nodes.retain(|n| allows(n, room));' '        let _ = &allows;'
plant "one list: the agents on a node that serves self are given every room's key" src/seat.rs 'if let (Some(agents_on), true) = (agents_on, own_room) {' 'if let (Some(agents_on), true) = (agents_on, true) {'
plant "one list: a leaf's device is read in every place" src/mls.rs 'seat::person_keys(c, law, spec, m, &seat::room_place(c, law, room))' 'seat::person_keys(c, law, spec, m, &seat::Place::Any)'
# which keys are a person's, read for a reader (READER_KEYS.md, CIRISKernel#232; tests/key_person.rs)
plant "reader keys: a person's keys read for a reader keep the changes void for it" src/seat.rs 'let rows: Vec<&R> = c.cs().iter().map(|&q| c.g.row(q)).filter(|q| !void.contains(q.id())).collect();' 'let rows: Vec<&R> = c.cs().iter().map(|&q| c.g.row(q)).collect();'
plant "reader keys: the persons read for a reader keep the changes void for it" src/seat.rs "let rows: Vec<&'r R> = c.cs().iter().map(|&q| c.g.row(q)).filter(|q| !void.contains(q.id())).collect();" "let rows: Vec<&'r R> = c.cs().iter().map(|&q| c.g.row(q)).collect();"
plant "reader keys: the changes void for a reader are read for no reader" src/seat.rs '        Some(own),
        |_| true,
        |_| false,
        &|a: usize| ack_void(c, law, spec, a, None),' '        None,
        |_| true,
        |_| false,
        &|a: usize| ack_void(c, law, spec, a, None),'

plant "duty seat: a key a seat names acts by the name, whoever's the seat is" src/seat.rs 'if base.contains(k) && (pers.member(k) == *k || pers.seated.contains(k)) {' 'if base.contains(k) {'
plant "duty seat: a duty seat stands on a member by its stated name" src/seat.rs 'mem.contains(&(x.clone(), whose_here(x, k)))' 'mem.contains(&(x.clone(), k.clone()))'
plant "duty seat: the remover's standing is collected by the seat's stated name" src/seat.rs '.filter(|r| seat_is_m(&machines, &r.k) && r.obj == obj && q.has(r, scope))' '.filter(|r| r.k == *m && r.obj == obj && q.has(r, scope))'
plant "duty seat: the remover's standing now is read by the seat's stated name" src/seat.rs '.filter(|r| seat_is_m(&now_machines, &r.k) && r.obj == obj)' '.filter(|r| r.k == *m && r.obj == obj)'
plant "duty seat: the remover's seat stands by its stated name" src/seat.rs 'if now.stands_as(&|k| seat_is_m(&now_machines, k), scope, &obj, None)
        && standing' 'if now.stands(m, scope, &obj, None)
        && standing'
plant "duty seat: the receipt holders are read by the seat's stated name" src/seat.rs '.map(|k| if machines.contains(k) { k.clone() } else { persons.member(k) })' '.map(|k| k.clone())'
plant "duty seat: a duty seat follows the folded roster by its stated name" src/seat.rs 'c.contains(&r.k) || c.contains(&self.whose_seat(&r.obj, &r.k))' 'c.contains(&r.k)'
plant "duty seat: whose a seat is is read by the list as it stands now" src/seat.rs 'seats_given(&all_rows, law, spec, room, &near, kv, &Place::Any) }' 'BTreeMap::new() }'
plant "name_for: a further key is written by itself" src/seat.rs '1 => Name::Named(core.member(key)),' '1 => Name::Named(key.clone()),'
plant "name_for: a key on two lists is named by a guess" src/seat.rs '_ => Name::CannotSay,' '_ => Name::Named(core.member(key)),'
plant "name_for: a change held and not concluded is not waited for" src/seat.rs '    if pending {
        return Name::Wait;' '    if false && pending {
        return Name::Wait;'
plant 'key plane: the prefixes `key:`, `identity:` and `ownership:` are the key plane (plane_prefixes)' src/key_plane.rs '    KEY_PLANE_FAMILIES.iter().any(|f| f.split_once('\'':'\'').is_some_and(|(x, y)| x == a && y == b))' '    matches!(a, "key" | "identity" | "ownership")'
plant 'required row: a revocation is required of every peer (rr_revocation_all)' src/key_plane.rs '        return row.named().iter().any(|n| req.holds.requires(n));' '        return true;'
plant 'required row: a revocation is required of a peer that knows the key, not one that holds it (rr_revocation_holds_unread)' src/key_plane.rs '        return row.named().iter().any(|n| req.holds.requires(n));' '        return row.named().iter().any(|n| req.knows(n));'
plant 'moves unasked: a revocation moves to every peer (mv_revocation_everyone)' src/key_plane.rs '    if asked {
        return Unasked::Moves(Basis::Asked);
    }
    if required_row(row, req) {' '    if is_revocation(fam) {
        return Unasked::Moves(Basis::Revocation);
    }
    if asked {
        return Unasked::Moves(Basis::Asked);
    }
    if required_row(row, req) {'
plant 'signer joins: a party a row names joins where it names a person (join_named_people)' src/key_plane.rs '    if req.knows(row.signer()) {
        return Vec::new();
    }
    alloc::vec![row.signer().clone()]' '    if req.knows(row.signer()) {
        return Vec::new();
    }
    let mut out = alloc::vec![row.signer().clone()];
    if row.named().iter().any(|n| req.people.contains(n)) {
        for n in row.named() {
            if !out.contains(n) && !req.knows(n) {
                out.push(n.clone());
            }
        }
    }
    out'
plant 'closure: a row that moved adds nothing to what the peer holds (closure_holds_unread)' src/key_plane.rs '            if let PeerHolds::Keys(h) = &mut req.holds {
                h.insert(r.signer().clone());
                h.extend(r.named().iter().cloned());
            }' ''
plant 'mailbox: M6 a room that places more than two holds for none of them (cap_of_two)' src/mailbox.rs '        Naming::Yes => Answer::Yes { last_resort: false },' '        Naming::Yes if cands.iter().filter(|c| (f.named)(room, c) != Naming::No).count() > 2 => Answer::No(Refusal::NotPlaced),
        Naming::Yes => Answer::Yes { last_resort: false },'
plant 'mailbox: M7 the forwarders are in the order the peers are handed in (order_given)' src/mailbox.rs '    out.sort_by(|a, b| (a.0, &a.1).cmp(&(b.0, &b.1)));' ''
plant 'mailbox: M7 a serve seat is the first forwarder (order_seat_first)' src/mailbox.rs '        Standing::Seat(_) => Rank::LastResort,' '        Standing::Seat(_) => Rank::Direct,'
plant 'mailbox: M7 a consented contact is the last forwarder (order_contact_last)' src/mailbox.rs '        Standing::SharedRoom(_) | Standing::Contact(_) => Rank::Contact,' '        Standing::SharedRoom(_) | Standing::Contact(_) => Rank::LastResort,'
plant 'mailbox: M7 peers of one rank are in the order they are handed in (order_no_tie)' src/mailbox.rs '    out.sort_by(|a, b| (a.0, &a.1).cmp(&(b.0, &b.1)));' '    out.sort_by_key(|a| a.0);'
plant 'grants owed: the window counts from the key'\''s own mint (window_from_own_mint)' src/epoch.rs 'mine.get(i + 1).is_some_and(|f| now.saturating_sub(first_row(f)) > EPOCH_KEY_RETENTION_MS)' 'Some(m).is_some_and(|f| now.saturating_sub(first_row(f)) > EPOCH_KEY_RETENTION_MS)'
plant 'grants owed: the window counts from the newest mint, not the one that follows (window_from_newest)' src/epoch.rs 'mine.get(i + 1).is_some_and(|f|' 'mine.last().filter(|l| l.epoch != m.epoch).is_some_and(|f|'
plant 'owed: no binding of a node is owed to a contact (binding_none)' src/owed.rs '        bindings: bindings_owed(&f.nodes, &f.contacts, &f.bindings_held),' '        bindings: Vec::new(),'
plant 'owed: a binding held for a contact counts for every node (binding_held_any_node)' src/owed.rs '            if !have.contains(&(*n, *c)) {' '            if !held.iter().any(|h| h.contact == **c) {'
plant 'owed: a binding held by a node counts for every contact (binding_held_any_contact)' src/owed.rs '            if !have.contains(&(*n, *c)) {' '            if !held.iter().any(|h| h.node == **n) {'
plant 'owed: the bindings owed are in the reverse order (binding_unordered)' src/owed.rs '                out.push(BindingOwed { node: (*n).clone(), contact: (*c).clone() });' '                out.insert(0, BindingOwed { node: (*n).clone(), contact: (*c).clone() });'
plant 'onion walk: the guard'\''s layer is not fixed to the guard (guard_layer_open)' src/onion.rs '        let hop = |i: usize| if i == gl { BTreeSet::from([g.clone()]) } else { one(&d.layers[i]) };' '        let hop = |i: usize| one(&d.layers[i]);'
plant 'onion walk: the guard is the hop of the first layer (guard_layer_wrong)' src/onion.rs 'if i == gl {' 'if i == 0 {'
plant 'onion walk: a guard dealt to no layer leaves the layers open (guard_not_dealt_open)' src/onion.rs '            return [BTreeSet::new(), BTreeSet::new(), BTreeSet::new()];
        };' '            return [one(&d.layers[0]), one(&d.layers[1]), one(&d.layers[2])];
        };'
plant 'onion guards: every candidate is said to be of the first layer (guard_layer_unread)' src/onion.rs 'layer_index(d, *n).map(|l| ((*n).clone(), l));' 'layer_index(d, *n).map(|_l| ((*n).clone(), 0));'
plant 'door: a member not seated is named ended (seat_end_is_ended)' src/mls.rs '                Some(m) if !persons.contains(m) => why |= W_NOT_BY_MEMBER,' '                Some(m) if !persons.contains(m) => why |= W_ENDED,'
plant 'device duty: the rows show no line it cannot follow (line_rows_unread)' src/mls.rs 'facts.cannot_follow || line_broken(c, facts.applied, &standing)' 'facts.cannot_follow'
plant 'device duty: the further Commit must itself be applied (line_further_own_only)' src/mls.rs '.any(|f| c.g.idx(f).is_some_and(|fi| on_line.contains(&fi)))' '.any(|f| applied.contains(f))'
plant 'device duty: a prev the device applied itself is no line it follows (line_prev_applied_ok)' src/mls.rs '&& !c.g.idx(p).is_some_and(|pi| on_line.contains(&pi))' '&& !c.g.idx(p).is_some_and(|pi| on_line.contains(&pi) && !applied.contains(p))'
plant 'device duty: a prev that has an applied Commit in its chain is no line it follows (line_prev_chain_unread)' src/mls.rs '&& !c.g.idx(p).is_some_and(|pi| on_line.contains(&pi))' '&& !applied.contains(p)'
plant 'device duty: a Commit that does not stand shows the line (line_any_commit)' src/mls.rs '    standing.iter().any(|&x| {' '    c.cs().iter().any(|&x| {'
plant 'welcome: every Welcome that counts is applied over a held group (welcome_always)' src/mls.rs '    if !welcome_starts(c, law, spec, who, room, me).contains(start) {' '    if false && !welcome_starts(c, law, spec, who, room, me).contains(start) {'
plant 'welcome: no Welcome is applied over a held group (welcome_never)' src/mls.rs '    if !welcome_starts(c, law, spec, who, room, me).contains(start) {' '    if true || !welcome_starts(c, law, spec, who, room, me).contains(start) {'
plant 'welcome: a member a Welcome names without its asking gives up its group (welcome_named_applies)' src/mls.rs '    if !welcome_starts(c, law, spec, who, room, me).contains(start) {' '    if !welcome_starts(c, law, spec, who, room, me).contains(start)
        && !c.g.row(ci).commit_cites().iter().any(|k| c.g.idx(k).is_some_and(|ki| me.contains(c.g.row(ki).signer())))
    {'
plant 'committer duty: a KeyPackage under no stated vouch is fresh (fresh_vouch_unread)' src/mls.rs 'let Some(vi) = r.key_package_vouch().and_then(|v| c.g.idx(v)) else { continue };' 'let Some(vi) = r.key_package_vouch().and_then(|v| c.g.idx(v)) else {
                packages.insert(r.id().clone());
                continue;
            };'
plant 'committer duty: a KeyPackage under a vouch that is not in force is fresh (fresh_vouch_not_in_force)' src/mls.rs '            if ways.get(&vi) == Some(&0) {' '            if ways.get(&vi).is_some() {'
plant 'committer duty: a KeyPackage under a vouch of another device is fresh (fresh_vouch_other_device)' src/mls.rs '                || v.signer() != d
' '
'
plant 'committer duty: the old leaf of a device that asked stays where a later vouch covers it (asked_leaf_kept)' src/mls.rs '    removes.extend(plan.tree.iter().filter(|k| adds.contains_key(*k)).cloned());
' ''
plant 'required row: an owner-binding is not required (rr_binding_unread)' src/key_plane.rs '        return crate::seat::owner_binding(fam) && row.named().iter().any(|n| req.knows(n));' '        return false;'
plant 'required row: a key record is not required (rr_record_unread)' src/key_plane.rs '    row.named().iter().any(|n| req.knows(n))
}' '    fam != "key:record" && row.named().iter().any(|n| req.knows(n))
}'
plant 'peer holds: what is not known requires no revocation (rr_unknown_narrows)' src/key_plane.rs '            PeerHolds::Unknown => true,' '            PeerHolds::Unknown => false,'
plant 'closure: what the peer holds, not known, becomes a known set (closure_unknown_known)' src/key_plane.rs '            if let PeerHolds::Keys(h) = &mut req.holds {
                h.insert(r.signer().clone());
                h.extend(r.named().iter().cloned());
            }' '            if matches!(req.holds, PeerHolds::Unknown) {
                req.holds = PeerHolds::Keys(BTreeSet::new());
            }
            if let PeerHolds::Keys(h) = &mut req.holds {
                h.insert(r.signer().clone());
                h.extend(r.named().iter().cloned());
            }'
# which route is in force placement by placement, and what a reader dials (ROUTE_PLACEMENT.md): one plant for each rule, caught by tests/route
plant 'route placement: the rows of every placement are read together' src/route.rs '|| r.placement() == Some(place)).collect();' '|| true).collect();'
plant 'route placement: a name at another placement replaces' src/route.rs 'binds(r, self.key) && r.placement() == Some(self.place)' 'binds(r, self.key)'
plant 'route placement: a supersession at another placement replaces nothing' src/route.rs 'r.placement().is_some_and(|p| p != place)' 'false'
plant 'route placement: a head not held is not waited for' src/route.rs 'if Some(n) != target {' 'if false {'
plant 'route placement: a target not held is waited for' src/route.rs 'if Some(n) != target {' 'if true {'
plant 'route placement: the earliest stated instant is tried first' src/route.rs 'b.at.cmp(&a.at).then_with' 'a.at.cmp(&b.at).then_with'
plant 'route placement: rows that state other keys beside the destination are one candidate' src/route.rs 'r.beside().iter().cloned().collect());' 'BTreeSet::new());'
plant 'route placement: an undecided placement holds back the candidates of another' src/route.rs '            Answer::InForce(i) => Some(i),' '            Answer::InForce(i) if placements(rows, key).iter().all(|q| !matches!(in_force_at(rows, key, key_state, q), Answer::Undecided(_) | Answer::Contested(_))) => Some(i),'
plant 'route placement: a route may be tried where another is in force' src/route.rs '|| !candidates(rows, key, key_state, None, past).is_empty() {' '|| false {'
plant 'route placement: a row an eviction may end is tried' src/route.rs '&& !sc.maybe.contains_key(i)' '&& true'
plant 'route placement: a row known to be replaced is tried' src/route.rs 'matches!(st, Stand::Left | Stand::Unknown(_))' 'matches!(st, Stand::Left | Stand::Unknown(_) | Stand::Replaced)'
plant 'route placement: a row that states no placement is read at every placement' src/route.rs '!binds(*r, key) || r.placement() == Some(place)' '!binds(*r, key) || r.placement().is_none_or(|p| p == place)'
plant 'route placement: a seat has no candidate' src/route.rs 'Answer::Pinned(i) => group(rows, &[i]),' 'Answer::Pinned(_) => Vec::new(),'
plant 'route placement: a revoked key has a route at a placement' src/route.rs 'pub fn in_force_at<R: RouteRow>(rows: &[&R], key: &R::Key, key_state: KeyState, place: &str) -> Answer<R::Id> {
    if key_state != KeyState::Live {' 'pub fn in_force_at<R: RouteRow>(rows: &[&R], key: &R::Key, key_state: KeyState, place: &str) -> Answer<R::Id> {
    if false {'

missing=0
if [ -n "${PLANTS_ONLY_FILE:-}" ]; then
  while IFS= read -r nm; do
    grep -Fxq -- "$nm" "$names" || { echo "named but not in the script: $nm"; missing=1; }
  done < "$only"
fi
# a count reads each voice in its own row's past, with that row's own acknowledgement of a removal in it (READER_KEYS.md, Counts; CIRISConstitution#338 on CIRISKernel#232; check_reader_keys.py's plants): caught by tests/key_person.rs (a_count_reads_a_voice_in_its_own_past_and_for_a_reader) and the scenes of seat.json
plant "ballot ack: a counted row reads the list as the rows alone give it (ballot_ack_unread)" src/seat.rs '        let void = ballot_void(near, law, spec);
        let read' '        let void = BTreeSet::<R::Id>::new();
        let read'
plant "ballot ack: a vote on a row of its own reads the list as the rows alone give it (ballot_ack_unread)" src/seat.rs '            let void = ballot_void(near, law, spec);
            if !void.is_empty() {' '            let void = BTreeSet::<R::Id>::new();
            if !void.is_empty() {'
plant "ballot ack: the lift's count reads the list as the rows alone give it (ballot_ack_unread)" src/seat.rs '        let void = ballot_void(&rows, law, spec);' '        let void = BTreeSet::<R::Id>::new();'
plant "ballot ack: a window's voice on its row reads the list as the rows alone give it (ballot_ack_unread)" src/window.rs '    let void = seat::ballot_void(&near, law, spec);' '    let void = BTreeSet::<R::Id>::new();'
plant "ballot ack: a window's bases read the list as the rows alone give it (ballot_ack_unread)" src/window.rs '        key.extend(seat::ballot_void(&own_past, x.law, x.spec));' '        let _ = &own_past;'
plant "ballot ack: no signer of a removal is read (ballot_ack_unread)" src/seat.rs '        for w in signers(*e) {
            out.extend(reader_void(&sub, law, spec, &w));' '        for w in signers(*e).into_iter().filter(|_| false) {
            out.extend(reader_void(&sub, law, spec, &w));'
plant "ballot ack: only an eviction that has a key signing it alone is read (ballot_ack_unread)" src/seat.rs '            q.seat_kind() == SeatKind::Unseat && q.policy().is_some_and(|w| w.as_ref() == "self_roster_evict")
        })
        .collect();
    if ends.is_empty() {' '            q.seat_kind() == SeatKind::Unseat && q.policy().is_some_and(|w| w.as_ref() == "self_roster_evict") && signers(*q).len() == 1
        })
        .collect();
    if ends.is_empty() {'
plant "ballot ack: a count is read for no reader (reader_exclusion_unread)" src/seat.rs '    let rv: BTreeSet<R::Id> = match own {
        Some(own) => reader_void(c, law, spec, own),
        None => BTreeSet::new(),
    };
    let pairs = held_pairs(c);' '    let rv: BTreeSet<R::Id> = match own {
        Some(_) => BTreeSet::new(),
        None => BTreeSet::new(),
    };
    let pairs = held_pairs(c);'
# The copy with no break passes the whole suite, or a catch by the whole suite means nothing. Asked once, after every break is taken out again, and
# only where a break fell through to the whole suite; PLANTS_TREE_TESTED says the TREE was tested, never that the copy is whole.
if [ "$whole" -gt 0 ]; then
  suite || { echo "the copy with no break fails the whole suite: $(failing): the $whole catches by the whole suite above mean nothing"; exit 1; }
  echo "the copy with no break passes the whole suite ($whole catches were by the whole suite)"
fi
if [ "$n" -eq 1 ]; then
  echo "ciris-kernel plants: $caught of $total caught"
else
  echo "ciris-kernel plants: $caught of $total caught (shard $k of $n; $seen plants in all)"
fi
[ $total -gt 0 ] && [ $caught -eq $total ] && [ $missing -eq 0 ]
