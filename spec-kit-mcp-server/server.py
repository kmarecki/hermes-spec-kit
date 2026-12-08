#!/usr/bin/env python3
"""spec-kit MCP server — derive-and-enforce workflow service.

DESIGN (v3): the server keeps NO state of its own. Every call derives the
feature's phase and artifact status from the files under specs/<feature>/ at
that moment. A persisted state file (v2's specs/.spec-kit/state.json) proved
to be a second source of truth that drifted from the artifacts (30 of 34
features out of sync in one deployment) and collided on every merge. Files on
disk are the single source of truth; this server reads them and enforces.

What the server is for — the things an LLM agent does badly and a script does
perfectly:
  * phase derivation and prerequisite validation (advance_phase, get_feature_state)
  * sequential id allocation (next_id: BUG / T / BF)
  * artifact schema lint (lint_artifacts: bugs.md, tasks.md, history.md, spec.md ACs, acceptance.md, review-final.md)
  * the history-before-commit guard (history_guard)
  * real timestamps (timestamp)
  * a ten-line phase card to re-read after context compaction (get_next_actions)
  * the merge gate: the final review's verdict and freshness (close_feature) and a
    mechanical scan of the branch diff (diff_scan)
  * the size tier (S/M/L) read from spec.md, and ADR number allocation (next_id ADR)
  * acceptance criteria: the AC → test → result matrix from spec.md, tasks.md and JUnit/TRX
    results (acceptance_status), and the freeze of acceptance tests (acceptance_freeze)

Bug tracking stays file-based — bugs.md is the single source of truth and this
server never edits it; it only reads and lints.

Dependency: pip install "mcp<2"  (auto-installed by install.sh venv)
"""

import datetime
import hashlib
import json
import re
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

from mcp.server.fastmcp import FastMCP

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
_IMPLEMENTED_BY_RE = re.compile(r"^\*\*Implemented-by\*\*:\s*(.+)$", re.M)
_REVIEW_LABEL_RE = re.compile(r"^## Round \d+\b[^\n]*\breview:([\w.-]+)", re.M)
_HISTORY_ENTRY_RE = re.compile(r"^## \[?([0-9T:\-+.Z]+)\]? *\| *(.*)$", re.M)
_SIZE_RE = re.compile(r"^\*\*Size\*\*:\s*\[?([SML])\b", re.M)
_HISTORY_RE = re.compile(r"^\*\*History\*\*:\s*\[?(on|off)\b", re.M | re.I)
_RIGOR_RE = re.compile(r"^\*\*Rigor\*\*:\s*\[?(mvp|standard|regulated|lean|strict)\b", re.M | re.I)
_TEST_AFTER_RE = re.compile(r"^>?\s*\*\*TDD\*\*:\s*(test-after|Bypassed)", re.M | re.I)
_APPROVED_BY_RE = re.compile(r"^\*\*Approved-by\*\*:\s*(?!\[|pending\b)\S", re.M | re.I)
_ORACLE_RE = re.compile(r"\boutput:|\bci:|\buser\b|\bprobe:", re.I)
RIGOR_LEVELS = ("mvp", "standard", "regulated")
RIGOR_ALIASES = {"lean": "mvp", "strict": "regulated"}   # the names before the profiles; still read
# references/rigor.md: size × rigor → process level (P1 light · P2 normal · P3 full)
PROCESS_LEVEL = {"S": {"mvp": 1, "standard": 1, "regulated": 2}, "M": {"mvp": 1, "standard": 2, "regulated": 3}, "L": {"mvp": 2, "standard": 3, "regulated": 3}}
REVIEW_LINE_CAP = {1: 30, 2: 80, 3: 150}
ARCHIVE_WARN_BYTES = 40_000
_EPIC_RE = re.compile(r"^\*\*Epic\*\*:\s*\[?([A-Za-z0-9][\w.-]*)", re.M)
_MODULES_RE = re.compile(r"^\*\*Modules\*\*:\s*(.+)$", re.M)
_SECURITY_RE = re.compile(r"^\*\*Security\*\*:\s*\[?(none|low|medium|high)\b", re.M | re.I)
_FINDING_ROW_RE = re.compile(r"^\|\s*`?(Q\d+)`?\s*\|\s*(CRITICAL|HIGH|MEDIUM)\s*\|.*$", re.M)
_ROUND_RE = re.compile(r"^## Round (\d+)\b[^\n]*$", re.M)
_VERDICT_RE = re.compile(r"\*\*Verdict\*\*:\s*(READY-WITH-FOLLOWUPS|AWAITING-OWNER|NOT READY|READY)\b")
_REVIEWED_COMMIT_RE = re.compile(r"\*\*Reviewed-commit\*\*:\s*([0-9a-f]{7,40})\b")
# spec.md: "- **AC-003** (FR-002) Given … When … Then … — Verify: integration"
_AC_LINE_RE = re.compile(r"^.*\*\*AC-(\d{3})\*\*.*$", re.M)
_AC_VERIFY_RE = re.compile(r"Verify:\s*`?([a-z0-9]+)`?(?:\s*\(([^)]*)\))?", re.I)
# a test name carries the AC id: "AC-003 …", "AC003_…", "test_ac003_…"
_AC_IN_NAME_RE = re.compile(r"(?<![A-Za-z0-9])AC[-_]?(\d{3})(?!\d)", re.I)
_AC_TAG_RE = re.compile(r"\[AC-(\d{3})\]")
_ACC_RESULT_RE = re.compile(r"\*\*Result\*\*:\s*(PASS|FAIL|STOPPED)\b")
_ACC_COMMIT_RE = re.compile(r"\*\*Commit\*\*:\s*([0-9a-f]{7,40})\b")
_PATH_TOKEN_RE = re.compile(r"[\w@.\-/]+/[\w@.\-]+\.[A-Za-z0-9]{1,6}")


# ── Derivation ─────────────────────────────────────────────────────────────


def _now():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()


def _feature_dir(feature):
    return SPECS_DIR / feature


def _parse_bugs(text):
    """Return list of {id, num, status, raw_status, verified_by} from bugs.md text."""
    bugs = []
    headers = list(_BUG_HEADER_RE.finditer(text))
    for i, m in enumerate(headers):
        end = headers[i + 1].start() if i + 1 < len(headers) else len(text)
        body = text[m.end():end]
        # the Summary table may follow the last bug — cut at the separator
        body = body.split("\n---", 1)[0]
        sm = re.search(r"\*\*Status\*\*:\s*([A-Za-z-]*)", body)
        raw = (sm.group(1).strip().lower() if sm else "")
        status = LEGACY_BUG_STATUSES.get(raw, raw)
        vm = re.search(r"\*\*Verified-by\*\*:\s*([^\n]*)", body)
        verified_by = vm.group(1).strip() if vm else ""
        if verified_by.startswith("[") or verified_by in ("", "—", "-"):
            verified_by = ""
        bugs.append({"id": m.group(1), "num": int(m.group(2)), "status": status,
                     "raw_status": raw, "verified_by": verified_by})
    return bugs


def _task_mark(m):
    """The checkbox of a _TASK_RE match ('x', 'X', ' '), or None when the line has none."""
    return m.group("pre") if m.group("pre") is not None else m.group("post")


def _parse_tasks(text):
    tasks = []
    for m in _TASK_RE.finditer(text):
        mark = _task_mark(m)
        if mark is None:
            continue
        tasks.append({"id": m.group("id"), "done": mark in "xX",
                      "kind": "BF" if m.group("id").startswith("BF") else "T",
                      "num": int(m.group("num"))})
    return tasks


def _git(*args):
    """Run git in the project root; (returncode, stdout). (-1, '') when git is unavailable."""
    try:
        r = subprocess.run(["git", *args], capture_output=True, text=True, check=False)
        return r.returncode, r.stdout
    except OSError:
        return -1, ""


def _conventions():
    """key: value pairs from specs/git-conventions.md (branch_source, adr_dir, …). Empty when absent."""
    f = SPECS_DIR / "git-conventions.md"
    if not f.exists():
        return {}
    pairs = re.findall(r"^\s*([a-z_]+):\s*([^\s#]+)", f.read_text(errors="replace"), re.M)
    found = {}
    for k, v in pairs:  # first occurrence wins — the template's "Examples" block repeats keys
        found.setdefault(k, v)
    return found


def _adr_dir():
    """The project's ADR directory: git-conventions `adr_dir`, else the first existing candidate."""
    configured = _conventions().get("adr_dir")
    if configured:
        return Path(configured)
    for c in ADR_DIR_CANDIDATES:
        if Path(c).is_dir():
            return Path(c)
    return None


def _rigor_name(value):
    """mvp | standard | regulated from a written value; `lean` / `strict` are read as aliases.
    None when the value is neither."""
    v = (value or "").strip().lower()
    v = RIGOR_ALIASES.get(v, v)
    return v if v in RIGOR_LEVELS else None


def _project_rigor():
    """The project's rigor from git-conventions.md `rigor:`; absent or unknown → standard."""
    return _rigor_name(_conventions().get("rigor")) or "standard"


def _rigor(fd):
    """The feature's rigor (references/rigor.md): spec.md `**Rigor**:` override, else the project's
    `rigor:` (git-conventions.md), else standard. Returns (level, source)."""
    f = fd / "spec.md"
    m = _RIGOR_RE.search(f.read_text(errors="replace")) if f.exists() else None
    if m:
        return _rigor_name(m.group(1)), "spec override"
    return _project_rigor(), "project" if _conventions().get("rigor") else "default"


def _compliance(fd=None):
    """`baseline` or `none`. `compliance:` in git-conventions.md; rigor regulated — the project's,
    or the feature's own `**Rigor**:` — always carries baseline (references/rigor.md)."""
    if (_conventions().get("compliance") or "none").lower() == "baseline":
        return "baseline"
    if _project_rigor() == "regulated" or (fd is not None and _rigor(fd)[0] == "regulated"):
        return "baseline"
    return "none"


def _process(fd):
    """The feature's process level 1–3 (references/rigor.md: size × rigor)."""
    return PROCESS_LEVEL[_parse_size(fd) or "M"][_rigor(fd)[0]]


def _implemented_by(fd):
    """Every agent that implemented the feature (references/evidence.md): the <agent> of the
    history.md implement entries plus the tasks.md `**Implemented-by**:` list. Sorted, lower-case."""
    agents = set()
    for h in (fd / "history.md", fd / "history-archive.md"):
        if not h.exists():
            continue
        for m in _HISTORY_ENTRY_RE.finditer(h.read_text(errors="replace")):
            parts = [x.strip() for x in m.group(2).split("|")]
            if len(parts) >= 3 and ("implement" in parts[1].lower() or parts[0].lower().startswith("phase 4")):
                agents.add(parts[2].lower())
    tf = fd / "tasks.md"
    if tf.exists():
        m = _IMPLEMENTED_BY_RE.search(tf.read_text(errors="replace"))
        if m and not m.group(1).strip().startswith("<"):
            # "claude, hermes" · "claude (Phase 1); hermes (Phase 2)" · "`claude`" — the first word of each item
            for item in re.split(r"[,;]", m.group(1)):
                w = re.match(r"\s*`?([A-Za-z][\w.-]*)", item)
                if w:
                    agents.add(w.group(1).lower())
    # implementation commits touching the feature: `Spec-Kit-Agent:` / `Co-Authored-By:` trailers (commits.md)
    rc, out = _git("log", "--format=%s%x1f%(trailers:key=Spec-Kit-Agent,key=Co-Authored-By,valueonly,separator=%x1f)%x1e", "--", str(fd))
    for rec in out.split("\x1e") if rc == 0 else []:
        subject, *values = rec.strip().split("\x1f")
        if re.match(r"(feat|fix)\b", subject):
            for v in values:
                w = re.match(r"\s*([A-Za-z][\w.-]*)", v)
                if w:
                    agents.add(w.group(1).lower())
    return sorted(agents)


def _history_setting(fd, size):
    """Is history.md kept for this feature? Project default `history: always | large | never`
    (git-conventions.md, default large = size L only); spec.md `**History**: on | off` overrides.
    Returns (on: bool, source: str)."""
    f = fd / "spec.md"
    if f.exists():
        m = _HISTORY_RE.search(f.read_text(errors="replace"))
        if m:
            return m.group(1).lower() == "on", "spec override"
    default = (_conventions().get("history") or "").lower()
    if default == "always":
        return True, "project default: always"
    if default == "never":
        return False, "project default: never"
    if default == "large":
        return (size or "M") == "L", f"project default: large (size {size or 'M'})"
    epic_history = _epic_defaults(fd).get("history")
    if epic_history:
        return epic_history == "on", f"epic default: {epic_history} (epic.md Feature defaults)"
    p = _process(fd)
    return p == 3, f"process level P{p} (rigor.md: P3 only)"


def _epic_of(fd):
    """The epic short-name from spec.md `**Epic**: name`; None when absent or a template placeholder."""
    f = fd / "spec.md"
    if not f.exists():
        return None
    m = _EPIC_RE.search(f.read_text(errors="replace"))
    return m.group(1) if m and m.group(1).lower() not in ("epic", "none") else None


def _epic_features_file(epics_dir, epic):
    """The epic's feature table: <epics_dir>/<epic>/features.md (legacy: <epics_dir>/<epic>.md); None when neither exists."""
    for cand in (Path(epics_dir) / epic / "features.md", Path(epics_dir) / f"{epic}.md"):
        if cand.exists():
            return cand
    return None


_FEATURE_DEFAULTS_RE = re.compile(r"^\*\*Feature defaults\*\*:\s*(.+)$", re.M)
_EPIC_STATUS_RE = re.compile(r"\*\*Status\*\*:\s*\[?([a-z-]+)", re.I)
_FOLLOWUP_ROW_RE = re.compile(r"^\|\s*(FU-\d+)\s*\|([^|]*)\|([^|]*)\|([^|]*)\|", re.M)
SECURITY_LEVELS = ("none", "low", "medium", "high")


def _epic_defaults(fd):
    """The feature's epic defaults — epic.md `**Feature defaults**: size ≤ M · security ≥ low ·
    history: on` (any subset): {size, security, history}. {} without an epic or the line."""
    epic, epics_dir = _epic_of(fd), _conventions().get("epics_dir")
    f = Path(epics_dir) / epic / "epic.md" if epic and epics_dir else None
    m = _FEATURE_DEFAULTS_RE.search(f.read_text(errors="replace")) if f and f.exists() else None
    if not m or m.group(1).lstrip().startswith("["):
        return {}
    line, out = m.group(1), {}
    for key, rx in (("size", r"size\s*(?:≤|<=)\s*([SML])\b"), ("security", r"security\s*(?:≥|>=)\s*(none|low|medium|high)\b"), ("history", r"history:?\s*(on|off)\b")):
        hit = re.search(rx, line, re.I)
        if hit:
            out[key] = hit.group(1).upper() if key == "size" else hit.group(1).lower()
    return out


def _epic_followups(features_file):
    """Rows of the epic's `## Follow-ups` table: [{id, from, finding, target, open}]. A row is
    open until its Target names a feature row or says dropped."""
    text = Path(features_file).read_text(errors="replace") if features_file and Path(features_file).exists() else ""
    section = text.split("## Follow-ups", 1)[1].split("\n## ", 1)[0] if "## Follow-ups" in text else ""
    rows = []
    for m in _FOLLOWUP_ROW_RE.finditer(section):
        target = m.group(4).strip()
        rows.append({"id": m.group(1), "from": m.group(2).strip(), "finding": m.group(3).strip(), "target": target,
                     "open": target in ("", "—", "-") or target.startswith("[")})
    return rows


def _modules_of(fd):
    """Module names from plan.md `**Modules**: a, b`; [] when absent or a template placeholder."""
    f = fd / "plan.md"
    if not f.exists():
        return []
    m = _MODULES_RE.search(f.read_text(errors="replace"))
    if not m or m.group(1).lstrip().startswith("["):
        return []
    # "a, b — why" / "none — why": the list ends at the first dash separator
    names = re.split(r"\s+[—–-]\s+", m.group(1), maxsplit=1)[0]
    if names.strip().strip("`").lower() in ("none", "n/a", "-", "—"):
        return []
    return [x.strip().strip("`") for x in names.split(",") if x.strip()]


def _parse_size(fd):
    """S | M | L from the spec.md header line `**Size**: X`; None when absent (legacy specs = M)."""
    spec = fd / "spec.md"
    if not spec.exists():
        return None
    m = _SIZE_RE.search(spec.read_text(errors="replace"))
    return m.group(1) if m else None


def _code_changed_since(commit):
    """True when a commit after `commit` touches code outside specs/ (or `commit` is unknown);
    None outside a git repository."""
    if _git("rev-parse", "--git-dir")[0] != 0:
        return None
    rc, out = _git("log", "--format=%h", f"{commit}..HEAD", "--", ".", ":(exclude)specs")
    if rc == 0:
        return bool(out.strip())
    return True  # the commit is gone (rebased/amended) — it no longer names this code


_DOC_PATH_RE = re.compile(r"(?i)(^|/)(docs?|documentation)/|\.(md|mdx|txt|rst|adoc)$|(^|/)(LICENSE|NOTICE|CHANGELOG)[^/]*$")


