#!/usr/bin/env bash
# spec-kit-capture.sh — run one command for a feature and write its evidence file (references/evidence.md).
# Usage: spec-kit-capture.sh <feature> <name> -- '<command>'   → specs/<feature>/evidence/<name>.txt
set -u
usage() { sed -n '2,3p' "$0" >&2; exit 2; }
[ $# -eq 4 ] && [ "$3" = "--" ] || usage
feature="$1"; name="$2"; cmd="$4"
valid() { case "$1" in ""|.|..|-*|*/*) return 1 ;; esac; return 0; }
valid "$feature" || { echo "refused: '$feature' is not a feature id" >&2; exit 2; }
valid "$name" || { echo "refused: '$name' is not an evidence name" >&2; exit 2; }
case "$name" in *.txt) ;; *) name="$name.txt" ;; esac

# the root: the nearest parent holding specs/<feature>/, then the git top level
root=""; d="$PWD"
while :; do
  if [ -d "$d/specs/$feature" ]; then root="$d"; break; fi
  [ "$d" = "/" ] && break
  d="$(dirname "$d")"
done
if [ -z "$root" ]; then
  top="$(git rev-parse --show-toplevel 2>/dev/null || true)"
  [ -n "$top" ] && [ -d "$top/specs/$feature" ] && root="$top"
fi
[ -n "$root" ] || { echo "refused: specs/$feature does not exist" >&2; exit 2; }
dir="$root/specs/$feature/evidence"; out="$dir/$name"
mkdir -p "$dir" || exit 2

# a stub first: a run killed before it ends leaves this, never an earlier result
printf 'RESULT: FAIL\n$ %s\ninterrupted — the run did not finish\n' "$cmd" > "$out" || exit 2
raw="$(mktemp)"; tmp="$(mktemp)"
trap 'rm -f "$raw" "$tmp"' EXIT

started="$(date -u +%Y-%m-%dT%H:%M:%SZ)"; t0="$(date +%s)"
bash -o pipefail -c "$cmd" </dev/null >"$raw" 2>&1
code=$?
took=$(( $(date +%s) - t0 ))

if git -C "$root" rev-parse --git-dir >/dev/null 2>&1; then
  sha="$(git -C "$root" rev-parse --short HEAD 2>/dev/null || true)"
  if [ -z "$sha" ]; then
    commit="no commit"
  else
    n="$(git -C "$root" status --porcelain --untracked-files=all -- . ":(exclude)specs/$feature" 2>/dev/null | wc -l | tr -d ' ')"
    commit="$sha"
    [ "${n:-0}" -gt 0 ] && commit="$sha + $n uncommitted path$([ "$n" -gt 1 ] && echo s)"
  fi
else
  commit="no git"
fi
exitline="exit: $code"
[ "$code" -eq 126 ] || [ "$code" -eq 127 ] && exitline="$exitline (the command could not run)"
result="FAIL"; [ "$code" -eq 0 ] && result="PASS"

{
  printf 'RESULT: %s\n$ %s\n%s · commit: %s · started: %s · took: %ss\n---\n' "$result" "$cmd" "$exitline" "$commit" "$started" "$took"
  if command -v python3 >/dev/null 2>&1; then
    python3 -I - "$raw" <<'PYEOF'
import re, sys
# lint's failure pattern (speckit/lint.py _FAIL_SIGNAL_RE) — a middle line it matches is kept; test_workflow keeps the two equal
FAIL = re.compile(r'(?i:[1-9]\d*\s+(?:failed|failing|failures?|errors?)\b|\b(?:failures?|errors?|failed)\s*[:=]\s*[1-9]|\bfailed\b|\bnot ok\b)|\bFAIL(?:ED|URES?)?\b|\b(?:TS|CS)\d{4}\b|\berror E\d+|\w+(?:Error|Exception)\b|\bpanicked\b|[✗✘×]|\bHTTP(?:/[\d.]+)? [45]\d\d\b|\bexit(?: code| status)?[ =:]+[1-9]\d*\b|(?i:\bfails? (?:at|to) compile|does not compile|compil\w+ (?:error|fail))')
BUDGET, HEAD, TAIL, WIDTH = 16000, 40, 80, 400
text = open(sys.argv[1], "rb").read().decode("utf-8", "replace").replace("\x00", "")
text = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[@-Z\\-_]", "", text)
lines = [next((p for p in reversed(l.split("\r")) if p), "") for l in text.split("\n")]
if lines and lines[-1] == "":
    lines.pop()
size = lambda ls: sum(len(x.encode()) + 1 for x in ls)
if size(lines) > BUDGET:
    lines = [l if len(l) <= WIDTH else l[:WIDTH] + " …" for l in lines]
if size(lines) > BUDGET:
    head, middle, tail = lines[:HEAD], lines[HEAD:-TAIL] if len(lines) > HEAD + TAIL else [], lines[-TAIL:] if len(lines) > HEAD else lines[HEAD:]
    keep, used = [], 0
    for i, l in enumerate(middle):
        if FAIL.search(l) and used + len(l.encode()) + 1 <= BUDGET // 2:
            keep.append((i, l)); used += len(l.encode()) + 1
    out, last = list(head), -1
    for i, l in keep + [(len(middle), None)]:
        if i - last - 1 > 0:
            out.append(f"[… {i - last - 1} lines left out …]")
        if l is not None:
            out.append(l)
        last = i
    out += tail
    dropped = 0
    while size(out) > BUDGET and len(out) > 2:
        out.pop(len(out) // 2); dropped += 1
    if dropped:
        out.insert(len(out) // 2, f"[… {dropped} more lines left out …]")
    lines = out
sys.stdout.write("".join(l + "\n" for l in lines))
PYEOF
  else
    tail -c 16000 "$raw"
  fi
} > "$tmp" && cat "$tmp" > "$out"
echo "RESULT: $result — specs/$feature/evidence/$name"
