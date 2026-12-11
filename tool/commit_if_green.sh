#!/usr/bin/env bash
# Commit and push only when every gate passes. Refuses otherwise.
# Usage: tool/commit_if_green.sh "commit message" [path ...]
set -uo pipefail
msg=${1:?usage: tool/commit_if_green.sh "message" [path ...]}
shift || true
cd "$(dirname "$0")/.." || exit 2
export PATH="${FLUTTER_BIN:-/tmp/fl/bin}:$PATH"
export GIT_ASKPASS="${GIT_ASKPASS:-/tmp/roidnet-askpass}" GIT_TERMINAL_PROMPT=0
if [ "$#" -gt 0 ]; then git add -- "$@" || exit 2; fi
if git diff --cached --quiet; then echo "REFUSED: nothing staged, so there is nothing to commit"; exit 1; fi
regen=${REGEN:-/home/sandbox/dev/basics-template/tools/regen.py}
g=0; a=0; t=0; s=0; u=0; b=0; skipped=""
if [ -f pubspec.yaml ] && [ -d lib ]; then
  if [ -f "$regen" ] && [ -f lib/core/course_data.dart ]; then
    python3 "$regen" --app "$PWD" --check >/tmp/cig_regen.log 2>&1; g=$?
  else
    skipped="$skipped regen"
  fi
  flutter analyze >/tmp/cig_analyze.log 2>&1; a=$?
  flutter test >/tmp/cig_test.log 2>&1; t=$?
  if [ -f tool/sources_gate.py ]; then python3 tool/sources_gate.py . >/tmp/cig_sources.log 2>&1; s=$?; else skipped="$skipped sources"; fi
  if [ -f tool/repo_guard.sh ]; then bash tool/repo_guard.sh . >/tmp/cig_guard.log 2>&1; u=$?; else skipped="$skipped guard"; fi
  if [ -f tool/bank_content_gate.py ]; then python3 tool/bank_content_gate.py . >/tmp/cig_bank.log 2>&1; b=$?; else skipped="$skipped bank"; b=0; fi
else
  echo "REFUSED: this repo is not a Flutter app, so there are no gates to run here"
  exit 1
fi
echo "gates: regen=$g analyze=$a test=$t sources=$s guard=$u bank=$b${skipped:+ (skipped:$skipped)}"
if [ "$g" -ne 0 ] || [ "$a" -ne 0 ] || [ "$t" -ne 0 ] || [ "$s" -ne 0 ] || [ "$u" -ne 0 ] || [ "$b" -ne 0 ]; then
  echo "REFUSED: gates not all 0, so nothing was committed and nothing was pushed."
  [ "$g" -ne 0 ] && { echo "--- regen --check (exit $g)"; tail -n 8 /tmp/cig_regen.log; }
  [ "$a" -ne 0 ] && { echo "--- flutter analyze (exit $a)"; tail -n 12 /tmp/cig_analyze.log; }
  [ "$t" -ne 0 ] && { echo "--- flutter test (exit $t)"; tail -n 20 /tmp/cig_test.log; }
  [ "$s" -ne 0 ] && { echo "--- sources gate (exit $s)"; tail -n 12 /tmp/cig_sources.log; }
  [ "$u" -ne 0 ] && { echo "--- repo guard (exit $u)"; tail -n 8 /tmp/cig_guard.log; }
  [ "$b" -ne 0 ] && { echo "--- bank content gate (exit $b)"; tail -n 20 /tmp/cig_bank.log; }
  echo "Fix the failing gate, then run this script again."
  exit 1
fi
git commit -q -m "$msg" || exit 3
git push -q origin HEAD:main || exit 4
git fetch -q origin || exit 5
local_sha=$(git rev-parse HEAD)
remote_sha=$(git rev-parse origin/main)
echo "committed $local_sha"
if [ "$local_sha" != "$remote_sha" ]; then echo "PUSH VERIFY FAILED: remote main is $remote_sha"; exit 6; fi
echo "remote main matches $remote_sha"
