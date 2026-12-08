# Headless Multi-Model Orchestration Driver — Design (V1 + V2/V3 Roadmap)

> **Status:** PROPOSED (2026-12-09) — architectural design for a thin headless orchestration driver over `speckit/`, managing parallel **Claude Code** and **Hermes Agent** sessions across multiple projects/features on a single machine. V1 is specified in full without code implementation details; V2 and V3 are summarized as the roadmap.

---

## 1. Purpose, Goals & Non-Goals

### Goals (V1)
1. **Eliminate the "human as message bus" bottleneck**: Automatically drive the deterministic back half of `spec-kit` (`pre-review → implement → sync/checks → cross-model final review → fix batch → CI → close draft`) while keeping collaborative discovery (`specify`, `clarify`, `[DEMO]`) interactive.
2. **True multi-model orchestration**: Assign different runners (`claude`, `hermes`) and models per role, per project, per feature, and down to individual tasks — enforcing fresh-context and cross-model review separation by construction rather than by convention.
3. **Safe single-machine parallelism (3–4 concurrent runs)**: Isolate concurrent features in the same repository via Git worktrees while preventing port collisions, CPU/RAM exhaustion, and quota drain through OS-level locks and shared global limits.
4. **One global configuration shared by Claude and Hermes**: All machine-level limits, concurrency caps, resource locks, adapters, and fallback defaults live in a single user-level `spec-kit` config shared across both runtimes.
5. **Preserve all `spec-kit` guarantees**: Keep existing artifacts, `mvp | standard | regulated` profiles, fail-closed ISO/IEC 27001 gates (including `change-record.md` with its `## Facts` block and optional `compliance: baseline | none`), and repository safety hooks intact.

### Explicit Non-Goals (V1)
- No central background daemon or database (independent worker processes + atomic state files eliminate single points of failure).
- No headless automation of `specify` or `clarify`.
- No desktop GUI or web dashboard (terminal `ps --watch` + live logs + notifications suffice for 3–4 concurrent runs).
- No automatic cross-feature dependency DAG scheduling (deferred to V3).

---

## 2. Unified Configuration Architecture (Shared Between Claude & Hermes)

All `spec-kit` components — the headless driver, the MCP server, Claude Code skills, and Hermes Agent skills — read from **one shared configuration hierarchy** so settings are never duplicated between `~/.claude` and `~/.hermes`.

### 2.1 Four-Tier Precedence Model
Settings resolve from most specific to most general:

1. **Per-task / CLI run override** *(highest priority)* — individual task annotation in `tasks.md` (routing a specific complex, architectural, or security-sensitive task to a chosen runner/model) or explicit CLI flags on `speckit run`.
2. **Per-feature override** — optional routing or budget overrides declared in the feature's `spec.md` / `tasks.md` header.
3. **Per-project defaults** — declared in the repository's `specs/git-conventions.md` and `specs/merge-checklist.md` (project rigor, lanes, checks, resource locks, and **project-default model split**).
4. **Global `spec-kit` config** *(lowest priority, machine-wide)* — stored once in a standard user config location (`~/.config/speckit/config.yaml`), governing machine resources, shared concurrency caps, registered CLI backends, notification channels, and fallback role defaults.

### 2.2 Ownership Matrix

| Scope | Owned Settings |
|---|---|
| **Global (machine-wide, shared by Claude & Hermes)** | Global build/Docker concurrency limits (**Hazard 2**), global concurrent LLM session cap, named machine resource pools (e.g., `aspire-stack`, `docker-sql`), registered runner definitions (`claude`, `hermes` paths, hook policies, read-only tool profiles), notification backends (`notify-send`, `hermes send`), global fallback role-to-model routing, default timeouts and cost ceilings. |
| **Project (repository-level)** | Rigor profile (`mvp \| standard \| regulated`), compliance setting (`baseline \| none`), git/CI/delivery topology, path-scoped lanes and project `checks:`, resource lock requirements per lane/step (e.g., `[SEAM]` probes or E2E require `aspire-stack`), **project-default role-to-model split** (**Hazard 3**), and project cost/turn budgets. |
| **Feature & Individual Task** | Optional model/runner override for the whole feature or for a **single task** (e.g., routine UI wiring on a fast model, complex concurrency or authorization task on a flagship reasoning model). |

