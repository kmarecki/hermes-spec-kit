#!/usr/bin/env python3
"""Workflow integration tests for the derive-and-enforce MCP server.

Every test runs in a fresh temporary project directory with real files under
specs/<feature>/ — the server derives state from them and persists nothing.

Run:  python3 spec-kit-mcp-server/test_workflow.py
"""

import anyio, json, os, sys, tempfile, shutil, subprocess
from pathlib import Path

from mcp import StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.session import ClientSession

SERVER_SCRIPT = Path(__file__).resolve().parent / "server.py"
failures = 0


def check(label, ok, detail=""):
    global failures
    if ok:
        print(f"  ✓ {label}")
    else:
        print(f"  ✗ {label}  {detail}")
        failures += 1


async def call(s, tool, args=None):
    r = await s.call_tool(tool, args or {})
    return json.loads(r.content[0].text)


FINAL = """
## Round {n} — 2026-10-26 — review:hermes · model: m-1

**Verdict**: {v}
**Reviewed-commit**: {c}
"""


def git(root, *args):
    subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", *args], cwd=root, check=True,
                   capture_output=True)


def write(root, feature, name, text="# x\n"):
    p = Path(root) / "specs" / feature / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


BUGS = """# Bug Report

## Bug Log

### BUG-001: first
- **Status**: {s1}
- **Evidence**: {e1}
- **Verified-by**: {v1}

### BUG-002: second
- **Status**: {s2}
- **Evidence**: [output:/probe: files]
- **Verified-by**: [user / ci:<run-id> / review:<other-agent>]

---

## Summary

| Bug ID | Severity | Area | Status | Needs Clarification |
|--------|----------|------|--------|---------------------|
| BUG-001 | minor | x | {s1} | no |
| BUG-002 | minor | x | {s2} | no |

**Total Bugs**: 2
"""

TASKS = """# Tasks
- [{a}] T001 first task — src/a.py
- [{b}] T002 second task — src/b.py
- [ ] BF-001 fix — src/c.py
"""


# ── Tests ──────────────────────────────────────────────────────────────────


async def test_derivation(s, root):
    print("\n═══ Phase derivation from files ═══")
    d = await call(s, "get_feature_state", {"feature": "nope"})
    check("missing feature → error", "error" in d)

    d = await call(s, "init_feature", {"feature": "f1", "name": "Feature one"})
    check("init_feature creates the directory (no history.md: default large)", d["success"] and (Path(root) / "specs/f1").is_dir() and not (Path(root) / "specs/f1/history.md").exists())
    check("  new feature is phase 1 / new", d["state"]["current_phase"] == 1 and d["state"]["status"] == "new")
    d = await call(s, "init_feature", {"feature": "f1"})
    check("duplicate init → already exists", "already exists" in d.get("error", ""))

    write(root, "f1", "spec.md");                      d = await call(s, "get_feature_state", {"feature": "f1"})
    check("spec.md → phase 2 (plan)", d["state"]["current_phase"] == 2)
    write(root, "f1", "plan.md");                      d = await call(s, "get_feature_state", {"feature": "f1"})
    check("plan.md → phase 3 (tasks)", d["state"]["current_phase"] == 3)
    write(root, "f1", "tasks.md", TASKS.format(a=" ", b=" ")); d = await call(s, "get_feature_state", {"feature": "f1"})
    check("tasks.md pending → phase 4 (implement)", d["state"]["current_phase"] == 4)
    check("  task counts derived", d["state"]["tasks"] == {"total": 3, "done": 0, "bugfix": 1})
    check("  phase card present (10 lines)", d["phase_card"].count("\n") == 9 and "PHASE CARD" in d["phase_card"])
    write(root, "f1", "bugs.md", BUGS.format(s1="open", e1="x", v1="x", s2="claimed")); d = await call(s, "get_feature_state", {"feature": "f1"})
    check("bugs.md with planned tasks open → still phase 4 (implement)", d["state"]["current_phase"] == 4)
    d = await call(s, "get_next_actions", {"feature": "f1"})
    check("  the advance to test is blocked by the open tasks", any(a.get("blocked") and "T001" in a.get("reason", "") for a in d["available_actions"] if a["action"] == "advance_to_test"), json.dumps(d["available_actions"]))
    write(root, "f1", "tasks.md", TASKS.format(a="x", b="x")); d = await call(s, "get_feature_state", {"feature": "f1"})
    check("planned tasks done + bugs.md → phase 5 (test), a bugfix task still open", d["state"]["current_phase"] == 5)
    check("  bug counts: 1 open, 1 claimed", d["state"]["bugs"]["open"] == 1 and d["state"]["bugs"]["claimed"] == 1)
    write(root, "f1", "close.md");                     d = await call(s, "get_feature_state", {"feature": "f1"})
    check("close.md + open bug → reopened at phase 5", d["state"]["status"] == "reopened" and d["state"]["current_phase"] == 5)
    write(root, "f1", "bugs.md", BUGS.format(s1="verified", e1="output:e/a.txt", v1="ci:816", s2="superseded")); d = await call(s, "get_feature_state", {"feature": "f1"})
    check("close.md + no open bugs → closed at phase 6", d["state"]["status"] == "closed" and d["state"]["current_phase"] == 6)

    check("no state file was written", not (Path(root) / "specs/.spec-kit").exists())


async def test_blocked_and_stop(s, root):
    print("\n═══ blocked tasks and the stop answer over stdio ═══")
    write(root, "w1", "spec.md"); write(root, "w1", "plan.md")
    write(root, "w1", "tasks.md", "# Tasks\n- [x] T001 first — src/a.py\n- [ ] T002 [BLOCKED: D-001] second — src/b.py\n- [ ] T003 third — src/c.py\n")
    write(root, "w1", "decisions.md", "# D\n\n| ID | Date (UTC) | Kind | Phase | Question | Taken | Alternative not taken | Source | Confirm at |\n|---|---|---|---|---|---|---|---|---|\n| D-001 | t | ask | Phase 4 | drop the row? | waiting | — | agent:claude | — |\n")
    d = await call(s, "get_next_actions", {"feature": "w1"})
    check("next actions carry the waiting list", {"task": "T002", "on": "D-001", "settled": False} in d.get("waiting", []) and {"ask": "D-001", "tasks": ["T002"]} in d.get("waiting", []), json.dumps(d.get("waiting")))
    check("  and the stop answer: go on with the unblocked task", (d.get("stop") or {}).get("stop") is False and d["stop"]["tasks"] == ["T003"], json.dumps(d.get("stop")))
    check("  the card says one task is blocked", "· 1 blocked ·" in d["phase_card"])
    write(root, "w1", "tasks.md", "# Tasks\n- [x] T001 first — src/a.py\n- [ ] T002 [BLOCKED: D-001] second — src/b.py\n- [x] T003 third — src/c.py\n")
    d = await call(s, "get_next_actions", {"feature": "w1"})
    check("every open task waits on the question: stop, phase 4 holds", d["stop"]["stop"] is True and "D-001" in d["stop"]["why"] and d["current_phase"] == 4, json.dumps(d.get("stop")))
    check("  the answer does not contradict the actions: no review, round or close is offered", not [a for a in d["available_actions"] if a["action"] in ("final_review", "accept", "close_feature") or (a["action"] == "advance_to_test" and not a.get("blocked"))], json.dumps(d["available_actions"]))
    blocked = [a for a in d["available_actions"] if a["action"] == "advance_to_test"]
    check("  the blocked advance names what the task waits on", blocked and "T002 (blocked on D-001)" in blocked[0].get("reason", ""), json.dumps(blocked))
    dec_bug = "# D\n\n| ID | Date (UTC) | Kind | Phase | Question | Taken | Alternative not taken | Source | Confirm at |\n|---|---|---|---|---|---|---|---|---|\n| D-001 | t | ask | Phase 4 | BUG-001 is in shared code: fix it here? | waiting | — | agent:claude | — |\n"
    write(root, "w2", "spec.md"); write(root, "w2", "plan.md"); write(root, "w2", "decisions.md", dec_bug)
    write(root, "w2", "tasks.md", "# Tasks\n- [x] T001 first — src/a.py\n- [ ] T002 [BLOCKED: D-001] second — src/b.py\n")
    write(root, "w2", "bugs.md", "# Bugs\n\n### BUG-001: shared\n- **Status**: open\n")
    d = await call(s, "get_next_actions", {"feature": "w2"})
    check("a bug an open question names: stop, and no bugfix is offered", d["stop"]["stop"] is True and "BUG-001" in d["stop"]["why"] and "bugfix" not in [a["action"] for a in d["available_actions"]], json.dumps([d["stop"], d["available_actions"]]))
    write(root, "w3", "spec.md", "# S\n\n- **AC-001** (FR-001) Given a, When b, Then c — Verify: command\n\n- **FR-001**: x\n"); write(root, "w3", "plan.md")
    write(root, "w3", "tasks.md", "# Tasks\n- [x] T001 first — src/a.py\n- [ ] BF-001 [BLOCKED: env] fix — src/b.py\n")
    write(root, "w3", "bugs.md", "# Bugs\n\n### BUG-001: x\n- **Status**: claimed\n- **Evidence**: output:evidence/x.txt\n")
    d = await call(s, "get_next_actions", {"feature": "w3"})
    names = [a["action"] for a in d["available_actions"]]
    check("phase 5, the only open task blocked on the environment: stop, and neither a review nor a round is offered", d["current_phase"] == 5 and d["stop"]["stop"] is True and not {"final_review", "accept", "close_feature"} & set(names), json.dumps([d["stop"], names]))
    write(root, "w3", "tasks.md", "# Tasks\n- [x] T001 first — src/a.py\n- [ ] BF-001 fix — src/b.py\n")
    d = await call(s, "get_next_actions", {"feature": "w3"})
    names = [a["action"] for a in d["available_actions"]]
    check("phase 5, a bugfix task open: go on with implement, no review or round offered before it is done", d["stop"]["skill"] == "spec-kit-implement" and not {"final_review", "accept"} & set(names), json.dumps([d["stop"], names]))
    # before-review (the default order): a stop never comes with a round or a review on offer
    write(root, "w4", "spec.md", "# S\n\n- **AC-001** (FR-001) Given a, When b, Then c — Verify: command\n\n- **FR-001**: x\n"); write(root, "w4", "plan.md"); write(root, "w4", "decisions.md", dec_bug)
    write(root, "w4", "tasks.md", "# Tasks\n- [x] T001 first — src/a.py\n"); write(root, "w4", "bugs.md", "# Bugs\n\n### BUG-001: shared\n- **Status**: open\n")
    d = await call(s, "get_next_actions", {"feature": "w4"})
    names = [a["action"] for a in d["available_actions"]]
    check("every task done, the only open bug held by an open question: stop, no round and no bugfix offered", d["current_phase"] == 5 and d["stop"]["stop"] is True and not {"accept", "final_review", "bugfix", "close_feature"} & set(names), json.dumps([d["stop"], names]))
    write(root, "w4", "bugs.md", "# Bugs\n\n### BUG-001: shared\n- **Status**: open\n\n### BUG-002: ours\n- **Status**: open\n")
    d = await call(s, "get_next_actions", {"feature": "w4"})
    names = [a["action"] for a in d["available_actions"]]
    check("  with a second open bug nobody holds: go on with the bugfix chain, which is offered", d["stop"]["stop"] is False and d["stop"]["skill"] == "spec-kit-workflow" and "bugfix" in names, json.dumps([d["stop"], names]))
    write(root, "w5", "spec.md", "# S\n\n- **AC-001** (FR-001) Given a, When b, Then c — Verify: command\n\n- **FR-001**: x\n"); write(root, "w5", "plan.md")
    write(root, "w5", "tasks.md", "# Tasks\n- [x] T001 first — src/a.py\n")
    write(root, "w5", "review-final.md", "# R\n\n## Round 1 — d — review:codex · model: m\n\n**Verdict**: AWAITING-OWNER\n**Reviewed-commit**: abc1234\n")
    d = await call(s, "get_next_actions", {"feature": "w5"})
    names = [a["action"] for a in d["available_actions"]]
    check("the review awaits the owner while the round is due: stop, owner_decision first, no round offered", d["stop"]["stop"] is True and names[0] == "owner_decision" and not {"accept", "final_review"} & set(names), json.dumps([d["stop"], names]))
    write(root, "w5", "tasks.md", "# Tasks\n- [x] T001 first — src/a.py\n- [ ] BF-001 fix — src/b.py\n"); write(root, "w5", "bugs.md", "# Bugs\n\n### BUG-001: x\n- **Status**: open\n")
    d = await call(s, "get_next_actions", {"feature": "w5"})
    names = [a["action"] for a in d["available_actions"]]
    check("  the same with a task and a bug open in phase 5: owner_decision is still listed first", d["stop"]["stop"] is True and names[0] == "owner_decision", json.dumps([d["stop"], names]))
    d = await call(s, "get_feature_state", {"feature": "w1"})
    check("the feature state lists the open tasks by kind", d["state"]["open_tasks"] == {"ready": [], "blocked": ["T002"]}, json.dumps(d["state"].get("open_tasks")))
    d = await call(s, "lint_artifacts", {"feature": "w1"})
    check("lint is clean for a well-formed block", not [f for f in d["findings"] if "BLOCKED" in f["msg"] or "D-001" in f["msg"]], json.dumps(d["findings"]))
    write(root, "w1", "tasks.md", "# Tasks\n- [x] T001 first — src/a.py\n- [x] T002 second — src/b.py\n- [x] T003 third — src/c.py\n")
    d = await call(s, "get_next_actions", {"feature": "w1"})
    names = [a["action"] for a in d["available_actions"]]
    check("all tasks done: the answer names a step the actions also offer", d["stop"]["stop"] is False and ((d["stop"]["skill"] == "spec-kit-review" and "final_review" in names) or (d["stop"]["skill"] == "spec-kit-test" and "accept" in names) or (d["stop"]["skill"] == "spec-kit-summarize")), json.dumps([d["stop"], names]))


async def test_advance_validation(s, root):
    print("\n═══ advance_phase validates, never writes ═══")
    write(root, "f2", "spec.md")
    d = await call(s, "advance_phase", {"feature": "f2", "from_phase": 1, "artifacts_created": ["spec.md"]})
    check("advance 1→2 with spec.md on disk", d["success"] and d["to_phase"] == 2)
    d = await call(s, "advance_phase", {"feature": "f2", "from_phase": 1, "artifacts_created": ["plan.md"]})
    check("artifact claimed but not on disk → error", "not on disk" in d.get("error", ""))
    d = await call(s, "advance_phase", {"feature": "f2", "from_phase": 3})
    check("wrong from_phase → Phase mismatch", "Phase mismatch" in d.get("error", ""))
    d = await call(s, "advance_phase", {"feature": "f2", "from_phase": 0})
    check("phase 0 → project-level error", "project-level" in d.get("error", ""))
    write(root, "f2", "plan.md"); write(root, "f2", "tasks.md", TASKS.format(a="x", b="x"))
    write(root, "f2", "bugs.md", BUGS.format(s1="open", e1="x", v1="x", s2="open"))
    d = await call(s, "advance_phase", {"feature": "f2", "from_phase": 5})
    check("5→6 blocked by open bugs", "open bugs" in d.get("error", ""))
    d = await call(s, "get_next_actions", {"feature": "f2"})
    acts = [a["action"] for a in d["available_actions"]]
    check("next actions: bugfix offered, close blocked", "bugfix" in acts and any(a.get("blocked") for a in d["available_actions"] if a["action"] == "advance_to_close"))
    write(root, "f2", "close.md")
    d = await call(s, "advance_phase", {"feature": "f2", "from_phase": 5})
    check("reopened feature (close doc + open bugs) still blocked by open bugs", "open bugs" in d.get("error", ""))
    write(root, "f2", "bugs.md", BUGS.format(s1="verified", e1="output:x", v1="user", s2="superseded"))
    d = await call(s, "advance_phase", {"feature": "f2", "from_phase": 5})
    check("closed feature → use reopen", "closed" in d.get("error", ""))


async def test_close_and_reopen(s, root):
    print("\n═══ close_feature / reopen_feature ═══")
    write(root, "f3", "spec.md"); write(root, "f3", "plan.md"); write(root, "f3", "tasks.md", TASKS.format(a="x", b="x"))
    d = await call(s, "reopen_feature", {"feature": "f3"})
    check("reopen non-closed → error", "not closed" in d.get("error", ""))
    d = await call(s, "close_feature", {"feature": "f3"})
    check("close without close doc → error", "no close.md" in d.get("error", ""))
    write(root, "f3", "close.md")
    d = await call(s, "close_feature", {"feature": "f3"})
    check("close without ADR section / final review → error",
          "Architecture Decisions" in d.get("error", "") and "review-final.md" in d.get("error", ""))
    write(root, "f3", "close.md", "# Close\n\n## Architecture Decisions\n\nnone met the ADR bar\n")
    write(root, "f3", "review-final.md", FINAL.format(n=1, v="NOT READY", c="abc1234"))
    d = await call(s, "close_feature", {"feature": "f3"})
    check("close with NOT READY verdict → error", "NOT READY" in d.get("error", ""))
    write(root, "f3", "review-final.md", FINAL.format(n=1, v="NOT READY", c="abc1234") + FINAL.format(n=2, v="AWAITING-OWNER", c="abc1234"))
    d = await call(s, "close_feature", {"feature": "f3"})
    check("close with AWAITING-OWNER → error naming the owner", "AWAITING-OWNER" in d.get("error", ""))
    write(root, "f3", "review-final.md", FINAL.format(n=1, v="NOT READY", c="abc1234") + FINAL.format(n=2, v="READY", c="abc1234"))
    write(root, "f3", "spec.md", "# Spec\n\n**Size**: L — x\n")
    d = await call(s, "close_feature", {"feature": "f3"})
    check("close without change-record.md at P3 → error", "change-record.md" in d.get("error", ""), json.dumps(d))
    write(root, "f3", "spec.md")
    write(root, "f3", "change-record.md", "# Change Record\n")
    write(root, "f3", "bugs.md", BUGS.format(s1="verified", e1="output:x", v1="", s2="claimed"))
    d = await call(s, "close_feature", {"feature": "f3"})
    check("verified without Verified-by → error", "without a Verified-by" in d.get("error", ""))
    write(root, "f3", "bugs.md", BUGS.format(s1="verified", e1="output:x", v1="review:claude", s2="claimed"))
    d = await call(s, "close_feature", {"feature": "f3"})
    check("close with an open fix task → error naming it", "tasks not done" in d.get("error", "") and "BF-001" in d.get("error", ""), json.dumps(d))
    write(root, "f3", "tasks.md", TASKS.format(a="x", b="x").replace("- [ ] BF-001", "- [x] BF-001"))
    d = await call(s, "close_feature", {"feature": "f3"})
    check("close ok, claimed bug reported as unverified", d.get("success") and d["claimed_unverified"] == ["BUG-002"], json.dumps(d))
    d = await call(s, "reopen_feature", {"feature": "f3"})
    check("reopen closed feature ok, writes nothing", d.get("success") and "bugs.md" in d["next"])
    d = await call(s, "list_features")
    f3 = [f for f in d["features"] if f["feature"] == "f3"][0]
    check("list_features derives closed/phase 6", f3["status"] == "closed" and f3["phase"] == 6 and f3["claimed_bugs"] == 1)


async def test_update_artifact(s, root):
    print("\n═══ update_artifact checks disk ═══")
    write(root, "f4", "spec.md")
    d = await call(s, "update_artifact", {"feature": "f4", "artifact": "spec.md", "status": "present"})
    check("present + on disk → ok", d.get("success"))
    d = await call(s, "update_artifact", {"feature": "f4", "artifact": "plan.md", "status": "present"})
    check("present + missing → error", "not on disk" in d.get("error", ""))
    d = await call(s, "update_artifact", {"feature": "f4", "artifact": "spec.md", "status": "absent"})
    check("absent + on disk → error", "exists on disk" in d.get("error", ""))


async def test_project_tools(s, root):
    print("\n═══ project_status / project_set_constitution ═══")
    d = await call(s, "project_status")
    check("version 3, constitution absent, no legacy state", d["version"] == 3 and d["constitution"] == "absent" and d["legacy_state_file"] is False)
    d = await call(s, "project_set_constitution", {"status": "present"})
    check("set present without file → error", "write the file first" in d.get("error", ""))
    (Path(root) / "specs/constitution.md").write_text("# C")
    d = await call(s, "project_set_constitution", {"status": "present", "principles": '{"testing": "A"}'})
    check("set present with file → ok, principles echoed", d.get("success") and d["principles"]["testing"] == "A")
    (Path(root) / "specs/.spec-kit").mkdir(); (Path(root) / "specs/.spec-kit/state.json").write_text("{}")
    d = await call(s, "auto_detect_features")
    check("auto_detect reports legacy state file", d["legacy_state_file"] is True and d["success"])


async def test_next_id_and_lint(s, root):
    print("\n═══ next_id / lint_artifacts ═══")
    write(root, "f5", "spec.md"); write(root, "f5", "plan.md")
    write(root, "f5", "tasks.md", TASKS.format(a="x", b=" "))
    write(root, "f5", "bugs.md", BUGS.format(s1="resolved", e1="x", v1="x", s2="verified"))
    d = await call(s, "next_id", {"feature": "f5", "kind": "BUG"})
    check("next BUG id is BUG-003", d["next_id"] == "BUG-003")
    d = await call(s, "next_id", {"feature": "f5", "kind": "T"})
    check("next T id is T003", d["next_id"] == "T003")
    d = await call(s, "next_id", {"feature": "f5", "kind": "BF"})
    check("next BF id is BF-002", d["next_id"] == "BF-002")
    d = await call(s, "next_id", {"feature": "f5", "kind": "X"})
    check("unknown kind → error", "error" in d)
    d = await call(s, "lint_artifacts", {"feature": "f5"})
    msgs = " | ".join(f["msg"] for f in d["findings"])
    check("lint flags legacy 'resolved' as warning", any(f["severity"] == "warning" and "resolved" in f["msg"] for f in d["findings"]))
    check("lint flags verified without Verified-by", "without Verified-by" in msgs)
    check("lint does not require history.md for size M (default large)", "history.md missing" not in msgs)
    write(root, "f5", "spec.md", "# Spec\n\n**Size**: L — big\n")
    d = await call(s, "lint_artifacts", {"feature": "f5"}); msgs = " | ".join(f["msg"] for f in d["findings"])
    check("lint requires history.md for size L", "history.md missing" in msgs)
    write(root, "f5", "spec.md", "# Spec\n\n**Size**: L — big\n**History**: off\n")
    d = await call(s, "lint_artifacts", {"feature": "f5"}); msgs = " | ".join(f["msg"] for f in d["findings"])
    check("  spec override History: off → not required", "history.md missing" not in msgs)
    (Path(root) / "specs/git-conventions.md").write_text("history: always\n")
    write(root, "f5", "spec.md")
    d = await call(s, "lint_artifacts", {"feature": "f5"}); msgs = " | ".join(f["msg"] for f in d["findings"])
    check("  project history: always → required", "history.md missing" in msgs)
    check("lint result not success (errors present)", d["success"] is False and d["errors"] >= 2)
    write(root, "f5", "history.md", "# Process History: f5\n")
    write(root, "f5", "bugs.md", BUGS.format(s1="claimed", e1="output:evidence/BF-001-green.txt", v1="", s2="verified").replace(
        "- **Verified-by**: [user / ci:<run-id> / review:<other-agent>]", "- **Verified-by**: user"))
    d = await call(s, "lint_artifacts", {"feature": "f5"})
    check("clean artifacts lint ok", d["success"] is True, json.dumps(d["findings"]))
    write(root, "f5", "close.md")
    d = await call(s, "lint_artifacts", {"feature": "f5"})
    check("closed feature without Current Design → warning", any("Current Design" in f["msg"] for f in d["findings"]) and d["success"] is True)
    write(root, "f5", "plan.md", "# plan\n\n## Current Design\n\nbuilt\n")
    d = await call(s, "lint_artifacts", {"feature": "f5"})
    check("  with Current Design → no warning", not any("Current Design" in f["msg"] for f in d["findings"]))
    write(root, "f5", "plan.md", "# plan\n\n## Current Design\n\nThe cache is keyed by tenant (fixed in BUG-003, round 2).\n\n## Rounds (ADR log)\n\nround 2: BUG-003\n")
    d = await call(s, "lint_artifacts", {"feature": "f5"})
    check("  a Current Design that cites a bug or a round → warning; the rounds below may", any("cites BUG-003" in f["msg"] for f in d["findings"]) and d["success"] is True, json.dumps(d["findings"]))
    write(root, "f5", "plan.md", "# plan\n\n## Current Design\n\nbuilt\n")
    write(root, "f5", "tasks.md", "# Tasks\n- [x] T001 [TEST] [AC-001] tests — t.py\n- [x] T002 [SEAM] rates — src/r.py\n- [ ] T003 later — src/l.py\n")
    d = await call(s, "lint_artifacts", {"feature": "f5"})
    msgs = " | ".join(f["msg"] for f in d["findings"])
    check("[SEAM] done without probe → warning", "T002 [SEAM]" in msgs)
    check("[TEST] [AC-001] done without red file → warning (P2)", "T001 [TEST]" in msgs)
    write(root, "f5", "spec.md", "# Spec\n\n**Size**: S — tiny\n")
    d = await call(s, "lint_artifacts", {"feature": "f5"})
    check("  size S → P1: no RED file required", "T001 [TEST]" not in " | ".join(f["msg"] for f in d["findings"]))
    write(root, "f5", "spec.md")
    write(root, "f9", "spec.md"); write(root, "f9", "plan.md")
    write(root, "f9", "tasks.md", "# Tasks\n- T001 [X] [TEST] t — t.py\n- T002 [ ] code — c.py\n- BF-001 [X] fix — c.py\n")
    d = await call(s, "get_feature_state", {"feature": "f9"})
    check("id-first task lines ('- T001 [X] …') are parsed", d["state"]["tasks"] == {"total": 3, "done": 2, "bugfix": 1}, json.dumps(d["state"]["tasks"]))
    write(root, "f5", "evidence/T002-probe-rates.txt", "cmd\nresult\n")
    write(root, "f5", "evidence/core-red.txt", "cmd\nFAILED\n"); write(root, "f5", "evidence/core-green.txt", "cmd\n1 passed\n")
    d = await call(s, "lint_artifacts", {"feature": "f5"})
    msgs = " | ".join(f["msg"] for f in d["findings"])
    check("  with probe + red files → no warnings", "[SEAM]" not in msgs and "[TEST]" not in msgs, msgs)


