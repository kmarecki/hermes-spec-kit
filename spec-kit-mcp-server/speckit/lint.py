"""lint_artifacts: one function per rule. A rule takes the LintContext and returns its findings
({file, severity: error | warning, msg}; run_lint adds the rule id); RULES is the registry — a new rule is a new function
added to it, no existing rule changes."""

import re
from pathlib import Path

from .artifacts import (
    _FIXTURE_RE, _PROBE_NAME_RE, _ac_test_tasks, _apply_waivers, _asks, _assumptions, _decision_nums, _decisions, _epic_of, _ref_key,
    _implemented_by, _implementing_models, _model_id, _modules_of, _parse_acs, _parse_bugs, _parse_results, _parse_tasks, _task_mark, _waivers,
)
from .core import (
    _BLOCKED_ANY_RE, _BLOCKED_RE, _INLINE_CODE_RE,
    ACCEPTANCE, AC_LEVELS, AC_REASON_LEVELS, AC_TEST_LEVELS, ARCHIVE_WARN_BYTES, BUG_STATUSES,
    CLOSE_DOCS, FINAL_REVIEW, FREEZE_FILE, LEGACY_BUG_STATUSES, PASSING_VERDICTS, REVIEW_LINE_CAP,
    RIGOR_LEVELS, SIZES, VERIFIED_BY_RE, _ACC_COMMIT_RE, _ACC_RESULT_RE, _FINDING_ROW_RE,
    _ORACLE_RE, _PATH_TOKEN_RE, _REVIEWED_COMMIT_RE, _REVIEW_LABEL_RE, _ROUND_RE,
    _TASK_RE, _TEST_AFTER_RE, _TESTS_BY_RE, _VERDICT_RE, _feature_dir,
)
from .epics import SECURITY_LEVELS, _epic_defaults, _epic_features_file, _epic_followups
from .freeze import _changed_since_red, _freeze, _frozen_changed, _never_failed
from .gitstate import _matching
from .scan import CHECK_IDS, NOT_WAIVABLE as SCAN_NOT_WAIVABLE
from .review import _check_findings, _closed_before_gate, _IMAGE_EXT, _ROUND_MODEL_RE, _ROUND_REVIEWER_RE, _final_review, _last_round_text
from .settings import (
    KEY_SPECS, PROFILE_TEMPLATE, _checklist, _conventions, _duplicate_adr_msg, _process, _project_rigor, _review_run,
    _rigor, _rigor_name, _rigor_ruling, _security_of, _spec_rigor,
)


class LintContext:
    """What every rule may read: the feature, its directory, its derived state, and the project
    settings — computed once per lint run."""

    def __init__(self, feature, state):
        self.feature, self.state, self.fd = feature, state, _feature_dir(feature)
        self.conv = _conventions()
        self.regulated = _rigor(self.fd)[0] == "regulated"


def _rule_bugs(c):
    """Bugs.md: ids, status vocabulary, Verified-by, Evidence, an older Summary table."""
    findings = []
    fd = c.fd
    if (fd / "bugs.md").exists():
        text = (fd / "bugs.md").read_text(errors="replace")
        bugs = _parse_bugs(text)
        nums = [b["num"] for b in bugs]
        if nums != sorted(nums) or len(set(nums)) != len(nums):
            findings.append({"file": "bugs.md", "severity": "error", "waivable": False, "msg": f"BUG ids not strictly ascending: {nums}"})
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
    return findings


_ZERO_FAIL_RE = re.compile(r"(?i)\b0\s+(?:failed|failing|failures?|errors?)\b|\b(?:failed|failures?|errors?)\s*[:=]\s*0\b")

# a count or a status word a test runner prints for a failure — not the word "error" in a test's name
_FAIL_SIGNAL_RE = re.compile(r"(?i:[1-9]\d*\s+(?:failed|failing|failures?|errors?)\b|\b(?:failures?|errors?|failed)\s*[:=]\s*[1-9]|\bfailed\b|\bnot ok\b)"
                             r"|\bFAIL(?:ED|URES?)?\b|\b(?:TS|CS)\d{4}\b|\berror E\d+|\w+(?:Error|Exception)\b|\bpanicked\b|[✗✘×]"
                             r"|\bHTTP(?:/[\d.]+)? [45]\d\d\b|\bexit(?: code| status)?[ =:]+[1-9]\d*\b|(?i:\bfails? (?:at|to) compile|does not compile|compil\w+ (?:error|fail))")

# a RED file may say, in words, why it holds no failing run: it points at the file that does, or
# the test is a characterisation / guard that is green by design (implement procedure)
_RED_NOTE_RE = re.compile(r"(?i:\bcharacteri[sz]ation\b|\bguard\b.*\bby design\b|green (?:at RED )?by design)")

_RED_POINTER_RE = re.compile(r"[\w.-]+-red[\w.-]*\.(?:txt|log|xml|trx)")

# the header the capture script writes (src/scripts/spec-kit-capture.sh, references/evidence.md): result, command,
# exit line, then the output below '---' — or the stub of a run that did not finish
_CAPTURED_RE = re.compile(r"RESULT: (PASS|FAIL)\n\$ .*?\n(exit: \d+[^\n]* · commit: [^\n]*|interrupted — the run did not finish)\n(?:---\n)?", re.S)


def _captured(raw):
    """(result, exit line, output) of a file the capture script wrote; None for a hand-written one."""
    m = _CAPTURED_RE.match(raw)
    return (m.group(1), m.group(2), raw[m.end():]) if m else None