### 2.3 Fail-Closed Governance Rule
Under `rigor: regulated`, no project, feature, or task override may silently violate separation of duties (e.g., assigning the same model/agent to both `implement` and `final_review`) or disable repository safety hooks. Any attempted weakening fails closed before launching a worker.

---

## 3. Daily User Experience & CLI Command Surface (V1)

Assume 4 parallel streams on one workstation: two features in the same repository (e.g., `oesgpoint` `463` and `464`), a `hermes-spec-kit` feature, and a separate MVP repository.

### Step 1 — Launch Each Feature in Isolation (`speckit run`)
After interactive `specify` (and `clarify` if needed):

```text
# Same repo (oesgpoint) — each gets its own Git worktree, zero branch collisions
speckit run 463-task-overview --worktree --bg
speckit run 464-board-view    --worktree --bg

# Separate repos — run directly in their own folders
speckit run 003-stripe-mvp    --repo ~/projects/side-mvp --bg
speckit run 012-runner-v1     --repo ~/projects/hermes-spec-kit --bg
```

- Each invocation spawns an independent detached worker process (so a crash in one never kills the other three) and writes atomic state updates to `~/.local/state/speckit/runs/<id>.json`.
- Optional CLI flags support per-run model overrides, custom spend limits, foreground execution, and `--resume`.

### Step 2 — Watch All Runs in One Terminal (`speckit ps --watch`)

```text
RUN                  PROJECT    STAGE          RUNNER          STATUS                  TIME   COST
463-task-overview    oesgpoint  final_review   hermes/gpt-5    RUNNING                 11m    $1.42
464-board-view       oesgpoint  implement      claude/opus     WAITING_HUMAN (2 Qs)    18m    $2.10
003-stripe-mvp       side-mvp   ci_wait        ci:1241         RUNNING                  4m    $0.38
012-runner-v1        spec-kit   close          —               DONE (PR #42)           22m    $0.95
```

- Whenever any run enters `WAITING_HUMAN`, `DONE`, or `FAILED`, the worker fires a desktop notification (`notify-send`) and/or an optional `hermes send` message (Slack/WhatsApp), eliminating manual terminal polling.

### Step 3 — Unblock Only the Run That Needs You
While the other 3 runs keep working uninterrupted:
- **Fast answers (`speckit reply <run>`)** — handles ~90% of pauses (owner decisions, `AWAITING-OWNER`, bulk confirmation of assumptions, deferring non-blockers):
  - Displays the pending numbered questions with `(Recommended)` highlighted.
  - Records the user's exact quoted words into `decisions.md` (or `review-final.md` / `acceptance.md`) inside that feature's worktree, then **automatically resumes** the background worker from its saved CLI session.
- **Deep interactive dive (`speckit attach <run>`)** — handles ~10% of pauses (`[DEMO]` walkthroughs, unexpected legacy seam behavior, design pivots):
  - Drops the terminal directly into the feature's worktree inside interactive `claude --resume <uuid>` or `hermes chat -c <name>`.
  - After exiting interactive chat, `speckit run <run> --resume --bg` returns control to the headless driver for the deterministic tail.

### Step 4 — Inspect, Stop & Reclaim
- **`speckit logs <run> [-f]`**: Streams concise stage ticks and agent output from the run's dedicated log file.
- **`speckit stop <run>`**: Gracefully terminates the worker and its child CLI process group while preserving resumable state.
- **`speckit clean <run>`**: Removes the feature's Git worktree and archives its run record after PR merge.

---

## 4. Workflow Execution Model & Stage Lifecycle

### 4.1 Deterministic Driver vs. Creative Agent
The driver executes **all mechanical steps directly** (zero LLM tokens), invoking Claude or Hermes strictly for creative reasoning, coding, and review:

