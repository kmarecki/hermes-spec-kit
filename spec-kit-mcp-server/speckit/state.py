"""The derived state of a feature, its phase card and context.md."""

import re

from .artifacts import _assumptions, _implemented_by, _parse_acs, _held_bugs, _parse_bugs, _parse_tasks, _task_label, _waiting
from .core import (
    ACCEPTANCE, CLOSE_DOCS, FINAL_REVIEW, PHASES, PREREQUISITES, TRACKED_ARTIFACTS,
    _HISTORY_RE, _ROUND_RE, _feature_dir, _now,
)
from .epics import _epic_defaults
from .review import (
    _acceptance_problem, _acceptance_round, _facts, _closed_before_gate, _final_review, _final_review_problem,
    _gate_problems, _gate_stamped, _health, _unsettled_acs,
)
from .settings import _conventions, _keys, _security_off, _keys_segment, _parse_size, _pre_review, _process, _review_run, _rigor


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
    blocked = []
    size = _parse_size(fd)
    waiting = _waiting(fd, tasks, bugs)
    held = {w["task"] for w in waiting if "task" in w and not w["settled"]}

    if not {"spec.md"} <= present:
        phase, status = 1, "new"
    elif "plan.md" not in present:
        phase, status = 2, "active"
    elif "tasks.md" not in present:
        phase, status = 3, "active"
    elif closed_on_disk:
        if open_bugs:
            phase, status = 5, "reopened"
        elif not _closed_before_gate(fd) and not _gate_stamped(fd) and (blocked := _gate_problems(fd, fresh=False)[0]):
            phase, status = 5, "close-blocked"   # the close document is there, the gate is not open
        else:
            phase, status = 6, "closed"
    elif _open_planned(tasks):
        phase, status = 4, "active"          # a bug logged on the way does not end the implement phase
    elif tasks and all(t["done"] for t in tasks) or "bugs.md" in present:
        phase, status = 5, "active"          # with a bugs.md the open tasks left are bugfix tasks: the bugfix loop
    else:
        phase, status = 4, "active"

    return {
        "feature": feature,
        "current_phase": phase,
        "phase_name": PHASES[phase]["name"],
        "status": status,
        "close_blocked": blocked,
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
        # open tasks by what can be done now; `waiting`: what each blocked task and open question waits on
        "open_tasks": {"ready": [t["id"] for t in tasks if not t["done"] and t["id"] not in held],
                       "blocked": [t["id"] for t in tasks if not t["done"] and t["id"] in held]},
        "waiting": waiting,
        "held_bugs": _held_bugs(fd, bugs),   # open bugs an open question names — not for the bugfix chain
        "bugs": {"total": len(bugs), "open": len(open_bugs), "claimed": len(claimed),
                 "verified": sum(b["status"] == "verified" for b in bugs),
                 "superseded": sum(b["status"] == "superseded" for b in bugs)},
        "derived_at": _now(),
    }


def _blocked_note(state):
    n = len((state.get("open_tasks") or {}).get("blocked", []))
    return f" · {n} blocked" if n else ""


def _waiting_line(state):
    """One line for context.md: what the feature waits on (None when nothing)."""
    parts = [f"{w['task']} on {w['on']}" + (" (settled — remove the tag)" if w["settled"] else "") for w in state.get("waiting", []) if "task" in w]
    parts += [f"{w['ask']} unanswered" for w in state.get("waiting", []) if "ask" in w and not w["tasks"]]
    return "waiting: " + " · ".join(parts[:8]) + (" …" if len(parts) > 8 else "") if parts else None


def _owner_holds_review(fr):
    """The final review's message when only the owner can move it — at its cap, AWAITING-OWNER,
    a required approval or cap decision missing; None otherwise (also when there is no review)."""
    if not (fr or {}).get("present"):
        return None
    problem = _final_review_problem(fr)
    if fr.get("at_cap") or fr.get("verdict") == "AWAITING-OWNER" or problem and ("Approved-by" in problem or "Cap-decision" in problem):
        return problem
    return None


