#!/usr/bin/env bash
# The gate job of check (ci.yml) and crate (crate.yml). It writes run=false to GITHUB_OUTPUT only when this run
# is a push to main whose tree a pull request run of the same workflow already built green. Everything else
# writes run=true: a pull request, a manual run, or a push this cannot match.
#
# All of these must hold to skip:
#   1. the event is a push;
#   2. HEAD is a merge commit whose first parent is the push's previous head (github.event.before);
#   3. the first parent is an ancestor of the second parent, the PR's head. The PR was then up to date with main.
#      So the merge's tree is the PR head's tree, and so is the tree the PR run built
#      (refs/pull/N/merge over an older base, which is itself an ancestor);
#   4. the trees of HEAD and of the second parent are the same (this follows from 3; checked anyway);
#   5. a pull_request run of this workflow on the second parent concluded success, and none of its jobs was
#      skipped, the manual-only plants excepted. A draft PR skips the heavy jobs, so its run is not a build.
# The tag build (release.yml) is not gated: it runs everything, as before.
set -euo pipefail
out() { echo "run=$1" >> "$GITHUB_OUTPUT"; echo "gate: run=$1 ($2)"; }

[ "$EVENT" = push ] || { out true "event $EVENT"; exit 0; }
p1="$(git rev-parse --verify --quiet HEAD^1 || true)"
p2="$(git rev-parse --verify --quiet HEAD^2 || true)"
[ -n "$p2" ] || { out true "not a merge commit"; exit 0; }
[ "$p1" = "$BEFORE" ] || { out true "first parent $p1 is not the previous head $BEFORE"; exit 0; }
git merge-base --is-ancestor "$p1" "$p2" || { out true "the PR was not up to date with main"; exit 0; }
[ "$(git rev-parse HEAD^{tree})" = "$(git rev-parse "$p2^{tree}")" ] || { out true "tree differs from the PR head"; exit 0; }

ids="$(gh api "repos/$GITHUB_REPOSITORY/actions/runs?head_sha=$p2&event=pull_request&status=success&per_page=100" \
  --jq ".workflow_runs[] | select(.name == \"$WORKFLOW\") | .id")"
for id in $ids; do
  skipped="$(gh api "repos/$GITHUB_REPOSITORY/actions/runs/$id/jobs?per_page=100" \
    --jq '[.jobs[] | select(.conclusion == "skipped" and (.name | startswith("plants") | not))] | length')"
  if [ "$skipped" = 0 ]; then out false "PR run $id built $p2 green"; exit 0; fi
done
out true "no green PR run of $WORKFLOW on $p2 with every job run"