def _glob_re(pattern):
    """A path glob as a regex: `**` any depth, `*` within one segment, a trailing `/` = the tree."""
    p = pattern.strip()
    while p.startswith("./"):
        p = p[2:]
    if p.endswith("/"):
        p += "**"
    elif not any(ch in p for ch in "*?"):
        p += "/**" if "/" in p else ""   # a bare directory names its tree (a file path still matches below)
    bare = pattern.strip().rstrip("/")
    anywhere = "/" not in bare           # no slash: the name or pattern at any depth, like .gitignore
    out, i = "(?:.*/)?" if anywhere else "", 0
    while i < len(p):
        if p.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif p.startswith("**", i):
            out, i = out + ".*", i + 2
        elif p[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif p[i] == "?":
            out, i = out + "[^/]", i + 1
        else:
            out, i = out + re.escape(p[i]), i + 1
    if not any(ch in bare for ch in "*?"):
        # a literal path: itself (a file) or everything under it (a directory)
        return re.compile(("(?:.*/)?" if anywhere else "") + re.escape(bare) + r"(?:/.*)?\Z")
    return re.compile(out + (r"(?:/.*)?" if anywhere else "") + r"\Z")


def _matching(paths, globs):
    """The paths any of the globs matches, in order."""
    rxs = [_glob_re(g) for g in globs]
    return [p for p in paths if any(rx.match(p) for rx in rxs)]


def _stale_since(commit):
    """(stale, stale_lanes) for a round recorded at `commit`. Without `lanes` (merge-checklist):
    any commit touching code outside specs/ stales it — as before. With `lanes`: only a commit
    touching a lane's paths does, and the lanes touched are named (their commands are what the
    next round re-runs). Docs in no lane never stale a round; code in no lane stales every lane."""
    lanes = _keys()["lanes"]
    if not lanes:
        return _code_changed_since(commit), []
    if _git("rev-parse", "--git-dir")[0] != 0:
        return None, []
    rc, out = _git("log", "--name-only", "--format=", f"{commit}..HEAD", "--", ".", ":(exclude)specs")
    if rc != 0:
        return True, list(lanes)   # the commit is gone (rebased/amended)
    paths = sorted({l.strip() for l in out.splitlines() if l.strip()})
    touched = [name for name, lane in lanes.items() if _matching(paths, lane["paths"])]
    in_a_lane = {p for lane in lanes.values() for p in _matching(paths, lane["paths"])}
    if any(not _DOC_PATH_RE.search(p) for p in paths if p not in in_a_lane):
        return True, list(lanes)   # code no lane claims: nobody can say which checks cover it — every lane re-runs
    return bool(touched), touched


def _lanes_hint(names):
    """' — lanes: web (`npm test`)' for the lanes a stale round must re-run; '' when none."""
    lanes = _keys()["lanes"]
    parts = [f"{n} (`{lanes[n]['command']}`)" if lanes.get(n, {}).get("command") else n for n in names]
    return f" — lanes: {', '.join(parts)}; re-run only these" if parts else ""


def _parse_acs(fd):
    """Acceptance criteria from spec.md: [{id, num, frs, level, reason}] in file order."""
    spec = fd / "spec.md"
    if not spec.exists():
        return []
    acs = []
    for m in _AC_LINE_RE.finditer(spec.read_text(errors="replace")):
        line = m.group(0)
        vm = _AC_VERIFY_RE.search(line)
        acs.append({"id": f"AC-{m.group(1)}", "num": int(m.group(1)),
                    "frs": sorted(set(re.findall(r"FR-\d{3}", line))),
                    "level": vm.group(1).lower() if vm else None,
                    "reason": (vm.group(2) or "").strip() if vm else ""})
    return acs


def _ac_test_tasks(fd):
    """{AC id: [task line, …]} for tasks.md lines carrying [TEST] and [AC-###]."""
    tasks = fd / "tasks.md"
    found = {}
    if not tasks.exists():
        return found
    for line in tasks.read_text(errors="replace").splitlines():
        if "[TEST]" in line:
            for n in _AC_TAG_RE.findall(line):
                found.setdefault(f"AC-{n}", []).append(line)
    return found


def _parse_results(paths):
    """Test cases from JUnit XML and TRX files: [{name, outcome: pass|fail|skip, file, owner}].
    `owner` is where the test lives — JUnit classname + its testsuite's name/file, TRX the
    TestMethod className — used to keep AC matching inside the feature's own test files."""
    cases = []
    for path in paths:
        try:
            root = ET.parse(path).getroot()
        except (ET.ParseError, OSError):
            continue
        trx_class = {}
        for el in root.iter():
            if el.tag.rsplit("}", 1)[-1] == "UnitTest":
                tm = next((c for c in el if c.tag.rsplit("}", 1)[-1] == "TestMethod"), None)
                if tm is not None:
                    trx_class[el.get("id")] = tm.get("className") or ""
        suites = [el for el in root.iter() if el.tag.rsplit("}", 1)[-1] == "testsuite"]
        suite_of = {id(tc): su for su in suites for tc in su if tc.tag.rsplit("}", 1)[-1] == "testcase"}
        for el in root.iter():
            tag = el.tag.rsplit("}", 1)[-1]
            if tag == "testcase":                                 # JUnit (Vitest, Cypress, jest, pytest)
                name = " ".join(filter(None, [el.get("classname"), el.get("name")]))
                kids = {c.tag.rsplit("}", 1)[-1] for c in el}
                outcome = "fail" if kids & {"failure", "error"} else "skip" if "skipped" in kids else "pass"
                su = suite_of.get(id(el))
                owner = " ".join(filter(None, [el.get("classname"), el.get("file"),
                                               su.get("name") if su is not None else None,
                                               su.get("file") if su is not None else None]))
                cases.append({"name": name, "outcome": outcome, "file": str(path), "owner": owner})
            elif tag == "UnitTestResult":                         # TRX (dotnet test --logger trx)
                o = (el.get("outcome") or "").lower()
                outcome = "pass" if o == "passed" else "fail" if o in ("failed", "error", "timeout", "aborted") else "skip"
                name = el.get("testName") or ""
                owner = " ".join(filter(None, [trx_class.get(el.get("testId")), name]))
                cases.append({"name": name, "outcome": outcome, "file": str(path), "owner": owner})
    return cases


_FIXTURE_RE = re.compile(r"fixture|testdata|golden", re.I)
_PROBE_NAME_RE = re.compile(r"[\w.-]+-probe-[\w.-]+\.txt")
_NOT_TEST_EXT = {"txt", "md", "json", "xml", "yml", "yaml", "sh", "ps1", "net", "com", "io", "org", "eu"}


def _test_file_stems(fd):
    """Stems of the files named on [TEST] [AC-###] tasks ('tests/api/FooTests.cs' → 'FooTests',
    'cypress/e2e/a-b.cy.js' → 'a-b'): a test result belongs to this feature when its owner
    (class / spec file) carries one of them. Empty → no scoping (match AC ids repo-wide)."""
    stems = set()
    for lines in _ac_test_tasks(fd).values():
        for line in lines:
            for tok in _PATH_TOKEN_RE.findall(line):
                base = tok.rsplit("/", 1)[-1]
                if "evidence/" in tok or base.rsplit(".", 1)[-1].lower() in _NOT_TEST_EXT:
                    continue                                # evidence files, docs, scripts, host names
                stem = base.split(".", 1)[0]
                if len(stem) >= 4:
                    stems.add(stem)
    return stems


def _freeze(fd):
    f = fd / FREEZE_FILE
    if not f.exists():
        return None
    try:
        return json.loads(f.read_text())
    except json.JSONDecodeError:
        return None


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _ws_sha(path):
    """SHA-256 of the content as a formatter leaves it unchanged: per line the indentation is kept
    (it carries meaning — a statement that leaves its block is a different test), every other
    whitespace is dropped, blank lines and line-ending style are ignored."""
    lines = []
    for raw in Path(path).read_bytes().splitlines():
        body = raw.strip()
        if body:
            indent = raw[:len(raw) - len(raw.lstrip())].replace(b"\t", b"    ")
            lines.append(indent + re.sub(rb"\s+", b"", body))
    return hashlib.sha256(b"\n".join(lines)).hexdigest()


def _digest(path):
    """The digest a freeze records now. Key `test_freeze` written → `ws:<sha>` (_ws_sha: spacing,
    blank lines and line ends do not trip it, indentation does); key absent → the byte SHA-256."""
    if "test_freeze" in _keys()["set"]:
        return "ws:" + _ws_sha(path)
    return _sha(path)


def _digest_matches(path, digest):
    """Compare a file with a recorded digest of either kind (older freezes keep their byte hash)."""
    if digest.startswith("ws:"):
        return "ws:" + _ws_sha(path) == digest
    return _sha(path) == digest


def _frozen_drift(fd):
    """Frozen acceptance-test files whose content differs from the freeze (or that vanished)."""
    fr = _freeze(fd)
    if not fr:
        return []
    return [path for path, digest in fr.get("files", {}).items()
            if not Path(path).exists() or not _digest_matches(path, digest)]


def _frozen_changed(fd):
    """The drift that BLOCKS: `test_freeze: hash` (or the key absent). `diff` leaves the judgement
    to the reviewer (see _changed_since_red); `off` keeps no guard."""
    return _frozen_drift(fd) if _keys()["test_freeze"] == "hash" else []


def _changed_since_red(fd):
    """`test_freeze: diff` — the AC test files that changed since their RED run; the final review
    reads their diff and says whether a change weakens a criterion."""
    return _frozen_drift(fd) if _keys()["test_freeze"] == "diff" else []


_ROUND_REVIEWER_RE = re.compile(r"(review:[\w.-]+|self-review(?: by [\w.-]+)?)", re.I)
_ROUND_MODEL_RE = re.compile(r"\bmodel:\s*`?([\w.:/-]+)", re.I)
_CI_REF_RE = re.compile(r"\bci:[^\s|)\],;<>`]+")
_IMAGE_EXT = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".mp4", ".webm", ".mov")


def _round_facts(fd):
    """Every final-review round (archive first): number, reviewer label, model, verdict, commit."""
    out = []
    for name in ("review-archive.md", FINAL_REVIEW):
        f = fd / name
        if not f.exists():
            continue
        text = f.read_text(errors="replace")
        rounds = list(_ROUND_RE.finditer(text))
        for i, m in enumerate(rounds):
            body = text[m.start():rounds[i + 1].start() if i + 1 < len(rounds) else len(text)]
            rm, mm = _ROUND_REVIEWER_RE.search(m.group(0)), _ROUND_MODEL_RE.search(m.group(0))
            vm, cm = _VERDICT_RE.search(body), _REVIEWED_COMMIT_RE.search(body)
            out.append({"round": int(m.group(1)), "reviewer": rm.group(1) if rm else None, "model": mm.group(1) if mm else None,
                        "verdict": vm.group(1) if vm else None, "commit": cm.group(1) if cm else None})
    return out


def _last_round_text(fd, name):
    f = fd / name
    if not f.exists():
        return ""
    text = f.read_text(errors="replace")
    rounds = list(_ROUND_RE.finditer(text))
    return text[rounds[-1].start():] if rounds else text


def _facts(fd, tasks, bugs):
    """What the health figure does not measure (references/rigor.md, close): the CI runs cited by
    the latest review and acceptance rounds, reviewer and model per round, who verified each bug,
    deferred findings, assumptions nobody confirmed. Read from the files; the close pastes it."""
    ci = []
    for ref in _CI_REF_RE.findall(_last_round_text(fd, FINAL_REVIEW) + "\n" + _last_round_text(fd, ACCEPTANCE)):
        if ref not in ci:
            ci.append(ref)
    archived = _parse_bugs((fd / "bugs-archive.md").read_text(errors="replace")) if (fd / "bugs-archive.md").exists() else []
    follow = []
    for name in ("review-archive.md", FINAL_REVIEW):
        if (fd / name).exists():
            for m in _FINDING_ROW_RE.finditer((fd / name).read_text(errors="replace")):
                cells = [c.strip() for c in m.group(0).strip().strip("|").split("|")]
                item = f"{m.group(1)} ({m.group(2)}): {cells[4] if len(cells) > 4 else ''}".rstrip(": ")
                if "deferred" in m.group(0).lower() and item not in follow:
                    follow.append(item)
    pending = _assumptions(fd)
    return {"ci": ci, "implemented_by": _implemented_by(fd), "rounds": _round_facts(fd),
            "bugs_verified_by": {b["id"]: b["verified_by"] for b in archived + bugs if b["status"] == "verified" and b["verified_by"]},
            "claimed_unverified": [b["id"] for b in bugs if b["status"] == "claimed"],
            "follow_ups": follow,
            "unconfirmed_assumptions": sorted(pending["demo"] + pending["final-review"] + pending["unset"]),
            "health": _health(fd, tasks, bugs, _parse_acs(fd))}


def _facts_md(facts):
    """The facts as the `## Facts` block of close.md / change-record.md."""
    rounds = "; ".join(f"{r['round']} {r['reviewer'] or 'unlabelled'} · {r['model'] or 'model not named'} · {r['verdict'] or '?'} @ {r['commit'] or '?'}" for r in facts["rounds"])
    return "\n".join([
        "## Facts",
        "",
        f"- Implemented by: {', '.join(facts['implemented_by']) or 'not recorded'}",
        f"- CI: {', '.join(facts['ci']) or 'none cited'}",
        f"- Review rounds: {rounds or 'none'}",
        f"- Bugs verified by: {' · '.join(f'{k} {v}' for k, v in facts['bugs_verified_by'].items()) or 'no verified bug'}"
        + (f" · claimed, unverified: {', '.join(facts['claimed_unverified'])}" if facts["claimed_unverified"] else ""),
        f"- Open follow-ups: {'; '.join(facts['follow_ups']) or 'none'}",
        f"- Unconfirmed assumptions: {', '.join(facts['unconfirmed_assumptions']) or 'none'}",
    ]) + "\n"


def _acceptance_round(fd):
    """The latest round of acceptance.md: result, commit, staleness."""
    f = fd / ACCEPTANCE
    if not f.exists():
        return {"present": False, "rounds": 0, "result": None, "commit": None, "stale": None, "stale_lanes": []}
    text = f.read_text(errors="replace")
    rounds = list(_ROUND_RE.finditer(text))
    last = text[rounds[-1].start():] if rounds else text
    rm, cm = _ACC_RESULT_RE.search(last), _ACC_COMMIT_RE.search(last)
    commit = cm.group(1) if cm else None
    stale, stale_lanes = _stale_since(commit) if commit else (None, [])
    return {"present": True, "rounds": len(rounds), "result": rm.group(1) if rm else None,
            "commit": commit, "stale": stale, "stale_lanes": stale_lanes}


def _acceptance_problem(fd):
    """Why acceptance does not open the gate; None when it does or the spec has no ACs.
    Process level P1 without acceptance.md: the final self-check carries the oracle (references/rigor.md)."""
    if not _parse_acs(fd):
        return None
    ar = _acceptance_round(fd)
    if not ar["present"] and _process(fd) == 1:
        return None
    if not ar["present"]:
        if _keys()["acceptance_run"] == "after-review":
            return f"no {ACCEPTANCE} — run the one acceptance round on the final code commit ('accept [feature]', acceptance_run: after-review)"
        return f"no {ACCEPTANCE} — run the acceptance loop ('accept [feature]') first"
    if ar["result"] != "PASS":
        return f"{ACCEPTANCE}: latest round is {ar['result'] or 'without a **Result**'} — every automated AC must pass"
    if ar["commit"] is None:
        return f"{ACCEPTANCE}: latest round has no '**Commit**:' sha"
    if ar["stale"]:
        return f"{ACCEPTANCE}: code changed after the passing round's commit {ar['commit']} — re-run 'accept [feature]'{_lanes_hint(ar['stale_lanes'])}"
    return None


_REVIEW_RUN_RE = re.compile(r"^review_run:\s*(local|ci|pr)\b", re.M | re.I)


def _review_run():
    """Where the final review's checklist checks run: specs/merge-checklist.md `review_run:
    local | ci | pr` (review full procedure, CI RUN); absent → local."""
    f = SPECS_DIR / "merge-checklist.md"
    m = _REVIEW_RUN_RE.search(f.read_text(errors="replace")) if f.exists() else None
    return m.group(1).lower() if m else "local"