async def test_timestamp_and_history_guard(s, root):
    print("\n═══ timestamp / history_guard ═══")
    d = await call(s, "timestamp")
    check("timestamp is UTC ISO", d["utc"].endswith("+00:00") and "T" in d["utc"])
    write(root, "f6", "spec.md")
    d = await call(s, "history_guard", {"feature": "f6", "phase": "Phase 1"})
    check("history off (size M, default large) → guard ok with note", d["ok"] is True and d.get("history") == "off")
    (Path(root) / "specs/git-conventions.md").write_text("history: always\n")
    d = await call(s, "history_guard", {"feature": "f6", "phase": "Phase 1"})
    check("history on, no history.md → not ok", d["ok"] is False)
    write(root, "f6", "history.md", "# Process History: f6\n\n## 2020-01-01T00:00:00+00:00 | Phase 1 | spec-kit-specify | claude\n- Artifacts: spec.md\n")
    d = await call(s, "history_guard", {"feature": "f6", "phase": "Phase 2"})
    check("entry for other phase → not ok", d["ok"] is False and "no history entry" in d["reason"])
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", "add", "-A"], cwd=root, check=True)
    subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "init"], cwd=root, check=True)
    d = await call(s, "history_guard", {"feature": "f6", "phase": "Phase 1"})
    check("entry older than last commit → not ok", d["ok"] is False and "predates" in d["reason"])
    with open(Path(root) / "specs/f6/history.md", "a") as fh:
        fh.write("\n## 2999-01-01T00:00:00+00:00 | Phase 1 | spec-kit-specify | claude\n- Artifacts: spec.md\n")
    d = await call(s, "history_guard", {"feature": "f6", "phase": "Phase 1"})
    check("fresh entry → ok", d["ok"] is True)

    print("\n═══ append_history ═══")
    d = await call(s, "append_history", {"feature": "f6", "phase": "Phase 2", "skill": "spec-kit-plan", "agent": "claude",
                                         "artifacts": "plan.md", "commit": "spec(phase-2): f6 plan", "note": "short note"})
    check("append_history writes a stamped entry", d.get("success") and d["timestamp"].endswith("+00:00"))
    text = (Path(root) / "specs/f6/history.md").read_text()
    check("  entry has the fixed fields", "| Phase 2 | spec-kit-plan | claude" in text and "- Evidence: none — unverified" in text)
    d = await call(s, "history_guard", {"feature": "f6", "phase": "Phase 2"})
    check("  guard sees the new entry", d["ok"] is True)
    d = await call(s, "append_history", {"feature": "f6", "phase": "Phase 3", "skill": "s", "agent": "a", "note": " ".join(["w"] * 26)})
    check("note over 25 words → error", "max 25" in d.get("error", ""))
    d = await call(s, "append_history", {"feature": "f6", "phase": "Phase 3", "skill": "s", "agent": "a", "artifacts": " ".join(["f"] * 70)})
    check("entry over 60 words → error", "max 60" in d.get("error", ""))


async def test_size_final_review_adr_and_diff_scan(s, root):
    print("\n═══ size tier / final review gate / next_id ADR / diff_scan ═══")
    write(root, "f7", "spec.md", "# Spec\n\n**Size**: S\n")
    d = await call(s, "get_feature_state", {"feature": "f7"})
    check("size read from spec.md header", d["state"]["size"] == "S" and d["state"]["size_declared"] is True)
    check("phase card shows the size", "size: S" in d["phase_card"])
    write(root, "f8", "spec.md")
    d = await call(s, "get_feature_state", {"feature": "f8"})
    check("undeclared size → M, flagged", d["state"]["size"] == "M" and "undeclared" in d["phase_card"])
    d = await call(s, "lint_artifacts", {"feature": "f8"})
    check("lint warns on missing Size line", any("Size" in f["msg"] for f in d["findings"]))

    # a git repo with a base branch and a feature branch
    git(root, "init", "-q", "-b", "main")
    (Path(root) / "src").mkdir()
    (Path(root) / "src/app.py").write_text("x = 1\n")
    git(root, "add", "-A"); git(root, "commit", "-q", "-m", "base")
    git(root, "checkout", "-q", "-b", "feat/007")
    write(root, "f7", "plan.md", "# plan\n- src/app.py\n")
    write(root, "f7", "tasks.md", "# Tasks\n- [x] T001 change — src/app.py\n")
    (Path(root) / "src/app.py").write_text("x = 2  # TODO tidy\npassword = 'hunter2hunter2'\n")
    (Path(root) / "src/extra.py").write_text("<<<<<<< HEAD\n")
    (Path(root) / "cert.pfx").write_text("binary")
    git(root, "add", "-A"); git(root, "commit", "-q", "-m", "feat")
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()

    d = await call(s, "diff_scan", {"feature": "f7"})
    checks = {f["check"] for f in d["findings"]}
    check("diff_scan finds conflict marker, secret, todo, forbidden file",
          {"conflict-marker", "secret-assignment", "todo", "forbidden-file"} <= checks, str(checks))
    unplanned = [f for f in d["findings"] if f["check"] == "unplanned-change"]
    check("diff_scan lists unplanned files, not planned ones",
          unplanned and "src/extra.py" in unplanned[0]["files"] and "src/app.py" not in unplanned[0]["files"])
    check("diff_scan not success with errors", d["success"] is False and d["base"] == "main")
    d = await call(s, "diff_scan", {"feature": "f7", "base": "nope"})
    check("diff_scan unknown base → error", "merge-base" in d.get("error", ""))

    d = await call(s, "advance_phase", {"feature": "f7", "from_phase": 5})
    check("5→6 blocked without a final review", "review-final.md" in d.get("error", ""))
    d = await call(s, "get_next_actions", {"feature": "f7"})
    check("next actions offer the final review", any(a["action"] == "final_review" for a in d["available_actions"]))
    write(root, "f7", "review-final.md", FINAL.format(n=1, v="READY", c=head))
    d = await call(s, "advance_phase", {"feature": "f7", "from_phase": 5})
    check("5→6 ok with a fresh READY review", d.get("success"), json.dumps(d))
    d = await call(s, "get_feature_state", {"feature": "f7"})
    check("phase card shows the verdict", f"final review: READY @ {head}" in d["phase_card"])
    git(root, "add", "-A"); git(root, "commit", "-q", "-m", "spec only")
    d = await call(s, "advance_phase", {"feature": "f7", "from_phase": 5})
    check("  a specs/-only commit keeps the review fresh", d.get("success"), json.dumps(d))
    (Path(root) / "src/app.py").write_text("x = 3\n")
    git(root, "add", "-A"); git(root, "commit", "-q", "-m", "code after review")
    d = await call(s, "advance_phase", {"feature": "f7", "from_phase": 5})
    check("  a code commit after the review → stale", "re-run the final review" in d.get("error", ""))
    write(root, "f7", "review-final.md", "# Final review\n\n## Round 1 — x\n\nno verdict\n")
    d = await call(s, "lint_artifacts", {"feature": "f7"})
    msgs = " | ".join(f["msg"] for f in d["findings"])
    check("lint: round without verdict / commit → errors", "Verdict" in msgs and "Reviewed-commit" in msgs and d["success"] is False)

    d = await call(s, "next_id", {"feature": "f7", "kind": "ADR"})
    check("next_id ADR without an ADR dir → error", "ADR directory" in d.get("error", ""))
    (Path(root) / "docs/adr").mkdir(parents=True)
    (Path(root) / "docs/adr/0001-first.md").write_text("# 0001")
    (Path(root) / "docs/adr/0014-later.md").write_text("# 0014")
    d = await call(s, "next_id", {"feature": "f7", "kind": "ADR"})
    check("next_id ADR → 0015 in docs/adr", d.get("next_id") == "0015" and d["adr_dir"] == "docs/adr")
    (Path(root) / "specs/git-conventions.md").write_text("adr_dir: records\nbranch_source: main\n\n## Examples\nbranch_source: develop\nadr_dir: elsewhere\n")
    (Path(root) / "records").mkdir()
    d = await call(s, "next_id", {"feature": "f7", "kind": "ADR"})
    check("adr_dir from git-conventions wins", d.get("next_id") == "0001" and d["adr_dir"] == "records")
    d = await call(s, "diff_scan", {"feature": "f7"})
    check("branch_source: first occurrence wins over the Examples block", d.get("base") == "main", json.dumps(d)[:200])
    d = await call(s, "project_status")
    check("project_status reports adr_dir and merge checklist", d["adr_dir"] == "records" and d["merge_checklist"] == "absent")


ACC_SPEC = """# Spec

**Size**: M

- **FR-001**: System MUST save rules
- **FR-002**: System MUST flag overdue tasks
- **FR-003**: System MUST export

### User Story 1
- **AC-001** (FR-001) Given rules, When saved, Then stored — Verify: integration
- **AC-002** (FR-002) Given a late task, When listed, Then flagged — Verify: unit
- **AC-003** (FR-001, FR-002) Given the settings page, When saved, Then the grid updates — Verify: e2e (spans SPA + BFF + auth)
- **AC-004** (FR-002) Given the migration, When applied to an empty DB, Then it succeeds — Verify: command
- **AC-005** (FR-001) Given the card, When viewed, Then it matches the design — Verify: manual (visual)
"""

ACC_TASKS = """# Tasks
- [x] T001 [TEST] [AC-001] rules integration test — tests/RulesTests.cs
- [x] T002 [TEST] [AC-002] overdue unit test — tests/OverdueTests.cs
- [x] T003 [TEST] [AC-003] e2e — cypress/e2e/overdue.cy.ts
- [x] T004 rules handler — src/Rules.cs
"""

JUNIT = """<?xml version="1.0"?>
<testsuites><testsuite name="s">
  <testcase classname="OverdueTests" name="AC002_late_task_is_flagged"/>
  <testcase classname="OverdueTests" name="other test"{reg}</testcase>
</testsuite></testsuites>
"""

TRX = """<?xml version="1.0"?>
<TestRun xmlns="http://microsoft.com/schemas/VisualStudio/TeamTest/2010"><Results>
  <UnitTestResult testName="RulesTests.AC001_rules_are_stored" outcome="{o}"/>
</Results></TestRun>
"""


async def test_epics_and_design(s, root):
    print("\n═══ epics / design docs (optional dirs) ═══")
    for f in ("e1", "e2", "e3"):
        write(root, f, "spec.md", "# Spec\n\n**Size**: S — x\n**Epic**: rs-m\n")
        write(root, f, "history.md", "# Process History\n")
    d = await call(s, "project_status")
    check("3 specs naming an epic without epics_dir → hint", any("epic 'rs-m'" in h for h in d["hints"]), json.dumps(d["hints"]))
    d = await call(s, "lint_artifacts", {"feature": "e1"})
    check("lint: Epic line without epics_dir → warning", any("no epics_dir" in f["msg"] for f in d["findings"]) and d["success"])
    (Path(root) / "specs/git-conventions.md").write_text("epics_dir: specs/epics\ndesign_dir: docs/design\n")
    d = await call(s, "lint_artifacts", {"feature": "e1"})
    check("lint: epic file missing → warning", any("does not exist" in f["msg"] for f in d["findings"]))
    (Path(root) / "specs/epics/rs-m").mkdir(parents=True); (Path(root) / "specs/epics/rs-m/features.md").write_text("# Features\n| 1 | e2 | S | closed |\n")
    d = await call(s, "lint_artifacts", {"feature": "e1"})
    check("lint: epic file without the feature's row → warning", any("no row for e1" in f["msg"] for f in d["findings"]))
    d = await call(s, "lint_artifacts", {"feature": "e2"})
    check("  feature with a row → no epic warning", not any("epic" in f["msg"].lower() for f in d["findings"]))
    write(root, "e2", "plan.md", "# Plan\n\n**Modules**: reader, bff\n")
    d = await call(s, "lint_artifacts", {"feature": "e2"})
    check("lint: module without design doc → warning", sum("no docs/design/" in f["msg"] for f in d["findings"]) == 2)
    write(root, "e2", "plan.md", "# Plan\n\n**Modules**: none — confined to one slice, no module doc covers it (system.md unchanged: no new container, endpoint or data flow)\n")
    d = await call(s, "lint_artifacts", {"feature": "e2"})
    check("  'none — why, with, commas' → no module warning", not any("no docs/design/" in f["msg"] for f in d["findings"]), json.dumps(d["findings"]))
    write(root, "e2", "plan.md", "# Plan\n\n**Modules**: reader, bff — the two docs this feature patches\n")
    d = await call(s, "lint_artifacts", {"feature": "e2"})
    check("  'a, b — why' → the two modules only", sum("no docs/design/" in f["msg"] for f in d["findings"]) == 2 and not any("patches" in f["msg"] for f in d["findings"]), json.dumps(d["findings"]))
    write(root, "e2", "plan.md", "# Plan\n\n**Modules**: reader, bff\n")
    d = await call(s, "project_status")
    check("design_dir without system.md / module map → 'design map' hint", any("spec-kit design map" in h for h in d["hints"]), json.dumps(d["hints"]))
    (Path(root) / "docs/design").mkdir(parents=True, exist_ok=True)
    (Path(root) / "docs/design/system.md").write_text("# System\n"); (Path(root) / "docs/design/README.md").write_text("# Map\n")
    d = await call(s, "project_status")
    check("project_status reports the dirs, no hints once set", d["epics_dir"] == "specs/epics" and d["hints"] == [])
    (Path(root) / "specs/epics/rs-m/epic.md").write_text("# Epic\n")
    d = await call(s, "project_status")
    check("epics_index on (default) + epic without README.md → hint", any("README.md is missing" in h for h in d["hints"]))
    (Path(root) / "specs/git-conventions.md").write_text("epics_dir: specs/epics\ndesign_dir: docs/design\nepics_index: off\n")
    d = await call(s, "project_status")
    check("  epics_index off → no hint", d["hints"] == [])
    (Path(root) / "specs/git-conventions.md").write_text("epics_dir: specs/epics\ndesign_dir: docs/design\n")
    (Path(root) / "specs/epics/297-security").mkdir()
    d = await call(s, "next_id", {"feature": "e1", "kind": "EPIC"})
    check("next EPIC id scans epics_dir (298 after 297-…)", d.get("next_id") == "298", json.dumps(d))


async def test_acceptance(s, root):
    print("\n═══ acceptance criteria: lint / next_id / freeze / status / gates ═══")
    git(root, "init", "-q", "-b", "main")
    write(root, "f10", "history.md", "# Process History: f10\n")
    write(root, "f10", "spec.md", ACC_SPEC.replace(" — Verify: e2e (spans SPA + BFF + auth)", " — Verify: e2e"))
    write(root, "f10", "plan.md")
    write(root, "f10", "tasks.md", ACC_TASKS.replace("- [x] T001 [TEST] [AC-001] rules integration test — tests/RulesTests.cs\n", "- [x] T001 [TEST] [AC-009] stray — tests/RulesTests.cs\n"))
    d = await call(s, "lint_artifacts", {"feature": "f10"})
    msgs = " | ".join(f["msg"] for f in d["findings"])
    check("lint: e2e without a reason → error", "AC-003: Verify: e2e needs a reason" in msgs, msgs)
    check("lint: automated AC without a [TEST] task → error", "AC-001 (Verify: integration) has no" in msgs)
    check("lint: task tagged with an unknown AC → error", "[AC-009] tagged on a task but not defined" in msgs)
    check("lint: FR without an AC → warning", "FR-003" in msgs)
    write(root, "f10", "spec.md", ACC_SPEC)
    write(root, "f10", "tasks.md", ACC_TASKS)
    d = await call(s, "next_id", {"feature": "f10", "kind": "AC"})
    check("next_id AC → AC-006", d.get("next_id") == "AC-006")

    d = await call(s, "acceptance_freeze", {"feature": "f10"})
    check("freeze before the tests exist → error", "write the tests" in d.get("error", ""))
    for f in ("tests/RulesTests.cs", "tests/OverdueTests.cs"):
        (Path(root) / f).parent.mkdir(parents=True, exist_ok=True)
        (Path(root) / f).write_text("// " + f + "\n")
    d = await call(s, "acceptance_freeze", {"feature": "f10"})
    check("freeze hashes the AC test files", d.get("success") and d["frozen"] == 2, json.dumps(d))
    (Path(root) / "cypress/e2e").mkdir(parents=True)
    (Path(root) / "cypress/e2e/overdue.cy.ts").write_text("it('AC-003')\n")
    d = await call(s, "acceptance_freeze", {"feature": "f10"})
    check("  later phase: freeze is additive", d.get("success") and d["added"] == ["cypress/e2e/overdue.cy.ts"] and d["frozen"] == 3)

    (Path(root) / "results").mkdir()
    (Path(root) / "results/unit.xml").write_text(JUNIT.format(reg=">"))
    (Path(root) / "results/int.trx").write_text(TRX.format(o="Failed"))
    d = await call(s, "acceptance_status", {"feature": "f10", "results": "results/*.xml,results/int.trx", "round": 1})
    m = {r["ac"]: r["outcome"] for r in d["matrix"]}
    check("status: TRX failure → fail, JUnit pass → pass", m["AC-001"] == "fail" and m["AC-002"] == "pass", json.dumps(m))
    check("status: e2e not run → deferred, manual → manual, command without evidence → missing",
          m["AC-003"] == "deferred" and m["AC-005"] == "manual" and m["AC-004"] == "missing")
    check("status: result FAIL", d["result"] == "FAIL")
    (Path(root) / "results/int.trx").write_text(TRX.format(o="Passed"))
    write(root, "f10", "evidence/acceptance-r1-AC-004.txt", "RESULT: PASS\ncmd: dotnet ef database update\n")
    d = await call(s, "acceptance_status", {"feature": "f10", "results": "results/*.xml,results/int.trx", "round": 1})
    check("status: all automated pass → PASS", d["result"] == "PASS" and d["counts"]["pass"] == 3, json.dumps(d["counts"]))
    (Path(root) / "results/unit.xml").write_text(JUNIT.format(reg="><failure/>"))
    d = await call(s, "acceptance_status", {"feature": "f10", "results": "results/*.xml,results/int.trx", "round": 1})
    check("status: an untagged failing test is a regression → FAIL", d["result"] == "FAIL" and d["regression_count"] == 1)
    d = await call(s, "acceptance_status", {"feature": "f10", "results": "results/*.xml,results/int.trx", "round": 1, "flaky": "other test"})
    check("status: a regression named in flaky → reported, not blocking → PASS",
          d["result"] == "PASS" and d["regression_count"] == 0 and d["flaky"] == ["OverdueTests other test"], json.dumps(d.get("flaky")))
    d = await call(s, "acceptance_status", {"feature": "f10", "results": "results/*.xml,results/int.trx", "round": 1, "flaky": "nomatch"})
    check("  flaky that names nothing → still FAIL", d["result"] == "FAIL")
    (Path(root) / "results/unit.xml").write_text(JUNIT.format(reg=">"))
    (Path(root) / "results/other.xml").write_text("""<?xml version="1.0"?>
<testsuites><testsuite name="other-feature.spec.ts">
  <testcase classname="projects/app/other-feature.spec.ts" name="AC-002 another feature's criterion"/>
  <testcase classname="projects/app/other-feature.spec.ts" name="AC-001 another feature fails"><failure/></testcase>
</testsuite></testsuites>
""")
    d = await call(s, "acceptance_status", {"feature": "f10", "results": "results/*.xml,results/int.trx", "round": 1})
    m = {r["ac"]: r for r in d["matrix"]}
    check("status: another feature's AC-tagged tests never count for this one (scoped to the task files)",
          d["foreign_ac_matches"] == 2 and all("other-feature" not in t["name"] for r in d["matrix"] for t in r["tests"])
          and m["AC-001"]["outcome"] == "pass", json.dumps(d["scoped_to"]))
    check("  …but a foreign failing test is still a regression → FAIL", d["result"] == "FAIL" and d["regression_count"] == 1)
    (Path(root) / "results/other.xml").unlink()

    (Path(root) / "tests/OverdueTests.cs").write_text("// weakened\n")
    d = await call(s, "acceptance_status", {"feature": "f10", "results": "results/*.xml,results/int.trx", "round": 1})
    check("status: a frozen test changed → STOPPED", d["result"] == "STOPPED" and d["frozen_changed"] == ["tests/OverdueTests.cs"])
    d = await call(s, "lint_artifacts", {"feature": "f10"})
    check("lint: frozen test changed → error", any("frozen acceptance tests changed" in f["msg"] for f in d["findings"]))
    d = await call(s, "acceptance_freeze", {"feature": "f10"})
    check("freeze refuses a changed file without refreeze", "changed" in d.get("error", ""))
    d = await call(s, "acceptance_freeze", {"feature": "f10", "refreeze": True})
    check("  refreeze without a reason → error", "reason" in d.get("error", ""))
    d = await call(s, "acceptance_freeze", {"feature": "f10", "refreeze": True, "reason": "user: rename of the API, ruling 4"})
    check("  refreeze with the user's reason → ok", d.get("success") and d["refrozen"] == ["tests/OverdueTests.cs"])

    git(root, "add", "-A"); git(root, "commit", "-q", "-m", "impl")
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
    write(root, "f10", "review-final.md", FINAL.format(n=1, v="READY", c=head))
    d = await call(s, "advance_phase", {"feature": "f10", "from_phase": 5})
    check("5→6 blocked without an acceptance round", "acceptance.md" in d.get("error", ""), json.dumps(d))
    d = await call(s, "get_next_actions", {"feature": "f10"})
    check("next actions offer 'accept'", any(a["action"] == "accept" for a in d["available_actions"]))
    check("phase card shows the AC count", "acceptance: 5 ACs · not run" in d["phase_card"])
    write(root, "f10", "acceptance.md", f"# Acceptance\n\n## Round 1 — x\n\n**Result**: FAIL\n**Commit**: {head}\n")
    d = await call(s, "advance_phase", {"feature": "f10", "from_phase": 5})
    check("5→6 blocked by a FAIL round", "every automated AC must pass" in d.get("error", ""))
    with open(Path(root) / "specs/f10/acceptance.md", "a") as fh:
        fh.write(f"\n## Round 2 — y\n\n**Result**: PASS\n**Commit**: {head}\n")
    d = await call(s, "advance_phase", {"feature": "f10", "from_phase": 5})
    check("5→6 ok with a fresh PASS round + READY review", d.get("success"), json.dumps(d))
    (Path(root) / "src").mkdir(); (Path(root) / "src/Rules.cs").write_text("// change\n")
    git(root, "add", "-A"); git(root, "commit", "-q", "-m", "code after acceptance")
    write(root, "f10", "close.md", "# Close\n\n## Architecture Decisions\n\nnone\n")
    d = await call(s, "close_feature", {"feature": "f10"})
    check("close refuses a stale acceptance round", "re-run 'accept" in d.get("error", ""), json.dumps(d))
    write(root, "f10", "acceptance.md", "# Acceptance\n\n## Round 1 — x\n\nnothing\n")
    d = await call(s, "lint_artifacts", {"feature": "f10"})
    msgs = " | ".join(f["msg"] for f in d["findings"])
    check("lint: acceptance round without Result / Commit → errors", "**Result**" in msgs and "**Commit**" in msgs)


# ── Runner ─────────────────────────────────────────────────────────────────


