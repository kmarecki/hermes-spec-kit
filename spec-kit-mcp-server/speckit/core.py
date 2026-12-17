"""Shared constants, paths, time, git and JSON helpers."""

import datetime
import json
import re
import subprocess
from pathlib import Path



SPECS_DIR = Path("specs")

LEGACY_STATE_FILE = SPECS_DIR / ".spec-kit" / "state.json"

PHASES = {
    0: {"name": "constitution", "artifacts": ["constitution.md"]},
    1: {"name": "specify",      "artifacts": ["spec.md"]},
    2: {"name": "plan",         "artifacts": ["plan.md"]},
    3: {"name": "tasks",        "artifacts": ["tasks.md"]},
    4: {"name": "implement",    "artifacts": []},
    5: {"name": "test",         "artifacts": ["bugs.md"]},
    6: {"name": "close",        "artifacts": ["close.md"]},
}

# Artifact required ON DISK before a feature may stand in the given phase.
PREREQUISITES = {
    2: ["spec.md"],
    3: ["spec.md", "plan.md"],
    4: ["spec.md", "plan.md", "tasks.md"],
    5: ["tasks.md"],
    6: ["tasks.md"],
}

CLOSE_DOCS = ("close.md", "implementation-summary.md")

FINAL_REVIEW = "review-final.md"

ACCEPTANCE = "acceptance.md"

FREEZE_FILE = "evidence/acceptance-freeze.json"

AC_LEVELS = ("unit", "integration", "component", "e2e", "command", "probe", "manual")

AC_TEST_LEVELS = ("unit", "integration", "component", "e2e")   # proven by a test result file

AC_REASON_LEVELS = ("e2e", "manual")                           # need a written reason in spec.md

TRACKED_ARTIFACTS = [
    "spec.md", "clarify.md", "plan.md", "research.md", "data-model.md",
    "quickstart.md", "tasks.md", "bugs.md", "decisions.md", "history.md",
    ACCEPTANCE, FINAL_REVIEW, "close.md", "implementation-summary.md", "change-record.md",
]

SIZES = ("S", "M", "L")

VERDICTS = ("READY", "READY-WITH-FOLLOWUPS", "AWAITING-OWNER", "NOT READY")

PASSING_VERDICTS = ("READY", "READY-WITH-FOLLOWUPS")

ADR_DIR_CANDIDATES = ("docs/adr", "docs/decisions", "doc/adr", "adr", "docs/architecture/decisions")

BUG_STATUSES = {"open", "in-progress", "claimed", "verified", "superseded"}

LEGACY_BUG_STATUSES = {"resolved": "claimed", "fixed": "claimed"}

VERIFIED_BY_RE = re.compile(r"^(user|ci:\S+|review:\S+)$")

_BUG_HEADER_RE = re.compile(r"^### (BUG-(\d+)):", re.M)

# "- [X] T001 …" (template) and "- T001 [X] …" (id first) are both task lines.
_TASK_RE = re.compile(r"^- (?:\[(?P<pre>[ xX])\] )?(?P<id>(?:T|BF-?)(?P<num>\d+))\b(?: \[(?P<post>[ xX])\])?", re.M)

# A blocked task (references/skills/spec-kit-implement.md, Blocked tasks): one tag on the task's own line.
_BLOCKED_RE = re.compile(r"\[BLOCKED:\s*(BUG-\d+|D-\d+|env)\]")
_BLOCKED_ANY_RE = re.compile(r"\[BLOCKED\b", re.I)   # any spelling: what is not the one grammar is a lint error
_INLINE_CODE_RE = re.compile(r"`[^`\n]*`")

_IMPLEMENTED_BY_RE = re.compile(r"^\*\*Implemented-by\*\*:\s*(.+)$", re.M)

_REVIEW_LABEL_RE = re.compile(r"^## Round \d+\b[^\n]*\breview:([\w.-]+)", re.M)

_HISTORY_ENTRY_RE = re.compile(r"^## \[?([0-9T:\-+.Z]+)\]? *\| *(.*)$", re.M)

_SIZE_RE = re.compile(r"^\*\*Size(?::\*\*|\*\*:)[ \t]*([SML])\b", re.M)

_HISTORY_RE = re.compile(r"^\*\*History(?::\*\*|\*\*:)[ \t]*(on|off)\b", re.M | re.I)

_RIGOR_RE = re.compile(r"^\*\*Rigor(?::\*\*|\*\*:)[ \t]*(mvp|standard|regulated|lean|strict)\b", re.M | re.I)

_TEST_AFTER_RE = re.compile(r"^>?\s*\*\*TDD\*\*:\s*(test-after|Bypassed)", re.M | re.I)