# ── Profile keys (references/rigor.md "Keys the constitution writes per rigor") ─────────────
# key → (file, allowed values | int | str, value when absent). An absent key keeps the behaviour
# the toolkit had before the key existed.
KEY_SPECS = {
    "acceptance_run":     ("merge-checklist", ("before-review", "after-review"), "before-review"),
    "review_max_rounds":  ("merge-checklist", int, None),
    "final_review":       ("merge-checklist", ("self-check", "fresh", "other-agent"), None),
    "premerge_findings":  ("merge-checklist", ("bugs", "tasks"), "bugs"),
    "test_freeze":        ("merge-checklist", ("hash", "diff", "off"), "hash"),
    "demo_checkpoint":    ("merge-checklist", ("off", "ui", "always"), "off"),
    "demo_walk":          ("merge-checklist", ("human", "e2e"), "human"),
    "evidence_images":    ("merge-checklist", ("commit", "external"), "commit"),
    "regen":              ("merge-checklist", str, None),
    # delivery — asked once by the constitution (references/acceptance.md §5), any rigor
    "e2e_env":            ("merge-checklist", ("local", "preview", "none"), "local"),
    "run_local":          ("merge-checklist", str, None),
    "deploy":             ("git-conventions", ("none", "on-merge", "on-tag", "manual", "store", "registry"), None),
    "sync_before_review": ("git-conventions", ("none", "merge", "rebase"), "none"),
    "ci_before_pr":       ("git-conventions", ("optional", "required"), "optional"),
}
TRIGGER_KINDS = ("security", "seam", "ui", "migration")
# What the constitution writes for a NEW project of each rigor (references/rigor.md, the keys
# table). project_status reports it beside what the project actually wrote; nothing is enforced.
_PROFILE_COMMON = {"acceptance_run": "after-review", "premerge_findings": "tasks", "demo_checkpoint": "ui", "sync_before_review": "merge"}
PROFILE_TEMPLATE = {
    "mvp":       {**_PROFILE_COMMON, "review_max_rounds": 1, "final_review": "fresh", "test_freeze": "off", "evidence_images": "external", "ci_before_pr": "optional"},
    "standard":  {**_PROFILE_COMMON, "review_max_rounds": 2, "final_review": "fresh", "test_freeze": "diff", "evidence_images": "external", "ci_before_pr": "required"},
    "regulated": {**_PROFILE_COMMON, "review_max_rounds": 2, "final_review": "other-agent", "test_freeze": "hash", "evidence_images": "commit", "ci_before_pr": "required"},
}
PROFILE_ALSO_SET = {"mvp": [], "standard": ["lanes"], "regulated": ["lanes", "trigger_paths"]}
PROFILE_NOTES = {"standard": {"ci_before_pr": "required only when the project has CI; none → optional", "lanes": "when the repository has more than one deployable"},
                 "regulated": {"evidence_images": "commit only what a manual AC cites"}}
PRINCIPLE_NAMES = ("Testing", "Linting", "Architecture", "Dependencies", "Git workflow", "Documentation", "Error handling",
                   "Performance", "Code review", "Database", "Config / secrets", "Dev toolchain")
_PRINCIPLE_HEADING_RE = re.compile(r"^#{2,4}\s*(?:Principle\s+)?(\d{1,2})[.:)]\s+\S", re.M)
_GRADUATION_RE = re.compile(r"^>?\s*\**graduation\**:\s*(.+)$", re.M | re.I)


def _constitution_state():
    """What an existing specs/constitution.md already answers (so an amendment asks only the rest):
    which of the 12 principles have a numbered heading, whether git-conventions carries `rigor:`,
    and the recorded graduation rule. None when there is no constitution."""
    f = SPECS_DIR / "constitution.md"
    if not f.exists():
        return None
    text = f.read_text(errors="replace")
    present = {int(n) for n in _PRINCIPLE_HEADING_RE.findall(text) if 1 <= int(n) <= 12}
    gm = _GRADUATION_RE.search(text)
    grad = gm.group(1).strip() if gm else None
    return {"principles": len(present), "of": 12,
            "missing": [f"{i} {PRINCIPLE_NAMES[i - 1]}" for i in range(1, 13) if i not in present],
            "rigor_key": bool(_rigor_name(_conventions().get("rigor"))),
            "graduation": None if not grad or grad.startswith("[") else grad}


def _delivery():
    """How the project is built, merged, deployed and exercised end to end — answered once, by the
    constitution, so no feature has to ask: the pipeline (`review_run`), the base branch
    (`branch_source`), deployment (`deploy`, `environments`) and e2e (`e2e_env`, `acceptance_e2e`,
    `run_local`). `unanswered` lists what nobody has written yet."""
    values, _ = _checklist()
    conv, keys = _conventions(), _keys()
    out = {"pipeline": values.get("review_run", "").split()[0].lower() if values.get("review_run") else None,
           "base_branch": conv.get("branch_source"), "deploy": keys["deploy"], "environments": bool(conv.get("environments")),
           "e2e_env": keys["e2e_env"] if "e2e_env" in keys["set"] else None,
           "e2e_command": bool(values.get("acceptance_e2e")), "run_local": bool(keys["run_local"])}
    out["unanswered"] = [name for name, ok in (("pipeline", out["pipeline"]), ("base branch", out["base_branch"]), ("deployment", out["deploy"]),
                                               ("e2e", out["e2e_env"] or out["e2e_command"])) if not ok]
    return out


def _profile():
    """The project's rigor, the key values the constitution writes for it, which of them the
    project has not written, and where a written value differs from the template."""
    rigor, keys = _project_rigor(), _keys()
    template, also = PROFILE_TEMPLATE[rigor], PROFILE_ALSO_SET[rigor]
    return {"rigor": rigor, "template": template, "also_set": also, "notes": PROFILE_NOTES.get(rigor, {}),
            "unset": [k for k in list(template) + also if k not in keys["set"]],
            "differs": {k: {"written": keys[k], "template": v} for k, v in template.items() if k in keys["set"] and keys[k] != v}}
_MC_KEY_RE = re.compile(r"^([a-z][a-z0-9_]*):[ \t]*(.*)$")
_MC_SUB_RE = re.compile(r"^[ \t]+([A-Za-z][\w-]*):[ \t]*(.+)$")
_ARROW_RE = re.compile(r"\s*(?:→|->|=>)\s*")


def _value(raw):
    """A written value without its trailing comment; None for empty or a template placeholder."""
    v = re.sub(r"(^|\s+)#.*$", "", raw or "").strip()
    return None if not v or v.startswith("[") else v


def _checklist():
    """specs/merge-checklist.md → (values, blocks): `key: value` lines (first occurrence wins,
    comment lines skipped) and, for a key with nothing after the colon, its indented
    `name: value` lines (lanes, trigger_paths)."""
    f = SPECS_DIR / "merge-checklist.md"
    values, blocks, current = {}, {}, None
    for line in (f.read_text(errors="replace").splitlines() if f.exists() else []):
        if line.lstrip().startswith("#"):
            continue
        m = _MC_KEY_RE.match(line)
        if m:
            key, val = m.group(1), _value(m.group(2))
            # nothing but a comment after the colon opens the key's block
            current = key if val is None and not m.group(2).strip().startswith("[") and key not in blocks else None
            if current:
                blocks[key] = {}
            elif val is not None:
                values.setdefault(key, val)
            continue
        if not current:
            continue
        m = _MC_SUB_RE.match(line)
        if m:
            blocks[current].setdefault(m.group(1), re.sub(r"\s+#.*$", "", m.group(2)).strip())
        elif line[:1] in (" ", "\t") and line.strip():
            blocks[current].setdefault("?unreadable", []).append(line.strip())   # reported by _keys(); the block stays open
        else:
            current = None
    return values, blocks


def _globs(text):
    return [g.strip().strip("`") for g in text.split(",") if g.strip()]


def _keys():
    """The project's profile keys: every KEY_SPECS key at its written or absent value, `lanes`
    (name → {paths, command}), `trigger_paths` (kind → globs), `set` (the keys actually written)
    and `invalid` (written values that could not be read — treated as absent, lint warns)."""
    values, blocks = _checklist()
    conv = _conventions()
    out, written, invalid = {}, [], []
    files = {"merge-checklist": "specs/merge-checklist.md", "git-conventions": "specs/git-conventions.md"}
    for key in ("rigor", "compliance", "history"):   # each setting has one home
        if key in values:
            invalid.append(f"{key}: written in {files['merge-checklist']} but read only from {files['git-conventions']}")
    for key, (where, allowed, absent) in KEY_SPECS.items():
        elsewhere = conv.get(key) if where == "merge-checklist" else values.get(key)
        if elsewhere is not None:
            other = "git-conventions" if where == "merge-checklist" else "merge-checklist"
            invalid.append(f"{key}: written in {files[other]} but read only from {files[where]}")
        raw = values.get(key) if where == "merge-checklist" else _value(conv.get(key))
        val = absent
        if raw is not None:
            if allowed is int:
                ok, parsed = raw.isdigit() and int(raw) >= 1, int(raw) if raw.isdigit() else None
            elif allowed is str:
                ok, parsed = True, raw
            else:
                ok, parsed = raw.lower() in allowed, raw.lower()
            if ok:
                val = parsed
                written.append(key)
            else:
                invalid.append(f"{key}: {raw} is not {'a number ≥ 1' if allowed is int else ' | '.join(allowed)}")
        out[key] = val
    for block in ("lanes", "trigger_paths"):
        if block in values:
            invalid.append(f"{block}: '{values[block]}' on the key's line is not read — put each entry on its own indented line below it")
        elif block in blocks and not [k for k in blocks[block] if k != "?unreadable"]:
            invalid.append(f"{block}: the block has no readable entry")
        for bad in blocks.get(block, {}).pop("?unreadable", []):
            invalid.append(f"{block}: line '{bad[:60]}' is not 'name: value'")
    lanes = {}
    for name, text in blocks.get("lanes", {}).items():
        parts = _ARROW_RE.split(text, maxsplit=1)
        if _globs(parts[0]):
            lanes[name] = {"paths": _globs(parts[0]), "command": parts[1].strip() if len(parts) > 1 and parts[1].strip() else None}
        else:
            invalid.append(f"lanes: {name} names no path")
    triggers = {}
    for kind, text in blocks.get("trigger_paths", {}).items():
        if kind.lower() in TRIGGER_KINDS and _globs(text):
            triggers[kind.lower()] = _globs(text)
        else:
            invalid.append(f"trigger_paths: {kind} is not {' | '.join(TRIGGER_KINDS)} with at least one glob")
    out["lanes"], out["trigger_paths"] = lanes, triggers
    out["set"] = written + [k for k in ("lanes", "trigger_paths") if out[k]]
    out["invalid"] = invalid
    return out


def _keys_segment(keys):
    """The phase card's ' · keys: …' segment: only what the project wrote; '' when nothing."""
    parts = []
    for k in keys["set"]:
        if k in ("lanes", "trigger_paths"):
            parts.append(f"{k} {', '.join(keys[k])}")
        elif KEY_SPECS.get(k, (None, None))[1] is str:
            parts.append(f"{k} set")
        else:
            parts.append(f"{k} {keys[k]}")
    return (" · keys: " + " · ".join(parts)) if parts else ""


def _security_of(fd):
    """Compliance baseline (the key, or rigor regulated) → the spec's `**Security**:` level (none|low|medium|high), or
    "missing" when the line is absent. None when the project keeps no compliance profile."""
    if _compliance(fd) != "baseline":
        return None
    f = fd / "spec.md"
    m = _SECURITY_RE.search(f.read_text(errors="replace")) if f.exists() else None
    return m.group(1).lower() if m else "missing"


def _pre_review(fd):
    """The pre-implement review this feature gets (references/rigor.md): by process level — P1
    skip, P2 lite, P3 full — except that the review follows the risk, not the size: at P1 a
    **Security**: medium / high feature still gets the lite review with its devil's advocate.
    Returns (level, why)."""
    p, sec = _process(fd), _security_of(fd)
    if p == 1:
        return ("lite", f"Security {sec}") if sec in ("medium", "high") else ("skip", "P1")
    return ("lite", "P2") if p == 2 else ("full", "P3")


def _decisions(fd):
    """Rows of the decisions.md table as dicts keyed by the lower-cased header; ([], False) when
    the file or table is absent. The bool says whether the table has a `Confirm at` column."""
    f = fd / "decisions.md"
    if not f.exists():
        return [], False
    header, rows = None, []
    for line in f.read_text(errors="replace").splitlines():
        if not line.lstrip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header is None and cells and cells[0].lower() == "id":
            header = [c.lower() for c in cells]
        elif header and re.match(r"D-\d+", cells[0]):
            rows.append(dict(zip(header, cells + [""] * (len(header) - len(cells)))))
    return rows, bool(header and "confirm at" in header)


def _assumptions(fd):
    """Assumptions still waiting for a human, by the checkpoint that confirms them
    (decisions.md `Confirm at`: demo | final-review; `confirmed …` / `reversed …` = settled)."""
    out = {"demo": [], "final-review": [], "unset": []}
    for row in _decisions(fd)[0]:
        if row.get("kind", "").lower() != "assumption":
            continue
        at = row.get("confirm at", "").lower().strip("` ")
        if at.startswith(("confirmed", "reversed")):
            continue
        out["demo" if at.startswith("demo") else "final-review" if at.startswith("final") else "unset"].append(row["id"])
    return out


def _approval_required(fd):
    """Why the latest final-review round must name a human approver (references/rigor.md:
    rigor regulated + size L; references/compliance.md: **Security**: high); None when no rule applies."""
    if _rigor(fd)[0] == "regulated" and (_parse_size(fd) or "M") == "L":
        return "rigor regulated + size L"
    if _security_of(fd) == "high":
        return "**Security**: high"
    return None


_CAP_DECISION_RE = re.compile(r"^\*\*Cap-decision\*\*:\s*(?!\[|pending\b)\S", re.M | re.I)


def _code_rounds(fd):
    """How many final-review rounds reviewed new code: rounds of review-archive.md + review-final.md
    whose Reviewed-commit differs from the round before. A specs-only round (the owner's answers on
    the same commit) does not count toward `review_max_rounds`; after a close only the rounds of
    the current cycle count."""
    shas, verdicts = [], []
    for name in ("review-archive.md", FINAL_REVIEW):
        f = fd / name
        if not f.exists():
            continue
        text = f.read_text(errors="replace")
        rounds = list(_ROUND_RE.finditer(text))
        for i, m in enumerate(rounds):
            cm = _REVIEWED_COMMIT_RE.search(text[m.start():rounds[i + 1].start() if i + 1 < len(rounds) else len(text)])
            body = text[m.start():rounds[i + 1].start() if i + 1 < len(rounds) else len(text)]
            vm = _VERDICT_RE.search(body)
            shas.append(cm.group(1) if cm else None)
            verdicts.append(vm.group(1) if vm else None)
    start = 0
    if any((fd / c).exists() for c in CLOSE_DOCS):
        # a closed feature that is reviewed again (reopen): the cap counts this cycle only —
        # the rounds after the last passing round that has a later round
        closing = [i for i, v in enumerate(verdicts[:-1]) if v in PASSING_VERDICTS]
        start = closing[-1] + 1 if closing else 0
    return sum(1 for i, c in enumerate(shas) if i >= start and (c is None or i == start or c != shas[i - 1]))


def _final_review(fd):
    """The latest round of review-final.md: verdict, reviewed commit, whether code changed since
    (and in which lanes), whether a required human approval is missing, and where the feature
    stands against `review_max_rounds`."""
    cap = _keys()["review_max_rounds"]
    f = fd / FINAL_REVIEW
    if not f.exists():
        return {"present": False, "rounds": 0, "verdict": None, "reviewed_commit": None, "stale": None,
                "stale_lanes": [], "code_rounds": 0, "cap": cap, "at_cap": False}
    text = f.read_text(errors="replace")
    rounds = list(_ROUND_RE.finditer(text))
    last = text[rounds[-1].start():] if rounds else text
    vm = _VERDICT_RE.search(last)
    cm = _REVIEWED_COMMIT_RE.search(last)
    commit = cm.group(1) if cm else None
    verdict = vm.group(1) if vm else None
    stale, stale_lanes = _stale_since(commit) if commit else (None, [])
    why = _approval_required(fd)
    code_rounds = _code_rounds(fd)
    past_cap = cap is not None and code_rounds > cap and not _CAP_DECISION_RE.search(last)
    return {"present": True, "rounds": len(rounds), "verdict": verdict,
            "reviewed_commit": commit, "stale": stale, "stale_lanes": stale_lanes,
            "approval_missing": why if (why and not _APPROVED_BY_RE.search(last)) else None,
            "code_rounds": code_rounds, "cap": cap,
            # at the cap with a blocker open: stop and ask — the cap escalates, it never passes
            "at_cap": cap is not None and code_rounds >= cap and verdict == "NOT READY",
            "cap_decision_missing": past_cap,
            "cap_blocks": past_cap and _rigor(fd)[0] == "regulated"}


def _final_review_problem(fr):
    """Why the final review does not open the merge gate; None when it does."""
    if not fr["present"]:
        return f"no {FINAL_REVIEW} — run the final review (spec-kit-review, final mode) first"
    if fr["verdict"] is None:
        return f"{FINAL_REVIEW}: latest round has no '**Verdict**:' line"
    if fr["verdict"] == "AWAITING-OWNER":
        return f"{FINAL_REVIEW}: latest verdict is AWAITING-OWNER — get the owner's answers and append a specs-only Round N+1"
    if fr.get("at_cap"):
        return (f"{FINAL_REVIEW}: NOT READY at the review cap (review_max_rounds: {fr['cap']}) — stop and ask the owner: "
                "another fix round, defer the finding, or accept the risk; quote the answer as '**Cap-decision**:' in the next round")
    if fr["verdict"] not in PASSING_VERDICTS:
        return f"{FINAL_REVIEW}: latest verdict is {fr['verdict']} — fix the findings (bugfix loop) and re-review"
    if fr["reviewed_commit"] is None:
        return f"{FINAL_REVIEW}: latest round has no '**Reviewed-commit**:' sha"
    if fr["stale"]:
        return f"{FINAL_REVIEW}: code changed after the reviewed commit {fr['reviewed_commit']} — re-run the final review (the delta){_lanes_hint(fr.get('stale_lanes') or [])}"
    if fr.get("approval_missing"):
        return f"{FINAL_REVIEW}: {fr['approval_missing']} needs '**Approved-by**: <human> — \"<quoted words>\"' (or '— pr:<id>', the PR approval) in the latest round (references/rigor.md, compliance.md §5)"
    if fr.get("cap_blocks"):
        return (f"{FINAL_REVIEW}: round past review_max_rounds: {fr['cap']} without '**Cap-decision**: <human> — \"<quoted words>\"' — "
                "rigor regulated needs the named human who allowed it (references/rigor.md)")
    return None