_RED_NAME_RE = re.compile(r"(?:^|[-_.])red(?:[-_.]|$)", re.I)


def _is_red_file(name):
    """An evidence file of a failing run: `red` as a word of its own in the name
    (`phase-1-red.txt`, `BF-002-red-2.txt`) — not `T001-probe-redis.txt`."""
    return bool(_RED_NAME_RE.search(name.rsplit(".", 1)[0]))


RESULT_FILE_BUDGET = 100_000   # bytes; a feature's own filtered run is far below it, a full-suite TRX far above

EVIDENCE_LOG_BUDGET = 20_000   # bytes; a summary (command, exit code, totals, failing names) is far below it


def cold_evidence(fd, images_key=None, regulated=False):
    """What a close may propose to remove from evidence/ (references/evidence.md, "Cold evidence"): a list of
    {file, bytes, why}. Nothing is changed or deleted here — result files over their budget and images the
    project does not commit (or, under rigor regulated, that no document of the feature cites) are returned
    for the close's approval list. Text logs are never touched."""
    ev = fd / "evidence"
    if not ev.is_dir():
        return []
    remove = []
    docs = "".join(p.read_text(errors="replace") for p in fd.glob("*.md"))
    for p in sorted(ev.glob("*")):
        if not p.is_file():
            continue
        size, ext = p.stat().st_size, p.suffix.lower()
        if ext in (".xml", ".trx") and size > RESULT_FILE_BUDGET:
            remove.append({"file": f"evidence/{p.name}", "bytes": size, "why": "a result file over the budget — its outcome per criterion is recorded in acceptance-freeze.json / acceptance.md"})
        elif ext in _IMAGE_EXT:
            if images_key == "external":
                remove.append({"file": f"evidence/{p.name}", "bytes": size, "why": "evidence_images: external — kept outside git, linked in the round"})
            elif regulated and p.name not in docs:
                remove.append({"file": f"evidence/{p.name}", "bytes": size, "why": "no document of the feature cites it (rigor regulated commits only what a manual AC cites)"})
    return remove


def _rule_evidence_size(c):
    """Evidence holds the summary of a run, not its log (references/evidence.md)."""
    fd = c.fd
    if not (fd / "evidence").is_dir() or any((fd / d).exists() for d in CLOSE_DOCS):
        return []
    big = [(p.name, p.stat().st_size) for p in sorted((fd / "evidence").glob("*")) if p.is_file() and p.suffix in (".txt", ".log")
           and "-probe-" not in p.name and p.stat().st_size > EVIDENCE_LOG_BUDGET]
    results = [(p.name, p.stat().st_size) for p in sorted((fd / "evidence").glob("*")) if p.is_file() and p.suffix.lower() in (".xml", ".trx") and p.stat().st_size > RESULT_FILE_BUDGET]
    return [{"file": f"evidence/{name}", "severity": "warning", "msg": f"evidence/{name} is a {size // 1024} KB result file — a run's result file is read, not committed: pass its path to acceptance_freeze(red_results=…) / acceptance_status(results=…), which record the outcome per criterion, and keep a summary (or only this feature's filtered run) in evidence/ (references/evidence.md)"}
            for name, size in results] + [{"file": f"evidence/{name}", "severity": "error" if c.regulated else "warning", "msg": f"evidence/{name} is {size // 1024} KB — keep the summary, not the log: the command, its exit code, the totals and the names of failing tests; the full output stays in CI or the runner's report (references/evidence.md)"}
            for name, size in big]


def _rule_ui_acceptance(c):
    """`ui_acceptance: e2e` needs an e2e harness to run on."""
    keys = c.state["keys"]
    if keys["ui_acceptance"] != "e2e":
        return []
    values, _ = _checklist()
    needs_ui = any(a["level"] in ("e2e", "manual") for a in _parse_acs(c.fd))   # only a feature with a criterion about the running product
    if needs_ui and (keys["e2e_env"] == "none" or not values.get("acceptance_e2e")):
        return [{"file": "specs/merge-checklist.md", "severity": "warning", "msg": "ui_acceptance: e2e but the project has no e2e harness to run on — write acceptance_e2e (e.g. `npx playwright test {specs} --reporter=junit`), acceptance_e2e_results and e2e_env local | preview, or set ui_acceptance: manual"}]
    return []


def _rule_adr_numbers(c):
    """Two ADR files with one number — what a merge of two parallel closes leaves behind."""
    if any((c.fd / d).exists() for d in CLOSE_DOCS):
        return []   # a closed feature is not reopened by another feature's ADR
    msg = _duplicate_adr_msg()
    return [{"file": "adr/", "severity": "error", "msg": msg}] if msg else []


def _rule_project_checks(c):
    """`checks:` — a project check that failed or never ran, once the feature has finished work."""
    tasks = c.state["tasks"]
    if any((c.fd / d).exists() for d in CLOSE_DOCS) or not tasks["done"]:
        return []   # a closed feature is not asked for checks added after it; nothing is due before the first task
    checks = c.state["keys"]["checks"]
    # phase checks are due from the first finished task; tail and review checks when the last one is done
    due = lambda name: "phase" in checks[name]["when"] or tasks["done"] == tasks["total"]
    return [{"file": "evidence/", "severity": "error" if level == "block" else "warning", "msg": msg} for name, level, msg in _check_findings(c.fd) if due(name) or "did not pass" in msg]


