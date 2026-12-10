#!/bin/bash
set -uo pipefail
repo=${1:-.}
cd "$repo" || exit 1
fail=0
for f in lib pubspec.yaml android ios; do [ -e "$f" ] || { echo "GUARD FAIL: missing $f"; fail=1; }; done
del=$(git diff --cached --name-status --diff-filter=D -- lib pubspec.yaml android ios 2>/dev/null | wc -l)
[ "$del" -eq 0 ] || { echo "GUARD FAIL: $del staged deletes in lib/pubspec/android/ios"; fail=1; }
cur=$(git ls-files | wc -l)
base=$(git ls-tree -r --name-only origin/main 2>/dev/null | wc -l)
if [ "$base" -gt 0 ] && [ "$cur" -lt $((base/2)) ]; then echo "GUARD FAIL: tree $cur files is under half of origin/main $base"; fail=1; fi
[ "$fail" -eq 0 ] && echo "GUARD OK ($cur files, origin/main $base)"
exit $fail
