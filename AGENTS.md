<!-- SPECKIT START -->
This project uses spec-driven development via its own spec-kit skills (it is developed with itself).

Skills: constitution, specify, clarify, plan, tasks, implement, test, review, summarize, refresh, workflow, epic, design

(the skills carry the phase mechanics; this file does not)

Artifact paths:
  - Constitution: `specs/constitution.md` · Conventions: `specs/git-conventions.md` (rigor `standard`, base branch `initial-design`)
  - Features: `specs/NNN-name/{spec,plan,tasks,bugs,review-final,close}.md` · Epics: `specs/epics/` · Discoveries: `specs/discovery/`
  - Merge checklist: `specs/merge-checklist.md` · ADRs: `docs/adr/` · Design docs: `docs/design/`
  - Start here: `docs/design/system.md` (system view) · `docs/design/README.md` (module map) · `docs/adr/README.md` (decisions)

Stack: Python 3.12, `mcp<2` (FastMCP, stdio), `pyyaml`; Markdown skills, templates and references under `src/`; bash installers.
Test (all three suites, from `spec-kit-mcp-server/`): `test_units.py && test_workflow.py && test_skills.py` — see *Installation & Testing*.
<!-- SPECKIT END -->

# Hermes Spec Kit — Agent Instructions

Project-level context for Hermes Agent when working on the **spec-kit** repository.
Read this file before making any changes. It covers architecture, conventions, phase
state machine, MCP integration, testing, and how skills/templates/references are
organized and maintained.

**This is the AI agent's working context — not a user-facing guide.**
For users, see `user-guide.md` (workflow docs) and `README.md` (quick start).

---

## Project Identity

| Field | Value |
|-------|-------|
| Repository | `kmarecki/hermes-spec-kit` |
| What it is | Spec-driven development (SDD) workflow for Hermes Agent — 14 skills + MCP server |
| License | MIT |
| Author | Hermes Agent |
| Maturity | Active development — rigor profiles (`mvp` / `standard` / `regulated`), a stateless MCP server with one close gate; see CHANGELOG `[Unreleased]` |
| Source of truth for specs | `specs/` directory in consumer projects |
| Source of truth for state | the files under `specs/<feature>/` — derived by the MCP server (v3) or by the skills' phase-detection table (fallback) |

---

## Architecture Overview

The system has three operational layers plus an optional MCP state layer:

```
┌──────────────────────────────────────────────────────────────┐
│             Workflow Orchestration Layer                      │
│  spec-kit-workflow — routes user intent → phase skill        │
│  Phase detection via artifact scan or MCP state              │
│  Session continuity detection for cross-session resumption   │
├──────────────────────────────────────────────────────────────┤
│              14 Skills Layer                                  │
│  One skill per phase + review, refresh, epic, design         │
│  Each skill: preflight → phase work → history append → commit│
│  All skills loadable independently, none depend on each      │
│  other at runtime (only on artifact state)                   │
├──────────────────────────────────────────────────────────────┤
│              Artifact & Storage Layer                         │
│  Markdown files in specs/ — additive-only, never overwritten │
│  Templates in spec-kit/templates/ — 25 templates             │
│  References in spec-kit/references/ — 11 shared files        │
│  history.md — per-phase record, kept for size L by default   │
│  (history: large); change-record.md at close carries the     │
│  timeline that survives the squash-merge                     │
├──────────────────────────────────────────────────────────────┤
│              MCP State Management Layer (optional)            │
│  FastMCP stdio server — 22 tools, no stored state            │
│  No stored state — derived from specs/<feature>/ per call     │
│  Fallback: filesystem-based artifact detection               │
│  All skills backward-compatible with or without MCP          │
└──────────────────────────────────────────────────────────────┘
```

### Key Architectural Principles

1. **Skills are self-contained** — each phase skill has full instructions for its
   phase, references preflight.md for shared checks, and never calls another skill.
2. **Routing is separate from execution** — `spec-kit-workflow` routes but never
   executes phase work. Phase skills execute but never route.
3. **Artifacts are the source of truth** — the filesystem (specs/ directory) is the
   primary state store. MCP server mirrors and enhances it with deterministic tools,
   but is optional.
4. **Additive-only mutation** — no spec artifact is ever overwritten. All edits are
   append, insert, or targeted patch. This is enforced at every phase.
5. **Phase 6 is mandatory** — a feature is not complete until Close/Summarize is
   done. This prevents feature accretion and ensures traceability.
6. **Ceremony follows rigor × size, risk fires its own gates** — the project's rigor (`mvp` /
   `standard` / `regulated`, `references/rigor.md`; `lean` / `strict` are aliases) and the
   feature's size S / M / L (`references/sizing.md`) give the process level P1–P3; S and M commit
   spec+plan+tasks once. Risk is not a size: a `[SEAM]` fires a probe, a `**Security**:` level
   (`compliance: baseline`, always on at `regulated`) fires its own evidence and review. The
   optional profile keys (`KEY_SPECS` in `speckit/settings.py`, the table in rigor.md) each keep
   the value in the table's **Absent** column when not written — add a key the same way: a
   `KEY_SPECS` entry with its absent value, a test for absent and present, a commented line in
   the template. Under `regulated` a key written weaker than the regulated value is a lint error
   and a lint error blocks the close. What never shrinks with size: the GREEN evidence, the probe
   per seam, one recorded acceptance round for every feature with ACs (at every level), the
   oracle rule, the final review. Which RED files are kept is the process level's call.