def _rule_test_author(c):
    """`test_author` fresh | other-agent: tasks.md names who wrote the acceptance and security tests."""
    findings = []
    fd, want = c.fd, c.state["keys"]["test_author"]
    if want == "self" or not (fd / "tasks.md").exists() or _closed_before_gate(fd):
        return findings
    text = (fd / "tasks.md").read_text(errors="replace")
    done = [m for line in text.splitlines() if (m := _TASK_RE.match(line)) and (_task_mark(m) or " ") in "xX"
            and "[TEST]" in line and ("[AC-" in line or "[SEC]" in line)]
    if not done:
        return findings
    sev = "error" if c.regulated else "warning"
    by = _TESTS_BY_RE.search(text)
    if not by:
        findings.append({"file": "tasks.md", "severity": sev, "msg": f"test_author: {want} — add '**Tests-by**: <agent>' to the tasks.md header: who wrote the [AC-###] and [SEC] tests from the spec, before the implementation was written (references/rigor.md)"})
        return findings
    author = by.group(1).strip().lower().strip("`*_ ")
    name = re.split(r"[\s·(—,`*]", author, maxsplit=1)[0]
    mine = name in c.state["implemented_by"]
    if want == "other-agent" and mine:
        findings.append({"file": "tasks.md", "severity": sev, "msg": f"test_author: other-agent but **Tests-by**: {name} also implemented the feature — the tests are another agent's, written from the spec alone"})
    if want == "fresh" and mine and not re.search(r"fresh context:\s*yes", author):
        findings.append({"file": "tasks.md", "severity": sev, "msg": f"test_author: fresh but **Tests-by**: {name} implemented the feature — name another agent, or '{name} (fresh context: yes)' for a sub-agent that saw only the spec and the contracts"})
    return findings


def _rule_tasks(c):
    """Tasks.md: probes and fixtures per [SEAM], RED files per done [TEST], ids."""
    findings = []
    fd = c.fd
    if (fd / "tasks.md").exists():
        tasks_text = (fd / "tasks.md").read_text(errors="replace")
        tasks = _parse_tasks(tasks_text)
        evidence = [p.name for p in (fd / "evidence").glob("*")] if (fd / "evidence").is_dir() else []
        rigor = _rigor(fd)[0]
        process = _process(fd)
        test_after = bool(_TEST_AFTER_RE.search(tasks_text))
        red_proven = any(_is_red_file(e) for e in evidence) or any((o or {}).get("failed") for o in ((_freeze(fd) or {}).get("red") or {}).values())
        green_reported, legacy = False, _closed_before_gate(fd)   # a reopened older feature is not held to rules newer than its close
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
            # the failing run: a *-red* file, or the result files recorded by acceptance_freeze(red_results=…).
            # Test-after skips it — except for a [SEC] test, which proves at every level that it can fail.
            sec = "[SEC]" in line
            if "[TEST]" in line and not red_proven and (sec or not test_after) \
                    and (process == 3 or (process == 2 and "[AC-" in line) or sec):
                findings.append({"file": "tasks.md", "severity": "warning", "msg": f"{tid} [TEST] marked done but no failing run is recorded — a *-red* file in evidence/, or acceptance_freeze red_results=<result files> (run the tests before the implementation, or with it reverted) ({'[SEC] at every level, test-after too — compliance.md §6' if sec else f'process P{process}, rigor.md'})"})
            if "[TEST]" in line and process >= 2 and not any("-green" in e or e == "final-ci.txt" for e in evidence) and not green_reported and not any((fd / d).exists() for d in CLOSE_DOCS):
                green_reported = True
                findings.append({"file": "tasks.md", "severity": "error" if rigor == "regulated" and not legacy else "warning", "msg": f"{tid} [TEST] marked done but evidence/ has no *-green* file — save the phase's passing run (references/evidence.md)"})
        open_feature = not any((fd / d).exists() for d in CLOSE_DOCS)   # a closed feature's evidence is not re-judged
        red_sev = "error" if rigor == "regulated" else "warning"
        for name in evidence if open_feature else []:
            if _is_red_file(name) and name.endswith((".xml", ".trx")):
                cases = _parse_results([fd / "evidence" / name])
                if cases and not any(t["outcome"] == "fail" for t in cases):
                    findings.append({"file": f"evidence/{name}", "severity": red_sev, "msg": "the RED result file shows no failing test — it must be the run of the tests failing because the behaviour is missing (before the implementation, or with it reverted)"})
            if _is_red_file(name) and name.endswith((".txt", ".log")):
                raw = (fd / "evidence" / name).read_text(errors="replace")
                points_elsewhere = any(n != name and n in evidence for n in _RED_POINTER_RE.findall(raw))   # another existing RED file, not its own tee target
                cap = _captured(raw)
                if cap:   # judged by the run, never by the words of its own header (RESULT: FAIL, exit: 1)
                    result, exit_line, output = cap
                    why = ("its command passed (RESULT: PASS)" if result == "PASS" else "its command could not run" if "could not run" in exit_line
                           else "the run did not finish" if exit_line.startswith("interrupted") else None)
                    if why is None and not _FAIL_SIGNAL_RE.search(_ZERO_FAIL_RE.sub("", output)) and not points_elsewhere and not _RED_NOTE_RE.search(output):
                        why = "its output shows no failing test"
                    if why:
                        findings.append({"file": f"evidence/{name}", "severity": red_sev, "msg": f"the RED file was written by the capture script and {why} — it must show the tests failing because the behaviour is missing (run them before the implementation, or with it reverted)"})
                elif not _FAIL_SIGNAL_RE.search(_ZERO_FAIL_RE.sub("", raw)) and not points_elsewhere and not _RED_NOTE_RE.search(raw):
                    findings.append({"file": f"evidence/{name}", "severity": red_sev, "msg": "the RED file shows no failing test — it must show the tests failing because the behaviour is missing (run them before the implementation, or with it reverted); a characterisation test that is green by design says so in the file, and a file that only points at the run names that file"})
        for ac in _never_failed(fd):
            findings.append({"file": FREEZE_FILE, "severity": "error", "waivable": False, "msg": f"{ac}: its tests passed in the failing run (without the implementation) — a test that cannot fail proves nothing; fix the test and record the run again"})
        for kind in ("T", "BF"):
            nums = [t["num"] for t in tasks if t["kind"] == kind]
            if nums != sorted(nums):
                findings.append({"file": "tasks.md", "severity": "error", "waivable": False, "msg": f"{kind} ids not ascending: {nums}"})
            dup = {n for n in nums if nums.count(n) > 1}
            if dup:
                findings.append({"file": "tasks.md", "severity": "error", "waivable": False, "msg": f"duplicate {kind} ids: {sorted(dup)}"})
    return findings


