# Hermes Spec-Kit

Spec-driven development for Hermes Agent. 14 skills implementing a structured phase-based workflow with three development modes, a constitution decision tree (11 purposes × 44 architecture options + project traits), mandatory close with spec health scoring, and a reopen flow for fixing closed features. Includes an optional MCP server for deterministic state management.

## Quick Start

```bash
# 1. Clone (if you haven't already) and install
git clone https://github.com/kmarecki/hermes-spec-kit.git
cd hermes-spec-kit
./scripts/install.sh          # copies skills + templates + MCP server to ~/.hermes/skills/
./scripts/install-claude.sh   # (optional) the same skills for Claude Code → ~/.claude/skills/

# 2. Reload skills and MCP in your Hermes session
/reload-skills                # or start a new session
/reload-mcp                   # if MCP server was auto-configured

# 3. Go to your project, create a spec
cd /path/to/your-project
```

Then in Hermes: `"Create a spec for [feature]"` or `"speckit specify [feature]"`.

**New project from scratch:**

```bash
git clone https://github.com/kmarecki/hermes-spec-kit.git ~/hermes-spec-kit
cd ~/hermes-spec-kit
./scripts/install.sh
cd /path/to/my-new-project
git init
mkdir specs
# In Hermes: "Create a constitution for my-project"
```

## Prerequisites

- **Hermes Agent** installed and configured (`hermes` command available)
- **Git** repository in your project directory (spec-kit creates branches, commits, and workflow logs)
- The project directory should have a `specs/` directory at the root (created automatically when you create the first spec)

Full workflow documentation: **[user-guide.md](user-guide.md)**

## Project Structure

```text
src/
  skills/                # Skill source files (13 .md + 1 umbrella directory)
    spec-kit/SKILL.md    # Umbrella skill — overview and quick reference
  templates/             # Template source files (25 templates, all *-template.md)
  references/            # preflight, commits, history-tracking, rigor, sizing, evidence, acceptance, compliance, constitution-*
    skills/              # Full procedure per skill — loaded on demand by the one-screen SKILL.md
  skills/
    spec-kit-bugfix/      [removed] — function absorbed into spec-kit-workflow
scripts/
  install.sh             # Installs to ~/.hermes/skills/ + MCP config
  uninstall.sh           # Full clean uninstall (skills, MCP, config)
spec-kit-mcp-server/
  server.py              # MCP server — 22 tools, Python + mcp SDK (<2)
  speckit/               # The logic behind the tools (settings, lint, scan, review, state)
  README.md              # MCP server docs
  test_server.py         # Runs test_units.py + test_workflow.py
```

## Three Development Modes

| Mode | Trigger | Behavior |
|------|---------|----------|
| **Specify** (default) | "Create a spec for [feature]" | Full forward phase sequence, manual transitions |
| **Bugfix** | "bugfix [feature]" | Auto-chain inner loop (Plan→Tasks→Implement), mandatory close |
| **Reopen** | "Reopen [feature]" | Reopens closed feature for bugfixing, additive-only edits, routes through bugfix loop |

## Skills

