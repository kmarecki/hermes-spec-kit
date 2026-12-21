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
raw="$(mktemp)"; body="$(mktemp)"; part="$dir/.$name.part"
rm -f "$part"
trap 'rm -f "$raw" "$body" "$part"' EXIT

started="$(date -u +%Y-%m-%dT%H:%M:%SZ)"; t0="$(date +%s)"
bash -o pipefail -c "$cmd" </dev/null >"$raw" 2>&1
code=$?
took=$(( $(date +%s) - t0 ))

if git -C "$root" rev-parse --git-dir >/dev/null 2>&1; then
  sha="$(git -C "$root" rev-parse --short HEAD 2>/dev/null || true)"
  if [ -z "$sha" ]; then
    commit="no commit"
  else
    n="$(git -C "$root" status --porcelain --untracked-files=all -- ':/' ":(exclude)specs/$feature" 2>/dev/null | wc -l | tr -d ' ')"
    commit="$sha"
    [ "${n:-0}" -gt 0 ] && commit="$sha + $n uncommitted path$([ "$n" -gt 1 ] && echo s)"
  fi
else
  commit="no git"
fi
exitline="exit: $code"
[ "$code" -eq 126 ] || [ "$code" -eq 127 ] && exitline="$exitline (the command could not run)"
result="FAIL"; [ "$code" -eq 0 ] && result="PASS"

# the output: cut by python3 when it is there and works, else by the shell (no failure lines kept from the middle)
trim_in_shell() {
  total="$(wc -l < "$raw" | tr -d ' ')"
  clean() { tr -d '\000\r' | sed "s/$(printf '\033')\[[0-9;?]*[ -\/]*[@-~]//g" | cut -c1-400; }
  if [ "$(wc -c < "$raw" | tr -d ' ')" -le 16000 ] || [ "$total" -le 120 ]; then
    clean < "$raw"
  else
    head -n 40 "$raw" | clean
    echo "[… $(( total > 120 ? total - 120 : 0 )) lines left out … — python3 not available: no failure lines kept from the middle]"
    tail -n 80 "$raw" | clean
  fi
}
ok=1
if command -v python3 >/dev/null 2>&1; then
  python3 -I - "$raw" > "$body" 2>/dev/null <<'PYEOF'
import re, sys
# lint's failure pattern (speckit/lint.py _FAIL_SIGNAL_RE) — a middle line it matches is kept; test_workflow keeps the two equal
FAIL = re.compile(r'(?i:[1-9]\d*\s+(?:failed|failing|failures?|errors?)\b|\b(?:failures?|errors?|failed)\s*[:=]\s*[1-9]|\bfailed\b|\bnot ok\b)|\bFAIL(?:ED|URES?)?\b|\b(?:TS|CS)\d{4}\b|\berror E\d+|\w+(?:Error|Exception)\b|\bpanicked\b|[✗✘×]|\bHTTP(?:/[\d.]+)? [45]\d\d\b|\bexit(?: code| status)?[ =:]+[1-9]\d*\b|(?i:\bfails? (?:at|to) compile|does not compile|compil\w+ (?:error|fail))')
BUDGET, WIDTH = 16000, 400
text = open(sys.argv[1], "rb").read().decode("utf-8", "replace").replace("\x00", "")
text = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[@-Z\\-_]", "", text)
lines = [next((p for p in reversed(l.split("\r")) if p), "") for l in text.split("\n")]
if lines and lines[-1] == "":
    lines.pop()
size = lambda ls: sum(len(x.encode()) + 1 for x in ls)
if size(lines) > BUDGET:
    lines = [l if len(l) <= WIDTH else l[:WIDTH] + " …" for l in lines]
if size(lines) > BUDGET:
    n = len(lines)

    def render(keep):
        out, last = [], -1
        for i in sorted(keep):
            if i - last > 1:
                out.append(f"[… {i - last - 1} lines left out …]")
            out.append(lines[i]); last = i
        if n - 1 - last > 0:
            out.append(f"[… {n - 1 - last} lines left out …]")
        return out
    # the failure lines first (up to half the budget), then as much of the start and the end as fits
    fails, used = set(), 0
    for i in range(n):
        cost = len(lines[i].encode()) + 32
        if FAIL.search(lines[i]) and used + cost <= BUDGET // 2:
            fails.add(i); used += cost
    head, tail = 40, 80
    while True:
        out = render(fails | set(range(min(head, n))) | set(range(max(0, n - tail), n)))
        if size(out) <= BUDGET or (head <= 1 and tail <= 1):
            break
        head, tail = max(1, head * 3 // 4), max(1, tail * 3 // 4)
    lines = out
sys.stdout.write("".join(l + "\n" for l in lines))
PYEOF
  [ $? -eq 0 ] || ok=0
else
  ok=0
fi
[ "$ok" -eq 1 ] || trim_in_shell > "$body"
# the finished file replaces the stub by a rename, so a reader sees the stub or the whole file
if printf 'RESULT: %s\n$ %s\n%s · commit: %s · started: %s · took: %ss\n---\n' "$result" "$cmd" "$exitline" "$commit" "$started" "$took" > "$part" \
   && cat "$body" >> "$part" && mv -f "$part" "$out"; then
  :
else
  echo "RESULT: FAIL — specs/$feature/evidence/$name could not be written (the interrupted stub stays)" >&2
  exit 1
fi
echo "RESULT: $result — specs/$feature/evidence/$name"