def _rule_blocked(c):
    """Blocked tasks and open questions (references/skills/spec-kit-implement.md, Blocked tasks;
    preflight.md 6): the tag is well-formed and on a task, its reference exists and is still
    open, `env` has its evidence, an open `ask` holds something."""
    findings, fd = [], c.fd
    err = lambda file, msg: findings.append({"file": file, "severity": "error", "msg": msg})
    warn = lambda file, msg: findings.append({"file": file, "severity": "warning", "msg": msg})
    tasks = []
    if (fd / "tasks.md").exists():
        text = (fd / "tasks.md").read_text(errors="replace")
        tasks = _parse_tasks(text)
        live = {b["num"]: b for b in _parse_bugs((fd / "bugs.md").read_text(errors="replace"))} if (fd / "bugs.md").exists() else {}
        archived = {b["num"] for b in _parse_bugs((fd / "bugs-archive.md").read_text(errors="replace"))} if (fd / "bugs-archive.md").exists() else set()
        rows, asks = _decision_nums(fd), {a["num"]: a for a in _asks(fd)}
        for line in text.splitlines():
            bare = _INLINE_CODE_RE.sub("", line)
            n = len(_BLOCKED_ANY_RE.findall(bare))
            if not n:
                continue
            m = _TASK_RE.match(line)
            if not m or _task_mark(m) is None:
                err("tasks.md", f"a [BLOCKED tag on a line that is not read as a task — the tag goes on the task's own line, after its id: {line.strip()[:70]}")
                continue
            tid, refs = m.group("id"), _BLOCKED_RE.findall(bare)
            if n != 1 or len(refs) != 1:
                err("tasks.md", f"{tid}: malformed [BLOCKED tag — exactly one of [BLOCKED: BUG-<n>], [BLOCKED: D-<n>], [BLOCKED: env]")
                continue
            if _task_mark(m) in "xX":
                warn("tasks.md", f"{tid}: done, but still tagged [BLOCKED: {refs[0]}] — remove the tag")
                continue
            kind, num = _ref_key(refs[0])
            if kind == "BUG":
                if num not in live and num not in archived:
                    err("tasks.md", f"{tid}: blocked on {refs[0]}, which is no bug of bugs.md — log the bug first (spec-kit-test)")
                elif num not in live or live[num]["status"] not in ("open", "in-progress"):
                    warn("tasks.md", f"{tid}: blocked on {refs[0]}, which is settled (no longer open) — remove the tag and take the task up")
            elif kind == "D":
                if num not in rows:
                    err("tasks.md", f"{tid}: blocked on {refs[0]}, which is no row of decisions.md — record the question as an `ask` first (preflight.md 6)")
                elif num not in asks or not asks[num]["open"]:
                    warn("tasks.md", f"{tid}: blocked on {refs[0]}, which is settled (not an open `ask`) — remove the tag and take the task up")
            elif not (fd / "evidence" / f"{tid}-env.txt").exists():
                warn("tasks.md", f"{tid}: [BLOCKED: env] without evidence/{tid}-env.txt — save the output of the readiness and start commands (acceptance_e2e_ready, run_local)")
    held = {_ref_key(t["blocked"]) for t in tasks if t.get("blocked")}
    for a in _asks(fd):
        if a["unruled"]:
            warn("decisions.md", f"{a['id']}: says 'answered' but names no `ruling` row of this table — a question is closed by 'answered D-<n>' where D-<n> quotes the user; until then it is open")
        if not a["cells_ok"]:
            warn("decisions.md", f"{a['id']}: the `ask` row has a different number of cells than the header (a `|` inside a cell?) — its last cell is read as the answer")
        if a["open"] and not a["nothing"] and ("D", a["num"]) not in held:
            findings.append({"file": "decisions.md", "severity": "error" if c.regulated else "warning",
                             "msg": f"{a['id']}: an open `ask` no task is blocked on — tag the tasks that depend on the answer ([BLOCKED: {a['id']}]), or write 'blocks: nothing' in the row; answered → its last cell says 'answered D-<ruling>'"})
    return findings