def _derive(feature):
    """Derive the feature's state from its files. None when the directory is absent."""
    fd = _feature_dir(feature)
    if not fd.is_dir():
        return None
    present = {a for a in TRACKED_ARTIFACTS if (fd / a).exists()}
    contracts = sorted(p.name for p in (fd / "contracts").glob("*")) if (fd / "contracts").is_dir() else []

    bugs = _parse_bugs((fd / "bugs.md").read_text(errors="replace")) if "bugs.md" in present else []
    tasks = _parse_tasks((fd / "tasks.md").read_text(errors="replace")) if "tasks.md" in present else []
    open_bugs = [b for b in bugs if b["status"] in ("open", "in-progress")]
    claimed = [b for b in bugs if b["status"] == "claimed"]
    closed_on_disk = any(c in present for c in CLOSE_DOCS)
    size = _parse_size(fd)

    if not {"spec.md"} <= present:
        phase, status = 1, "new"
    elif "plan.md" not in present:
        phase, status = 2, "active"
    elif "tasks.md" not in present:
        phase, status = 3, "active"
    elif closed_on_disk:
        if open_bugs:
            phase, status = 5, "reopened"
        else:
            phase, status = 6, "closed"
    elif tasks and all(t["done"] for t in tasks) or "bugs.md" in present:
        phase, status = 5, "active"
    else:
        phase, status = 4, "active"

    return {
        "feature": feature,
        "current_phase": phase,
        "phase_name": PHASES[phase]["name"],
        "status": status,
        "artifacts": {a: ("present" if a in present else "absent") for a in TRACKED_ARTIFACTS},
        "contracts": contracts,
        "size": size or "M",
        "size_declared": size is not None,
        "rigor": dict(zip(("level", "source"), _rigor(fd))),
        "implemented_by": _implemented_by(fd),
        "review_run": _review_run(),
        "keys": _keys(),
        "process": f"P{_process(fd)}",
        "pre_implement_review": _pre_review(fd)[0],
        "pre_implement_review_why": _pre_review(fd)[1],
        "assumptions": _assumptions(fd),
        "health": _health(fd, tasks, bugs, _parse_acs(fd)),
        "facts": _facts(fd, tasks, bugs) if phase >= 5 else None,
        "history": dict(zip(("on", "source"), _history_setting(fd, size))),
        "final_review": _final_review(fd) if phase >= 5 or (fd / FINAL_REVIEW).exists() else None,
        "acceptance": ({"criteria": len(acs), "round": _acceptance_round(fd) if phase >= 5 else None}
                       if (acs := _parse_acs(fd)) else None),
        "tasks": {"total": len(tasks), "done": sum(t["done"] for t in tasks),
                  "bugfix": sum(t["kind"] == "BF" for t in tasks)},
        "bugs": {"total": len(bugs), "open": len(open_bugs), "claimed": len(claimed),
                 "verified": sum(b["status"] == "verified" for b in bugs),
                 "superseded": sum(b["status"] == "superseded" for b in bugs)},
        "derived_at": _now(),
    }


def _health(fd, tasks, bugs, acs):
    """Mechanical health 0–100 from the files (rigor.md: P1 / P2 close use it as the score):
    done tasks + verified/superseded bugs + ACs passing in the latest round, over their totals."""
    done = sum(1 for t in tasks if t["done"]) + sum(1 for b in bugs if b["status"] in ("verified", "superseded"))
    total = len(tasks) + len(bugs)
    if acs:
        ar = _acceptance_round(fd)
        total += len(acs)
        done += len(acs) if ar.get("present") and (ar.get("result") or "").upper().startswith("PASS") else 0
    return 100 if total == 0 else round(done / total * 100)


def _phase_card(state):
    """Ten lines to re-read after context compaction."""
    f = state["feature"]
    phase = state["current_phase"]
    allowed = {
        1: "spec.md only — no code",
        2: "plan.md, research.md, data-model.md, contracts/*, quickstart.md — no code",
        3: "tasks.md only — no code",
        4: "source code, tasks.md [X] marks, bugs.md status→claimed with Evidence",
        5: "bugs.md only — log before fix; verified needs an oracle",
        6: "close.md + change-record.md, plan.md Current Design, spec/plan deviation patches, ADRs, AGENTS.md",
    }[phase]
    chained = state["size"] in ("S", "M")   # references/sizing.md: S and M frame in one commit, L per phase
    pre = f"pre-implement review: {state['pre_implement_review']}" + (f" ({state['pre_implement_review_why']})" if state["pre_implement_review_why"].startswith("Security") else "")
    gate = {
        1: "spec.md written and confirmed → plan and tasks follow without a prompt (clarify first while a marker remains) → ONE commit spec(phase-1-3)" if chained
           else "spec.md written → commit spec(phase-1)",
        2: "plan artifacts written → tasks follow; ONE commit spec(phase-1-3) with spec and tasks" if chained else "plan artifacts written → commit spec(phase-2)",
        3: ("tasks.md written, TDD from the constitution (Principle 1 / rigor) → ONE commit spec(phase-1-3) with spec and plan" if chained
            else "tasks.md written, TDD from the constitution (Principle 1 / rigor) → commit spec(phase-3)") + f" · {pre}",
        4: "phase evidence saved (GREEN; RED by process level, test-after: GREEN only), probes per [SEAM], tasks [X], history entry with Implemented-by → one commit per phase (P1: one); then "
           + ("the tail (sync, regen, changed lanes' checks) and the final review — acceptance runs once, after it" if state["keys"]["acceptance_run"] == "after-review" else "accept"),
        5: f"{state['bugs']['open']} open, {state['bugs']['claimed']} claimed-unverified → verify with user/ci/other-agent or run 'bugfix {f}'; then the final review ({FINAL_REVIEW}) must say READY",
        6: "final review READY and fresh, no open bug (a claimed one is listed as unverified), close.md (Facts, Architecture Decisions); change-record.md at P3 / Security high → one commit spec(phase-6)",
    }[phase]
    fr = state.get("final_review") or {}
    def _stale_note(r, what):
        if not r.get("stale"):
            return ""
        return f" — STALE (lanes: {', '.join(r['stale_lanes'])}), {what}" if r.get("stale_lanes") else f" — STALE, {what}"
    after = state["keys"]["acceptance_run"] == "after-review"
    cap_note = f" — cap {fr.get('cap')} reached: stop and ask the owner" if fr.get("at_cap") else ""
    review_line = (f"final review: {fr.get('verdict') or 'missing verdict'} @ {fr.get('reviewed_commit') or '?'}"
                   f"{_stale_note(fr, 're-review')}{cap_note}" if fr.get("present")
                   else "final review: not run" if phase >= 5 else None)
    if review_line and state.get("review_run", "local") != "local":
        review_line += f" · review_run: {state['review_run']} — cite ci:<run>/<job>, re-run locally only what CI did not run"
    acc = state.get("acceptance") or {}
    if acc.get("round"):
        r = acc["round"]
        acc_line = (f"acceptance: {acc['criteria']} ACs · round {r['rounds']} {r['result'] or '?'} @ {r['commit'] or '?'}"
                    f"{_stale_note(r, 're-run accept')}" if r["present"]
                    else f"acceptance: {acc['criteria']} ACs · not run — one round after the final review (acceptance_run: after-review)" if after
                    else f"acceptance: {acc['criteria']} ACs · not run — 'accept {f}' before the final review")
    else:
        acc_line = None
    lines = [
        f"PHASE CARD — {f}",
        f"phase: {phase} ({state['phase_name']})  status: {state['status']}  size: {state['size']}{'' if state['size_declared'] else ' (undeclared — treated as M)'}  rigor: {state['rigor']['level']} ({state['rigor']['source']})  process: {state['process']}  health: {state['health']}%",
        f"allowed writes: {allowed}",
        f"next gate: {gate}",
        f"tasks: {state['tasks']['done']}/{state['tasks']['total']} done ({state['tasks']['bugfix']} BF) · implemented by: {', '.join(state['implemented_by']) or '—'} (a reviewer in this list = self-review)",
        f"bugs: {state['bugs']['open']} open · {state['bugs']['claimed']} claimed · {state['bugs']['verified']} verified",
        f"rules: history.md {'ON — entry before every commit' if state['history']['on'] else 'OFF — timeline from git at close'} ({state['history']['source']}) · additive-only · evidence before claims{_keys_segment(state['keys'])}",
        acc_line or "ids: call next_id before adding a BUG/T/BF · lint_artifacts before every commit",
        review_line or "ask: an ASK you cannot put to a human is an ASSUMPTION — record it in decisions.md",
        f"derived from files at {state['derived_at']} — the files are the truth, not this card",
    ]
    return "\n".join(lines)


CONTEXT_MAX = 2048
_FR_LINE_RE = re.compile(r"^\s*-\s*\*\*(FR-\d{3})\*\*:?\s*(.+?)\s*$", re.M)
_ACC_ROW_RE = re.compile(r"^\|\s*(AC-\d{3})\s*\|[^|]*\|[^|]*\|\s*([^|]*?)\s*\|", re.M)
_DECISION_ROW_RE = re.compile(r"^\|\s*(D-\d{3})\s*\|[^|]*\|\s*assumption\s*\|\s*([^|]*?)\s*\|\s*([^|]*?)\s*\|", re.M | re.I)


def _ac_outcomes(fd):
    """AC → outcome glyph from the latest acceptance round's table; {} when no round."""
    f = fd / ACCEPTANCE
    if not f.exists():
        return {}
    text = f.read_text(errors="replace")
    rounds = list(_ROUND_RE.finditer(text))
    last = text[rounds[-1].start():] if rounds else ""
    out = {}
    for m in _ACC_ROW_RE.finditer(last):
        o = m.group(2).lower()
        out[m.group(1)] = "✅" if "pass" in o else "❌" if "fail" in o else "👤" if "manual" in o else "⏸" if "defer" in o else "?"
    return out


def _context_md(fd, state):
    """specs/<feature>/context.md — the ≤ 2 KB state an agent reads first (references/
    preflight.md 5): phase card facts, FR / AC status, open rulings, what to read next and what
    is cold. Generated; never edited by hand."""
    f = state["feature"]
    closed = state["status"] == "closed"
    tasks = _parse_tasks((fd / "tasks.md").read_text(errors="replace")) if (fd / "tasks.md").exists() else []
    bugs = _parse_bugs((fd / "bugs.md").read_text(errors="replace")) if (fd / "bugs.md").exists() else []
    card = _phase_card(state).splitlines()
    lines = [f"# Context — {f} · generated by spec-kit (`mcp_spec_kit_get_next_actions`), do not edit", ""]
    if closed:
        lines += ["**COLD** — closed; the outcome lives in close.md, change-record.md, the ADRs, the design docs and AGENTS.md. Load nothing here for another feature.", ""]
    lines += [card[1].strip(), card[4].strip(), card[5].strip(), "next: " + card[3].split(": ", 1)[1], "writes: " + card[2].split(": ", 1)[1]]
    for extra in card[7:9]:
        if extra.startswith(("acceptance:", "final review:")):
            lines.append(extra.strip())
    frs = _FR_LINE_RE.findall((fd / "spec.md").read_text(errors="replace")) if (fd / "spec.md").exists() else []
    acs = _parse_acs(fd)
    if frs or acs:
        lines += ["", "## Requirements"]
        lines += [f"- {i} {t[:70]}" for i, t in frs[:10]] + ([f"- … +{len(frs) - 10} FRs"] if len(frs) > 10 else [])
        if acs:
            o = _ac_outcomes(fd)
            lines.append("ACs: " + " · ".join(f"{a['id']} {o.get(a['id'], '—')}" for a in acs[:12]) + (" (latest acceptance round)" if o else " (not run)"))
    rulings = _DECISION_ROW_RE.findall((fd / "decisions.md").read_text(errors="replace")) if (fd / "decisions.md").exists() else []
    lines += ["", "## Open rulings (assumptions awaiting a human)"]
    lines += [f"- {d} ({ph}): {q[:80]}" for d, ph, q in rulings[:5]] or ["none"]
    open_t = [t["id"] for t in tasks if not t["done"]]
    open_b = [b["id"] for b in bugs if b["status"] in ("open", "in-progress", "claimed")]
    live = ["spec.md", "plan.md §Current Design", "tasks.md" + (f" (open: {' '.join(open_t[:8])}{' …' if len(open_t) > 8 else ''})" if open_t else ""),
            "bugs.md" + (f" (open: {' '.join(open_b[:6])})" if open_b else ""), ACCEPTANCE, FINAL_REVIEW, "decisions.md"]
    live = [x for x in live if (fd / x.split(" ")[0]).exists()]
    cold = [n for n in ("bugs-archive.md", "history-archive.md", "review-archive.md", "history.md") if (fd / n).exists()]
    ev = len(list((fd / "evidence").glob("*"))) if (fd / "evidence").is_dir() else 0
    lines += ["", "## Read next — only what the phase needs", " · ".join(live) or "—",
              "Cold (forensics only, never by default): " + (" · ".join(cold + ([f"evidence/ ({ev} files)"] if ev else [])) or "—")]
    text = "\n".join(lines) + "\n"
    if len(text.encode()) > CONTEXT_MAX:
        text = text.encode()[:CONTEXT_MAX - 2].decode(errors="ignore").rstrip() + " …\n"
    return text


def _write_context(fd, state):
    """Refresh context.md when its content changed (no timestamp inside → no churn)."""
    text = _context_md(fd, state)
    f = fd / "context.md"
    if not f.exists() or f.read_text(errors="replace") != text:
        f.write_text(text)
        return True
    return False


def _json(obj):
    return json.dumps(obj, ensure_ascii=False)


def _not_found(feature):
    available = sorted(d.name for d in SPECS_DIR.iterdir() if d.is_dir() and not d.name.startswith(".")) if SPECS_DIR.is_dir() else []
    return _json({"error": f"Feature '{feature}' not found", "available_features": available})


mcp = FastMCP("spec-kit-workflow")


# ── Project-level tools ────────────────────────────────────────────────────


