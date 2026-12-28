# Hermes Spec-Kit: User Guide

Spec-driven development for Hermes Agent. Every feature starts with a
specification — not a line of code — and progresses through planning,
task breakdown, TDD implementation, testing, and a mandatory close phase.
Three development modes span the full feature lifecycle: forward development
(specify), bugfix loop, and reopen for closed features.

This guide covers installation, the core workflow, the reopen flow for closed features, and
day-to-day usage.

---

## Table of Contents

1.  [What is Spec-Kit?](#what-is-spec-kit)
2.  [Quick Start: Your First Feature](#quick-start-your-first-feature)
3.  [Three Development Modes](#three-development-modes)
4.  [Constitution Decision Tree](#constitution-decision-tree)
    - [Level 1: Purpose (11 options)](#level-1-purpose-11-options)
    - [Level 2: Architecture (44 options)](#level-2-architecture-44-options-across-11-purposes)
    - [Level 3: Technology Choices](#level-3-technology-choices)
    - [Purpose-to-Principle Defaults](#after-level-3-purpose-to-principle-defaults)
    - [Monorepo Mode](#monorepo-mode)
    - [Free-Text Mode](#free-text-mode-description--constitution)
    - [Brownfield Shortcut](#brownfield-shortcut)
5.  [Reopen Mode: Fixing Closed Features](#reopen-mode-fixing-closed-features)
6.  [Phase Reference](#phase-reference)
    - [Discovery: before an epic](#discovery-before-an-epic)
7.  [Branch Strategy](#branch-strategy)
8.  [Git Commit Conventions](#git-commit-conventions)
9.  [Spec Health Score](#spec-health-score)
10. [MCP Server](#mcp-server)
11. [Troubleshooting](#troubleshooting)
12. [Reference Tables](#reference-tables)

---

## What is Spec-Kit?

Spec-kit is a structured workflow for building features with an AI agent.
Instead of saying "build a login system" and hoping the agent gets it right,
you guide it through seven phases — from specification through close — with
checkpoints, guardrails, and review gates. Three modes cover the full feature
lifecycle: forward development (specify), bugfix loop, and reopen for closed features.

The constitution phase (Phase 0) adapts to how you work: describe your
project in a sentence (free-text mode), walk through an interactive wizard
(guided mode), or let the agent auto-detect from existing code (brownfield
mode).

**Who is this for?**
- Developers who want AI-written code they can trust
- Anyone tired of agents that go off-track or leave incomplete features
- Teams that need audit trails and reproducible builds

**What problem does it solve?**
- Unconstrained agents produce wrong, incomplete, or hard-to-maintain code
- Without a spec, the agent doesn't know what "done" looks like
- Without phases, the agent skips planning and jumps straight to coding
- Without close, features accumulate half-finished

**What tools does it add?**
- 14 spec-kit skills in `~/.hermes/skills/` — respond to `spec-kit` prefix, `speckit` prefix,
  and natural language phrases
  (e.g. `"speckit plan 001-user-auth"`, `"spec-kit plan 001-user-auth"`, or
  `"plan the implementation for 001-user-auth"` all trigger the same skill)
- Templates in `~/.hermes/skills/spec-kit/templates/`
- Reference files in `~/.hermes/skills/spec-kit/references/` (preflight, commits, history tracking, rigor, sizing, evidence, acceptance, compliance)
- A `specs/` directory in your project for feature artifacts
- An optional MCP server (`mcp_spec_kit_*` tools) for deterministic state management
  — auto-configured by install.sh, activates with `/reload-mcp`

---

## Quick Start: Your First Feature

This walkthrough builds a simple user authentication feature from scratch.
Follow along in a real project to see how the workflow works.

### Before you begin

```bash
# Install spec-kit
cd /path/to/hermes-spec-kit
./scripts/install.sh

# In your project
mkdir specs/
git checkout -b feat/001-user-auth
```

### Step 1: Create the spec

```
hermes -s spec-kit-workflow

You: "Create a spec for user authentication with email and OAuth2"

Agent: Asks clarifying questions:
  - "What fields on the user model?"
  - "Password requirements?"
  - "OAuth2 providers?"
  - "Session expiry?"

You: Answer each one. The agent writes specs/001-user-auth/spec.md
```

The spec document captures functional requirements (`FR-001`), success
criteria, user scenarios, entities, and edge cases. No code yet.

### Step 2: Plan the architecture

```
You: "Plan 001-user-auth"

Agent: Generates plan.md, data-model.md, research.md
  - Database schema for users table
  - Auth flow (login, register, token refresh, logout)
  - API routes and contracts
  - Security considerations (password hashing, rate limiting)
```

### Step 3: Break down into tasks

```
You: "Generate tasks for 001-user-auth"

Agent: Reads the TDD mode from the constitution (Principle 1 and the rigor) —
       it is not asked per feature.
       Generates tasks.md with phases:
  Phase 1: User model and database
  Phase 2: Registration and password hashing
  Phase 3: Login and JWT tokens
  Phase 4: OAuth2 integration
  Phase 5: Session management
  Each phase has [TEST] tasks before implementation tasks.
```

For sizes S and M you do not ask for the plan and the tasks: once you confirm the spec the
agent writes both and commits spec + plan + tasks once (`spec(phase-1-3)`). Size L commits
each phase on its own.

### Step 4: Implement phase by phase

```
You: "Implement 001-user-auth"

Agent:
  - Spec, plan and tasks are already committed (S / M: one commit; L: one per phase)
  - Phase 1: Writes user model tests (RED) → implements (GREEN) → commits
  - Phase 2: Registration tests → code → commit
  - ... continues through all phases (process level P1: the implementation is one commit)
  - Tail: sync with the base branch, regenerate derived files, the changed lanes' checks
  - Then the acceptance round and the final review, in the order `acceptance_run` sets
```

### Step 5: Test and log bugs

```
You: "Test 001-user-auth"

Agent: Runs tests, exercises the API, logs any bugs to bugs.md
  BUG-001: OAuth2 callback missing state parameter (severity: major)
  BUG-002: Password reset token expires too early (severity: minor)
```

### Step 6: Fix bugs

```text
You: "bugfix 001-user-auth"

Agent: Auto-chains:
  Plan → Tasks → Implement → Test → prompts for Close
  Each fix gets a commit:
    fix: BF-001 - add state parameter to OAuth2 callback
    fix: BF-002 - extend password reset TTL to 1 hour

**If new bugs are discovered during a fix round**:
  They're logged in bugs.md separately, not fixed inline.
  After the current round completes, you have two choices:

  1. "bugfix 001-user-auth" — FULL phase sequence with separate
     commits at each phase:
       spec(phase-2): 001-user-auth bugfix plan (BUG-003)
       spec(phase-3): 001-user-auth bugfix tasks (BUG-003)
       fix: BF-003 - apply the fix

  2. "quickfix 001-user-auth" — BATCHED for trivial fixes
     (config typos, obvious one-liners). Plan section + tasks
     entry + fix in one commit:
       fix: BF-003 - description (plan+tasks+fix)
     Plan ref and task entry still exist — only commit
     granularity is reduced. User explicitly opts in.
```

### Step 7: Close the feature

```
You: "Close 001-user-auth"

Agent: Generates close.md with spec health score
  Calculation: which FRs are fulfilled, which were deferred
  Health: 94% — minor gap (rate limiting deferred to separate feature)
  Patches spec.md to document the intentional deviation
  Commits: spec(phase-6): 001-user-auth close (health: 94%)
```

Feature is complete. 30 minutes of interaction, fully traceable from spec
to closing commit.

---

## Three Development Modes

Spec-kit has three modes, each suited to a different level of uncertainty:

| Mode | When to use | How it runs | User involvement |
|------|-------------|-------------|-----------------|
| **Specify** (default) | You know what you want — low uncertainty | Starts with constitution decision tree (11 purposes × 44 architecture options). Then a linear forward phase sequence: Specify → Clarify (opt) → Plan → Tasks → [Review] → Implement → Test → [Review] → Close | Manual — you say "plan", "implement", etc.; sizes S and M chain plan and tasks once you confirm the spec |
| **Bugfix** | You have a working feature with known bugs | Auto-chains Plan→Tasks→Implement→Test once you say "bugfix". If new bugs are discovered mid-round, they're logged separately and the next round runs the full plan→tasks→implement cycle (separate commits per phase). For trivial fixes, "quickfix [feature]" batches plan+tasks+fix in one commit (user explicitly opts in). | Minimal — inner loop is automatic |
| **Reopen** | A closed feature needs more fixes | Creates bugfix branch from main, preserves original close data, routes through bugfix loop | Additive-only edits; must close again after fixes |

Phase sequence for each mode:

| Mode | Sequence |
|------|----------|
| **Specify** | `Constitution → Specify → Clarify (opt) → Plan → Tasks → [Review] → Implement → Test → [Review] → Close` |
| **Bugfix** | `Test → [Clarify if needed] → Plan → Tasks → Implement → Test → Close` |
| **Reopen** | Deep dive below → |

Reopen has a full walkthrough in the dedicated section below.

|---

## Constitution Decision Tree

Every spec-kit project starts with a **constitution** — a set of project-wide
principles that guide all future features. The constitution phase (Phase 0)
uses a 3-level decision tree to narrow from general purpose to specific
technology choices, then maps those choices to weighted defaults for each of
the 12 project principles.

The skill auto-detects whether the project already has code (**brownfield
mode**) or is starting fresh (**greenfield mode**). For greenfield projects,
two input methods are offered:

- **Free-text description**: User describes the project in a sentence
  (e.g. "React Native mobile app for fitness, small team, Firebase"). The
  agent maps the description to a purpose (A-K), architecture option (A1-K3), traits,
  technology choices, and principle defaults automatically. The user reviews
  the inference table and may accept or correct any item. Total time: ~30 seconds.
- **Guided wizard**: Interactive 3-level decision tree with tradeoffs at
  each level. The agent walks through Purpose → Architecture → Tech → principles.
  Total time: ~5-10 minutes.

<!-- brownfield description stays the same -->

- **Brownfield**: Scans the project root for `package.json`, `pyproject.toml`,
  `go.mod`, `Cargo.toml`, `Gemfile`, `build.gradle`, `*.csproj`, `Dockerfile`,
  test configs, CI configs, database migrations, lint configs — 60+ detection
  patterns. Pre-fills ⭐-marked defaults for every principle based on what's
  detected.
- **Greenfield**: Guides the user through every choice, recommending purpose-
  specific defaults at each level.

### Level 1: Purpose (11 options)

The first question is always: *"What is this project's primary purpose?"*

| Code | Purpose | Examples | Weighs most |
|------|---------|----------|-------------|
| **A** | Applications & Services | SaaS, web / mobile backend, APIs, workers, AI apps | Integration tests, architecture, defensive errors |
| **B** | Content Site | Marketing site, blog, docs | Publishing speed, Core Web Vitals |
| **C** | Native / Desktop Client | iOS, Android, desktop (Flutter, Tauri, Qt) | UI tests, crash-free, store review |
| **D** | Library / SDK | npm / PyPI / NuGet package, Rust crate, smart contract | Public API, exhaustive tests, docs |
| **E** | Infrastructure / CLI / DevOps | CLI, IaC, CI pipeline, MCP server | Composability, static binaries |
| **F** | Game / XR | Unity / Unreal / Godot game, WebGL, VR / AR | Frame budget, playtesting |
| **G** | Extensions & Integrations | Browser extension, VS Code / JetBrains plugin, Office add-in, Slack / Teams bot | Host APIs, permissions, store review |
| **H** | Research, Data & ML | Notebooks, data warehouse / dbt, model training and serving | Reproducibility, data quality, evals |
| **I** | IoT / Embedded | Firmware, embedded Linux, connected device fleets | No hotfix once flashed, hard limits |
| **J** | Systems Software | Kernel, driver, database engine, compiler, HPC | Memory safety, fuzzing, performance gates |
| **K** | Business Platform | Salesforce, Dynamics / Power Platform, SAP, ServiceNow | Vendor limits, release cadence, metadata deploys |

Nothing fits → **Other**: the agent takes the closest purpose, writes three options of its own
and marks them *(not from the reference tables)* in the constitution.

### Level 1.5: Project traits

One multi-select question that adjusts the defaults (the stricter option wins):

- **Runs where** — multi-tenant SaaS, single-tenant, on-prem, local-first / offline, edge
- **Regulated domain** — none, personal data, finance, health, safety-critical, EU AI Act high-risk
  (safety-critical → Testing, Review, Docs and Error handling A; regulated or personal data →
  suggests `compliance: baseline`)
- **Lifecycle** — prototype, product, modernization (characterisation tests first, strangler-fig
  target, an ADR for the cut-over)

Each option comes with pros/cons so the user understands tradeoffs before
committing.

**Monorepo check**: After picking a purpose, the agent asks whether this
is a multi-project monorepo (e.g., one repo containing a web app + mobile
app + shared library). If yes, Levels 1-3 run independently per sub-project,
and the constitution gets a `Projects` table at the top.

### Level 2: Architecture (44 options across 11 purposes)

Based on the chosen purpose, the agent presents architecture options.
Each option has a description, pros, cons, and best-use guidance; ⭐ marks the 2026 default
for the purpose (refreshed 2026-11).

**A — User-Facing App**: Monolith (A1), Modular Monolith ⭐ (A2),
Microservices (A3), Serverless — functions or scale-to-zero containers (A4),
AI-native / Agentic — model gateway, retrieval, tools, evals (A5),
Event-driven / Workers / Streams (A6)

**B — Content Site**: Static / Islands ⭐ (B1), Headless CMS + SSG (B2),
Lightweight Backend (B3)

**C — Native / Desktop Client**: Native Platform (C1), Cross-Platform ⭐
(C2), Web Wrapper (C3)

**D — Library / SDK**: Zero-Dependency (D1), Curated ⭐ (D2),
Umbrella/Multi-Package (D3), Smart Contracts (D4)

**E — Infra / CLI / DevOps**: Single Binary ⭐ (E1), Multi-Binary (E2),
Plugin-Based (E3), Declarative / Pipeline (E4), MCP Server / Agent Tool (E5)

**F — Game / XR**: Engine-Centric ⭐ (F1), Custom Engine (F2), Web (F3), XR / Spatial (F4)

**G — Extensions & Integrations**: Simple browser (G1), Full MV3 (G2),
Cross-Browser ⭐ (G3), Host Plugin / Bot — IDE, Office, Figma, Slack / Teams, SaaS marketplace (G4)

**H — Research, Data & ML**: Single Notebook (H1), Notebook + Modules ⭐ (H2),
Package + Notebooks (H3), Data Platform (H4), ML Training & Serving (H5)

**I — IoT / Embedded**: Bare-Metal / RTOS (I1), Linux-Based Embedded (I2),
High-Level Firmware — Arduino / MicroPython (I3), Connected Fleet — devices + cloud + OTA (I4)

**J — Systems Software**: Kernel / Driver (J1), Engine / Runtime / Compiler ⭐ (J2),
Scientific / HPC (J3)

**K — Business Platform**: Configuration / Low-code ⭐ (K1), Platform Code (K2),
Marketplace App (K3)

### Level 3: Technology Choices

With purpose + architecture settled, the agent brackets recommended
languages and frameworks. Examples:

- **A1 (Monolith web app)**: Rails 8, Laravel, Django, ASP.NET Core, Next.js / SvelteKit
- **A5 (AI-native app)**: Python (FastAPI + LangGraph / Pydantic AI), TypeScript (Vercel AI SDK), C# (Microsoft.Extensions.AI) + an eval harness
- **C1 (Native client)**: Swift (SwiftUI), Kotlin (Compose), C# (WinUI 3), C++ (Qt 6)
- **F1 (Engine-based game)**: C# + Unity, C++ + Unreal, GDScript + Godot, Rust + Bevy
- **I1 (Bare-metal IoT)**: C (Zephyr, FreeRTOS, ESP-IDF), Rust (Embassy), C++ (constrained)

Each bracket presents 3-4 options with framework suggestions, pros, and
cons. The user picks one.

### After Level 3: Purpose-to-Principle Defaults

Once purpose, architecture, and tech are known, the agent maps them to
recommended defaults for all 12 constitution principles. Here are the
mappings for each purpose (architecture-independent):

| Principle | A App | B Site | C Client | D Library | E Infra | F Game | G Ext. | H Data/ML | I Embedded | J Systems | K Platform |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 Testing | A/B | C | B | A | B | C | C | C (H4/H5: B) | C | A | B |
| 2 Linting | B | B | B | A | A | B | B | C | A | A | B |
| 4 Dependencies | B | B | B | A/B | A | C | A | C | A | A | B |
| 5 Git workflow | B | A | B | B | A | B | B | A | A | B | B |
| 6 Documentation | B | B | B | A | C | B | A | B | A | A | B |
| 7 Error handling | A | C | A | B | C | A | A | C | A | A | B |
| 8 Performance | B | C | B | B | A | A | A | C | A | A | B |
| 9 Code review | A/B | C | A | A | B | B | A | C | A | A | A |
| 10 Database | A (if DB) | — | — | — | — | — | — | A (H4) | — | — | — (vendor) |
| 11 Config/secrets | B | C | B | A | A | C | A | C | B | A | B |
| 12 Dev toolchain | B | B | C | B | C | C | B | A | C | C | B |

Architecture (Principle 3) is always the Level 2 choice. H4 / H5 are the data-product and ML-service
architectures.

Key: A = Strict, B = Pragmatic / Curated, C = Permissive / Minimal,
— = principle not applicable (no database)

The defaults are not shown on their own: they fill **one overview table** — one row per
principle with its recommended option. The agent then walks through the principles one by
one, each with its 3 options (A/B/C) and their pros/cons, and you pick; "confirm the rest"
ends the walk at any point. How much is walked by default follows the rigor:

- **standard / regulated** — every row the rigor does not fix.
- **mvp** — the four key ones (Testing, Architecture, Git workflow, Config / secrets); the
  other rows are recorded as "default (mvp)" and walked on request.
- **regulated fixes four rows** — Testing, Linting, Git workflow and Code review are shown
  with their rule, marked "fixed by rigor regulated" and not asked.

There is no separate "any rationale?" question: a note you write beside a pick is recorded as
its rationale.

### Monorepo Mode

When the user confirms a multi-project monorepo:

1. A `Projects` table is added to the constitution header
2. Each sub-project runs Levels 1-3 independently (different purposes
   and architectures are allowed)
3. Shared principles apply to the PRIMARY sub-project
4. The constitution notes: "Applies to all sub-projects" where broadly
   relevant

### Example Interaction

```
You: "Create a constitution for my-project"

Agent: "No existing project detected — greenfield mode."

Agent presents Level 1:
  "What is this project's primary purpose?"
  A — User-Facing Application
  B — Content Site / Marketing
  …
  I — IoT / Embedded

You: "A — User-Facing Application"

Agent: "Is this a multi-project monorepo?" → "No"

Agent presents Level 2:
  "Given User-Facing App, which architecture?"
  A1 — Monolith
  A2 — Modular Monolith
  A3 — Microservices
  A4 — Serverless

You: "A2 — Modular Monolith"

Agent presents Level 3 language/framework options and you pick one.
Then the agent shows the principles as one table of recommended options
and walks through the open rows (by rigor — see above).

Result: specs/constitution.md with 12 principles and a full Tech Stack
section. Approx 5-10 minutes for a new project.
```

### Free-Text Mode: Description → Constitution

For users who know what they're building and want to skip the wizard, the
free-text mode maps a natural-language project description directly to
purpose, architecture, tech, and principle defaults.

```
You: "Create a constitution for my-project"

Agent: "No existing project detected. Which approach?
         1. Free-text — describe your project in a sentence
         2. Guided wizard — 3 levels of choices with tradeoffs"

You: "1 — Free-text"

Agent: "Describe your project in a few sentences — what are you building,
         what platform, team size, and any key constraints?"

You: "React Native mobile app for fitness tracking, small two-person team,
      want to ship quickly, no backend — Firebase for auth and data"

Agent infers:
  | Inference | Value | Correct? |
  |-----------|-------|----------|
  | Purpose | C — Native / Desktop Client | ✅ |
  | Architecture | C2 — Cross-Platform (React Native) | ✅ |
  | Language | TypeScript (React Native) | ✅ |
  | Testing | B — Pragmatic TDD | ✅ |

Agent: "Does this look right? Say 'all good' to proceed, or correct
         specific items. I'll then show the 12 principles as one table."

You: "All good"

Agent: Shows the principles table (Database skipped, not applicable),
       then walks through the open rows — "confirm the rest" ends it.
```

The key difference: instead of answering 3 levels of questions, the user
writes one sentence and reviews 4-5 inferred values. The principles are
still confirmed the same way (the table, then the walk-through the rigor
asks for) — only the purpose/architecture/tech tree is shortcut.

### Brownfield Shortcut

For existing codebases, most of the decision tree is skipped. The agent
detects the stack from project files and pre-fills all defaults, only
asking the user to confirm or adjust principles that the detection was
uncertain about. This typically takes 1-2 minutes.

---

## Reopen Mode: Fixing Closed Features

Reopen mode is for features that have already been closed (Phase 6 complete)
but need additional bugfixes or small changes. Instead of editing the closed
artifacts in place, reopen creates a fresh bugfix branch and preserves the
original close data, appending a new close entry when fixes are done.

**When to use reopening vs. a new feature:**
- **Reopen** — The change is a bugfix or small add-on to an existing closed feature
- **New feature** — The change is substantial enough to warrant its own spec number

### Walkthrough: Reopen → Fix → Close Again

#### Step 1: Reopen the feature

```text
You: "Reopen 001-user-auth"

Agent:
  - Detects close.md exists → confirms this is a reopen
  - Reads specs/git-conventions.md for reopen_suffix and branch_source
  - Creates branch from main: feat/001-user-auth-bugfixing
    (or reuses existing branch if already created)
  - Checks if bugs.md exists; if not, creates from template
  - Adds an entry to history.md when history is on for the feature (`rigor.md`): "Feature reopened from closed state"
  - Routes to spec-kit-test so you can log bugs
```

#### Step 2: Log bugs

```text
You: "Add bugs to 001-user-auth — password reset token still expires too early"

Agent:
  - Opens bugs.md (additive only — preserves existing entries)
  - Appends BUG-NNN entries for the new issues
  - Reports: "Logged 2 bugs. Say 'bugfix 001-user-auth' to start the fix loop"
```

#### Step 3: Bugfix loop (same as normal bugfix mode)

```text
You: "bugfix 001-user-auth"

Agent:
  - Auto-chains Plan → Tasks → Implement
  - All edits to plan.md and tasks.md are additive — no existing content removed
  - If new content conflicts with existing content (same bug ID, conflicting spec change):
    STOPS and asks how to resolve
```

#### Step 4: Close again

```text
You: "Close 001-user-auth"

Agent:
  - Appends a new close entry to close.md (preserving original)
  - Compares new health score to original
  - Flags any requirements that changed status (e.g., FR-XXX went from
    ✅ Resolved to ❌ Not Done) and asks how to reflect the change
  - Commits: spec(phase-6): 001-user-auth close (reopen)
```

### Key Rules for Reopen

- **Additive-only**: Bugs, tasks, and plan sections are appended, never removed
- **Conflict resolution**: If new content would overwrite existing entries, the agent stops and asks
- **Original close preserved**: The prior close data remains intact — new entries are appended
- **Must close again**: After fixes are verified, the feature must go through Phase 6 again
- **Old branch rules**: Reopen branch uses `{feature_prefix}/NNN-{name}{reopen_suffix}` (default suffix: `-bugfixing`)

---

## Phase Reference
### Phase 0: Constitution
**Skill**: `spec-kit-constitution` · **Trigger**: "Create constitution"
· **Artifact**: `specs/constitution.md`

Project-wide principles and MUST/SHOULD rules. Runs once per project.
Required before specify or plan can proceed — both will block without it.

Uses a **3-level decision tree** to narrow from general purpose to specific
technology choices, then pre-fills the 12 project principles with
purpose-weighted defaults. Three input modes:

- **Brownfield** (existing codebase): Auto-detects language, framework,
  test runner, CI, database, and linting from 60+ detection patterns.
  Pre-fills ⭐-marked defaults — the user confirms or adjusts them.
- **Free-text** (new project): User describes the project in a sentence.
  Agent maps description to purpose, architecture, tech, and principle
  defaults. User reviews the inference table.
- **Wizard** (guided, new project): Walks the user through all 3 levels:
  Level 1 (11 purposes A–K), Level 1.5 (project traits), Level 2 (3–6 architecture options per purpose),
  Level 3 (language/framework bracketing).

Supports multi-project monorepos: after Level 1, asks whether the repo
contains multiple sub-projects. If yes, Levels 1-3 run independently per
sub-project, and the constitution gets a `Projects` table.

**Project documents**: the last step asks the project's **scale** — *small* (no ADR / design /
epic directories) or *platform* (`adr_dir`, `design_dir`, `epics_dir` written to
`specs/git-conventions.md`) — and creates or patches `AGENTS.md`. Platform then runs
**`spec-kit design map`**: brownfield recovers `system.md`, proposes the module split, writes
a design doc per approved module, indexes existing ADRs and proposes `Accepted (retroactive)`
ADRs for decisions the code already embodies; greenfield writes the target `system.md`, the
planned module map and ADRs 0001–0003 from the decision tree. Every step waits for approval.

See the [Constitution Decision Tree](#constitution-decision-tree) section
for a full walkthrough with all 11 purposes, 44 architecture options, and
purpose-to-principle default mappings.

### Phase 1: Specify
**Skill**: `spec-kit-specify` · **Trigger**: "Create a spec for [description]"
· **Artifact**: `specs/NNN-name/spec.md`

Defines WHAT and WHY — no implementation details. The agent adopts a
**curious detail-gatherer** persona, asking clarifying questions to
extract requirements. Captures functional requirements (FR-###), success
criteria, user scenarios, entities, and edge cases.

### Phase 1.5: Clarify (Optional)
**Skill**: `spec-kit-clarify` · **Trigger**: "Clarify [feature]"
· **Artifacts**: `clarify.md`, updated spec.md

Resolves ambiguities through structured Q&A. Max 5 questions per session.
Can run multiple times. Same **curious detail-gatherer** persona.

### Phase 2: Plan
**Skill**: `spec-kit-plan` · **Trigger**: "Plan [feature]"
· **Artifacts**: `plan.md`, `research.md`, `data-model.md`, `contracts/*`

Defines HOW: architecture, data model, API contracts, technology stack,
constitutional gates. The agent adopts a **system architect + philosopher**
persona — thinks about tradeoffs, edge cases, failure modes, and
scalability. May use web search to research libraries or patterns.

### Phase 3: Tasks
**Skill**: `spec-kit-tasks` · **Trigger**: "Generate tasks for [feature]"
· **Artifact**: `tasks.md`

Breaks the design into executable, ordered tasks. Same **system architect +
philosopher** persona. TDD is not asked per feature: it comes from the
constitution's Principle 1 and the rigor (A / B or rigor regulated → TDD;
C → test-after). Only a constitution without Principle 1 makes the agent ask,
once. If TDD is active, `[TEST]` tasks come before implementation tasks within
each phase. With the optional `test_author` key the header names who wrote the
acceptance and security tests (`**Tests-by**:`). Sizes S and M commit spec, plan
and tasks here, as one commit.

### Phase 3.5: Review — Pre-Implement Gate (Optional)
**Skill**: `spec-kit-review` · **Trigger**: "Review [feature]" or
"Quality check [feature]"

READ-ONLY cross-artifact consistency check. Verifies spec/plan/tasks are
coherent before coding begins. The **thorough code auditor** persona checks:

- Spec/plan/tasks coherence and requirement coverage
- Duplication, ambiguity, underspecification
- Constitution alignment
- Naming conventions and documentation completeness
- User-defined checklists

No files are modified — only a report is produced.

### Phase 4: Implement
**Skill**: `spec-kit-implement` · **Trigger**: "Implement [feature]"
· **Artifact**: updated `tasks.md` with completion markers

The core of the workflow. The agent adopts a **disciplined engineer**
persona — follows the plan exactly, no scope creep.

**Flow:**
1. Spec, plan and tasks are already committed (S / M: one commit; L: one per phase)
2. For each phase: write tests (RED) → write code (GREEN) → the project's `phase` checks
   (`checks:` in the merge checklist — formatter, type checker, whatever the project named) →
   commit (process level P1: the whole implementation is one commit)
3. The tail: sync with the base branch (`sync_before_review`), `regen`, the changed lanes' checks
4. Then the acceptance round or the final review, as `acceptance_run` says; a spec without
   ACs runs the full regression (regressions go to the BF-REGRESSION-001 umbrella task)

**The failing run**: what has to be shown is that a test can fail. It is taken before the
implementation is written, or afterwards with the implementation reverted (`git stash` the
implementation files, run, `git stash pop`). `acceptance_freeze(red_results=…)` records it per
AC; it refuses a run in which no acceptance test of the feature fails ("not a failing run"), and
a test that passed in the failing run blocks the close.

**A task that cannot complete** does not stop the feature. The agent tags the open task with
what it waits on and goes on with every other task:

| Tag | It waits on | What happens |
|---|---|---|
| `[BLOCKED: BUG-NNN]` | a bug's fix (the bug is logged first, never fixed inline) | the bugfix chain runs once the other planned tasks are done — the agent does not stop |
| `[BLOCKED: D-###]` | your answer to a blocking question, recorded as an `ask` row in `decisions.md` | everything that does not depend on the answer proceeds; you answer once |
| `[BLOCKED: env]` | an environment that would not start (`acceptance_e2e_ready`, then `run_local`; output saved) | the tasks that need no running product proceed |

The agent stops only when nothing unblocked is left, and then reports each task with what it
waits on. The implement phase holds until then — no tail, review or acceptance round runs for
half a feature. You resolve a blocked task by answering the question, bringing the environment
up, or dropping the task by a ruling (`[X] … dropped — D-###`). With the MCP server,
`get_next_actions` → `stop` gives the same answer at every step: go on, with the next step and
its skill, or stop, with the reason.

**The environment and the pipeline**: before the feature's first end-to-end test the agent checks
`acceptance_e2e_ready` and, if the product is not running, starts it with `run_local` — that key in
the merge checklist is your permission. With `ci_before_pr: required` the tail pushes the branch
(when `always_push` allows it) and reads the pipeline of the head commit, so a red pipeline is met before the
review.

**When the agent pushes** — `always_push` in the git conventions: `true` after each commit · `until-pr` after each commit until a
pull request is open, then once, with the closing commit, so review and acceptance on local checks do not start the pipeline each
time (a run the gate or the review itself needs still gets its push) · `false`, or no such line: you push.

**Test-after / TDD bypass**: with Principle 1 = C (or TDD bypassed) the code comes first and
there is no RED file; the failing run can still be taken by revert.

**Evidence stays small**: sizes S and M keep one failing and one passing run for the whole
feature (size L: per phase); a text evidence file is a summary — command, exit code, totals,
failing tests — not the log; result files are read by the server, not committed. A command's
output is saved by the capture script, not retold by the agent: `spec-kit-capture.sh <feature> <name> -- '<command>'`
runs it and writes `evidence/<name>.txt` — the result from the exit code, the command, the commit and
start time, and the output, cut to fit — see `src/references/evidence.md`.

**External seams**: a `[SEAM]` task starts with a read-only probe of the real system. For an
HTTP / JSON seam the sanitised probe capture is itself the fixture (no personal or production
data); for seams that cannot be replayed the fixture has the probe's shape and names it.

**Who writes the tests**: with `test_author: fresh | other-agent` the acceptance and security
tests are written by an agent that sees the spec and the contracts, not the implementation;
`tasks.md` names it in `**Tests-by**:`.

### Phase 5: Test
**Skill**: `spec-kit-test` · **Trigger**: "Test [feature]"
· **Artifact**: `bugs.md`

Manual bug tracking. The **QA engineer** persona's primary deliverable is
a detailed, structured bugs.md. Every bug must have: steps to reproduce,
expected vs actual behavior, severity, and context. Vague bug reports are
blocked.

**Safety lock**: Bugs are NEVER fixed before being logged. After logging,
say "bugfix [feature]" to start the fix loop.

**Bug format**: Each bug gets an ID (BUG-NNN), severity
(critical/major/minor/trivial), area, steps to reproduce, expected vs actual
result, Requires Clarification flag, and status
(open/in-progress/claimed/verified/superseded — `claimed` is the agent's word, `verified` needs a user, CI or other-agent oracle; see Evidence of Done).

**Plan Ref enforcement**: During bugfix, each open bug must have a Plan Ref
linking to the plan section that addresses it — no Plan Ref, no implementation.

**BF-### task tracing**: Bugfix tasks use `BF-###` prefix. When a bugfix task
supersedes specific original (buggy) tasks, append `[T###-fix]` to trace the
relationship (e.g., `BF-001 [BUGFIX] [T051-fix] Fix validate_cluster_shape`).

### Phase 5.5: Final Review — Merge Gate (Mandatory)
**Skill**: `spec-kit-review` · **Trigger**: "Final review [feature]", "Is [feature] ready
to merge", or "Review [feature]" once every task is done and no bug is open ·
**Artifact**: `review-final.md` (one round per run)

Same skill as pre-implement, auto-detects mode (pre-implement / final / closed-review).
The final review answers four questions and ends with a verdict:

1. **Does the code do what the spec says?** Every FR, success criterion, acceptance
   scenario and edge case → the code (`path:line`) and the test that proves it; contracts
   and data model vs code; unplanned changes.
2. **Does it obey the constitution and project rules?** Every applicable MUST in
   `specs/constitution.md`, every rule in `specs/merge-checklist.md` and AGENTS.md — each
   verdicted with evidence. This is where the constitution is enforced.
3. **Is it good code?** Architecture, error handling, security, data integrity,
   concurrency, duplication, complexity, API surface, current best practice; test quality.
4. **Can it merge?** `diff_scan` (conflicts, secrets, forbidden files, focused tests,
   TODOs) and the checklist commands (build, full tests, lint, format), outputs saved under
   `evidence/final-*`.

**Verdict**: `READY`, `READY-WITH-FOLLOWUPS` (only MEDIUM findings), `AWAITING-OWNER` (no
defect, but the owner's confirmation or a required `**Approved-by**:` is missing — the owner
answers, then a specs-only round) or `NOT READY` (any CRITICAL/HIGH or failing blocking
check). Blocking findings are logged as bugs and go through the bugfix loop; with
`premerge_findings: tasks` they are `BF-###` tasks and a row in the round, fixed as one batch.
Then a new round reviews the delta. The round records the reviewed commit; a later code commit
makes it stale. The close refuses without a fresh READY / READY-WITH-FOLLOWUPS round. Who
reviews is the `final_review` key (`self-check` · `fresh` · `other-model` · `other-agent`); when the reviewer
it asks for is not available the agent stops and asks — a self-review is never relabelled.

### Acceptance criteria and the acceptance loop
Every scenario in spec.md is an acceptance criterion with an id and a verify level:
`**AC-003** (FR-002) Given … When … Then … — Verify: unit`. The level is the lowest that can
prove it — unit, integration, component, e2e (with a reason), command, probe, manual (with a
reason). With `ui_acceptance: e2e` a criterion about the running UI is `Verify: e2e` — run by
the project's e2e platform (Playwright, Cypress), with no reason and no limit of two — and
`manual` stays for what no tool can judge. The plan maps each AC to a harness and test file; its tests are ordinary `[TEST]`
tasks tagged `[AC-003]`, written RED in the implement phase that delivers the behaviour and
then **frozen** (checksummed) so the loop cannot pass by weakening them (`test_freeze`: `hash`,
`diff` or `off`; rigor regulated allows `hash` and `diff`, not `off`).

Every feature with acceptance criteria records one acceptance round in `acceptance.md`, at
every rigor and size; a manual criterion carries your quoted words.

Without `acceptance_run` (or with `before-review`) acceptance comes before the final review:
after the last implement phase, `accept [feature]` runs automatically: the full unit,
integration and component suites (this is also the regression run), this feature's own e2e
specs only if the stack is up (otherwise deferred to the final review — the full e2e suite
never runs in the loop), and any command/probe checks. Results (JUnit XML / TRX) map back to
the ACs by the id in the test name. The result files are read by the server, not committed:
the round's table and a short summary are the evidence (lint warns on a result file over
100 KB or a text log over 20 KB in `evidence/`). Failures become bugs, the bugfix chain runs, and the
acceptance round repeats — until every automated AC passes, or it stops and asks after 5
rounds, no progress, a needed spec or frozen-test change, or a run that cannot execute.

With `acceptance_run: after-review` (what the constitution writes for every rigor) the order is
final review → one fix batch → ONE acceptance round on the final code commit. Nothing comes
after that round to settle what it leaves open, so it does not pass while a criterion is
deferred or a manual criterion has no quoted confirmation from you in its row.

### Rigor (mvp / standard / regulated) — per project
The constitution's first question (Level 0) asks who the project is for: hobby, learning, indie
or a product before launch → **mvp**; startup or established product → **standard**; regulated,
safety-critical or audited changes → **regulated** (forced; it carries `compliance: baseline`
unless the project writes `compliance: none` — regulated change control without the security
profile, which `project_status` and the phase card then state). It is written as `rigor:` in `specs/git-conventions.md` (absent =
standard); `lean` and `strict` in older files read as `mvp` and `regulated`. A spec may raise it
with `**Rigor**:`, lowering needs a ruling. An mvp project records what **graduates** it to
standard; the change applies to features specified after it.

`ceremony = rigor × size`, plus the gates a feature's own content fires (a seam → a probe; with
compliance, the security level):

- **mvp** — trunk allowed, only 4 principles asked, TDD follows Principle 1, default size S, one
  implementation commit, a short final review (one round, then a person decides), no history.md.
  The MVP may be one light epic whose first row is the walking slice.
- **standard** — feature branch, per-phase commits, a fresh-context final review (two rounds).
- **regulated** — the final review by another agent with its model named, a named human for
  size L and Security high, the CI summary committed, a change record at every size (it carries
  the facts block — one page for the auditor), a clean lint to close. Sizes S and M run at the
  normal level (P2); size L at the full one (P3: history.md, RED / GREEN per phase, the full gap
  table). A Security level of medium or high brings the full pre-implement review at any size.

**Waivers.** When a rule cannot be met truthfully in one feature and you accept the gap, say so: the
agent records a `waiver` row in that feature's `decisions.md` — the rule's id (`rule: test_author ·
AC-001`) and your words quoted (`user (2026-12-19): "…"`). That rule's errors become warnings naming
the row, at every rigor; the close lists every waiver in its facts and the change record. It never
lifts what says the record itself is wrong, conflicts, secrets or the close gate's own checks, and
it changes nothing for the project or other features (`references/rigor.md`, Waivers).

**Profile keys.** The constitution writes a set of keys for the chosen rigor into
`specs/merge-checklist.md` and `specs/git-conventions.md`, after showing them as one table. Every
key is optional: an absent key keeps the value in the **Absent** column of the keys table in
`references/rigor.md`, so an existing project changes only when it adds the key.

| Key | What it decides |
|---|---|
| `acceptance_run` | `after-review`: final review → one fix batch → ONE acceptance round on the final code commit |
| `review_max_rounds` | review rounds before a person decides; the cap escalates, it never passes a review |
| `final_review` | `self-check` · `fresh` · `other-model` (a model that implemented nothing — the same family counts) · `other-agent`; the round header names the model |
| `premerge_findings` | `tasks`: a final-review finding is a `BF-###` task and a row in the round, not a bug entry |
| `test_freeze` | `hash` (whitespace ignored) · `diff` (the reviewer reads the change) · `off` |
| `test_author` | optional at every rigor, asked once: `fresh` / `other-agent` — the acceptance and security tests are written by an agent that sees the spec and the contracts, not the implementation; tasks.md names it in `**Tests-by**:` (absent: `self`) |
| `ui_acceptance` | optional; `manual` when absent. `e2e`: UI acceptance criteria are run by the project's e2e platform (`acceptance_e2e`, e.g. Playwright) instead of walked by a person — no per-criterion reason, no limit of two; `manual` stays for what no tool can judge |
| `checks` | optional block: the project's own quality commands in any language — `name: phase \| tail \| review → command [→ block \| warn] [→ paths=…]`. The run is captured by `spec-kit-capture.sh` as `evidence/<phase \| final>-check-<name>.txt` with `RESULT: PASS \| FAIL` first; a failed or never-run `block` check keeps the close gate shut, `warn` is a lint warning |
| `demo_walk` | `e2e`: the project's e2e platform (Playwright, Cypress) walks the slice at the `[DEMO]` task instead of a person |
| `demo_checkpoint` | a `[DEMO]` task ends the first implement phase; assumptions marked `Confirm at: demo` are confirmed there |
| `lanes` | name → paths → commands; a commit re-runs and stales only the lanes it touches; docs never stale a round |
| `trigger_paths` | security / seam / ui / migration paths the diff scan checks against what the spec declared |
| `sync_before_review`, `regen` | implement ends by taking in the base branch and regenerating derived files; drift is not a bug |
| `ci_before_pr` | the pipeline passes on the branch before the PR is opened |
| `evidence_images` | screenshots in git, or linked |

**Delivery.** The constitution also asks, once, how the project is built, merged, deployed and
tested end to end — by project kind, so a game, a library or a firmware image is not given a web
shape. The answers (`review_run`, `branch_source`, `deploy`, `environments`, `e2e_env`,
`run_local`, `acceptance_e2e`) are what plan, implement and accept read instead of asking you in
every feature; `project_status` lists what is still unanswered.

The value each rigor gets is in one place: the keys table of `references/rigor.md`
(`project_status` reports it for your project, with what is unset or differs).

**Fewer questions.** Only blocking questions are asked at once (the list is in
`references/preflight.md`, check 6). Everything else is taken as the
recommended option, recorded in `decisions.md` with `Confirm at: demo | final-review`, and
confirmed in bulk at that checkpoint.

The floor never moves: a spec exists, something not written by the agent shows it works (test
output, CI, or your quoted words), a spec with ACs has one recorded acceptance round, the diff
scan runs, and the close patches AGENTS.md. TDD is
not asked per feature — the tasks phase reads it from the constitution. See `references/rigor.md`.

### Size tiers (S / M / L)
The size decides how long the artifacts are and how the framing is committed: S and M chain
specify → plan → tasks into one commit after you confirm the spec (the chain stops at clarify
while a marker remains); L commits per phase and gets the full pre-implement review. Risk is not
a size: with `compliance: baseline` the security level carries it, and a small authorization
change still gets the lite pre-implement review. See `references/sizing.md`.

### Security compliance (opt-in, `compliance: baseline`)
Set `compliance: baseline` in `specs/git-conventions.md` (rigor regulated has it on by default;
`compliance: none` written there switches it off). Specify then asks a **security level**
beside the size — `none` (docs, tests, styling: no security work at all), `low`, `medium`
(extended Security & Privacy rows) or `high` (+ a STRIDE threat model in the plan and a named
human `**Approved-by**:` in the final review, enforced by the close gate). Tasks that implement or
test a security row carry `[SEC]`; other tasks need no assessment. The merge checklist gains
dependency, secret, static-analysis and IaC scans. Agent rules: `references/compliance.md`;
ISO 27001 / NIS2 control map and the future `formal` profile: `docs/compliance.md`.

### Phase 6: Close/Summarize — Mandatory
**Skill**: `spec-kit-summarize` · **Trigger**: "Close [feature]" or
"Summarize [feature]" · **Artifact**: `close.md` or
`implementation-summary.md`

**Mandatory** before a feature can be marked complete. The **thorough code
auditor** persona verifies every claim against real code, spec, plan, and
git diff.

**The close gate** is one list, checked by the server before anything is written: every task
done; no open bug (a `claimed` one may close, listed as unverified); the acceptance tests
frozen (unless `test_freeze: off`); no test that passed in the failing run; the acceptance
round (present, PASS, on the current code); the final review (READY / READY-WITH-FOLLOWUPS,
fresh, approved where required, inside its cap); `ci_before_pr`; and under rigor regulated a
clean lint. A close that passes gets a `Gate: passed <time> at <commit>` line in the close
document's `## Facts` block and stays closed — until the feature is worked on again (a later
review round that does not pass, a task added and not done, a failing acceptance round). A
close document without it whose gate is shut is `close-blocked`: fix what is listed and run
the close again — it is not a reopen.

**The change record** is drafted by the server (`change_record_md`, returned with the gate):
what the files answer is filled in, what needs judgement is a `[FILL: …]` blank. Rigor
regulated needs it at every size, and there it also carries the facts block, so an auditor
reads one page; `close.md` then holds a pointer and the gate's line.

How deep the close goes follows the process level (`references/rigor.md`), not the size:
- **P3 — full summary**: the full gap table comparing code against spec/plan; the health
  score comes from it.
- **P1 / P2 — short close**: only the gaps that are not ✅ are named; the health score is
  optional there — the facts block is the record.

Deviation patches to spec.md / plan.md, ADRs and AGENTS.md patches are drafted first and then
approved as **one numbered list** — you strike what you reject; the rest is applied.

After the gate:
- **ADRs**: decisions harvested from decisions.md, plan rounds, research and reviews are
  tested against the ADR bar (cross-feature, hard to reverse, real alternatives, changes an
  existing ADR); passing ones become new / superseding / amending project ADRs (on the
  approval list) and the ADR index is updated. The close's *Architecture Decisions* table lists
  every candidate.
- **AGENTS.md**: statements the change made wrong (commands, layout, boundaries, versions,
  conventions, debt, ADR list) get targeted patches, on the same approval list.

**Output rule**: Length proportional to actual git changes, not spec size.
A one-line bugfix gets one line; a multi-file feature gets thorough
per-file coverage.

**Reopen compatibility**: If the feature was reopened, close appends a new
entry to close.md (preserving the original) and compares new vs. old health
scores, flagging any requirement status changes for user resolution.

---

### Discovery: before an epic

Use `spec-kit discovery [name]` when the architecture is not settled yet — you have a question, not
a feature list. It is opt-in: the skill asks once for `discovery_dir` (default `specs/discovery`) and
writes it to `specs/git-conventions.md`. A discovery holds **high-level design only**; spike code is
thrown away and never committed.

| Stage | You do | Output in `[discovery_dir]/NNN-name/` |
|---|---|---|
| D1 Frame | confirm the question and the decision it must enable | `brief.md` |
| D2 Design ⇄ devil's advocate | draft the design with the model; another model attacks it; you rule on what only you can decide | `design.md`, `review.md`, `decisions.md` (`DD-###`, your words quoted) |
| D3 Spike plan | approve which unknowns are tested, and in what order | `spikes.md` |
| D4 Spikes | read each result | `spikes/SP-###-name.md`, the design patched |
| D5 Reconcile | accept the readiness verdict | a readiness round in `review.md` |
| D6 Hand-off | start the epic | `brief.md` → accepted |

- **The devil's advocate** is another model: `discovery_da` (`fresh` · `other-model` · `other-family` ·
  `other-agent`; by default mvp `fresh`, standard `other-model`, regulated `other-family`). You may paste
  findings from any other tool; every finding is checked against its source before it is accepted.
- **It is bounded.** The brief sets a goal and an appetite (a cap on 1.0 scope rows). A true finding is deferred by default; every review round also says what can leave; anything you add later is asked as "1.0 or later — and if 1.0, what leaves?". `spec-kit discovery status` shows the scope against the cap.
- **It may loop.** Refine the design or add a constraint at any time — also after a READY verdict. The
  model adds a row to `brief.md` → `## Refinements`, and a new cycle reviews and spikes only what changed.
- **Where am I?** `spec-kit discovery status [name]` (`mcp_spec_kit_discovery_status`): the cycle, the
  stage, the next spike, and anything left unfinished.
- **Hand-off.** Start the epic with `spec-kit epic [name]` and say which discovery it comes from. The epic
  takes its goal, scope, acceptance criteria and rulings from the discovery and does not ask them again.
  The design's acceptance criteria (`DAC-##`) and 1.0 scope rows (`SC-##`) must each reach the epic or be
  dropped there by name — the status tool reports any that were left out.

```text
spec-kit discovery headless-driver          # D1: frame the question
spec-kit discovery headless-driver          # again: continues at the stage the files show
run spike SP-004                            # D4: one spike
spec-kit discovery status headless-driver   # cycle, stage, open items
spec-kit epic headless-driver               # D6 → E1, with **Discovery**: NNN-headless-driver
```

---

## Branch Strategy

| Operation | Branch name | Created by |
|-----------|-------------|------------|
| Feature work | `feat/NNN-feature-name` | User (before first skill call) |
| Bugfix | `bug/NNN-bugfix-name` | User (before saying "bugfix") |
| Reopen | `feat/NNN-feature-name-bugfixing` | Reopen skill (automatically) |

Actual prefix values come from `specs/git-conventions.md` — the table above
shows defaults (`feat/`, `bug/`, suffix `-bugfixing`).

**Always on a feature branch.** The workflow blocks all git operations on
`main`/`master`. If you try to start work on main, the agent will refuse
and prompt you to create the correct branch. The exception is a rigor mvp
project that chose trunk (`blocked_branches: none`).

**Bugfix branches**: Bugfix work happens on whatever branch the feature was
implemented on — you don't create a separate branch for individual bugfix
loop iterations.

**Reopen branches**: Created automatically by the reopen flow from the
project's `branch_source` (typically `main`). Branch name follows the
pattern `{feature_prefix}/NNN-{name}{reopen_suffix}`. If the branch
already exists from a prior reopen, it's checked out and reused.

---

## Git Commit Conventions

| Situation | Commit message |
|-----------|---------------|
| Spec + plan + tasks, size S / M (one commit, made by the tasks phase) | `spec(phase-1-3): [feature] spec, plan, tasks` |
| Spec, plan, tasks, size L (one commit per phase) | `spec(phase-1): [feature] spec` · `spec(phase-2): [feature] plan` · `spec(phase-3): [feature] tasks` |
| Implementation at process level P1 (one commit) | `feat: [feature] - [summary]` |
| Per phase (Implement) | `feat: [feature] Phase N - [Name]` |
| Regression umbrella fix | `fix: [feature] BF-REGRESSION-001 - fix regressions` |
| Bugfix loop (per bug) | `fix: [feature] BF-### - description` |
| Bugfix sub-round plan (new bugs, separate commit) | `spec(phase-2): [feature] bugfix plan (BUG-NNN, ...)` |
| Bugfix sub-round tasks (new bugs, separate commit) | `spec(phase-3): [feature] bugfix tasks (BUG-NNN, ...)` |
| Bugfix sub-round quickfix (batched) | `fix: [feature] BF-### - description (plan+tasks+fix)` |
| Acceptance round | `spec(phase-5): [feature] acceptance round N (RESULT a/b)` |
| Final review | `spec(review): [feature] final review (verdict: X)` |
| Close/Summary | `spec(phase-6): [feature] close (health: N%)` |
| Refresh artifacts | `spec(refresh): [feature] reconcile artifacts` |
| Reopen close | `spec(phase-6): [feature] close (reopen, health: N%)` |

The full table is `references/commits.md`. One PR per feature: it opens after the close — or as
a draft at the end of implement when the review needs the PR, marked ready after the close.

Every commit message is traceable back to the spec number and feature name.
This lets you query git for the full lifecycle of any feature:

```bash
# All commits related to a feature
git log --oneline --grep="001-user-auth" --all

# All bugfixes for a feature
git log --oneline --grep="BF-" --all

# When the spec artifacts were frozen (just before implement started)
git log --oneline --grep="spec artifacts" --all
```

---

## Spec Health Score

Computed during Phase 6 (Close). Measures how well spec/plan artifacts
align with actual code.

```
spec_health = (resolved + acknowledged) / (resolved + acknowledged + not_done) * 100
```

- **resolved**: Requirements implemented as planned OR intentionally
  deviated with documented rationale (spec/plan auto-updated)
- **acknowledged**: Requirements deferred with documented reason
- **not_done**: Requirements missing without documented reason — this blocks the close: a bug
  is logged and the bugfix loop runs first

This is the gap table's score (process level P3). Since a `not_done` gap blocks the close, a
closed feature's score says little; at P1 and P2 the line is optional in `close.md`. The
server still reports its own figure (done tasks, verified or superseded bugs and ACs passing
in the latest acceptance round, over their totals), and the `## Facts` block records what a
percentage cannot: CI runs, who reviewed with which model, who verified each bug, deferred
findings, unconfirmed assumptions.

| Score | Meaning | Action |
|-------|---------|--------|
| 100% | Artifacts fully aligned with code | No action needed |
| 80-99% | Minor gaps tracked but not blocking | Acceptable — review at leisure |
| 50-79% | Significant drift | Run `spec-kit-refresh` before refactoring |
| <50% | Artifacts are misleading | Run `spec-kit-refresh` before proceeding |

When you load an existing feature with a close document, the agent reads
the health score and checks the artifact state table in the close file.
If any artifact is flagged as `⚠️ needs review` or `❌ outdated`, a warning
is shown. If the score is below 80%, you'll be prompted to run refresh
before proceeding.

**Reopen comparison**: When a reopened feature is closed again, the new
health score is compared against the original. Any requirements that
changed status (e.g., from ✅ Resolved to ❌ Not Done) are flagged for
user resolution.

## MCP Server (Optional)

An MCP server acts as a **derive-and-enforce** service. It keeps no state: on every call it
derives the current phase from the files under `specs/<feature>/` and validates against them.
It exists for the things an agent does badly — allocating the next id, linting `bugs.md` and
`tasks.md`, stamping real times, guarding that `history.md` was written before the commit, freezing acceptance tests — and
to hand back a ten-line **phase card** that survives context compaction.

### How it works

```
Hermes / Claude Code ─→ mcp_spec_kit_* tools ─→ MCP Server (server.py)
                                                        ↓ reads only
                                              specs/<feature>/*.md
```

The server uses the official [mcp Python SDK](https://pypi.org/project/mcp/) (`FastMCP`) for stdio transport. Nothing is persisted; a legacy `specs/.spec-kit/state.json` is ignored and should be deleted and gitignored.

### Tools provided

| Tool | Purpose |
|------|---------|
| `mcp_spec_kit_init_feature` | Create `specs/<feature>/` (a history.md header only with `history: always`) |
| `mcp_spec_kit_get_feature_state` | Derived phase, artifacts, task/bug counts, phase card |
| `mcp_spec_kit_get_next_actions` | Available actions + the phase card; `stop` (go on with which step, or stop and why) and `waiting` (what each blocked task and open question waits on) |
| `mcp_spec_kit_advance_phase` | Validate a transition against the files (writes nothing) |
| `mcp_spec_kit_project_status` | Constitution present? and what it answers (principles, rigor), the rigor's profile keys and which are unset, epics with open follow-ups, hints |
| `mcp_spec_kit_project_set_constitution` | Confirm `specs/constitution.md` exists |
| `mcp_spec_kit_list_features` | Every feature's derived state |
| `mcp_spec_kit_reopen_feature` | Check the feature is closed (a `close-blocked` feature is refused — it is not a reopen); return the branch hint |
| `mcp_spec_kit_close_feature` | Validate the close: a close document with `## Architecture Decisions` (and `change-record.md` where required), then the close gate — tasks done, no open bug, verified bugs have Verified-by, acceptance tests frozen (unless `test_freeze: off`), no test that passed in the failing run, the acceptance round PASS and fresh, the final review READY and fresh and inside its cap, `ci_before_pr`, rigor regulated: a clean lint. Returns the `## Facts` block, which carries the feature's commits by kind (`- Commits by kind: …`) and ends in a `- Gate: passed <time> at <commit>` line |
| `mcp_spec_kit_loop_report` | Read-only: what each closed feature cost (or one named feature), and the totals — final-review rounds (all, and those that reviewed code), acceptance rounds, bugs, commits by kind (from git, else from the close facts' `- Commits by kind:` line), changed lines as paperwork, workflow documentation, test and product from the commit that landed the feature, the paperwork-to-product ratio, declared against measured size. Each figure names its source, or the reason it has none. A known limit: every commit on the base branch that changes the feature's close document counts as a landing with its whole diff, so a later edit of that document, or one merge that carries several features, adds lines that are not the feature's |
| `mcp_spec_kit_update_artifact` | Confirm an artifact is on disk |
| `mcp_spec_kit_auto_detect_features` | Derived state of all features |
| `mcp_spec_kit_discovery_status` | A discovery derived from its files: cycle, stage, what comes next, the next spike and ids, lint; after the hand-off, what the epic left out. Without an id: the list and the next number |
| `mcp_spec_kit_next_id` | Next BUG / T / BF / AC id, ADR or EPIC number |
| `mcp_spec_kit_lint_artifacts` | Schema lint of bugs.md, tasks.md, history.md, ACs, rounds; the failing run (a RED file with no failing test, a test that never failed), `**Tests-by**` with `test_author`, the profile keys' rules |
| `mcp_spec_kit_acceptance_freeze` | Freeze the acceptance tests after RED; `red_results=…` records the failing run per AC (refused when no acceptance test fails in it) |
| `mcp_spec_kit_acceptance_status` | The AC → test → result matrix of an acceptance round |
| `mcp_spec_kit_diff_scan` | Mechanical scan of the branch diff: conflicts, secrets, forbidden files, focused tests, TODOs, unplanned files, and the tests themselves (skipped-test, tests-removed, test-file-deleted — warnings, errors under rigor regulated) |
| `mcp_spec_kit_history_guard` | Fresh history entry since the last commit? |
| `mcp_spec_kit_append_history` | Append a fixed-field, time-stamped, word-capped history entry |
| `mcp_spec_kit_archive_feature` | Cold the folder: history, verified bugs, earlier rounds → `*-archive.md`; refresh context.md |
| `mcp_spec_kit_timestamp` | Real UTC time |

### Benefits

- **No drift**: nothing to keep in sync — the files are the state
- **Enforced transitions**: `advance_phase` and `close_feature` reject moves the files do not support
- **Mechanical hygiene**: ids, statuses, timestamps, probes, RED files and the history guard are checked by code, not by prose
- **Backward compatible**: without the server every skill falls back to filesystem detection, `date -u` and manual id counting

Bug tracking is deliberately NOT in the MCP server: `bugs.md` is the single
source of truth and is written directly by `spec-kit-test`. The server only reads it.

### Installation

The install script (`./scripts/install.sh`) automatically:

1. Copies `server.py` to `~/.hermes/skills/spec-kit/mcp-server/`
2. Creates a Python venv at `~/.hermes-venv` if the `mcp` SDK is not found
3. Runs `hermes mcp add spec-kit` to register the server in `config.yaml`
4. Prints instructions to activate with `/reload-mcp`

If `hermes mcp add` times out during connection verification, add the config
manually to `~/.hermes/config.yaml`:

```yaml
mcp_servers:
  spec-kit:
    command: "/home/krzys/.hermes-venv/bin/python3"
    args: ["/home/krzys/.hermes/skills/spec-kit/mcp-server/server.py"]
```

Then run `/reload-mcp` in Hermes and verify with `/toolsets` — the
`mcp_spec_kit_*` tools should appear.

### Skill integration

When the MCP server is available (its tools exist in the Hermes toolset), skills
defer to it for state queries and transitions. When unavailable, the same skills
use the filesystem-based detection and routing from the table above.

`spec-kit-test` logs bugs and stops in both modes; with MCP it allocates the
BUG id with `mcp_spec_kit_next_id` and lints before committing. The user
starts the fix loop with "bugfix [feature]".

---

## Troubleshooting

### "Skills not found" or "spec-kit-workflow not available"

```bash
# Verify installation
hermes skills list | grep spec-kit

# Reload skills in current session
/reload-skills

# Start a new session with explicit skill loading
hermes -s spec-kit-workflow
```

### "Feature [feature] is not closed"

You tried to reopen a feature that has no close.md or
implementation-summary.md. Only closed features can be reopened:

```text
If the feature has open bugs but was never closed:
  Say: "bugfix [feature]" to start the fix loop

If the feature is new or in progress:
  Continue working through the normal workflow phases
```

### "Cannot work on feature while on main branch"

You're on `main`/`master`. The workflow blocks git operations there.

```bash
git checkout -b feat/001-user-auth
git push -u origin feat/001-user-auth
```

Then retry your command.

### "No open bugs but no close document"

If all bugs are verified but the feature has no close.md or
implementation-summary.md, the feature is not complete:

```
Say: "close [feature]"
```

This generates a close document with health score and marks the feature
as done.

---

## Reference Tables

### Templates

Installed to `~/.hermes/skills/spec-kit/templates/`:

| Template | Used by | Purpose |
|----------|---------|---------|
| constitution-template.md | Phase 0 | Project principles |
| spec-template.md | Phase 1 | Feature specification |
| plan-template.md | Phase 2 | Implementation plan |
| tasks-template.md | Phase 3 | Task breakdown |
| research-template.md | Phase 2 | Technical research |
| data-model-template.md | Phase 2 | Entity definitions |
| bugs-template.md | Phase 5 | Bug tracking |
| implementation-summary-template.md | Phase 6 | Full summary |
| close-template.md | Phase 6 | Lightweight close |
| history-template.md | Phase transitions (size L by default — `history: large`) | Append-only log entries |
| epic-template.md · epic-plan-template.md · epic-features-template.md · epic-review-template.md · epics-index-template.md | `spec-kit epic` (opt-in `epics_dir`) | E1 specify (goal, EACs, rules) · E2 plan (target architecture, ED decisions, sequencing) · E3 breakdown (ordered features) · E3.5 / E6 reviews with devil's advocate |
| discovery-brief-template.md · discovery-design-template.md · discovery-review-template.md · discovery-spikes-template.md · discovery-spike-template.md | `spec-kit discovery` (opt-in `discovery_dir`) | Brief, high-level design, devil's advocate rounds, spike plan, one spike write-up |
| design-doc-template.md | `spec-kit design` (opt-in `design_dir`) | Living module design: components, flow, seams, invariants, security, debt |
| change-record-template.md | Close | The auditor's one page: ticket, risk tier, security impact, approvals, verification, rollback, timeline |
| git-conventions-template.md | Project setup | Git branch/commit conventions |
| gitignore-template.md | Project setup | .gitignore starter |
| AGENTS-template.md | Project setup | Starting AGENTS.md |

### Artifact Detection (Phase Detection)

When the MCP server is configured, `mcp_spec_kit_get_feature_state` derives the
current phase, artifact status and bug counts from the files below — the same
table, applied by code. Use it (or the table) before any write.

| Artifacts present | Current phase |
|-------------------|---------------|
| `specs/constitution.md` only | Ready to Specify |
| `specs/NNN-name/spec.md` | Specified |
| `clarify.md` exists | Clarifying/Clarified |
| `plan.md` exists | Planning/Planned |
| `tasks.md` exists | Tasking/Tasked |
| `tasks.md` with a planned task (`T###`) open — with or without `bugs.md` | Implementing |
| every planned task done, `bugs.md` with open bugs | Testing (bugfix loop) |
| `bugs.md` all verified | Ready to Close |
| `close.md` exists | Closed — complete |
| `close.md` + `bugs.md` with open bugs | **Reopened (bugfix in progress)** |
| `close.md` exists, no `Gate: passed` line, and the close gate is shut | **`close-blocked`** — the close did not pass; fix what is listed and close again (not a reopen) |
| `implementation-summary.md` exists | Summarized — complete |
| `history.md` last entry | Current phase (fastest lookup) — or the MCP phase card |

### Quick CLI Reference

```bash
# Start a session with spec-kit preloaded
hermes -s spec-kit-workflow

# Both prefixes work: "spec-kit plan" and "speckit plan" trigger the same skill
# Natural language also works: "plan the implementation for 001-user-auth"

# Reload skills after installation
/reload-skills

# Load a specific skill mid-session
/skill spec-kit-summarize

# Check installed skills
hermes skills list | grep spec-kit

# MCP server commands (if installed)
/reload-mcp                    # Activate MCP server after install/config change
hermes mcp status              # Check MCP server status
mcp_spec_kit_list_features     # List all registered features via MCP
```

### Workflow Diagram

```text
Constitution (3-level tree) → Specify → Clarify (opt) → Plan → Tasks → Implement → Test
  │ Level 1: 11 purposes (A-K) + traits                                              │
  │ Level 2: 44 architecture options                                                 │
  │ Level 3: Tech bracketing                                              ┌──────────┘
  │ After: 12 principles with purpose-mapped defaults                     ▼
  └─────────────────────→                    ┌─→ [Clarify] → Plan → Tasks → Implement → Test → Close (mandatory)
                                             │
                                             └── Reopen ──→ bugfix loop → Close (append, preserve original)

                             Optional gates:
                               [Review] ← pre-implement (before code)
                               [Review] ← post-implement (after tests)
                               [Review] ← closed-review (read-only audit)
```