def _rule_current_design(c):
    """A closed feature keeps a Current Design section."""
    findings = []
    fd = c.fd
    if (fd / "plan.md").exists() and any((fd / c).exists() for c in CLOSE_DOCS):
        plan = (fd / "plan.md").read_text(errors="replace")
        if "## Current Design" not in plan:
            findings.append({"file": "plan.md", "severity": "warning", "msg": "closed feature without a '## Current Design' section — regenerate it at close"})
        else:
            # what is built, not how it got there: an id of a bug, a fix task or a review round is history
            section = plan.split("## Current Design", 1)[1].split("\n## ", 1)[0]
            cited = sorted(set(re.findall(r"\bBUG-\d+|\bBF-[A-Z]*-?\d+|\b[Rr]ound \d+", section)))
            if cited:
                findings.append({"file": "plan.md", "severity": "warning",
                                 "msg": f"'## Current Design' cites {', '.join(cited[:5])} — it says what is built now; the bug, the fix and the round belong to the rounds below and the ADRs"})
    return findings


def _rule_review_rounds(c):
    """Review-final.md: round fields, self-review labels, numbering across the archive."""
    findings = []
    fd = c.fd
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
    return findings


def _rule_acceptance_criteria(c):
    """Spec.md ACs: ids, verify levels, FR coverage, [TEST] tasks, the freeze."""
    findings = []
    fd = c.fd
    acs = _parse_acs(fd)
    if not acs and c.regulated and not _closed_before_gate(fd) and (fd / "spec.md").exists() and re.search(r"\*\*FR-\d{3}\*\*", (fd / "spec.md").read_text(errors="replace")):
        findings.append({"file": "spec.md", "severity": "error", "msg": "requirements without any acceptance criterion — rigor regulated needs '**AC-###** (FR-###) … — Verify: <level>' lines: they are the trace from requirement to test (references/acceptance.md)"})
    if acs:
        nums = [a["num"] for a in acs]
        if nums != sorted(nums) or len(set(nums)) != len(nums):
            findings.append({"file": "spec.md", "severity": "error", "waivable": False, "msg": f"AC ids not strictly ascending: {nums}"})
        for a in acs:
            if a["level"] not in AC_LEVELS:
                findings.append({"file": "spec.md", "severity": "error", "msg": f"{a['id']}: 'Verify: <{'|'.join(AC_LEVELS)}>' missing or unknown ({a['level']})"})
            elif a["level"] == "e2e" and c.state["keys"]["ui_acceptance"] == "e2e":
                pass   # e2e is the project's way to accept UI criteria: no per-criterion justification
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
            findings.append({"file": FREEZE_FILE, "severity": "error", "waivable": False, "msg": f"frozen acceptance tests changed: {changed} — revert, or re-freeze with the user's approval (acceptance_freeze refreeze=true)"})
        drift = _changed_since_red(fd)
        if drift:
            findings.append({"file": FREEZE_FILE, "severity": "warning", "msg": f"AC tests changed since RED: {drift} — test_freeze: diff: the final review reads their diff (git log -p -- <file>) and says whether a change weakens a criterion"})
    return findings


def _rule_acceptance_rounds(c):
    """Acceptance.md: Result and Commit per round."""
    findings = []
    fd = c.fd
    if (fd / ACCEPTANCE).exists():
        text = (fd / ACCEPTANCE).read_text(errors="replace")
        rounds = list(_ROUND_RE.finditer(text))
        for i, m in enumerate(rounds):
            body = text[m.start():rounds[i + 1].start() if i + 1 < len(rounds) else len(text)]
            if not _ACC_RESULT_RE.search(body):
                findings.append({"file": ACCEPTANCE, "severity": "error", "msg": f"Round {m.group(1)}: no '**Result**: PASS | FAIL | STOPPED'"})
            if not _ACC_COMMIT_RE.search(body):
                findings.append({"file": ACCEPTANCE, "severity": "error", "msg": f"Round {m.group(1)}: no '**Commit**: <sha>'"})
    return findings


def _rule_size_declared(c):
    """Spec.md declares its size."""
    findings = []
    state = c.state
    if "spec.md" in state["artifacts"] and state["artifacts"]["spec.md"] == "present" and not state["size_declared"]:
        findings.append({"file": "spec.md", "severity": "warning", "msg": "no '**Size**: S | M | L' header line — treated as M"})
    return findings


def _rule_epic(c):
    """The feature against its epic: row, feature defaults, follow-ups."""
    findings = []
    state, fd, feature, conv = c.state, c.fd, c.feature, c.conv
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
    return findings


def _rule_design_docs(c):
    """Plan.md Modules name existing design docs."""
    findings = []
    fd, conv = c.fd, c.conv
    for module in _modules_of(fd):
        design_dir = conv.get("design_dir")
        if not design_dir:
            findings.append({"file": "plan.md", "severity": "warning", "msg": f"**Modules**: {module} but git-conventions.md sets no design_dir — add it or drop the line"})
            break
        if not (Path(design_dir) / f"{module}.md").exists():
            findings.append({"file": "plan.md", "severity": "warning", "msg": f"module {module} has no {design_dir}/{module}.md — the close cannot patch it (spec-kit design {module})"})
    return findings


def _rule_review_shape(c):
    """The latest round: oracle at P1, length cap, archive size, CI citation."""
    findings = []
    fd = c.fd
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
    return findings