async def test_rigor(s, root):
    print("\n═══ rigor: lean / standard / strict (old names still read) ═══")
    write(root, "r1", "spec.md", "# Spec\n\n**Size**: L — x\n\n- **AC-001** (FR-001) Given a, When b, Then c — Verify: unit\n")
    d = await call(s, "get_feature_state", {"feature": "r1"})
    check("no rigor key → standard (default), L = P3 → history on",
          d["state"]["rigor"] == {"level": "standard", "source": "default"} and d["state"]["history"]["on"], json.dumps(d["state"]["rigor"]))
    check("phase card shows the rigor", "rigor: standard (default)" in d["phase_card"])
    conv = Path(root) / "specs/git-conventions.md"
    conv.write_text("rigor: lean\nblocked_branches: none\n")
    d = await call(s, "get_feature_state", {"feature": "r1"})
    check("rigor lean + L = P2 → history off", d["state"]["rigor"]["level"] == "mvp" and not d["state"]["history"]["on"] and d["state"]["process"] == "P2")
    write(root, "r1", "spec.md", "# Spec\n\n**Size**: M — x\n\n- **AC-001** (FR-001) Given a, When b, Then c — Verify: unit\n")
    write(root, "r1", "plan.md", "# Plan\n")
    write(root, "r1", "tasks.md", "# Tasks\n> **TDD**: test-after (Principle 1 C)\n- [x] T001 [TEST] [AC-001] check — tests/a.py\n- [x] T002 [SEAM] call api — src/a.py\n")
    d = await call(s, "lint_artifacts", {"feature": "r1"}); msgs = " | ".join(f["msg"] for f in d["findings"])
    check("lean + test-after → no RED-file or probe warning", "-red" not in msgs and "probe" not in msgs, msgs)
    check("lean + trunk → no blocked_branches warning", "trunk" not in msgs)
    git(root, "init", "-q", "-b", "main"); git(root, "add", "-A"); git(root, "commit", "-q", "-m", "base")
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
    write(root, "r1", "review-final.md", FINAL.format(n=1, v="READY", c=head))
    d = await call(s, "advance_phase", {"feature": "r1", "from_phase": 5})
    check("lean: ACs without acceptance.md → blocked: every level records one acceptance round", "acceptance.md" in d.get("error", ""), json.dumps(d))
    write(root, "r1", "acceptance.md", f"# Acceptance\n\n## Round 1 — x\n\n**Result**: PASS\n**Commit**: {head}\n")
    d = await call(s, "advance_phase", {"feature": "r1", "from_phase": 5})
    check("  with the one recorded round → the gate opens", d.get("success"), json.dumps(d))
    write(root, "r1", "close.md", "# Close\n\n## Architecture Decisions\n\nnone\n")
    d = await call(s, "lint_artifacts", {"feature": "r1"})
    check("lean close without change-record.md → no warning", not any("change-record" in f["msg"] for f in d["findings"]))

    conv.write_text("rigor: strict\nblocked_branches: none\n")
    write(root, "r2", "spec.md", "# Spec\n\n**Size**: S — x\n- **AC-001** (FR-001) Given a, When b, Then c — Verify: unit\n")
    d = await call(s, "get_feature_state", {"feature": "r2"})
    check("rigor strict + size S = P2 → history off", not d["state"]["history"]["on"] and d["state"]["process"] == "P2", json.dumps(d["state"]["history"]))
    write(root, "r2", "spec.md", "# Spec\n\n**Size**: M — x\n- **AC-001** (FR-001) Given a, When b, Then c — Verify: unit\n")
    d = await call(s, "get_feature_state", {"feature": "r2"})
    check("rigor strict + size M = P2 → history off (P3 is for size L; the security level brings its own gates)", not d["state"]["history"]["on"] and d["state"]["process"] == "P2" and "process: P2" in d["phase_card"], d["phase_card"][:200])
    d = await call(s, "lint_artifacts", {"feature": "r2"}); msgs = " | ".join(f["msg"] for f in d["findings"])
    check("trunk on a strict project → warning", "trunk" in msgs, msgs)
    write(root, "r2", "plan.md", "# Plan\n"); write(root, "r2", "tasks.md", "# Tasks\n- [x] T001 [TEST] [AC-001] t — tests/b.py\n")
    d = await call(s, "advance_phase", {"feature": "r2", "from_phase": 5})
    check("strict: ACs without acceptance.md → gate stays closed", "acceptance" in d.get("error", "").lower(), json.dumps(d))
    write(root, "r2", "spec.md", "# Spec\n\n**Size**: S — x\n**Rigor**: lean\n")
    d = await call(s, "lint_artifacts", {"feature": "r2"})
    check("spec lowers the rigor without a ruling → error, and the feature stays regulated",
          any(f["severity"] == "error" and "lower the project's regulated" in f["msg"] for f in d["findings"]) and d["state"]["rigor"]["level"] == "regulated" if "state" in d
          else any(f["severity"] == "error" and "lower the project's regulated" in f["msg"] for f in d["findings"]))
    write(root, "r2", "decisions.md", "# Decisions\n| D-001 | d | assumption | P1 | a rigorous approach | x | y | agent | |\n")
    d = await call(s, "lint_artifacts", {"feature": "r2"})
    check("  a row that merely mentions the word is not a ruling", any("lower the project's regulated" in f["msg"] for f in d["findings"]))
    write(root, "r2", "decisions.md", "# Decisions\n| D-001 | d | ruling | P1 | Rigor for this spike | lean | regulated | user: \"fine\" | — |\n")
    d = await call(s, "lint_artifacts", {"feature": "r2"})
    check("  with a ruling row naming Rigor → quiet", not any("lower the project" in f["msg"] for f in d["findings"]))


async def test_rigor_gates(s, root):
    print("\n═══ rigor: trunk diff_scan, test-after regex, strict approver, lean oracle ═══")
    conv = Path(root) / "specs/git-conventions.md"
    conv.write_text("rigor: lean\nblocked_branches: none\nbranch_source: main\n")
    git(root, "init", "-q", "-b", "main")
    (Path(root) / "src").mkdir(); (Path(root) / "src/app.py").write_text("x = 1\n")
    write(root, "t1", "spec.md", "# Spec\n\n**Size**: S — x\n- **AC-001** (FR-001) Given a, When b, Then c — Verify: unit\n")
    write(root, "t1", "plan.md", "# plan\n- src/app.py\n")
    write(root, "t1", "tasks.md", "# Tasks\n\n**Input**: x · **TDD**: active\n*(or `> **TDD**: test-after (Principle 1 C)` …)*\n- [x] T001 [TEST] [AC-001] change — src/app.py\n")
    git(root, "add", "-A"); git(root, "commit", "-q", "-m", "spec(phase-1-3): t1 spec, plan, tasks")
    (Path(root) / "src/app.py").write_text("x = 2\npassword = 'hunter2hunter2'\n")
    git(root, "add", "-A"); git(root, "commit", "-q", "-m", "feat: t1 - on trunk")
    d = await call(s, "diff_scan", {"feature": "t1"})
    checks = {f["check"] for f in d.get("findings", [])}
    check("trunk: diff_scan scans from the spec commit and finds the secret", "secret-assignment" in checks and d["files_changed"] == 1 and d["base"].startswith("trunk since"), json.dumps(d)[:300])
    write(root, "t1", "spec.md", "# Spec\n\n**Size**: S — x\n**Rigor**: strict\n- **AC-001** (FR-001) Given a, When b, Then c — Verify: unit\n")
    d = await call(s, "lint_artifacts", {"feature": "t1"}); msgs = " | ".join(f["msg"] for f in d["findings"])
    check("template example text does not count as test-after → RED warning stays (P2, [AC-] test)", "-red" in msgs, msgs)
    write(root, "t1", "spec.md", "# Spec\n\n**Size**: S — x\n- **AC-001** (FR-001) Given a, When b, Then c — Verify: unit\n")
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
    write(root, "t1", "review-final.md", FINAL.format(n=1, v="READY", c=head))
    d = await call(s, "lint_artifacts", {"feature": "t1"}); msgs = " | ".join(f["msg"] for f in d["findings"])
    check("lean, no acceptance.md, round without an oracle → warning", "name the oracle" in msgs, msgs)
    write(root, "t1", "review-final.md", FINAL.format(n=1, v="READY", c=head) + "Oracle: output:evidence/p1-green.txt\n")
    d = await call(s, "lint_artifacts", {"feature": "t1"})
    check("  round naming output: → quiet", not any("oracle" in f["msg"] for f in d["findings"]))

    conv.write_text("rigor: strict\n")
    write(root, "t2", "spec.md", "# Spec\n\n**Size**: L — x\n**Security**: none — x\n")
    write(root, "t2", "plan.md", "# Plan\n"); write(root, "t2", "tasks.md", "# Tasks\n- [x] T001 t — src/b.py\n")
    write(root, "t2", "history.md", "# Process History\n")
    write(root, "t2", "review-final.md", FINAL.format(n=1, v="READY", c=head) + "**Approved-by**: [<human> — quoted]\n")
    d = await call(s, "advance_phase", {"feature": "t2", "from_phase": 5})
    check("strict + L, placeholder approver → close blocked", "Approved-by" in d.get("error", "") and "regulated + size L" in d.get("error", ""), json.dumps(d))
    write(root, "t2", "review-final.md", FINAL.format(n=1, v="READY", c=head) + '**Approved-by**: K. Owner — "approved"\n')
    d = await call(s, "advance_phase", {"feature": "t2", "from_phase": 5})
    check("  named human → gate opens", d.get("success"), json.dumps(d))
    write(root, "t3", "spec.md", "# Spec\n\n**Size**: M — x\n**Security**: none — x\n"); write(root, "t3", "plan.md", "# Plan\n")
    write(root, "t3", "tasks.md", "# Tasks\n- [x] T001 t — src/c.py\n"); write(root, "t3", "history.md", "# Process History\n")
    write(root, "t3", "review-final.md", FINAL.format(n=1, v="READY", c=head))
    d = await call(s, "advance_phase", {"feature": "t3", "from_phase": 5})
    check("strict + M → no approver needed", d.get("success"), json.dumps(d))


async def test_cross_agent(s, root):
    print("\n═══ cross-agent handoff: Implemented-by lists every agent ═══")
    write(root, "x1", "spec.md", "# Spec\n\n**Size**: S — x\n")
    write(root, "x1", "plan.md", "# Plan\n")
    write(root, "x1", "tasks.md", "# Tasks\n**Implemented-by**: claude, hermes\n- [x] T001 a — src/a.py\n- [x] T002 b — src/b.py\n")
    d = await call(s, "get_feature_state", {"feature": "x1"})
    check("state lists both implementing agents", d["state"]["implemented_by"] == ["claude", "hermes"], json.dumps(d["state"]["implemented_by"]))
    check("phase card shows them", "implemented by: claude, hermes" in d["phase_card"])
    write(root, "x1", "review-final.md", "# Final review\n\n## Round 1 — 2026-11-02 — review:hermes\n\n**Verdict**: READY\n**Reviewed-commit**: abcdef1\n")
    d = await call(s, "lint_artifacts", {"feature": "x1"})
    check("review:hermes on a feature hermes helped implement → warning", any("label it self-review" in f["msg"] for f in d["findings"]))
    write(root, "x1", "review-final.md", "# Final review\n\n## Round 1 — 2026-11-02 — review:codex\n\n**Verdict**: READY\n**Reviewed-commit**: abcdef1\n")
    d = await call(s, "lint_artifacts", {"feature": "x1"})
    check("  a third agent's review → quiet", not any("self-review" in f["msg"] for f in d["findings"]))
    write(root, "x2", "spec.md", "# Spec\n\n**Size**: L — x\n")
    write(root, "x2", "history.md", "# Process History\n\n## 2026-11-02T10:00:00+00:00 | Phase 4 — implement | spec-kit-implement | claude\n- Note: p1\n\n## 2026-11-02T11:00:00+00:00 | Phase 4 — implement | spec-kit-implement | hermes\n- Note: p2\n")
    d = await call(s, "get_feature_state", {"feature": "x2"})
    write(root, "x3", "spec.md", "# Spec\n\n**Size**: S — x\n")
    write(root, "x3", "tasks.md", "# Tasks\n**Implemented-by**: claude (Phase 1); hermes (Phase 2)\n- [x] T001 a — src/a.py\n")
    d3 = await call(s, "get_feature_state", {"feature": "x3"})
    check("per-phase form 'claude (Phase 1); hermes (Phase 2)' → both listed", d3["state"]["implemented_by"] == ["claude", "hermes"], json.dumps(d3["state"]["implemented_by"]))
    check("history entries of both agents → both listed", d["state"]["implemented_by"] == ["claude", "hermes"], json.dumps(d["state"]["implemented_by"]))
    write(root, "x4", "spec.md", "# Spec\n\n**Size**: S — x\n")
    write(root, "x4", "tasks.md", "# Tasks\n- [x] T001 a — src/a.py\n")
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "spec(phase-1-3): x4 spec, plan, tasks", "--trailer", "Spec-Kit-Agent: codex")
    write(root, "x4", "tasks.md", "# Tasks\n- [x] T001 a — src/a.py\n- [x] T002 b\n")
    git(root, "commit", "-qam", "feat: x4 Phase 1 - a", "--trailer", "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>")
    write(root, "x4", "tasks.md", "# Tasks\n- [x] T001 a — src/a.py\n- [x] T002 b\n- [x] T003 c\n")
    git(root, "commit", "-qam", "feat: x4 Phase 2 - b", "--trailer", "Spec-Kit-Agent: hermes", "--trailer", "Co-Authored-By: Hermes Agent <noreply@nousresearch.com>")
    d4 = await call(s, "get_feature_state", {"feature": "x4"})
    (Path(root) / "specs" / "merge-checklist.md").write_text("# Merge Checklist\n```\nreview_run:    pr\n```\n")
    write(root, "x1", "review-final.md", "# Final review\n\n## Round 2 — 2026-11-03 — review:codex\n\n**Verdict**: READY\n**Reviewed-commit**: abcdef1\n")
    d = await call(s, "get_feature_state", {"feature": "x1"})
    check("review_run: pr → state + phase card", d["state"]["review_run"] == "pr" and "review_run: pr" in d["phase_card"], d["phase_card"][-300:])
    d = await call(s, "lint_artifacts", {"feature": "x1"})
    check("  a round without ci:<run> → warning", any("cites no ci:" in f["msg"] for f in d["findings"]))
    write(root, "x1", "review-final.md", "# Final review\n\n## Round 2 — 2026-11-03 — review:codex\n\n§5 test: ci:4711/BffUnitTests\n**Verdict**: READY\n**Reviewed-commit**: abcdef1\n")
    d = await call(s, "lint_artifacts", {"feature": "x1"})
    check("  a round citing ci:<run>/<job> → quiet", not any("cites no ci:" in f["msg"] for f in d["findings"]))
    (Path(root) / "specs" / "merge-checklist.md").unlink()
    check("commit trailers on feat commits → claude + hermes; spec commit's agent ignored", d4["state"]["implemented_by"] == ["claude", "hermes"], json.dumps(d4["state"]["implemented_by"]))


async def test_process_levels(s, root):
    print("\n═══ process levels: line caps, archive warning, next_id over archives, health ═══")
    write(root, "p1", "spec.md", "# Spec\n\n**Size**: S — x\n")
    write(root, "p1", "plan.md", "# Plan\n")
    write(root, "p1", "tasks.md", "# Tasks\n- [x] T001 a — src/a.py\n- [ ] T002 b — src/b.py\n")
    write(root, "p1", "bugs.md", "# Bugs\n\n### BUG-001: x\n**Status**: verified\n**Verified-by**: user\n\n### BUG-002: y\n**Status**: open\n")
    d = await call(s, "get_feature_state", {"feature": "p1"})
    check("health from files: 2 of 4 → 50 %, on the phase card", d["state"]["health"] == 50 and "health: 50%" in d["phase_card"], json.dumps(d["state"].get("health")) + d["phase_card"][:160])
    check("standard + S = P1 on the card", d["state"]["process"] == "P1" and "process: P1" in d["phase_card"])
    write(root, "p1", "review-final.md", "# Final review\n\n## Round 1 — 2026-11-03 — self-review by claude\n\n" + "\n".join(f"line {i}" for i in range(40)) + "\n**Verdict**: READY\n**Reviewed-commit**: abcdef1\n")
    d = await call(s, "lint_artifacts", {"feature": "p1"}); msgs = " | ".join(f["msg"] for f in d["findings"])
    check("P1 round of 43 lines → cap warning (30)", "cap 30 at P1" in msgs, msgs)
    write(root, "p1", "history.md", "# Process History\n" + ("## 2026-11-03T10:00:00+00:00 | Phase 4 — implement | spec-kit-implement | claude\n- Note: " + "x" * 200 + "\n") * 220)
    d = await call(s, "lint_artifacts", {"feature": "p1"}); msgs = " | ".join(f["msg"] for f in d["findings"])
    check("history.md over 40 KB → archive warning", any("archive earlier rounds" in f["msg"] and f["file"] == "history.md" for f in d["findings"]), msgs[-200:])
    write(root, "p1", "bugs-archive.md", "# Bugs archive\n\n### BUG-007: old\n**Status**: verified\n**Verified-by**: user\n")
    d = await call(s, "next_id", {"feature": "p1", "kind": "BUG"})
    check("next_id reads bugs-archive.md → BUG-008", d.get("next_id") == "BUG-008", json.dumps(d))


async def test_context_and_archive(s, root):
    print("\n═══ context.md + archive_feature ═══")
    write(root, "k1", "spec.md", "# Spec\n\n**Size**: M — x\n\n- **FR-001**: System MUST greet\n- **FR-002**: System MUST log\n- **AC-001** (FR-001) Given a, When b, Then c — Verify: unit\n- **AC-002** (FR-002) Given a, When b, Then c — Verify: manual\n")
    write(root, "k1", "plan.md", "# Plan\n\n## Current Design\n")
    write(root, "k1", "tasks.md", "# Tasks\n- [x] T001 a — src/a.py\n- [ ] T002 b — src/b.py\n")
    write(root, "k1", "decisions.md", "# Decisions\n\n| ID | Date (UTC) | Kind | Phase | Question | Taken | Alternative not taken | Source |\n|---|---|---|---|---|---|---|---|\n| D-001 | 2026-11-03 | assumption | Phase 2 | which store? | sqlite | postgres | agent:claude |\n| D-002 | 2026-11-03 | ruling | Phase 1 | size? | M | — | user: \"M\" |\n")
    write(root, "k1", "bugs.md", "# Bugs\n\n### BUG-001: old\n**Status**: verified\n**Verified-by**: user\n\n### BUG-002: live\n**Status**: open\n")
    write(root, "k1", "history.md", "# Process History\n\n## 2026-11-03T10:00:00+00:00 | Phase 4 — implement | spec-kit-implement | hermes\n- Note: p1\n")
    write(root, "k1", "acceptance.md", "# Acceptance\n\n## Round 1 — 2026-11-03 — claude\n\n**Result**: FAIL\n**Commit**: abc1234\n\n| AC | FRs | Level | Outcome | Tests | Bug |\n|---|---|---|---|---|---|\n| AC-001 | FR-001 | unit | ✅ pass | t | — |\n| AC-002 | FR-002 | manual | 👤 manual | — | — |\n")
    d = await call(s, "get_next_actions", {"feature": "k1"})
    ctx = Path(root, "specs/k1/context.md")
    check("get_next_actions writes context.md", ctx.exists())
    text = ctx.read_text() if ctx.exists() else ""
    check("  ≤ 2 KB", len(text.encode()) <= 2048, str(len(text.encode())))
    check("  FR list + AC outcomes from the latest round", "FR-001 System MUST greet" in text and "AC-001 ✅" in text and "AC-002 👤" in text, text)
    check("  open ruling = the assumption only", "D-001 (Phase 2): which store?" in text and "D-002" not in text, text)
    check("  Read next names open task / bug; cold names history.md", "open: T002" in text and "open: BUG-002" in text and "history.md" in text.split("Cold")[1], text)
    mtime = ctx.stat().st_mtime
    await call(s, "get_next_actions", {"feature": "k1"})
    check("  unchanged state → file not rewritten", ctx.stat().st_mtime == mtime)
    write(root, "k1", "review-final.md", "# Final review\n\n## Round 1 — 2026-11-02 — review:codex\n\n**Verdict**: NOT READY\n**Reviewed-commit**: abc1234\n\n## Round 2 — 2026-11-03 — review:codex\n\n**Verdict**: READY\n**Reviewed-commit**: abc1234\n")
    d = await call(s, "archive_feature", {"feature": "k1"})
    check("archive_feature moves history, verified bug, round 1", d.get("moved") == {"history": 1, "bugs": 1, "review_rounds": 1}, json.dumps(d))
    check("  live files keep only the open bug and the latest round", "BUG-002" in Path(root, "specs/k1/bugs.md").read_text() and "BUG-001" not in Path(root, "specs/k1/bugs.md").read_text() and "Round 1" not in Path(root, "specs/k1/review-final.md").read_text() and "## 2026" not in Path(root, "specs/k1/history.md").read_text())
    check("  an open feature: nothing is listed for removal", d.get("evidence_remove") == [], json.dumps(d))
    big = "dotnet test\n2026-11-03T10:00:00+00:00\n" + "".join(f"  passed Test{i} [12 ms] with a fairly long line of runner output\n" for i in range(900)) + "Failed: 0, Passed: 900, Total: 900\n"
    write(root, "k1", "evidence/phase-1-green.txt", big)
    Path(root, "specs/k1/evidence/shot.png").write_bytes(b"\x89PNG" + b"0" * 2000)
    Path(root, "specs/k1/evidence/suite.trx").write_text("<TestRun>" + "x" * 120_000 + "</TestRun>")
    write(root, "k1", "close.md", "# Close\n\n## Architecture Decisions\nnone\n")
    d = await call(s, "archive_feature", {"feature": "k1"})
    check("closed: a text log is never changed, whatever its size", Path(root, "specs/k1/evidence/phase-1-green.txt").read_text() == big and "evidence_trimmed" not in d, json.dumps(d))
    check("  an oversized result file is listed for removal, never deleted", any(r["file"] == "evidence/suite.trx" for r in d.get("evidence_remove", [])) and Path(root, "specs/k1/evidence/suite.trx").exists(), json.dumps(d))
    check("  no evidence_images key, rigor not regulated: the image is not listed", not any("shot.png" in r["file"] for r in d.get("evidence_remove", [])), json.dumps(d))
    for n in ("close.md", "evidence/phase-1-green.txt", "evidence/shot.png", "evidence/suite.trx"):
        Path(root, "specs/k1", n).unlink()
    d = await call(s, "lint_artifacts", {"feature": "k1"})
    check("  lint after archive: round numbering spans review-archive.md", not any("rounds not numbered" in f["msg"] for f in d["findings"]), json.dumps(d["findings"]))
    rf = Path(root, "specs/k1/review-final.md"); live = rf.read_text()
    rf.write_text(live.replace("## Round 2", "## Round 4"))
    d = await call(s, "lint_artifacts", {"feature": "k1"})
    check("  a real gap across the archive still errors ([1, 4])", any("rounds not numbered" in f["msg"] and "[1, 4]" in f["msg"] for f in d["findings"]), json.dumps(d["findings"]))
    rf.write_text(live)
    check("  archives hold them", "BUG-001" in Path(root, "specs/k1/bugs-archive.md").read_text() and "Round 1" in Path(root, "specs/k1/review-archive.md").read_text() and "hermes" in Path(root, "specs/k1/history-archive.md").read_text())
    st = await call(s, "get_feature_state", {"feature": "k1"})
    check("  Implemented-by still reads the history archive", st["state"]["implemented_by"] == ["hermes"], json.dumps(st["state"]["implemented_by"]))
    d = await call(s, "next_id", {"feature": "k1", "kind": "BUG"})
    check("  next_id stays unique → BUG-003", d.get("next_id") == "BUG-003", json.dumps(d))
    write(root, "k1", "close.md", "# Close\n\n## Architecture Decisions\nnone\n")
    write(root, "k1", "bugs.md", "# Bugs\n")
    await call(s, "get_next_actions", {"feature": "k1"})
    check("closed → context.md says COLD", "**COLD**" in ctx.read_text(), ctx.read_text()[:200])


async def test_compliance(s, root):
    print("\n═══ compliance: baseline (security level, [SEC], threat model, approver) ═══")
    write(root, "c1", "spec.md", "# Spec\n\n**Size**: S — x\n")
    write(root, "c1", "history.md", "# Process History\n")
    d = await call(s, "lint_artifacts", {"feature": "c1"})
    check("compliance absent → no security warning", not any("Security" in f["msg"] for f in d["findings"]))
    (Path(root) / "specs/git-conventions.md").write_text("compliance: baseline\n")
    d = await call(s, "lint_artifacts", {"feature": "c1"})
    check("baseline + no **Security** line → warning", any("'**Security**:" in f["msg"] for f in d["findings"]) and d["success"])
    write(root, "c1", "spec.md", "# Spec\n\n**Size**: S — x\n**Security**: none — docs only\n")
    write(root, "c1", "tasks.md", "# Tasks\n- [ ] T001 docs — README.md\n")
    d = await call(s, "lint_artifacts", {"feature": "c1"})
    check("  Security none → no [SEC] expected", not any("Security" in f["msg"] or "[SEC]" in f["msg"] for f in d["findings"]))
    write(root, "c1", "spec.md", "# Spec\n\n**Size**: S — x\n**Security**: high — tenant boundary\n")
    write(root, "c1", "plan.md", "# Plan\n")
    d = await call(s, "lint_artifacts", {"feature": "c1"}); msgs = " | ".join(f["msg"] for f in d["findings"])
    check("Security high → threat model + [SEC] warnings", "Threat Model" in msgs and "[SEC]" in msgs)
    write(root, "c1", "plan.md", "# Plan\n\n## Threat Model\n")
    write(root, "c1", "tasks.md", "# Tasks\n- [x] T001 [SEC] negative test — src/a.py\n")
    d = await call(s, "lint_artifacts", {"feature": "c1"}); msgs = " | ".join(f["msg"] for f in d["findings"])
    check("  threat model + [SEC] present → quiet", "Threat Model" not in msgs and "[SEC]" not in msgs, msgs)
    write(root, "c1", "tasks.md", "# Tasks\n- [x] T001 [TEST] [SEC] negative test — tests/a.py\n")
    d = await call(s, "lint_artifacts", {"feature": "c1"}); msgs = " | ".join(f["msg"] for f in d["findings"])
    check("  [TEST] [SEC] done without RED file → warning even at P1 (compliance.md §6)", "T001 [TEST]" in msgs and "[SEC] at every level" in msgs, msgs)
    write(root, "c1", "tasks.md", "# Tasks\n- [x] T001 [SEC] negative test — src/a.py\n")

    git(root, "init", "-q", "-b", "main"); git(root, "add", "-A"); git(root, "commit", "-q", "-m", "base")
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
    write(root, "c1", "review-final.md", FINAL.format(n=1, v="READY", c=head) + "**Approved-by**: [<human> — quoted]\n")
    d = await call(s, "advance_phase", {"feature": "c1", "from_phase": 5})
    check("Security high, READY, placeholder approver → close blocked", "Approved-by" in d.get("error", ""), json.dumps(d))
    write(root, "c1", "review-final.md", FINAL.format(n=1, v="READY", c=head) + '**Approved-by**: K. Owner — "approved"\n')
    d = await call(s, "advance_phase", {"feature": "c1", "from_phase": 5})
    check("  named human approver → gate opens", d.get("success"), json.dumps(d))


