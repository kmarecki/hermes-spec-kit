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
import functools
import inspect
import json
import re
import subprocess
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from speckit.artifacts import _ac_test_tasks, _parse_acs, _parse_bugs, _parse_results, _parse_tasks, _test_file_stems
from speckit.core import (
    ADR_DIR_CANDIDATES, CLOSE_DOCS, FINAL_REVIEW, FREEZE_FILE, LEGACY_BUG_STATUSES, LEGACY_STATE_FILE,
    PHASES, SPECS_DIR, _AC_IN_NAME_RE, _BUG_HEADER_RE, _HISTORY_ENTRY_RE,
    _PATH_TOKEN_RE, _ROUND_RE, _feature_dir, _git, _json, _not_found,
    _now,
)
from speckit.freeze import _changed_since_red, _digest, _freeze, _frozen_changed, _frozen_drift, _never_failed, _red_outcomes
from speckit.lint import cold_evidence, run_lint
from speckit.loop import _close_line, loop_report as _loop_report
from speckit.project import project_report
from speckit.review import _acceptance_problem, _change_record_md, _change_record_required, _close_doc_problems, _facts, _facts_md, _final_review_problem, _gate_problems
from speckit.scan import run_scan
from speckit.settings import _adr_dir, _conventions, _keys, _process, _rigor
from speckit.state import _derive, _owner_holds_review, _phase_card, _regulated_lint_problems, _stop_answer, _validate_phase, _write_context


mcp = FastMCP("spec-kit-workflow")

_FEATURE_ID_RE = re.compile(r"^(?!\.)[^/\\\x00]+$")   # any directory name; no separators, no leading dot (so no '..')


def tool(name):
    """Register an MCP tool behind one guard: a feature id is a directory name under specs/
    (never a path), and a crash comes back as an error the agent can act on, not a traceback."""
    def register(fn):
        params = inspect.signature(fn).parameters

        @functools.wraps(fn)
        def guarded(*args, **kwargs):
            bound = inspect.signature(fn).bind_partial(*args, **kwargs).arguments
            feature = bound.get("feature")
            if "feature" in params and feature is not None and not (isinstance(feature, str) and _FEATURE_ID_RE.match(feature)):
                return _json({"error": f"'{feature}' is not a feature id — the name of one directory under specs/, not a path"})
            try:
                return fn(*args, **kwargs)
            except Exception as e:   # the tool boundary: every failure is reported in the tool's own shape
                return _json({"error": f"{name} failed: {type(e).__name__}: {e}",
                              "hint": "an artifact under specs/ is unreadable or malformed (a directory where a file is expected, a damaged evidence/acceptance-freeze.json, a bad glob) — fix the file named above and call again"})
        mcp.tool(name=name)(guarded)
        return guarded
    return register


@tool(name="project_status")
def project_status() -> str:
    """Project-level status derived from files: constitution present?, feature count,
    whether a legacy specs/.spec-kit/state.json still exists (it is ignored — delete it).
    """
    return _json(project_report())


@tool(name="discovery_status")
def discovery_status(discovery: str = "") -> str:
    """A discovery (spec-kit-discovery) derived from its files: the cycle, the stage (D1 frame …
    D6 hand-off), what comes next, spike counts and the next SP id, and lint (findings without an
    outcome, rulings not quoted, finished spikes without a write-up or a consequence, code in
    design.md). Without an id: the discoveries of the project and the next discovery number.

    Args:
        discovery: the discovery's directory name under discovery_dir (not a path); empty = list
    """
    from speckit.discovery import list_discoveries, next_discovery_id, discovery_report, _discovery_dir
    if discovery and not _FEATURE_ID_RE.match(discovery):
        return _json({"error": f"'{discovery}' is not a discovery id — the name of one directory under discovery_dir, not a path"})
    if not discovery:
        if _discovery_dir() is None:
            return _json(discovery_report(""))
        return _json({"discovery_dir": str(_discovery_dir()), "discoveries": [discovery_report(r) for r in list_discoveries()], "next_discovery_id": next_discovery_id()})
    return _json(discovery_report(discovery))


@tool(name="project_set_constitution")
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


@tool(name="init_feature")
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