15 skills covering every phase + refresh, review, discovery, epic, design and workflow routing.
(The former `spec-kit-bugfix` alias skill was removed — its function is absorbed into the
workflow skill's bugfix routing.)

**Before an epic — `spec-kit discovery [name]`** (opt-in: `discovery_dir`). For work whose architecture
is not settled: a high-level design worked out with another model as devil's advocate, its risky
assumptions tested by spikes, reconciled, and handed to `spec-kit epic`. It may loop when the owner
refines the design. See [Discovery](user-guide.md#discovery-before-an-epic) in the user guide.

See the [Phase Reference section](user-guide.md#phase-reference) in the user-guide for phases, purposes, and personas.

All skills respond to three trigger styles: `spec-kit` prefix, `speckit` prefix, and natural language
(e.g. `spec-kit plan 001-user-auth`, `speckit plan 001-user-auth`, or `"plan the implementation for 001-user-auth"`).

## Constitution Decision Tree

The constitution phase (Phase 0) guides users through a 3-level decision tree that
narrows from general purpose to specific technology choices, then pre-fills the 12
project principles with weighted defaults.

**Level 1 — Purpose** (11 options) + **Level 1.5 — traits** (runs where · regulated domain · lifecycle):

| Code | Purpose | Example use cases |
|------|---------|-------------------|
| **A** | Applications & Services | SaaS, APIs, workers / event processing, AI-native apps |
| **B** | Content Site | Portfolio, blog, docs site, landing page |
| **C** | Native / Desktop Client | iOS, Android, Flutter, Tauri, Qt |
| **D** | Library / SDK | npm / PyPI / NuGet package, Rust crate, smart contracts |
| **E** | Infrastructure / CLI / DevOps | CLI, Terraform / OpenTofu, CI pipeline, MCP server |
| **F** | Game / XR | Unity / Unreal / Godot, WebGL, VR / AR |
| **G** | Extensions & Integrations | Browser extension, IDE plugin, Office add-in, chat bot |
| **H** | Research, Data & ML | Jupyter / marimo, dbt / lakehouse, model training and serving |
| **I** | IoT / Embedded | Zephyr, ESP32, embedded Linux, device fleets |
| **J** | Systems Software | Kernel, driver, database engine, compiler, HPC |
| **K** | Business Platform | Salesforce, Dynamics / Power Platform, SAP, ServiceNow |

**Level 2 — Architecture** (44 options across all purposes, refreshed 2026-11): Each purpose has 3-6 architecture
variants — e.g., User-Facing App offers Monolith / Modular Monolith / Microservices / Serverless / AI-native,
while Libraries offer Zero-Dependency / Curated / Umbrella.

**Level 3 — Technology choices**: Per-purpose language/framework bracketing — e.g., an Engine-Centric
Game (F1) gets C# (Unity), C++ (Unreal), or Rust (Bevy); a Browser Extension (G3) gets
TypeScript + webextension-polyfill or WXT framework.

**After Level 3**: The 12 principles (Testing, Linting, Architecture, Dependencies, Git Workflow,
Documentation, Error Handling, Performance, Code Review, Database, Config/Secrets, Dev Toolchain)
are pre-filled with purpose-weighted defaults and shown as one table. The agent then walks
through each principle's three options — every open row at rigor standard / regulated, the four
key ones at mvp (the rest on request); regulated fixes four rows.

**Brownfield mode**: If the project already has code, the agent auto-detects language, framework,
test runner, CI, database, and linting — then pre-fills ⭐-marked defaults.

**Free-text mode** (new projects): User describes the project in natural language
(e.g. "React Native mobile app for fitness, small team, ship fast"). The agent
maps description → purpose → architecture → tech → principle defaults automatically.
User reviews the inference table and may accept or correct any item.

**Wizard mode** (guided, new projects): Interactive 3-level decision tree with
tradeoffs at each level.

**Monorepo support**: After choosing Level 1 purpose, the agent asks "Is this a multi-project
monorepo?" If yes, Levels 1-3 run independently per sub-project, and the constitution gets a
`Projects` table at the top.

Full walkthrough: see [Constitution Decision Tree](user-guide.md#constitution-decision-tree)
in the user-guide.

## Rigor Profiles

The constitution's first question sets the project's **rigor** (`rigor:` in
`specs/git-conventions.md`, absent = standard): **mvp** (hobby, indie, a product before launch),
**standard** (a team, an established product) or **regulated** (audited or safety-critical
changes; always with `compliance: baseline`). Rigor × the feature's size (S / M / L) gives the
process level P1–P3, which decides how often to commit, which evidence files are kept, how long
the final review is and who runs it. The constitution also writes a set of optional profile keys
for the rigor (`acceptance_run`, `review_max_rounds`, `final_review`, `premerge_findings`,
`test_freeze`, `ci_before_pr`, …; `test_author` on request — acceptance and security tests
written by an agent that sees the spec, not the implementation; `checks` — the project's own
formatter, type checker, linter or architecture tests, each with the moment it runs and whether
it blocks). An absent key keeps its
"Absent" value. The one table of values is `src/references/rigor.md`; see
[Rigor](user-guide.md#rigor-mvp--standard--regulated--per-project) in the user-guide.

At every level: a feature with acceptance criteria records one acceptance round, and the close
passes one gate — tasks done, bugs closed, acceptance tests frozen (unless `test_freeze: off`),
no test that passed in the failing run, the acceptance round, the final review, `ci_before_pr`,
and under rigor regulated a clean lint.

## MCP Server (Optional)

An MCP server (`spec-kit-mcp-server/server.py`) is a **derive-and-enforce** service: it
keeps no state, derives every feature's phase from the files under `specs/<feature>/` on
each call, and does the things an agent does badly — id allocation, artifact lint, real
timestamps, the acceptance matrix, the merge-readiness diff scan, and a ten-line phase card to
re-read after context compaction. 22 tools exposed as `mcp_spec_kit_*` in Hermes (`mcp__spec-kit__*` in
Claude Code).

**Tools:**

| Tool | Purpose |
|------|---------|
| `init_feature` | Create `specs/<feature>/` (a history.md header only with `history: always`) |
| `get_feature_state` | Derived phase, artifacts, task/bug counts, phase card |
| `get_next_actions` | Available actions + the phase card |
| `advance_phase` | Validate a transition against the files (writes nothing) |
| `project_status` | Constitution present? and what it answers, the rigor's profile keys and which are unset, delivery answers, feature count, legacy state file? |
| `project_set_constitution` | Confirm `specs/constitution.md` exists |
| `list_features` | Every feature's derived state |
| `reopen_feature` | Check closed, return branch hint (`close-blocked` is refused: not a reopen) |
| `close_feature` | Validate the close — the close document, then the close gate above; lists claimed-unverified bugs; returns the `## Facts` block (with the owner's waivers) ending in `- Gate: passed <time> at <commit>` |
| `update_artifact` | Confirm an artifact is on disk |
| `auto_detect_features` | Derived state of all features |
| `loop_report` | What the loop cost per closed feature and in total: rounds, bugs, commits by kind, lines by class, declared against measured size — each figure with its source |
| `discovery_status` | A discovery derived from its files: cycle, stage D1–D6, what comes next, next spike and ids, lint, and after the hand-off what the epic left out |
| `next_id` | Next BUG / T / BF / AC id, ADR or EPIC number, by scanning the files |
| `lint_artifacts` | Schema lint of bugs.md, tasks.md, spec ACs, acceptance.md, review-final.md (size-aware); each finding names its rule, which a `waiver` row in decisions.md can lift for one feature |
| `timestamp` | Real UTC time |
| `acceptance_freeze` | Freeze the AC tests after RED; `red_results=…` records the failing run (taken before the implementation, or with it reverted) and refuses a run in which no acceptance test fails |
| `acceptance_status` | AC → test → result matrix of an acceptance round |
| `diff_scan` | Mechanical merge-readiness scan of the branch diff, including skipped, removed and deleted tests |
| `archive_feature` | Make the folder cold at close: history, verified bugs, earlier review rounds → `*-archive.md` |
| `history_guard` | Fresh history entry since the last commit? |
| `append_history` | Append a fixed-field, time-stamped, word-capped history entry |

**State file**: none. The files are the state. A legacy `specs/.spec-kit/state.json` is
ignored — delete it and add `specs/.spec-kit/` to `.gitignore` (the gitignore template does).

**Bug tracking is file-based**: bugs live in `specs/NNN-name/bugs.md` — the single
source of truth. The MCP server intentionally has no bug tools; bugfix routing
parses bugs.md directly.

**Dependency**: Requires the [mcp Python SDK](https://pypi.org/project/mcp/) pinned
to `<2` (`mcp 2.x` renamed FastMCP → MCPServer and breaks this server). Install
from `spec-kit-mcp-server/requirements.txt`; the install script auto-installs it
in a venv at `~/.hermes-venv/`.

**Fallback**: When the MCP server is not configured, all skills fall back to
filesystem-based artifact detection — backward compatible, no skill changes needed.

**Installation**: `install.sh` copies the server and auto-configures via `hermes mcp add`.
Activate in Hermes with `/reload-mcp`.

**Claude Code**: `install-claude.sh` registers the same server at user scope
(`claude mcp add -s user spec-kit …`); the tools appear as `mcp__spec-kit__<tool>`.
Both agents derive the same state from the same files; nothing is persisted.

Full docs: [spec-kit-mcp-server/README.md](spec-kit-mcp-server/README.md)

## Claude Code (dual-agent use)

The same skills install for **Claude Code** from the same sources, so Hermes and
Claude Code can hand phases to each other on one `specs/` tree — e.g. Claude Code
runs `/spec-kit-specify`, `/spec-kit-plan`, `/spec-kit-tasks`, Hermes runs
`spec-kit implement`, Claude Code runs `/spec-kit-summarize`.

```bash
./scripts/install-claude.sh            # → ~/.claude/skills/spec-kit*/SKILL.md + MCP registration
./scripts/install-claude.sh --no-mcp   # skills only
./scripts/install-claude.sh --from-src # copy shared files from src/ instead of linking the Hermes tree
./scripts/install-claude.sh --uninstall
```

What the installer does:

1. Transforms each `src/skills/*.md` into a Claude Code `SKILL.md` — frontmatter
   reduced to `name` / `description` / `argument-hint`, Hermes tool names translated
   (`terminal` → `Bash`, `write_file`/`patch` → `Write`/`Edit`, `read_file` → `Read`,
   `search_files` → `Grep`/`Glob`, `skill_view` → `Skill`, `mcp_spec_kit_*` →
   `mcp__spec-kit__*`), shared-file paths resolved, and a "Claude Code edition" note
   added under the title (arguments, how to load another skill, tool mapping).
2. **Symlinks** `references/`, `templates/` and `mcp-server/` to the installed Hermes
   tree (`~/.hermes/skills/spec-kit/…`), including per-skill `references/` folders —
   one source of truth, so what Hermes reads is what Claude Code reads. Falls back to
   copying from `src/` when Hermes is not installed. **Parity guard**: an installed Hermes
   tree that differs from `src/` is refused — run `./scripts/install.sh` first, or pass
   `--from-src`. `test_skills.py` generates the Claude edition in a temp dir and checks it
   against the Hermes sources (same skills, same steps, every named file present).
3. Registers the MCP state server for Claude Code at user scope (skipped with `--no-mcp`
   or when already registered).

Invoke in Claude Code as `/spec-kit-specify <feature>`, `/spec-kit-plan <feature>`, …
(`$ARGUMENTS` carries the feature) or by the same natural phrases as in Hermes.
Restart Claude Code after installing. Re-run the installer after editing any
`src/skills/*.md` — the generated files say so in their header and must not be
edited by hand.

## Running Tests

Three test suites validate the project. Run them with the Python that has the `mcp` SDK
(`~/.hermes-venv/bin/python3` after `install.sh`, or `pip install -r
spec-kit-mcp-server/requirements.txt` plus `pyyaml`).

**Unit tests** (`test_units.py`) — the `speckit` package imported directly: settings, parsers,
lint rules, diff checks. Its tool-level checks run only when the `mcp` SDK is importable; under
another Python they are skipped.

**MCP server workflow tests** (`test_workflow.py`) — exercises the tools through the `mcp`
Python SDK client in temporary projects. No Hermes session needed.

**Skill validation tests** (`test_skills.py`) — validates all skill markdown files:
frontmatter YAML, reference/template file existence, cross-skill links,
phase coverage, pre-flight compliance, tool names in the docs, and Claude Code edition parity.

```bash
cd spec-kit-mcp-server
~/.hermes-venv/bin/python3 test_units.py && ~/.hermes-venv/bin/python3 test_workflow.py && ~/.hermes-venv/bin/python3 test_skills.py
```

## Key Design Decisions

- Constitution is mandatory for all features — specify and plan block if missing
- Constitution uses a 3-level decision tree: Purpose → Architecture → Tech stack
- 11 purpose types (A-K) with 44 architecture variants and project traits
- Purpose-to-principle default mappings for each of the 12 constitution principles
- Sizes S and M commit spec + plan + tasks once (`spec(phase-1-3)`); size L commits each design phase; the constitution commits on its own
- Bugfix sub-rounds: separate phase commits by default (`bugfix`), opt-in batch via `quickfix`
- Phase-level TDD: all tests RED first, all code GREEN, then commit
- TDD mode comes from the constitution (Principle 1 and the rigor), not asked per feature
- One umbrella regression fix task, not individual bugs
- Phase 6 (Close) is mandatory before feature completion; a passed close gets a `Gate: passed` line in the close document's Facts block and stays closed
- Spec health score computed at close (0-100%)
- Branch guardrails block git operations on main/master (rigor mvp may choose trunk)
- Pre-action self-check in every skill (branch, mode, workflow)
- MCP server (optional): deterministic state, compaction-proof, uses `mcp` Python SDK
- Skills fall back to filesystem detection when MCP server is not configured (backward compatible)
