#!/bin/bash
# tests/published-test.sh -- what tests/published.sh says, held in scratch
# repositories: a copy of this tree in which the version being written is
# published, and a clone of it that asks the copy as its remote. Nothing
# outside the scratch directory is asked or written.
#
#   tests/published-test.sh [scaly]
#
# Held, each by the first word of the line and the status:
#   nothing changed                          PASS  0
#   a body changed in a published version    FAIL  1
#   a next version whose number understates
#     a declaration that reads differently   FAIL  1
#   a next version with a body changed only  PASS  0
#   a copy that is no repository             SKIP  3
#
# One line: "published-test: PASS (5 answers)"; else FAIL, status 1, and a
# line for each answer that is another: what was said in place of what.
# SKIPS by name, status 3, without git; and for a scaly without `next`,
# which cannot make the two cases of a next version -- unless one of the
# three answers it could ask for is another: then that is the failure.
cd "$(dirname "$0")/.." || exit 2
SCALY="${1:-${SCALY:-scaly}}"
if ! command -v git > /dev/null 2>&1; then
  echo "published-test: SKIP (no git)"; exit 3
fi
version=$(ls packages/pdf | grep -v '^published$' | sort -t. -k1,1n -k2,2n -k3,3n | tail -1)
next="${version%.*}.$(( ${version##*.} + 1 ))"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
# (nothing tidies a scratch repository behind the test's back, and the clone
# is fetched, not copied file by file out of a store that may be changing)
g() { git -c user.name=test -c user.email=test@example.org -c gc.auto=0 -c maintenance.auto=false "$@"; }

mkdir "$TMP/plain" "$TMP/origin"
tar -cf - --exclude .git --exclude book/docbook . | tar -xf - -C "$TMP/plain"
tar -cf - --exclude .git --exclude book/docbook . | tar -xf - -C "$TMP/origin"
# (where the tree's version is published already, its line stands: the
# record names the directory's tree, which is the same in the copy)
( cd "$TMP/origin" && git init -q -b main . && g add -A && g commit -q -m tree \
  && { grep -q "^$version " packages/pdf/published \
       || { echo "$version $(git rev-parse HEAD) $(git rev-parse "HEAD:packages/pdf/$version")" >> packages/pdf/published \
            && g commit -q -am published; }; } ) > "$TMP/setup.log" 2>&1 \
  && g clone -q --no-local "$TMP/origin" "$TMP/clone" >> "$TMP/setup.log" 2>&1 \
  || { echo "published-test: FAIL (no scratch repository: $(tail -1 "$TMP/setup.log"))"; exit 1; }

wrong=()
# said <case> <word> <status> <directory>
said() {
  local line rc
  line=$("$4/tests/published.sh" "$SCALY" 2>&1); rc=$?
  if [ "${line%% *}" != "$2" ] || [ "$rc" != "$3" ]; then
    wrong+=("$1: '$line' status $rc, expected $2 and $3")
  fi
}
cd "$TMP/clone" || exit 2
said "nothing changed" PASS 0 "$TMP/clone"

sed -i.bak 's|/Producer (Scaly pdf)|/Producer (Scaly PDF)|' "packages/pdf/$version/pdf/Document.scaly"
rm -f "packages/pdf/$version/pdf/Document.scaly.bak"
g commit -q -am body
said "a body changed in a published version" FAIL 1 "$TMP/clone"
g reset -q --hard HEAD~1

if "$SCALY" next pdf "$next" > "$TMP/next.log" 2>&1; then
  sed -i.bak 's/procedure set_outline_open(mutable this, levels: int)/procedure set_outline_open(mutable this, depth: int)/; s/        outline_open := levels/        outline_open := depth/' "packages/pdf/$next/pdf/Document.scaly"
  if cmp -s "packages/pdf/$next/pdf/Document.scaly" "packages/pdf/$next/pdf/Document.scaly.bak"; then
    echo "published-test: FAIL (the declaration this test changes, set_outline_open's, reads differently now: change it here too)"; exit 1
  fi
  rm -f "packages/pdf/$next/pdf/Document.scaly.bak"
  g add -A; g commit -q -m "$next"
  said "a number that understates a changed declaration" FAIL 1 "$TMP/clone"
  g reset -q --hard HEAD~1
  "$SCALY" next pdf "$next" > "$TMP/next.log" 2>&1
  sed -i.bak 's|/Producer (Scaly pdf)|/Producer (Scaly PDF)|' "packages/pdf/$next/pdf/Document.scaly"
  rm -f "packages/pdf/$next/pdf/Document.scaly.bak"
  g add -A; g commit -q -m "$next body"
  said "a next version with a body changed only" PASS 0 "$TMP/clone"
else
  # two answers cannot be asked for; what was asked and is wrong is said
  no_next="this scaly has no \`next\`: $(head -1 "$TMP/next.log" | cut -c1-80)"
fi
said "a copy that is no repository" SKIP 3 "$TMP/plain"

if [ -n "${no_next:-}" ] && [ "${#wrong[@]}" = 0 ]; then
  echo "published-test: SKIP ($no_next)"; exit 3
fi

if [ "${#wrong[@]}" = 0 ]; then
  echo "published-test: PASS (5 answers)"
  exit 0
fi
echo "published-test: FAIL"
for x in "${wrong[@]}"; do echo "  $x"; done
exit 1