@mcp.tool(name="project_status")
def project_status() -> str:
    """Project-level status derived from files: constitution present?, feature count,
    whether a legacy specs/.spec-kit/state.json still exists (it is ignored — delete it).
    """
    features = sorted(d.name for d in SPECS_DIR.iterdir() if d.is_dir() and not d.name.startswith(".")) if SPECS_DIR.is_dir() else []
    conv = _conventions()
    hints = []
    if conv.get("epics_dir") and (conv.get("epics_index") or "on").lower() == "on" and Path(conv["epics_dir"]).is_dir() \
            and not (Path(conv["epics_dir"]) / "README.md").exists() and any(Path(conv["epics_dir"]).glob("*/epic.md")):
        hints.append(f"epics_index is on but {conv['epics_dir']}/README.md is missing — create it from epics-index-template.md (spec-kit epic status)")
    if not conv.get("epics_dir"):
        by_epic = {}
        for f in features:
            e = _epic_of(SPECS_DIR / f)
            if e:
                by_epic.setdefault(e, []).append(f)
        for e, fs in by_epic.items():
            if len(fs) >= 3:
                hints.append(f"{len(fs)} specs name epic '{e}' but no epics_dir is set — consider an epic plan (spec-kit epic {e})")
    if conv.get("design_dir"):
        dd = Path(conv["design_dir"])
        missing = [n for n in ("system.md", "README.md") if not (dd / n).exists()]
        if missing:
            hints.append(f"design_dir {dd} has no {' / '.join(missing)} — run 'spec-kit design map' (system view, module map, module docs, ADRs)")
    if not conv.get("design_dir"):
        by_module = {}
        for f in features:
            fd = SPECS_DIR / f
            if any((fd / c).exists() for c in CLOSE_DOCS):
                for m in _modules_of(fd):
                    by_module.setdefault(m, []).append(f)
        for m, fs in by_module.items():
            if len(fs) >= 3:
                hints.append(f"{len(fs)} closed features name module '{m}' but no design_dir is set — consider a module design doc (spec-kit design {m})")
    epics = []
    if conv.get("epics_dir") and Path(conv["epics_dir"]).is_dir():
        for d in sorted(p for p in Path(conv["epics_dir"]).iterdir() if p.is_dir() and ((p / "epic.md").exists() or (p / "features.md").exists())):
            etext = (d / "epic.md").read_text(errors="replace") if (d / "epic.md").exists() else ""
            ftext = (d / "features.md").read_text(errors="replace") if (d / "features.md").exists() else ""
            sm = _EPIC_STATUS_RE.search(etext)
            status = sm.group(1).lower() if sm else None
            open_fu = [r["id"] for r in _epic_followups(d / "features.md") if r["open"]]
            epics.append({"epic": d.name, "status": status, "follow_ups_open": open_fu})
            if status == "closed" and open_fu:
                hints.append(f"epic {d.name} is closed with unresolved follow-up(s) {', '.join(open_fu)} — E6 cannot close with one open: give each a target row or 'dropped' with the owner's words")
            if _compliance() == "baseline":
                header = next((l for l in ftext.splitlines() if l.lstrip().startswith("|") and "Feature" in l), "")
                if ftext and "security" not in header.lower():
                    hints.append(f"compliance: baseline — {d.name}/features.md has no Security column (each row carries its expected security level)")
                section = etext.split("## Security & Privacy", 1)[1].split("\n## ", 1)[0] if "## Security & Privacy" in etext else ""
                answers = [l.strip().strip("|").split("|")[-1].strip() for l in section.splitlines()
                           if l.lstrip().startswith("|") and not re.match(r"\s*\|[\s|:-]+\|\s*$", l) and "Question" not in l]
                if etext and not any(answers):
                    hints.append(f"compliance: baseline — {d.name}/epic.md Security & Privacy table is empty; 'None — because …' is an answer, an empty cell is not")
    cstate = _constitution_state()
    if cstate and (cstate["principles"] < 11 or not cstate["rigor_key"]):
        hints.append(f"specs/constitution.md answers {cstate['principles']} of 12 principles{'' if cstate['rigor_key'] else ' and git-conventions has no rigor: key'} — "
                     f"'spec-kit constitution' can amend it, asking only what is missing ({', '.join(cstate['missing'][:12]) or 'the rigor'}); nothing is rewritten")
    if cstate and _project_rigor() == "mvp" and cstate["rigor_key"] and not cstate["graduation"]:
        hints.append("rigor mvp — record 'Graduation:' in the constitution: what moves the project to standard (paying users, production data); the change applies to features specified after it")
    delivery = _delivery()
    if cstate and delivery["unanswered"]:
        hints.append(f"delivery questions unanswered ({', '.join(delivery['unanswered'])}) — 'spec-kit constitution' asks them once (pipeline, base branch and merge, deployment, how the running product is tested end to end) so no feature has to")
    return _json({
        "version": 3,
        "delivery": delivery,
        "constitution_state": cstate,
        "profile": _profile(),
        "epics": epics,
        "epics_dir": conv.get("epics_dir"),
        "design_dir": conv.get("design_dir"),
        "rigor": _project_rigor(),
        "compliance": _compliance(),
        "hints": hints,
        "constitution": "present" if (SPECS_DIR / "constitution.md").exists() else "absent",
        "git_conventions": "present" if (SPECS_DIR / "git-conventions.md").exists() else "absent",
        "merge_checklist": "present" if (SPECS_DIR / "merge-checklist.md").exists() else "absent",
        "adr_dir": str(_adr_dir()) if _adr_dir() else None,
        "features": len(features),
        "legacy_state_file": LEGACY_STATE_FILE.exists(),
        "note": "state is derived from files on every call; nothing is persisted by this server",
    })


@mcp.tool(name="project_set_constitution")
def project_set_constitution(status: str = "present", principles: str = "") -> str:
    """Confirm the constitution after writing it. Nothing is stored: the call checks that
    specs/constitution.md exists (status 'present') or does not ('absent') and reports.

    Args:
        status: 'present' or 'absent' — must match the file on disk
        principles: Optional JSON object of parsed principles (validated, echoed back)
    """
    exists = (SPECS_DIR / "constitution.md").exists()
    actual = "present" if exists else "absent"
    parsed = {}
    if principles:
        try:
            parsed = json.loads(principles)
        except json.JSONDecodeError:
            return _json({"error": "principles must be valid JSON object", "constitution": actual})
    if status != actual:
        return _json({"error": f"specs/constitution.md is {actual} on disk, not '{status}' — write the file first", "constitution": actual})
    return _json({"success": True, "constitution": actual, "principles": parsed})


# ── Feature tools ──────────────────────────────────────────────────────────


@mcp.tool(name="init_feature")
def init_feature(feature: str, name: str = None, mode: str = "specify") -> str:
    """Create specs/<feature>/. history.md is written only when the project default is
    `history: always`; otherwise specify creates it once the size is known (large → L only).
    Fails if the directory exists.

    Args:
        feature: Feature ID (e.g., 003-user-auth)
        name: Human-readable name (defaults to feature ID)
        mode: specify, bugfix, or reopen (recorded in the history header only)
    """
    fd = _feature_dir(feature)
    if fd.exists():
        return _json({"error": f"Feature '{feature}' already exists", "state": _derive(feature)})
    fd.mkdir(parents=True)
    if (_conventions().get("history") or "large").lower() == "always":
        (fd / "history.md").write_text(f"# Process History: {name or feature}\n\n> mode: {mode} · created {_now()}\n")
    else:
        (fd / ".gitkeep").write_text("")
    return _json({"success": True, "state": _derive(feature)})


@mcp.tool(name="get_feature_state")
def get_feature_state(feature: str) -> str:
    """Derive the feature's phase, status, artifacts, task and bug counts from its files.

    Args:
        feature: Feature ID
    """
    state = _derive(feature)
    if state is None:
        return _not_found(feature)
    return _json({"state": state, "phase_card": _phase_card(state)})


@mcp.tool(name="get_next_actions")
def get_next_actions(feature: str) -> str:
    """Available actions from the derived phase, plus the ten-line PHASE CARD. Call this
    after context compaction and before any write.

    Args:
        feature: Feature ID
    """
    state = _derive(feature)
    if state is None:
        return _not_found(feature)
    phase, status = state["current_phase"], state["status"]
    _write_context(_feature_dir(feature), state)
    actions = []
    if status == "closed":
        actions.append({"action": "reopen_feature", "description": "Reopen for bugfixing (log bugs via spec-kit-test first)"})
    elif phase < 6:
        nxt = phase + 1
        ok, reason = _validate_phase(state, nxt)
        a = {"action": f"advance_to_{PHASES[nxt]['name']}", "phase": nxt,
             "description": f"Advance to phase {nxt} ({PHASES[nxt]['name']})"}
        if not ok:
            a.update({"blocked": True, "reason": reason})
        actions.append(a)
    if state["bugs"]["open"]:
        actions.append({"action": "bugfix", "description": f"'bugfix {feature}' — {state['bugs']['open']} open bug(s)"})
    if state["bugs"]["claimed"]:
        actions.append({"action": "verify", "description": f"{state['bugs']['claimed']} claimed bug(s) need an oracle (user / ci / review:<other-agent>)"})
    acc_problem = _acceptance_problem(_feature_dir(feature)) if phase == 5 else None
    review_problem = _final_review_problem(state["final_review"]) if phase == 5 else None
    after = state["keys"]["acceptance_run"] == "after-review"
    review_action = ({"action": "owner_decision", "description": review_problem} if (state["final_review"] or {}).get("at_cap")
                     else {"action": "final_review", "description": f"Run the final (merge-readiness) review — {review_problem}"})
    if phase == 4 and (state["final_review"] or {}).get("at_cap"):
        # fix tasks are open (premerge_findings: tasks) but the cap is reached: the owner decides first
        actions.insert(0, {"action": "owner_decision", "description": _final_review_problem(state["final_review"])})
    if after:
        # references/rigor.md: final review → one fix batch → ONE acceptance round on the final code commit
        if review_problem and not state["bugs"]["open"]:
            actions.append(review_action)
        elif acc_problem and not review_problem:
            actions.append({"action": "accept", "description": f"Run the one acceptance round on the final code commit — {acc_problem}"})
    else:
        if acc_problem:
            actions.append({"action": "accept", "description": f"Run the acceptance loop — {acc_problem}"})
        if review_problem and not state["bugs"]["open"] and not acc_problem:
            actions.append(review_action)
    if phase == 6 and status != "closed":
        actions.append({"action": "close_feature", "description": "Write close.md / implementation-summary.md"})
    return _json({"current_phase": phase, "phase_name": state["phase_name"], "status": status,
                  "available_actions": actions, "phase_card": _phase_card(state)})


def _validate_phase(state, to_phase):
    fd = _feature_dir(state["feature"])
    for art in PREREQUISITES.get(to_phase, []):
        if not (fd / art).exists():
            return False, f"Prerequisite not met: {art} must exist"
    if to_phase == 6:
        bugs_file = fd / "bugs.md"
        if bugs_file.exists():
            bugs = _parse_bugs(bugs_file.read_text(errors="replace"))
            blocking = [b["id"] for b in bugs if b["status"] in ("open", "in-progress")]
            if blocking:
                return False, f"Prerequisite not met: open bugs {blocking} — run bugfix first"
        gates = [_acceptance_problem(fd), _final_review_problem(_final_review(fd))]
        if _keys()["acceptance_run"] == "after-review":
            gates.reverse()   # the review comes first, the one acceptance round after it
        problem = gates[0] or gates[1]
        if problem:
            return False, f"Prerequisite not met: {problem}"
    return True, None


@mcp.tool(name="advance_phase")
def advance_phase(feature: str, from_phase: int, artifacts_created: list[str] = None) -> str:
    """Validate that the feature may leave `from_phase`: the derived phase must be
    from_phase (or already from_phase + 1, since the artifacts were just written) and
    every artifact named in artifacts_created plus the next phase's prerequisites must
    exist on disk. Nothing is written — the artifacts ARE the state.

    Args:
        feature: Feature ID
        from_phase: The phase the skill believes it is completing
        artifacts_created: Artifact files the skill wrote (verified to exist)
    """
    artifacts_created = artifacts_created or []
    state = _derive(feature)
    if state is None:
        return _not_found(feature)
    if from_phase == 0:
        return _json({"error": "Phase 0 (constitution) is project-level — use project_set_constitution"})
    if state["status"] == "closed":
        return _json({"error": f"Feature '{feature}' is closed — use reopen"})
    # The skill calls this AFTER writing its artifacts, so the files may already
    # place the feature in from_phase + 1. Anything else is a mismatch.
    if state["current_phase"] not in (from_phase, from_phase + 1):
        return _json({"error": f"Phase mismatch: expected {from_phase}, derived phase is {state['current_phase']} ({state['phase_name']}) from the files on disk"})
    fd = _feature_dir(feature)
    missing = [a for a in artifacts_created if not (fd / a).exists()]
    if missing:
        return _json({"error": f"artifacts_created not on disk: {missing} — write the file before syncing"})
    to_phase = from_phase + 1
    ok, reason = _validate_phase(state, to_phase)
    if not ok:
        return _json({"error": reason})
    # Re-derive: the written artifacts may already move the feature forward.
    after = _derive(feature)
    return _json({"success": True, "from_phase": from_phase, "to_phase": to_phase,
                  "phase_name": PHASES[to_phase]["name"], "artifacts_verified": artifacts_created,
                  "state": after, "phase_card": _phase_card(after)})


@mcp.tool(name="list_features")
def list_features() -> str:
    """List every specs/<feature>/ directory with derived phase, status and bug counts."""
    if not SPECS_DIR.is_dir():
        return _json({"error": "specs/ directory not found"})
    result = []
    for d in sorted(SPECS_DIR.iterdir()):
        if d.is_dir() and not d.name.startswith("."):
            s = _derive(d.name)
            result.append({"feature": d.name, "phase": s["current_phase"], "phase_name": s["phase_name"],
                           "status": s["status"], "open_bugs": s["bugs"]["open"], "claimed_bugs": s["bugs"]["claimed"]})
    return _json({"features": result})


@mcp.tool(name="reopen_feature")
def reopen_feature(feature: str) -> str:
    """Check that a feature can be reopened (it must be closed on disk) and return the
    reopen branch pattern. Reopening is materialised by logging an open bug in bugs.md
    via spec-kit-test — this call writes nothing.

    Args:
        feature: Feature ID
    """
    state = _derive(feature)
    if state is None:
        return _not_found(feature)
    if state["status"] not in ("closed", "reopened"):
        return _json({"error": f"Feature '{feature}' is not closed (status: {state['status']})"})
    return _json({"success": True, "feature": feature, "status": state["status"],
                  "next": "Log the bug(s) in bugs.md via spec-kit-test (Status: open), then run 'bugfix [feature]'",
                  "branch_hint": "{original_prefix}/" + feature + "{reopen_suffix}"})


@mcp.tool(name="close_feature")
def close_feature(feature: str) -> str:
    """Validate the close: a close document exists with an `## Architecture Decisions`
    section and change-record.md is present, the latest acceptance round PASSes on the current code (when spec.md has ACs), the final review's latest verdict is READY / READY-WITH-FOLLOWUPS and no code
    changed after its reviewed commit, no bug is open/in-progress, and every verified bug
    carries a Verified-by oracle. Reports claimed-unverified bugs. Writes nothing.

    Args:
        feature: Feature ID
    """
    state = _derive(feature)
    if state is None:
        return _not_found(feature)
    fd = _feature_dir(feature)
    if not any((fd / c).exists() for c in CLOSE_DOCS):
        return _json({"error": f"Feature '{feature}' has no close.md / implementation-summary.md — write it first (phase {state['current_phase']})"})
    problems = []
    unverified = []
    close_text = "".join((fd / c).read_text(errors="replace") for c in CLOSE_DOCS if (fd / c).exists())
    if "## Architecture Decisions" not in close_text:
        problems.append("close document has no '## Architecture Decisions' section (write 'none met the ADR bar' if so)")
    if not (fd / "change-record.md").exists() and (_process(fd) == 3 or _security_of(fd) == "high"):
        problems.append("change-record.md missing — required at P3 and Security high (rigor.md, compliance.md §6)")
    for problem in (_acceptance_problem(fd), _final_review_problem(_final_review(fd))):
        if problem:
            problems.append(problem)
    if (fd / "bugs.md").exists():
        for b in _parse_bugs((fd / "bugs.md").read_text(errors="replace")):
            if b["status"] in ("open", "in-progress"):
                problems.append(f"{b['id']} is {b['status']}")
            elif b["status"] == "claimed":
                unverified.append(b["id"])
            elif b["status"] == "verified" and not VERIFIED_BY_RE.match(b["verified_by"]):
                problems.append(f"{b['id']} is verified without a Verified-by oracle")
    facts = state["facts"] or _facts(fd, [], [])
    if _keys()["ci_before_pr"] == "required" and not facts["ci"]:
        problems.append("ci_before_pr: required — the latest final-review round cites no ci:<run> for the reviewed commit; the pipeline passes on the branch before the PR is opened")
    if problems:
        return _json({"error": "Cannot close: " + "; ".join(problems), "facts": facts})
    return _json({"success": True, "feature": feature, "status": "closed",
                  "facts": facts, "facts_md": _facts_md(facts),
                  "claimed_unverified": unverified,
                  "note": "list claimed_unverified bugs in the close document" if unverified else "all bugs verified or superseded"})


@mcp.tool(name="update_artifact")
def update_artifact(feature: str, artifact: str, status: str = "present") -> str:
    """Confirm an artifact's status against disk after writing it. 'present'/'verified'
    require the file to exist; 'absent' requires it not to. Nothing is stored.

    Args:
        feature: Feature ID
        artifact: Artifact filename (e.g., spec.md, plan.md)
        status: present, absent, or verified
    """
    state = _derive(feature)
    if state is None:
        return _not_found(feature)
    exists = (_feature_dir(feature) / artifact).exists()
    if status in ("present", "verified") and not exists:
        return _json({"error": f"{artifact} is not on disk — write it before syncing"})
    if status == "absent" and exists:
        return _json({"error": f"{artifact} exists on disk — it is not absent"})
    return _json({"success": True, "feature": feature, "artifact": artifact, "status": status})


@mcp.tool(name="auto_detect_features")
def auto_detect_features(feature: str = None) -> str:
    """Scan specs/ and report every feature's derived state. Also reports whether a legacy
    specs/.spec-kit/state.json is present (ignored; delete it and gitignore the directory).

    Args:
        feature: Optional feature ID to scan (scans all if omitted)
    """
    if not SPECS_DIR.is_dir():
        return _json({"error": "specs/ directory not found"})
    found = {}
    for d in sorted(SPECS_DIR.iterdir()):
        if d.is_dir() and not d.name.startswith(".") and (feature is None or d.name == feature):
            found[d.name] = _derive(d.name)
    return _json({
        "success": True,
        "features_detected": len(found),
        "features": list(found.keys()),
        "states": found,
        "project": {"constitution": "present" if (SPECS_DIR / "constitution.md").exists() else "absent"},
        "legacy_state_file": LEGACY_STATE_FILE.exists(),
    })


# ── Enforcement tools ──────────────────────────────────────────────────────