7. **Scale is opt-in** — `adr_dir`, `design_dir`, `epics_dir` in git-conventions.md decide
   which documents exist; absent → the close has nothing to patch and never creates them.
   Roles: spec = one feature · epic = what and in what order (time) · design doc = how a
   part works now (space) · ADR = why · AGENTS.md = where things are and what never to do.
8. **Skills are the delta** — the one-screen SKILL.md (≤ 60 lines) is the ordered list of steps,
   one line each, naming in brackets the section of `references/skills/<skill>.md` that holds the
   step's detail (`[Gate]`, `[CI RUN]`); the reference holds only that detail. Never restate one
   in the other; a rule shared by several skills lives in one shared reference (`rigor.md` for
   what a process level or key asks, `acceptance.md`, `evidence.md`, `commits.md`, `preflight.md`)
   and is pointed at. `test_skills.py` checks that every bracketed pointer resolves.

---

## Three Development Modes

| Mode | When | Trigger | Phase Sequence | User Involvement |
|------|------|---------|---------------|-----------------|
| **Specify** (default) | New feature, low uncertainty | "Create a spec for..." | Constitution → Specify (asks Size S/M/L; ACs with ids + verify level) → [Clarify] → Plan → Tasks → [Review] → Implement → Accept loop (auto) → Test → Final review → Close | Manual — user says "plan", "implement", etc.; sizes S and M chain specify → plan → tasks; `acceptance_run: after-review` puts the final review before one acceptance round |
| **Bugfix** | Working feature with known bugs | "bugfix [feature]" | Auto-chain: Plan → Tasks → Implement → Test → Final review → Close | Minimal — inner loop is automatic |
| **Reopen** | Closed feature needs more work | "reopen [feature]" | Creates bugfix branch from main, preserves original close, routes through bugfix loop | Additive-only edits; must close again |

### Bugfix vs Quickfix

- **bugfix** (default): separate commits per phase — plan commit, tasks commit,
  implementation commits. Full traceability.
- **quickfix** (user opt-in): one batch commit for trivial fixes (config typos,
  obvious one-liners). Plan ref and task entry still exist in docs.

---

## Phase Reference — Complete