async def test_profile_names(s, root):
    print("\n═══ profiles: mvp / standard / regulated (lean, strict = aliases) ═══")
    conv = Path(root) / "specs/git-conventions.md"
    write(root, "n1", "spec.md", "# Spec\n\n**Size**: M — x\n")
    for key, want, proc in (("mvp", "mvp", "P1"), ("lean", "mvp", "P1"), ("standard", "standard", "P2"), ("regulated", "regulated", "P2"), ("strict", "regulated", "P2")):
        conv.write_text(f"rigor: {key}\n")
        d = await call(s, "get_feature_state", {"feature": "n1"})
        check(f"rigor: {key} → {want}, M = {proc}", d["state"]["rigor"]["level"] == want and d["state"]["process"] == proc and f"rigor: {want} (project)" in d["phase_card"], json.dumps(d["state"]["rigor"]))
    conv.write_text("rigor: standard\n")
    write(root, "n1", "spec.md", "# Spec\n\n**Size**: M — x\n**Rigor**: strict\n")
    d = await call(s, "get_feature_state", {"feature": "n1"})
    check("spec **Rigor**: strict → regulated (spec override)", d["state"]["rigor"] == {"level": "regulated", "source": "spec override"}, json.dumps(d["state"]["rigor"]))
    write(root, "n1", "spec.md", "# Spec\n\n**Size**: M — x\n**Rigor**: mvp\n")
    d = await call(s, "get_feature_state", {"feature": "n1"})
    check("spec **Rigor**: mvp without a ruling → the project's standard stands", d["state"]["rigor"]["level"] == "standard", json.dumps(d["state"]["rigor"]))
    d = await call(s, "lint_artifacts", {"feature": "n1"})
    check("  and lint errors on the refused override", any(f["severity"] == "error" and "lower the project's standard" in f["msg"] for f in d["findings"]), json.dumps(d["findings"]))
    write(root, "n1", "decisions.md", '| D-001 | d | ruling | P1 | Rigor of this feature | mvp | standard | user: "spike" | — |\n')
    d = await call(s, "get_feature_state", {"feature": "n1"})
    check("  a ruling row naming Rigor → mvp (spec override)", d["state"]["rigor"] == {"level": "mvp", "source": "spec override"}, json.dumps(d["state"]["rigor"]))
    d = await call(s, "lint_artifacts", {"feature": "n1"})
    check("  and lint is quiet about it", not any("lower the project" in f["msg"] for f in d["findings"]))
    (Path(root) / "specs" / "n1" / "decisions.md").unlink()
    # C2: regulated forces compliance: baseline
    write(root, "n2", "spec.md", "# Spec\n\n**Size**: S — x\n")
    d = await call(s, "lint_artifacts", {"feature": "n2"})
    check("standard, no compliance key → no Security warning", not any("**Security**" in f["msg"] for f in d["findings"]))
    conv.write_text("rigor: regulated\n")
    d = await call(s, "lint_artifacts", {"feature": "n2"})
    check("regulated without a compliance key → baseline is forced (Security line asked)", any("'**Security**:" in f["msg"] for f in d["findings"]), json.dumps(d["findings"]))
    d = await call(s, "project_status")
    check("project_status reports rigor regulated + compliance baseline (forced)", d.get("rigor") == "regulated" and d.get("compliance") == "baseline", json.dumps(d))
    conv.write_text("rigor: regulated\ncompliance: none\n")
    d = await call(s, "lint_artifacts", {"feature": "n2"})
    check("regulated + compliance: none written → the security profile is off: no Security line asked", not any("**Security**" in f["msg"] for f in d["findings"]), json.dumps(d["findings"]))
    d = await call(s, "project_status")
    check("  project_status says so in a hint — the choice is visible, not silent", d.get("compliance") == "none" and any("compliance: none" in h and "regulated" in h for h in d.get("hints", [])), json.dumps(d.get("hints")))
    d = await call(s, "get_next_actions", {"feature": "n2"})
    check("  and the phase card names it", "security profile off" in d["phase_card"], d["phase_card"][:300])


MC_KEYS = """# Merge Checklist

## Commands

```
build:         make
review_run:    local
# test_freeze: off                 (commented = absent)
acceptance_run:     after-review          # one round, after the review
review_max_rounds:  2
final_review:       other-agent
premerge_findings:  tasks
test_freeze:        diff
demo_checkpoint:    ui
evidence_images:    external
regen:              npm run generate && dotnet build   # regenerated clients
lanes:
  api:  src/api/**, tests/api/**  →  dotnet test tests/api
  web:  web/**  ->  npm test -- --watch=false
trigger_paths:
  security:  src/auth/**, **/Policies/**
  migration: db/migrations/**
extra:         [e.g. architecture tests]
```
"""


async def test_keys_parsed(s, root):
    print("\n═══ profile keys: parsed, shown on the phase card, absent = today ═══")
    write(root, "y1", "spec.md", "# Spec\n\n**Size**: M — x\n")
    d = await call(s, "get_feature_state", {"feature": "y1"})
    k = d["state"]["keys"]
    check("no files → every key at its absent value, none set",
          k["set"] == [] and k["acceptance_run"] == "before-review" and k["review_max_rounds"] is None and k["final_review"] is None
          and k["premerge_findings"] == "bugs" and k["test_freeze"] == "hash" and k["demo_checkpoint"] == "off" and k["evidence_images"] == "commit"
          and k["regen"] is None and k["sync_before_review"] == "none" and k["ci_before_pr"] == "optional" and k["lanes"] == {} and k["trigger_paths"] == {}, json.dumps(k))
    check("  phase card unchanged (no keys segment, 10 lines)", "keys:" not in d["phase_card"] and d["phase_card"].count("\n") == 9)
    (Path(root) / "specs/merge-checklist.md").write_text(MC_KEYS)
    (Path(root) / "specs/git-conventions.md").write_text("rigor: standard\nsync_before_review: merge\nci_before_pr: required\n# ci_before_pr: optional\n")
    d = await call(s, "get_feature_state", {"feature": "y1"})
    k = d["state"]["keys"]
    check("merge-checklist keys read (comment after the value dropped)",
          k["acceptance_run"] == "after-review" and k["review_max_rounds"] == 2 and k["final_review"] == "other-agent" and k["premerge_findings"] == "tasks"
          and k["test_freeze"] == "diff" and k["demo_checkpoint"] == "ui" and k["evidence_images"] == "external", json.dumps(k))
    check("  regen keeps the whole command", k["regen"] == "npm run generate && dotnet build", json.dumps(k["regen"]))
    check("  git-conventions keys read", k["sync_before_review"] == "merge" and k["ci_before_pr"] == "required")
    check("  lanes: name → paths + command (→ or ->)",
          k["lanes"] == {"api": {"paths": ["src/api/**", "tests/api/**"], "command": "dotnet test tests/api"}, "web": {"paths": ["web/**"], "command": "npm test -- --watch=false"}}, json.dumps(k["lanes"]))
    check("  trigger_paths: kind → globs", k["trigger_paths"] == {"security": ["src/auth/**", "**/Policies/**"], "migration": ["db/migrations/**"]}, json.dumps(k["trigger_paths"]))
    check("  set lists exactly the written keys", sorted(k["set"]) == sorted(["acceptance_run", "review_max_rounds", "final_review", "premerge_findings", "test_freeze", "demo_checkpoint", "evidence_images", "regen", "lanes", "trigger_paths", "sync_before_review", "ci_before_pr"]), json.dumps(k["set"]))
    card = d["phase_card"]
    check("phase card shows the set keys, still 10 lines", card.count("\n") == 9 and "keys:" in card and "acceptance_run after-review" in card and "review_max_rounds 2" in card and "lanes api, web" in card and "trigger_paths security, migration" in card, card)
    (Path(root) / "specs/merge-checklist.md").write_text("```\nacceptance_run: sometimes\nreview_max_rounds: many\ntest_freeze: [hash | diff | off]\ntrigger_paths:\n  colour: src/**\n```\n")
    d = await call(s, "get_feature_state", {"feature": "y1"})
    k = d["state"]["keys"]
    check("unknown values and a template placeholder → absent value", k["acceptance_run"] == "before-review" and k["review_max_rounds"] is None and k["test_freeze"] == "hash" and "test_freeze" not in k["set"] and k["trigger_paths"] == {}, json.dumps(k))
    d = await call(s, "lint_artifacts", {"feature": "y1"}); msgs = " | ".join(f["msg"] for f in d["findings"])
    check("  lint warns about each unreadable key, not about the placeholder", "acceptance_run: sometimes" in msgs and "review_max_rounds: many" in msgs and "trigger_paths: colour" in msgs and "test_freeze" not in msgs and d["success"], msgs)
    tmpl = Path(__file__).resolve().parent.parent / "src/templates"
    (Path(root) / "specs/merge-checklist.md").write_text((tmpl / "merge-checklist-template.md").read_text())
    (Path(root) / "specs/git-conventions.md").write_text((tmpl / "git-conventions-template.md").read_text())
    d = await call(s, "get_feature_state", {"feature": "y1"})
    check("the shipped templates set none of the new keys (commented lines only)", d["state"]["keys"]["set"] == [], json.dumps(d["state"]["keys"]["set"]))
    mc, gc = (tmpl / "merge-checklist-template.md").read_text(), (tmpl / "git-conventions-template.md").read_text()
    check("  …and carry every key as a commented line", all(f"# {key}:" in mc for key in ("acceptance_run", "review_max_rounds", "final_review", "premerge_findings", "test_freeze", "demo_checkpoint", "evidence_images", "regen", "lanes", "trigger_paths")) and all(f"# {key}:" in gc for key in ("sync_before_review", "ci_before_pr")))


def head_of(root):
    return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()


def code_commit(root, path, text, msg="feat: change"):
    f = Path(root) / path
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text)
    git(root, "add", "-A"); git(root, "commit", "-q", "-m", msg)
    return head_of(root)


ACC_PASS = "# Acceptance\n\n## Round 1 — x\n\n**Result**: PASS\n**Commit**: {c}\n"
SPEC_AC = "# Spec\n\n**Size**: M — x\n\n- **AC-001** (FR-001) Given a, When b, Then c — Verify: unit\n"


async def test_tail_acceptance_after_review(s, root):
    print("\n═══ C11: acceptance_run after-review — review first, one round on the final code commit ═══")
    mc = Path(root) / "specs/merge-checklist.md"
    git(root, "init", "-q", "-b", "main")
    write(root, "a1", "spec.md", SPEC_AC); write(root, "a1", "plan.md", "# Plan\n")
    write(root, "a1", "tasks.md", "# Tasks\n- [x] T001 [TEST] [AC-001] t — tests/a.py\n")
    c1 = code_commit(root, "src/a.py", "x = 1\n")
    acts = lambda d: [a["action"] for a in d["available_actions"]]
    d = await call(s, "get_next_actions", {"feature": "a1"})
    check("key absent (today): accept is offered, the final review is not", "accept" in acts(d) and "final_review" not in acts(d), json.dumps(acts(d)))
    check("  card: accept before the final review", "before the final review" in d["phase_card"], d["phase_card"])
    mc.write_text("```\nacceptance_run: after-review\n```\n")
    d = await call(s, "get_next_actions", {"feature": "a1"})
    check("after-review: the final review is offered first, accept is not", "final_review" in acts(d) and "accept" not in acts(d), json.dumps(acts(d)))
    check("  card: one round after the final review", "after the final review" in d["phase_card"], d["phase_card"])
    d = await call(s, "advance_phase", {"feature": "a1", "from_phase": 5})
    check("  5→6 blocked — names the final review first", "review-final.md" in d.get("error", ""), json.dumps(d))
    write(root, "a1", "review-final.md", FINAL.format(n=1, v="NOT READY", c=c1))
    d = await call(s, "get_next_actions", {"feature": "a1"})
    check("  NOT READY round → still the review's turn (fix batch, delta round), no accept", "final_review" in acts(d) and "accept" not in acts(d), json.dumps(acts(d)))
    write(root, "a1", "review-final.md", FINAL.format(n=1, v="READY-WITH-FOLLOWUPS", c=c1))
    d = await call(s, "get_next_actions", {"feature": "a1"})
    check("review READY-WITH-FOLLOWUPS, no acceptance round → accept (one round)", "accept" in acts(d) and "final_review" not in acts(d), json.dumps(d["available_actions"]))
    d = await call(s, "advance_phase", {"feature": "a1", "from_phase": 5})
    check("  5→6 blocked until that round exists", "acceptance" in d.get("error", "").lower(), json.dumps(d))
    write(root, "a1", "acceptance.md", ACC_PASS.format(c=c1))
    d = await call(s, "advance_phase", {"feature": "a1", "from_phase": 5})
    check("acceptance PASS on the reviewed code → must close", d.get("success"), json.dumps(d))
    c2 = code_commit(root, "src/a.py", "x = 2\n", "fix: late")
    d = await call(s, "get_next_actions", {"feature": "a1"})
    check("a code commit after both → the delta review first, then accept again", "final_review" in acts(d) and "accept" not in acts(d), json.dumps(acts(d)))


async def test_tail_review_cap(s, root):
    print("\n═══ C12: review_max_rounds — the cap escalates, never passes ═══")
    mc = Path(root) / "specs/merge-checklist.md"; conv = Path(root) / "specs/git-conventions.md"
    git(root, "init", "-q", "-b", "main")
    write(root, "v1", "spec.md", "# Spec\n\n**Size**: M — x\n"); write(root, "v1", "plan.md", "# Plan\n")
    write(root, "v1", "tasks.md", "# Tasks\n**Implemented-by**: claude\n- [x] T001 t — src/a.py\n")
    c1 = code_commit(root, "src/a.py", "x = 1\n"); c2 = code_commit(root, "src/a.py", "x = 2\n"); c3 = code_commit(root, "src/a.py", "x = 3\n")
    acts = lambda d: [a["action"] for a in d["available_actions"]]
    two = FINAL.format(n=1, v="NOT READY", c=c1) + FINAL.format(n=2, v="NOT READY", c=c2)
    write(root, "v1", "review-final.md", "# Final review\n" + two)
    d = await call(s, "get_next_actions", {"feature": "v1"})
    check("no cap (today): two NOT READY rounds → just another review", "owner_decision" not in acts(d) and d["available_actions"] and "final_review" in acts(d), json.dumps(acts(d)))
    mc.write_text("```\nreview_max_rounds: 2\n```\n")
    d = await call(s, "get_next_actions", {"feature": "v1"})
    st = await call(s, "get_feature_state", {"feature": "v1"})
    check("cap 2, round 2 NOT READY → owner_decision (stop and ask), no third review offered", "owner_decision" in acts(d) and "final_review" not in acts(d), json.dumps(d["available_actions"]))
    check("  state counts the code rounds and the cap", st["state"]["final_review"]["code_rounds"] == 2 and st["state"]["final_review"]["cap"] == 2 and st["state"]["final_review"]["at_cap"] is True, json.dumps(st["state"]["final_review"]))
    check("  card says so", "cap 2 reached" in d["phase_card"], d["phase_card"])
    three = two + FINAL.format(n=3, v="READY", c=c3)
    write(root, "v1", "review-final.md", "# Final review\n" + three)
    d = await call(s, "lint_artifacts", {"feature": "v1"})
    check("round 3 past the cap without **Cap-decision** → lint warning", any("Cap-decision" in f["msg"] for f in d["findings"]), json.dumps(d["findings"]))
    d = await call(s, "advance_phase", {"feature": "v1", "from_phase": 5})
    check("  standard: the gate still opens (a warning, not a block)", d.get("success"), json.dumps(d))
    conv.write_text("rigor: regulated\n")
    write(root, "v1", "spec.md", "# Spec\n\n**Size**: M — x\n**Security**: low — x\n"); write(root, "v1", "history.md", "# Process History\n")
    d = await call(s, "advance_phase", {"feature": "v1", "from_phase": 5})
    check("  regulated: past the cap without a named human → blocked", "Cap-decision" in d.get("error", ""), json.dumps(d))
    write(root, "v1", "review-final.md", "# Final review\n" + three + "**Cap-decision**: [<human> — quoted]\n")
    d = await call(s, "advance_phase", {"feature": "v1", "from_phase": 5})
    check("  a placeholder is not a decision", "Cap-decision" in d.get("error", ""), json.dumps(d))
    write(root, "v1", "review-final.md", "# Final review\n" + three + '**Cap-decision**: K. Owner — "one more round, then we ship"\n')
    d = await call(s, "advance_phase", {"feature": "v1", "from_phase": 5})
    check("  named human quoted → gate opens", d.get("success"), json.dumps(d))
    conv.write_text("rigor: standard\n"); mc.write_text("```\nreview_max_rounds: 1\n```\n")
    write(root, "v1", "review-final.md", "# Final review\n" + FINAL.format(n=1, v="AWAITING-OWNER", c=c3) + FINAL.format(n=2, v="READY", c=c3))
    d = await call(s, "lint_artifacts", {"feature": "v1"}); st = await call(s, "get_feature_state", {"feature": "v1"})
    check("a specs-only owner round (same reviewed commit) does not count toward the cap", st["state"]["final_review"]["code_rounds"] == 1 and not any("Cap-decision" in f["msg"] for f in d["findings"]), json.dumps(st["state"]["final_review"]))


async def test_tail_lanes(s, root):
    print("\n═══ C13: lanes — a commit stales only the lanes it touches ═══")
    mc = Path(root) / "specs/merge-checklist.md"
    git(root, "init", "-q", "-b", "main")
    write(root, "l1", "spec.md", SPEC_AC); write(root, "l1", "plan.md", "# Plan\n")
    write(root, "l1", "tasks.md", "# Tasks\n- [x] T001 [TEST] [AC-001] t — tests/a.py\n")
    c1 = code_commit(root, "src/api/a.py", "x = 1\n")
    write(root, "l1", "acceptance.md", ACC_PASS.format(c=c1)); write(root, "l1", "review-final.md", FINAL.format(n=1, v="READY", c=c1))
    code_commit(root, "docs/guide.md", "# guide\n", "docs: guide")
    d = await call(s, "get_feature_state", {"feature": "l1"})
    check("no lanes (today): a docs commit outside specs/ stales the round", d["state"]["final_review"]["stale"] is True and d["state"]["acceptance"]["round"]["stale"] is True)
    mc.write_text("```\nlanes:\n  api: src/api/**, tests/api/** → make test-api\n  web: web/** → npm test\n```\n")
    d = await call(s, "get_feature_state", {"feature": "l1"})
    check("lanes set: a commit outside every lane stales nothing", d["state"]["final_review"]["stale"] is False and d["state"]["acceptance"]["round"]["stale"] is False and d["state"]["final_review"]["stale_lanes"] == [], json.dumps(d["state"]["final_review"]))
    d = await call(s, "advance_phase", {"feature": "l1", "from_phase": 5})
    check("  the gate stays open", d.get("success"), json.dumps(d))
    code_commit(root, "web/app/main.ts", "let x = 1\n", "feat: web")
    d = await call(s, "get_next_actions", {"feature": "l1"})
    st = await call(s, "get_feature_state", {"feature": "l1"})
    check("a commit in web/** → stale, lane web only", st["state"]["final_review"]["stale"] is True and st["state"]["final_review"]["stale_lanes"] == ["web"] and st["state"]["acceptance"]["round"]["stale_lanes"] == ["web"], json.dumps(st["state"]["final_review"]))
    check("  the card names the lane and its command", "lanes: web" in d["phase_card"] and any("npm test" in a.get("description", "") for a in d["available_actions"]), d["phase_card"] + json.dumps(d["available_actions"]))
    code_commit(root, "tests/api/test_a.py", "def test_a(): pass\n", "test: api")
    st = await call(s, "get_feature_state", {"feature": "l1"})
    check("  a second lane touched → both, in the file's order", st["state"]["final_review"]["stale_lanes"] == ["api", "web"], json.dumps(st["state"]["final_review"]["stale_lanes"]))


async def test_tail_findings_and_sync(s, root):
    print("\n═══ C14: premerge_findings tasks · C10: sync_before_review ═══")
    mc = Path(root) / "specs/merge-checklist.md"; conv = Path(root) / "specs/git-conventions.md"
    write(root, "g1", "spec.md", "# Spec\n\n**Size**: M — x\n"); write(root, "g1", "plan.md", "# Plan\n")
    write(root, "g1", "tasks.md", "# Tasks\n**Implemented-by**: claude\n- [x] T001 t — src/a.py\n")
    row = "| ID | Severity | Category | `path:line` | Finding | Fix | Task | Fix commit | Verified by |\n|---|---|---|---|---|---|---|---|---|\n"
    r1 = FINAL.format(n=1, v="NOT READY", c="abc1234") + row + "| Q1 | HIGH | security | src/a.py:3 | tenant id unchecked | check it | | | |\n| Q2 | MEDIUM | tests | src/a.py:9 | weak assert | — | deferred | | |\n"
    write(root, "g1", "review-final.md", "# Final review\n" + r1)
    d = await call(s, "lint_artifacts", {"feature": "g1"})
    check("key absent (today): a HIGH finding without a task is not linted", not any("Q1" in f["msg"] for f in d["findings"]), json.dumps(d["findings"]))
    mc.write_text("```\npremerge_findings: tasks\n```\n")
    d = await call(s, "lint_artifacts", {"feature": "g1"}); msgs = " | ".join(f["msg"] for f in d["findings"])
    check("tasks: a HIGH finding row without BF-### → warning; the deferred MEDIUM is quiet", "Q1 (HIGH)" in msgs and "Q2" not in msgs, msgs)
    r1 = r1.replace("check it | | | |", "check it | BF-001 | | |")
    write(root, "g1", "review-final.md", "# Final review\n" + r1)
    d = await call(s, "lint_artifacts", {"feature": "g1"}); msgs = " | ".join(f["msg"] for f in d["findings"])
    check("  BF-001 named but not in tasks.md → warning", "BF-001" in msgs and "not in tasks.md" in msgs, msgs)
    write(root, "g1", "tasks.md", "# Tasks\n**Implemented-by**: claude\n- [x] T001 t — src/a.py\n- [x] BF-001 [TEST] tenant check — src/a.py\n")
    write(root, "g1", "evidence/BF-001-green.txt", "1 passed\n")
    r2 = FINAL.format(n=2, v="READY", c="abc1235")
    write(root, "g1", "review-final.md", "# Final review\n" + r1 + r2)
    d = await call(s, "lint_artifacts", {"feature": "g1"}); msgs = " | ".join(f["msg"] for f in d["findings"])
    check("  BF-001 done, passing round, no row with its fix commit + Verified by → warning", "BF-001" in msgs and "fix commit" in msgs, msgs)
    write(root, "g1", "review-final.md", "# Final review\n" + r1 + r2 + row + "| Q1 | HIGH | security | src/a.py:3 | tenant id unchecked | fixed | BF-001 | 9f8e7d6 | review:codex |\n")
    d = await call(s, "lint_artifacts", {"feature": "g1"}); msgs = " | ".join(f["msg"] for f in d["findings"])
    check("  the delta round's row carries fix commit + Verified by → quiet", "BF-001" not in msgs and "Q1" not in msgs, msgs)

    git(root, "init", "-q", "-b", "main")
    code_commit(root, "src/a.py", "x = 1\n", "base")
    git(root, "checkout", "-q", "-b", "feat/g1")
    code_commit(root, "src/b.py", "y = 1\n")
    git(root, "checkout", "-q", "main"); code_commit(root, "src/c.py", "z = 1\n", "feat: other"); code_commit(root, "src/c.py", "z = 2\n", "feat: other 2")
    git(root, "checkout", "-q", "feat/g1")
    d = await call(s, "diff_scan", {"feature": "g1", "base": "main"})
    check("sync key absent (today): being behind the base is not reported", not any(f["check"] == "behind-base" for f in d["findings"]) and "behind_base" in d and d["behind_base"] == 2, json.dumps(d)[:300])
    conv.write_text("sync_before_review: merge\n")
    d = await call(s, "diff_scan", {"feature": "g1", "base": "main"})
    f = [f for f in d["findings"] if f["check"] == "behind-base"]
    check("sync_before_review: merge → warning: 2 commits behind, sync first — not a bug", f and f[0]["severity"] == "warning" and "2 commit" in f[0]["msg"] and "merge" in f[0]["msg"], json.dumps(d["findings"]))
    git(root, "merge", "-q", "--no-edit", "main")
    d = await call(s, "diff_scan", {"feature": "g1", "base": "main"})
    check("  after the merge → quiet", not any(f["check"] == "behind-base" for f in d["findings"]) and d["behind_base"] == 0)


async def test_framing_review_by_risk_and_chain(s, root):
    print("\n═══ C3b: the pre-implement review follows the risk · C5: S and M are chained ═══")
    conv = Path(root) / "specs/git-conventions.md"
    spec = lambda size, sec="": f"# Spec\n\n**Size**: {size} — x\n" + (f"**Security**: {sec} — x\n" if sec else "")
    pre = lambda d: d["state"]["pre_implement_review"]
    conv.write_text("rigor: mvp\ncompliance: baseline\n")
    write(root, "b1", "spec.md", spec("M", "low")); write(root, "b1", "plan.md", "# Plan\n")
    d = await call(s, "get_feature_state", {"feature": "b1"})
    check("mvp + M = P1, Security low → no pre-implement review", pre(d) == "skip" and d["state"]["process"] == "P1", json.dumps(pre(d)))
    check("  phase 3 card: S / M chained into one spec(phase-1-3) commit", "spec(phase-1-3)" in d["phase_card"] and "pre-implement review: skip" in d["phase_card"], d["phase_card"])
    for sec in ("medium", "high"):
        write(root, "b1", "spec.md", spec("M", sec))
        d = await call(s, "get_feature_state", {"feature": "b1"})
        check(f"P1 + Security {sec} → lite review with its devil's advocate", pre(d) == "lite" and f"pre-implement review: lite (Security {sec})" in d["phase_card"], d["phase_card"])
    conv.write_text("rigor: mvp\n")
    write(root, "b1", "spec.md", spec("M"))
    d = await call(s, "get_feature_state", {"feature": "b1"})
    check("P1 without compliance → skip, as before", pre(d) == "skip")
    conv.write_text("rigor: standard\n")
    d = await call(s, "get_feature_state", {"feature": "b1"})
    check("standard + M = P2 → lite", pre(d) == "lite")
    write(root, "b1", "spec.md", spec("L"))
    d = await call(s, "get_feature_state", {"feature": "b1"})
    check("standard + L = P3 → full; L commits per phase", pre(d) == "full" and "spec(phase-1-3)" not in d["phase_card"] and "spec(phase-3)" in d["phase_card"], d["phase_card"])