@tool(name="get_feature_state")
def get_feature_state(feature: str) -> str:
    """Derive the feature's phase, status, artifacts, task and bug counts from its files.

    Args:
        feature: Feature ID
    """
    state = _derive(feature)
    if state is None:
        return _not_found(feature)
    return _json({"state": state, "phase_card": _phase_card(state)})


@tool(name="get_next_actions")
def get_next_actions(feature: str) -> str:
    """Available actions from the derived phase, plus the ten-line PHASE CARD. Call this
    after context compaction and before any write.

    `stop` answers "may the agent stop?" from phase 4 on: {"stop": false, "next", "skill",
    "tasks"} — go on with that step — or {"stop": true, "why", "waiting"}; null before a first
    task is done and for a closed feature. `waiting` lists each blocked task with what it waits
    on and each open question (references/preflight.md 6 and 7).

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
    fixable = state["bugs"]["open"] - len(state["held_bugs"])   # a bug an open question names waits for the answer
    if fixable > 0:
        actions.append({"action": "bugfix", "description": f"'bugfix {feature}' — {fixable} open bug(s)"})
    if state["bugs"]["claimed"]:
        actions.append({"action": "verify", "description": f"{state['bugs']['claimed']} claimed bug(s) need an oracle (user / ci / review:<other-agent>)"})
    acc_problem = _acceptance_problem(_feature_dir(feature)) if phase == 5 else None
    review_problem = _final_review_problem(state["final_review"]) if phase == 5 else None
    after = state["keys"]["acceptance_run"] == "after-review"
    owner = _owner_holds_review(state["final_review"])
    review_action = {"action": "final_review", "description": f"Run the final (merge-readiness) review — {review_problem}"}
    tasks_open = state["open_tasks"]["ready"] or state["open_tasks"]["blocked"]
    held_only = state["held_bugs"] and fixable <= 0   # every open bug waits for the answer to an open question
    if owner and phase in (4, 5):
        # only the owner can move the review (its cap, AWAITING-OWNER, an approval): the owner decides first
        actions.insert(0, {"action": "owner_decision", "description": owner})
    if tasks_open or held_only or owner:
        pass   # no review and no round while a task is open (blocked or not), while the only open bugs wait
               # on an open question, or while the review waits on the owner — what `stop` says, the actions say
    elif after:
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
                  "available_actions": actions, "stop": _stop_answer(state), "waiting": state["waiting"],
                  "phase_card": _phase_card(state)})


@tool(name="advance_phase")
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
    draft = {}
    if to_phase == 6 and not (fd / "change-record.md").exists() and (_change_record_required(fd) or _process(fd) >= 2):   # where the gate or lint asks for one
        draft = {"change_record_md": _change_record_md(fd, _facts_md(after["facts"] or _facts(fd, [], []), _close_line(feature))),
                 "change_record_note": "write it to change-record.md and fill the [FILL: …] fields — the rest is read from the feature's files"}
    return _json({"success": True, "from_phase": from_phase, "to_phase": to_phase, **draft,
                  "phase_name": PHASES[to_phase]["name"], "artifacts_verified": artifacts_created,
                  "state": after, "phase_card": _phase_card(after)})


@tool(name="list_features")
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


@tool(name="reopen_feature")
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
    if state["status"] == "close-blocked":
        return _json({"error": f"Feature '{feature}' is not closed: its close document exists but the close gate is shut. This is not a reopen — fix what is listed and run the close again.",
                      "close_blocked": state["close_blocked"]})
    if state["status"] not in ("closed", "reopened"):
        return _json({"error": f"Feature '{feature}' is not closed (status: {state['status']})"})
    return _json({"success": True, "feature": feature, "status": state["status"],
                  "next": "Log the bug(s) in bugs.md via spec-kit-test (Status: open), then run 'bugfix [feature]'",
                  "branch_hint": "{original_prefix}/" + feature + "{reopen_suffix}"})


@tool(name="close_feature")
def close_feature(feature: str) -> str:
    """Validate the close. The close document has an `## Architecture Decisions` section and
    change-record.md exists where required (rigor regulated, P3, Security high); then the one
    close gate: every task done, every bug claimed / verified / superseded (a verified one with
    a Verified-by oracle), acceptance tests frozen unless test_freeze is off, no test that
    passed in the failing run, the latest acceptance round PASS on the current code (when
    spec.md has ACs; after-review: no criterion deferred or manual-unconfirmed), the final
    review READY / READY-WITH-FOLLOWUPS on the current code with its approval and cap decision
    where required, a ci:<run> when ci_before_pr is required, and under rigor regulated no lint
    error (a waived rule's findings are warnings). On success returns facts / facts_md, which
    list every waiver — paste facts_md into close.md's `## Facts`,
    including its last line `- Gate: passed …`, which keeps the feature closed. Reports
    claimed-unverified bugs. Writes nothing.

    Args:
        feature: Feature ID
    """
    state = _derive(feature)
    if state is None:
        return _not_found(feature)
    fd = _feature_dir(feature)
    if not any((fd / c).exists() for c in CLOSE_DOCS):
        return _json({"error": f"Feature '{feature}' has no close.md / implementation-summary.md — write it first (phase {state['current_phase']})"})
    gate, unverified = _gate_problems(fd)
    problems = _close_doc_problems(fd) + gate + _regulated_lint_problems(state)
    facts = state["facts"] or _facts(fd, [], [])
    commits_line = _close_line(feature)
    draft = {} if (fd / "change-record.md").exists() else {"change_record_md": _change_record_md(fd, _facts_md(facts, commits_line))}   # paste it, fill the [FILL: …] fields
    stamp = f"- Gate: passed {_now()} at {_git('rev-parse', '--short', 'HEAD')[1].strip() or 'no commit'}"
    record = fd / "change-record.md"
    if state["rigor"]["level"] == "regulated" and record.exists() and "## Facts" in record.read_text(errors="replace"):
        # the facts have one home: under regulated that is the change record, the auditor's one page
        facts_block = "## Facts\n\nIn `change-record.md` § Facts (the auditor's page).\n" + stamp
    else:
        facts_block = _facts_md(facts, commits_line) + "\n" + stamp
    if problems:
        return _json({"error": "Cannot close: " + "; ".join(problems), "facts": facts, **draft})
    return _json({"success": True, "feature": feature, "status": "closed",
                  "facts": facts, "facts_md": facts_block,
                  "claimed_unverified": unverified,
                  "note": "list claimed_unverified bugs in the close document" if unverified else "all bugs verified or superseded"})


@tool(name="loop_report")
def loop_report(feature: str = None) -> str:
    """What the feature loop cost, per closed feature (a close document under specs/) or for the one
    named, with totals: final-review rounds (all, and those that reviewed code), acceptance rounds,
    bugs, commits by kind (from git, else the close facts' `- Commits by kind:` line), lines by class
    — paperwork (specs/), documentation (adr_dir, design_dir, agents_file, changelog), test, product —
    from the commit that landed the feature (else its branch against the merge base), the
    paperwork-to-product ratio, and declared against measured size. Every figure names its source; a
    figure without one carries the reason ("no git", "branch gone", "no commits found"). Reads the
    files and git; writes nothing.

    Args:
        feature: Feature ID (optional — omit for every closed feature)
    """
    if feature and not _feature_dir(feature).is_dir():
        return _not_found(feature)
    return _json(_loop_report(feature))


@tool(name="update_artifact")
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


@tool(name="auto_detect_features")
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


@tool(name="next_id")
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
            declined = (_conventions().get("adr_dir") or "").lower() == "none"
            return _json({"error": "adr_dir: none — the project keeps no ADR directory (the owner declined one); record the decision in the close document instead" if declined
                          else f"no ADR directory — set adr_dir in specs/git-conventions.md or create one of {list(ADR_DIR_CANDIDATES)}"})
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


@tool(name="lint_artifacts")
def lint_artifacts(feature: str) -> str:
    """Lint bugs.md, tasks.md, history.md, spec.md ACs, acceptance.md and review-final.md
    against the spec-kit schema: status vocabulary, Verified-by on verified bugs, Evidence on claimed bugs,
    ascending ids, summary-table counts, probes per [SEAM], RED files per done [TEST],
    round headers, history header present. Each finding names its rule; a decisions.md `waiver`
    row quoting the owner turns that rule's errors into warnings (waived_by). Returns findings;
    call before every commit.

    Args:
        feature: Feature ID
    """
    state = _derive(feature)
    if state is None:
        return _not_found(feature)
    findings = run_lint(feature, state)
    errors = sum(f["severity"] == "error" for f in findings)
    return _json({"success": errors == 0, "errors": errors, "warnings": len(findings) - errors, "findings": findings})


def _result_files(spec):
    """The existing files a comma-separated list of paths and globs names (relative to the project root)."""
    files = []
    for pattern in [r.strip() for r in spec.split(",") if r.strip()]:
        if Path(pattern).is_absolute():
            matches = [Path(pattern)]
        else:
            matches = sorted(Path(".").glob(pattern)) if any(ch in pattern for ch in "*?[") else [Path(pattern)]
        files.extend(m for m in matches if m.is_file())
    return files


def _record_red(fr, red_now, head):
    """Merge a failing run's outcomes into the freeze record: a recorded failure stands — a later
    run in which the test passes does not erase it; a test that failed now replaces "never failed"."""
    red = fr.setdefault("red", {}) if red_now else {}
    for ac, o in red_now.items():
        if o["failed"] or not (red.get(ac) or {}).get("failed"):
            red[ac] = {**o, "at": _now(), "commit": head.strip() or None}


@tool(name="acceptance_freeze")
def acceptance_freeze(feature: str, refreeze: bool = False, reason: str = "", red_results: str = "") -> str:
    """Record SHA-256 checksums of the acceptance-test files — the files named on tasks.md
    lines that carry [TEST] and [AC-###] — in specs/<feature>/evidence/acceptance-freeze.json.
    Call after each implement phase's RED run. Additive: files already frozen keep their
    checksum; new ones are added. A frozen file that changed is an error unless
    refreeze=true with the user's reason (record the ruling in decisions.md).

    Args:
        feature: Feature ID
        refreeze: Re-hash changed frozen files (only with the user's approval)
        reason: Why the frozen tests changed (required with refreeze)
        red_results: Comma-separated result files or globs (JUnit XML / TRX) of the FAILING run —
            the acceptance tests run without the implementation: before it is written, or with
            it reverted (`git stash` the implementation files, run, `git stash pop`). Recorded per
            AC; a test that passes there cannot fail and blocks the close. This is the proof a
            test-after phase, a refactor or a bugfix can give without writing the test first.
    """
    state = _derive(feature)
    if state is None:
        return _not_found(feature)
    fd = _feature_dir(feature)
    mode = _keys()["test_freeze"]
    _, head = _git("rev-parse", "--short", "HEAD")
    red_now = {}
    if red_results.strip():   # read before anything else: the failing run counts at every test_freeze value
        files = _result_files(red_results)
        if not files:
            return _json({"error": f"red_results names no existing file: {red_results}"})
        red_now = _red_outcomes(fd, _parse_results(files))
        if not red_now:
            return _json({"error": "red_results holds no test whose name carries an AC id of this feature ('AC-003 …', 'test_ac003_…') in the files its [TEST] [AC-###] tasks name",
                          "result_files": [str(f) for f in files]})
        if not any(o["failed"] for o in red_now.values()):
            return _json({"error": "not a failing run: no acceptance test of this feature fails in red_results. Pass the run taken WITHOUT the implementation — before it is written, or with it "
                                   "reverted (git stash push --include-untracked -- <implementation paths>; run; git stash pop). A normal passing run goes to acceptance_status, not here.",
                          "red": red_now})
    if mode == "off":
        if red_now:
            fr = _freeze(fd) or {"files": {}, "history": []}
            _record_red(fr, red_now, head)
            out = fd / FREEZE_FILE
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(fr, indent=2) + "\n")
            return _json({"success": True, "mode": "off", "frozen": 0, "file": str(out), "red": red_now, "never_failed": _never_failed(fd),
                          "note": "test_freeze: off — no guard on the test files; the failing run is recorded"})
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
    _record_red(fr, red_now, head)
    fr["history"].append({"at": _now(), "commit": head.strip() or None, "added": added,
                          "refrozen": changed if refreeze else [], "reason": reason.strip() or None})
    out = fd / FREEZE_FILE
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(fr, indent=2) + "\n")
    return _json({"success": True, "mode": mode, "frozen": len(fr["files"]), "added": added,
                  "refrozen": changed if refreeze else [], "file": str(out),
                  **({"red": red_now, "never_failed": _never_failed(fd)} if red_now else {}),
                  **({"changed_since_red": [] if refreeze else changed,
                      "note": "test_freeze: diff — changes are not refused; the final review reads the AC tests' diff since RED"} if mode == "diff" else {})})


@tool(name="acceptance_status")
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
    files = _result_files(results)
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
    after_review = state["keys"]["acceptance_run"] == "after-review"
    # after-review: the review has run — a deferred criterion would be verified by nobody (acceptance.md §7)
    blocking = counts["fail"] + counts["missing"] + len(regressions) + (counts["deferred"] if after_review else 0)
    result = "STOPPED" if changed else "PASS" if blocking == 0 else "FAIL"
    _, head = _git("rev-parse", "--short", "HEAD")
    return _json({"success": True, "result": result, "commit": head.strip() or None, "counts": counts,
                  "matrix": matrix, "regressions": regressions[:30], "regression_count": len(regressions),
                  "flaky": flaky_hits[:30], "foreign_ac_matches": foreign, "scoped_to": sorted(stems),
                  "frozen_changed": changed, "changed_since_red": _changed_since_red(fd), "result_files": [str(f) for f in files], "test_cases": len(cases),
                  "note": ("PASS = no automated AC failing or missing and no regression; " + ("acceptance_run: after-review — deferred e2e and manual ACs are settled in THIS round: run them, quote the user's confirmation in the row; the gate refuses a round that leaves one open"
                           if state["keys"]["acceptance_run"] == "after-review" else "deferred e2e and manual ACs go to the final review"))
                          + ("; flaky tests need the isolation evidence and the owner's ruling in the round (**Flaky**:)" if flaky_hits else "")})


@tool(name="diff_scan")
def diff_scan(feature: str, base: str = None) -> str:
    """Mechanical merge-readiness scan of the branch diff (merge-base(base, HEAD)..HEAD,
    code outside specs/ only): merge conflicts against base, conflict markers, secrets and
    private keys, focused tests, debugger statements, new TODO/FIXME, forbidden files
    (.pfx/.pem/.bacpac/.env…), files over 1 MB, and changed files that tasks.md/plan.md never
    name (unplanned changes). A decisions.md `waiver` row lifts a check's error, never a
    conflict, secret or forbidden file. Read-only. The final review saves this output as evidence.

    Args:
        feature: Feature ID
        base: Base branch (default: branch_source from specs/git-conventions.md, else main)
    """
    state = _derive(feature)
    if state is None:
        return _not_found(feature)
    return _json(run_scan(feature, base))


@tool(name="archive_feature")
def archive_feature(feature: str) -> str:
    """Make the feature folder cold (references/rigor.md Archive; run by the close after the
    change record, and on reopen): every history.md entry → history-archive.md, verified /
    superseded bugs → bugs-archive.md, review-final.md rounds before the latest →
    review-archive.md. Moves, never deletes; ids stay unique (next_id reads the archives).
    Once the feature has a close document, `evidence_remove` lists what the close may propose to
    remove — oversized result files, images the project does not commit or that nothing cites.
    The tool changes and deletes no evidence file.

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
    cold = []
    if any((fd / d).exists() for d in CLOSE_DOCS):      # an open feature's evidence is still judged by lint and the gate
        keys = _keys()
        cold = cold_evidence(fd, keys["evidence_images"] if "evidence_images" in keys["set"] else None, _rigor(fd)[0] == "regulated")
    return _json({"success": True, "feature": feature, "moved": moved, "evidence_remove": cold, "context": "context.md refreshed",
                  "note": "commit with the close / bugfix commit; the live files now hold only what is open"})


@tool(name="timestamp")
def timestamp() -> str:
    """The real current UTC time (ISO 8601, seconds). Use it for every history entry,
    evidence file header and date field — never type a timestamp from memory.
    """
    return _json({"utc": _now()})


@tool(name="append_history")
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


@tool(name="history_guard")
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


if __name__ == "__main__":
    mcp.run(transport="stdio")