| Stage | Executed By | Session Policy | Key Behavior |
|---|---|---|---|
| **0. Workspace Setup** | Driver (deterministic) | — | Creates/verifies Git worktree and runs any project post-worktree setup hook. |
| **1. Plan & Tasks** *(if absent)* | Configured Planner runner | New session | Produces `plan.md` / `tasks.md` (respecting S/M chaining). |
| **2. Pre-Implement Review** *(when triggered)* | Configured Pre-Reviewer runner (**read-only**) | **Fresh session** (never reused) | Runs Devil's Advocate & codebase fit; pauses only if blocking scope/security rulings are needed. |
| **3. Implementation Slices** | Configured Implementer runner *(or per-task override)* | **Persistent feature session** (reused across phases; per-task overrides use a scoped session) | Executes `[SEAM]` probes first (acquiring named resource lock if needed), then slices/tasks. Pauses at `[DEMO]` when `demo_walk: human` (or runs E2E automatically when `demo_walk: e2e`). Commits per phase per rigor rules. |
| **4. Mechanical Tail** | Driver (deterministic, **0 tokens**) | — | Executes `sync_before_review` (merge/rebase base branch), `regen` (derived contracts/clients), path-scoped local lane checks, project `checks:`, and `diff_scan`. Acquires a global build slot. |
| **5. Final Review & Convergence Loop** | Configured Final Reviewer + optional Devil's Advocate (**read-only**) | **Fresh session every round** (enforced different runner/model where configured) | Runs Round 1 review. Non-blocking findings default to `defer`. If blocking (`CRITICAL`/`HIGH`), invokes **one batched Fix turn** on the Implementer runner, re-runs mechanical tail, then runs Round 2 delta review. Hard-capped at `review_max_rounds`; escalates to `WAITING_HUMAN` if a blocker survives the cap. |
| **6. Acceptance & CI Oracle** | Driver (deterministic, **0 tokens**) | — | Pushes branch, triggers/polls configured CI pipeline (`ci_status` / `pr_checks`) or runs E2E under resource lock, records `ci:<id>` and acceptance matrix. |
| **7. Close Preparation** | Driver + Close runner | Scoped session | Verifies the close gate passes, drafts `close.md` and `change-record.md` (with `## Facts` and `ci:<id>`), and pauses once on `WAITING_HUMAN` for the single close approval list (ADRs, doc patches, PR creation). |

### 4.2 Run State Machine
Every run moves through explicit persisted states:
- **`STARTING`** → initializing worktree and validating config/gates.
- **`RUNNING`** → executing a driver step or headless agent turn.
- **`QUEUED (<resource>)`** → waiting cleanly for a named local resource lock or global build slot.
- **`WAITING_HUMAN`** → paused at zero token cost awaiting `speckit reply` or `speckit attach`.
- **`DONE`** → feature closed and PR ready (or merged).
- **`FAILED`** → unrecoverable error (exhausted retries, spend cap exceeded, broken build past fix cap); preserves logs and worktree for inspection or `--resume`.
- **`STOPPED` / `CRASHED`** → user-halted or dead PID detected on `speckit ps`; safely resumable from the last committed checkpoint.

---

## 5. Human-in-the-Loop (HITL) Protocol

Because headless sessions run with no interactive stdin, human interaction follows a strict **Yield → Persist → Resume** contract:

1. **Minimized Interruptions**: Headless stage prompts enforce `spec-kit`'s assumption policy — reversible/logistical choices become assumptions (`Confirm at: demo | final-review`) so execution continues. Only genuine blockers (hard-to-reverse product/schema/security choices, `NEW — invented` scope, `[DEMO]`, `AWAITING-OWNER`, `review_max_rounds` cap, or unrecoverable environment/auth errors) pause the run.
2. **Structured Yield**: When an agent hits a blocker, it records a structured human-input request (question IDs, options, recommended default, context) through the MCP server and exits cleanly.
3. **No-Progress Safety Net**: Exit code `0` alone is never trusted. After every agent exit, the driver compares before/after repository and `spec-kit` state. If an agent exited cleanly without advancing tasks, commits, review rounds, or calling yield, the driver halts into `WAITING_HUMAN` and surfaces the agent's final output rather than blindly looping or advancing.
4. **SSOT-First Persistence**: `speckit reply` writes the user's **exact quoted words** directly into `decisions.md`, `review-final.md`, or `acceptance.md` *before* resuming the agent. This guarantees:
   - **Audit integrity**: human rulings and approvals are captured verbatim by the driver, never paraphrased by an LLM.
   - **Session-loss resilience**: if a CLI session expired, hit context limits, or switched models, a fresh session reads the persisted ruling seamlessly from disk.