async def test_missed_triggers(s, root):
    print("\n═══ C4: trigger_paths — the diff against what the spec declared ═══")
    mc = Path(root) / "specs/merge-checklist.md"; conv = Path(root) / "specs/git-conventions.md"
    conv.write_text("rigor: standard\ncompliance: baseline\n")
    git(root, "init", "-q", "-b", "main")
    write(root, "m1", "spec.md", "# Spec\n\n**Size**: M — x\n**Security**: low — x\n\n- **AC-001** (FR-001) Given a, When b, Then c — Verify: unit\n")
    write(root, "m1", "plan.md", "# Plan\n- src/auth/policy.py · src/clients/erp.py · web/src/page.ts · db/migrations/004.sql\n")
    write(root, "m1", "tasks.md", "# Tasks\n- [x] T001 [TEST] [AC-001] change — src/auth/policy.py\n")
    code_commit(root, "README.md", "x\n", "base")
    git(root, "checkout", "-q", "-b", "feat/m1")
    for path in ("src/auth/policy.py", "src/clients/erp.py", "web/src/page.ts", "db/migrations/004.sql"):
        (Path(root) / path).parent.mkdir(parents=True, exist_ok=True); (Path(root) / path).write_text("x\n")
    git(root, "add", "-A"); git(root, "commit", "-q", "-m", "feat: m1")
    missed = lambda d: {f["trigger"]: f for f in d["findings"] if f["check"] == "missed-trigger"}
    d = await call(s, "diff_scan", {"feature": "m1", "base": "main"})
    check("no trigger_paths (today) → no missed-trigger finding", not missed(d))
    mc.write_text("```\ntrigger_paths:\n  security: src/auth/**\n  seam: src/clients/**\n  ui: web/src/**\n  migration: db/migrations/**\n```\n")
    d = await call(s, "diff_scan", {"feature": "m1", "base": "main"}); m = missed(d)
    check("all four mismatches reported, each with its files", set(m) == {"security", "seam", "ui", "migration"} and m["security"]["files"] == ["src/auth/policy.py"] and "Security**: low" in m["security"]["msg"], json.dumps(d["findings"]))
    check("  standard: warnings — the scan still succeeds", all(f["severity"] == "warning" for f in m.values()) and d["success"])
    conv.write_text("rigor: regulated\n")
    d = await call(s, "diff_scan", {"feature": "m1", "base": "main"}); m = missed(d)
    check("  regulated: blocking", all(f["severity"] == "error" for f in m.values()) and d["success"] is False)
    write(root, "m1", "spec.md", "# Spec\n\n**Size**: M — x\n**Security**: medium — authz\n\n- **AC-001** (FR-001) Given a, When b, Then c — Verify: unit\n- **AC-002** (FR-001) Given a, When b, Then c — Verify: manual (visual)\n")
    write(root, "m1", "plan.md", "# Plan\n- src/auth/policy.py · src/clients/erp.py · web/src/page.ts · db/migrations/004.sql\n\nRollback: drop column, script 004-down.sql\n")
    write(root, "m1", "tasks.md", "# Tasks\n- [x] T001 [TEST] [AC-001] change — src/auth/policy.py\n- [x] T002 [SEAM] erp client — src/clients/erp.py\n")
    d = await call(s, "diff_scan", {"feature": "m1", "base": "main"})
    check("declared: Security medium, a [SEAM] task, a manual AC, a rollback line → quiet", not missed(d) and d["success"], json.dumps(d["findings"]))


async def test_questions_demo_fixtures(s, root):
    print("\n═══ C7: Confirm at · C8: demo checkpoint · C9: a fixture cites its probe ═══")
    mc = Path(root) / "specs/merge-checklist.md"; conv = Path(root) / "specs/git-conventions.md"
    head8 = "| ID | Date (UTC) | Kind | Phase | Question | Taken | Alternative not taken | Source |\n|---|---|---|---|---|---|---|---|\n"
    head9 = "| ID | Date (UTC) | Kind | Phase | Question | Taken | Alternative not taken | Source | Confirm at |\n|---|---|---|---|---|---|---|---|---|\n"
    write(root, "q1", "spec.md", "# Spec\n\n**Size**: M — x\n\n- **AC-001** (FR-001) Given a, When b, Then c — Verify: component\n")
    write(root, "q1", "plan.md", "# Plan\n")
    write(root, "q1", "tasks.md", "# Tasks\n**Implemented-by**: claude\n- [x] T001 [TEST] [AC-001] grid — web/src/grid.spec.ts\n- [ ] T002 more — web/src/grid.ts\n")
    write(root, "q1", "decisions.md", "# Decisions\n\n" + head8 + "| D-001 | 2026-12-07 | assumption | Phase 2 | page size? | 50 | 100 | agent:claude |\n")
    d = await call(s, "lint_artifacts", {"feature": "q1"}); msgs = " | ".join(f["msg"] for f in d["findings"])
    check("decisions.md without the column (today) → no Confirm-at lint; no demo lint without the key", "Confirm at" not in msgs and "[DEMO]" not in msgs, msgs)
    write(root, "q1", "decisions.md", "# Decisions\n\n" + head9 + "| D-001 | 2026-12-07 | assumption | Phase 2 | page size? | 50 | 100 | agent:claude | |\n| D-002 | 2026-12-07 | assumption | Phase 2 | sort order? | name | date | agent:claude | demo |\n| D-003 | 2026-12-07 | ruling | Phase 1 | size? | M | — | user: \"M\" | — |\n")
    d = await call(s, "lint_artifacts", {"feature": "q1"}); msgs = " | ".join(f["msg"] for f in d["findings"])
    check("an assumption with an empty Confirm at → warning; demo / a ruling are fine", "D-001" in msgs and "Confirm at" in msgs and "D-002" not in msgs and "D-003" not in msgs, msgs)
    st = await call(s, "get_feature_state", {"feature": "q1"})
    check("state lists the assumptions still to confirm, by checkpoint", st["state"]["assumptions"] == {"demo": ["D-002"], "final-review": [], "unset": ["D-001"]}, json.dumps(st["state"].get("assumptions")))
    mc.write_text("```\ndemo_checkpoint: ui\n```\n")
    d = await call(s, "lint_artifacts", {"feature": "q1"}); msgs = " | ".join(f["msg"] for f in d["findings"])
    check("demo_checkpoint: ui + a component AC, no [DEMO] task → warning", "[DEMO]" in msgs, msgs)
    write(root, "q1", "tasks.md", "# Tasks\n**Implemented-by**: claude\n- [x] T001 [TEST] [AC-001] grid — web/src/grid.spec.ts\n- [x] T002 [DEMO] show the running grid — web/src/grid.ts\n")
    d = await call(s, "lint_artifacts", {"feature": "q1"}); msgs = " | ".join(f["msg"] for f in d["findings"])
    check("  [DEMO] done while D-002 still awaits the demo → warning naming it", "T002 [DEMO]" in msgs and "D-002" in msgs, msgs)
    write(root, "q1", "decisions.md", "# Decisions\n\n" + head9 + "| D-001 | 2026-12-07 | assumption | Phase 2 | page size? | 50 | 100 | agent:claude | final-review |\n| D-002 | 2026-12-07 | assumption | Phase 2 | sort order? | name | date | agent:claude | confirmed 2026-12-08 — user: \"name is right\" |\n")
    d = await call(s, "lint_artifacts", {"feature": "q1"}); msgs = " | ".join(f["msg"] for f in d["findings"])
    st = await call(s, "get_feature_state", {"feature": "q1"})
    check("  confirmed at the demo → quiet; D-001 waits for the final review", "[DEMO]" not in msgs and "Confirm at" not in msgs and st["state"]["assumptions"] == {"demo": [], "final-review": ["D-001"], "unset": []}, msgs + json.dumps(st["state"]["assumptions"]))
    write(root, "q2", "spec.md", "# Spec\n\n**Size**: S — x\n\n- **AC-001** (FR-001) Given a, When b, Then c — Verify: unit\n")
    write(root, "q2", "tasks.md", "# Tasks\n- [ ] T001 [TEST] [AC-001] rule — tests/rule.py\n")
    d = await call(s, "lint_artifacts", {"feature": "q2"})
    check("demo_checkpoint: ui, no UI-level AC → no [DEMO] asked", not any("[DEMO]" in f["msg"] for f in d["findings"]))
    mc.write_text("```\ndemo_checkpoint: always\n```\n")
    d = await call(s, "lint_artifacts", {"feature": "q2"})
    check("demo_checkpoint: always → asked", any("[DEMO]" in f["msg"] for f in d["findings"]))
    mc.unlink()

    write(root, "q3", "spec.md", "# Spec\n\n**Size**: M — x\n")
    write(root, "q3", "tasks.md", "# Tasks\n**Implemented-by**: claude\n- [x] T001 [SEAM] erp fixture — tests/fixtures/erp.json\n- [x] T002 [SEAM] call the api — src/api.py\n")
    (Path(root) / "specs/q3/evidence").mkdir(); (Path(root) / "specs/q3/evidence/T001-probe-erp.txt").write_text("curl …\n"); (Path(root) / "specs/q3/evidence/T002-probe-api.txt").write_text("curl …\n")
    (Path(root) / "tests/fixtures").mkdir(parents=True); (Path(root) / "tests/fixtures/erp.json").write_text('{"rows": []}\n')
    cites = lambda d: [f for f in d["findings"] if "cites no probe" in f["msg"]]
    d = await call(s, "lint_artifacts", {"feature": "q3"})
    check("a [SEAM] fixture that names no probe file → warning (standard); a task without a fixture is not asked", len(cites(d)) == 1 and "T001" in cites(d)[0]["msg"] and cites(d)[0]["severity"] == "warning", json.dumps(d["findings"]))
    conv.write_text("rigor: regulated\n")
    d = await call(s, "lint_artifacts", {"feature": "q3"})
    check("  regulated → error", cites(d) and cites(d)[0]["severity"] == "error")
    (Path(root) / "tests/fixtures/erp.json").write_text('{"_probe": "specs/q3/evidence/T001-probe-erp.txt", "rows": []}\n')
    d = await call(s, "lint_artifacts", {"feature": "q3"})
    check("  the fixture names its probe file → quiet", not cites(d), json.dumps(d["findings"]))
    (Path(root) / "tests/fixtures/erp.json").write_text('{"rows": []}\n')
    write(root, "q3", "tasks.md", "# Tasks\n**Implemented-by**: claude\n- [x] T001 [SEAM] erp fixture — tests/fixtures/erp.json (probe:evidence/T001-probe-erp.txt)\n")
    d = await call(s, "lint_artifacts", {"feature": "q3"})
    check("  or the task line does → quiet", not cites(d))
    write(root, "q3", "tasks.md", "# Tasks\n**Implemented-by**: claude\n- [x] T001 [SEAM] erp fixture — tests/fixtures/erp.json (probe:evidence/T009-probe-nope.txt)\n")
    d = await call(s, "lint_artifacts", {"feature": "q3"})
    check("  a cited probe file that does not exist does not count", len(cites(d)) == 1)


async def test_freeze_modes(s, root):
    print("\n═══ C15: test_freeze hash | diff | off ═══")
    mc = Path(root) / "specs/merge-checklist.md"
    write(root, "z1", "spec.md", "# Spec\n\n**Size**: M — x\n\n- **AC-001** (FR-001) Given a, When b, Then c — Verify: unit\n")
    write(root, "z1", "tasks.md", "# Tasks\n- [ ] T001 [TEST] [AC-001] rule — tests/test_rule.py\n")
    t = Path(root) / "tests/test_rule.py"; t.parent.mkdir(); t.write_text("def test_ac001_rule():\n    assert rule(1) == 2\n")
    d = await call(s, "acceptance_freeze", {"feature": "z1"})
    check("key absent: frozen", d.get("success") and d["frozen"] == 1 and d.get("mode") == "hash", json.dumps(d))
    t.write_text("def test_ac001_rule():\n    assert rule(1) == 2   \n\n")
    d = await call(s, "lint_artifacts", {"feature": "z1"})
    check("  key absent (today): a whitespace-only edit trips the byte hash", any("frozen acceptance tests changed" in f["msg"] for f in d["findings"]))
    t.write_text("def test_ac001_rule():\n    assert rule(1) == 2\n")
    write(root, "z2", "spec.md", "# Spec\n\n**Size**: M — x\n\n- **AC-001** (FR-001) Given a, When b, Then c — Verify: unit\n")
    write(root, "z2", "tasks.md", "# Tasks\n- [ ] T001 [TEST] [AC-001] rule — tests/test_two.py\n")
    t2 = Path(root) / "tests/test_two.py"; t2.write_text("def test_ac001_two():\n    assert two(1) == 2\n")
    mc.write_text("```\ntest_freeze: hash\n```\n")
    d = await call(s, "acceptance_freeze", {"feature": "z2"})
    check("test_freeze: hash → frozen", d.get("success") and d["frozen"] == 1)
    t2.write_text("def test_ac001_two():   \r\n\r\n    assert two(1)  ==  2\n\n")
    d = await call(s, "lint_artifacts", {"feature": "z2"})
    check("  a formatter's whitespace change (spacing, blank lines, line ends) does not trip it", not any("frozen" in f["msg"] for f in d["findings"]), json.dumps(d["findings"]))
    t2.write_text("def test_ac001_two():\n    if False:\n        assert two(1) == 2\n")
    await call(s, "acceptance_freeze", {"feature": "z2", "refreeze": True, "reason": "test setup"})
    t2.write_text("def test_ac001_two():\n    if False:\n        pass\n    assert two(1) == 2\n".replace("        pass\n", ""))
    d = await call(s, "lint_artifacts", {"feature": "z2"})
    check("  an indentation-only change (the assert leaves its block) DOES trip it", any("frozen acceptance tests changed" in f["msg"] for f in d["findings"]), json.dumps(d["findings"]))
    t2.write_text("def test_ac001_two():\n    assert two(1) == 2\n")
    await call(s, "acceptance_freeze", {"feature": "z2", "refreeze": True, "reason": "test setup"})
    d = await call(s, "lint_artifacts", {"feature": "z1"})
    check("  a freeze written before the key keeps its byte hash (still valid, unchanged file)", not any("frozen" in f["msg"] for f in d["findings"]), json.dumps(d["findings"]))
    t2.write_text("def test_ac001_two():\n    assert two(1) == 3\n")
    d = await call(s, "lint_artifacts", {"feature": "z2"})
    check("  a changed assertion does → error", any("frozen acceptance tests changed" in f["msg"] and f["severity"] == "error" for f in d["findings"]))
    mc.write_text("```\ntest_freeze: diff\n```\n")
    d = await call(s, "lint_artifacts", {"feature": "z2"})
    f = [f for f in d["findings"] if "tests/test_two.py" in f["msg"]]
    check("test_freeze: diff → the change is a warning for the reviewer, not a block", f and f[0]["severity"] == "warning" and "since RED" in f[0]["msg"] and d["success"], json.dumps(d["findings"]))
    d = await call(s, "acceptance_freeze", {"feature": "z2"})
    check("  acceptance_freeze does not refuse in diff mode", d.get("success") and d.get("mode") == "diff" and d.get("changed_since_red") == ["tests/test_two.py"], json.dumps(d))
    (Path(root) / "res.xml").write_text('<testsuite name="tests/test_two.py"><testcase classname="test_two" name="test_ac001_two"/></testsuite>')
    d = await call(s, "acceptance_status", {"feature": "z2", "results": "res.xml"})
    check("  acceptance_status: PASS, the changed test listed for the review", d["result"] == "PASS" and d["frozen_changed"] == [] and d["changed_since_red"] == ["tests/test_two.py"], json.dumps(d)[:300])
    mc.write_text("```\ntest_freeze: off\n```\n")
    d = await call(s, "lint_artifacts", {"feature": "z2"})
    check("test_freeze: off → no guard, no finding", not any("test_two" in f["msg"] for f in d["findings"]))
    write(root, "z3", "spec.md", "# Spec\n\n**Size**: S — x\n\n- **AC-001** (FR-001) Given a, When b, Then c — Verify: unit\n")
    write(root, "z3", "tasks.md", "# Tasks\n- [ ] T001 [TEST] [AC-001] rule — tests/test_rule.py\n")
    d = await call(s, "acceptance_freeze", {"feature": "z3"})
    check("  acceptance_freeze: off → success, nothing written", d.get("success") and d.get("mode") == "off" and not (Path(root) / "specs/z3/evidence/acceptance-freeze.json").exists(), json.dumps(d))


async def test_reviewer_ci_evidence(s, root):
    print("\n═══ C16: final_review + model in the round header · C17: final-ci.txt, images ═══")
    mc = Path(root) / "specs/merge-checklist.md"; conv = Path(root) / "specs/git-conventions.md"
    write(root, "w1", "spec.md", "# Spec\n\n**Size**: M — x\n**Security**: low — x\n"); write(root, "w1", "plan.md", "# Plan\n")
    write(root, "w1", "tasks.md", "# Tasks\n**Implemented-by**: claude\n- [x] T001 t — src/a.py\n"); write(root, "w1", "history.md", "# Process History\n")
    rnd = lambda label: f"# Final review\n\n## Round 1 — 2026-12-07 — {label}\n\n**Verdict**: READY\n**Reviewed-commit**: abc1234\n§5 test: ci:4711/Unit\n"
    lint = lambda d, word: [f for f in d["findings"] if word in f["msg"]]
    write(root, "w1", "review-final.md", rnd("self-review by claude (fresh context: no)"))
    d = await call(s, "lint_artifacts", {"feature": "w1"})
    check("final_review absent (today): reviewer kind and model are not linted", not lint(d, "final_review") and not lint(d, "model:"), json.dumps(d["findings"]))
    mc.write_text("```\nfinal_review: fresh\n```\n")
    d = await call(s, "lint_artifacts", {"feature": "w1"})
    check("final_review: fresh, a same-context self-review → warning; no model named → warning", lint(d, "final_review: fresh") and lint(d, "model:") and d["success"], json.dumps(d["findings"]))
    write(root, "w1", "review-final.md", rnd("self-review by claude (fresh context: yes) · model: claude-fable-5-2"))
    d = await call(s, "lint_artifacts", {"feature": "w1"})
    check("  fresh-context self-review naming its model → quiet", not lint(d, "final_review") and not lint(d, "model:"), json.dumps(d["findings"]))
    mc.write_text("```\nfinal_review: other-agent\n```\n")
    d = await call(s, "lint_artifacts", {"feature": "w1"})
    check("final_review: other-agent, a self-review → warning", lint(d, "final_review: other-agent"))
    conv.write_text("rigor: regulated\n")
    d = await call(s, "lint_artifacts", {"feature": "w1"})
    check("  regulated → error", lint(d, "final_review: other-agent") and lint(d, "final_review: other-agent")[0]["severity"] == "error" and not d["success"])
    write(root, "w1", "review-final.md", rnd("review:codex"))
    d = await call(s, "lint_artifacts", {"feature": "w1"})
    check("  another agent without a model name: regulated → error", lint(d, "model:") and lint(d, "model:")[0]["severity"] == "error" and not lint(d, "final_review: other-agent"), json.dumps(d["findings"]))
    write(root, "w1", "review-final.md", rnd("review:codex · model: gpt-5.5-codex"))
    d = await call(s, "lint_artifacts", {"feature": "w1"})
    check("  review:codex · model: … → quiet", not lint(d, "model:") and not lint(d, "final_review"), json.dumps(d["findings"]))
    st = await call(s, "get_feature_state", {"feature": "w1"})
    check("state facts: reviewer and model per round", st["state"]["facts"]["rounds"] == [{"round": 1, "reviewer": "review:codex", "model": "gpt-5.5-codex", "verdict": "READY", "commit": "abc1234"}], json.dumps(st["state"].get("facts")))
    # other-model: a fresh-context sub-agent on a model that implemented nothing — the same family counts
    mc.write_text("```\nfinal_review: other-model\n```\n")
    om = lambda d: lint(d, "final_review: other-model")
    write(root, "w1", "review-final.md", rnd("self-review by claude (fresh context: yes) · model: claude-sonnet-5-5"))
    d = await call(s, "lint_artifacts", {"feature": "w1"})
    check("final_review: other-model, no implementing model recorded → regulated error", om(d) and "Implemented-models" in om(d)[0]["msg"] and om(d)[0]["severity"] == "error", json.dumps(d["findings"]))
    write(root, "w1", "tasks.md", "# Tasks\n**Implemented-by**: claude\n**Implemented-models**: claude-opus-5-5, Claude Fable 5.2\n- [x] T001 t — src/a.py\n")
    d = await call(s, "lint_artifacts", {"feature": "w1"})
    check("  Sonnet reviewing what Opus and Fable implemented (same family) → quiet", not om(d) and not lint(d, "weaker"), json.dumps(d["findings"]))
    write(root, "w1", "review-final.md", rnd("self-review by claude (fresh context: yes) · model: claude-fable-5-2"))
    d = await call(s, "lint_artifacts", {"feature": "w1"})
    check("  a model that implemented (names normalised: 'Claude Fable 5.2' = claude-fable-5-2) → error", om(d) and "implemented this feature" in om(d)[0]["msg"], json.dumps(d["findings"]))
    write(root, "w1", "review-final.md", rnd("self-review by claude · model: claude-sonnet-5-5"))
    d = await call(s, "lint_artifacts", {"feature": "w1"})
    check("  another model but not a fresh context → error", om(d) and "fresh context" in om(d)[0]["msg"], json.dumps(d["findings"]))
    write(root, "w1", "review-final.md", rnd("review:codex · model: gpt-5.5-codex"))
    d = await call(s, "lint_artifacts", {"feature": "w1"})
    check("  another agent still passes", not om(d), json.dumps(d["findings"]))
    write(root, "w1", "tasks.md", "# Tasks\n**Implemented-by**: claude\n- [x] T001 t — src/a.py\n")

    mc.write_text("```\nreview_run: ci\n```\n")
    d = await call(s, "lint_artifacts", {"feature": "w1"})
    check("review_run: ci, regulated, no evidence/final-ci.txt → error", lint(d, "final-ci.txt") and lint(d, "final-ci.txt")[0]["severity"] == "error", json.dumps(d["findings"]))
    ev = Path(root) / "specs/w1/evidence"; ev.mkdir()
    (ev / "final-ci.txt").write_text("run 4711 · source commit fff0000\nUnit: succeeded\n")
    d = await call(s, "lint_artifacts", {"feature": "w1"})
    check("  a summary for another commit is not a record", lint(d, "final-ci.txt") and "abc1234" in lint(d, "final-ci.txt")[0]["msg"])
    (ev / "final-ci.txt").write_text("run 4711 · source commit abc1234\nUnit: succeeded\n")
    d = await call(s, "lint_artifacts", {"feature": "w1"})
    check("  per-job summary naming the reviewed commit → quiet", not lint(d, "final-ci.txt"), json.dumps(d["findings"]))
    conv.write_text("rigor: standard\n"); (ev / "final-ci.txt").unlink()
    d = await call(s, "lint_artifacts", {"feature": "w1"})
    check("  standard: the summary is optional", not lint(d, "final-ci.txt"))
    (ev / "shot-1.png").write_bytes(b"png"); (ev / "shot-2.png").write_bytes(b"png")
    d = await call(s, "lint_artifacts", {"feature": "w1"})
    check("evidence_images absent (today): images in evidence/ are not linted", not lint(d, "evidence_images"))
    mc.write_text("```\nevidence_images: external\n```\n")
    d = await call(s, "lint_artifacts", {"feature": "w1"})
    check("evidence_images: external → warning naming them", lint(d, "evidence_images: external") and "shot-1.png" in lint(d, "evidence_images")[0]["msg"])
    conv.write_text("rigor: regulated\n"); mc.write_text("```\nevidence_images: commit\n```\n")
    write(root, "w1", "acceptance.md", "# Acceptance\n\n## Round 1 — x\n\n**Result**: PASS\n**Commit**: abc1234\n| AC-002 | FR-1 | manual | 👤 manual | evidence/shot-1.png — user: \"looks right\" | — |\n")
    d = await call(s, "lint_artifacts", {"feature": "w1"})
    check("regulated + commit → only what a manual AC cites: the uncited image is flagged", lint(d, "evidence_images: commit") and "shot-2.png" in lint(d, "evidence_images")[0]["msg"] and "shot-1.png" not in lint(d, "evidence_images")[0]["msg"], json.dumps(d["findings"]))


async def test_close_facts_and_pr_gate(s, root):
    print("\n═══ C18: close facts · ci_before_pr ═══")
    conv = Path(root) / "specs/git-conventions.md"
    head9 = "| ID | Date (UTC) | Kind | Phase | Question | Taken | Alternative not taken | Source | Confirm at |\n|---|---|---|---|---|---|---|---|---|\n"
    write(root, "e1", "spec.md", "# Spec\n\n**Size**: M — x\n"); write(root, "e1", "plan.md", "# Plan\n")
    write(root, "e1", "tasks.md", "# Tasks\n**Implemented-by**: claude\n- [x] T001 t — src/a.py\n")
    write(root, "e1", "bugs.md", "# Bugs\n\n### BUG-001: a\n**Status**: verified\n**Verified-by**: ci:816\n\n### BUG-002: b\n**Status**: claimed\n**Evidence**: output:evidence/x.txt\n")
    write(root, "e1", "decisions.md", "# Decisions\n\n" + head9 + "| D-001 | 2026-12-07 | assumption | Phase 2 | page size? | 50 | 100 | agent:claude | final-review |\n")
    row = "| ID | Severity | Category | `path:line` | Finding | Fix | Task | Fix commit | Verified by |\n|---|---|---|---|---|---|---|---|---|\n| Q1 | MEDIUM | tests | src/a.py:9 | weak assert | — | deferred | | |\n"
    write(root, "e1", "review-final.md", "# Final review\n\n## Round 1 — 2026-12-06 — review:codex · model: gpt-5.5-codex\n\n**Verdict**: NOT READY\n**Reviewed-commit**: abc1234\n\n## Round 2 — 2026-12-07 — review:codex · model: gpt-5.5-codex\n\n**Verdict**: READY-WITH-FOLLOWUPS\n**Reviewed-commit**: abc1235\n" + row)
    write(root, "e1", "close.md", "# Close\n\n## Architecture Decisions\n\nnone met the ADR bar\n")
    d = await call(s, "close_feature", {"feature": "e1"})
    facts = d.get("facts", {})
    check("close_feature returns the facts block", d.get("success") and facts.get("ci") == [] and [r["verdict"] for r in facts["rounds"]] == ["NOT READY", "READY-WITH-FOLLOWUPS"] and facts["rounds"][1]["model"] == "gpt-5.5-codex"
          and facts["bugs_verified_by"] == {"BUG-001": "ci:816"} and facts["claimed_unverified"] == ["BUG-002"] and facts["follow_ups"] == ["Q1 (MEDIUM): weak assert"]
          and facts["unconfirmed_assumptions"] == ["D-001"] and isinstance(facts["health"], int), json.dumps(d))
    check("  facts name the implementing agents (one home for the change record to point at)", facts.get("implemented_by") == ["claude"] and "Implemented by: claude" in d.get("facts_md", ""), json.dumps(facts.get("implemented_by")))
    card = (await call(s, "get_feature_state", {"feature": "e1"}))["phase_card"]
    check("  the close gate on the card matches what close_feature enforces (a claimed bug may close)", "every bug verified" not in card and "no open bug" in card, card)
    check("  and the block as text to paste under ## Facts", "## Facts" in d.get("facts_md", "") and "D-001" in d["facts_md"] and "gpt-5.5-codex" in d["facts_md"] and "BUG-001 ci:816" in d["facts_md"], d.get("facts_md", ""))
    conv.write_text("ci_before_pr: required\n")
    d = await call(s, "close_feature", {"feature": "e1"})
    check("ci_before_pr: required, no ci:<id> on the reviewed commit → close refused", "ci_before_pr" in d.get("error", ""), json.dumps(d))
    rf = Path(root) / "specs/e1/review-final.md"; rf.write_text(rf.read_text() + "\n§5 G3: ci:9001/Build ✅\n")
    d = await call(s, "close_feature", {"feature": "e1"})
    check("  the latest round cites ci:<run> → close ok, the id is in the facts", d.get("success") and d["facts"]["ci"] == ["ci:9001/Build"], json.dumps(d))
    conv.write_text("rigor: regulated\n"); write(root, "e1", "spec.md", "# Spec\n\n**Size**: S — x\n**Security**: none — x\n")
    d = await call(s, "lint_artifacts", {"feature": "e1"})
    check("regulated: a close document without '## Facts' → warning", any("## Facts" in f["msg"] for f in d["findings"]))
    write(root, "e1", "close.md", "# Close\n\n## Facts\n\nx\n\n## Architecture Decisions\n\nnone met the ADR bar\n")
    d = await call(s, "lint_artifacts", {"feature": "e1"})
    check("  with the block → quiet", not any("## Facts" in f["msg"] for f in d["findings"]))