# A value on the same line that is not a placeholder: the header keys fail closed — an empty,
# bracketed or "pending" value is the same as no line.
_NOT_A_VALUE = r"(?!\[|<|[—-](?![ \t]*pr:)|(?:pending|n/?a|tbd|todo)\b|none\b(?![ \t]+[^\s—-]+[ \t]*—[ \t]*(?:[\"“'«]|pr:)))"

_APPROVED_BY_RE = re.compile(r"^\*\*Approved-by(?::\*\*|\*\*:)[ \t]*" + _NOT_A_VALUE + r"\S", re.M | re.I)

_TESTS_BY_RE = re.compile(r"^\*\*Tests-by(?::\*\*|\*\*:)[ \t]*" + _NOT_A_VALUE + r"(\S.*)$", re.M | re.I)

_ORACLE_RE = re.compile(r"\boutput:\s*`?[\w./-]|\bci:\s*`?[\w#]|\bprobe:\s*`?[\w./-]|\buser:\s*[\"“'«]", re.I)

RIGOR_LEVELS = ("mvp", "standard", "regulated")

RIGOR_ALIASES = {"lean": "mvp", "strict": "regulated"}   # the names before the profiles; still read

# references/rigor.md: size × rigor → process level (P1 light · P2 normal · P3 full)
PROCESS_LEVEL = {"S": {"mvp": 1, "standard": 1, "regulated": 2}, "M": {"mvp": 1, "standard": 2, "regulated": 2}, "L": {"mvp": 2, "standard": 3, "regulated": 3}}

REVIEW_LINE_CAP = {1: 30, 2: 80, 3: 150}

ARCHIVE_WARN_BYTES = 40_000

_EPIC_RE = re.compile(r"^\*\*Epic(?::\*\*|\*\*:)[ \t]*([A-Za-z0-9][\w.-]*)", re.M)

_MODULES_RE = re.compile(r"^\*\*Modules\*\*:\s*(.+)$", re.M)

_SECURITY_RE = re.compile(r"^\*\*Security(?::\*\*|\*\*:)[ \t]*(none|low|medium|high)\b", re.M | re.I)

_FINDING_ROW_RE = re.compile(r"^\|\s*[`*]*(Q\d+)[`*]*\s*\|\s*[`*]*(CRITICAL|HIGH|MEDIUM)[`*]*\s*\|.*$", re.M | re.I)

_ROUND_RE = re.compile(r"^## Round (\d+)\b[^\n]*$", re.M)

_VERDICT_RE = re.compile(r"\*\*Verdict\*\*:[ \t]*(READY-WITH-FOLLOWUPS|AWAITING-OWNER|NOT READY|READY(?!-))\b(?![ \t]*\|[ \t]*(?:READY|AWAITING|NOT READY))")

_REVIEWED_COMMIT_RE = re.compile(r"\*\*Reviewed-commit\*\*:\s*([0-9a-f]{7,40})\b")

# spec.md: "- **AC-003** (FR-002) Given … When … Then … — Verify: integration"
_AC_LINE_RE = re.compile(r"^.*\*\*AC-(\d{3})\*\*.*$", re.M)

_AC_VERIFY_RE = re.compile(r"Verify:\s*`?([a-z0-9]+)`?(?:\s*\(([^)]*)\))?", re.I)

# a test name carries the AC id: "AC-003 …", "AC003_…", "test_ac003_…"
_AC_IN_NAME_RE = re.compile(r"(?<![A-Za-z0-9])AC[-_]?(\d{3})(?!\d)", re.I)

_AC_TAG_RE = re.compile(r"\[AC-(\d{3})\]")

_ACC_RESULT_RE = re.compile(r"\*\*Result\*\*:[ \t]*(PASS|FAIL|STOPPED)\b(?![ \t]*\|[ \t]*(?:PASS|FAIL|STOPPED))")

_ACC_COMMIT_RE = re.compile(r"\*\*Commit\*\*:\s*([0-9a-f]{7,40})\b")

_PATH_TOKEN_RE = re.compile(r"[\w@.\-/]+/[\w@.\-]+\.[A-Za-z0-9]{1,6}")


def _now():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()


def _feature_dir(feature):
    return SPECS_DIR / feature


def _git(*args):
    """Run git in the project root; (returncode, stdout). (-1, '') when git is unavailable."""
    try:
        r = subprocess.run(["git", "-c", "core.quotepath=false", *args], capture_output=True, text=True, check=False)
        return r.returncode, r.stdout
    except OSError:
        return -1, ""


def _json(obj):
    return json.dumps(obj, ensure_ascii=False)


def _not_found(feature):
    available = sorted(d.name for d in SPECS_DIR.iterdir() if d.is_dir() and not d.name.startswith(".")) if SPECS_DIR.is_dir() else []
    return _json({"error": f"Feature '{feature}' not found", "available_features": available})
