#!/usr/bin/env bash
# Runs the kernel's own proof gate (ciriskernel/proofs/build.sh) on a copy of its proofs with
# CappedCounter.lean added at the end of the list. The kernel checkout is read and never changed.
# For a checkout that does not have the file yet (main before the branch capped-counter is merged).
# In a checkout that has it, run `bash proofs/build.sh` there instead.
#
#   check.sh <path to the ciriskernel checkout> [<directory to keep the logs in>]
#
# Needs `lean` on the PATH, the version ciriskernel/proofs/lean-toolchain names (4.14.0).
# The gate fails on a compile error, a `sorry`, or an axiom beyond propext, Quot.sound and
# Classical.choice, and it audits every declaration of every file, printed or not.
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
kernel="${1:?give the path to the ciriskernel checkout}"
logs="${2:-}"
work="$(mktemp -d)"
trap 'rm -rf -- "${work:?}"' EXIT
cp -r "$kernel/proofs" "$work/proofs"
cp "$here/CappedCounter.lean" "$work/proofs/CappedCounter.lean"
if grep -q '^files=".*[ "]CappedCounter[ "]' "$kernel/proofs/build.sh"; then
  echo "this checkout already builds CappedCounter.lean: run bash proofs/build.sh in it instead"; exit 1
fi
sed -i 's/^\(files="[^"]*\)"$/\1 CappedCounter"/' "$work/proofs/build.sh"
if ! grep -q '^files=".* CappedCounter"$' "$work/proofs/build.sh"; then
  echo "could not add CappedCounter to the list in build.sh"; exit 1
fi
echo "kernel commit: $(git -C "$kernel" rev-parse HEAD)"
echo "kernel tree changed: $(git -C "$kernel" status --porcelain | wc -l) lines"
echo "file: $(sha256sum "$here/CappedCounter.lean" | cut -c1-64)  CappedCounter.lean"
echo "lean: $(lean --version)"
PROOF_LOGS="$logs" bash "$work/proofs/build.sh"
