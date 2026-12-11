"""Acceptance and final-review rounds: gates, the review cap, the close facts, health."""

import re
from pathlib import Path

from .artifacts import _assumptions, _implemented_by, _parse_acs, _parse_bugs, _parse_tasks, _task_mark
from .freeze import _freeze, _never_failed
from .core import (
    ACCEPTANCE, CLOSE_DOCS, FINAL_REVIEW, PASSING_VERDICTS, VERIFIED_BY_RE, _ACC_COMMIT_RE, _ACC_RESULT_RE,
    _APPROVED_BY_RE, _FINDING_ROW_RE, _NOT_A_VALUE, _PATH_TOKEN_RE, _TASK_RE, _REVIEWED_COMMIT_RE, _ROUND_RE, _VERDICT_RE,
)
from .gitstate import _lanes_hint, _stale_since
from .settings import _conventions, _keys, _parse_size, _process, _rigor, _security_of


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
                item = f"{m.group(1)} ({m.group(2).upper()}): {cells[4] if len(cells) > 4 else ''}".rstrip(": ")
                if "deferred" in m.group(0).lower() and item not in follow:
                    follow.append(item)
    pending = _assumptions(fd)
    return {"ci": ci, "pr": _pr_refs(fd) if _keys()["ci_before_pr"] == "pr-gate" else [], "implemented_by": _implemented_by(fd), "rounds": _round_facts(fd),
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
        f"- CI: {', '.join(facts['ci'] + facts.get('pr', [])) or 'none cited'}",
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


_ACC_ROW_RE = re.compile(r"^\|\s*[`*]*(AC-\d{3})[`*]*\s*\|(.*)$", re.M)


def _unsettled_acs(fd):
    """Criteria the latest acceptance round leaves open: a `deferred` row, or a `manual` row
    without the user's quoted confirmation."""
    out = []
    for m in _ACC_ROW_RE.finditer(_last_round_text(fd, ACCEPTANCE)):
        cells = [c.strip().lower() for c in m.group(2).split("|")] + ["", "", ""]   # FRs | Level | Outcome | …
        level, outcome = cells[1], cells[2]
        if "deferred" in outcome and "pass" not in outcome:
            out.append(f"{m.group(1)} deferred")
        elif "manual" in level.split() and not re.search(r"[\"“”„«»'‘’‚]\s*\S", m.group(2)):
            out.append(f"{m.group(1)} manual without the user's quoted confirmation in its row (user: \"…\")")
    return out


def _acceptance_problem(fd, fresh=True):
    """Why acceptance does not open the gate; None when it does or the spec has no ACs. Every
    process level needs one recorded round (references/rigor.md). `fresh=False` leaves out the
    check that no code changed since the round (what a closed feature can no longer satisfy)."""
    if not _parse_acs(fd):
        return None
    ar = _acceptance_round(fd)
    if not ar["present"]:
        if _keys()["acceptance_run"] == "after-review":
            return f"no {ACCEPTANCE} — run the one acceptance round on the final code commit ('accept [feature]', acceptance_run: after-review)"
        return f"no {ACCEPTANCE} — run the acceptance loop ('accept [feature]') first"
    if ar["result"] != "PASS":
        return f"{ACCEPTANCE}: latest round is {ar['result'] or 'without a **Result**'} — every automated AC must pass"
    if ar["commit"] is None:
        return f"{ACCEPTANCE}: latest round has no '**Commit**:' sha"
    if _keys()["acceptance_run"] == "after-review" and (open_acs := _unsettled_acs(fd)):
        # the review has already run: nothing after this round would verify them (references/acceptance.md §7)
        return f"{ACCEPTANCE}: the round leaves criteria unverified — {'; '.join(open_acs)} — run them (or get the user's quoted confirmation) and append a round"
    if fresh and ar["stale"]:
        return f"{ACCEPTANCE}: code changed after the passing round's commit {ar['commit']} — re-run 'accept [feature]'{_lanes_hint(ar['stale_lanes'])}"
    return None


def _approval_required(fd):
    """Why the latest final-review round must name a human approver (references/rigor.md:
    rigor regulated + size L; references/compliance.md: **Security**: high); None when no rule applies."""
    if _rigor(fd)[0] == "regulated" and (_parse_size(fd) or "M") == "L":
        return "rigor regulated + size L"
    if _security_of(fd) == "high":
        return "**Security**: high"
    return None


_CAP_DECISION_RE = re.compile(r"^\*\*Cap-decision(?::\*\*|\*\*:)[ \t]*" + _NOT_A_VALUE + r"\S", re.M | re.I)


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


def _final_review_problem(fr, fresh=True):
    """Why the final review does not open the merge gate; None when it does. `fresh=False`
    leaves out the check that no code changed since the reviewed commit."""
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
    if fresh and fr["stale"]:
        return f"{FINAL_REVIEW}: code changed after the reviewed commit {fr['reviewed_commit']} — re-run the final review (the delta){_lanes_hint(fr.get('stale_lanes') or [])}"
    if fr.get("approval_missing"):
        return f"{FINAL_REVIEW}: {fr['approval_missing']} needs '**Approved-by**: <human> — \"<quoted words>\"' (or '<human> — pr:<id>', the PR approval) in the latest round (references/rigor.md, compliance.md §5)"
    if fr.get("cap_blocks"):
        return (f"{FINAL_REVIEW}: round past review_max_rounds: {fr['cap']} without '**Cap-decision**: <human> — \"<quoted words>\"' — "
                "rigor regulated needs the named human who allowed it (references/rigor.md)")
    return None


_CI_PLACEHOLDER_RE = re.compile(r"(?i)^ci:(pending|none|n/?a|tbd|todo|id|run)$")

BUG_CLOSED_STATUSES = ("claimed", "verified", "superseded")


_GATE_STAMP_RE = re.compile(r"^- Gate: passed \d{4}-\d\d-\d\dT[\d:.+Z-]+ at (?:[0-9a-f]{7,40}|no commit)[ \t]*$", re.M)


def _gate_stamped(fd):
    """True when the close document carries the line close_feature hands out on success
    ("- Gate: passed <time> at <commit>"). A close that passed stays closed: later changes of the
    project's rigor or keys apply to features specified after them (references/rigor.md)."""
    # the exact line, outside a code fence. It is typed into close.md by the agent, so it is as
    # trustworthy as the rest of the close document, not more: close_feature re-runs the gate.
    stamped = any(_GATE_STAMP_RE.search(re.sub(r"^```.*?^```", "", (fd / c).read_text(errors="replace"), flags=re.M | re.S))
                  for c in CLOSE_DOCS if (fd / c).exists())
    # a stamp answers "did settings change since?", not "was it reopened?": a later review round
    # that does not pass means the feature is being worked on again
    # that does not pass, a task added and not done, or a failing acceptance round means the
    # feature is being worked on again. Read from the files only — no git call on this path.
    if not stamped:
        return False
    vm = _VERDICT_RE.search(_last_round_text(fd, FINAL_REVIEW))
    tasks = _parse_tasks((fd / "tasks.md").read_text(errors="replace")) if (fd / "tasks.md").exists() else []
    rm = _ACC_RESULT_RE.search(_last_round_text(fd, ACCEPTANCE))
    return bool(vm) and vm.group(1) in PASSING_VERDICTS and all(t["done"] for t in tasks) and (rm is None or rm.group(1) == "PASS")


def _closed_before_gate(fd):
    """A feature closed before the close document carried `## Facts` — its record stands as it
    was: later rules are not applied to it."""
    docs = [fd / c for c in CLOSE_DOCS if (fd / c).exists()]
    return bool(docs) and not any("## Facts" in d.read_text(errors="replace") for d in docs)


def _unfrozen_tests(fd):
    """True when acceptance tests exist, their tasks are done and nothing froze them
    (`test_freeze` hash or diff): without the freeze a test can be weakened unseen."""
    if _keys()["test_freeze"] == "off" or (_freeze(fd) or {}).get("files"):
        return False
    text = (fd / "tasks.md").read_text(errors="replace") if (fd / "tasks.md").exists() else ""
    for line in text.splitlines():
        m = _TASK_RE.match(line)
        if m and (_task_mark(m) or " ") in "xX" and "[TEST]" in line and "[AC-" in line \
                and any(Path(tok).is_file() for tok in _PATH_TOKEN_RE.findall(line)):
            return True
    return False


def _check_runs(fd, name):
    """[(evidence file name, 'PASS' | 'FAIL' | '?')] of a project check: evidence/*-check-<name>.txt,
    first line 'RESULT: PASS' or 'RESULT: FAIL' followed by the command's output."""
    out = []
    for f in sorted((fd / "evidence").glob(f"*-check-{name}.txt")) if (fd / "evidence").is_dir() else []:
        if f.stem.split("-check-", 1)[1] != name:
            continue   # final-check-be-check-lint.txt belongs to the check "be-check-lint", not to "lint"
        first = (f.read_text(errors="replace").splitlines() or [""])[0].strip().upper()
        out.append((f.name, "PASS" if first == "RESULT: PASS" else "FAIL" if first == "RESULT: FAIL" else "?"))
    return out


def _check_findings(fd, scoped_to=None):
    """The project's checks (`checks:` in the merge checklist) against their evidence: [(name, level,
    message)] for a run that failed or is unreadable, and for a check that never ran. A check with
    `paths=` is asked for only by the diff scan, which knows what the diff touches (`scoped_to` =
    the names it found applicable)."""
    out = []
    for name, c in _keys()["checks"].items():
        runs = _check_runs(fd, name)
        target = f"evidence/final-check-{name}.txt" if set(c["when"]) & {"tail", "review"} else f"evidence/<the phase's name>-check-{name}.txt (e.g. phase-2-check-{name}.txt)"
        how = f"run `{c['command']}` and save a summary of its output (command, exit code, what failed) as {target}, first line 'RESULT: PASS' or 'RESULT: FAIL'"
        bad = [(f, r) for f, r in runs if r != "PASS"]
        if bad:
            said = "; ".join(f"{f} says {r if r != '?' else 'neither RESULT: PASS nor RESULT: FAIL on its first line'}" for f, r in bad)
            out.append((name, c["level"], f"check '{name}' did not pass — {said}: fix what it reports, run `{c['command']}` again and OVERWRITE {', '.join('evidence/' + f for f, _ in bad)} (first line 'RESULT: PASS' or 'RESULT: FAIL'); a failed file blocks until it is replaced"))
        elif not runs and (not c["paths"] if scoped_to is None else name in scoped_to):
            out.append((name, c["level"], f"check '{name}' ({', '.join(c['when'])}) was never run — {how}"))
    return out


def _change_record_md(fd, facts_md=None):
    """change-record.md drafted from the files. Rigor regulated with `facts_md` given: the record
    carries the `## Facts` block itself, so the auditor reads one page and close.md points here.
    Otherwise the facts stay in close.md and the record points at them. Drafted from the files: every field the artifacts already answer is filled,
    every field that needs judgement is a marked blank ([FILL: …]) — never invented. The close
    pastes it and fills the blanks (templates/change-record-template.md is the shape)."""
    from .core import _HISTORY_ENTRY_RE, _git   # local: only this draft needs them
    conv = _conventions()
    spec = (fd / "spec.md").read_text(errors="replace") if (fd / "spec.md").exists() else ""
    title = re.search(r"^# +(?:Feature Specification:\s*)?(.+)$", re.sub(r"^```.*?^```", "", spec, flags=re.M | re.S), re.M)
    branch = _git("rev-parse", "--abbrev-ref", "HEAD")[1].strip()
    branch = branch if branch and branch != "HEAD" else "[FILL: branch]"
    ar, fr = _acceptance_round(fd), _final_review(fd)
    last_review = _last_round_text(fd, FINAL_REVIEW)
    approver = re.search(r"^\*\*Approved-by(?::\*\*|\*\*:)[ \t]*(.+)$", last_review, re.M)
    ev = sorted(p.name for p in (fd / "evidence").glob("*")) if (fd / "evidence").is_dir() else []
    scans = [e for e in ev if e.startswith("final-security_")]
    probes = [e for e in ev if "-probe-" in e]
    manual = [a["id"] for a in _parse_acs(fd) if a["level"] == "manual"]
    dec = (fd / "decisions.md").read_text(errors="replace") if (fd / "decisions.md").exists() else ""
    rulings = []
    for row in dec.splitlines():
        cells = [c.strip().strip("`*").lower() for c in row.strip().strip("|").split("|")]
        if len(cells) >= 3 and cells[2] == "ruling" and re.fullmatch(r"d-\d+", cells[0]) and not cells[1].startswith("["):   # the Kind cell, not a word in the question
            rulings.append(cells[0].upper())
    round_no = (_ROUND_RE.findall(_last_round_text(fd, ACCEPTANCE)) or [ar.get("rounds")])[0]   # the number the round carries, not how many rounds the file holds
    verification = (f"acceptance round {round_no} {ar['result']} @ {ar['commit']}" if ar.get("present") and ar.get("result") and ar.get("commit") else "[FILL: no acceptance.md — how it was verified]") \
        + f" · final review {fr.get('verdict')} @ {fr.get('reviewed_commit')}" * bool(fr.get("verdict") and fr.get("reviewed_commit")) + f" · probes: {len(probes)}" \
        + (f" · manual checks ({', '.join(manual)}): the user's quoted words are in the round's rows" if manual else "")
    inline = bool(facts_md) and _rigor(fd)[0] == "regulated"
    where = "§ Facts below" if inline else "`close.md` § Facts"
    rows = [
        ("Feature / ticket", f"specs/{fd.name}/ · [FILL: tracker id / none]"),
        ("Branch → base", f"{branch} → {conv.get('branch_source') or 'main'} · PR [FILL: link / pending]"),
        ("Size / security level", "spec.md header (`**Size**:`, `**Security**:`) — not repeated here"),
        ("What changed", "[FILL: 2–3 sentences; layers touched; the seams]"),
        ("Why", "[FILL: the requirement, in one line]"),
        ("Security & Privacy impact", "[FILL: from spec.md § Security & Privacy — or \"none — because …\"]"),
        ("Security scans / approval", (", ".join(f"`evidence/{s}`" for s in scans) or "no `final-security_*` evidence") + " · approver: " + (approver.group(1).strip() if approver and _APPROVED_BY_RE.search(last_review) else "none recorded in the latest review round")),
        ("Data / schema / config changes", "[FILL: migrations, settings, infra; reversible? / none]"),
        ("Implemented by", f"{where} (agents) · humans: [FILL: names / none]"),
        ("Reviewed by", f"agent rounds, models and CI runs: {where} · human PR reviewer: [FILL: name / pending]"),
        ("Verification", verification),
        ("Decisions", f"rulings {', '.join(rulings) or 'none'} · ADRs: [FILL: NNNN / none] · unconfirmed assumptions: {where}"),
        ("Deployment approval", "[FILL: who / pipeline run / pending]"),
        ("Rollback", "[FILL: revert PR / redeploy previous artefact / data rollback steps; \"forward-only because …\"]"),
        ("Known follow-ups", f"deferred findings: {where} · deferred ACs, open bugs: [FILL: ids / none]"),
    ]
    timeline = []
    for h in (fd / "history-archive.md", fd / "history.md"):
        if h.exists():
            text = h.read_text(errors="replace")
            entries = list(_HISTORY_ENTRY_RE.finditer(text))
            for i, m in enumerate(entries):
                parts = [x.strip() for x in m.group(2).split("|")] + ["", "", ""]
                # the sha is not in a history entry (it is written before the commit): left to the author
                timeline.append(f"| {m.group(1)} | {parts[0]} | {parts[2] or '[FILL: who]'} | [FILL: sha] | [FILL: evidence / —] |")
    out = [f"# Change Record: {title.group(1).strip() if title else fd.name}", "",
           "> Drafted by the server from the feature's files; the `[FILL: …]` fields are the author's. Pending fields are written as `pending`, never left blank.", "",
           "| Field | Value |", "|-------|-------|"] + [f"| **{k}** | {v} |" for k, v in rows]
    if inline:
        out += ["", facts_md.strip(), "", "> The facts are kept here only; the Facts section of close.md points at this one and carries the gate's line."]
    out += ["", "## Timeline", "", "| Date | Phase | By | Commit | Evidence |", "|------|-------|----|--------|----------|"]
    out += timeline or ["| [FILL: history is off — paste the output of `spec-kit/scripts/spec-kit-history.sh " + fd.name + "` run on the branch before the squash] | | | | |"]
    return "\n".join(out) + "\n"


def _gate_problems(fd, fresh=True):
    """Everything that keeps a feature from closing, read from its files — the ONE list behind
    advance_phase(5 → 6), close_feature, get_next_actions and the derived status. Returns
    (problems, claimed_unverified). Order: work left (tasks, bugs), then the two rounds in the
    order the project runs them. `fresh=False`: without the checks that code did not change since
    a round — what stays true of a feature after it closed."""
    problems, unverified = [], []
    if (fd / "tasks.md").exists():
        left = [t["id"] for t in _parse_tasks((fd / "tasks.md").read_text(errors="replace")) if not t["done"]]
        if left:
            problems.append(f"tasks not done: {left} — finish them; a task that is dropped is marked [X] with 'dropped — D-###' naming its ruling in decisions.md (ids are never deleted)")
    if (fd / "bugs.md").exists():
        for b in _parse_bugs((fd / "bugs.md").read_text(errors="replace")):
            if b["status"] not in BUG_CLOSED_STATUSES:
                # fail closed: a status the parser does not know ("in progress", "`open`") is not a closed one
                if b["status"] in ("open", "in-progress"):
                    problems.append(f"open bugs: {b['id']} is {b['status']} — run bugfix first")
                else:
                    problems.append(f"{b['id']}: Status '{b['raw_status'] or '(none)'}' is not a status the gate knows — write **Status**: claimed | verified | superseded (or open | in-progress)")
            elif b["status"] == "claimed":
                unverified.append(b["id"])
            elif b["status"] == "verified" and not VERIFIED_BY_RE.match(b["verified_by"]):
                problems.append(f"{b['id']} is verified without a Verified-by oracle")
    # project checks, the freeze and ci_before_pr follow today's settings: they are asked of a
    # feature that is closing (fresh), never of one that closed before the setting existed
    # (a check that FAILED is different: its file proves the check was there when the feature closed)
    problems += [msg for _, level, msg in _check_findings(fd) if level == "block" and (fresh or "did not pass" in msg)]
    if fresh and _unfrozen_tests(fd):
        problems.append(f"acceptance tests were never frozen (test_freeze: {_keys()['test_freeze']}) — call acceptance_freeze; pass red_results=<the failing run's result files> when you have them")
    if (never := _never_failed(fd)):
        problems.append(f"{never}: the tests passed in the failing run (without the implementation) — a test that cannot fail proves nothing; fix the test, or re-run with the implementation reverted, and record it again (acceptance_freeze red_results=…; a run in which the test fails clears this)")
    rounds = [_acceptance_problem(fd, fresh), _final_review_problem(_final_review(fd), fresh)]
    if _keys()["acceptance_run"] == "after-review":
        rounds.reverse()   # the review comes first, the one acceptance round after it
    problems += [p for p in rounds if p]
    mode = _keys()["ci_before_pr"]
    if fresh and mode in ("required", "pr-gate") and not rounds[0] and not rounds[1]:
        latest = _last_round_text(fd, FINAL_REVIEW) + "\n" + _last_round_text(fd, ACCEPTANCE)
        cited = [r for r in _CI_REF_RE.findall(latest) if not _CI_PLACEHOLDER_RE.match(r)]
        if mode == "required" and not cited:
            problems.append("ci_before_pr: required — neither the latest final-review round nor the latest acceptance round cites a ci:<run> for the reviewed commit; the pipeline passes on the branch before the PR is opened")
        if mode == "pr-gate" and not cited and not _PR_REF_RE.search(latest + "\n" + _close_docs_text(fd)):
            problems.append("ci_before_pr: pr-gate — neither the latest final-review or acceptance round nor the close documents cite the PR (pr:<id>) whose required checks run the pipeline before the merge, nor a ci:<run>; open the PR (a draft is enough) before the close and cite it")
    return problems, unverified


# `pr:<id>` — the PR whose required checks are the CI run under `ci_before_pr: pr-gate` (commits.md)
_PR_REF_RE = re.compile(r"\bpr:#?\d+\b", re.I)


def _close_docs_text(fd):
    return "\n".join((fd / n).read_text(errors="replace") for n in (*CLOSE_DOCS, "change-record.md") if (fd / n).exists())


def _pr_refs(fd):
    """The PRs cited by the latest review and acceptance rounds and the close documents (facts, CI line)."""
    out = []
    for ref in _PR_REF_RE.findall(_last_round_text(fd, FINAL_REVIEW) + "\n" + _last_round_text(fd, ACCEPTANCE) + "\n" + _close_docs_text(fd)):
        if ref.lower() not in out:
            out.append(ref.lower())
    return out


def _change_record_required(fd):
    """Why this feature needs change-record.md; None when it does not (references/rigor.md):
    every regulated feature, process level P3, Security high."""
    if _rigor(fd)[0] == "regulated":
        return "rigor regulated (every size)"
    if _process(fd) == 3:
        return "process level P3"
    return "**Security**: high" if _security_of(fd) == "high" else None


def _close_doc_problems(fd):
    """What the close documents themselves lack."""
    problems = []
    close_text = "".join((fd / c).read_text(errors="replace") for c in CLOSE_DOCS if (fd / c).exists())
    if "## Architecture Decisions" not in close_text:
        problems.append("close document has no '## Architecture Decisions' section (write 'none met the ADR bar' if so)")
    why = _change_record_required(fd)
    if why and not (fd / "change-record.md").exists():
        problems.append(f"change-record.md missing — required: {why} (rigor.md, compliance.md §6)")
    return problems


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
