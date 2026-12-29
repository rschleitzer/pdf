#!/usr/bin/env bash
# book/examples/run.sh -- compile and run every program The pdf Book shows,
# and hold what it prints and the PDF it writes against what the books say.
# (The book is a set of three -- Installation, the User's Guide, the
# Developer's Guide --, and the examples of all three lie here, a
# directory for a chapter.)
#
#   book/examples/run.sh [--record] [directory ...]
#
#   SCALY      the tool the programs are built with (default: the `scaly`
#              on the PATH), as tests/run.sh takes it
#   PDFINFO    a program that reads a PDF and fails on one it cannot read
#              (default: `pdfinfo` of poppler, where it is on the PATH):
#              a second reader beside book/tools/pdfcheck.py. Without one
#              a line says so, and the files are held by the script alone.
#
# A directory holds the examples of one chapter; the number before its
# name puts the directories in the order of the chapters:
#
#   name.scaly     a program a chapter shows, whole or in parts. It is
#                  built with `scaly build` and run without arguments,
#                  with freed memory poisoned (SCALY_POISON=1, as the
#                  tests of the package run theirs), in a scratch
#                  directory that holds the files of ALL the directories
#                  side by side, the package as ./packages -- so a
#                  program that names the package's address takes this
#                  tree's and fetches nothing --, and the tests' data
#                  (tests/data: the fonts, the images) as ./data.
#   name.cmd       one command line, run there by the shell after the
#                  programs of its directory, with the tool as `scaly`
#                  on the PATH, the root of this repository in PDF_ROOT
#                  and python3 as it is. A line `# needs: git` or
#                  `# needs: python` in it: the command is SKIPPED by
#                  name where that is not there -- this tree as a git
#                  repository with a commit (an export of one is none),
#                  python3.
#   expected/      what the directory gave:
#     name.out       what name.scaly or name.cmd wrote to the standard
#                    output (and name.err: to the standard error; no
#                    file: nothing)
#     file.pdf.facts what book/tools/pdfcheck.py says of a PDF a program
#                    or a command wrote: that it is the file its table
#                    says, its length and the sum of its bytes, its
#                    pages, fonts, images, links. The package writes the
#                    same bytes for the same calls, so these are the same
#                    on every machine.
#
# A program must end with status 0. --record writes expected/ anew from
# what the programs give now: for looking at with a diff after the
# package changed, not for making a failure go away. A chapter made from
# a template takes its listings from here (book/tools/build.py): after
# --record, build the chapters again.
#
# Needs the tool and, for the facts of a PDF, python3: without python3
# the PDFs are only looked at for their first bytes, and a line says so.

HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
RECORD=
if [ "${1:-}" = "--record" ]; then RECORD=1; shift; fi

SCALY="${SCALY:-$(command -v scaly 2> /dev/null)}"
if [ -z "$SCALY" ] || ! command -v "$SCALY" > /dev/null 2>&1; then
  echo "examples: no scaly on the PATH: install Scaly (https://scaly.io) or set SCALY" >&2; exit 2
fi
SCALY="$(command -v "$SCALY")"
case "$SCALY" in /*) ;; *) SCALY="$PWD/$SCALY" ;; esac
PYTHON="$(command -v python3 2> /dev/null)"
[ -n "$PYTHON" ] || echo "examples: no python3 -- a PDF is looked at for its first bytes only, its facts are not held"
PDFINFO="${PDFINFO:-$(command -v pdfinfo 2> /dev/null)}"
[ -n "$PDFINFO" ] || echo "examples: no pdfinfo -- no second reader, the PDFs are held by book/tools/pdfcheck.py alone"

WORK="$(mktemp -d)"
trap 'chmod -R u+w "$WORK" 2> /dev/null; rm -rf "$WORK"' EXIT

# ---- what every program finds: the package, the data, the files of all chapters
BASE="$WORK/base"
mkdir "$BASE" "$WORK/bin"
ln -s "$SCALY" "$WORK/bin/scaly"
ln -s "$ROOT/packages" "$BASE/packages"
cp -R "$ROOT/tests/data" "$BASE/data"
for d in "$HERE"/[0-9][0-9]-*/; do
  for f in "$d"*; do
    [ -f "$f" ] || continue
    name="$(basename "$f")"
    if [ -e "$BASE/$name" ]; then echo "examples: FAIL -- two directories have a file $name: the files of all lie side by side"; exit 1; fi
    cp "$f" "$BASE/$name"
  done
done