@mcp.tool(name="next_id")
def next_id(feature: str, kind: str) -> str:
    """Allocate the next sequential id by scanning the files: kind 'BUG' (bugs.md),
    'T' (tasks.md T###) or 'BF' (tasks.md BF-###). Call before adding an entry.

    Args:
        feature: Feature ID
        kind: BUG | T | BF | AC | ADR | EPIC (ADR scans the ADR directory, EPIC the epics_dir — neither reads the feature)
    """
    state = _derive(feature)
    if state is None:
        return _not_found(feature)
    fd = _feature_dir(feature)
    kind = kind.upper()
    if kind == "BUG":
        nums = [b["num"] for n in ("bugs.md", "bugs-archive.md") if (fd / n).exists() for b in _parse_bugs((fd / n).read_text(errors="replace"))]
        fmt = "BUG-{:03d}"
    elif kind == "AC":
        nums = [a["num"] for a in _parse_acs(fd)]
        fmt = "AC-{:03d}"
    elif kind == "ADR":
        adr_dir = _adr_dir()
        if adr_dir is None:
            return _json({"error": f"no ADR directory — set adr_dir in specs/git-conventions.md or create one of {list(ADR_DIR_CANDIDATES)}"})
        nums = [int(m.group(1)) for p in adr_dir.glob("*.md") for m in [re.match(r"(\d{3,4})-", p.name)] if m]
        n = (max(nums) + 1) if nums else 1
        return _json({"success": True, "kind": kind, "next_id": f"{n:04d}", "adr_dir": str(adr_dir), "existing": len(nums)})
    elif kind == "EPIC":
        epics_dir = _conventions().get("epics_dir")
        if not epics_dir:
            return _json({"error": "git-conventions.md sets no epics_dir — epics are not kept in this project"})
        nums = [int(m.group(1)) for p in Path(epics_dir).glob("*") for m in [re.match(r"(\d{2,6})-", p.name)] if m]
        n = (max(nums) + 1) if nums else 1
        return _json({"success": True, "kind": kind, "next_id": f"{n:03d}", "epics_dir": epics_dir, "existing": len(nums),
                      "note": "prefer the tracker's epic number (ADO / Jira) when one exists"})
    elif kind in ("T", "BF"):
        tasks = _parse_tasks((fd / "tasks.md").read_text(errors="replace")) if (fd / "tasks.md").exists() else []
        nums = [t["num"] for t in tasks if t["kind"] == kind]
        fmt = "T{:03d}" if kind == "T" else "BF-{:03d}"
    else:
        return _json({"error": "kind must be BUG, T, BF, AC, ADR or EPIC"})
    n = (max(nums) + 1) if nums else 1
    return _json({"success": True, "kind": kind, "next_id": fmt.format(n), "existing": len(nums)})


@mcp.tool(name="lint_artifacts")
def lint_artifacts(feature: str) -> str:
    """Lint bugs.md, tasks.md, history.md, spec.md ACs, acceptance.md and review-final.md
    against the spec-kit schema: status vocabulary, Verified-by on verified bugs, Evidence on claimed bugs,
    ascending ids, summary-table counts, probes per [SEAM], RED files per done [TEST],
    round headers, history header present. Returns findings; call before every commit.

    Args:
        feature: Feature ID
    """
    state = _derive(feature)
    if state is None:
        return _not_found(feature)
    fd = _feature_dir(feature)
    findings = []

    if (fd / "bugs.md").exists():
        text = (fd / "bugs.md").read_text(errors="replace")
        bugs = _parse_bugs(text)
        nums = [b["num"] for b in bugs]
        if nums != sorted(nums) or len(set(nums)) != len(nums):
            findings.append({"file": "bugs.md", "severity": "error", "msg": f"BUG ids not strictly ascending: {nums}"})
        for b in bugs:
            if b["raw_status"] not in BUG_STATUSES:
                sev = "warning" if b["raw_status"] in LEGACY_BUG_STATUSES else "error"
                findings.append({"file": "bugs.md", "severity": sev, "msg": f"{b['id']}: status '{b['raw_status'] or '(empty)'}' not in {sorted(BUG_STATUSES)}"})
            if b["status"] == "verified" and not VERIFIED_BY_RE.match(b["verified_by"]):
                findings.append({"file": "bugs.md", "severity": "error", "msg": f"{b['id']}: verified without Verified-by (user | ci:<id> | review:<agent>)"})
            if b["status"] == "claimed":
                blk = text.split(f"### {b['id']}:", 1)[1].split("\n### ", 1)[0]
                if not re.search(r"\*\*Evidence\*\*:\s*(?!\[)(output:|probe:)", blk):
                    findings.append({"file": "bugs.md", "severity": "warning", "msg": f"{b['id']}: claimed without Evidence (output:/probe:)"})
        if "## Summary" in text:
            summary = text.split("## Summary", 1)[1]
            rows = set(re.findall(r"^\| (BUG-\d+) ", summary, re.M))
            missing = [b["id"] for b in bugs if b["id"] not in rows]
            if missing:
                findings.append({"file": "bugs.md", "severity": "error", "msg": f"Summary table missing rows for {missing}"})
            tm = re.search(r"\*\*Total Bugs\*\*:\s*(\d+)", summary)
            if tm and int(tm.group(1)) != len(bugs):
                findings.append({"file": "bugs.md", "severity": "error", "msg": f"Total Bugs says {tm.group(1)}, found {len(bugs)}"})

    if (fd / "tasks.md").exists():
        tasks_text = (fd / "tasks.md").read_text(errors="replace")
        tasks = _parse_tasks(tasks_text)
        evidence = [p.name for p in (fd / "evidence").glob("*")] if (fd / "evidence").is_dir() else []
        rigor = _rigor(fd)[0]
        process = _process(fd)
        test_after = bool(_TEST_AFTER_RE.search(tasks_text))
        for line in tasks_text.splitlines():
            m = _TASK_RE.match(line)
            if not m or (_task_mark(m) or " ") not in "xX":
                continue
            tid = m.group("id")
            if "[SEAM]" in line and rigor != "mvp" and not any(e.startswith(f"{tid}-probe") for e in evidence):
                findings.append({"file": "tasks.md", "severity": "warning", "msg": f"{tid} [SEAM] marked done without evidence/{tid}-probe-*.txt"})
            if "[SEAM]" in line:
                fixtures = [t for t in _PATH_TOKEN_RE.findall(line) if _FIXTURE_RE.search(t) and "evidence/" not in t]
                cited = set(_PROBE_NAME_RE.findall(line))
                for fx in fixtures:
                    try:
                        if Path(fx).is_file() and Path(fx).stat().st_size < 1_000_000:
                            cited |= set(_PROBE_NAME_RE.findall(Path(fx).read_text(errors="replace")))
                    except OSError:
                        pass
                if fixtures and not any(c in evidence for c in cited):
                    findings.append({"file": "tasks.md", "severity": "error" if rigor == "regulated" else "warning",
                                     "msg": f"{tid} [SEAM] fixture {fixtures[0]} cites no probe file — name evidence/{tid}-probe-<seam>.txt on the task line (probe:…) or inside the fixture (references/evidence.md)"})
            if "[TEST]" in line and not test_after and not any("-red" in e for e in evidence) \
                    and (process == 3 or (process == 2 and "[AC-" in line) or "[SEC]" in line):
                findings.append({"file": "tasks.md", "severity": "warning", "msg": f"{tid} [TEST] marked done but no *-red* file in evidence/ ({'[SEC] at every level, compliance.md §6' if '[SEC]' in line else f'process P{process}, rigor.md'})"})
        for kind in ("T", "BF"):
            nums = [t["num"] for t in tasks if t["kind"] == kind]
            if nums != sorted(nums):
                findings.append({"file": "tasks.md", "severity": "error", "msg": f"{kind} ids not ascending: {nums}"})
            dup = {n for n in nums if nums.count(n) > 1}
            if dup:
                findings.append({"file": "tasks.md", "severity": "error", "msg": f"duplicate {kind} ids: {sorted(dup)}"})

    if (fd / "plan.md").exists() and any((fd / c).exists() for c in CLOSE_DOCS):
        if "## Current Design" not in (fd / "plan.md").read_text(errors="replace"):
            findings.append({"file": "plan.md", "severity": "warning", "msg": "closed feature without a '## Current Design' section — regenerate it at close"})

    if (fd / FINAL_REVIEW).exists():
        text = (fd / FINAL_REVIEW).read_text(errors="replace")
        rounds = list(_ROUND_RE.finditer(text))
        if not rounds:
            findings.append({"file": FINAL_REVIEW, "severity": "error", "msg": "no '## Round N — <date>' section"})
        for i, m in enumerate(rounds):
            body = text[m.start():rounds[i + 1].start() if i + 1 < len(rounds) else len(text)]
            if not _VERDICT_RE.search(body):
                findings.append({"file": FINAL_REVIEW, "severity": "error", "msg": f"Round {m.group(1)}: no '**Verdict**: READY | READY-WITH-FOLLOWUPS | AWAITING-OWNER | NOT READY'"})
            if not _REVIEWED_COMMIT_RE.search(body):
                findings.append({"file": FINAL_REVIEW, "severity": "error", "msg": f"Round {m.group(1)}: no '**Reviewed-commit**: <sha>'"})
        authors = _implemented_by(fd)
        for lm in _REVIEW_LABEL_RE.finditer(text):
            if lm.group(1).lower() in authors:
                findings.append({"file": FINAL_REVIEW, "severity": "warning", "msg": f"round labelled review:{lm.group(1)} but {lm.group(1)} implemented this feature ({', '.join(authors)}) — label it self-review (references/evidence.md)"})
        # archive_feature moves the earlier rounds to review-archive.md — the numbering spans both
        arch = fd / "review-archive.md"
        archived = [int(m.group(1)) for m in _ROUND_RE.finditer(arch.read_text(errors="replace"))] if arch.exists() else []
        nums = archived + [int(m.group(1)) for m in rounds]
        if nums != list(range(1, len(nums) + 1)):
            findings.append({"file": FINAL_REVIEW, "severity": "error", "msg": f"rounds not numbered 1..N (review-archive.md + {FINAL_REVIEW}): {nums}"})

    acs = _parse_acs(fd)
    if acs:
        nums = [a["num"] for a in acs]
        if nums != sorted(nums) or len(set(nums)) != len(nums):
            findings.append({"file": "spec.md", "severity": "error", "msg": f"AC ids not strictly ascending: {nums}"})
        for a in acs:
            if a["level"] not in AC_LEVELS:
                findings.append({"file": "spec.md", "severity": "error", "msg": f"{a['id']}: 'Verify: <{'|'.join(AC_LEVELS)}>' missing or unknown ({a['level']})"})
            elif a["level"] in AC_REASON_LEVELS and not a["reason"]:
                findings.append({"file": "spec.md", "severity": "error", "msg": f"{a['id']}: Verify: {a['level']} needs a reason — 'Verify: {a['level']} (why no lower level can prove it)'"})
        spec_text = (fd / "spec.md").read_text(errors="replace")
        frs = sorted(set(re.findall(r"\*\*(FR-\d{3})\*\*", spec_text)))
        covered = {fr for a in acs for fr in a["frs"]}
        uncovered = [fr for fr in frs if fr not in covered]
        if uncovered:
            findings.append({"file": "spec.md", "severity": "warning", "msg": f"FRs no acceptance criterion names: {uncovered}"})
        if (fd / "tasks.md").exists():
            tagged = _ac_test_tasks(fd)
            known = {a["id"] for a in acs}
            for ac in sorted(set(tagged) - known):
                findings.append({"file": "tasks.md", "severity": "error", "msg": f"[{ac}] tagged on a task but not defined in spec.md"})
            for a in acs:
                if a["level"] in AC_TEST_LEVELS and a["id"] not in tagged:
                    findings.append({"file": "tasks.md", "severity": "error", "msg": f"{a['id']} (Verify: {a['level']}) has no '[TEST] [{a['id']}]' task"})
        changed = _frozen_changed(fd)
        if changed:
            findings.append({"file": FREEZE_FILE, "severity": "error", "msg": f"frozen acceptance tests changed: {changed} — revert, or re-freeze with the user's approval (acceptance_freeze refreeze=true)"})
        drift = _changed_since_red(fd)
        if drift:
            findings.append({"file": FREEZE_FILE, "severity": "warning", "msg": f"AC tests changed since RED: {drift} — test_freeze: diff: the final review reads their diff (git log -p -- <file>) and says whether a change weakens a criterion"})

    if (fd / ACCEPTANCE).exists():
        text = (fd / ACCEPTANCE).read_text(errors="replace")
        rounds = list(_ROUND_RE.finditer(text))
        for i, m in enumerate(rounds):
            body = text[m.start():rounds[i + 1].start() if i + 1 < len(rounds) else len(text)]
            if not _ACC_RESULT_RE.search(body):
                findings.append({"file": ACCEPTANCE, "severity": "error", "msg": f"Round {m.group(1)}: no '**Result**: PASS | FAIL | STOPPED'"})
            if not _ACC_COMMIT_RE.search(body):
                findings.append({"file": ACCEPTANCE, "severity": "error", "msg": f"Round {m.group(1)}: no '**Commit**: <sha>'"})

    if "spec.md" in state["artifacts"] and state["artifacts"]["spec.md"] == "present" and not state["size_declared"]:
        findings.append({"file": "spec.md", "severity": "warning", "msg": "no '**Size**: S | M | L' header line — treated as M"})

    conv = _conventions()
    epic = _epic_of(fd)
    if epic:
        epics_dir = conv.get("epics_dir")
        if not epics_dir:
            findings.append({"file": "spec.md", "severity": "warning", "msg": f"**Epic**: {epic} but git-conventions.md sets no epics_dir — add it or drop the line"})
        elif (ef := _epic_features_file(epics_dir, epic)) is None:
            findings.append({"file": "spec.md", "severity": "warning", "msg": f"**Epic**: {epic} names {epics_dir}/{epic}/features.md which does not exist — run 'spec-kit epic {epic}' (E1–E3)"})
        elif feature not in ef.read_text(errors="replace"):
            findings.append({"file": str(ef), "severity": "warning", "msg": f"epic {epic} has no row for {feature} — add it (spec-kit-epic status)"})
    defaults = _epic_defaults(fd)
    ruled = "feature defaults" in ((fd / "decisions.md").read_text(errors="replace").lower() if (fd / "decisions.md").exists() else "")
    if defaults.get("size") and SIZES.index(state["size"]) > SIZES.index(defaults["size"]) and not ruled:
        findings.append({"file": "spec.md", "severity": "warning", "msg": f"size {state['size']} is above the epic's Feature defaults ceiling {defaults['size']} — split the feature, or record the owner's ruling in decisions.md (naming the Feature defaults)"})
    sec_now = _security_of(fd)
    if defaults.get("security") and sec_now in SECURITY_LEVELS and SECURITY_LEVELS.index(sec_now) < SECURITY_LEVELS.index(defaults["security"]) and not ruled:
        findings.append({"file": "spec.md", "severity": "warning", "msg": f"Security {sec_now} is below the epic's Feature defaults floor {defaults['security']} — raise it, or record the owner's ruling in decisions.md (naming the Feature defaults)"})
    if epic and conv.get("epics_dir") and any((fd / c).exists() for c in CLOSE_DOCS):
        ef2 = _epic_features_file(conv["epics_dir"], epic)
        deferred = (state["facts"] or {}).get("follow_ups") or []
        if ef2 and deferred and not any(feature in r["from"] for r in _epic_followups(ef2)):
            findings.append({"file": str(ef2), "severity": "warning", "msg": f"{len(deferred)} deferred finding(s) of {feature} but the epic's '## Follow-ups' has no row from it — one row per finding: id, from feature, finding, target row or dropped"})
    for module in _modules_of(fd):
        design_dir = conv.get("design_dir")
        if not design_dir:
            findings.append({"file": "plan.md", "severity": "warning", "msg": f"**Modules**: {module} but git-conventions.md sets no design_dir — add it or drop the line"})
            break
        if not (Path(design_dir) / f"{module}.md").exists():
            findings.append({"file": "plan.md", "severity": "warning", "msg": f"module {module} has no {design_dir}/{module}.md — the close cannot patch it (spec-kit design {module})"})

    process = _process(fd)
    if (fd / FINAL_REVIEW).exists():
        rtext = (fd / FINAL_REVIEW).read_text(errors="replace")
        rr = list(_ROUND_RE.finditer(rtext))
        last = rtext[rr[-1].start():] if rr else ""
        if rr and process == 1 and _parse_acs(fd) and not (fd / ACCEPTANCE).exists() and not _ORACLE_RE.search(last):
            findings.append({"file": FINAL_REVIEW, "severity": "warning", "msg": "P1 without acceptance.md — the latest round must name the oracle (output:<file>, ci:<id> or the user's quoted words) (references/rigor.md floor)"})
        if rr and (n := len([l for l in last.splitlines() if l.strip()])) > REVIEW_LINE_CAP[process]:
            findings.append({"file": FINAL_REVIEW, "severity": "warning", "msg": f"latest round is {n} lines, cap {REVIEW_LINE_CAP[process]} at P{process} — exceptions only; round N+1 records the delta (rigor.md)"})
    for name in ("history.md", "bugs.md", FINAL_REVIEW, "plan.md"):
        if (fd / name).exists() and (fd / name).stat().st_size > ARCHIVE_WARN_BYTES:
            findings.append({"file": name, "severity": "warning", "msg": f"{(fd / name).stat().st_size // 1024} KB — archive earlier rounds / closed entries (rigor.md Archive; *-archive.md)"})
    if _review_run() != "local" and (fd / FINAL_REVIEW).exists():
        rtext = (fd / FINAL_REVIEW).read_text(errors="replace")
        rr = list(_ROUND_RE.finditer(rtext))
        if rr and not re.search(r"\bci:\S", rtext[rr[-1].start():]):
            findings.append({"file": FINAL_REVIEW, "severity": "warning", "msg": f"review_run: {_review_run()} but the latest round cites no ci:<run> — CI evidence first, local runs only for what CI did not run (review full procedure, CI RUN)"})
    regulated = _rigor(fd)[0] == "regulated"
    header = _ROUND_RE.search(_last_round_text(fd, FINAL_REVIEW))
    if header and "final_review" in state["keys"]["set"]:
        h, want = header.group(0), state["keys"]["final_review"]
        label = _ROUND_REVIEWER_RE.search(h)
        other = bool(label) and label.group(1).lower().startswith("review:")
        fresh = bool(re.search(r"fresh context:\s*yes", h, re.I))
        if want == "other-agent" and not other:
            findings.append({"file": FINAL_REVIEW, "severity": "error" if regulated else "warning", "msg": f"final_review: other-agent but the latest round is '{label.group(1) if label else 'unlabelled'}' — it must be another agent's review (review:<agent>, an agent that did not implement)"})
        if want == "fresh" and not (other or fresh):
            findings.append({"file": FINAL_REVIEW, "severity": "warning", "msg": "final_review: fresh but the latest round is neither review:<other-agent> nor 'self-review by <agent> (fresh context: yes)'"})
        if want != "self-check" and not _ROUND_MODEL_RE.search(h):
            findings.append({"file": FINAL_REVIEW, "severity": "error" if regulated else "warning", "msg": "the latest round header names no model: — append '· model: <model id>' (who reviewed is part of the record)"})
    if header and regulated and _review_run() != "local" and not any((fd / c).exists() for c in CLOSE_DOCS):
        ci_file, reviewed = fd / "evidence" / "final-ci.txt", _REVIEWED_COMMIT_RE.search(_last_round_text(fd, FINAL_REVIEW))
        if not ci_file.exists():
            findings.append({"file": "evidence/final-ci.txt", "severity": "error", "msg": f"review_run: {_review_run()} — evidence/final-ci.txt is missing: the per-job results and the source commit (CI runs expire; the committed summary is the record)"})
        elif reviewed and reviewed.group(1)[:7] not in ci_file.read_text(errors="replace"):
            findings.append({"file": "evidence/final-ci.txt", "severity": "error", "msg": f"evidence/final-ci.txt does not name the reviewed commit {reviewed.group(1)} — a run on another commit is not evidence"})
    images = sorted(p.name for p in (fd / "evidence").glob("*") if p.suffix.lower() in _IMAGE_EXT) if (fd / "evidence").is_dir() else []
    if images and "evidence_images" in state["keys"]["set"]:
        if state["keys"]["evidence_images"] == "external":
            findings.append({"file": "evidence/", "severity": "warning", "msg": f"evidence_images: external — {len(images)} image(s) in evidence/ ({', '.join(images[:5])}): keep them outside git and link them in the round"})
        elif regulated:
            cited = "".join((fd / n).read_text(errors="replace") for n in (ACCEPTANCE, FINAL_REVIEW) if (fd / n).exists())
            loose = [i for i in images if i not in cited]
            if loose:
                findings.append({"file": "evidence/", "severity": "warning", "msg": f"evidence_images: commit — rigor regulated commits only what a manual AC cites; not cited in acceptance.md / review-final.md: {', '.join(loose[:5])}"})
    if regulated and any((fd / c).exists() for c in CLOSE_DOCS) and "## Facts" not in "".join((fd / c).read_text(errors="replace") for c in CLOSE_DOCS if (fd / c).exists()):
        findings.append({"file": "close.md", "severity": "warning", "msg": "close document has no '## Facts' block — paste facts_md from mcp_spec_kit_close_feature (CI id, reviewer and model per round, who verified each bug, follow-ups, unconfirmed assumptions)"})
    e2e_acs = [a["id"] for a in _parse_acs(fd) if a["level"] == "e2e"]
    if e2e_acs and not any((fd / c).exists() for c in CLOSE_DOCS):
        if "e2e_env" in state["keys"]["set"] and state["keys"]["e2e_env"] == "none":
            findings.append({"file": "spec.md", "severity": "warning", "msg": f"{', '.join(e2e_acs)} are Verify: e2e but e2e_env: none — the project has no end-to-end harness: prove them at a lower level, or `manual` with the user's words"})
        elif not _checklist()[0].get("acceptance_e2e"):
            findings.append({"file": "specs/merge-checklist.md", "severity": "warning", "msg": f"{', '.join(e2e_acs)} are Verify: e2e but the merge checklist has no acceptance_e2e command — nothing can run them (spec-kit constitution: delivery questions; references/acceptance.md §5)"})
    pending = _assumptions(fd)
    if _decisions(fd)[1] and pending["unset"]:
        findings.append({"file": "decisions.md", "severity": "warning", "msg": f"assumption(s) {pending['unset']} without 'Confirm at' (demo | final-review) — a blocking question is asked now; everything else names the checkpoint that confirms it (references/preflight.md 6)"})
    demo = state["keys"]["demo_checkpoint"]
    if demo != "off" and (fd / "tasks.md").exists() and not any((fd / c).exists() for c in CLOSE_DOCS):
        ttext = (fd / "tasks.md").read_text(errors="replace")
        demo_lines = [l for l in ttext.splitlines() if "[DEMO]" in l and _TASK_RE.match(l)]
        ui_globs = state["keys"]["trigger_paths"].get("ui", [])
        has_ui = any(a["level"] in ("component", "e2e", "manual") for a in _parse_acs(fd)) or bool(ui_globs and _matching(_PATH_TOKEN_RE.findall(ttext), ui_globs))
        if not demo_lines and _parse_tasks(ttext) and (demo == "always" or has_ui):
            findings.append({"file": "tasks.md", "severity": "warning", "msg": f"demo_checkpoint: {demo} but no [DEMO] task — the first implement phase ends by showing the running slice to the user (references/rigor.md)"})
        e2e_walk = state["keys"]["demo_walk"] == "e2e"
        if e2e_walk and not _checklist()[0].get("acceptance_e2e"):
            findings.append({"file": "specs/merge-checklist.md", "severity": "warning", "msg": "demo_walk: e2e but the merge checklist has no acceptance_e2e command — nothing can run the walk; set it, or the [DEMO] task is a human walk"})
        for l in demo_lines:
            m = _TASK_RE.match(l)
            done = (_task_mark(m) or " ") in "xX"
            if done and e2e_walk:
                # an e2e run of the slice against the running app stands in for the human walk
                name = f"{m.group('id')}-demo-e2e.txt"
                ev = fd / "evidence" / name
                if not ev.exists():
                    findings.append({"file": "tasks.md", "severity": "warning", "msg": f"{m.group('id')} [DEMO] is done but evidence/{name} is missing — demo_walk: e2e: save the e2e run of the slice (command, UTC time, 'RESULT: PASS', output)"})
                elif not re.search(r"^RESULT: PASS\b", ev.read_text(errors="replace"), re.M):
                    findings.append({"file": f"evidence/{name}", "severity": "warning", "msg": f"{m.group('id')} [DEMO]: evidence/{name} has no 'RESULT: PASS' line — a failing or unfinished run is not a walk"})
                if pending["demo"]:
                    findings.append({"file": "decisions.md", "severity": "warning", "msg": f"{pending['demo']} are marked 'Confirm at: demo' but demo_walk: e2e shows the slice to no person — set them to final-review (the owner round confirms them)"})
            elif done and pending["demo"]:
                findings.append({"file": "tasks.md", "severity": "warning", "msg": f"{m.group('id')} [DEMO] is done but {pending['demo']} still await confirmation at the demo — set their 'Confirm at' to 'confirmed <date> — user: \"<words>\"' or reverse them"})
    fr_state = _final_review(fd)
    if fr_state.get("cap_decision_missing"):
        findings.append({"file": FINAL_REVIEW, "severity": "error" if fr_state["cap_blocks"] else "warning",
                         "msg": f"{fr_state['code_rounds']} code rounds, review_max_rounds: {fr_state['cap']} — the latest round needs '**Cap-decision**: <human> — \"<quoted words>\"' (who allowed the extra round; references/rigor.md)"})
    if state["keys"]["premerge_findings"] == "tasks" and (fd / FINAL_REVIEW).exists():
        rows = {}
        for name in ("review-archive.md", FINAL_REVIEW):
            if (fd / name).exists():
                for m in _FINDING_ROW_RE.finditer((fd / name).read_text(errors="replace")):
                    rows.setdefault(m.group(1), []).append((m.group(2), [c.strip() for c in m.group(0).strip().strip("|").split("|")]))
        task_state = {t["id"].replace("BF", "BF-").replace("BF--", "BF-"): t["done"] for t in _parse_tasks((fd / "tasks.md").read_text(errors="replace"))} if (fd / "tasks.md").exists() else {}
        for rid, hits in rows.items():
            sev = hits[0][0]
            text = " | ".join(" | ".join(cells) for _, cells in hits)
            bfs = sorted(set(re.findall(r"BF-\d+", text)))
            if sev in ("CRITICAL", "HIGH") and not bfs and "deferred" not in text.lower():
                findings.append({"file": FINAL_REVIEW, "severity": "error" if regulated else "warning", "msg": f"{rid} ({sev}) names no BF-### task (premerge_findings: tasks) — add the task and its id to the row, or mark the row deferred with the owner's ruling"})
            for bf in bfs:
                if bf not in task_state:
                    findings.append({"file": FINAL_REVIEW, "severity": "error" if regulated else "warning", "msg": f"{rid} names {bf}, which is not in tasks.md"})
                elif task_state[bf] and fr_state.get("verdict") in PASSING_VERDICTS and not any(
                        len(cells) >= 3 and re.fullmatch(r"`?[0-9a-f]{7,40}`?", cells[-2]) and re.search(r"ci:\S|review:\S|\buser\b|output:\S", cells[-1]) for _, cells in hits):
                    findings.append({"file": FINAL_REVIEW, "severity": "error" if regulated else "warning", "msg": f"{bf} ({rid}) is done but no findings row records its fix commit and Verified by (the delta round's row: … | {bf} | <sha> | ci:<id> / review:<agent> / user |)"})
    for bad in state["keys"]["invalid"]:
        findings.append({"file": "specs/merge-checklist.md" if KEY_SPECS.get(bad.split(":")[0], ("merge-checklist",))[0] == "merge-checklist" else "specs/git-conventions.md",
                         "severity": "warning", "msg": f"{bad} — not applied (references/rigor.md, the keys table)"})
    spec_rigor = _RIGOR_RE.search((fd / "spec.md").read_text(errors="replace")) if (fd / "spec.md").exists() else None
    project_rigor = _project_rigor()
    if conv.get("rigor") and _rigor_name(conv["rigor"]) is None:
        findings.append({"file": "specs/git-conventions.md", "severity": "warning", "msg": f"rigor: {conv['rigor']} is not mvp | standard | regulated — read as standard"})
    if project_rigor == "regulated" and (conv.get("compliance") or "").lower() == "none":
        findings.append({"file": "specs/git-conventions.md", "severity": "warning", "msg": "rigor: regulated always carries compliance: baseline — 'compliance: none' is ignored; delete the line or lower the rigor (references/rigor.md)"})
    if spec_rigor and RIGOR_LEVELS.index(_rigor_name(spec_rigor.group(1))) < RIGOR_LEVELS.index(project_rigor) \
            and "rigor" not in ((fd / "decisions.md").read_text(errors="replace").lower() if (fd / "decisions.md").exists() else ""):
        findings.append({"file": "spec.md", "severity": "warning", "msg": f"**Rigor**: {spec_rigor.group(1)} lowers the project's {project_rigor} — record the ruling in decisions.md (references/rigor.md)"})
    if conv.get("blocked_branches", "").lower() == "none" and project_rigor != "mvp":
        findings.append({"file": "specs/git-conventions.md", "severity": "warning", "msg": f"blocked_branches: none (trunk) is for rigor mvp — the project is {project_rigor}"})
    security = _security_of(fd)
    if security == "missing" and (fd / "spec.md").exists():
        findings.append({"file": "spec.md", "severity": "warning", "msg": "compliance: baseline but no '**Security**: none | low | medium | high' header line (references/compliance.md §1)"})
    if security == "high" and (fd / "plan.md").exists() and "## Threat Model" not in (fd / "plan.md").read_text(errors="replace"):
        findings.append({"file": "plan.md", "severity": "warning", "msg": "**Security**: high but plan.md has no '## Threat Model' section (references/compliance.md §3)"})
    if security in ("low", "medium", "high") and (fd / "tasks.md").exists() and "[SEC]" not in (fd / "tasks.md").read_text(errors="replace"):
        findings.append({"file": "tasks.md", "severity": "warning", "msg": f"**Security**: {security} but no task carries [SEC] (references/compliance.md §4)"})

    if any((fd / c).exists() for c in CLOSE_DOCS):
        close_text = "".join((fd / c).read_text(errors="replace") for c in CLOSE_DOCS if (fd / c).exists())
        if "## Architecture Decisions" not in close_text:
            findings.append({"file": "close.md", "severity": "warning", "msg": "close document has no '## Architecture Decisions' section"})
        if not (fd / "change-record.md").exists() and _process(fd) >= 2:
            findings.append({"file": "change-record.md", "severity": "warning", "msg": "closed feature without change-record.md — write it from change-record-template.md"})

    if (fd / "history.md").exists():
        if not (fd / "history.md").read_text(errors="replace").lstrip().startswith("#"):
            findings.append({"file": "history.md", "severity": "warning", "msg": "missing title header"})
    elif state["history"]["on"] and (state["current_phase"] > 1 or state["status"] != "new"):
        findings.append({"file": "history.md", "severity": "error", "msg": f"history.md missing — history is on for this feature ({state['history']['source']})"})
    if not state["history"]["on"] and (fd / "tasks.md").exists() and state["tasks"]["done"] and "**Implemented-by**:" not in (fd / "tasks.md").read_text(errors="replace"):
        findings.append({"file": "tasks.md", "severity": "warning", "msg": "history is off — add '**Implemented-by**: <agent>' to the tasks.md header (the review's author check reads it)"})

    errors = sum(f["severity"] == "error" for f in findings)
    return _json({"success": errors == 0, "errors": errors, "warnings": len(findings) - errors, "findings": findings})