def _rule_reviewer_and_ci(c):
    """Final_review: who reviewed, the model, the committed CI summary."""
    findings = []
    state, fd, regulated = c.state, c.fd, c.regulated
    header = _ROUND_RE.search(_last_round_text(fd, FINAL_REVIEW))
    closed = _closed_before_gate(fd)
    if header and ("final_review" in state["keys"]["set"] or (regulated and not closed)):
        # rigor regulated without the key: the review is still another agent's (rigor.md, keys table);
        # a feature closed before this rule keeps its record as it was
        h, want = header.group(0), state["keys"]["final_review"] if "final_review" in state["keys"]["set"] else "other-agent"
        label = _ROUND_REVIEWER_RE.search(h)
        other = bool(label) and label.group(1).lower().startswith("review:")
        fresh = bool(re.search(r"fresh context:\s*yes", h, re.I))
        if want == "other-agent" and not other:
            findings.append({"file": FINAL_REVIEW, "severity": "error" if regulated else "warning", "msg": f"final_review: other-agent but the latest round is '{label.group(1) if label else 'unlabelled'}' — it must be another agent's review (review:<agent>, an agent that did not implement)"})
        if want == "other-model" and not other:
            # another agent passes as before; else a fresh-context sub-agent on a model that implemented
            # nothing — another model of the same family counts (Sonnet reviewing Opus)
            model, used = _ROUND_MODEL_RE.search(h), _implementing_models(fd)
            sev = "error" if regulated else "warning"
            if not fresh:
                findings.append({"file": FINAL_REVIEW, "severity": sev, "msg": f"final_review: other-model but the latest round is '{label.group(1) if label else 'unlabelled'}' — it must be another agent's review (review:<agent>) or 'self-review by <agent> (fresh context: yes) · model: <a model that did not implement>'"})
            elif model and not used:
                findings.append({"file": FINAL_REVIEW, "severity": sev, "msg": "final_review: other-model but no implementing model is recorded — add '**Implemented-models**: <model id>, …' to the tasks.md header (Co-Authored-By trailers of feat:/fix: commits count too)"})
            elif model and _model_id(model.group(1)) in used:
                findings.append({"file": FINAL_REVIEW, "severity": sev, "msg": f"final_review: other-model but the reviewing model {model.group(1)} implemented this feature ({', '.join(used)}) — review on another model, of the same family or not"})
        if want == "fresh" and not (other or fresh):
            findings.append({"file": FINAL_REVIEW, "severity": "warning", "msg": "final_review: fresh but the latest round is neither review:<other-agent> nor 'self-review by <agent> (fresh context: yes)'"})
        if want != "self-check" and not _ROUND_MODEL_RE.search(h):
            findings.append({"file": FINAL_REVIEW, "severity": "error" if regulated else "warning", "msg": "the latest round header names no model: — append '· model: <model id>' (who reviewed is part of the record)"})
    if header and regulated and _review_run() != "local" and not closed:
        ci_file, reviewed = fd / "evidence" / "final-ci.txt", _REVIEWED_COMMIT_RE.search(_last_round_text(fd, FINAL_REVIEW))
        if not ci_file.exists():
            findings.append({"file": "evidence/final-ci.txt", "severity": "error", "msg": f"review_run: {_review_run()} — evidence/final-ci.txt is missing: the per-job results and the source commit (CI runs expire; the committed summary is the record)"})
        elif reviewed and reviewed.group(1)[:7] not in ci_file.read_text(errors="replace"):
            findings.append({"file": "evidence/final-ci.txt", "severity": "error", "msg": f"evidence/final-ci.txt does not name the reviewed commit {reviewed.group(1)} — a run on another commit is not evidence"})
    return findings


def _rule_evidence_images(c):
    """Evidence_images: screenshots in evidence/."""
    findings = []
    state, fd, regulated = c.state, c.fd, c.regulated
    images = sorted(p.name for p in (fd / "evidence").glob("*") if p.suffix.lower() in _IMAGE_EXT) if (fd / "evidence").is_dir() else []
    if images and "evidence_images" in state["keys"]["set"]:
        if state["keys"]["evidence_images"] == "external":
            findings.append({"file": "evidence/", "severity": "warning", "msg": f"evidence_images: external — {len(images)} image(s) in evidence/ ({', '.join(images[:5])}): keep them outside git and link them in the round"})
        elif regulated:
            cited = "".join((fd / n).read_text(errors="replace") for n in (ACCEPTANCE, FINAL_REVIEW) if (fd / n).exists())
            loose = [i for i in images if i not in cited]
            if loose:
                findings.append({"file": "evidence/", "severity": "warning", "msg": f"evidence_images: commit — rigor regulated commits only what a manual AC cites; not cited in acceptance.md / review-final.md: {', '.join(loose[:5])}"})
    return findings


def _rule_close_facts(c):
    """Rigor regulated: the close document carries the Facts block."""
    findings = []
    fd, regulated = c.fd, c.regulated
    if regulated and any((fd / c).exists() for c in CLOSE_DOCS) and "## Facts" not in "".join((fd / c).read_text(errors="replace") for c in CLOSE_DOCS if (fd / c).exists()):
        findings.append({"file": "close.md", "severity": "warning", "msg": "close document has no '## Facts' block — paste facts_md from mcp_spec_kit_close_feature (CI id, reviewer and model per round, who verified each bug, follow-ups, unconfirmed assumptions)"})
    return findings