| Phase | Skill | Artifact(s) | Prerequisite | Code Allowed? | Persona |
|-------|-------|-------------|-------------|---------------|---------|
| **Project** | `spec-kit-constitution` | `specs/constitution.md` | None (one-time project setup) | ❌ | Project designer |
| 1 | `spec-kit-specify` | `specs/NNN-name/spec.md` | None (creates first feature artifact) | ❌ | Product manager |
| 1.5 | `spec-kit-clarify` | `specs/NNN-name/clarify.md`, amends spec.md | spec.md | ❌ | Requirements analyst |
| 2 | `spec-kit-plan` | `plan.md`, `research.md`, `data-model.md`, `contracts/*`, `quickstart.md` | spec.md | ❌ | Architect |
| 3 | `spec-kit-tasks` | `specs/NNN-name/tasks.md` | plan.md + spec.md | ❌ | Tech lead |
| 3.5 | `spec-kit-review` | Pre-implement review report | spec+plan+tasks | ❌ | Quality engineer |
| 5.5 | `spec-kit-review` (final) | `review-final.md` (rounds: Verdict + Reviewed-commit), `evidence/final-*` | all tasks [X], no open bug | ❌ (runs build/test/lint) | Senior reviewer — merge gate |
| 4 | `spec-kit-implement` | Source code, `tasks.md` (completions, `**Implemented-by**` / `**Tests-by**`), `bugs.md` (status → `claimed` with Evidence, never `verified`), `evidence/` (probes, RED / GREEN, the freeze) | tasks.md | ✅ | Developer |
| 5 | `spec-kit-test` | `specs/NNN-name/bugs.md` | Implement (or spec for bugfix) | ❌ | QA engineer |
| 6 | `spec-kit-summarize` | `close.md` (+ `change-record.md` at P3, rigor regulated, Security high), patched spec/plan, ADRs + ADR index, AGENTS.md patches | The close gate (below) | ❌ | Auditor / archivist |
| — | `spec-kit-refresh` | Patched spec/plan/data-model/contracts | Any (standalone) | ❌ | Archivist |
| — | `spec-kit-discovery` | `[discovery_dir]/<discovery>/{brief,design,review,decisions,spikes}.md` + `spikes/SP-###-name.md` (+ `design-history.md` from the hand-off, when `design.md` is distilled) — D1 frame → D2 design ⇄ devil's advocate → D3 spike plan → D4 spikes → D5 reconcile → D6 hand-off to an epic; loops in cycles when the owner refines the design (optional: `discovery_dir` set; high-level design only) | — |
| — | `spec-kit-epic` | `[epics_dir]/<epic>/{epic,plan,features,review}.md` — E1 specify → E2 plan → E3 breakdown → E3.5 review (+ devil's advocate) → build → E6 close (optional: `epics_dir` set) | — | ❌ | Delivery lead + architect |
| — | `spec-kit-design` | `[design_dir]/<module>.md` — living module design doc (optional: `design_dir` set) | — | ❌ | Architect describing what is built |

### Phase 6 — Mandatory Close

No feature enters Complete state without Phase 6. The close artifact includes:

- **Spec health score**: `(resolved + acknowledged) / total FRs * 100`
- **Gap analysis**: which FRs were deferred or only partially met
- **Deviation patching**: spec.md and plan.md patched to reflect intentional
  deviations — drafted with the ADRs and AGENTS.md patches and approved as ONE numbered list
- **One commit**: `spec(phase-6): [feature] close (health: N%)`

How deep the close goes follows the process level (the Close row of `rigor.md`): the full gap
table at P3, exceptions only below it, where the health figure is the server's.

**The close gate** — one list (`_gate_problems` in `speckit/review.py`), behind
`advance_phase(5→6)`, `close_feature`, `get_next_actions` and the derived status: tasks done ·
no bug open, in-progress or with an unknown status (a `claimed` one closes, listed as
unverified) · acceptance tests frozen (unless `test_freeze: off`) · no test that passed in the
failing run · the acceptance round (present, PASS, fresh; `acceptance_run: after-review`: no
criterion deferred, no manual one without the user's quoted words) · the final review (READY /
READY-WITH-FOLLOWUPS, fresh, approved where required, inside its cap) · `ci_before_pr` · rigor
regulated: a clean lint (a rule the owner waived for the feature — a `waiver` row in decisions.md — counts as a warning). `close_feature` adds the close document's own checks
(`_close_doc_problems`: `## Architecture Decisions`, `change-record.md` where required). A close
that passes gets `- Gate: passed <time> at <commit>` (the last line of `facts_md`) in the close
document's `## Facts` block and stays closed whatever changes later.

---

## Phase State Machine

### Artifact → Phase Mapping

| Artifacts Present | Implied Phase |
|------------------|---------------|
| constitution.md only (project root) | Project bootstrapped — ready to specify |
| spec.md exists | Specified (Phase 1) |
| clarify.md exists | Clarified (Phase 1.5) |
| plan.md exists (no tasks.md) | Planned (Phase 2) |
| tasks.md exists (no completions) | Tasked (Phase 3) |
| tasks.md with a planned task (`T###`) open — with or without bugs.md | Implementing (Phase 4) |
| every planned task done, bugs.md with open bugs | Testing / Bugfix loop (Phase 5) |
| bugs.md all verified, no close.md | Testing complete — must close |
| close.md (legacy: implementation-summary.md) exists | Complete (Phase 6) — status `closed` |
| close.md + bugs.md with open bugs | Reopened — bugfix in progress (status `reopened`) |
| close.md with `## Facts` but no `Gate: passed` line, and the close gate is shut | status `close-blocked` (phase 5) — the close did not pass; fix what `close_blocked` lists and close again. Not a reopen: `reopen_feature` refuses it |

### Prerequisite Graph (enforced by MCP server and skills)

**Constitution is NOT a feature-level prerequisite.** It is project-level
bootstrap state, checked once by the workflow orchestrator before routing.
Features start at Phase 1 (specify) and have no constitution dependency.

```
Phase 1 (specify)      — no feature-level prereqs
       ↓
Phase 1.5 (clarify)    — needs spec.md
       ↓
Phase 2 (plan)         — needs spec.md
       ↓
Phase 3 (tasks)        — needs plan.md + spec.md
       ↓
Phase 3.5 (review)     — needs spec + plan + tasks; skip / lite / full by process level (rigor.md)
       ↓
Phase 4 (implement)    — needs tasks.md
       ↓
Phase 5 (test)         — needs every task done (with bugs.md: every planned task; bugfix tasks
                         are worked here): acceptance round, final review
       ↓
Phase 6 (close)        — needs the close gate (_gate_problems): tasks done, bugs closed, tests
                         frozen, no test that never failed, acceptance round, final review,
                         ci_before_pr, and under rigor regulated a clean lint
```

### Phase Transitions via MCP

When the MCP server is active, every phase transition is **validated** by
`mcp_spec_kit_advance_phase` against the files on disk (derived phase must
match, required artifacts must exist). The server writes nothing — the
artifacts are the state.

**Rule**: Only the skill that OWNS a phase transition may call `advance_phase`.
The specify skill advances 1→2. The constitution skill does NOT call
`advance_phase` — it calls `project_set_constitution`. Never advance a phase
outside its owning skill context.

---

## MCP Server Integration

### Location
- Source: `spec-kit-mcp-server/server.py`
- Installed to: `~/.hermes/skills/spec-kit/mcp-server/server.py` (Claude Code symlinks to it)
- State: **none** — derived from `specs/<feature>/` on every call (v3). A legacy
  `specs/.spec-kit/state.json` is ignored; consumer projects should delete it
  and gitignore `specs/.spec-kit/`.
- Framework: FastMCP (stdin/stdout transport)

### MCP Tools (prefixed `mcp_spec_kit_` in Hermes)

| Tool | Purpose | When to Call |
|------|---------|-------------|
| `init_feature` | Create `specs/<feature>/` (history.md header only with `history: always`) | In specify skill when creating a new feature |
| `get_feature_state` | Derived phase, status, artifacts, task/bug counts + phase card | Phase detection, status queries |
| `get_next_actions` | Available actions + the ten-line **phase card**; from phase 4 on `stop` — go on with which step and skill, or stop and why — `owner_decision` first whenever only the owner can move the review — and `waiting`: each blocked task (`[BLOCKED: BUG-NNN \| D-### \| env]`) and open question with what it waits on | Before any write; after context compaction; after every commit (preflight 7) |
| `advance_phase` | Validate a transition against the files (writes nothing) | In the phase skill that owns the transition |
| `project_status` | Constitution/git-conventions present?, `constitution_state` (principles n of 12, rigor key, graduation), `profile` (the rigor's keys: template, unset, differs), epics with open follow-ups, hints | Workflow bootstrap check; constitution (amend, Step 7) |
| `project_set_constitution` | Confirm `specs/constitution.md` exists (stores nothing) | In constitution skill |
| `list_features` | Every feature's derived phase/status/bug counts | Status queries, diagnostics |
| `reopen_feature` | Check closed-on-disk, return branch hint (writes nothing); `close-blocked` is refused — not a reopen | Reopen flow |
| `close_feature` | Validate close: close doc with Architecture Decisions (+ change-record.md where required) and the close gate above — tasks done, no open bug, verified bugs have Verified-by, acceptance tests frozen, no test that passed in the failing run, acceptance round, final review, `ci_before_pr`, regulated: clean lint; lists claimed-unverified; returns `facts` + `facts_md` (every `waiver` row honoured), which carries the feature's commits by kind (`- Commits by kind: …`, read from git before the close commit) and ends in `- Gate: passed <time> at <commit>` | Before the Phase 6 commit |
| `update_artifact` | Confirm an artifact is on disk (or absent) | After writing an artifact file |
| `auto_detect_features` | Derived state of every feature; flags a legacy state.json | First-use, diagnostics |
| `loop_report` | Read-only: per closed feature (or one) and in total — final-review rounds (all, and those that reviewed code), acceptance rounds, bugs, commits by kind (git, else the close facts' `- Commits by kind:` line), lines by class (paperwork, workflow documentation, test, product) from the commit that landed the feature, the paperwork-to-product ratio, declared against measured size; each figure with its source or the reason it has none | What the loop costs; an epic's metrics at E6 |
| `discovery_status` | A discovery (`discovery_dir`) derived from its files: cycle, stage D1…D6, what comes next, spike counts, next `SP-###` and next discovery number, lint (findings without an outcome, rulings not quoted, spikes without a write-up or a consequence, code in design.md), 1.0 scope against the brief's appetite (`scope`: must, could, cap), a cut round due from the third cycle, the hand-off's distillation (`design-history.md` beside a distilled `design.md`: rows lost, finding ids left, no checker, reversed rulings not under `## Superseded`), and after the hand-off what the epic left out (`DAC-##` criteria, `must` `SC-##` rows, deferred spikes) | `spec-kit-discovery`, before every stage and commit |
| `next_id` | Next BUG-NNN / T### / BF-### / AC-### by scanning the files; next ADR number in the project's ADR dir, next EPIC number in `epics_dir` | Before adding an entry / an ADR |
| `acceptance_freeze` | Checksum the `[TEST] [AC-###]` test files after their RED run; refuse silent changes (`test_freeze`: hash · diff · off). `red_results=<JUnit / TRX files or globs>` records the failing run per AC — taken before the implementation, or with it reverted; read at every `test_freeze` value. A run in which no acceptance test of the feature fails is refused ("not a failing run"); a test that passed in a real failing run is reported as `never_failed` and blocks the close | Implement, after each RED sub-phase (or after the revert run) |
| `acceptance_status` | AC → test → result matrix from spec.md, tasks.md and JUnit/TRX files; regressions; frozen changes | Accept mode (each loop round) |
| `diff_scan` | Mechanical merge-readiness scan of the branch diff (conflicts, secrets, forbidden files, focused tests, TODOs, unplanned files; `behind-base` with `sync_before_review`; `missed-trigger` with `trigger_paths`; the tests themselves — `skipped-test`, `tests-removed`, `test-file-deleted`: warnings, errors under rigor regulated; a `waiver` row lifts a `check` — never conflicts, secrets or forbidden files) | Implement tail; final review (phase 5.5) |
| `lint_artifacts` | Each finding names its `rule`; a decisions.md `waiver` quoting the owner turns that rule's errors into warnings (`waived_by`), except the record-integrity findings (`rigor.md`, Waivers). Schema lint of bugs.md / tasks.md / ACs / rounds; probes per [SEAM] and the fixture's probe citation; a recorded failing run per done [TEST] (a RED file or `red_results`), a RED file that shows no failing test, a test that passed in the failing run; `**Tests-by**:` in the tasks.md header with `test_author: fresh` / `other-agent`; rigor and regulated-key rules; the profile keys' rules (reviewer and model, cap decision, finding rows, `Confirm at`, `[DEMO]`, CI summary, images, epic defaults and follow-ups); blocked tasks (a malformed `[BLOCKED` tag, a tag off a task line or a reference that resolves to nothing: errors; a settled reference, the tag on a done task, `env` without `evidence/<task>-env.txt`: warnings) and an open `ask` no task waits on | Before every commit |
| `archive_feature` | Make the folder cold: history entries, verified / superseded bugs, earlier review rounds → `*-archive.md`; once a close document exists, oversized result files and images the project does not commit listed (`evidence_remove` — no evidence file is changed or deleted); refresh context.md | At close, after the change record; on reopen |
| `timestamp` | Real UTC time | Every history entry and evidence file |
| `history_guard` | Is there a fresh history entry for this phase since the last commit? | Pre-commit guard |
| `append_history` | Append a fixed-field, time-stamped, word-capped history entry | End of every phase / bugfix / regression / close |

### Critical MCP Rules

- **`advance_phase`** — only call within the phase skill that owns the transition.
  Never advance a phase from outside its owning skill. Constitution uses
  `project_set_constitution`, not `advance_phase`.
- **`project_set_constitution`** — only call from `spec-kit-constitution` skill
  after writing the constitution file. Never call this from a feature-level skill.
- **Bug tracking is file-based** — `bugs.md` is the single source of truth. The
  MCP server has NO bug tools (removed in adc6b79): bug tools tempted the agent
  to bypass the bugs.md write and user-confirmation step. Bugfix/verify routing
  parses `bugs.md` directly in the skills.
- **A task that cannot complete is tagged, not halted on**: `[BLOCKED: BUG-NNN | D-### | env]` on the open task, every other task goes on, and the agent stops only when `get_next_actions` → `stop` says so (every open task waits on an open `ask` or the environment; the review needs the owner; manual criteria need the user's words).
- **Constitution is project state** — features never check or advance it. The
  `project_status` tool is read-only for all skills except `spec-kit-constitution`.
- **Fallback** — when MCP is not configured, all skills fall back to filesystem
  artifact detection, `date -u` for timestamps and manual id counting.
- **No persistence** — the server keeps no state. What it writes under `specs/` are
  artifacts: `init_feature` (the directory), `append_history`, `acceptance_freeze`
  (`evidence/acceptance-freeze.json`), `archive_feature` (the `*-archive.md` moves) and
  `context.md` (`get_next_actions`). If a tool "succeeds", it means
  the files already prove the state; if it errors, fix the files.

### MCP Error Handling

The server returns JSON with either `{"success": true, ...}` or
`{"error": "...", ...}`. Skills must check for `"error"` key before proceeding.
Common errors:
- `"Feature 'X' not found"` — `specs/X/` does not exist; `init_feature` creates it
- `"Phase mismatch"` — the files put the feature in a different phase than the skill assumed
- `"not on disk"` — the skill claimed an artifact it never wrote
- `"Feature 'X' is closed"` — log an open bug via spec-kit-test to reopen
- `"Prerequisite not met"` — a required artifact is absent, or the close gate lists what is open (every problem, joined by `;`)
- status `close-blocked` — a close document exists but the gate is shut; not a reopen: fix what `close_blocked` lists and close again

---

## Codebase Tour

```
hermes-spec-kit/
├── AGENTS.md                         # ← This file — agent project context
├── README.md                         # User-facing quick start
├── user-guide.md                     # Full workflow documentation
├── design.md                         # Original system design document
├── automation.md                     # Cron job & automation config
├── migration.md                      # Migration notes (old → new formats)
├── .hermes/                          # Project-level Hermes config (if any)
│
├── src/
│   ├── skills/                       # 13 skill .md files + the umbrella (source of truth)
│   │   ├── spec-kit-workflow.md      # Orchestrator — routes to phase skills
│   │   ├── spec-kit-constitution.md  # Phase 0 — project principles
│   │   ├── spec-kit-specify.md       # Phase 1 — feature specification
│   │   ├── spec-kit-clarify.md       # Phase 1.5 — ambiguity resolution
│   │   ├── spec-kit-plan.md          # Phase 2 — implementation planning
│   │   ├── spec-kit-tasks.md         # Phase 3 — task breakdown
│   │   ├── spec-kit-review.md        # Phase 3.5 — quality review
│   │   ├── spec-kit-implement.md     # Phase 4 — TDD implementation
│   │   ├── spec-kit-test.md          # Phase 5 — bug tracking
│   │   ├── spec-kit-summarize.md     # Phase 6 — close/summary
│   │   ├── spec-kit-refresh.md       # Standalone — artifact reconciliation
│   │   ├── spec-kit-discovery.md      # Standalone — discovery before an epic (design ⇄ devil's advocate, spikes); optional discovery_dir
│   │   ├── spec-kit-epic.md          # Standalone — epic plan (time: many features, one goal); optional epics_dir
│   │   ├── spec-kit-design.md        # Standalone — module design doc + `design map` (system view, module split, docs, ADRs); optional design_dir
│   │   └── spec-kit/
│   │       └── SKILL.md              # Umbrella skill — overview only
│   ├── templates/                    # 25 template files (*-template.md)
│   │   ├── spec-template.md
│   │   ├── plan-template.md
│   │   ├── tasks-template.md
│   │   ├── constitution-template.md
│   │   ├── bugs-template.md
│   │   ├── close-template.md
│   │   ├── change-record-template.md       # the auditor's one page, written at close
│   │   ├── discovery-brief-template.md · discovery-da-brief-template.md · discovery-design-template.md · discovery-review-template.md · discovery-spikes-template.md · discovery-spike-template.md
│   │   ├── epic-template.md · epic-plan-template.md · epic-features-template.md · epic-review-template.md · epics-index-template.md
│   │   ├── design-doc-template.md          # optional document types (epics_dir / design_dir)
│   │   ├── data-model-template.md
│   │   ├── research-template.md
│   │   ├── AGENTS-template.md
│   │   ├── git-conventions-template.md
│   │   └── gitignore-template.md
│   ├── scripts/spec-kit-log.sh · spec-kit-history.sh · spec-kit-capture.sh   # no-MCP history appender · git timeline when history is off · writes an evidence file from a command
│   └── references/                   # 11 shared files + skills/ (full procedures — the delta over SKILL.md)
│       ├── preflight.md              # Pre-action self-check + commit procedure + no-overwrite rule
│       ├── commits.md                # Commit messages per skill (history entry first)
│       ├── history-tracking.md       # history.md: when kept (history: always|large|never, spec override), format, guard
│       ├── rigor.md                  # mvp / standard / regulated, process levels P1–P3, the profile keys table, the floor
│       ├── compliance.md             # compliance: baseline — security level, [SEC] tasks, gates
│       ├── sizing.md                 # S / M / L — leaner workflow and artifacts per tier; evidence never shrinks
│       ├── evidence.md               # Oracles, evidence files (every tier), status vocabulary
│       ├── acceptance.md             # AC ids, verify levels, freeze, the acceptance loop
│       ├── constitution-principles.md # 12 principles × 3 options with pros/cons
│       ├── constitution-detection.md # Brownfield detection tables (loaded only for brownfield)
│       └── constitution-greenfield.md # Free-text inference, wizard, architecture options (greenfield only)
│
├── spec-kit-mcp-server/              # MCP server (Python, FastMCP)
│   ├── server.py                     # the MCP tools only — thin: derive, call the package, return JSON (mcp SDK <2)
│   ├── speckit/                      # the logic, no mcp import; one responsibility per module:
│   │   ├── core.py                   #   constants, paths, git, JSON
│   │   ├── settings.py               #   git-conventions / merge-checklist / constitution: rigor, keys, profile, delivery
│   │   ├── artifacts.py              #   parsers of bugs, tasks, ACs, decisions, test results
│   │   ├── epics.py · gitstate.py · freeze.py · review.py · state.py · project.py · discovery.py
│   │   ├── loop.py                   #   the loop report: commits by kind, landing commits, lines by class; on top of review, imported by server.py only
│   │   ├── lint.py                   #   one function per rule + the RULES registry (add a rule = add a function)
│   │   └── scan.py                   #   one function per diff check + the CHECKS registry
│   ├── test_units.py                 # unit tests of speckit, < 1 s; its tool-level checks need the Python with the mcp SDK
│   ├── test_workflow.py              # MCP integration tests in temp git projects
│   ├── test_skills.py                # skill/template/reference integrity checks
│   ├── test_server.py                # Runs test_units.py + test_workflow.py
│   └── README.md                     # MCP server docs
│
├── scripts/
│   ├── install.sh                    # Installs skills + templates + MCP to ~/.hermes/
│   └── uninstall.sh                  # Full clean uninstall
│
├── research/
│   └── sdd-2026.md                   # Industry research on SDD (June 2026)
│
└── specs/                            # Demo/test feature artifacts (not installed)
    ├── bug-life/
    ├── reopen-test/
    └── ...
```

---

## Installation & Testing

### Installing

```bash
./scripts/install.sh
# Then in Hermes: /reload-skills && /reload-mcp
```

The install script:
1. Copies each `src/skills/*.md` → `~/.hermes/skills/<name>/SKILL.md`
2. Copies umbrella `src/skills/spec-kit/SKILL.md` → `~/.hermes/skills/spec-kit/SKILL.md`
3. Copies templates to `~/.hermes/skills/spec-kit/templates/`
4. Copies references to `~/.hermes/skills/spec-kit/references/` (incl. `references/skills/` — the full per-skill procedures)
5. Copies MCP server to `~/.hermes/skills/spec-kit/mcp-server/server.py`
6. Auto-configures `~/.hermes/config.yaml` with MCP server entry
7. Cleans up old skill formats (flat `.md` files, renamed/obsolete directories)

**Claude Code edition** — `./scripts/install-claude.sh` generates
`~/.claude/skills/<name>/SKILL.md` from the SAME `src/skills/*.md` (frontmatter
reduced to `name`/`description`/`argument-hint`; `terminal`→`Bash`,
`write_file`/`patch`→`Write`/`Edit`, `read_file`→`Read`, `search_files`→`Grep`/`Glob`,
`skill_view`→`Skill`, `mcp_spec_kit_*`→`mcp__spec-kit__*`; `spec-kit/references/…`
paths resolved to `~/.claude/skills/spec-kit/references/…`), symlinks
`references/`, `templates/`, `mcp-server/` and per-skill `references/` to
`~/.hermes/skills/…`, and runs `claude mcp add -s user spec-kit …`. The transform
lives in that one script — when you add a Hermes tool name or a new shared path to
a skill, extend the `subs` table there and re-run both installers (`install.sh` first — the
Claude installer refuses a Hermes tree that differs from `src/`; `--from-src` copies instead).
`test_skills.py` (`test_claude_edition_parity`, `test_hermes_paths_resolve`) keeps both editions
in parity. Never edit `~/.claude/skills/spec-kit*/SKILL.md` by hand.

### Testing

Three suites, all in `spec-kit-mcp-server/`:

| Suite | What it covers | Needs |
|---|---|---|
| `test_units.py` | the `speckit` package imported directly: globs, the settings and artifact parsers (fail-closed header keys, bug statuses), the freeze digest and the failing-run record, the close gate and derived status, the regulated lint rules, the diff scan's detectors, the package layering; with the mcp SDK also the tool guard and `acceptance_freeze(red_results=…)` | system Python (tool-level checks: the mcp Python) |
| `test_workflow.py` | every tool over stdio against temp projects: phase derivation, gates per rigor and key, review cap, lanes, acceptance matrix, freeze, diff scan, epics, close facts | the mcp Python |
| `test_skills.py` | skills and templates: frontmatter, ≤ 60 lines, bracketed section names resolve, every server key documented once, tool names in the docs exist, the Claude Code edition is generated and in parity | the mcp Python |

**Run all** with the Python that has the mcp SDK (unit tests first — they take under a second;
under a Python without the SDK `test_units.py` still runs but skips its tool-level checks):
```bash
cd spec-kit-mcp-server && ~/.hermes-venv/bin/python3 test_units.py && ~/.hermes-venv/bin/python3 test_workflow.py && ~/.hermes-venv/bin/python3 test_skills.py
```
A new lint rule or diff check is a new function in `speckit/lint.py` / `speckit/scan.py` added to
its registry; a new setting is a `KEY_SPECS` entry in `speckit/settings.py`. `server.py` holds no
rule. Modules import downwards only (`test_units.py` checks there is no cycle and no mcp import).

### Skill shape (one screen + full procedure)

Each `src/skills/<skill>.md` is a one-screen checklist (≤ 60 lines, validated by
`test_skills.py`; the whole skill set stays under ~98k tokens, 400 KB): phase, persona, purpose, before-writing checks, steps, done-when
gates, next. The complete procedure lives in `src/references/skills/<skill>.md`
and is read on demand. Edit both when behaviour changes; the checklist is what
the agent holds in context across a long phase, the reference is the detail.
Phase skills do not load `spec-kit-workflow`; preflight carries the guardrails
and the MCP phase card carries the state.

### After modifying skills/templates

Run validation tests before committing to catch:
- Broken YAML frontmatter
- Missing template/reference references
- Cross-skill link rot
- Phase number mismatches
- Missing preflight or workflow references

---

## Conventions & Rules

### File Naming

| Entity | Convention | Example |
|--------|-----------|---------|
| Feature ID | `NNN-kebab-case-name` | `003-user-auth` |
| Feature branch | `feat/NNN-name` or `fix/NNN-name` | `feat/003-user-auth` |
| Skill file | `spec-kit-<phase>.md` | `spec-kit-implement.md` |
| Skill directory | `<name>/SKILL.md` | `spec-kit-plan/SKILL.md` |
| Template | `<name>-template.md` | `spec-template.md` |
| Reference | `<name>.md` | `preflight.md` |
| Evidence dir | `specs/<feature>/evidence/` | per-feature, committed |
| Assumptions log | `specs/<feature>/decisions.md` | per-feature; unanswered ASKs as assumptions, rulings quoted; a blocking question still open is kind `ask`, and the tasks that depend on it carry `[BLOCKED: D-###]`; kind `waiver` lifts one lint rule or diff_scan check for this feature, quoting the owner |
| (legacy) State file | `specs/.spec-kit/state.json` | ignored since v3 — delete + gitignore |

### Git Conventions

- **Design phases (1-3)**: sizes S and M — ONE commit `spec(phase-1-3)` with spec, plan and
  tasks, made by the tasks skill (specify, clarify and plan do not commit). Size L — one commit
  per phase. The constitution commits on its own.
- **Implementation (Phase 4)**: One commit per implement sub-phase (process level P1: the
  implementation in one commit). All tests RED first, `[SEAM]` tasks probed against the real
  system first, all code GREEN (run saved), then commit. Which RED files are saved is the
  process level's call (`rigor.md`); the failing run may also be taken with the implementation
  reverted and recorded with `acceptance_freeze(red_results=…)`.
- **The PR**: one per feature, opened after the close — or as a draft at the end of implement
  when the review needs the PR, marked ready after the close.
- **Bugfix sub-rounds**: Separate phase commits by default (`bugfix`);
  opt-in batch via `quickfix`.
- **Phase 6 close**: ONE commit — patched spec/plan + close.md.
- **Never --no-verify**: hooks are the project's guardrails; fix a hook that
  blocks a spec artifact instead of bypassing it.
- **One commit per phase, documentation included**: status-only document
  changes (task [X], bug status, evidence) ride the phase's
  code commit; only requirement/design-intent changes are committed first.
- **Commit messages**: Follow `commits.md`; the history.md entry is appended first.
  Template: `spec(phase-N): [feature] description` for spec phases,
  `feat:` / `fix:` for code phases.
- **Branch guardrails**: Block git operations on main/master. Preflight check #1
  enforces this.

### Evidence of Done (Universal)

`src/references/evidence.md`. The agent's own statement is never evidence. Gates
name an oracle: `user`, `ci:<run-id>`, `review:<other-agent>`; claims carry
`output:`/`probe:` files under `specs/[feature]/evidence/`. Bug statuses:
`open → in-progress → claimed → verified(+Verified-by)`; the implementing agent
never sets `verified`. History records `Implemented-by`; review labels itself
`review:<agent>` or `self-review`. With two agents installed, the implementer
does not review.

### Additive-Only Rule (Universal, All Phases)

**Never overwrite a spec artifact that already has substantive content.**
Every modification must be additive (append new sections, insert new entries)
or targeted-edit (update specific lines/fields).

- **Allowed**: Append new FR-###, mark tasks [X], change bug status,
  insert new sections, patch specific lines.
- **Forbidden**: Delete existing entries, renumber IDs, reformat entire file,
  replace >50% of lines.
- **Exception**: First creation (file doesn't exist yet) — may write from template.
- **Exception**: `plan.md` `## Current Design` is REGENERATED at close (and by
  refresh) — the one section that is replaced. Bugfix rounds append dated
  ADR-style sections under `## Rounds (ADR log)` and name what they supersede.
- **history.md is append-only**: never edit or delete past entries; the close copies its timeline into `change-record.md`.

Preflight.md section 3 enforces this with a 50-line threshold check.

### Template Path Convention

All skills reference templates as `spec-kit/templates/<name>-template.md` —
NOT bare paths like `templates/<name>.md`. This ensures correct resolution
regardless of Hermes profile or working directory.

### AGENTS.md Downstream Guidelines

When a consumer project uses spec-kit, their `AGENTS.md` should contain:
- Which spec-kit skills are available
- Active spec directories (features in progress)
- Project tech stack and build commands
- Project-specific conventions

AGENTS.md should NOT contain:
- Trigger phrase lists (belong in skill files)
- Routing tables (belong in workflow skill)
- Phase diagrams (belong in user guide)
- Bugfix loop mechanics (belong in skills)

The template at `src/templates/AGENTS-template.md` provides the starter.

---

## Key Design Decisions (with Rationale)

| Decision | Rationale |
|----------|-----------|
| **Constitution is mandatory bootstrap** (project-level), not per-feature | The constitution defines project-wide principles. Once it exists, all features implicitly operate under it. Per-feature blocking was a category error that caused the LLM to suggest running constitution mid-feature. |
| **Constitution is injected as guidance, enforced by review** | Phase skills receive constitution principles as context and use them as guidance. They never gate or block on constitution. The review skill is the designated enforcement point — it checks alignment and reports findings, but doesn't block. |
| **Phase 6 is mandatory** | Prevents feature accretion and half-finished work. Every feature gets a close audit. |
| **Additive-only artifacts** | Prevents AI from accidentally destroying work. The only safe mutation mode for AI-generated content. |
| **S and M commit spec + plan + tasks once; L per phase** | A small feature's framing is one reviewable unit; a large one is checkpointed per phase so the user can amend without losing prior work. |
| **Phase-level TDD** | Scales TDD to feature level. One RED→GREEN cycle per implement sub-phase, not per function. |
| **TDD mode comes from the constitution** (Principle 1 + rigor), not asked per feature | Not all projects benefit from test-first, but the answer is a project rule. Test-after still proves a test can fail: the failing run with the implementation reverted. |
| **Quality checks are the project's, not the toolkit's** | `checks:` in the merge checklist names any command (formatter, type checker, linter, architecture tests), when it runs (phase / tail / review) and whether it blocks. The server never runs it: it reads the saved output's first line (`RESULT: PASS \| FAIL`) in the gate, lint and the diff scan. |
| **Tests are checked, not trusted** | The same agent writes code and tests. The failing run is recorded (`red_results`), the diff scan reports skipped / removed / deleted tests, and `test_author` (optional) hands the acceptance and security tests to an agent that sees the spec, not the implementation (`**Tests-by**:`). |
| **One umbrella regression task** | Individual bugs would create noise. A single BF-REGRESSION-001 task covers the regression round. |
| **MCP is optional** | Keeps the skill set usable even without MCP infrastructure. The filesystem is always available. |
| **Project state separate from feature state in MCP** | Prevents the constitution from being treated as a per-feature phase. Clean separation of concerns between project bootstrap and feature lifecycle. |
| **11 purposes × 44 architectures + traits** | Covers the software landscape (incl. data / ML, systems, business platforms, host plugins) while each question stays short; an *Other* path for the rest. |
| **Free-text + guided + brownfield** | Three modes for three user contexts — fast (free-text), thorough (guided), or detected (brownfield). |
| **Separate workflow skill** | Prevents routing logic from mixing with phase execution logic. Each skill stays focused. |
| **history.md append-only** | The process record that survives the squash-merge; `change-record.md` at close copies it for the auditor. |

---

## Working on This Repo — Common Tasks

### Adding a new template

1. Create `src/templates/<name>-template.md` with YAML frontmatter
2. Add the filename to `EXPECTED_TEMPLATES` in `test_skills.py`
3. Update relevant skills to reference the new template
4. Run validation tests
5. Run `./scripts/install.sh` to deploy

### Adding a new reference

1. Create `src/references/<name>.md` with relevant content
2. Add the filename to `EXPECTED_REFERENCES` in `test_skills.py`
3. Update skills to reference (`spec-kit/references/<name>.md`)
4. Run validation tests
5. Run `./scripts/install.sh` to deploy

### Modifying a skill

1. Edit `src/skills/<name>.md` — never edit `~/.hermes/skills/` directly
2. Update frontmatter version if making substantive changes
3. Run `test_skills.py` to validate cross-references and structure
4. Run `./scripts/install.sh` to deploy
5. Verify with `skill_view(name='<skill-name>')` in Hermes

### Modifying the MCP server

1. Edit `spec-kit-mcp-server/server.py` (the tools) or `spec-kit-mcp-server/speckit/` (the logic)
2. Run `test_units.py` and `test_workflow.py` to verify state machine integrity
3. Run `test_skills.py` to verify no skill reference breakage
4. Run `./scripts/install.sh` to deploy
5. If adding tools: update the AGENTS.md tool table AND the MCP section in
   `src/skills/spec-kit/SKILL.md` AND `spec-kit-mcp-server/README.md`

### Adding a new feature (for spec-kit itself)

Follow the spec-kit workflow! This repo uses its own skills:
1. Ensure constitution exists (`specs/constitution.md`)
2. Create spec (`specs/NNN-name/spec.md`)
3. Plan, task, implement, test, close
4. Branch: `feat/NNN-kebab-name`

---

## Important Guardrails (CAUTION)

0. **Read first, build second.** When a skill or template mirrors an existing system (upstream spec-kit, a project's ADR or review format), read its actual design docs, templates and workflows before writing — never build a simplified approximation from memory.

1. **Never restructure existing working skills without explicit user consent.**
   One new file = one new file. Refactoring skills is a conversation, not an action.
2. **Never delete content from spec artifacts.** The additive-only rule is universal.
3. **Never run git operations on main/master.** Preflight check #1 enforces this.
4. **Never advance a phase outside its owning skill.** Only the phase skill that
   produces the transition artifact may call advance_phase.
5. **Never overwrite ~/.hermes/skills/ with partial installs.** Always run the
   full `./scripts/install.sh`.
6. **Never edit installed files in ~/.hermes/skills/.** Edit source files in
   `src/` and reinstall.
7. **Pre-flight self-check is not optional.** Branch, mode, logged bug, phase card, history —
   run them before every action.
8. **When in doubt about the current state, run `get_feature_state` or
   `project_status` (MCP), or scan the artifact directory.** Do not guess.

---

## Communication Style

Concise. Show commands over explanations. Confirm before destructive operations.
Ask for clarification when blocked. When reporting errors from MCP or tests,
include the raw error message so the user can diagnose.

For downstream project AGENTS.md templates, keep routing mechanics out — only
project-specific context belongs there.