@mcp.tool(name="acceptance_freeze")
def acceptance_freeze(feature: str, refreeze: bool = False, reason: str = "") -> str:
    """Record SHA-256 checksums of the acceptance-test files — the files named on tasks.md
    lines that carry [TEST] and [AC-###] — in specs/<feature>/evidence/acceptance-freeze.json.
    Call after each implement phase's RED run. Additive: files already frozen keep their
    checksum; new ones are added. A frozen file that changed is an error unless
    refreeze=true with the user's reason (record the ruling in decisions.md).

    Args:
        feature: Feature ID
        refreeze: Re-hash changed frozen files (only with the user's approval)
        reason: Why the frozen tests changed (required with refreeze)
    """
    state = _derive(feature)
    if state is None:
        return _not_found(feature)
    fd = _feature_dir(feature)
    mode = _keys()["test_freeze"]
    if mode == "off":
        return _json({"success": True, "mode": "off", "frozen": 0, "note": "test_freeze: off — no guard on the acceptance tests (references/rigor.md)"})
    tagged = _ac_test_tasks(fd)
    if not tagged:
        return _json({"error": "no tasks.md line carries both [TEST] and [AC-###] — tag the acceptance tests first"})
    paths = sorted({tok for lines in tagged.values() for line in lines
                    for tok in _PATH_TOKEN_RE.findall(line) if Path(tok).is_file()})
    if not paths:
        return _json({"error": "the [AC-###] test tasks name no existing file — write the tests (RED) first",
                      "acs": sorted(tagged)})
    fr = _freeze(fd) or {"files": {}, "history": []}
    changed = _frozen_drift(fd)
    if changed and not refreeze and mode == "hash":
        return _json({"error": f"frozen acceptance tests changed: {changed} — revert them, or refreeze with the user's approval",
                      "changed": changed})
    if refreeze and not reason.strip():
        return _json({"error": "refreeze needs the user's reason"})
    added = [p for p in paths if p not in fr["files"]]
    for p in added + (changed if refreeze else []):
        if Path(p).exists():
            fr["files"][p] = _digest(p)
        else:
            fr["files"].pop(p, None)
    _, head = _git("rev-parse", "--short", "HEAD")
    fr["history"].append({"at": _now(), "commit": head.strip() or None, "added": added,
                          "refrozen": changed if refreeze else [], "reason": reason.strip() or None})
    out = fd / FREEZE_FILE
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(fr, indent=2) + "\n")
    return _json({"success": True, "mode": mode, "frozen": len(fr["files"]), "added": added,
                  "refrozen": changed if refreeze else [], "file": str(out),
                  **({"changed_since_red": [] if refreeze else changed,
                      "note": "test_freeze: diff — changes are not refused; the final review reads the AC tests' diff since RED"} if mode == "diff" else {})})