async def test_epic_alignment(s, root):
    print("\n═══ E4 feature defaults · E5 follow-ups · E7 compliance reaches the epic ═══")
    conv = Path(root) / "specs/git-conventions.md"; conv.write_text("epics_dir: specs/epics\nepics_index: off\n")
    ep = Path(root) / "specs/epics/010-mvp"; ep.mkdir(parents=True)
    feats = "# Features\n\n| # | Feature | Spec dir | Size | Depends on | Modules | EACs | Status |\n|---|---|---|---|---|---|---|---|\n| 1 | slice | h1 | M | — | — | EAC-001 | closed |\n"
    (ep / "features.md").write_text(feats)
    (ep / "epic.md").write_text("# Epic: MVP\n\n**Id**: 010-mvp · **Status**: building\n**Goal**: x\n")
    write(root, "h1", "spec.md", "# Spec\n\n**Size**: L — x\n**Epic**: 010-mvp\n"); write(root, "h1", "plan.md", "# Plan\n")
    write(root, "h1", "tasks.md", "# Tasks\n**Implemented-by**: claude\n- [x] T001 t — src/a.py\n"); write(root, "h1", "history.md", "# Process History\n")
    d = await call(s, "lint_artifacts", {"feature": "h1"})
    check("epic without a Feature defaults line (today) → nothing about defaults", not any("Feature defaults" in f["msg"] for f in d["findings"]))
    (ep / "epic.md").write_text("# Epic: MVP\n\n**Id**: 010-mvp · **Status**: building\n**Goal**: x\n**Feature defaults**: size ≤ M · security ≥ medium · history: off\n")
    d = await call(s, "lint_artifacts", {"feature": "h1"}); msgs = " | ".join(f["msg"] for f in d["findings"])
    check("E4: size L above the epic's ceiling M → warning", "Feature defaults" in msgs and "size L" in msgs, msgs)
    st = await call(s, "get_feature_state", {"feature": "h1"})
    check("E4: history follows the epic default (off) when the spec and the project say nothing", st["state"]["history"]["on"] is False and "epic" in st["state"]["history"]["source"], json.dumps(st["state"]["history"]))
    conv.write_text("epics_dir: specs/epics\nepics_index: off\ncompliance: baseline\n")
    write(root, "h1", "spec.md", "# Spec\n\n**Size**: M — x\n**Epic**: 010-mvp\n**Security**: low — x\n")
    d = await call(s, "lint_artifacts", {"feature": "h1"}); msgs = " | ".join(f["msg"] for f in d["findings"])
    check("E4: Security low below the epic's floor medium → warning; size M is fine", "security low" in msgs.lower() and "floor" in msgs and "size M" not in msgs, msgs)
    write(root, "h1", "spec.md", "# Spec\n\n**Size**: M — x\n**Epic**: 010-mvp\n**Security**: medium — x\n")
    write(root, "h1", "tasks.md", "# Tasks\n**Implemented-by**: claude\n- [x] T001 [SEC] t — src/a.py\n")
    d = await call(s, "lint_artifacts", {"feature": "h1"})
    check("  inside the defaults → quiet", not any("Feature defaults" in f["msg"] for f in d["findings"]), json.dumps(d["findings"]))

    row = "| ID | Severity | Category | `path:line` | Finding | Fix | Task | Fix commit | Verified by |\n|---|---|---|---|---|---|---|---|---|\n| Q1 | MEDIUM | tests | src/a.py:9 | weak assert | — | deferred | | |\n"
    write(root, "h1", "review-final.md", "# Final review\n\n## Round 1 — 2026-12-07 — review:codex\n\n**Verdict**: READY-WITH-FOLLOWUPS\n**Reviewed-commit**: abc1234\n" + row)
    d = await call(s, "lint_artifacts", {"feature": "h1"})
    check("E5: an open feature with a deferred finding → not yet asked for a follow-up row", not any("Follow-ups" in f["msg"] for f in d["findings"]))
    write(root, "h1", "close.md", "# Close\n\n## Facts\n\n## Architecture Decisions\nnone\n"); write(root, "h1", "change-record.md", "# CR\n")
    d = await call(s, "lint_artifacts", {"feature": "h1"})
    check("E5: closed with a deferred finding, epic has no ## Follow-ups row from it → warning", any("Follow-ups" in f["msg"] and "h1" in f["msg"] for f in d["findings"]), json.dumps(d["findings"]))
    fu = "\n## Follow-ups\n\n| ID | From feature | Finding | Target |\n|---|---|---|---|\n| FU-001 | h1 | Q1 weak assert | |\n"
    (ep / "features.md").write_text(feats + fu)
    d = await call(s, "lint_artifacts", {"feature": "h1"})
    check("  the row exists → quiet", not any("Follow-ups" in f["msg"] for f in d["findings"]), json.dumps(d["findings"]))
    d = await call(s, "project_status")
    check("project_status: per-epic open follow-ups; a building epic gets no hint", [(e["epic"], e["status"], e["follow_ups_open"]) for e in d["epics"]] == [("010-mvp", "building", ["FU-001"])] and not any("follow-up" in h for h in d["hints"]), json.dumps(d))
    (ep / "epic.md").write_text("# Epic: MVP\n\n**Id**: 010-mvp · **Status**: closed\n**Goal**: x\n")
    d = await call(s, "project_status")
    check("E5: a closed epic with an unresolved follow-up → hint (E6 cannot close)", any("010-mvp" in h and "FU-001" in h for h in d["hints"]), json.dumps(d["hints"]))
    (ep / "features.md").write_text(feats + fu.replace("| Q1 weak assert | |", "| Q1 weak assert | dropped — owner: \"not worth it\" |"))
    d = await call(s, "project_status")
    check("  resolved (target row or dropped) → no hint", not any("FU-001" in h for h in d["hints"]) and d["epics"][0]["follow_ups_open"] == [])
    check("E7: baseline, features.md without a Security column and an empty epic Security table → hints", any("Security column" in h for h in d["hints"]) and any("Security & Privacy" in h for h in d["hints"]), json.dumps(d["hints"]))
    (ep / "features.md").write_text(feats.replace("| EACs | Status |", "| EACs | Security | Status |").replace("|---|---|---|---|---|---|---|---|", "|---|---|---|---|---|---|---|---|---|").replace("| EAC-001 | closed |", "| EAC-001 | medium | closed |"))
    (ep / "epic.md").write_text("# Epic: MVP\n\n**Status**: closed\n\n## Security & Privacy at epic level\n\n| Question | Answer |\n|---|---|\n| New trust boundary | None — because the slice is internal |\n| Personal data | names of users, shown only to their tenant |\n")
    d = await call(s, "project_status")
    check("  with the column and answered rows → quiet", not any("Security" in h for h in d["hints"]), json.dumps(d["hints"]))
    conv.write_text("epics_dir: specs/epics\nepics_index: off\n")
    (ep / "features.md").write_text(feats); (ep / "epic.md").write_text("# Epic\n\n**Status**: building\n")
    d = await call(s, "project_status")
    check("  no compliance → the epic is not asked for security rows", not any("Security" in h for h in d["hints"]))


async def test_constitution_status(s, root):
    print("\n═══ K3 / K9: project_status — principles, rigor key, graduation, the profile's keys ═══")
    conv = Path(root) / "specs/git-conventions.md"; mc = Path(root) / "specs/merge-checklist.md"
    con = Path(root) / "specs/constitution.md"
    d = await call(s, "project_status")
    check("no constitution → constitution_state is null; profile for the default rigor", d["constitution"] == "absent" and d["constitution_state"] is None and d["profile"]["rigor"] == "standard", json.dumps(d))
    con.write_text("# ACME Constitution\n\n## Non-negotiables\n\n1. No secrets in code\n2. Tenants never see each other\n")
    d = await call(s, "project_status"); cs = d["constitution_state"]
    check("a constitution older than the principles → 0 of 12, all named missing, no rigor key", cs["principles"] == 0 and cs["of"] == 12 and len(cs["missing"]) == 12 and cs["missing"][0] == "1 Testing" and cs["rigor_key"] is False, json.dumps(cs))
    check("  hint: amend, asking only what is missing — nothing rewritten", any("amend" in h and "12" in h for h in d["hints"]), json.dumps(d["hints"]))
    tmpl = (Path(__file__).resolve().parent.parent / "src/templates/constitution-template.md").read_text()
    con.write_text(tmpl.replace("### 10. Database & Schema", "### (no database)").replace("[what moves this project from mvp to standard — e.g. first paying user, production data; delete when rigor is not mvp]", "first paying customer"))
    conv.write_text("rigor: mvp\n")
    d = await call(s, "project_status"); cs = d["constitution_state"]
    check("the template's headings count: 11 present, Database missing, rigor key present", cs["principles"] == 11 and cs["missing"] == ["10 Database"] and cs["rigor_key"] is True, json.dumps(cs))
    check("  graduation read from the constitution", cs["graduation"] == "first paying customer", json.dumps(cs))
    check("  no amend hint for one skipped principle with the rigor key present", not any("amend" in h for h in d["hints"]), json.dumps(d["hints"]))
    con.write_text(tmpl)
    d = await call(s, "project_status")
    check("rigor mvp with the Graduation placeholder left → hint to record what graduates it", d["constitution_state"]["graduation"] is None and any("graduat" in h.lower() for h in d["hints"]), json.dumps(d["hints"]))
    want = {
        "mvp": {"acceptance_run": "after-review", "review_max_rounds": 1, "final_review": "fresh", "premerge_findings": "tasks", "test_freeze": "off", "demo_checkpoint": "ui", "evidence_images": "external", "sync_before_review": "merge", "ci_before_pr": "optional"},
        "standard": {"acceptance_run": "after-review", "review_max_rounds": 2, "final_review": "fresh", "premerge_findings": "tasks", "test_freeze": "diff", "demo_checkpoint": "ui", "evidence_images": "external", "sync_before_review": "merge", "ci_before_pr": "required"},
        "regulated": {"acceptance_run": "after-review", "review_max_rounds": 2, "final_review": "other-agent", "premerge_findings": "tasks", "test_freeze": "hash", "demo_checkpoint": "ui", "evidence_images": "commit", "sync_before_review": "merge", "ci_before_pr": "required"},
    }
    for rigor, values in want.items():
        conv.write_text(f"rigor: {rigor}\n")
        d = await call(s, "project_status")
        check(f"profile template for {rigor} = the design's table", d["profile"]["rigor"] == rigor and d["profile"]["template"] == values, json.dumps(d["profile"]))
    check("  regulated: lanes and trigger_paths are part of the set to write; nothing written yet → all unset",
          d["profile"]["also_set"] == ["lanes", "trigger_paths"] and sorted(d["profile"]["unset"]) == sorted(list(want["regulated"]) + ["lanes", "trigger_paths"]), json.dumps(d["profile"]))
    conv.write_text("rigor: regulated\nsync_before_review: merge\nci_before_pr: required\n")
    mc.write_text("```\nacceptance_run: after-review\nreview_max_rounds: 3\nlanes:\n  api: src/** → make test\n```\n")
    d = await call(s, "project_status")
    check("  written keys leave the unset list; a value that differs from the template is reported, not overridden",
          "acceptance_run" not in d["profile"]["unset"] and "lanes" not in d["profile"]["unset"] and "trigger_paths" in d["profile"]["unset"] and d["profile"]["differs"] == {"review_max_rounds": {"written": 3, "template": 2}}, json.dumps(d["profile"]))


async def test_review_fixes(s, root):
    print("\n═══ final review fixes: template blocks, cap with open BF, closed features, lane globs, reopen ═══")
    mc = Path(root) / "specs/merge-checklist.md"; conv = Path(root) / "specs/git-conventions.md"
    tmpl = (Path(__file__).resolve().parent.parent / "src/templates/merge-checklist-template.md").read_text()
    out, on = [], False
    for line in tmpl.splitlines():
        if line.startswith("# lanes:") or line.startswith("# trigger_paths:"):
            on = True
        elif on and not line.startswith("#  "):
            on = False
        out.append(line[2:] if on else line)
    mc.write_text("\n".join(out) + "\n")
    write(root, "u1", "spec.md", "# Spec\n\n**Size**: M — x\n")
    d = await call(s, "get_feature_state", {"feature": "u1"}); k = d["state"]["keys"]
    check("1: the template's lanes / trigger_paths blocks, uncommented as shipped, are read", sorted(k["lanes"]) == ["api", "web"] and sorted(k["trigger_paths"]) == ["migration", "seam", "security", "ui"] and k["invalid"] == [], json.dumps(k))
    mc.write_text("```\nlanes: src/**\ntrigger_paths:\n```\n")
    d = await call(s, "get_feature_state", {"feature": "u1"})
    check("1: a scalar lanes value and an empty block are reported, not dropped", any(b.startswith("lanes:") for b in d["state"]["keys"]["invalid"]) and any(b.startswith("trigger_paths:") for b in d["state"]["keys"]["invalid"]), json.dumps(d["state"]["keys"]["invalid"]))
    mc.write_text("```\nlanes:\n  api: src/api/** → make a\n  - web: web/** → make w\n  lib: libs/** → make l\n```\n")
    d = await call(s, "get_feature_state", {"feature": "u1"}); k = d["state"]["keys"]
    check("1: an unreadable lane line is reported and does not drop the lanes after it", sorted(k["lanes"]) == ["api", "lib"] and any("web" in b for b in k["invalid"]), json.dumps(k))

    git(root, "init", "-q", "-b", "main")
    mc.write_text("```\nlanes:\n  api: src/api, tests/api/**\n  ci: .github/**\n  cs: *.cs\n```\n")
    write(root, "u2", "spec.md", "# Spec\n\n**Size**: M — x\n"); write(root, "u2", "plan.md", "# Plan\n")
    write(root, "u2", "tasks.md", "# Tasks\n**Implemented-by**: claude\n- [x] T001 t — src/api/a.py\n")
    c1 = code_commit(root, "src/api/a.py", "x = 1\n")
    write(root, "u2", "review-final.md", FINAL.format(n=1, v="READY", c=c1))
    lanes = lambda d: d["state"]["final_review"]["stale_lanes"]
    code_commit(root, ".github/workflows/ci.yml", "on: push\n", "ci: x")
    d = await call(s, "get_feature_state", {"feature": "u2"})
    check("4a: a dot-directory glob matches (.github/**)", lanes(d) == ["ci"], json.dumps(lanes(d)))
    write(root, "u2", "review-final.md", FINAL.format(n=1, v="READY", c=head_of(root)))
    code_commit(root, "src/api/deep/b.py", "y = 1\n"); code_commit(root, "tools/gen/Model.cs", "class M {}\n")
    d = await call(s, "get_feature_state", {"feature": "u2"})
    check("4b: a bare directory matches its tree; '*.cs' matches at any depth", lanes(d) == ["api", "cs"], json.dumps(lanes(d)))
    write(root, "u2", "review-final.md", FINAL.format(n=1, v="READY", c=head_of(root)))
    code_commit(root, "README.md", "# r\n", "docs: readme")
    d = await call(s, "get_feature_state", {"feature": "u2"})
    check("4c: a docs file in no lane stales nothing", d["state"]["final_review"]["stale"] is False)
    code_commit(root, "libs/shared.py", "z = 1\n"); 
    d = await call(s, "get_feature_state", {"feature": "u2"})
    check("4c: CODE in no lane stales every lane — the gate does not pass unreviewed code", d["state"]["final_review"]["stale"] is True and lanes(d) == ["api", "ci", "cs"], json.dumps(d["state"]["final_review"]))
    d = await call(s, "advance_phase", {"feature": "u2", "from_phase": 5})
    check("    and 5→6 is blocked", "code changed" in d.get("error", ""), json.dumps(d))

    mc.write_text("```\nacceptance_run: after-review\nreview_max_rounds: 1\npremerge_findings: tasks\n```\n")
    write(root, "u3", "spec.md", "# Spec\n\n**Size**: M — x\n"); write(root, "u3", "plan.md", "# Plan\n")
    write(root, "u3", "tasks.md", "# Tasks\n**Implemented-by**: claude\n- [x] T001 t — src/a.py\n- [ ] BF-001 fix Q1 — src/a.py\n")
    write(root, "u3", "review-final.md", FINAL.format(n=1, v="NOT READY", c=head_of(root)))
    d = await call(s, "get_next_actions", {"feature": "u3"})
    check("2: at the cap with an open BF task (phase 4) the owner decision is still asked first", any(a["action"] == "owner_decision" for a in d["available_actions"]) and "cap 1 reached" in d["phase_card"], json.dumps(d["available_actions"]) + d["phase_card"])
    mc.unlink()

    conv.write_text("rigor: strict\n"); mc.write_text("```\nreview_run: ci\n```\n")
    write(root, "u4", "spec.md", "# Spec\n\n**Size**: S — x\n**Security**: none — x\n"); write(root, "u4", "plan.md", "# Plan\n\n## Current Design\n")
    write(root, "u4", "tasks.md", "# Tasks\n**Implemented-by**: claude\n- [x] T001 t — src/a.py\n")
    write(root, "u4", "review-final.md", "# Final review\n\n## Round 1 — 2026-10-01 — review:codex\n\n**Verdict**: READY\n**Reviewed-commit**: abc1234\nci:123/Unit\n")
    write(root, "u4", "close.md", "# Close\n\n## Architecture Decisions\nnone\n"); write(root, "u4", "change-record.md", "# CR\n")   # no Facts block: closed before the rule
    d = await call(s, "lint_artifacts", {"feature": "u4"})
    check("3: a feature closed before the rule is not failed for a missing final-ci.txt", not any("final-ci.txt" in f["msg"] for f in d["findings"]) and d["success"], json.dumps(d["findings"]))

    conv.write_text("rigor: regulated\n"); mc.write_text("```\nreview_max_rounds: 2\n```\n")
    write(root, "u5", "spec.md", "# Spec\n\n**Size**: S — x\n**Security**: none — x\n"); write(root, "u5", "plan.md", "# Plan\n")
    write(root, "u5", "tasks.md", "# Tasks\n**Implemented-by**: claude\n- [x] T001 t — src/a.py\n")
    write(root, "u5", "close.md", "# Close\n\n## Facts\n\n## Architecture Decisions\nnone\n")
    write(root, "u5", "review-archive.md", "# archive\n" + FINAL.format(n=1, v="NOT READY", c="aaa1111"))
    write(root, "u5", "review-final.md", "# Final review\n" + FINAL.format(n=2, v="READY", c="bbb2222") + FINAL.format(n=3, v="READY", c=head_of(root)))
    st = await call(s, "get_feature_state", {"feature": "u5"})
    check("5: after a close the cap counts the reopen's rounds only (round 3 = 1, not 3)", st["state"]["final_review"]["code_rounds"] == 1 and not st["state"]["final_review"]["cap_decision_missing"], json.dumps(st["state"]["final_review"]))


async def test_single_source(s, root):
    print("\n═══ one source of truth: a key lives in one file; facts are pasted once; regulated finding rows ═══")
    mc = Path(root) / "specs/merge-checklist.md"; conv = Path(root) / "specs/git-conventions.md"
    write(root, "o1", "spec.md", "# Spec\n\n**Size**: M — x\n"); write(root, "o1", "plan.md", "# Plan\n")
    write(root, "o1", "tasks.md", "# Tasks\n**Implemented-by**: claude\n- [x] T001 t — src/a.py\n- [x] BF-001 fix Q1 — src/a.py\n")
    conv.write_text("rigor: standard\nacceptance_run: after-review\n"); mc.write_text("```\nci_before_pr: required\nrigor: mvp\n```\n")
    d = await call(s, "get_feature_state", {"feature": "o1"}); k = d["state"]["keys"]
    check("a key written in the other file is not applied", k["acceptance_run"] == "before-review" and k["ci_before_pr"] == "optional" and d["state"]["rigor"]["level"] == "standard", json.dumps(k))
    d = await call(s, "lint_artifacts", {"feature": "o1"}); msgs = " | ".join(f["msg"] for f in d["findings"])
    check("  and lint names the file that owns each one", "acceptance_run" in msgs and "specs/merge-checklist.md" in msgs and "ci_before_pr" in msgs and "rigor" in msgs and "specs/git-conventions.md" in msgs, msgs)
    conv.write_text("rigor: standard\n"); mc.write_text("```\npremerge_findings: tasks\n```\n")
    row = "| ID | Severity | Category | `path:line` | Finding | Fix | Task | Fix commit | Verified by |\n|---|---|---|---|---|---|---|---|---|\n| Q1 | HIGH | security | src/a.py:3 | tenant id unchecked | check it | BF-001 | | |\n"
    write(root, "o1", "review-final.md", "# Final review\n" + FINAL.format(n=1, v="NOT READY", c="abc1234") + row + FINAL.format(n=2, v="READY", c="abc1235"))
    d = await call(s, "lint_artifacts", {"feature": "o1"}); f = [f for f in d["findings"] if "fix commit" in f["msg"]]
    check("a fixed finding without fix commit + Verified by: standard → warning", f and f[0]["severity"] == "warning")
    conv.write_text("rigor: regulated\n"); write(root, "o1", "spec.md", "# Spec\n\n**Size**: M — x\n**Security**: none — x\n"); write(root, "o1", "history.md", "# Process History\n")
    d = await call(s, "lint_artifacts", {"feature": "o1"}); f = [f for f in d["findings"] if "fix commit" in f["msg"]]
    check("  regulated → error: the change record of a finding must be complete", f and f[0]["severity"] == "error")
    write(root, "o1", "close.md", "# Close\n\n## Facts\n\n## Architecture Decisions\nnone\n"); write(root, "o1", "change-record.md", "# CR\n")
    rf = Path(root) / "specs/o1/review-final.md"; rf.write_text(rf.read_text() + row.replace("| BF-001 | | |", "| BF-001 | 9f8e7d6 | review:codex |"))
    d = await call(s, "close_feature", {"feature": "o1"})
    check("facts_md carries no second copy of the health figure (close.md's header has it)", d.get("success") and "Health" not in d["facts_md"] and isinstance(d["facts"]["health"], int), json.dumps(d)[:400])
    tm = Path(__file__).resolve().parent.parent / "src/templates"
    check("templates: the Facts block lives in close.md — under rigor regulated in the change record, which says so", "## Facts" in (tm / "close-template.md").read_text() and "rigor regulated only" in (tm / "change-record-template.md").read_text().split("## Facts", 1)[1][:60] and "close.md" in (tm / "change-record-template.md").read_text())
    check("templates: the constitution does not restate rigor or branch settings", "Rigor: [mvp" not in (tm / "constitution-template.md").read_text() and "merge style**" not in (tm / "constitution-template.md").read_text())


async def test_demo_walk_e2e(s, root):
    print("\n═══ demo_walk: e2e — an e2e run of the slice may stand in for the human walk ═══")
    mc = Path(root) / "specs/merge-checklist.md"
    head9 = "| ID | Date (UTC) | Kind | Phase | Question | Taken | Alternative not taken | Source | Confirm at |\n|---|---|---|---|---|---|---|---|---|\n"
    write(root, "dw", "spec.md", "# Spec\n\n**Size**: M — x\n\n- **AC-001** (FR-001) Given a, When b, Then c — Verify: component\n")
    write(root, "dw", "tasks.md", "# Tasks\n**Implemented-by**: claude\n- [x] T001 [TEST] [AC-001] grid — web/src/grid.spec.ts\n- [x] T002 [DEMO] show the running grid — web/src/grid.ts\n")
    write(root, "dw", "decisions.md", "# Decisions\n\n" + head9 + "| D-001 | 2026-12-08 | assumption | Phase 2 | sort order? | name | date | agent:claude | demo |\n")
    demo = lambda d: [f for f in d["findings"] if "[DEMO]" in f["msg"] or "demo_walk" in f["msg"]]
    mc.write_text("```\ndemo_checkpoint: ui\n```\n")
    st = await call(s, "get_feature_state", {"feature": "dw"}); d = await call(s, "lint_artifacts", {"feature": "dw"})
    check("demo_walk absent → human: a done [DEMO] with an assumption waiting for the demo warns (as before)", st["state"]["keys"]["demo_walk"] == "human" and any("D-001" in f["msg"] for f in demo(d)), json.dumps(demo(d)))
    mc.write_text("```\ndemo_checkpoint: ui\ndemo_walk: e2e\n```\n")
    d = await call(s, "lint_artifacts", {"feature": "dw"})
    check("demo_walk: e2e without an acceptance_e2e command → warning: nothing can run the walk", any("acceptance_e2e" in f["msg"] for f in demo(d)), json.dumps(demo(d)))
    mc.write_text("```\ndemo_checkpoint: ui\ndemo_walk: e2e\nacceptance_e2e: npx playwright test {specs}\n```\n")
    d = await call(s, "lint_artifacts", {"feature": "dw"}); msgs = " | ".join(f["msg"] for f in demo(d))
    check("  [DEMO] done without the run's evidence file → warning", "T002-demo-e2e.txt" in msgs, msgs)
    check("  the assumption marked 'demo' is not asked of a machine: lint says it waits for the final review", "D-001" in msgs and "final-review" in msgs, msgs)
    ev = Path(root) / "specs/dw/evidence"; ev.mkdir(); (ev / "T002-demo-e2e.txt").write_text("npx playwright test e2e/grid.spec.ts\n2026-12-08T10:00:00Z\nRESULT: FAIL\n")
    d = await call(s, "lint_artifacts", {"feature": "dw"})
    check("  a failing run is not a walk", any("RESULT: PASS" in f["msg"] for f in demo(d)), json.dumps(demo(d)))
    (ev / "T002-demo-e2e.txt").write_text("npx playwright test e2e/grid.spec.ts\n2026-12-08T10:00:00Z\nRESULT: PASS\n1 passed\n")
    write(root, "dw", "decisions.md", "# Decisions\n\n" + head9 + "| D-001 | 2026-12-08 | assumption | Phase 2 | sort order? | name | date | agent:claude | final-review |\n")
    d = await call(s, "lint_artifacts", {"feature": "dw"}); st = await call(s, "get_feature_state", {"feature": "dw"})
    check("  passing run recorded, assumption moved to the final review → quiet; it stays unconfirmed in the state", not demo(d) and st["state"]["assumptions"]["final-review"] == ["D-001"], json.dumps(demo(d)))
    check("  phase card shows the key", "demo_walk e2e" in st["phase_card"])