def _rule_e2e(c):
    """An e2e criterion needs something that can run it."""
    findings = []
    state, fd = c.state, c.fd
    e2e_acs = [a["id"] for a in _parse_acs(fd) if a["level"] == "e2e"]
    if e2e_acs and not any((fd / c).exists() for c in CLOSE_DOCS):
        if "e2e_env" in state["keys"]["set"] and state["keys"]["e2e_env"] == "none":
            findings.append({"file": "spec.md", "severity": "warning", "msg": f"{', '.join(e2e_acs)} are Verify: e2e but e2e_env: none — the project has no end-to-end harness: prove them at a lower level, or `manual` with the user's words"})
        elif not _checklist()[0].get("acceptance_e2e"):
            findings.append({"file": "specs/merge-checklist.md", "severity": "warning", "msg": f"{', '.join(e2e_acs)} are Verify: e2e but the merge checklist has no acceptance_e2e command — nothing can run them (spec-kit constitution: delivery questions; references/acceptance.md §5)"})
    return findings


def _rule_questions_and_demo(c):
    """Decisions.md Confirm at; the [DEMO] task and its walk."""
    findings = []
    state, fd = c.state, c.fd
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
    return findings


def _rule_review_cap_and_findings(c):
    """Review_max_rounds decision; finding rows as tasks."""
    findings = []
    state, fd, regulated = c.state, c.fd, c.regulated
    fr_state = _final_review(fd)
    if fr_state.get("cap_decision_missing"):
        findings.append({"file": FINAL_REVIEW, "severity": "error" if fr_state["cap_blocks"] else "warning",
                         "msg": f"{fr_state['code_rounds']} code rounds, review_max_rounds: {fr_state['cap']} — the latest round needs '**Cap-decision**: <human> — \"<quoted words>\"' (who allowed the extra round; references/rigor.md)"})
    if state["keys"]["premerge_findings"] == "tasks" and (fd / FINAL_REVIEW).exists():
        rows = {}
        for name in ("review-archive.md", FINAL_REVIEW):
            if (fd / name).exists():
                for m in _FINDING_ROW_RE.finditer((fd / name).read_text(errors="replace")):
                    rows.setdefault(m.group(1), []).append((m.group(2).upper(), [c.strip() for c in m.group(0).strip().strip("|").split("|")]))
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
    return findings


def _rule_keys(c):
    """Profile keys that could not be read."""
    findings = []
    state = c.state
    for bad in state["keys"]["invalid"]:
        findings.append({"file": "specs/merge-checklist.md" if KEY_SPECS.get(bad.split(":")[0], ("merge-checklist",))[0] == "merge-checklist" else "specs/git-conventions.md",
                         "severity": "warning", "msg": f"{bad} — not applied (references/rigor.md, the keys table)"})
    return findings


def _rule_rigor(c):
    """Rigor: unknown value, compliance conflict, a spec lowering it, trunk."""
    findings = []
    fd, conv = c.fd, c.conv
    spec_rigor = _spec_rigor(fd)
    project_rigor = _project_rigor()
    if conv.get("rigor") and _rigor_name(conv["rigor"]) is None:
        findings.append({"file": "specs/git-conventions.md", "severity": "error", "waivable": False, "msg": f"rigor: {conv['rigor']} is not mvp | standard | regulated — read as standard; write one of the three"})
    if spec_rigor and RIGOR_LEVELS.index(spec_rigor) < RIGOR_LEVELS.index(project_rigor) and not _rigor_ruling(fd):
        findings.append({"file": "spec.md", "severity": "error", "msg": f"**Rigor**: {spec_rigor} would lower the project's {project_rigor} — refused: the feature runs at {project_rigor} until decisions.md has a `ruling` row naming Rigor with the owner's quoted words (references/rigor.md)"})
    if conv.get("blocked_branches", "").lower() == "none" and project_rigor != "mvp":
        findings.append({"file": "specs/git-conventions.md", "severity": "warning", "msg": f"blocked_branches: none (trunk) is for rigor mvp — the project is {project_rigor}"})
    return findings


def _rule_security(c):
    """Compliance baseline: Security line, threat model, [SEC] tasks."""
    findings = []
    fd = c.fd
    security = _security_of(fd)
    if security == "missing" and (fd / "spec.md").exists():
        findings.append({"file": "spec.md", "severity": "error" if c.regulated and not _closed_before_gate(fd) else "warning", "msg": "compliance: baseline but no '**Security**: none | low | medium | high' header line with a filled-in level (references/compliance.md §1)"})
    if security == "high" and (fd / "plan.md").exists() and "## Threat Model" not in (fd / "plan.md").read_text(errors="replace"):
        findings.append({"file": "plan.md", "severity": "warning", "msg": "**Security**: high but plan.md has no '## Threat Model' section (references/compliance.md §3)"})
    if security in ("low", "medium", "high") and (fd / "tasks.md").exists() and "[SEC]" not in (fd / "tasks.md").read_text(errors="replace"):
        findings.append({"file": "tasks.md", "severity": "warning", "msg": f"**Security**: {security} but no task carries [SEC] (references/compliance.md §4)"})
    return findings


# weakest → strongest; under rigor regulated a written value below the regulated one is refused
_KEY_STRENGTH = {"final_review": ("self-check", "fresh", "other-model", "other-agent"), "test_freeze": ("off", "diff", "hash"), "ci_before_pr": ("optional", "required")}

# the least a regulated project may write, where that is below the value the constitution writes:
# `diff` leaves a changed acceptance test to the reviewer (another agent under regulated, with the
# diff scan's skipped / removed / deleted-test findings) — a record either way; only `off` leaves none.
# `other-model`: a reviewer on a model that implemented nothing, another model of the same family
# included — a second opinion all the same
_REGULATED_FLOOR = {"test_freeze": "diff", "final_review": "other-model"}


