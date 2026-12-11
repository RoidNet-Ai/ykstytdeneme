#!/bin/bash
# stall_guard.sh - run a command, kill it when its output goes silent.
#
# Usage:  STALL_SECONDS=300 CEILING_SECONDS=3600 ./stall_guard.sh <command> [args...]
#
# Exit codes:
#   0..125  the command's own exit status, passed through
#   66      stall: no new output for STALL_SECONDS, child killed
#   67      ceiling: total run exceeded CEILING_SECONDS, child killed
#
# Each failure prints one GUARD line naming which one fired, so a stall and a
# ceiling never share a status code or a message.
#
# Design: the child writes to a temp file; the parent polls that file once a
# second, streams anything new to stdout, and treats "file has not grown" as
# the stall signal. No fifo, no `read -t`, so this behaves the same on macOS
# bash 3.2 as on Linux bash 5.

set -u

STALL_SECONDS="${STALL_SECONDS:-300}"
CEILING_SECONDS="${CEILING_SECONDS:-3600}"

if [ "$#" -lt 1 ]; then
  echo "GUARD: usage: stall_guard.sh <command> [args...]" >&2
  exit 64
fi

# Say the budgets up front, so a reader of a green log can see what the guard
# would have done without waiting for a failure to find out.
echo "GUARD: budgets stall=${STALL_SECONDS}s ceiling=${CEILING_SECONDS}s"

out="$(mktemp "${TMPDIR:-/tmp}/stallguard.XXXXXX")" || { echo "GUARD: mktemp failed" >&2; exit 65; }
: >"$out"

"$@" >"$out" 2>&1 &
child=$!

start=$(date +%s)
last_change=$start
offset=0
last_line="(no output yet)"

kill_child() {
  pkill -P "$child" 2>/dev/null
  kill "$child" 2>/dev/null
  sleep 1
  pkill -9 -P "$child" 2>/dev/null
  kill -9 "$child" 2>/dev/null
  wait "$child" 2>/dev/null
}

stream_new() {
  size=$(wc -c <"$out" | tr -d ' ')
  if [ "$size" -gt "$offset" ]; then
    tail -c +$((offset + 1)) "$out" | tail -n +1
    last_line=$(tail -c +$((offset + 1)) "$out" | tail -n 1 | cut -c1-200)
    offset=$size
    last_change=$(date +%s)
  fi
}

while :; do
  now=$(date +%s)
  stream_new
  if ! kill -0 "$child" 2>/dev/null; then
    break
  fi
  if [ $(( now - last_change )) -ge "$STALL_SECONDS" ]; then
    stream_new
    phase=""
    case "$last_line" in
      *"Xcode build"*|*"Running Xcode build"*) phase=" (last line was the Xcode build phase, a known long-silence phase)" ;;
    esac
    echo "GUARD: stall - no output for ${STALL_SECONDS}s, last line: ${last_line}${phase}" >&2
    kill_child
    echo "GUARD: stall - killed after ${STALL_SECONDS}s of silence" >&2
    rm -f "$out"
    exit 66
  fi
  if [ $(( now - start )) -ge "$CEILING_SECONDS" ]; then
    stream_new
    echo "GUARD: ceiling - total run reached ${CEILING_SECONDS}s, last line: ${last_line}" >&2
    kill_child
    echo "GUARD: ceiling - killed at the ${CEILING_SECONDS}s ceiling" >&2
    rm -f "$out"
    exit 67
  fi
  sleep 1
done

wait "$child"
rc=$?
stream_new
rm -f "$out"
exit "$rc"