async def test_delivery(s, root):
    print("\n═══ delivery: pipeline, base branch, deployment and e2e are answered once, at the constitution ═══")
    mc = Path(root) / "specs/merge-checklist.md"; conv = Path(root) / "specs/git-conventions.md"
    d = await call(s, "project_status")
    check("no constitution → delivery reported, no hint yet", d["delivery"]["unanswered"] == ["pipeline", "base branch", "deployment", "e2e"] and not any("delivery" in h for h in d["hints"]), json.dumps(d["delivery"]))
    (Path(root) / "specs/constitution.md").write_text((Path(__file__).resolve().parent.parent / "src/templates/constitution-template.md").read_text())
    conv.write_text("rigor: standard\n")
    d = await call(s, "project_status")
    check("constitution without the delivery answers → hint naming what is unanswered", any("delivery" in h and "pipeline" in h and "e2e" in h for h in d["hints"]), json.dumps(d["hints"]))
    conv.write_text("rigor: standard\nbranch_source: develop\ndeploy: on-merge\nenvironments: dev, staging, prod\n")
    mc.write_text("```\nreview_run: ci\ne2e_env: preview\nrun_local: docker compose up -d --wait   # the stack\nacceptance_e2e: npx playwright test {specs}\n```\n")
    d = await call(s, "project_status"); dl = d["delivery"]
    check("answered: values reported from their one file each", dl == {"pipeline": "ci", "base_branch": "develop", "deploy": "on-merge", "environments": True, "e2e_env": "preview", "e2e_command": True, "run_local": True, "unanswered": []} and not any("delivery" in h for h in d["hints"]), json.dumps(dl))
    st = await call(s, "get_feature_state", {"feature": "nope"})
    write(root, "dv", "spec.md", "# Spec\n\n**Size**: M — x\n\n- **AC-001** (FR-001) Given a, When b, Then c — Verify: e2e (needs the login redirect)\n")
    st = await call(s, "get_feature_state", {"feature": "dv"}); k = st["state"]["keys"]
    check("keys: e2e_env, run_local (whole command), deploy", k["e2e_env"] == "preview" and k["run_local"] == "docker compose up -d --wait" and k["deploy"] == "on-merge" and "run_local set" in st["phase_card"], json.dumps(k))
    e2e = lambda d: [f for f in d["findings"] if "e2e" in f["msg"] and "AC-001" in f["msg"]]
    d = await call(s, "lint_artifacts", {"feature": "dv"})
    check("an e2e AC with an e2e command configured → quiet", not e2e(d), json.dumps(d["findings"]))
    mc.write_text("```\nreview_run: ci\n```\n")
    d = await call(s, "lint_artifacts", {"feature": "dv"})
    check("an e2e AC but no acceptance_e2e command → warning: nothing can run it", e2e(d) and "acceptance_e2e" in e2e(d)[0]["msg"], json.dumps(d["findings"]))
    mc.write_text("```\ne2e_env: none\n```\n")
    d = await call(s, "lint_artifacts", {"feature": "dv"})
    check("e2e_env: none + an e2e AC → warning: use a lower level or manual", e2e(d) and "e2e_env: none" in e2e(d)[0]["msg"], json.dumps(d["findings"]))
    d = await call(s, "project_status")
    check("e2e_env: none is an answer (a library, a CLI): e2e not listed as unanswered", "e2e" not in d["delivery"]["unanswered"], json.dumps(d["delivery"]))
    mc.write_text("```\ne2e_env: cloud\n```\n"); conv.write_text("deploy: sometimes\n")
    d = await call(s, "lint_artifacts", {"feature": "dv"}); msgs = " | ".join(f["msg"] for f in d["findings"])
    check("unknown e2e_env / deploy values → lint warnings", "e2e_env: cloud" in msgs and "deploy: sometimes" in msgs, msgs)


def _on_branch(root, branch, commits, base="main"):
    """Create `branch` from `base` with one commit per (message, {path: text})."""
    git(root, "checkout", "-q", "-b", branch, base)
    for msg, files in commits:
        for path, text in files.items():
            p = Path(root) / path; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text)
        git(root, "add", "-A"); git(root, "commit", "-q", "-m", msg)


def _added(root, paths):
    return sum(len((Path(root) / p).read_text().splitlines()) for p in paths)


async def test_loop_report(s, root):
    print("\n═══ loop report: figures per closed feature, sources, the close facts line ═══")
    git(root, "init", "-q", "-b", "main")
    conv = "branch_source: main\nadr_dir: docs/adr\nchangelog: CHANGELOG.md\n"
    (Path(root) / "specs/git-conventions.md").write_text(conv)
    (Path(root) / "README.md").write_text("x\n")
    git(root, "add", "-A"); git(root, "commit", "-q", "-m", "base")
    close = "# Close\n\n## Architecture Decisions\n\nnone met the ADR bar\n"
    rounds = FINAL.format(n=1, v="NOT READY", c="aaaaaaa") + FINAL.format(n=2, v="READY", c="bbbbbbb")
    f1 = {
        "spec": {"specs/f1/spec.md": "# Spec\n\n**Size**: S — x\n", "specs/f1/plan.md": "# Plan\n",
                 "specs/f1/tasks.md": "# Tasks\n\n- [x] T001 [TEST] [AC-001] t — checks/probe_a.py\n- [x] T002 code — src/a.py\n"},
        "code": {"src/a.py": "a = 1\nb = 2\nc = 3\n", "checks/probe_a.py": "assert a\nassert b\n", "tests/test_b.py": "x\n",
                 "docs/adr/0001-x.md": "# ADR\n", "AGENTS.md": "agents\n", "CHANGELOG.md": "- f1\n", "docs/notes.md": "not workflow documentation\n"},
    }
    _on_branch(root, "feat/f1", [
        ("spec(phase-1-3): f1 spec, plan, tasks", f1["spec"]),
        ("spec(review): f1 review findings", {"specs/f1/plan.md": "# Plan\n\nreviewed\n"}),
        ("feat: f1 Phase 1 - the code", f1["code"]),
        ("spec(review): f1 final review (verdict: NOT READY)", {"specs/f1/review-final.md": "# Final review\n" + FINAL.format(n=1, v="NOT READY", c="aaaaaaa")}),
        ("spec(phase-5): f1 bug log", {"specs/f1/bugs.md": "# Bugs\n\n### BUG-001: a\n- **Status**: verified\n- **Verified-by**: ci:1\n"}),
        ("fix: f1 BF-001 - the fix", {"src/a.py": "a = 1\nb = 2\nc = 3\nd = 4\n"}),
        ("chore: f1 sync with main", {"src/sync.txt": "s\n"}),
        ("spec(review): f1 final review (verdict: READY)", {"specs/f1/review-final.md": "# Final review\n" + rounds}),
        ("spec(phase-5): f1 the owner confirms D-001", {"specs/f1/decisions.md": "# Decisions\n"}),
        ("spec(phase-5): f1 acceptance round 1 (PASS 1/1)", {"specs/f1/acceptance.md": "# Acceptance\n\n## Round 1 — x\n\n**Result**: PASS\n**Commit**: bbbbbbb\n"}),
        ("spec(phase-6): f1 close (health: 100%)", {"specs/f1/close.md": close}),
    ])
    f1_paper = sorted(str(p.relative_to(root)) for p in (Path(root) / "specs/f1").rglob("*") if p.is_file())
    git(root, "checkout", "-q", "main")
    git(root, "merge", "-q", "--no-ff", "feat/f1", "-m", "Merge pull request #1 from someone/feat/f1")
    merge1 = head_of(root)
    code_commit(root, "src/other.py", "o\n", "chore: f9 sync with feat/f1, not a commit of f1")
    code_commit(root, "specs/f1/notes.md", "a later note\n", "docs: a note on f1 after the merge")

    # f2: squash-merged; its close facts carry the commits line written by close_feature
    _on_branch(root, "feat/f2", [
        ("spec(phase-1-3): f2 spec, plan, tasks", {"specs/f2/spec.md": "# Spec\n\n**Size**: M — x\n**Security**: none — a test fixture\n", "specs/f2/plan.md": "# Plan\n",
                                                   "specs/f2/tasks.md": "# Tasks\n\n- [x] T001 code — src/f2.py\n"}),
        ("feat: f2 Phase 1 - code", {"src/f2.py": "f2\n"}),
        ("fix: f2 BF-001 - fix", {"src/f2.py": "f2\nfixed\n"}),
    ])
    head2 = head_of(root)
    write(root, "f2", "review-final.md", "# Final review\n" + FINAL.format(n=1, v="READY", c=head2))
    git(root, "add", "-A"); git(root, "commit", "-q", "-m", "spec(review): f2 final review (verdict: READY)")
    (Path(root) / "specs/git-conventions.md").write_text(conv + "rigor: regulated\n")   # the facts live in the change record
    d = await call(s, "advance_phase", {"feature": "f2", "from_phase": 5})
    (Path(root) / "specs/git-conventions.md").write_text(conv)
    draft = d.get("change_record_md", "")
    check("AC-003 rigor regulated: the change-record draft of advance_phase(5 → 6) carries the commits-by-kind line in its facts",
          "- Commits by kind: design 1 · pre-implement review 0 · implement 1 · final review 1 · fix 1" in draft, json.dumps(d)[:600])
    write(root, "f2", "close.md", close)
    d = await call(s, "close_feature", {"feature": "f2"})
    fm = d.get("facts_md", "")
    check("AC-003 close_feature: the facts carry the feature's commits by kind, before the close commit",
          d.get("success") and "- Commits by kind: design 1 · pre-implement review 0 · implement 1 · final review 1 · fix 1 · bug log 0 · acceptance 0 · close 0 · ruling 0 · other 0 (before the close commit)" in fm, json.dumps(d)[:800])
    check("AC-003   the line sits inside the facts block, before the gate's line", fm.index("Commits by kind") < fm.index("- Gate: passed") if "Commits by kind" in fm and "- Gate: passed" in fm else False, fm)
    write(root, "f2", "close.md", "# Close\n\n" + fm + "\n## Architecture Decisions\n\nnone met the ADR bar\n")
    git(root, "add", "-A"); git(root, "commit", "-q", "-m", "spec(phase-6): f2 close (health: 100%)")
    git(root, "checkout", "-q", "main")
    git(root, "merge", "-q", "--squash", "feat/f2"); git(root, "commit", "-q", "-m", "Merged PR 2: a title that names no folder")
    squash2 = head_of(root)

    # f3: squash-merged, close facts without the line · f5: the line only in change-record.md
    for f, record in (("f3", None), ("f5", "# Change Record\n\n## Facts\n\n- Commits by kind: design 1 · pre-implement review 0 · implement 3 · final review 2 · fix 1 · bug log 0 · acceptance 1 · close 0 · ruling 0 · other 0 (before the close commit)\n")):
        files = {f"specs/{f}/spec.md": "# Spec\n\n**Size**: S — x\n", f"specs/{f}/close.md": close, f"src/{f}.py": "x\n"}
        if record:
            files[f"specs/{f}/change-record.md"] = record
        _on_branch(root, f"feat/{f}", [(f"spec(phase-1-3): {f} spec", {k: v for k, v in files.items() if k.endswith("spec.md")}),
                                       (f"feat: {f} - code", files)])
        git(root, "checkout", "-q", "main"); git(root, "merge", "-q", "--squash", f"feat/{f}"); git(root, "commit", "-q", "-m", "feat: f3 the work (#3)" if f == "f3" else f"Merged PR: {f.upper()} work")
    code_commit(root, "src/f5_later.py", "n\n", "chore: f5 a follow-up after the merge")

    before = subprocess.run(["git", "status", "--porcelain"], cwd=root, capture_output=True, text=True).stdout
    d = await call(s, "loop_report")
    after = subprocess.run(["git", "status", "--porcelain"], cwd=root, capture_output=True, text=True).stdout
    feats = {x["feature"]: x for x in d.get("features", [])}
    check("AC-001 called without a feature: every closed feature is listed, nothing else", sorted(feats) == ["f1", "f2", "f3", "f5"], json.dumps(d)[:800])
    r1 = feats.get("f1", {})
    check("AC-001 f1: final-review rounds (all and those that reviewed code), acceptance rounds and bugs from the files",
          r1.get("rounds") == {"final_review": 2, "reviewed_code": 2, "acceptance": 1, "source": "files"} and r1.get("bugs") == {"count": 1, "source": "files"}, json.dumps(r1))
    check("AC-001 f1: commits by kind from git; a commit naming f1 after its first word is not f1's",
          r1.get("commits", {}).get("by_kind") == {"design": 1, "pre-implement review": 1, "implement": 1, "final review": 2, "fix": 1, "bug log": 1, "acceptance": 1, "close": 1, "ruling": 1, "other": 1}
          and r1["commits"].get("total") == 11 and r1["commits"].get("source") == "git", json.dumps(r1.get("commits")))
    lines = r1.get("lines", {}).get("by_class", {})
    want = {"paperwork": {"files": len(f1_paper), "added": _added(root, f1_paper), "removed": 0},
            "documentation": {"files": 3, "added": 3, "removed": 0},
            "test": {"files": 2, "added": 3, "removed": 0},
            "product": {"files": 3, "added": 6, "removed": 0}}
    check("AC-001 f1: lines by class — paperwork, workflow documentation (ADR, agents file, changelog), test (by [TEST] task and by name), product (docs/notes.md included)",
          lines == want, json.dumps(lines) + " want " + json.dumps(want))
    check("AC-001 f1: the paperwork-to-product ratio", r1.get("lines", {}).get("paperwork_to_product") == round(want["paperwork"]["added"] / 6, 2), json.dumps(r1.get("lines")))
    tot, fl = d.get("totals", {}), list(feats.values())
    kinds = ["design", "pre-implement review", "implement", "final review", "fix", "bug log", "acceptance", "close", "ruling", "other"]
    classes = {c: {k: sum(x["lines"]["by_class"][c][k] for x in fl if "by_class" in x.get("lines", {})) for k in ("files", "added", "removed")}
               for c in ("paperwork", "documentation", "test", "product")}
    check("AC-001 totals across the listed features: rounds, bugs and how many features each sum counts",
          tot.get("features") == 4 and tot.get("counted") == {"commits": 4, "lines": 4} and tot.get("final_review_rounds") == 3
          and tot.get("reviewed_code_rounds") == 3 and tot.get("acceptance_rounds") == 1 and tot.get("bugs") == 1, json.dumps(tot))
    check("AC-001 totals: commits by kind are the sum over the features that have them",
          tot.get("commits") == {k: sum(x["commits"]["by_kind"][k] for x in fl if "by_kind" in x.get("commits", {})) for k in kinds}
          and tot.get("commits", {}).get("design") == 4 and tot["commits"].get("implement") == 6, json.dumps(tot.get("commits")))
    check("AC-001 totals: lines by class are the sum over the features, and the ratio is paperwork over product",
          tot.get("lines") == classes and classes["product"]["added"] == 10
          and tot.get("paperwork_to_product") == round(classes["paperwork"]["added"] / 10, 2), json.dumps(tot.get("lines")) + " want " + json.dumps(classes))
    check("AC-001 the report changes no file of the project", before == after == "", repr(after))
    check("AC-002 f1's lines come from its merge commit, f2's from its squash commit, and the source says which",
          r1.get("lines", {}).get("source") == f"merge commit {merge1}" and feats.get("f2", {}).get("lines", {}).get("source") == f"squash commit {squash2}",
          json.dumps([r1.get("lines", {}).get("source"), feats.get("f2", {}).get("lines", {}).get("source"), merge1, squash2]))
    check("AC-002 a later commit that edits another file of the folder is no landing", "," not in (r1.get("lines", {}).get("source") or ","), r1.get("lines", {}).get("source"))
    check("AC-002 the squash commit is not counted as a commit of the feature", feats.get("f2", {}).get("commits", {}).get("total") == 5, json.dumps(feats.get("f2", {}).get("commits")))
    c3 = feats.get("f3", {}).get("commits", {})
    check("AC-002 a squash commit whose subject names the feature is not counted either",
          c3.get("total") == 2 and c3.get("by_kind", {}).get("implement") == 1 and c3.get("source") == "git", json.dumps(c3))
    check("AC-002 a squash commit that adds the spec and the close document is labelled squash",
          (feats.get("f3", {}).get("lines", {}).get("source") or "").startswith("squash commit "), json.dumps(feats.get("f3", {}).get("lines")))
    c5 = feats.get("f5", {}).get("commits", {})
    check("AC-004 a squash landing whose close facts count more than git still finds: the facts win",
          c5.get("source") == "close facts (before the close commit)" and c5.get("total") == 8, json.dumps(c5))

    for f in ("f2", "f3", "f5"):
        git(root, "branch", "-q", "-D", f"feat/{f}")
    d = await call(s, "loop_report")
    feats = {x["feature"]: x for x in d.get("features", [])}
    c2, c3, c5 = (feats.get(f, {}).get("commits", {}) for f in ("f2", "f3", "f5"))
    check("AC-004 branch deleted, close facts with the line: commits read from them, the source says so",
          c2.get("source") == "close facts (before the close commit)" and c2.get("total") == 4 and c2.get("by_kind", {}).get("fix") == 1, json.dumps(c2))
    check("AC-004 the line kept in change-record.md is read too", c5.get("source") == "close facts (before the close commit)" and c5.get("total") == 8, json.dumps(c5))
    check("AC-004 branch deleted, no line: listed with 'branch gone'", c3 == {"missing": "branch gone"}, json.dumps(c3))
    r3 = feats.get("f3", {})
    check("AC-004 its rounds, bugs and lines are still reported", r3.get("rounds", {}).get("source") == "files" and r3.get("bugs", {}).get("count") == 0
          and r3.get("lines", {}).get("by_class", {}).get("product", {}).get("added") == 1, json.dumps(r3))

    # f1 reopened: a second cycle on the reopen branch, landed by a second merge commit
    bug = "### BUG-00{n}: a\n- **Status**: verified\n- **Verified-by**: ci:1\n"
    acc = "## Round {n} — x\n\n**Result**: PASS\n**Commit**: {c}\n"
    _on_branch(root, "feat/f1-bugfixing", [
        ("spec(phase-5): f1 bug log (BUG-002)", {"specs/f1/bugs-archive.md": "# Bugs (archive)\n\n" + bug.format(n=1), "specs/f1/bugs.md": "# Bugs\n\n" + bug.format(n=2)}),
        ("fix: f1 BF-002 - the second fix", {"src/a.py": "a = 1\nb = 2\nc = 3\nd = 4\ne = 5\n"}),
        ("spec(review): f1 final review, the reopen (verdict: READY)", {"specs/f1/review-final.md": "# Final review\n" + rounds + FINAL.format(n=3, v="READY", c="ccccccc")}),
        ("spec(phase-5): f1 acceptance round 2 (PASS 1/1)", {"specs/f1/acceptance-archive.md": "# Acceptance (archive)\n\n" + acc.format(n=1, c="bbbbbbb"),
                                                             "specs/f1/acceptance.md": "# Acceptance\n\n" + acc.format(n=2, c="ccccccc")}),
        ("spec(phase-6): f1 close after the reopen (health: 100%)", {"specs/f1/close.md": "# Close\n\n## Facts\n\n- Gate: passed 2026-10-26T10:00:00Z at bbbbbbb\n- Gate: passed 2026-10-27T10:00:00Z at ccccccc\n\n## Architecture Decisions\n\nnone met the ADR bar\n"}),
    ])
    git(root, "checkout", "-q", "main")
    git(root, "merge", "-q", "--no-ff", "feat/f1-bugfixing", "-m", "Merge pull request #9 from someone/feat/f1-bugfixing")
    merge9 = head_of(root)
    d = await call(s, "loop_report", {"feature": "f1"})
    r1 = (d.get("features") or [{}])[0]
    check("a reopened feature: the report says how many closes it had", r1.get("closes") == 2, json.dumps(r1)[:300])
    check("a reopened feature: every cycle's review rounds count, also those before a passing round; archived acceptance rounds and bugs count",
          r1.get("rounds") == {"final_review": 3, "reviewed_code": 3, "acceptance": 2, "source": "files"} and r1.get("bugs", {}).get("count") == 2, json.dumps([r1.get("rounds"), r1.get("bugs")]))
    check("a reopened feature: both cycles' commits are counted",
          r1.get("commits", {}).get("total") == 16 and r1["commits"].get("by_kind", {}).get("fix") == 2 and r1["commits"]["by_kind"].get("close") == 2, json.dumps(r1.get("commits")))
    src = r1.get("lines", {}).get("source") or ""
    check("a reopened feature: the commit that changed its close document is a second landing, and both landings' lines count",
          sorted(src.split(", ")) == sorted([f"merge commit {merge1}", f"merge commit {merge9}"])
          and r1["lines"]["by_class"]["product"] == {"files": 4, "added": 7, "removed": 0}, json.dumps(r1.get("lines")))

    _on_branch(root, "feat/f4", [("spec(phase-1-3): f4 spec", {"specs/f4/spec.md": "# Spec\n\n**Size**: S — x\n"}),
                                 ("spec(phase-6): f4 close", {"specs/f4/close.md": close, "src/f4.py": "a\nb\n"})])
    d = await call(s, "loop_report", {"feature": "f4"})
    r4 = (d.get("features") or [{}])[0]
    check("AC-002 a closed feature never merged: lines from its branch against the merge base",
          r4.get("lines", {}).get("source") == "branch feat/f4, not merged" and r4["lines"]["by_class"]["product"]["added"] == 2, json.dumps(r4))
    d = await call(s, "loop_report", {"feature": "nope"})
    check("a feature that does not exist → the not-found error", "not found" in d.get("error", ""), json.dumps(d))


async def test_derived_views(s, root):
    print("\n═══ derived, not hand-kept: epic progress; a bugs.md without a Summary table ═══")
    (Path(root) / "specs/git-conventions.md").write_text("epics_dir: specs/epics\nepics_index: off\n")
    ep = Path(root) / "specs/epics/020-x"; ep.mkdir(parents=True)
    (ep / "epic.md").write_text("# Epic\n\n**Status**: building\n")
    (ep / "features.md").write_text("# Features\n\n| # | Feature | Spec dir | Size | Depends on | Modules | EACs | Status |\n|---|---|---|---|---|---|---|---|\n| 1 | slice | dv1 | M | — | — | EAC-001 | planned |\n| 2 | next | dv2 | M | #1 | — | EAC-001 | planned |\n| 3 | later | — | S | #2 | — | EAC-002 | planned |\n| 4 | cut | — | S | — | — | EAC-002 | dropped |\n")
    write(root, "dv1", "spec.md", "# Spec\n\n**Size**: S — x\n**Epic**: 020-x\n"); write(root, "dv1", "plan.md", "# Plan\n"); write(root, "dv1", "tasks.md", "# Tasks\n- [x] T001 a — src/a.py\n"); write(root, "dv1", "close.md", "# Close\n")
    write(root, "dv2", "spec.md", "# Spec\n\n**Size**: S — x\n**Epic**: 020-x\n")
    d = await call(s, "project_status")
    e = d["epics"][0]
    check("epic progress is derived from the feature folders, whatever the hand-kept Status cells say", e["features"] == {"rows": 4, "closed": 1, "in_progress": 1, "planned": 1, "dropped": 1}, json.dumps(e))
    write(root, "bg", "spec.md", "# Spec\n\n**Size**: S — x\n")
    tmpl = (Path(__file__).resolve().parent.parent / "src/templates/bugs-template.md").read_text()
    check("the bugs template has no Summary table, counters or file-level status", "## Summary" not in tmpl and "Total Bugs" not in tmpl and "**Status**: Open" not in tmpl)
    write(root, "bg", "bugs.md", "# Bug Report: x\n\n## Bug Log\n\n### BUG-001: a\n- **Status**: verified\n- **Verified-by**: ci:7\n\n### BUG-002: b\n- **Status**: open\n")
    d = await call(s, "lint_artifacts", {"feature": "bg"}); st = await call(s, "get_feature_state", {"feature": "bg"})
    check("a bugs.md without the table lints clean and is counted from its entries", not [f for f in d["findings"] if f["file"] == "bugs.md"] and st["state"]["bugs"]["total"] == 2 and st["state"]["bugs"]["open"] == 1 and st["state"]["bugs"]["verified"] == 1, json.dumps(d["findings"]))
    write(root, "bg", "bugs.md", "# Bug Report: x\n\n### BUG-001: a\n- **Status**: verified\n\n### BUG-002: b\n- **Status**: claimed\n")
    d = await call(s, "lint_artifacts", {"feature": "bg"}); msgs = " | ".join(f["msg"] for f in d["findings"])
    check("the per-bug evidence rules are unchanged: verified needs Verified-by (error), claimed needs Evidence", "BUG-001: verified without Verified-by" in msgs and "BUG-002: claimed without Evidence" in msgs and not d["success"], msgs)