---

## 6. Solving the 4 Single-Machine Parallel Hazards

### Hazard 1: Shared Local Ports & Services (e.g., Aspire, SQL Server, Keycloak, Playwright)
Two worktrees of the same repository (e.g., `oesgpoint` `463` and `464`) cannot both boot Aspire on `localhost:15188` / `4201` / SQL `1433` simultaneously.
- **Solution — Named OS-level exclusive locks** (`~/.local/state/speckit/locks/<resource>.lock`):
  - Editing code, running unit tests (Vitest/jsdom, `Bff.UnitTests`), static linting, diff scans, and `final_review` acquire **no lock** → all 4 runs execute 100% in parallel.
  - Any lane, probe, `[DEMO]`, or E2E step tagged with a shared resource in `merge-checklist.md` (e.g., `lock: aspire-stack`) acquires that lock only for the duration of that step; the OS automatically releases the lock if a worker dies.
  - Contending runs cleanly show `QUEUED (aspire-stack)` in `speckit ps` and proceed in FIFO order with zero port collisions.

### Hazard 2: CPU, RAM & Container Saturation Across All Projects (Global, Shared Between Claude & Hermes)
Four simultaneous full builds, Testcontainers SQL instances, or bundler runs can OOM a workstation.
- **Solution — Machine-wide global concurrency pools** in `~/.config/speckit/config.yaml`, shared across **both Claude and Hermes** runs and across all repositories:
  - **Global heavy-build slots** (e.g., `max_heavy_builds: 2`): caps simultaneous compilation, full test suites, and Docker/Testcontainers runs via shared slot locks.
  - **Global active-LLM session cap** (e.g., `max_concurrent_llm_sessions: 4`): caps concurrent agent invocations machine-wide.
- **Result**: All 4 agents think and edit concurrently (network I/O bound) while heavy local builds queue smoothly behind the global cap.

### Hazard 3: Provider Rate Limits, Spend Control & Granular Model Splitting
Multiple concurrent sessions hitting one provider trigger 429s and risk silent quota drain.
- **Per-project default + per-feature and per-task individual overrides**:
  - Every project declares its default role-to-model split (e.g., `oesgpoint` defaults `implement` to Claude Opus and `final_review` to Hermes/GPT-5; an MVP repo defaults `implement` to Claude Sonnet and `final_review` to a fast fresh model).
  - Any **individual task** in `tasks.md` (or run CLI flag) can override its runner, model, and reasoning effort — routing hard architectural or security tasks to flagship reasoning models while keeping routine tasks fast and inexpensive.
- **Resilience & Spend Guardrails**:
  - Cross-provider role splitting spreads load across provider quotas naturally.
  - Transient provider failures (429 / 529 / network drops) trigger exponential backoff and optional fallback runner/model.
  - Per-stage wall-clock timeouts, turn caps, and per-run cost caps pause cleanly into `WAITING_HUMAN` rather than silently exhausting quota.

### Hazard 4: Crashed Workers, Orphans & Worktree Hygiene
- Each `~/.local/state/speckit/runs/<id>.json` records its OS PID, worktree path, branch, active stage, and CLI session IDs.
- `speckit ps` verifies PID liveness on every view so sleep-interrupted or crashed workers appear immediately as `CRASHED (resumable)`.
- Because stages advance only on committed/verified state, `--resume` skips all finished stages and picks up cleanly at the interrupted step.
- `speckit clean` tears down merged worktrees and prunes stale lock/state records.

---

## 7. Security, Permissions & Safety in Headless Mode

1. **Role-Based Least Privilege**:
   - **Reviewer & Devil's Advocate runners** run strictly **read-only** (file read, search, git diff/log only — physically unable to mutate code).
   - **Implementer & Fixer runners** run with scoped edit/build/test permissions and explicit **hard-deny boundaries** (no writes to protected environments like `prod`, no force-push, no destructive git resets).
2. **Hook Parity Across Claude and Hermes**:
   - The driver never invokes flags that bypass repository safety hooks.
   - Protected-data and forbidden-path rules (e.g., licensed-data guards) must be active on both Claude and Hermes before launching a headless run in a repository that declares them.
