# System — design

> **Status:** current · **Owner:** Krzysztof Marecki · **Last patched:** 2026-12-10 by design map
> The one-page system view. Every module doc in this directory hangs off it; the module map is
> [README.md](README.md). Decisions live in ADRs (`docs/adr/`); this page describes the result.

## Purpose and boundary

hermes-spec-kit is a spec-driven development workflow that an AI coding agent runs inside
somebody else's repository. It ships two things: a **skill pack** (Markdown instructions the
agent follows, phase by phase) and a **local MCP server** (Python) that does what an agent does
badly — deriving the phase from files, allocating ids, linting artifacts, guarding the merge.

It owns the workflow, the artifact formats and the checks. It does not own any project's
`specs/` tree, does not run the agent, and never talks to a network: forge commands (`gh`, `az`)
are run by the agent from keys the consumer project wrote.

## Containers

| Container | Kind | Technology | Owner | Trust boundary |
|-----------|------|------------|-------|----------------|
| Skill pack | instructions an agent executes | Markdown — `src/skills/`, `src/references/`, `src/templates/` | this repo | repo → agent: the agent does what the text says |
| MCP server | local process, stdio transport (`server.py:794`) | Python 3.12, FastMCP (`mcp<2`) — `spec-kit-mcp-server/` | this repo | agent → server: every tool goes through one guard that rejects a feature id that is a path and turns a crash into an error object (`server.py:62`) |
| Helper scripts | CLI fallback when the server is absent | bash — `src/scripts/` | this repo | run as the user in the consumer repo |
| Installers | one-shot setup | bash + Python — `scripts/` | this repo | write into the user's home: `~/.hermes/skills/`, `~/.claude/skills/`, `~/.hermes/config.yaml`, `claude mcp add` |
| `specs/` tree | store — the only source of truth | Markdown + `evidence/acceptance-freeze.json`, in the consumer's repository | the consumer project | the server keeps no state of its own (`server.py:4`); it reads the working directory it was started in (`core.py:11`) |
| Host agent | external | Hermes Agent, Claude Code | third party | loads the skills, calls the tools, writes the artifacts |
| git | external | subprocess in the consumer repo (`core.py:152`) | consumer | queries only — log, diff, rev-parse, merge-base, merge-tree |
| GitHub Actions | external — this repository's CI | `.github/workflows/mcp-tests.yml` | this repo | runs `test_skills.py` and `test_workflow.py` on every push and PR |

## Context

```
 developer ──prompts──▶ host agent (Hermes Agent / Claude Code)
                          │ loads                        │ calls tools (stdio)
                          ▼                              ▼
                  skill pack (Markdown)          spec-kit MCP server (Python)
                  skills · references            derives state, lints, gates
                  · templates                            │ reads / writes   │ subprocess
                          │ agent writes artifacts       ▼                  ▼
                          └───────────────▶  consumer repo: specs/ tree    git
 installers ──copy / generate / register──▶ ~/.hermes/skills, ~/.claude/skills, MCP config
```

A phase runs like this: the developer names a phase; the agent loads that skill; the skill's
preflight asks the server for the phase card; the agent writes or patches artifacts from the
templates; the server lints them and, at the end, decides whether the feature may close.

## Seams and contracts

| Seam | Kind | Contract | Owner |
|------|------|----------|-------|
| Agent ↔ server | MCP tools over stdio | 20 tools registered in `server.py`; every result is a JSON string, a failure is `{"error": …}` | [workflow-state](workflow-state.md), [integrity](integrity.md), [portfolio](portfolio.md) |
| Agent ↔ skill pack | files the agent reads | one-screen `SKILL.md` + the full procedure it points into | [skills](skills.md), [process-rules](process-rules.md) |
| Skill pack ↔ server | artifact formats | what the templates lay down is what the parsers read | [artifacts](artifacts.md), [core](core.md) |
| Consumer config ↔ server | `key: value` lines | `specs/git-conventions.md`, `specs/merge-checklist.md` | [settings](settings.md) |
| Repo ↔ user's machine | installed trees, generated Claude edition | `scripts/install.sh`, `scripts/install-claude.sh` | [distribution](distribution.md) |

## Invariants and security

- **No stored state.** Every call derives from the files on disk at that moment (`server.py:4`).
- **A feature id is a directory name, never a path** — no separators, no leading dot (`server.py:59`).
- **No network, no shell.** The only subprocess is git, started with an argument list (`core.py:155`).
- **Personal data:** none handled. The server reads commit trailers to name the implementing
  agent (`artifacts.py:163`); it does not read author names or e-mail addresses.
- **The server never changes a bug's content or status** — it reads and lints `bugs.md`. Its one
  write to that file is `archive_feature` moving verified and superseded entries, unchanged, to
  `bugs-archive.md` (`server.py:694`). It also writes `context.md`, `history.md`, the freeze
  file and the other archive files.

## Testing

Three plain-script suites in `spec-kit-mcp-server/`: `test_units.py` (the `speckit` package
imported directly), `test_workflow.py` (every tool over stdio against temporary projects),
`test_skills.py` (skills, templates and the generated Claude edition). No end-to-end harness
drives an agent through the skills.

## Known debt

- CI does not run `test_units.py` — constitution, *Engineering Guidelines*.
- The suites write no JUnit XML, so this project's own acceptance criteria are `command` criteria.
- No linter is configured — constitution, Principles 2 and 12.
- The `server.py` module docstring says the server "never edits" `bugs.md` (`server.py:25`);
  `archive_feature` rewrites it when it moves closed entries out (`server.py:694`).

## Decisions

| ADR | Title | Status |
|-----|-------|--------|
| [0001](../adr/0001-no-stored-state.md) | The server keeps no state; the files under specs/ are the only truth | Accepted (retroactive) |
| [0007](../adr/0007-one-source-two-editions.md) | One skill source, two editions; the Claude Code edition is generated | Accepted (retroactive) |
| [0010](../adr/0010-install-by-script.md) | Distribution by clone and install script; no package, no release | Accepted (retroactive) |

## Change log

- 2026-12-10 design map — first system view, recovered from the code.