async def test_waivers(s, root):
    print("\n═══ waivers: one rule lifted for one feature, never silently ═══")
    head9 = "| ID | Date (UTC) | Kind | Phase | Question | Taken | Alternative not taken | Source | Confirm at |\n|---|---|---|---|---|---|---|---|---|\n"
    waiver = lambda n, taken: f'| D-{n:03d} | 2026-12-19 | waiver | Phase 6 | the rule cannot be met truthfully | {taken} | do the work | user (2026-12-19): "i allowe so close reopen" | — |\n'
    (Path(root) / "specs/git-conventions.md").write_text("rigor: regulated\n")
    (Path(root) / "specs/merge-checklist.md").write_text("```\ntest_author: fresh\ntrigger_paths:\n  seam: src/clients/**\n```\n")
    git(root, "init", "-q", "-b", "main")
    code_commit(root, "README.md", "x\n", "base")
    git(root, "checkout", "-q", "-b", "feat/w1")
    write(root, "w1", "spec.md", "# Spec\n\n**Size**: S — x\n**Security**: none — x\n")
    write(root, "w1", "plan.md", "# Plan\n- src/clients/erp.py · keys/dev.txt\n")
    write(root, "w1", "tasks.md", "# Tasks\n**Implemented-by**: claude\n**Tests-by**: claude\n- [x] T001 [TEST] [SEC] erp client refuses an unsigned call — tests/test_erp.py\n- [x] T002 erp client — src/clients/erp.py\n")
    write(root, "w1", "evidence/feature-red.txt", "RESULT: FAIL\n1 failed, 0 passed\n"); write(root, "w1", "evidence/feature-green.txt", "RESULT: PASS\n1 passed\n")
    (Path(root) / "src/clients").mkdir(parents=True); (Path(root) / "src/clients/erp.py").write_text("x = 1\n")
    (Path(root) / "keys").mkdir(); (Path(root) / "keys/dev.txt").write_text("-----BEGIN RSA PRIVATE KEY-----\n")
    git(root, "add", "-A"); git(root, "commit", "-q", "-m", "feat: w1")
    scan = lambda d: {f["check"]: f for f in d["findings"]}
    d = await call(s, "diff_scan", {"feature": "w1", "base": "main"}); m = scan(d)
    check("AC-001 regulated: missed-trigger and private-key are errors", m.get("missed-trigger", {}).get("severity") == "error" and m.get("private-key", {}).get("severity") == "error", json.dumps(d["findings"]))
    write(root, "w1", "decisions.md", "# Decisions\n\n" + head9 + waiver(1, "rule: missed-trigger") + waiver(2, "rule: private-key"))
    d = await call(s, "diff_scan", {"feature": "w1", "base": "main"}); m = scan(d)
    check("AC-001 a missed-trigger waiver makes it a warning naming D-001", m.get("missed-trigger", {}).get("severity") == "warning" and m["missed-trigger"].get("waived_by") == "D-001", json.dumps(d["findings"]))
    check("AC-001   a private-key waiver lifts nothing", m.get("private-key", {}).get("severity") == "error" and not m["private-key"].get("waived_by") and d["success"] is False, json.dumps(d["findings"]))

    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
    write(root, "w1", "decisions.md", "# Decisions\n\n" + head9)
    write(root, "w1", "review-final.md", "# Final review\n" + FINAL.format(n=1, v="READY", c=head))
    write(root, "w1", "change-record.md", "# Change Record: w1\n")
    write(root, "w1", "close.md", "# Close\n\n## Facts\n\nx\n\n## Architecture Decisions\n\nnone met the ADR bar\n")
    d = await call(s, "close_feature", {"feature": "w1"})
    check("AC-002 without a waiver the regulated close is refused on the test_author lint error", "test_author" in d.get("error", ""), json.dumps(d))
    write(root, "w1", "decisions.md", "# Decisions\n\n" + head9 + waiver(1, "rule: test_author · AC-001"))
    d = await call(s, "close_feature", {"feature": "w1"})
    ws = d.get("facts", {}).get("waivers")
    check("AC-002 with the waiver the close succeeds", d.get("success"), json.dumps(d))
    check("AC-002   facts.waivers names the row, rule, subject and words", ws == [{"id": "D-001", "rule": "test_author", "subject": "AC-001", "words": "i allowe so close reopen"}], json.dumps(ws))
    check("AC-002   facts_md carries the Waivers line", "- Waivers: D-001 test_author · AC-001" in d.get("facts_md", "") and "i allowe so close reopen" in d.get("facts_md", ""), d.get("facts_md", ""))
    (Path(root) / "specs/w1/change-record.md").unlink()
    d = await call(s, "close_feature", {"feature": "w1"})
    draft = d.get("change_record_md", "") or json.dumps(d)
    check("AC-002   the drafted change record has a Waivers row", "| **Waivers** | D-001 test_author · AC-001" in draft, draft[:600])


CAPTURE = Path(__file__).resolve().parent.parent / "src" / "scripts" / "spec-kit-capture.sh"


def capture(cwd, *args, timeout=60):
    return subprocess.run(["bash", str(CAPTURE), *args], cwd=cwd, capture_output=True, text=True, timeout=timeout)


async def test_evidence_capture(s, root):
    print("\n═══ evidence capture: the script writes the evidence file from a command ═══")
    import re, signal, time
    R = Path(root); ev = R / "specs/ec/evidence"
    ev.mkdir(parents=True, exist_ok=True)
    git(root, "init", "-q", "-b", "main")
    write(root, "ec", "spec.md", "# Spec\n\n**Size**: M — x\n\n- **AC-001** (FR-001) Given a, When b, Then c — Verify: command\n\n- **FR-001**: x\n")
    write(root, "ec", "tasks.md", "# Tasks\n\n**Implemented-by**: claude\n\n- [x] T001 [TEST] [AC-001] t — tests/test_a.py\n- [x] T002 code — src/a.py\n")
    (R / "README.md").write_text("x\n")
    git(root, "add", "-A"); git(root, "commit", "-q", "-m", "base")
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
    read = lambda name: (ev / name).read_text(errors="replace") if (ev / name).exists() else ""

    r = capture(root, "ec", "ok", "--", "echo hello")
    f = read("ok.txt"); lines = f.splitlines()
    check("AC-001 a command that exits 0: RESULT: PASS on line 1, the command on line 2", r.returncode == 0 and lines[:2] == ["RESULT: PASS", "$ echo hello"], repr(f[:300]) + r.stderr)
    check("AC-001   the exit line: exit code, commit, UTC start time", len(lines) > 2 and re.match(rf"^exit: 0 · commit: {head} · started: \d{{4}}-\d\d-\d\dT\d\d:\d\d:\d\dZ · took: \d+s$", lines[2]) is not None, repr(lines[2:3]))
    check("AC-001   the output below the --- line", "---" in lines and lines[lines.index("---") + 1:] == ["hello"], repr(f))
    check("AC-001   the script prints one line back, naming the file, never the file", len(r.stdout.strip().splitlines()) == 1 and "specs/ec/evidence/ok.txt" in r.stdout and "hello" not in r.stdout, repr(r.stdout))
    capture(root, "ec", "bad.txt", "--", "echo out; exit 3")
    check("AC-001 a command that exits non-zero: RESULT: FAIL and its exit code", read("bad.txt").startswith("RESULT: FAIL\n") and "exit: 3 ·" in read("bad.txt"), read("bad.txt")[:200])
    capture(root, "ec", "pipe", "--", "false | cat")
    check("AC-001 a pipe fails when its first command fails", read("pipe.txt").startswith("RESULT: FAIL"), read("pipe.txt")[:120])
    (R / "sub").mkdir()
    capture(R / "sub", "ec", "fromsub", "--", "pwd")
    check("AC-001 called from a subdirectory: the file lands in the feature's evidence folder; the command ran where it was called",
          read("fromsub.txt").startswith("RESULT: PASS") and read("fromsub.txt").rstrip().endswith("/sub"), read("fromsub.txt")[-80:])
    capture(root, "ec", "missing", "--", "no_such_command_xyz_004")
    check("AC-001 a command that cannot run (exit 127) says so", "exit: 127 (the command could not run)" in read("missing.txt"), read("missing.txt")[:200])
    before = sorted(p.name for p in ev.iterdir())
    refused = [capture(root, *a) for a in (("nope", "x", "--", "true"), ("ec", "a/b", "--", "true"), ("ec", "..", "--", "true"),
                                          ("ec", "-x", "--", "true"), ("ec", "two", "--", "echo", "a"), ("ec", "noarrow", "true"), (".", "x", "--", "true"))]
    check("AC-001 refused, nothing written: a missing feature, a name with / or .., a name starting with -, several words after --, no --, feature '.'",
          all(x.returncode == 2 for x in refused) and sorted(p.name for p in ev.iterdir()) == before and not (R / "specs/evidence").exists(),
          str([x.returncode for x in refused]))
    r = capture(root, "..", "x", "--", "true")
    check("AC-008 the feature id '..' is refused (specs/.. exists), nothing written outside the feature", r.returncode == 2 and not (R / "evidence").exists(), str(r.returncode))
    t0 = time.time(); capture(root, "ec", "stdin", "--", "read x; echo got:$x", timeout=20)
    check("AC-008 a command that reads input ends instead of waiting", time.time() - t0 < 15 and read("stdin.txt").startswith("RESULT:"), read("stdin.txt")[:120])
    capture(root, "ec", "rerun", "--", "echo first")
    p = subprocess.Popen(["bash", str(CAPTURE), "ec", "rerun", "--", "sleep 30"], cwd=root, start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.5); os.killpg(p.pid, signal.SIGKILL); p.wait()
    check("AC-008 a re-run killed before it ends leaves the interrupted stub, not the earlier PASS",
          read("rerun.txt").startswith("RESULT: FAIL") and "interrupted" in read("rerun.txt") and "first" not in read("rerun.txt"), read("rerun.txt")[:200])

    big = ("import sys\nfor i in range(3000):\n    print(f'line {i} ' + 'x' * 20)\n"
           "    if i == 1500: print('FAILED tests/test_a.py::test_one')\n    if i == 1600: print('  Failed Foo.Bar.Baz [12 ms]')\n"
           "    if i == 1700: print('not ok 5 - widget')\n    if i == 1800: print('  ✗ AC-009 a check')\n")
    (R / "big.py").write_text(big)
    capture(root, "ec", "big", "--", f"{sys.executable} big.py")
    f = read("big.txt")
    check("AC-002 output over the budget: the file stays under 20,000 bytes", 0 < len(f.encode()) < 20000, str(len(f.encode())))
    check("AC-002   the beginning and the end are kept", "line 0 x" in f and "line 2999 x" in f, f[-200:])
    check("AC-002   failing lines of several runners from the middle are kept",
          all(x in f for x in ("FAILED tests/test_a.py::test_one", "Failed Foo.Bar.Baz", "not ok 5 - widget", "✗ AC-009 a check")), "")
    check("AC-002   it says how many lines were left out", re.search(r"\[… \d+ lines left out …\]", f) is not None, "")
    capture(root, "ec", "ansi", "--", r"printf '\033[31mred\033[0m\r\nA\000B\377C\n'")
    f = (ev / "ansi.txt").read_bytes() if (ev / "ansi.txt").exists() else b""
    check("AC-002 colour codes, carriage returns, NUL and invalid bytes do not reach the file; the text does",
          b"\x1b" not in f and b"\r" not in f and b"\x00" not in f and b"red" in f and f.decode("utf-8", "replace") == f.decode("utf-8", "ignore"), repr(f[-60:]))
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from speckit.lint import _FAIL_SIGNAL_RE
    check("AC-002 the script keeps the lines lint's failure pattern reads: the same pattern", _FAIL_SIGNAL_RE.pattern in CAPTURE.read_text() if CAPTURE.exists() else False)

    git(root, "add", "-A"); git(root, "commit", "-q", "-m", "evidence so far")
    capture(root, "ec", "clean", "--", "true")
    check("AC-004 new evidence under the feature's folder does not make the tree dirty", " + " not in read("clean.txt").splitlines()[2] if read("clean.txt") else False, read("clean.txt")[:200])
    (R / "README.md").write_text("changed\n")
    capture(root, "ec", "dirty", "--", "true")
    check("AC-004 an uncommitted change outside specs/: the commit line counts it", "+ 1 uncommitted path" in read("dirty.txt"), read("dirty.txt")[:200])
    for kind, setup in (("no git", lambda d: None), ("no commit", lambda d: subprocess.run(["git", "init", "-q"], cwd=d))):
        d = Path(tempfile.mkdtemp(prefix="spec-kit-cap-")); (d / "specs/ng").mkdir(parents=True); setup(d)
        capture(d, "ng", "x", "--", "echo y")
        g = (d / "specs/ng/evidence/x.txt").read_text() if (d / "specs/ng/evidence/x.txt").exists() else ""
        check(f"AC-004 {kind}: the commit line says so, the file is still written", g.startswith("RESULT: PASS") and f"commit: {kind} ·" in g, g[:200])
        shutil.rmtree(d, ignore_errors=True)

    # AC-003: the same answers for a script-written file as for a hand-written one with the same first line
    (R / "specs/merge-checklist.md").write_text("```\nchecks:\n  x: review → true\n```\n")
    async def answers():
        lint = await call(s, "lint_artifacts", {"feature": "ec"}); st = await call(s, "get_feature_state", {"feature": "ec"})
        acc = await call(s, "acceptance_status", {"feature": "ec", "round": 1})
        return (sorted(m["msg"] for m in lint["findings"] if "check 'x'" in m["msg"] or "AC-001" in m["msg"] or "-red" in m["file"]),
                sorted(m for m in st["state"]["close_blocked"] if "check" in m or "acceptance" in m), [(a["ac"], a["outcome"]) for a in acc.get("matrix", [])], acc.get("result"))
    for f_ in list(ev.iterdir()):
        f_.unlink()
    results = {}
    for first in ("PASS", "FAIL"):
        cmd = "true" if first == "PASS" else "false"
        for how in ("hand", "script"):
            for f_ in list(ev.iterdir()):
                f_.unlink()
            for name in ("final-check-x.txt", "acceptance-r1-AC-001.txt"):
                if how == "hand":
                    (ev / name).write_text(f"RESULT: {first}\n{cmd}\n2026-12-20T00:00:00Z\n")
                else:
                    capture(root, "ec", name, "--", cmd)
            results[(first, how)] = await answers()
    check("AC-003 a passing check and command criterion: the gate, lint and acceptance_status answer the same for the script's files as for hand-written ones",
          results[("PASS", "hand")] == results[("PASS", "script")] and results[("PASS", "script")][3] == "PASS", json.dumps(results[("PASS", "script")])[:400] + " vs " + json.dumps(results[("PASS", "hand")])[:400])
    check("AC-003 a failing check and command criterion: the same answers, and they fail",
          results[("FAIL", "hand")] == results[("FAIL", "script")] and results[("FAIL", "script")][3] != "PASS" and results[("FAIL", "script")][0], json.dumps(results[("FAIL", "script")])[:400] + " vs " + json.dumps(results[("FAIL", "hand")])[:400])
    write(root, "ec", "tasks.md", "# Tasks\n\n**Implemented-by**: claude\n\n- [x] T001 [TEST] [AC-001] t — tests/test_a.py\n- [x] T002 [DEMO] the walk — src/a.py\n")
    (R / "specs/merge-checklist.md").write_text("```\ndemo_checkpoint: ui\ndemo_walk: e2e\nacceptance_e2e: npx playwright test {specs}\n```\n")
    demo = {}
    for how in ("hand", "script"):
        for f_ in list(ev.iterdir()):
            f_.unlink()
        if how == "hand":
            (ev / "T002-demo-e2e.txt").write_text("RESULT: PASS\nnpx playwright test\n2026-12-20T00:00:00Z\n1 passed\n")
        else:
            capture(root, "ec", "T002-demo-e2e", "--", "echo '1 passed'")
        d = await call(s, "lint_artifacts", {"feature": "ec"}); demo[how] = sorted(m["msg"] for m in d["findings"] if "[DEMO]" in m["msg"])
    check("AC-003 a demo run written by the script reads as a hand-written one", demo["hand"] == demo["script"], json.dumps(demo))
    (R / "specs/merge-checklist.md").write_text("")
    for f_ in list(ev.iterdir()):
        f_.unlink()
    (ev / "old-red.txt").write_text("python3 -m pytest\n2026-12-01T00:00:00Z\nFAILED test_a\n")
    (ev / "old-green.txt").write_text("python3 -m pytest\n2026-12-01T00:00:00Z\n1 passed\n")
    d = await call(s, "lint_artifacts", {"feature": "ec"})
    check("AC-003 old-form hand-written files (no header) read as before", not [m for m in d["findings"] if "old-" in m["file"]], json.dumps(d["findings"])[:300])

    # AC-008 (lint): a failing run written by the script is judged by its output, not its header
    capture(root, "ec", "a-red", "--", "printf 'tests/test_a.py::test_one FAILED\\n1 failed\\n'; exit 1")
    capture(root, "ec", "b-red", "--", "echo '3 passed'  # -k test_raises_ValueError")
    capture(root, "ec", "c-red", "--", "no_such_runner_004 tests")
    d = await call(s, "lint_artifacts", {"feature": "ec"}); red = {m["file"]: m["msg"] for m in d["findings"] if "-red" in m["file"]}
    check("AC-008 a script-written failing run that shows failing tests is accepted", read("a-red.txt").startswith("RESULT: FAIL") and "evidence/a-red.txt" not in red, json.dumps(red))
    check("AC-008 a failing-run file whose command passed is reported, whatever words its command line holds", "evidence/b-red.txt" in red, json.dumps(red))
    check("AC-008 a failing-run file whose command could not run is reported", "evidence/c-red.txt" in red, json.dumps(red))
    check("AC-008 the old hand-written failing run still reads as before", "evidence/old-red.txt" not in red, json.dumps(red))



async def test_evidence_capture_round1(s, root):
    print("\n═══ evidence capture: the fixes of final review round 1 ═══")
    import re, stat
    R = Path(root); git(root, "init", "-q", "-b", "main")
    write(root, "ec", "spec.md", "# Spec\n\n**Size**: M — x\n")
    write(root, "ec", "tasks.md", "# Tasks\n\n**Implemented-by**: claude\n\n- [x] T001 code — src/a.py\n")
    git(root, "add", "-A"); git(root, "commit", "-q", "-m", "base")
    ev = R / "specs/ec/evidence"
    read = lambda name: (ev / name).read_text(errors="replace") if (ev / name).exists() else ""
    def accounted(text, total):
        body = text.split("\n---\n", 1)[1].rstrip("\n").split("\n") if "\n---\n" in text else []
        gaps = [int(m.group(1)) for l in body for m in [re.match(r"^\[… (\d+) (?:more )?lines left out …\]$", l)] if m]
        return len(body) - len(gaps) + sum(gaps) == total
    for width in (200, 250):
        (R / "wide.py").write_text(f"for i in range(3000):\n    print('FAILED tests/test_x.py::test_y' if i == 1500 else f'{{i}} ' + 'y' * {width})\n")
        capture(root, "ec", f"wide{width}", "--", f"{sys.executable} wide.py")
        f = read(f"wide{width}.txt")
        check(f"AC-002 lines {width} wide over the budget: the failing line from the middle is kept", "FAILED tests/test_x.py::test_y" in f and len(f.encode()) < 20000, str(len(f.encode())))
        check(f"AC-002 lines {width} wide: the kept lines and the left-out counts add up to the whole output", accounted(f, 3000), f[-300:])

    mono = Path(tempfile.mkdtemp(prefix="spec-kit-mono-"))
    (mono / "pkg/specs/f").mkdir(parents=True); (mono / "other").mkdir(); (mono / "other/a").write_text("a\n")
    git(mono, "init", "-q"); git(mono, "add", "-A"); git(mono, "commit", "-q", "-m", "base")
    (mono / "other/a").write_text("changed\n")
    capture(mono / "pkg", "f", "x", "--", "true")
    g = (mono / "pkg/specs/f/evidence/x.txt").read_text() if (mono / "pkg/specs/f/evidence/x.txt").exists() else ""
    check("AC-004 specs/ in a package of a monorepo: a change elsewhere in the repository is counted", "+ 1 uncommitted path" in g, g[:200])
    shutil.rmtree(mono, ignore_errors=True)

    for name, cmd in (("hdr-red", "echo 'all good'; exit 1  # raises ValueError"), ("pass-red", "echo 'FAILED tests/test_a.py::test_one'"),
                      ("cnr-red", "echo 'FAILED tests/test_a.py::test_one'; exit 127")):
        capture(root, "ec", name, "--", cmd)
    d = await call(s, "lint_artifacts", {"feature": "ec"}); red = {m["file"]: m["msg"] for m in d["findings"] if "-red" in m["file"]}
    check("AC-008 a captured failing run is judged by its output: words in its header (exit 1, ValueError) do not make it a failing run", "evidence/hdr-red.txt" in red, json.dumps(red))
    check("AC-008 a captured failing run whose command passed is reported even when its output prints FAILED", "evidence/pass-red.txt" in red and "passed" in red.get("evidence/pass-red.txt", ""), json.dumps(red))
    check("AC-008 a captured failing run whose command could not run is reported even when its output prints FAILED", "evidence/cnr-red.txt" in red and "could not run" in red.get("evidence/cnr-red.txt", ""), json.dumps(red))

    nopy = Path(tempfile.mkdtemp(prefix="spec-kit-nopy-"))
    for tool in ("bash", "sh", "git", "date", "mktemp", "dirname", "sed", "wc", "tr", "cat", "head", "tail", "cut", "rm", "mkdir", "mv", "cp", "printf", "env", "awk", "sleep", "seq"):
        w = shutil.which(tool)
        if w:
            (nopy / tool).symlink_to(w)
    (R / "colour.sh").write_text("printf '\\033[31mred\\033[0m\\n'; for i in $(seq 1 3000); do echo \"line $i\"; done\n")
    r = subprocess.run(["bash", str(CAPTURE), "ec", "nopy", "--", "bash colour.sh"], cwd=root, capture_output=True, text=True, env={"PATH": str(nopy), "HOME": os.environ.get("HOME", "")})
    f = read("nopy.txt")
    check("AC-002 without python3: the file starts at a line, keeps the start and the end, counts what it left out and holds no colour codes",
          f.startswith("RESULT: PASS") and "\nred\n" in f and "line 3000" in f and "\x1b" not in f and re.search(r"\[… \d+ lines left out", f) is not None, f[:300] + " … " + r.stderr[-200:])
    badpy = Path(tempfile.mkdtemp(prefix="spec-kit-badpy-")); (badpy / "python3").write_text("#!/bin/sh\nexit 1\n"); (badpy / "python3").chmod(0o755)
    r = subprocess.run(["bash", str(CAPTURE), "ec", "badpy", "--", "echo hi"], cwd=root, capture_output=True, text=True, env={**os.environ, "PATH": f"{badpy}:{os.environ['PATH']}"})
    f = read("badpy.txt")
    check("AC-008 a python3 that fails: the file still records the run (not the interrupted stub), and what the script prints matches the file",
          f.startswith("RESULT: PASS") and "interrupted" not in f and "hi" in f and r.stdout.startswith(f.splitlines()[0] if f else "?"), f[:200] + " | " + r.stdout)
    shutil.rmtree(nopy, ignore_errors=True); shutil.rmtree(badpy, ignore_errors=True)

    capture(root, "ec", "atomic", "--", "echo one")
    ino = (ev / "atomic.txt").stat().st_ino
    (ev / ".atomic.txt.part").write_text("left from a killed run\n")
    capture(root, "ec", "atomic", "--", "echo two")
    check("AC-008 the finished file replaces the stub by a rename (a new file, not one rewritten in place); a leftover partial file is removed",
          (ev / "atomic.txt").stat().st_ino != ino and "two" in read("atomic.txt") and not (ev / ".atomic.txt.part").exists() and not [p for p in ev.iterdir() if p.name.startswith(".")],
          str([p.name for p in ev.iterdir()]))

async def run_in_tmp(test_fn):
    root = tempfile.mkdtemp(prefix="spec-kit-test-")
    try:
        (Path(root) / "specs").mkdir()
        params = StdioServerParameters(command=sys.executable, args=[str(SERVER_SCRIPT)], cwd=root)
        async with stdio_client(params) as (read, write_):
            async with ClientSession(read, write_) as s:
                await s.initialize()
                await test_fn(s, root)
    finally:
        shutil.rmtree(root, ignore_errors=True)


async def main():
    print("═" * 55)
    print("  spec-kit MCP Server — Workflow Integration Tests (v3 derive-only)")
    print("═" * 55)
    for t in [test_derivation, test_blocked_and_stop, test_advance_validation, test_close_and_reopen, test_update_artifact,
              test_project_tools, test_next_id_and_lint, test_timestamp_and_history_guard,
              test_size_final_review_adr_and_diff_scan, test_epics_and_design, test_acceptance, test_rigor, test_rigor_gates, test_cross_agent, test_process_levels, test_context_and_archive, test_compliance,
              test_profile_names, test_keys_parsed,
              test_tail_acceptance_after_review, test_tail_review_cap, test_tail_lanes, test_tail_findings_and_sync,
              test_framing_review_by_risk_and_chain, test_missed_triggers, test_questions_demo_fixtures,
              test_freeze_modes, test_reviewer_ci_evidence, test_close_facts_and_pr_gate,
              test_epic_alignment, test_constitution_status, test_review_fixes, test_single_source, test_demo_walk_e2e, test_delivery, test_derived_views,
              test_loop_report, test_waivers, test_evidence_capture, test_evidence_capture_round1]:
        try:
            await run_in_tmp(t)
        except Exception as e:
            print(f"  ✗ {t.__name__} crashed: {e}")
            import traceback; traceback.print_exc()
            global failures
            failures += 1
    print(f"\n{'═' * 55}")
    print(f"  FAILURES: {failures} check(s) failed" if failures else "  All tests passed!")
    print(f"{'═' * 55}")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(anyio.run(main))