def _stop_answer(state):
    """May the agent stop? One answer from the derived state (preflight.md 7): None before
    phase 4, for a closed feature and until a first task is done (the owner's confirmations and
    the pre-implement review are not on disk); else {"stop": True, "why", "waiting"} or
    {"stop": False, "next", "skill", "tasks"}. The first matching row of the table in
    references/preflight.md. It overrides no BLOCK, STOP or ASK of a skill."""
    phase = state["current_phase"]
    if phase not in (4, 5) or state["status"] == "closed" or (phase == 4 and not state["tasks"]["done"]):
        return None
    fd = _feature_dir(state["feature"])
    go = lambda nxt, skill, tasks=(): {"stop": False, "next": nxt, "skill": skill, "tasks": list(tasks)}
    halt = lambda why: {"stop": True, "why": why, "waiting": state["waiting"]}
    fr = state.get("final_review") or {"present": False}
    if _owner_holds_review(fr):
        return halt(_owner_holds_review(fr))                         # the owner decides, a bug open or not
    ready, blocked = state["open_tasks"]["ready"], state["open_tasks"]["blocked"]
    if ready:
        settled = [w["task"] for w in state["waiting"] if w.get("settled")]
        note = f" — remove the settled tag from {', '.join(settled)} first" if settled else ""
        left = f"; {len(blocked)} blocked task(s) wait" if blocked else ""
        return go(f"implement the open task(s){note}{left}", "spec-kit-implement", ready)
    held = state.get("held_bugs", [])
    fixable = state["bugs"]["open"] - len(held)
    if fixable > 0:
        return go(f"bugfix chain for the {fixable} open bug(s) no open question holds: plan → tasks → implement", "spec-kit-workflow")
    if blocked or held:
        on = {w["task"]: w["on"] for w in state["waiting"] if "task" in w}
        waits = [f"{t} on {on[t]}" for t in blocked] + [f"{b} on the open question that names it" for b in held]
        return halt("everything open waits: " + "; ".join(waits)
                    + " — answer the question / bring the environment up, or drop the task by a ruling ([X] 'dropped — D-###')")
    if phase == 4:
        return go("the implement tail, then advance_phase(from_phase=4)", "spec-kit-implement")
    review_problem = _final_review_problem(fr) if fr.get("present") else "no final review yet"
    acc_problem = _acceptance_problem(fd)
    review = go(f"the final review — {review_problem}" + (" (file a NOT READY round's findings first)" if fr.get("verdict") == "NOT READY" else ""), "spec-kit-review")
    after = state["keys"]["acceptance_run"] == "after-review"
    if after and review_problem:
        return review
    if acc_problem:
        round_ = (state.get("acceptance") or {}).get("round") or {}
        open_acs = _unsettled_acs(fd) if after and round_.get("result") == "PASS" and not round_.get("stale") else []
        if open_acs and all("manual" in a for a in open_acs):
            return halt("the acceptance round waits only for the user's words on: " + "; ".join(open_acs))
        return go(f"the acceptance round — {acc_problem}", "spec-kit-test")
    if review_problem:
        return review
    ok, reason = _validate_phase(state, 6)
    if ok:
        return go("the close", "spec-kit-summarize")
    problems = _gate_problems(fd)[0]
    if problems and all(p.startswith("ci_before_pr") for p in problems) and _conventions().get("always_push", "").lower() not in ("true", "until-pr"):
        return halt(f"the close gate needs a pipeline run and the push is the owner's (always_push gives no leave) — {problems[0]}")
    return go(f"clear the close gate — {reason}", "spec-kit-summarize")


def _phase_card(state):
    """Ten lines to re-read after context compaction."""
    f = state["feature"]
    phase = state["current_phase"]
    allowed = {
        1: "spec.md only — no code",
        2: "plan.md, research.md, data-model.md, contracts/*, quickstart.md — no code",
        3: "tasks.md only — no code",
        4: "source code, tasks.md [X] marks, bugs.md status→claimed with Evidence",
        5: "bugs.md (log before fix; verified needs an oracle), acceptance.md and review-final.md rounds, tasks.md BF-### lines for review findings (premerge_findings: tasks)",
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
        f"phase: {phase} ({state['phase_name']})  status: {state['status']}  size: {state['size']}{'' if state['size_declared'] else ' (undeclared — treated as M)'}  rigor: {state['rigor']['level']} ({state['rigor']['source']}{', security profile off — compliance: none' if _security_off() else ''})  process: {state['process']}  health: {state['health']}%",
        f"allowed writes: {allowed}",
        f"next gate: {gate}" + (" · CLOSE BLOCKED (the close document exists, the gate is shut — not a reopen): " + "; ".join(state["close_blocked"][:3]) if state.get("close_blocked") else ""),
        f"tasks: {state['tasks']['done']}/{state['tasks']['total']} done ({state['tasks']['bugfix']} BF){_blocked_note(state)} · implemented by: {', '.join(state['implemented_by']) or '—'} (a reviewer in this list = self-review)",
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
    if _waiting_line(state):
        lines.append(_waiting_line(state))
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


def _regulated_lint_problems(state):
    """Rigor regulated closes on a clean lint: its error findings, each as a gate problem."""
    if state["rigor"]["level"] != "regulated":
        return []
    from .lint import run_lint   # lint reads the derived state; imported here to keep the modules acyclic
    errs = [f for f in run_lint(state["feature"], state) if f["severity"] == "error"]
    return [f"lint error (rigor regulated closes on a clean lint) — {f['file']}: {f['msg']}" for f in errs[:8]] \
        + ([f"… and {len(errs) - 8} more lint error(s) — run lint_artifacts"] if len(errs) > 8 else [])


def _open_planned(tasks):
    """Ids of the planned tasks (T###) still open. While one is, the feature is in phase 4
    whatever else is on disk; bugfix tasks (BF-###) are worked in phase 5."""
    return [t["id"] for t in tasks if t["kind"] == "T" and not t["done"]]


def _validate_phase(state, to_phase):
    fd = _feature_dir(state["feature"])
    for art in PREREQUISITES.get(to_phase, []):
        if not (fd / art).exists():
            return False, f"Prerequisite not met: {art} must exist"
    if to_phase == 5:
        tasks = _parse_tasks((fd / "tasks.md").read_text(errors="replace"))
        left = [_task_label(t) for t in tasks if not t["done"] and (t["kind"] == "T" or not (fd / "bugs.md").exists())]
        if left:
            return False, f"Prerequisite not met: tasks not done: {left}"
    if to_phase == 6:
        problems = _gate_problems(fd)[0] + _regulated_lint_problems(state)
        if problems:
            return False, "Prerequisite not met: " + "; ".join(problems)
    return True, None