if [ $# -gt 0 ]; then
  dirs=()
  for d in "$@"; do
    d="${d%/}"
    if [ ! -d "$HERE/$d" ]; then echo "examples: no directory $d" >&2; exit 2; fi
    dirs+=("$HERE/$d")
  done
else
  dirs=("$HERE"/[0-9][0-9]-*)
fi

pass=0; fail=0; skip=0; failures=()

# held <directory> <name> <file with what was given> <ending>
held() {
  local want="$1/expected/$2.$4"
  if [ -n "$RECORD" ]; then
    mkdir -p "$1/expected"
    if [ -s "$3" ] || [ "$4" != err ]; then cp "$3" "$want"; else rm -f "$want"; fi
    return 0
  fi
  if [ -f "$want" ]; then cmp -s "$3" "$want"; else [ ! -s "$3" ] && [ "$4" = err ]; fi
}

# the PDFs that lie there, each with the sum of its bytes
lying() { ( cd "$BASE" && for p in *.pdf; do [ -f "$p" ] && echo "$p $(cksum < "$p")"; done ); }

# pdfs <directory> <name>: the PDFs written or changed since `lying > before`
pdfs() {
  local f
  lying > "$WORK/after"
  for f in $(grep -v -x -F -f "$WORK/before" "$WORK/after" | cut -d' ' -f1); do
    if [ "$(head -c 5 "$BASE/$f")" != "%PDF-" ]; then failures+=("$2: $f is no PDF"); return 1; fi
    if [ -n "$PDFINFO" ] && ! "$PDFINFO" "$BASE/$f" > /dev/null 2> "$WORK/info.err"; then
      failures+=("$2: $f is not read by $(basename "$PDFINFO"): $(head -1 "$WORK/info.err")"); return 1
    fi
    if [ -n "$PDFINFO" ] && [ -s "$WORK/info.err" ]; then
      failures+=("$2: $(basename "$PDFINFO") says of $f: $(head -1 "$WORK/info.err")"); return 1
    fi
    [ -n "$PYTHON" ] || continue
    if ! "$PYTHON" -I "$ROOT/book/tools/pdfcheck.py" "$BASE/$f" > "$WORK/facts" 2>&1; then
      failures+=("$2: $(head -1 "$WORK/facts")"); return 1
    fi
    if ! held "$1" "$f" "$WORK/facts" facts; then
      failures+=("$2: $f is not the file the book describes: $(diff "$1/expected/$f.facts" "$WORK/facts" 2> /dev/null | sed -n 2p)"); return 1
    fi
  done
  return 0
}

for dir in "${dirs[@]}"; do
  for f in "$dir"/*.scaly "$dir"/*.cmd; do
    [ -f "$f" ] || continue
    file="$(basename "$f")"
    name="${file%.*}"
    shown="$(basename "$dir")/$file"
    lying > "$WORK/before"
    case "$file" in
      *.scaly)
        if ! ( cd "$BASE" && "$SCALY" build "$file" -o "$name" ) > "$WORK/build.log" 2>&1; then
          fail=$((fail+1)); failures+=("$shown does not compile: $(grep -m1 -i error "$WORK/build.log")"); continue
        fi
        ( cd "$BASE" && SCALY_POISON=1 "./$name" ) > "$WORK/out" 2> "$WORK/err"; rc=$?
        ;;
      *.cmd)
        needs="$(sed -n 's/^# needs: *//p' "$f" | tr '\n' ' ')"
        lack=""
        for need in $needs; do
          case "$need" in
            git) git -C "$ROOT" rev-parse --verify --quiet HEAD:packages/pdf > /dev/null 2>&1 || lack="$lack no git repository with the package committed;" ;;
            python) [ -n "$PYTHON" ] || lack="$lack no python3;" ;;
            *) lack="$lack an unknown need \"$need\";" ;;
          esac
        done
        if [ -n "$lack" ]; then skip=$((skip+1)); echo "SKIP $shown ($(echo "$lack" | sed 's/^ //; s/;$//'))"; continue; fi
        ( cd "$BASE" && PATH="$WORK/bin:$PATH" PDF_ROOT="$ROOT" sh "$file" ) > "$WORK/out" 2> "$WORK/err"; rc=$?
        ;;
    esac
    if [ "$rc" != 0 ]; then
      fail=$((fail+1)); failures+=("$shown ends with status $rc: $(head -1 "$WORK/err")"); continue
    fi
    ok=1
    held "$dir" "$name" "$WORK/out" out || { ok=; failures+=("$shown: what it prints is not what the book shows: $(diff "$dir/expected/$name.out" "$WORK/out" 2> /dev/null | sed -n 2p)"); }
    held "$dir" "$name" "$WORK/err" err || { ok=; failures+=("$shown: it says on the standard error: $(head -1 "$WORK/err")"); }
    pdfs "$dir" "$shown" || ok=
    if [ -n "$ok" ]; then pass=$((pass+1)); else fail=$((fail+1)); fi
  done
done

if [ -n "$RECORD" ]; then echo "examples: recorded -- $pass programs and commands; build the chapters again (book/tools/build.py)"; fi
echo "examples: $pass PASS, $fail FAIL, $skip SKIP"
for x in "${failures[@]+"${failures[@]}"}"; do echo "  $x"; done
[ "$fail" = 0 ]
