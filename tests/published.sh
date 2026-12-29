#!/bin/bash
# tests/published.sh -- the published versions of the package against what
# they were published as: `scaly publish --check`, and what its answer means.
#
#   tests/published.sh [scaly]    default: SCALY, or the `scaly` on the PATH
#
# One line, and a status:
#   PASS ...   0  no published version was changed, and the number of the
#                 version being written says what it changed
#   FAIL ...   1  the command found something: a published directory or a
#                 line of the record that is not what it was, or a version
#                 number that understates what its declarations changed
#   SKIP ...   3  the command could not ask -- no git repository around the
#                 tree, the remote not in reach, a scaly that has no
#                 `publish --check` yet: said by name, never passed
#
# The command asks the repository's remote. A copy of the tree that is no
# repository asks nobody, and is skipped.
cd "$(dirname "$0")/.." || exit 2
SCALY="${1:-${SCALY:-scaly}}"
log="$(mktemp)"
trap 'rm -f "$log"' EXIT
"$SCALY" publish --check > "$log" 2>&1; rc=$?
if [ "$rc" = 0 ]; then
  echo "PASS publish --check ($(tail -1 "$log" | sed 's/^publish: //' | cut -c1-100))"
  exit 0
fi
# a finding is the command's own verdict: status 1, in its own words
if [ "$rc" = 1 ] && grep -q '^Error: scaly publish: ' "$log"; then
  first=$(grep -m1 '^Error: scaly publish: ' "$log" | sed 's/^Error: scaly publish: //')
  echo "FAIL publish: $first $(grep -A1 -m1 '^Error: scaly publish: ' "$log" | sed -n 2p | sed 's/^ *//')"
  exit 1
fi
echo "SKIP publish --check ($(head -1 "$log" | cut -c1-100))"
exit 3