def _rule_regulated_keys(c):
    """Rigor regulated (the project's): a profile key written weaker than the regulated value."""
    findings = []
    if _project_rigor() != "regulated":
        return findings
    keys = c.state["keys"]
    for key, order in _KEY_STRENGTH.items():
        want = _REGULATED_FLOOR.get(key, PROFILE_TEMPLATE["regulated"][key])
        if key not in keys["set"] or order.index(keys[key]) >= order.index(want):
            continue
        if key == "ci_before_pr" and _review_run() == "local":
            continue   # a project without a pipeline has no run to require
        findings.append({"file": f"specs/{KEY_SPECS[key][0]}.md", "severity": "error",
                         "msg": f"{key}: {keys[key]} is weaker than rigor regulated allows ({' | '.join(order[order.index(want):])}) — write {key}: {want}, or lower the project's rigor with the owner's ruling (references/rigor.md)"})
    return findings


def _rule_close_docs(c):
    """Close documents: Architecture Decisions, change record."""
    findings = []
    fd = c.fd
    if any((fd / c).exists() for c in CLOSE_DOCS):
        close_text = "".join((fd / c).read_text(errors="replace") for c in CLOSE_DOCS if (fd / c).exists())
        if "## Architecture Decisions" not in close_text:
            findings.append({"file": "close.md", "severity": "warning", "msg": "close document has no '## Architecture Decisions' section"})
        if not (fd / "change-record.md").exists() and _process(fd) >= 2:
            findings.append({"file": "change-record.md", "severity": "warning", "msg": "closed feature without change-record.md — write it from change-record-template.md"})
    return findings


def _rule_history(c):
    """History.md present when on; Implemented-by when off."""
    findings = []
    state, fd = c.state, c.fd
    if (fd / "history.md").exists():
        if not (fd / "history.md").read_text(errors="replace").lstrip().startswith("#"):
            findings.append({"file": "history.md", "severity": "warning", "msg": "missing title header"})
    elif state["history"]["on"] and (state["current_phase"] > 1 or state["status"] != "new"):
        findings.append({"file": "history.md", "severity": "error", "msg": f"history.md missing — history is on for this feature ({state['history']['source']})"})
    if not state["history"]["on"] and (fd / "tasks.md").exists() and state["tasks"]["done"] and "**Implemented-by**:" not in (fd / "tasks.md").read_text(errors="replace"):
        findings.append({"file": "tasks.md", "severity": "warning", "msg": "history is off — add '**Implemented-by**: <agent>' to the tasks.md header (the review's author check reads it)"})
    return findings


def _rule_waivers(c):
    """decisions.md `waiver` rows that lift nothing: no rule, no human's quoted words, a rule that
    does not exist or one that cannot be waived (references/rigor.md, Waivers)."""
    findings = []
    known = set(LINT_RULE_IDS) | set(CHECK_IDS)
    for w in _waivers(c.fd):
        if not w["valid"]:
            msg = f"{w['id']}: the waiver {w['why']} — it lifts nothing"
        elif w["rule"] not in known:
            msg = f"{w['id']}: the waiver names '{w['rule']}', which is no lint rule and no diff_scan check — it lifts nothing (the rule id is in each finding: rule / check)"
        elif w["rule"] in NOT_WAIVABLE_RULES or w["rule"] in SCAN_NOT_WAIVABLE:
            msg = f"{w['id']}: '{w['rule']}' cannot be waived — it says the record itself is wrong, or it guards conflicts and secrets; fix it"
        else:
            continue
        findings.append({"file": "decisions.md", "severity": "warning", "msg": msg})
    return findings


RULES = [
    _rule_evidence_size,
    _rule_ui_acceptance,
    _rule_project_checks,
    _rule_adr_numbers,
    _rule_test_author,
    _rule_regulated_keys,
    _rule_bugs,
    _rule_tasks,
    _rule_blocked,
    _rule_current_design,
    _rule_review_rounds,
    _rule_acceptance_criteria,
    _rule_acceptance_rounds,
    _rule_size_declared,
    _rule_epic,
    _rule_design_docs,
    _rule_review_shape,
    _rule_reviewer_and_ci,
    _rule_evidence_images,
    _rule_close_facts,
    _rule_e2e,
    _rule_questions_and_demo,
    _rule_review_cap_and_findings,
    _rule_keys,
    _rule_rigor,
    _rule_security,
    _rule_close_docs,
    _rule_history,
    _rule_waivers,
]

LINT_RULE_IDS = tuple(r.__name__.removeprefix("_rule_") for r in RULES)
# rules whose every finding says the record itself is wrong; the rest mark such findings "waivable": False
NOT_WAIVABLE_RULES = ("review_rounds", "acceptance_rounds", "adr_numbers")


def run_lint(feature, state):
    """Every finding of every rule, in registry order, each naming its rule (the function name
    without _rule_); a valid decisions.md `waiver` turns that rule's errors into warnings."""
    c = LintContext(feature, state)
    findings = []
    for rule, rid in zip(RULES, LINT_RULE_IDS):
        for f in rule(c):
            f.setdefault("rule", rid)
            if rid in NOT_WAIVABLE_RULES:
                f["waivable"] = False
            findings.append(f)
    return _apply_waivers(findings, _waivers(c.fd), "rule")