@mcp.tool(name="acceptance_status")
def acceptance_status(feature: str, results: str = "", round: int = 0, flaky: str = "") -> str:
    """The acceptance matrix: every AC in spec.md → its verify level, its [TEST] [AC-###] tasks,
    and its outcome from test result files (JUnit XML or TRX; a test belongs to an AC when its
    name carries the id — 'AC-003 …', 'AC003_…', 'test_ac003_…'). command/probe ACs read
    evidence/acceptance-r<round>-AC-###.txt whose first line is 'RESULT: PASS' or 'RESULT: FAIL'.
    Outcomes: pass · fail · missing (automated, no result) · deferred (e2e not run) · manual.
    Also reports frozen tests that changed. Read-only; the accept loop writes acceptance.md.

    AC matching is scoped to the feature's own test files (the files on its [TEST] [AC-###]
    tasks): another feature's 'AC-003' test never counts for this one (`foreign_ac_matches`).
    A failing test outside any AC is a regression and fails the round — unless `flaky` names it:
    only tests the feature does not touch that passed an isolation re-run, with the owner's
    ruling quoted in the round (references/acceptance.md §6). Flaky tests never cover an AC.

    Args:
        feature: Feature ID
        results: Comma-separated result files or globs, relative to the project root
        round: Acceptance round number (for the command/probe evidence files)
        flaky: '|'-separated substrings of regression test names to report as flaky, not blocking
    """
    state = _derive(feature)
    if state is None:
        return _not_found(feature)
    fd = _feature_dir(feature)
    acs = _parse_acs(fd)
    if not acs:
        return _json({"error": "spec.md defines no '**AC-###**' acceptance criteria"})
    files = []
    for pattern in [r.strip() for r in results.split(",") if r.strip()]:
        matches = sorted(Path(".").glob(pattern)) if any(ch in pattern for ch in "*?[") else [Path(pattern)]
        files.extend(m for m in matches if m.is_file())
    cases = _parse_results(files)
    stems = _test_file_stems(fd)
    by_ac, foreign = {}, 0
    for c in cases:
        ids = _AC_IN_NAME_RE.findall(c["name"])
        if ids and stems and not any(st in c["owner"] for st in stems):
            foreign += 1
            continue
        for n in ids:
            by_ac.setdefault(f"AC-{n}", []).append(c)
    tagged = _ac_test_tasks(fd)
    matrix = []
    for a in acs:
        tests = by_ac.get(a["id"], [])
        if a["level"] == "manual":
            outcome = "manual"
        elif a["level"] in ("command", "probe"):
            ev = fd / "evidence" / f"acceptance-r{round}-{a['id']}.txt"
            first = ev.read_text(errors="replace").splitlines()[0].strip().upper() if ev.exists() and ev.stat().st_size else ""
            outcome = "pass" if first == "RESULT: PASS" else "fail" if first == "RESULT: FAIL" else "missing"
        elif any(t["outcome"] == "fail" for t in tests):
            outcome = "fail"
        elif any(t["outcome"] == "pass" for t in tests):
            outcome = "pass"
        elif a["level"] == "e2e":
            outcome = "deferred"
        else:
            outcome = "missing"
        matrix.append({"ac": a["id"], "frs": a["frs"], "level": a["level"], "outcome": outcome,
                       "tasks": len(tagged.get(a["id"], [])),
                       "tests": [{"name": t["name"][:160], "outcome": t["outcome"]} for t in tests[:10]]})
    counts = {k: sum(m["outcome"] == k for m in matrix) for k in ("pass", "fail", "missing", "deferred", "manual")}
    changed = _frozen_changed(fd)
    # the acceptance run is also the full regression: a failing test outside any AC fails the round
    # (another feature's failing AC-tagged test is a regression for this one too)
    in_scope = {id(c) for tests in by_ac.values() for c in tests}
    failing = [c["name"][:160] for c in cases if c["outcome"] == "fail" and id(c) not in in_scope]
    marks = [f.strip() for f in flaky.split("|") if f.strip()]
    flaky_hits = [n for n in failing if any(m in n for m in marks)]
    regressions = [n for n in failing if n not in flaky_hits]
    blocking = counts["fail"] + counts["missing"] + len(regressions)
    result = "STOPPED" if changed else "PASS" if blocking == 0 else "FAIL"
    _, head = _git("rev-parse", "--short", "HEAD")
    return _json({"success": True, "result": result, "commit": head.strip() or None, "counts": counts,
                  "matrix": matrix, "regressions": regressions[:30], "regression_count": len(regressions),
                  "flaky": flaky_hits[:30], "foreign_ac_matches": foreign, "scoped_to": sorted(stems),
                  "frozen_changed": changed, "changed_since_red": _changed_since_red(fd), "result_files": [str(f) for f in files], "test_cases": len(cases),
                  "note": "PASS = no automated AC failing or missing and no regression; deferred e2e and manual ACs go to the final review"
                          + ("; flaky tests need the isolation evidence and the owner's ruling in the round (**Flaky**:)" if flaky_hits else "")})


# Added lines matching these are reported by diff_scan. Kept to high-signal patterns: every
# hit is something a reviewer must look at, not a style opinion.
_SCAN_LINE_PATTERNS = [
    ("conflict-marker", "error", re.compile(r"^(<{7}|>{7}|={7})( |$)")),
    ("private-key", "error", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("secret-assignment", "warning", re.compile(r"(?i)\b(password|pwd|secret|api[_-]?key|accountkey|client[_-]?secret)\s*[=:]\s*['\"]?[^\s'\";{}<>$]{8,}")),
    ("aws-access-key", "error", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("focused-test", "error", re.compile(r"\b(fdescribe|fit|describe\.only|it\.only|test\.only)\s*\(")),
    ("debugger", "warning", re.compile(r"^\s*debugger;?\s*$")),
    ("todo", "warning", re.compile(r"\b(TODO|FIXME|HACK|XXX)\b")),
]
_SCAN_FORBIDDEN_FILES = re.compile(r"(?i)\.(pfx|p12|pem|key|keystore|jks|bacpac)$|(^|/)\.env(\.[^/]*)?$")
_SCAN_LARGE_BYTES = 1_000_000


@mcp.tool(name="diff_scan")
def diff_scan(feature: str, base: str = None) -> str:
    """Mechanical merge-readiness scan of the branch diff (merge-base(base, HEAD)..HEAD,
    code outside specs/ only): merge conflicts against base, conflict markers, secrets and
    private keys, focused tests, debugger statements, new TODO/FIXME, forbidden files
    (.pfx/.pem/.bacpac/.env…), files over 1 MB, and changed files that tasks.md/plan.md never
    name (unplanned changes). Read-only. The final review saves this output as evidence.

    Args:
        feature: Feature ID
        base: Base branch (default: branch_source from specs/git-conventions.md, else main)
    """
    state = _derive(feature)
    if state is None:
        return _not_found(feature)
    base = base or _conventions().get("branch_source") or "main"
    if "/" not in base and _git("rev-parse", "--verify", "--quiet", f"origin/{base}")[0] == 0:
        base = f"origin/{base}"  # the remote-tracking branch is what the PR merges into; a local one goes stale
    rc, mb = _git("merge-base", base, "HEAD")
    if rc != 0:
        return _json({"error": f"cannot find merge-base of '{base}' and HEAD — fetch the base branch or pass base="})
    mb = mb.strip()
    findings = []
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

    rc, out = (0, "") if trunk else _git("merge-tree", "--write-tree", "--name-only", "--no-messages", base, "HEAD")
    if rc == 1:
        conflicted = [l for l in out.splitlines()[1:] if l.strip()]
        findings.append({"check": "merge-conflict", "severity": "error", "file": None,
                         "msg": f"merging into {base} conflicts in {len(conflicted)} file(s): {conflicted[:10]}"})
    elif rc not in (0, 1):
        findings.append({"check": "merge-conflict", "severity": "warning", "file": None,
                         "msg": "git merge-tree --write-tree unavailable (git < 2.38) — check conflicts by hand"})

    behind = 0
    if not trunk:
        rc_b, out_b = _git("rev-list", "--count", f"HEAD..{base}")
        behind = int(out_b.strip()) if rc_b == 0 and out_b.strip().isdigit() else 0
        sync = _keys()["sync_before_review"]
        if behind and sync != "none":
            findings.append({"check": "behind-base", "severity": "warning", "file": None,
                             "msg": f"{behind} commit(s) behind {base} — sync_before_review: {sync} it in before the review (implement tail); drift from the base is not a bug"})

    _, names = _git("diff", "--name-status", "--no-renames", f"{mb}..HEAD", "--", ".", ":(exclude)specs")
    changed = []
    for line in names.splitlines():
        parts = line.split("\t")
        if len(parts) == 2:
            changed.append((parts[0], parts[1]))
    for status, path in changed:
        if status == "D":
            continue
        if _SCAN_FORBIDDEN_FILES.search(path):
            findings.append({"check": "forbidden-file", "severity": "error", "file": path, "msg": "certificate/key/backup/env file in the diff"})
        try:
            if Path(path).stat().st_size > _SCAN_LARGE_BYTES:
                findings.append({"check": "large-file", "severity": "warning", "file": path, "msg": f"{Path(path).stat().st_size // 1024} KB"})
        except OSError:
            pass

    _, diff = _git("diff", "-U0", "--no-color", f"{mb}..HEAD", "--", ".", ":(exclude)specs")
    current, lineno = None, 0
    for line in diff.splitlines():
        if line.startswith("+++ "):
            current = line[6:] if line.startswith("+++ b/") else None
            continue
        if line.startswith("@@"):
            m = re.search(r"\+(\d+)", line)
            lineno = int(m.group(1)) if m else 0
            continue
        if line.startswith("+") and current:
            text = line[1:]
            for check, sev, rx in _SCAN_LINE_PATTERNS:
                if rx.search(text):
                    findings.append({"check": check, "severity": sev, "file": f"{current}:{lineno}", "msg": text.strip()[:120]})
            lineno += 1

    fd = _feature_dir(feature)
    planned_text = "".join((fd / a).read_text(errors="replace") for a in ("tasks.md", "plan.md", "spec.md") if (fd / a).exists())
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
    unplanned = [p for st, p in changed if st != "D" and p not in planned_text and Path(p).name not in planned_text]
    if unplanned:
        findings.append({"check": "unplanned-change", "severity": "info", "file": None,
                         "msg": f"{len(unplanned)} changed file(s) not named in spec/plan/tasks — confirm each is in scope",
                         "files": unplanned[:50]})

    errors = sum(f["severity"] == "error" for f in findings)
    return _json({"success": errors == 0, "base": base, "merge_base": mb[:12], "behind_base": behind, "files_changed": len(changed),
                  "errors": errors, "warnings": sum(f["severity"] == "warning" for f in findings),
                  "findings": findings, "scanned_at": _now()})


@mcp.tool(name="archive_feature")
def archive_feature(feature: str) -> str:
    """Make the feature folder cold (references/rigor.md Archive; run by the close after the
    change record, and on reopen): every history.md entry → history-archive.md, verified /
    superseded bugs → bugs-archive.md, review-final.md rounds before the latest →
    review-archive.md. Moves, never deletes; ids stay unique (next_id reads the archives).

    Args:
        feature: Feature ID
    """
    fd = _feature_dir(feature)
    if not fd.is_dir():
        return _not_found(feature)
    moved = {}

    def _append(name, header, chunks):
        if not chunks:
            return 0
        f = fd / name
        f.write_text((f.read_text(errors="replace") if f.exists() else header) + "".join(chunks))
        return len(chunks)

    h = fd / "history.md"
    if h.exists():
        text = h.read_text(errors="replace")
        entries = list(_HISTORY_ENTRY_RE.finditer(text))
        if entries:
            head, body = text[:entries[0].start()], text[entries[0].start():]
            moved["history"] = _append("history-archive.md", "# Process History — archive (closed rounds)\n\n", [body])
            h.write_text(head)
    b = fd / "bugs.md"
    if b.exists():
        text = b.read_text(errors="replace")
        headers = list(_BUG_HEADER_RE.finditer(text))
        keep, out = text[:headers[0].start()] if headers else text, []
        for i, m in enumerate(headers):
            end = headers[i + 1].start() if i + 1 < len(headers) else len(text)
            chunk = text[m.start():end]
            sm = re.search(r"\*\*Status\*\*:\s*([A-Za-z-]*)", chunk)
            s = (sm.group(1) if sm else "").lower()
            status = LEGACY_BUG_STATUSES.get(s, s)
            if status in ("verified", "superseded"):
                out.append(chunk if chunk.endswith("\n") else chunk + "\n")
            else:
                keep += chunk
        if out:
            moved["bugs"] = _append("bugs-archive.md", "# Bugs — archive (verified / superseded)\n\n", out)
            b.write_text(keep)
    r = fd / FINAL_REVIEW
    if r.exists():
        text = r.read_text(errors="replace")
        rounds = list(_ROUND_RE.finditer(text))
        if len(rounds) > 1:
            moved["review_rounds"] = _append("review-archive.md", "# Final review — archive (earlier rounds)\n\n", [text[rounds[0].start():rounds[-1].start()]])
            r.write_text(text[:rounds[0].start()] + text[rounds[-1].start():])
    state = _derive(feature)
    _write_context(fd, state)
    return _json({"success": True, "feature": feature, "moved": moved, "context": "context.md refreshed",
                  "note": "commit with the close / bugfix commit; the live files now hold only what is open"})


@mcp.tool(name="timestamp")
def timestamp() -> str:
    """The real current UTC time (ISO 8601, seconds). Use it for every history entry,
    evidence file header and date field — never type a timestamp from memory.
    """
    return _json({"utc": _now()})



@mcp.tool(name="append_history")
def append_history(feature: str, phase: str, skill: str, agent: str, artifacts: str = "none",
                   tests: str = "none", evidence: str = "none — unverified", commit: str = "n/a",
                   note: str = "-") -> str:
    """Append one fixed-field entry to specs/<feature>/history.md with the REAL UTC time.
    The entry is the record, not the story: note ≤ 25 words, whole entry ≤ 60 words.

    Args:
        feature: Feature ID
        phase: Phase label (e.g. 'Phase 2', 'Phase 4 — Core', 'BF-014', 'Regression', 'Phase 6')
        skill: The skill that completed (e.g. spec-kit-plan)
        agent: hermes | claude | <human name> — read later as Implemented-by
        artifacts: Comma-separated files created or modified
        tests: '<command> → N passed, M failed' or 'none'
        evidence: 'output:…; probe:…; ci:…; review:…' or 'none — unverified'
        commit: The commit message that follows this entry
        note: ≤ 25 words — the one fact a reader needs
    """
    state = _derive(feature)
    if state is None:
        return _not_found(feature)
    if len(note.split()) > 25:
        return _json({"error": f"note has {len(note.split())} words — max 25; narrative belongs in implementation-summary.md"})
    body = (f"- Artifacts: {artifacts or 'none'}\n- Tests: {tests or 'none'}\n- Evidence: {evidence or 'none — unverified'}\n"
            f"- Commit: {commit or 'n/a'}\n- Note: {note or '-'}\n")
    words = len(body.split())
    if words > 60:
        return _json({"error": f"entry body has {words} words — max 60; shorten artifacts/tests/evidence/note"})
    ts = _now()
    hist = _feature_dir(feature) / "history.md"
    if not hist.exists():
        hist.write_text(f"# Process History: {feature}\n")
    with hist.open("a", encoding="utf-8") as fh:
        fh.write(f"\n## {ts} | {phase} | {skill} | {agent}\n{body}")
    return _json({"success": True, "timestamp": ts, "file": str(hist), "words": words})


@mcp.tool(name="history_guard")
def history_guard(feature: str, phase: str) -> str:
    """Pre-commit guard: is there a history.md entry mentioning `phase` that is newer than
    the last commit touching specs/<feature>/? Returns ok=false with the reason otherwise.

    Args:
        feature: Feature ID
        phase: Text that must appear in the entry header (e.g. 'Phase 2', 'BF-014', 'Regression')
    """
    state = _derive(feature)
    if state is None:
        return _not_found(feature)
    if not state["history"]["on"]:
        return _json({"ok": True, "history": "off", "source": state["history"]["source"], "note": "no entry required; the close builds the timeline from git"})
    hist = _feature_dir(feature) / "history.md"
    if not hist.exists():
        return _json({"ok": False, "reason": "history.md missing"})
    entries = [(m.group(1), m.group(2)) for m in _HISTORY_ENTRY_RE.finditer(hist.read_text(errors="replace"))]
    matching = [(ts, hdr) for ts, hdr in entries if phase.lower() in hdr.lower()]
    if not matching:
        return _json({"ok": False, "reason": f"no history entry mentions '{phase}'", "entries": len(entries)})
    try:
        last_commit = subprocess.run(["git", "log", "-1", "--format=%cI", "--", str(_feature_dir(feature))],
                                     capture_output=True, text=True, check=False).stdout.strip()
    except OSError:
        last_commit = ""
    newest_ts = max(ts for ts, _ in matching)
    if last_commit:
        try:
            lc = datetime.datetime.fromisoformat(last_commit.replace("Z", "+00:00"))
            et = datetime.datetime.fromisoformat(newest_ts.replace("Z", "+00:00"))
            if et.tzinfo is None:
                et = et.replace(tzinfo=datetime.timezone.utc)
            if et < lc:
                return _json({"ok": False, "reason": f"newest '{phase}' entry ({newest_ts}) predates the last commit ({last_commit}) — append a new entry",
                              "matching_entries": len(matching)})
        except ValueError:
            pass
    return _json({"ok": True, "matching_entries": len(matching), "newest": newest_ts, "last_commit": last_commit or None})


# ── Entry point ────────────────────────────────────────────────────────────

if __name__ == "__main__":
    mcp.run(transport="stdio")
