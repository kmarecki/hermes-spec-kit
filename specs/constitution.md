# hermes-spec-kit Constitution

> Ratified: 2026-12-10 | Version: 1.0.1 | Rigor: the `rigor:` key in `specs/git-conventions.md` — set there only (`spec-kit/references/rigor.md`)
> Auto-detected from: `spec-kit-mcp-server/requirements.txt`, `.github/workflows/mcp-tests.yml`, the three `test_*.py` suites, `AGENTS.md`, the git and PR history

## Tech Stack

- **Language**: Python 3.12 (MCP server); Markdown (14 skills, templates, references); bash (installers)
- **Framework**: `mcp<2` — FastMCP stdio server; `pyyaml`
- **Test Framework**: plain-script suites run with `python3` — `test_units.py`, `test_workflow.py`, `test_skills.py` (no pytest)
- **Package Manager**: pip, `spec-kit-mcp-server/requirements.txt`
- **CI/CD**: GitHub Actions (`.github/workflows/mcp-tests.yml`, on every push and PR)
- **Database**: none
- **Deployment**: none — users clone the repository and run `scripts/install.sh` / `scripts/install-claude.sh`
- **Purpose**: E — developer tooling; closest reference row "MCP server" (E5). The skill pack itself is *not from the reference tables*.
- **Traits**: runs local-first (on the developer's machine, inside an agent) · regulated none · lifecycle product

## Core Principles

### 1. Testing Philosophy
**Chosen: B — Pragmatic TDD** *(detected; confirmed 2026-12-10)*

Tests SHOULD be written first for core logic. Integration tests MUST cover critical paths. Simple code (getters, config) MAY skip tests.

**Rationale:** The suites already cover the state machine, the gates, the lint rules and the skill files. Markdown skills have no executable behaviour, so they are covered by structural checks (`test_skills.py`), not by test-first.

### 2. Code Quality & Linting
**Chosen: B — Pragmatic** *(confirmed 2026-12-10; the repository had no linter — detected C)*

Linter SHOULD pass. Warnings MAY be suppressed with inline comment (document why). Pre-commit hooks recommended but not enforced.

**Rationale:** Owner's choice over the detected state. No linter is configured yet: adding one (ruff; shellcheck for the installers) is a follow-up feature, and the `checks:` block in `specs/merge-checklist.md` is written with it.

### 3. Architecture
**Chosen: E5 — MCP server, as a modular monolith (B)** *(detected; confirmed 2026-12-10)*

Modules SHOULD have explicit boundaries but MAY share infrastructure. No circular dependencies. Patterns evolve with proven need.

**Rationale:** `speckit/` modules import downwards only and `server.py` holds no rule; `test_units.py` checks there is no cycle and no `mcp` import in the package.

### 4. Dependencies & Third-Party
**Chosen: A — Minimal** *(detected; confirmed 2026-12-10)*

Zero runtime dependencies unless absolutely necessary. Prefer stdlib. Pin exact versions. Regular audit (Dependabot/Renovate).

**Rationale:** The server is installed on other people's machines; two runtime dependencies keep that easy. **Stated exception:** versions are pinned by range (`mcp<2`, `pyyaml` unpinned), not exactly, and there is no lock file or automated audit today.

### 5. Git Workflow
**Chosen: B — Feature Branches** *(detected; confirmed 2026-12-10)*

Feature branches with linear history (rebase). PR review required. Squash merge to main.

**Rationale:** Every change so far went through a `feat/*` branch and a PR. **Stated variations (owner's ruling, 2026-12-10 — "Keep as is"):** the base branch is `initial-design`, not `main`, and PRs are merged with merge commits, not squashed.

### 6. Documentation
**Chosen: A — Exhaustive** *(detected; confirmed 2026-12-10)*

MUST update docs with every change. API docs, architecture decisions (ADR), changelog, inline comments for non-obvious code.

**Rationale:** The documentation is the product: skills, references, `README.md`, `user-guide.md`, `AGENTS.md` and `CHANGELOG.md` are what users and agents run on.

### 7. Error Handling
**Chosen: B — Contract-Based** *(detected; confirmed 2026-12-10)*

External boundaries have error handling. Internal code uses Result types or panics for truly exceptional cases. Structured logging at service boundaries.

**Rationale:** One guard wraps every MCP tool and returns `{"error": …}` with an actionable message; internals raise and let it propagate to that boundary.

### 8. Performance
**Chosen: C — Ignore-Until-Painful** *(confirmed 2026-12-10)*

Ship first. If performance is unacceptable, optimize then. No performance requirements upfront.

**Rationale:** Owner's choice. The server reads a handful of Markdown files per call; no budget is written down.

### 9. Code Review
**Chosen: B — Risk-Based Review** *(confirmed 2026-12-10)*

Core/risk code MUST be reviewed. Trivial changes (typos, config, comments) MAY be self-merged. Review depth proportional to risk.

**Rationale:** One author. The reviewer is the spec-kit final review by a fresh-context agent (`final_review: fresh`); the author merges.

### 10. Database & Schema
*Skipped — the project has no database.*

### 11. Configuration & Secrets
**Chosen: B — Environment-Based** *(confirmed 2026-12-10)*

Secrets via environment variables. Config files with env-specific overrides. `.env.example` committed, `.env` gitignored.

**Rationale:** The project holds no secrets and reads no environment variables today; this is the rule for the day it does, in a public repository.

### 12. Dev Toolchain
**Chosen: B — Standard Toolchain** *(confirmed 2026-12-10; detected A)*

Standard formatter (Prettier/ruff/gofmt), linter (eslint/pylint/golangci-lint), and test runner. Task runner for common commands.

**Rationale:** Follows Principle 2. Not in place yet — see the follow-up there.

## Engineering Guidelines

- `speckit/` modules import downwards only; no top-level cycle; no `mcp` import outside `server.py`; the one deferred import (`state` → `lint`) is debt and no new one is added — MUST: P1
- A new lint rule or diff check is a function in its registry (`speckit/lint.py`, `speckit/scan.py`); a new setting is a `KEY_SPECS` entry; none of them lives in `server.py` — MUST: P2
- Each `src/skills/<skill>.md` stays a one-screen checklist (≤ 60 lines) with its full procedure in `src/references/skills/` — both are edited together — MUST: P3
- The Claude Code edition is generated by `scripts/install-claude.sh`, never edited by hand, and stays in parity — MUST: P4
- A behaviour change updates `README.md`, `user-guide.md`, `AGENTS.md` and `CHANGELOG.md` where it makes them wrong — MUST: P5
- Testing shape: unit tests of the `speckit` package, every tool over stdio against temp projects, structural checks of skills and templates. No coverage target.
- Known gaps: the suites write no JUnit XML, so acceptance criteria are verified as `command` criteria with a saved output file; CI does not run `test_units.py`.

## Rejected Alternatives

| Principle | Rejected Options | Reason |
|-----------|-----------------|--------|
| Testing | A — Strict TDD · C — Test-After | A: an 80 % target does not fit Markdown skills · C: no safety net for the gates consumer projects rely on |
| Linting | A — Strict · C — Minimal | A: hooks and a type checker across 3,600 lines first · C: the detected state, which the owner chose to leave |
| Architecture | A — Clean Architecture · C — Flat | A: boilerplate for 12 small modules · C: would drop the layering the tests enforce |
| Dependencies | B — Curated · C — Permissive | B: a lock file and upgrade burden for two packages · C: the `mcp` 2.x rename already broke `server.py` once |
| Git workflow | A — Trunk-Based · C — Git Flow | A: branches live for days, no feature flags for skills · C: no tagged releases to structure |
| Documentation | B — Critical-Only · C — Code-As-Docs | The deliverable is mostly documentation |
| Error handling | A — Defensive · C — Minimal | A: handlers around every file read · C: agents need actionable error text |
| Performance | A — Optimize-First · B — Profile-Then-Optimize | Owner's choice: no budgets until a call is noticeably slow |
| Code review | A — Strict · C — Post-Merge | A: no second human to approve · C: defects reach users who install from the base branch |
| Config / secrets | A — Strict Isolation · C — Config-In-Repo | A: a vault for zero secrets · C: weak for a public repository |
| Dev toolchain | A — Minimal · C — Full DX Pipeline | A: contradicts Principle 2 · C: heavy for one author; the changelog is hand-written |

## Amendments

| Date | Version | Change |
|------|---------|--------|
| 2026-12-10 | 1.0.0 | Initial ratification — brownfield, rigor standard, scale platform |
| 2026-12-10 | 1.0.1 | Clarification — P1 and P2 reworded to what the code does (design map: the deferred `state` → `lint` import; tool logic in `server.py`). Owner's ruling: "Reword to match the code" |