3. **Permission Escalation = Yield, Never Hang**:
   - If an agent encounters a denied tool or requires an out-of-policy action (e.g., adding a dependency or running an admin command), it yields into `WAITING_HUMAN` rather than hanging on an invisible permission dialog.

---

## 8. V1 Acceptance Criteria

V1 is considered complete when all five behaviors are demonstrated end-to-end:
1. **Parallel isolation**: Two features in the same repository plus one feature in a second repository run concurrently via `speckit run --bg` with zero branch/file collisions and accurate live status in `speckit ps --watch`.
2. **Global & named locking**: Two runs requesting a shared local stack (`aspire-stack`) serialize cleanly (`QUEUED (aspire-stack)` → `RUNNING`), and the global `max_heavy_builds` cap is respected across both Claude and Hermes runs.
3. **Per-project default + per-task model routing**: A single feature executes individual tasks on different models via task-level overrides and runs `final_review` in a fresh read-only session on a different agent/model, reflected accurately in git trailers and `review-final.md`.
4. **HITL round-trip**: A headless pause triggers a notification; `speckit reply` writes exact quoted rulings into SSOT and auto-resumes to completion; `speckit attach` opens the live session in the worktree and hands back cleanly to `--resume`.
5. **Crash & no-progress recovery**: Terminating a worker mid-run surfaces as `CRASHED` in `speckit ps` and resumes without repeating completed stages; an agent exiting `0` with an inline unanswered question is caught as `WAITING_HUMAN`.

---

## 9. Roadmap Summary: V2 & V3

### V2 — Hardened Unattended & Async Operations
Evolves the local V1 workstation CLI into an unattended, remote-friendly workflow runner:
- **Two-Way Async Notifications (Hermes Gateway)**: Push structured `WAITING_HUMAN` prompts to Slack, WhatsApp, or Telegram via Hermes and accept direct replies (e.g., `"464: 1A, 2 defer"`) that persist rulings to SSOT and automatically resume the run away from the desk.
- **Draft PR Review & Approval Bridge**: Open a Draft PR before final review, post `AWAITING-OWNER` questions and review findings as PR comments, and ingest human PR comments and approvals (`**Approved-by**: <name> — pr:<id>`) directly into `spec-kit` gates.
- **Managed Local-Stack Lifecycle**: Extend named resource locks (such as `aspire-stack`) with optional `start`, `healthcheck`, and `teardown` commands so the driver boots the shared stack on demand for queued probes or Playwright runs and shuts it down once the queue drains.
- **Quota-Aware Scheduling & Automatic Failover**: Track rolling provider usage windows across concurrent runs; automatically pace, pause, or fail over to a secondary provider/model under sustained throttling.
- **Unified Telemetry & Artifact Harvesting**: Per-feature and per-project cost, duration, and defect-yield rollups, plus automated archiving of Playwright traces and mutation-test reports outside git.

### V3 — Multi-Feature Epic Fleet & Ephemeral Environments
Scales from 3–4 manually launched features on one workstation to autonomous multi-feature epic delivery:
- **Epic DAG Orchestrator**: Reads `specs/epics/NNN/features.md` dependency graphs and dispatches independent epic rows in parallel automatically, holding dependent rows until upstream PRs merge and triggering automatic base-branch sync plus conflict escalation when shared files collide.
- **Ephemeral / Isolated Stack Environments**: Replaces single-machine shared-port locks with isolated per-worktree containerized stacks or cloud PR preview environments, enabling true parallel E2E walks and seam probes with zero queueing.
- **Pooled Credential & Multi-Account Scheduling**: Rotates cleanly across multiple provider accounts or enterprise endpoints when operating larger parallel agent fleets.
- **Optional Visual Control Plane (TUI / Local Web UI)**: Unified live log viewer, visual diff inspection, and one-click `reply`, `approve`, and `attach` controls across all active runs.
- **Build-vs.-Adopt Decision Gate**: Before building V3's fleet UI and DAG scheduler from scratch, evaluate running the V1/V2 `spec-kit` driver inside an existing multi-agent ADE (such as `stablyai/orca` or `VirtusLab/orca`) so `spec-kit` remains focused on methodology, gates, and compliance rather than reinventing desktop fleet infrastructure.
