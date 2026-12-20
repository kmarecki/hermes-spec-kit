"""diff_scan: the mechanical merge-readiness scan. The range is resolved once; each check takes
the ScanContext and returns its findings ({check, severity, file, msg}); CHECKS is the registry —
a new check is a new function added to it."""

import re
from pathlib import Path

from .artifacts import _apply_waivers, _parse_acs, _waivers
from .core import _feature_dir, _git, _now
from .gitstate import _matching
from .review import _check_findings
from .settings import _conventions, _keys, _rigor, _security_of


# Added lines matching these are reported by diff_scan. Kept to high-signal patterns: every
# hit is something a reviewer must look at, not a style opinion.
_SCAN_LINE_PATTERNS = [
    ("conflict-marker", "error", re.compile(r"^(<{7}|>{7}|={7})( |$)")),
    ("private-key", "error", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("secret-assignment", "warning", re.compile(r"(?i)\b(password|pwd|secret|api[_-]?key|accountkey|client[_-]?secret)\s*[=:]\s*['\"]?[^\s'\";{}<>$]{8,}")),
    ("aws-access-key", "error", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("focused-test", "error", re.compile(r"\b(fdescribe|fit|describe\.only|it\.only|test\.only)\s*\(")),
    ("skipped-test", "warning", re.compile(
        r"\b(?:xit|xdescribe|xtest|(?:it|test|describe|context)\.(?:skip|todo|fixme)\b)|@pytest\.mark\.(?:skip|skipif|xfail)\b|@unittest\.skip|\bpytest\.skip\(|\bskipTest\("
        r"|@(?:Ignore|Disabled)\b|\[(?:Ignore|Skip)\b|\bSkip\s*=\s*\"|\bt\.Skip(?:f|Now)?\(|#\[ignore\b|\benabled\s*=\s*false|\bAssert\.Ignore\(")),
    ("debugger", "warning", re.compile(r"^\s*debugger;?\s*$")),
    ("todo", "warning", re.compile(r"\b(TODO|FIXME|HACK|XXX)\b")),
]

_SCAN_FORBIDDEN_FILES = re.compile(r"(?i)\.(pfx|p12|pem|key|keystore|jks|bacpac)$|(^|/)\.env(\.(?!(?:example|sample|template|dist)$)[^/]*)?$")

_SCAN_LARGE_BYTES = 1_000_000

_TEST_PATH_RE = re.compile(r"(^|/)(tests?|Tests?|__tests__|e2e|cypress|spec)/|[._-](test|spec|cy|e2e)\.[A-Za-z]+$|(^|/)tests?(_[^/]+)?\.[A-Za-z]+$|[a-z0-9]Tests?\.[A-Za-z]+$")

_SOURCE_EXT_RE = re.compile(r"\.(py|js|jsx|mjs|cjs|ts|tsx|cs|fs|vb|go|rs|java|kt|kts|scala|rb|php|swift|m|mm|c|cc|cpp|h|hpp|dart|ex|exs|lua|sh|feature)$", re.I)

_TEST_DEF_RE = re.compile(r"^\s*(?:(?:async\s+)?def test_\w+|(?:it|test)(?:\.\w+)*\s*\(|func (?:\(\w+ \*?\w+\) )?Test\w+\(|\bt\.Run\(|\[(?:Fact|Theory|Test|TestMethod|TestCase)\b|@(?:Test|ParameterizedTest)\b|#\[(?:\w+::)?(?:test|rstest)\b)")

# checks about the tests themselves: a warning for the reviewer, an error under rigor regulated
_TEST_INTEGRITY_CHECKS = ("skipped-test", "tests-removed", "test-file-deleted")


def _is_test_path(path):
    """A source file that holds tests (not a fixture, a README or a schema under a tests directory)."""
    return bool(_SOURCE_EXT_RE.search(path)) and bool(_TEST_PATH_RE.search(path)) and not re.match(r"(?i)docs?/", path)


def _removed_tests(diff):
    """Files where the diff removes more test definitions than it adds."""
    removed, added, current, prev = {}, {}, None, ""
    for line in diff.splitlines():
        if line.startswith("+++ ") and prev.startswith("--- "):
            current = line[6:] if line.startswith("+++ b/") else None   # /dev/null: the file is deleted
        elif current and line.startswith("-") and not line.startswith("--- ") and _TEST_DEF_RE.match(line[1:]):
            removed[current] = removed.get(current, 0) + 1
        elif current and line.startswith("+") and _TEST_DEF_RE.match(line[1:]):
            added[current] = added.get(current, 0) + 1
        prev = line
    return [{"check": "tests-removed", "severity": "warning", "file": path,
             "msg": f"{n - added.get(path, 0)} test(s) removed (−{n} / +{added.get(path, 0)}) — a removed test needs the owner's ruling in decisions.md"}
            for path, n in removed.items() if n > added.get(path, 0)]


def _resolve_range(feature, base):
    """(base label, start commit, trunk?) of the diff to scan — merge-base(base, HEAD)..HEAD, or on
    trunk the commits since the feature's spec commit. A dict {"error": …} when no base is found."""
    base = base or _conventions().get("branch_source") or "main"
    if "/" not in base and _git("rev-parse", "--verify", "--quiet", f"origin/{base}")[0] == 0:
        base = f"origin/{base}"  # the remote-tracking branch is what the PR merges into; a local one goes stale
    rc, mb = _git("merge-base", base, "HEAD")
    if rc != 0:
        return ({"error": f"cannot find merge-base of '{base}' and HEAD — fetch the base branch or pass base="})
    mb = mb.strip()
    _, head = _git("rev-parse", "HEAD")
    trunk = mb == head.strip() or _conventions().get("blocked_branches", "").lower() == "none"
    if trunk:
        # On the base itself (rigor mvp, trunk) merge-base..HEAD is empty. Scan from the
        # feature's first commit: its spec commit, else the last close of any feature, else HEAD~1.
        start = None
        for pattern in (f"spec(phase-1-3): {feature}", f"spec(phase-1): {feature}"):
            _, log = _git("log", "--fixed-strings", f"--grep={pattern}", "--format=%H")
            if log.strip():
                start = log.strip().splitlines()[-1]
                break
        if start is None:
            _, log = _git("log", "--fixed-strings", "--grep=spec(phase-6)", "-1", "--format=%H")
            start = log.strip() or None
        if start is None:
            _, prev = _git("rev-parse", "--verify", "--quiet", "HEAD~1")
            start = prev.strip() or mb
        if start == head.strip():  # the spec commit is HEAD: nothing after it yet
            _, prev = _git("rev-parse", "--verify", "--quiet", f"{start}~1")
            start = prev.strip() or start
        mb = start
        base = f"trunk since {start[:12]}"
    return base, mb, trunk


class ScanContext:
    """What every check may read: the feature, the resolved range, the changed files (code outside
    specs/) and the text of spec + plan + tasks."""

    def __init__(self, feature, base, mb, trunk):
        self.feature, self.fd = feature, _feature_dir(feature)
        self.base, self.mb, self.trunk, self.behind = base, mb, trunk, 0
        self.changed = self._changed()
        fd = self.fd
        self.planned_text = "".join((fd / a).read_text(errors="replace") for a in ("tasks.md", "plan.md", "spec.md") if (fd / a).exists())

    def _changed(self):
        """[(status, path)] of the range, renames off."""
        _, names = _git("diff", "--name-status", "--no-renames", f"{self.mb}..HEAD", "--", ".", ":(exclude)specs")
        changed = []
        for line in names.splitlines():
            parts = line.split("\t")
            if len(parts) == 2:
                changed.append((parts[0], parts[1]))
        return changed


def _check_merge_conflict(c):
    """Does the branch merge cleanly into its base."""
    findings = []
    base, trunk = c.base, c.trunk
    rc, out = (0, "") if trunk else _git("merge-tree", "--write-tree", "--name-only", "--no-messages", base, "HEAD")
    if rc == 1:
        conflicted = [l for l in out.splitlines()[1:] if l.strip()]
        findings.append({"check": "merge-conflict", "severity": "error", "file": None,
                         "msg": f"merging into {base} conflicts in {len(conflicted)} file(s): {conflicted[:10]}"})
    elif rc not in (0, 1):
        findings.append({"check": "merge-conflict", "severity": "warning", "file": None,
                         "msg": "git merge-tree --write-tree unavailable (git < 2.38) — check conflicts by hand"})
    return findings


def _check_behind_base(c):
    """Commits the branch is behind its base (sync_before_review); also recorded as c.behind."""
    findings = []
    base, trunk = c.base, c.trunk
    behind = 0
    if not trunk:
        rc_b, out_b = _git("rev-list", "--count", f"HEAD..{base}")
        behind = int(out_b.strip()) if rc_b == 0 and out_b.strip().isdigit() else 0
        sync = _keys()["sync_before_review"]
        if behind and sync != "none":
            findings.append({"check": "behind-base", "severity": "warning", "file": None,
                             "msg": f"{behind} commit(s) behind {base} — sync_before_review: {sync} it in before the review (implement tail); drift from the base is not a bug"})
    c.behind = behind
    return findings


def _check_files(c):
    """Forbidden and oversized files among the changed ones."""
    findings = []
    changed = c.changed
    _, moved = _git("diff", "--name-status", "-M", "--diff-filter=R", f"{c.mb}..HEAD", "--", ".", ":(exclude)specs")
    renamed = {parts[1] for line in moved.splitlines() if len(parts := line.split("\t")) == 3}   # a moved test file is not a deleted one
    for status, path in changed:
        if status == "D":
            if _is_test_path(path) and path not in renamed:
                findings.append({"check": "test-file-deleted", "severity": "warning", "file": path, "msg": "a test file is deleted — it needs the owner's ruling in decisions.md"})
            continue
        if _SCAN_FORBIDDEN_FILES.search(path):
            findings.append({"check": "forbidden-file", "severity": "error", "file": path, "msg": "certificate/key/backup/env file in the diff"})
        try:
            if Path(path).stat().st_size > _SCAN_LARGE_BYTES:
                findings.append({"check": "large-file", "severity": "warning", "file": path, "msg": f"{Path(path).stat().st_size // 1024} KB"})
        except OSError:
            pass
    return findings


def _check_added_lines(c):
    """Conflict markers, secrets, focused tests, debugger statements, TODOs on added lines."""
    # fixed prefixes and no external diff driver: the user's git config must not change what is read
    _, diff = _git("diff", "-U0", "--no-color", "--no-ext-diff", "--no-textconv", "--src-prefix=a/", "--dst-prefix=b/",
                   f"{c.mb}..HEAD", "--", ".", ":(exclude)specs")
    return _scan_added_lines(diff) + _removed_tests(diff)


def _scan_added_lines(diff):
    """The line-pattern findings of a unified diff (prefixes a/ and b/)."""
    findings = []
    current, lineno, prev = None, 0, ""
    for line in diff.splitlines():
        header = line.startswith("+++ ") and prev.startswith("--- ")   # an added "++ x" line is content
        prev = line
        if header:
            current = line[6:] if line.startswith("+++ b/") else None
            continue
        if line.startswith("@@"):
            m = re.search(r"\+(\d+)", line)
            lineno = int(m.group(1)) if m else 0
            continue
        if line.startswith("+") and current:
            text = line[1:]
            for check, sev, rx in _SCAN_LINE_PATTERNS:
                if check == "skipped-test" and not _is_test_path(current):
                    continue   # "[Skip to content]" in a page, t.Skip(1) in a query: only a test file skips tests
                if rx.search(text):
                    findings.append({"check": check, "severity": sev, "file": f"{current}:{lineno}", "msg": text.strip()[:120]})
            lineno += 1
    return findings


def _check_missed_triggers(c):
    """trigger_paths: what the diff touches against what the spec declared."""
    findings = []
    changed, fd, planned_text = c.changed, c.fd, c.planned_text
    triggers = _keys()["trigger_paths"]
    if triggers:
        # references/rigor.md trigger_paths: what the diff touches against what the spec declared
        live = [p for st, p in changed if st != "D"]
        sec = _security_of(fd)
        tasks_text = (fd / "tasks.md").read_text(errors="replace") if (fd / "tasks.md").exists() else ""
        declared = {
            "security": (sec is None or sec in ("medium", "high"), f"but spec.md says **Security**: {sec} — raise the level or have the owner rule on it"),
            "seam": ("[SEAM]" in tasks_text, "but no task carries [SEAM] — the seam needs a probe"),
            "ui": (any(a["level"] in ("manual", "e2e") for a in _parse_acs(fd)), "but no AC is verified `manual` or `e2e` — nobody walks the running UI"),
            "migration": (bool(re.search(r"roll-?\s?back|forward-only|one-way", planned_text, re.I)), "but spec / plan / tasks have no rollback line"),
        }
        for kind, globs in triggers.items():
            hits = _matching(live, globs)
            ok, why = declared[kind]
            if hits and not ok:
                findings.append({"check": "missed-trigger", "trigger": kind, "severity": "error" if _rigor(fd)[0] == "regulated" else "warning",
                                 "file": None, "files": hits[:20], "msg": f"{len(hits)} changed file(s) under the {kind} paths {why}"})
    return findings


def _checks_for_paths(fd, paths):
    """Project checks scoped with `paths=`: the ones the diff touches and nobody ran."""
    applicable = {name for name, chk in _keys()["checks"].items() if chk["paths"] and _matching(paths, chk["paths"])}
    return [{"check": "check-not-run" if "never run" in msg else "check-failed", "severity": "error" if level == "block" else "warning", "file": None, "msg": msg}
            for name, level, msg in _check_findings(fd, scoped_to=applicable) if name in applicable]


def _check_project_checks(c):
    """`checks:` with `paths=` — asked for when the diff touches their paths."""
    return _checks_for_paths(c.fd, [p for st, p in c.changed if st != "D"])


def _check_unplanned(c):
    """Changed files that spec, plan and tasks never name."""
    findings = []
    changed, planned_text = c.changed, c.planned_text
    unplanned = [p for st, p in changed if st != "D" and p not in planned_text and Path(p).name not in planned_text]
    if unplanned:
        findings.append({"check": "unplanned-change", "severity": "info", "file": None,
                         "msg": f"{len(unplanned)} changed file(s) not named in spec/plan/tasks — confirm each is in scope",
                         "files": unplanned[:50]})
    return findings


CHECKS = [
    _check_merge_conflict,
    _check_behind_base,
    _check_files,
    _check_added_lines,
    _check_missed_triggers,
    _check_project_checks,
    _check_unplanned,
]


# Every id a finding's "check" carries — a waiver names one of these. Conflicts, secrets and
# forbidden files are never waivable.
CHECK_IDS = tuple(name for name, _, _ in _SCAN_LINE_PATTERNS) + (
    "behind-base", "check-failed", "check-not-run", "forbidden-file", "large-file", "merge-conflict", "missed-trigger",
    "test-file-deleted", "tests-removed", "unplanned-change")
NOT_WAIVABLE = ("merge-conflict", "conflict-marker", "private-key", "aws-access-key", "secret-assignment", "forbidden-file")


def run_scan(feature, base=None):
    """The scan's result as a dict (the diff_scan tool returns it as JSON)."""
    resolved = _resolve_range(feature, base)
    if isinstance(resolved, dict):
        return resolved
    c = ScanContext(feature, *resolved)
    findings = [f for check in CHECKS for f in check(c)]
    if _rigor(c.fd)[0] == "regulated":
        for f in findings:
            if f["check"] in _TEST_INTEGRITY_CHECKS:
                f["severity"] = "error"
    _apply_waivers(findings, _waivers(c.fd), "check", NOT_WAIVABLE)
    errors = sum(f["severity"] == "error" for f in findings)
    return {"success": errors == 0, "base": c.base, "merge_base": c.mb[:12], "behind_base": c.behind, "files_changed": len(c.changed),
                  "errors": errors, "warnings": sum(f["severity"] == "warning" for f in findings),
                  "findings": findings, "scanned_at": _now()}
